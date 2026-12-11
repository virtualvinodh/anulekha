"""
anulekha serve: the editor as a local app. Projects are folders under one directory:

    <projects>/<project>/anulekha.json        {"name", "fonts": [{"id", "file"}], "profile": {...}, "handwriting": {...},
                                               "hands": [{"name", "settings": {...}}], "defaultHand": name or null}
    <projects>/<project>/fonts/<font file or .ufo folder>
    <projects>/<project>/fixes/<font id>.json  hand fixes and what is written as one:
                                               {"version": 1, "ductus": {glyph or "base+mark": fix},
                                                "joins": {mark: {"except": [...]}}, "together": [...],
                                                "apart": [...], "paths": {syllable: fix}}
    <projects>/<project>/texts/*.txt           text whose syllables the join check looks at
    <projects>/<project>/categories/<font id>.json   the user's own groups of glyphs:
                                               {"version": 1, "categories": [{"name", "glyphs": [...]}]}
    <projects>/<project>/build/<font id>/      glyphs.json (the grid), ductus.json, cache.json

API (JSON): GET/POST /api/projects (POST with X-Filename: a font, or a project file, read in as a new project);
GET /api/projects/P; GET /api/projects/P/export (Download project: a .anulekha-project file); POST /api/projects/P/fonts (the file as
the body, its name in X-Filename: a .ttf / .otf, or a .zip holding a .ufo); DELETE …/fonts/F;
GET …/fonts/F/glyphs; POST / GET / DELETE …/fonts/F/compute (start, progress, cancel);
GET /help: getting started (app/help.html, its pictures at /help/NAME.png); GET /playground: simple shapes written with the hand's settings (app/playground.html); GET /motion: how the pen moves, explained with live examples (app/motion.html; both use /lib/pen-demo.js; the playground and the editor /lib/controls.js); GET /try?project=ID&font=ID: a sample page for a font (its package, written by the library); GET /teach?project=ID&font=ID[&text=…]: a copybook, one letter large in <anulekha-teach> (app/teach.html); GET …/fonts/F/ductus; POST …/fonts/F/fixes {ductus, paths, joins, together, apart}; POST …/profile;
GET …/fonts/F/miniatures: glyphs whose centreline is another's, smaller (minis.find), with the links
confirmed and turned down; GET …/fonts/F/composites: glyphs drawn as one piece but made of others (a consonant and
its sign touching; composites.find, run in the background and kept in build/F/composites.json while the centrelines
as found are the same: {busy} until then), with the links confirmed and turned down (the three finders: Store.found;
after a Compute they and the stroke inventory's levels are worked out at once, Store.keep_up); POST …/fonts/F/graph {glyph, graph}: the glyph's centreline with those edits, ranked again (not saved):
{entry (compact, uncut), problems};
GET …/fonts/F/history: the fixes file's kept versions; POST …/history/restore {name}: one of them back (as …/fixes);
POST …/fonts/F/follow {glyphs, fixes, miniatures, composites, derived}: miniatures following their big glyphs, composites
their parts and derived glyphs their base, with the page's unsaved fixes and links (not saved): {glyphs: compact, uncut};
GET …/fonts/F/derived: glyphs found to be another with more written on, each with what it would be written as (derived.find
and proposal, in the background, kept in build/F/derived.json while the centrelines are the same, the proposals redone
after a save where a path changed; {busy, progress} meanwhile, as composites); ?glyph=NAME: the
glyphs whose shape lies in it, best first (derived.suggest); ?glyph=NAME&base=B: that pair's proposal now;
GET …/fonts/F/finders: each finder's state {kind: {ready} | {busy, what, done, total} | {idle}} (they start after Compute);
POST …/fonts/F/preview; GET …/fonts/F/package (the .anulekha for pages); POST …/handwriting {handwriting} (old: the panel's settings before the font's own Defaults); POST …/defaults {defaults: {traced?, free?}}; POST …/hands {hands: [{name, settings}]}; GET / POST …/fonts/F/categories {categories: [...]} (the whole list);
GET / POST /api/projects/P/texts, DELETE …/texts/NAME. The page is app/index.html.
"""
import hashlib
import http.server
import io
import json
import math
import os
import re
import shutil
import socketserver
import threading
import time
import zipfile
from importlib import resources
from urllib.parse import parse_qs, unquote, urlparse
from pathlib import Path

from . import webbundle
from .build import _read, check_fix, check_marks, composers, compute, derivers, edited, followers, refinalize, refinalize_in
from .paths import finalize
from .compact import compact, compact_units, entry as compact_entry
from .fontfile import read_glyphs
from .profile import INDIC, LATIN, Profile
from .strokes import inventory as stroke_inventory   # (imported here: scipy imported by two request threads at once fails)

# the handwriting settings' limits (hard, the slider's span, step, why): one table for this check and the editor
def _json_list_at(text, after):
    """The JSON list right after `after` in text (brackets balanced), or None."""
    i = text.find(after)
    if i < 0: return None
    i += len(after)
    if text[i:i + 1] != "[": return None
    depth = 0
    for j in range(i, len(text)):
        depth += {"[": 1, "]": -1}.get(text[j], 0)
        if depth == 0:
            try: return json.loads(text[i:j + 1])
            except ValueError: return None
    return None


SETTINGS = json.loads(resources.files(__package__).joinpath("settings.json").read_text(encoding="utf-8"))
# HarfBuzz for the sample page (/try) and the site kit: harfbuzzjs, shipped with the package (vendor/)
HARFBUZZ = Path(str(resources.files(__package__))) / "vendor" / "harfbuzzjs"

FONT_EXT = (".ttf", ".otf")


def font_display_name(filename, body):
    """The font's own name: family, plus its style unless Regular (name table IDs 16/17, else 1/2; a zipped
    UFO's fontinfo.plist). The file's name if none is found."""
    stem = os.path.splitext(os.path.basename(filename or "font"))[0]
    fallback = re.sub(r"[-_]+", " ", stem).strip() or "New font"
    fam = sty = None
    try:
        if (filename or "").lower().endswith(".zip"):
            import plistlib
            z = zipfile.ZipFile(io.BytesIO(body))
            info = [n for n in z.namelist() if n.endswith("fontinfo.plist") and not n.startswith("__MACOSX/")]
            if info:
                d = plistlib.loads(z.read(min(info, key=len)))
                fam = d.get("openTypeNamePreferredFamilyName") or d.get("familyName")
                sty = d.get("openTypeNamePreferredSubfamilyName") or d.get("styleName")
        else:
            from fontTools.ttLib import TTFont
            nm = TTFont(io.BytesIO(body), lazy=True)["name"]
            fam = nm.getDebugName(16) or nm.getDebugName(1)
            sty = nm.getDebugName(17) or nm.getDebugName(2)
    except Exception:
        pass
    fam = (fam or "").strip()
    if not fam: return fallback
    sty = (sty or "").strip()
    return fam if sty.lower() in ("", "regular", "book", "normal", "roman") else f"{fam} {sty}"


def slug(s):
    s = re.sub(r"[^A-Za-z0-9._-]+", "-", s.strip()).strip("-.")
    return s or "untitled"


FINDERS = {"miniatures": 1, "composites": 7, "derived": 5}    # what each finder is: bump when it changes (its results found again)
STROKES_VERSION = 1                                            # (the same for the stroke inventory kept on disk)
KEEP_DELAY = 4.0                                               # seconds without a save before the background work after one


class Store:
    def __init__(self, root):
        self.root = os.path.abspath(root)
        os.makedirs(self.root, exist_ok=True)
        self.jobs = {}                       # (project, font) -> job dict
        self.lock = threading.Lock()
        self._minis = {}                     # (project, font) -> (found key, the centrelines as clouds): suggestions
        self._found = {}                     # (project, font, kind) -> (key, found): miniatures, composites, derived
        self._finding = {}                   # (project, font, kind) -> the search running (a thread) or failed
        self._find_lock = threading.Lock()
        self._keep = {}                      # (project, font) -> the background work kept up after Compute and saves
        self._keep_lock = threading.Lock()
        self._strokes, self._strk_lock = {}, threading.Lock()
        self._ductus = {}                    # (project, font) -> ((mtime, size), ductus.json parsed): follow previews

    # ---- projects
    def pdir(self, pid):
        d = os.path.join(self.root, slug(pid))
        if not os.path.isfile(os.path.join(d, "anulekha.json")):
            raise KeyError(f"no project {pid!r}")
        return d

    def meta(self, pid):
        with open(os.path.join(self.pdir(pid), "anulekha.json"), encoding="utf-8") as f:
            return json.load(f)

    def save_meta(self, pid, m):
        p = os.path.join(self.pdir(pid), "anulekha.json")
        with open(p, "w", encoding="utf-8") as f:
            json.dump(m, f, indent=2, ensure_ascii=False)

    def projects(self):
        """A project is one font (its pen paths, fixes, hands, texts); a folder from before that holds more opens
        its first, the others listed on its page."""
        out = []
        for d in sorted(os.listdir(self.root)):
            p = os.path.join(self.root, d, "anulekha.json")
            if os.path.isfile(p):
                with open(p, encoding="utf-8") as f:
                    m = json.load(f)
                fonts = m.get("fonts", [])
                out.append(dict(id=d, name=m.get("name", d), fonts=len(fonts), font=fonts[0]["id"] if fonts else None,
                                file=fonts[0].get("name") if fonts else None))
        return out

    def create(self, name, unique=False):
        pid = slug(name)
        d = os.path.join(self.root, pid)
        if unique:                           # (made for a dropped font: Ikshu-Regular, Ikshu-Regular-2, …)
            k = 2
            while os.path.exists(d):
                pid = f"{slug(name)}-{k}"; d = os.path.join(self.root, pid); k += 1
        if os.path.exists(d):
            raise ValueError(f"a project {pid!r} already exists")
        os.makedirs(os.path.join(d, "fonts"))
        with open(os.path.join(d, "anulekha.json"), "w", encoding="utf-8") as f:
            json.dump(dict(name=name.strip() or pid, fonts=[], profile=dict(horizontal="ltr", vertical="ttb",
                                                                           weights=[0.4, 0.4, 0.2])), f, indent=2)
        return pid

    def create_from_font(self, filename, body):
        """A new project for a font: named by the font's own name (its name table, a UFO's fontinfo), else the
        file's; a second project of the same name gets a number. Returns (project id, font id)."""
        name = font_display_name(filename, body)
        others = {p["name"].lower() for p in self.projects()}
        base, k = name, 2
        while name.lower() in others:
            name = f"{base} {k}"; k += 1
        pid = self.create(name, unique=True)
        try:
            fid = self.add_font(pid, filename, body)
        except Exception:
            shutil.rmtree(os.path.join(self.root, pid), ignore_errors=True)
            raise
        return pid, fid

    def rename(self, pid, name):
        """The name shown; the folder keeps its own, so addresses (#/p/…, Try it, the site kit) stay."""
        name = (name or "").strip()
        if not name or len(name) > 120: raise ValueError("a name of 1–120 characters")
        m = self.meta(pid); m["name"] = name; self.save_meta(pid, m)
        return name

    def remove(self, pid):
        """Moved aside to .removed/ (as it was, fixes and all), never deleted."""
        d = self.pdir(pid)
        if any(k[0] == pid and j.get("running") for k, j in self.jobs.items()):
            raise ValueError("it is computing: cancel that first")
        aside = os.path.join(self.root, ".removed")
        os.makedirs(aside, exist_ok=True)
        to = os.path.join(aside, os.path.basename(d))
        if os.path.exists(to): to += time.strftime("-%Y%m%d-%H%M%S")
        shutil.move(d, to)
        for k in [k for k in self.jobs if k[0] == pid]: self.jobs.pop(k, None)
        for c in (self._minis, self._ductus, self._found, self._finding, self._keep):
            for k in [k for k in c if k[0] == pid]: c.pop(k, None)
        return os.path.relpath(to, self.root)

    # ---- a project as one file (Download project / New): a zip of what it is made of, read back as a new project
    PROJECT_EXT = ".anulekha-project"
    PROJECT_MARK = "anulekha-project.json"
    PROJECT_KEEP = ("ductus.json", "glyphs.json")        # of build/<font>/: the pen paths, so a copy opens at once
    PROJECT_MAX = 1 << 30                                # bytes, unzipped

    def _project_files(self, pid):
        """(path in the project, full path) of what a project file carries: anulekha.json, the fonts, fixes, texts,
        categories, and each font's pen paths and outlines; not histories, caches or the finders' results (worked out
        again when wanted)."""
        d = self.pdir(pid)
        out = []
        for top, dirs, files in os.walk(d):
            rel = os.path.relpath(top, d).replace(os.sep, "/")
            rel = "" if rel == "." else rel + "/"
            dirs[:] = sorted(x for x in dirs if not x.startswith(".") and x != "history")
            for f in sorted(files):
                if f.startswith("."):
                    continue
                p = rel + f
                parts = p.split("/")
                if parts[0] == "build" and not (len(parts) == 3 and parts[2] in self.PROJECT_KEEP):
                    continue
                out.append((p, os.path.join(top, f)))
        return out

    def export_project(self, pid):
        """The project as one file: (file name, zip bytes). Each file's time is kept in anulekha-project.json, so a
        copy's pen paths are as new as they were (not seen as older than its fixes)."""
        m = self.meta(pid)
        files = self._project_files(pid)
        times = {p: os.stat(full).st_mtime_ns for p, full in files}
        from . import ALGO
        mark = dict(format=1, name=m.get("name", pid), id=pid, algo=ALGO,
                    exported=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), times=times)
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            z.writestr(self.PROJECT_MARK, json.dumps(mark, indent=1, ensure_ascii=False))
            for p, full in files:
                z.write(full, p)
        return slug(m.get("name", pid)) + self.PROJECT_EXT, buf.getvalue()

    @classmethod
    def is_project_file(cls, body):
        """A project file (Download project), not a font or a zipped UFO."""
        if not body[:2] == b"PK":
            return False
        try:
            names = zipfile.ZipFile(io.BytesIO(body)).namelist()
        except zipfile.BadZipFile:
            return False
        return cls.PROJECT_MARK in names and "anulekha.json" in names

    def import_project(self, body):
        """A project file read in as a new project (its name with a number if taken). Returns (project id, font id)."""
        try:
            z = zipfile.ZipFile(io.BytesIO(body))
        except zipfile.BadZipFile:
            raise ValueError("not a project file (a zip made by Download project)")
        if sum(i.file_size for i in z.infolist()) > self.PROJECT_MAX:
            raise ValueError("too big to be a project file")
        try:
            mark = json.loads(z.read(self.PROJECT_MARK))
            meta = json.loads(z.read("anulekha.json"))
        except (KeyError, ValueError):
            raise ValueError("not a project file (a zip made by Download project)")
        if mark.get("format") != 1:
            raise ValueError("a project file from a newer Anulekha: update it to read this one")
        fonts = meta.get("fonts") or []
        if not isinstance(fonts, list) or not fonts:
            raise ValueError("the project file has no font")
        # the files to take: only what a project is made of, inside it
        take = []
        for info in z.infolist():
            p = info.filename
            if info.is_dir() or p == self.PROJECT_MARK:
                continue
            parts = p.split("/")
            if p.startswith("/") or "\\" in p or any(x in ("", ".", "..") for x in parts) or parts[0].startswith("."):
                raise ValueError(f"the project file holds a path outside it: {p}")
            if parts[0] not in ("anulekha.json", "fonts", "fixes", "texts", "categories", "build"):
                continue
            if parts[0] == "build" and not (len(parts) == 3 and parts[2] in self.PROJECT_KEEP):
                continue
            take.append(info)
        names = {i.filename for i in take}
        for f in fonts:
            fp = (f.get("file") or "").replace("\\", "/")
            if not (fp in names or any(n.startswith(fp.rstrip("/") + "/") for n in names)):
                raise ValueError(f"the project file lacks its font ({fp or 'no file'})")
        # its name, with a number if one of the same name is here
        name = str(meta.get("name") or mark.get("name") or "Project").strip()[:120] or "Project"
        others = {p["name"].lower() for p in self.projects()}
        base, k = name, 2
        while name.lower() in others:
            name = f"{base} {k}"; k += 1
        pid = slug(name)
        d = os.path.join(self.root, pid)
        k = 2
        while os.path.exists(d):
            pid = f"{slug(name)}-{k}"; d = os.path.join(self.root, pid); k += 1
        try:
            times = mark.get("times") or {}
            for info in take:
                full = os.path.join(d, *info.filename.split("/"))
                os.makedirs(os.path.dirname(full), exist_ok=True)
                with z.open(info) as src, open(full, "wb") as out:
                    shutil.copyfileobj(src, out)
                t = times.get(info.filename)
                if isinstance(t, int):
                    os.utime(full, ns=(t, t))
            meta["name"] = name
            with open(os.path.join(d, "anulekha.json"), "w", encoding="utf-8") as f:
                json.dump(meta, f, indent=2, ensure_ascii=False)
            t = times.get("anulekha.json")
            if isinstance(t, int):
                os.utime(os.path.join(d, "anulekha.json"), ns=(t, t))
            self.meta(pid)
        except Exception:
            shutil.rmtree(d, ignore_errors=True)
            raise
        return pid, fonts[0]["id"]

    @staticmethod
    def to_profile(p):
        """A Profile from its JSON form (missing settings: the Indic preset's); ValueError if invalid."""
        p = p or {}
        w = p.get("weights", INDIC.weights)
        if not (isinstance(w, (list, tuple)) and len(w) == 3 and all(isinstance(v, (int, float)) and v >= 0 for v in w) and sum(w) > 0):
            raise ValueError("weights are three numbers, not all zero")
        w = tuple(round(v / sum(w), 4) for v in w)
        top_n, close, budget = p.get("top_n", INDIC.top_n), p.get("close", INDIC.close), p.get("step_budget", INDIC.step_budget)
        if not (isinstance(top_n, int) and 1 <= top_n <= 10): raise ValueError("guesses kept: 1 to 10")
        if not (isinstance(close, (int, float)) and 0 <= close <= 1): raise ValueError("close call: 0 to 1")
        if not (isinstance(budget, int) and 1000 <= budget <= 5000000): raise ValueError("search budget: 1,000 to 5,000,000 steps")
        lift = p.get("lift")
        if lift is not None and not (isinstance(lift, (int, float)) and not isinstance(lift, bool) and 0 <= lift <= 1):
            raise ValueError("pen lift: a cost from 0 to 1, or none (never by choice)")
        lines = p.get("lines")
        if lines is not None and not (isinstance(lines, (int, float)) and not isinstance(lines, bool) and 0.02 <= lines <= 1):
            raise ValueError("lines: a tolerance from 0.02 to 1 stroke widths, or none (as found)")
        model, fm = p.get("model"), p.get("fontModel")
        is_fm = lambda m: isinstance(m, str) and re.fullmatch(r"font:[^/:]+/[^/:]+(:all)?", m)
        if is_fm(model) and fm is None: model, fm = None, model         # (before 2026-12-08 one setting held both)
        if model not in (None, "ball", "continuous"):
            raise ValueError("default Latin ductus: ball (ball-and-stick), continuous (continuous print) or none")
        if fm is not None and not is_fm(fm): raise ValueError("ductus from another font: font:PROJECT/FONT[:all] or none")
        return Profile(weights=w, horizontal=p.get("horizontal", "ltr"), vertical=p.get("vertical", "ttb"),
                       top_n=top_n, close=float(close), step_budget=budget, lift=None if lift is None else float(lift),
                       model=model, font_model=fm, lines=None if lines is None else float(lines))

    @staticmethod
    def profile_json(pr):
        return dict(horizontal=pr.horizontal, vertical=pr.vertical, weights=list(pr.weights), top_n=pr.top_n,
                    close=pr.close, step_budget=pr.step_budget, **({"lift": pr.lift} if pr.lift is not None else {}),
                    **({"model": pr.model} if pr.model else {}), **({"fontModel": pr.font_model} if pr.font_model else {}),
                    **({"lines": pr.lines} if pr.lines is not None else {}))

    def profile_out(self, m):
        """anulekha.json's profile as the editor reads it (an older one's font model moved to fontModel)."""
        try: return self.profile_json(self.to_profile(m.get("profile")))
        except ValueError: return m.get("profile")

    def profile(self, pid):
        try:
            pr = self.to_profile(self.meta(pid).get("profile"))
        except ValueError:
            return INDIC
        return self.with_model(pid, pr)

    def with_model(self, pid, pr):
        """pr ready for a font model: its forms registered (model_forms) and the pairs of this project's glyphs with
        the model font's (model_pairs) in it."""
        if not pr.font_model: return pr
        import dataclasses
        self.model_forms(pr.font_model)
        return dataclasses.replace(pr, pairs=self.model_pairs(pr.font_model, pid) or None)

    def _shaping_path(self, pid, fid):
        from .fontfile import is_ufo
        from .units import compile_ufo
        p = self.fpath(pid, fid)
        if is_ufo(p):
            bd = self.bdir(pid, fid); os.makedirs(bd, exist_ok=True); p = compile_ufo(p, bd)
        return p

    def model_pairs(self, model, pid):
        """{glyph: the model font's glyph} for the project's fonts' glyphs, found by shaping the same syllables in both
        (pairing.pairs), so the model's forms reach glyphs without a character of their own (Noto's kivoweltelu, another
        font's ka_i). Kept in build/<font>/pairs.json while both font files are the same; {} where it can't be done."""
        from .taught import font_model
        mpid, mfid, _ = font_model(model)
        out = {}
        if not hasattr(self, "_pairs"): self._pairs = {}
        for f in self.meta(pid).get("fonts", []):
            try:
                tp, mp = self.fpath(pid, f["id"]), self.fpath(mpid, mfid)
                from .pairing import VERSION
                key = [model, VERSION] + [[os.stat(x).st_mtime, os.stat(x).st_size] for x in (tp, mp)]
                hit = self._pairs.get((pid, f["id"]))
                if not hit or hit[0] != key:
                    fp = os.path.join(self.bdir(pid, f["id"]), "pairs.json")
                    disk = _read(fp, None)
                    if disk and disk.get("key") == key:
                        hit = (key, disk["pairs"])
                    else:
                        from .pairing import pairs
                        P, report = pairs(self._shaping_path(pid, f["id"]), self._shaping_path(mpid, mfid))
                        os.makedirs(os.path.dirname(fp), exist_ok=True)
                        with open(fp, "w", encoding="utf-8") as fh: json.dump(dict(key=key, pairs=P, report=report), fh)
                        hit = (key, P)
                    self._pairs[(pid, f["id"])] = hit
                for g, m in hit[1].items(): out.setdefault(g, m)
            except (OSError, KeyError, ValueError, ImportError):
                continue
        return out

    def model_forms(self, model):
        """Another font's letters as a model (taught.py's font models): its forms registered in taught.FONTS from its
        ductus.json (only its checked letters, marked Looks right or fixed, unless the model says :all), read again
        when that file or its fixes change. A font that is gone: none registered (nothing is taught)."""
        from . import taught
        pid, fid, every = taught.font_model(model)
        try:
            dp = os.path.join(self.bdir(pid, fid), "ductus.json")
            fp = os.path.join(self.pdir(pid), "fixes", fid + ".json")
            key = tuple(os.stat(p).st_mtime if os.path.exists(p) else 0 for p in (dp, fp))
            if not hasattr(self, "_models"): self._models = {}
            if self._models.get(model) == key and model in taught.FONTS: return taught.FONTS[model]
            d = self.ductus_read(pid, fid)
            only = None
            if not every:
                doc = self.doc(pid, fid)
                only = set(doc["reviewed"]) | set(doc["ductus"])
            taught.FONTS[model] = taught.font_forms(d["glyphs"], only)
            self._models[model] = key
            return taught.FONTS[model]
        except (OSError, ValueError, KeyError):
            taught.FONTS.pop(model, None)
            return None

    # the handwriting: how the pen moves (writer.js STYLE); no recompute, the paths stay
    # each setting's accepted range: the hard limits of the package's settings.json (the editor's sliders
    # read the same table: their span, step, scale, and why)
    HANDWRITING = {k: bool if v.get("bool") else tuple(v["hard"]) for k, v in SETTINGS.items() if not k.startswith("_")}
    LINKED = {k: v.get("unset", 0) for k, v in SETTINGS.items() if not k.startswith("_") and v.get("linked")}     # this value: as its partner
    RETIRED = {"taper"}         # settings that were tried and removed (Tapered ends, 2026-12-03)
    LETTERS_MAX = 20000         # a hand's own settings for single letters: {glyph name: {setting: value}}
    MOVES = {k: tuple(v["hard"]) for k, v in SETTINGS["_moves"].items()}      # a movement's own values
    MOVES_MAX, MOVEMENTS_MAX = 200, 1000                                      # strokes a letter, movements a stroke

    @classmethod
    def check_moves(cls, name, moves):
        """A letter's changed movements in a hand: [{"at": [5 points along the stroke], "n": how many
        movements it has, "set": {movement (from 0): {"t0" | "D" | "mu" | "sigma" | "thS" | "thE": value}}}]."""
        num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
        bad = lambda what: ValueError(f"letters: {name}: moves: {what}")
        if not isinstance(moves, list) or len(moves) > cls.MOVES_MAX: raise bad("a list, one entry per stroke")
        out = []
        for e in moves:
            if not isinstance(e, dict) or set(e) - {"at", "n", "set"}: raise bad("an entry has at, n and set")
            at, n, sets = e.get("at"), e.get("n"), e.get("set")
            if not isinstance(at, list) or len(at) != 5 or not all(isinstance(p, list) and len(p) == 2 and all(map(num, p)) for p in at):
                raise bad("at: five points")
            if not isinstance(n, int) or isinstance(n, bool) or not 1 <= n <= cls.MOVEMENTS_MAX: raise bad("n: how many movements the stroke has")
            if not isinstance(sets, dict): raise bad("set: a map of movement to values")
            keep = {}
            for i, vals in sets.items():
                if not (i.isascii() and i.isdigit() and str(int(i)) == i and int(i) < n): raise bad(f"no movement {i!r} of {n}")
                if not isinstance(vals, dict): raise bad(f"movement {i}: a map of values")
                for k, v in vals.items():
                    if k not in cls.MOVES: raise bad(f"no value {k!r}")
                    lo, hi = cls.MOVES[k]
                    if not num(v) or not lo <= v <= hi: raise bad(f"{k}: {lo} to {hi}")
                if vals: keep[i] = dict(vals)
            if keep: out.append(dict(at=at, n=n, set=keep))
        return out

    @classmethod
    def check_handwriting(cls, h):
        if not isinstance(h, dict): raise ValueError("handwriting is a map of settings")
        out = {}
        for k, v in h.items():
            if k == "letters":
                if not isinstance(v, dict) or len(v) > cls.LETTERS_MAX: raise ValueError("letters is a map of glyph name to settings")
                letters = {}
                for name, st in v.items():
                    if not isinstance(name, str) or not name or len(name) > 200: raise ValueError("letters: a glyph name")
                    if not isinstance(st, dict) or {"free", "response", "letters"} & set(st): raise ValueError(f"letters: {name}: a map of settings")
                    moves = cls.check_moves(name, st["moves"]) if "moves" in st else []
                    st = cls.check_handwriting({k2: v2 for k2, v2 in st.items() if k2 != "moves"})
                    if moves: st["moves"] = moves
                    if st: letters[name] = st
                if letters: out[k] = letters
                continue
            if k in cls.RETIRED: continue           # a setting tried and taken out: dropped, so hands that have it still save
            if k not in cls.HANDWRITING: raise ValueError(f"no handwriting setting {k!r}")
            if cls.HANDWRITING[k] is bool:
                if not isinstance(v, bool): raise ValueError(f"{k}: true or false")
                out[k] = v
                continue
            if k in cls.LINKED and v == cls.LINKED[k] and not isinstance(v, bool):
                out[k] = cls.LINKED[k]
                continue
            lo, hi = cls.HANDWRITING[k]
            if not isinstance(v, (int, float)) or isinstance(v, bool) or not lo <= v <= hi: raise ValueError(f"{k}: {lo} to {hi}")
            out[k] = round(v) if k in ("split", "headline") else v
        return out

    def set_handwriting(self, pid, h):
        out = self.check_handwriting(h)
        m = self.meta(pid)
        m["handwriting"] = out
        self.save_meta(pid, m)
        return out

    # the font's own Default hands (2026-12-07, the owner: "the changes I make override the default values"): what the
    # Handwriting panel edits when it edits Default, one per kind, {"traced": {...}, "free": {...}}, the settings that
    # differ from the library's; packages carry them as the hands "Default" and "Default freehand" (package.own_hands),
    # so Try it, Teach, the site kit and pages write in them. A project from before has its panel's settings (the old
    # "handwriting", which nothing published) taken as both, each its own kind's keys
    def defaults(self, pid):
        m = self.meta(pid)
        if isinstance(m.get("defaults"), dict):
            d = m["defaults"]
            return dict(traced=dict(d.get("traced") or {}), free=dict(d.get("free") or {}))
        from .package import split_defaults
        return split_defaults(m.get("handwriting") or {})

    def set_defaults(self, pid, d):
        if not isinstance(d, dict) or set(d) - {"traced", "free"}: raise ValueError("defaults: {traced, free}")
        from .package import FONT_FORM
        out = self.defaults(pid)
        for kind, st in d.items():
            st = self.check_handwriting({k: v for k, v in (st or {}).items() if k != "free"})
            if kind == "traced":
                st = {k: v for k, v in st.items() if k in FONT_FORM or k == "letters"}
                if "letters" in st:
                    L = {n: {k: v for k, v in o.items() if k in FONT_FORM} for n, o in st["letters"].items()}
                    L = {n: o for n, o in L.items() if o}
                    if L: st["letters"] = L
                    else: del st["letters"]
            out[kind] = st
        m = self.meta(pid)
        m["defaults"] = out
        self.save_meta(pid, m)
        return out

    # saved hands: named handwriting settings of the project ({"name", "settings"}). Two kinds: font
    # form (it traces the font; the writer applies only its speed, pen lifts, pauses and cuts) and hand
    # variants (settings with free: true; every setting, the model draws the letters)
    def set_hands(self, pid, hands, default_hand=None):
        """The saved hands, and which one (by name, or None) is a page's Default (packages); the
        Handwriting panel's own settings are the workbench and are never published."""
        if not isinstance(hands, list): raise ValueError("hands is a list")
        out, seen = [], set()
        for hd in hands:
            name = hd.get("name") if isinstance(hd, dict) else None
            if not isinstance(name, str) or not name.strip(): raise ValueError("a hand needs a name")
            name = name.strip()[:60]
            if name.casefold() in seen: raise ValueError(f"two hands named {name!r}")
            seen.add(name.casefold())
            if name.casefold() in ("default", "default freehand"): raise ValueError(f"{name!r} is the font's own Default: pick another name")
            st = self.check_handwriting(hd.get("settings") or {})
            if not st.get("free"): st.pop("free", None)
            out.append(dict(name=name, settings=st))
        if default_hand is not None:
            d = next((h for h in out if h["name"] == default_hand), None)
            if d is None: raise ValueError(f"no hand {default_hand!r} to be the default")
            if d["settings"].get("free"): raise ValueError(f"{default_hand!r} is a hand variant; a page's Default traces the font (a font-form hand)")
        m = self.meta(pid)
        m["hands"] = out
        m["defaultHand"] = default_hand
        self.save_meta(pid, m)
        return out

    def set_profile(self, pid, p):
        """Save the project's writing habits. Fixes naming a guess ("candidate": n) are first turned into
        the path they stand for, since the numbering changes with the ranking."""
        pr = self.to_profile(p)
        if pr.font_model:
            from .taught import font_model
            if font_model(pr.font_model)[0] == pid: raise ValueError("a font can't be its own model: pick another project's font")
            if not self.model_forms(pr.font_model): raise ValueError("that font has no pen paths to be the model (compute it first)")
        was = self.profile(pid)
        frozen = 0
        for f in self.meta(pid).get("fonts", []):
            dp = os.path.join(self.bdir(pid, f["id"]), "ductus.json")
            if not os.path.exists(dp):
                continue
            with open(dp, encoding="utf-8") as fh:
                dd = json.load(fh)
            entries = dict(dd.get("units", {}), **dd["glyphs"])
            doc, changed = self.doc(pid, f["id"]), False
            for sec in ("ductus", "paths"):
                for n, e in list(doc[sec].items()):
                    g = entries.get(n)
                    if "candidate" in e and g and g["chosen"].get("source") == "fix":
                        e = doc[sec][n] = dict({k: v for k, v in e.items() if k != "candidate"}, path=g["chosen"]["path"])
                        changed = True; frozen += 1
                    # a path over lines cut for the letter as taught: the cuts kept as its split points (the same
                    # points cut in the same order give the same lines), as the model changes and may not cut there
                    if g and g.get("taughtCuts") and "path" in e and not e.get("splits") and (was.model, was.font_model) != (pr.model, pr.font_model):
                        doc[sec][n] = dict(e, splits=g["taughtCuts"]); changed = True
            if changed:
                self.save_doc(pid, f["id"], doc)
        m = self.meta(pid)
        m["profile"] = self.profile_json(pr)
        m.pop("profileFrom", None)           # (chosen now, not by the font's script)
        self.save_meta(pid, m)
        return pr, frozen

    def glyphset(self, pid, fid):
        """The font's glyphs for a one-glyph preview, opened once per font."""
        key = (pid, fid)
        if not hasattr(self, "_gs"): self._gs = {}
        path = self.fpath(pid, fid)
        st = os.stat(path).st_mtime
        if key not in self._gs or self._gs[key][0] != st:
            from .fontfile import open_glyphset
            self._gs[key] = (st, open_glyphset(path)[0])
        return self._gs[key][1]

    # ---- fonts
    def font(self, pid, fid):
        for f in self.meta(pid).get("fonts", []):
            if f["id"] == fid:
                return f
        raise KeyError(f"no font {fid!r}")

    def fpath(self, pid, fid):
        return os.path.join(self.pdir(pid), self.font(pid, fid)["file"])

    def bdir(self, pid, fid):
        return os.path.join(self.pdir(pid), "build", fid)

    def teaser(self, pid, fid=None):
        """The start page's card for a project: a mini package of the first letters of a font's own
        script (package.teaser), kept in build/<font>/teaser.anulekha while the pen paths, the hands and
        the font are the same. fid None: the first font with pen paths. -> (fid, text, path) or None."""
        from .package import teaser
        m = self.meta(pid)
        for f in m.get("fonts", []):
            if fid and f["id"] != fid: continue
            bd = self.bdir(pid, f["id"])
            dp = os.path.join(bd, "ductus.json")
            if not os.path.exists(dp): continue
            fp = os.path.join(self.pdir(pid), f["file"])
            key = [1, os.path.getmtime(dp), os.path.getsize(dp), os.path.getmtime(os.path.join(self.pdir(pid), "anulekha.json")),
                   os.path.getmtime(fp) if os.path.exists(fp) else 0]
            zp, jp = os.path.join(bd, "teaser.anulekha"), os.path.join(bd, "teaser.json")
            if os.path.exists(zp) and os.path.exists(jp):
                with open(jp, encoding="utf-8") as fh: old = json.load(fh)
                if old.get("key") == key: return f["id"], old["text"], zp
            data, text = teaser(self.pdir(pid), f["id"])
            with open(zp + ".tmp", "wb") as fh: fh.write(data)
            os.replace(zp + ".tmp", zp)
            with open(jp, "w", encoding="utf-8") as fh: json.dump(dict(key=key, text=text), fh, ensure_ascii=False)
            return f["id"], text, zp
        return None

    # reviewed: the glyphs looked at and found right as they are (the editor's "Looks right")
    # miniatures: {smaller glyph: the glyph it is a miniature of}, links confirmed by hand (the
    # Miniatures tab, from minis.find); notMiniatures: ["small>big", ...], links turned down
    # composites: {glyph: [part, ...]} (in writing order; "*" the rest), confirmed by hand (the Composites tab, from
    # composites.find); notComposites: [glyph, ...], turned down
    # derived: {glyph: the glyph it is derived from} (confirmed in the Derived tab, from derived.find, or linked by hand:
    # Derived from…; written as it, then what is added); notDerived: [glyph, ...], turned down
    # updateKept: {glyph: its fix} set aside when the font was updated (build.update_fixes): the glyph changed and
    # its path could not be carried over, or it is no longer in the font
    SECTIONS = {"ductus": dict, "joins": dict, "together": list, "apart": list, "paths": dict, "reviewed": list,
                "miniatures": dict, "notMiniatures": list, "composites": dict, "notComposites": list, "derived": dict, "notDerived": list, "updateKept": dict,
                "strokes": dict, "headline": dict, "leftOut": list}
    # strokes: the stroke inventory's settings (strokes.py): {level, threshold, size (keep size), join (letters, 0 off),
    # joinAcross, levels: {"0".."3": {names: {piece key: name}, merges: [[key, key]], splits: {key: threshold}}}}; a piece
    # key is "glyph:stroke:piece" (1-based)
    # headline: {glyph: [{"at": [x, y], "on": true | false}]}, lines marked as the headline or not (headline.py; kept
    # apart from the glyph's fix, so a mark never takes a letter off its link or its automatic path)
    # leftOut: [glyph], not traced (build.active: not analysed, not published, not linked; their fixes and links kept)

    def doc(self, pid, fid):
        """The font's fixes file, every section present."""
        p = os.path.join(self.pdir(pid), "fixes", fid + ".json")
        d = {}
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                d = json.load(f)
        return {k: d.get(k, t()) for k, t in self.SECTIONS.items()}

    def apply_doc(self, pid, fid, old, doc, keep=False):
        """Save a font's fixes (doc, checked) over old and apply what changed (refinalize, followers):
        the reply of POST …/fixes. keep: keep the file as it was as a version whatever its age (a restore)."""
        self.save_doc(pid, fid, doc, keep=keep)
        changed = [n for sec in ("ductus", "paths") for n in set(old[sec]) | set(doc[sec]) if old[sec].get(n) != doc[sec].get(n)]
        # a miniature linked or unlinked: it follows its big glyph, or no longer
        changed += [n for n in set(old["miniatures"]) | set(doc["miniatures"]) if old["miniatures"].get(n) != doc["miniatures"].get(n) and n not in changed]
        changed += [n for n in set(old["composites"]) | set(doc["composites"]) if old["composites"].get(n) != doc["composites"].get(n) and n not in changed]
        changed += [n for n in set(old["derived"]) | set(doc["derived"]) if old["derived"].get(n) != doc["derived"].get(n) and n not in changed]
        changed += [n for n in set(old["headline"]) | set(doc["headline"]) if old["headline"].get(n) != doc["headline"].get(n) and n not in changed]
        # glyphs left out or back: set aside or back, and the glyphs linked to them written again (unlinked, or linked)
        lo_out, lo_back = sorted(set(doc["leftOut"]) - set(old["leftOut"])), sorted(set(old["leftOut"]) - set(doc["leftOut"]))
        if lo_out or lo_back:
            from .build import linked_to
            near = linked_to(old, lo_out + lo_back) | linked_to(doc, lo_out + lo_back)
            changed += [n for n in sorted(near) if n not in changed and n not in doc["leftOut"]]
        upd = refinalize(self.bdir(pid, fid), doc, changed, self.profile(pid), leave=(lo_out, lo_back) if lo_out or lo_back else None)
        missing = [n for n in lo_back if n not in upd]       # back, but never analysed: Compute
        g_upd = {n: e for n, e in upd.items() if "kind" not in e}
        u_upd = {n: e for n, e in upd.items() if "kind" in e}
        joins_changed = any(old[k] != doc[k] for k in ("joins", "together", "apart")) or set(old["paths"]) != set(doc["paths"])
        if upd: self.keep_up(pid, fid, delay=KEEP_DELAY)       # paths changed: derived proposals, stroke levels (once saves stop)
        return dict(saved=len(doc["ductus"]) + len(doc["paths"]), changed=len(changed),
                    glyphs=compact(dict(glyphs=g_upd), lambda name, g: name, cut=False),
                    units=compact_units(dict(units=u_upd), lambda part: part["name"], cut=False),
                    needsCompute=joins_changed, missing=missing)

    def history_dir(self, pid, fid):
        return os.path.join(self.pdir(pid), "fixes", "history", fid)

    def version(self, pid, fid, name):
        """An earlier version of the font's fixes file, by its file name (as versions lists it)."""
        if not isinstance(name, str) or not re.fullmatch(r"[0-9_-]+\.json", name):
            raise ValueError("no such version")
        p = os.path.join(self.history_dir(pid, fid), name)
        if not os.path.isfile(p): raise KeyError(f"no version {name}")
        with open(p, encoding="utf-8") as f:
            return json.load(f)

    def versions(self, pid, fid):
        """The kept versions, newest first: when, and how each differs from the fixes now."""
        hd, now = self.history_dir(pid, fid), self.doc(pid, fid)
        out = []
        for n in sorted((n for n in os.listdir(hd) if n.endswith(".json")) if os.path.isdir(hd) else [], reverse=True):
            try:
                with open(os.path.join(hd, n), encoding="utf-8") as f:
                    d = json.load(f)
            except (OSError, ValueError):
                continue
            d = {k: d.get(k, t()) for k, t in self.SECTIONS.items()}
            fx, fn = dict(d["ductus"], **d["paths"]), dict(now["ductus"], **now["paths"])
            out.append(dict(name=n, time=os.path.getmtime(os.path.join(hd, n)), fixes=len(fx),
                            differ=sorted({k for k in set(fx) | set(fn) if fx.get(k) != fn.get(k)}
                                          | {k for k in set(d["headline"]) | set(now["headline"]) if d["headline"].get(k) != now["headline"].get(k)}),
                            reviewed=len(d["reviewed"]), reviewedDiffer=len(set(d["reviewed"]) ^ set(now["reviewed"])),
                            leftOut=len(d["leftOut"]), leftOutDiffer=len(set(d["leftOut"]) ^ set(now["leftOut"])),
                            miniatures=len(d["miniatures"]), miniaturesDiffer=sum(1 for k in set(d["miniatures"]) | set(now["miniatures"]) if d["miniatures"].get(k) != now["miniatures"].get(k)),
                            composites=len(d["composites"]), derived=len(d["derived"]),
                            links={kind: self._links_differ(d, now, kind, nk) for kind, nk in
                                   (("miniatures", "notMiniatures"), ("composites", "notComposites"), ("derived", "notDerived"))},
                            unitsDiffer=any(d[k] != now[k] for k in ("joins", "together", "apart"))))
        return out

    @staticmethod
    def _links_differ(a, b, kind, nk):
        """The glyphs whose links of a kind differ between two fixes documents (linked to another, or marked Not)."""
        glyph = (lambda k: k.split(">")[0]) if kind == "miniatures" else (lambda k: k)
        nots = lambda d: {g: sorted(k for k in d[nk] if glyph(k) == g) for g in {glyph(k) for k in d[nk]}}
        na, nb = nots(a), nots(b)
        return sorted(g for g in set(a[kind]) | set(b[kind]) | set(na) | set(nb)
                      if a[kind].get(g) != b[kind].get(g) or na.get(g) != nb.get(g))

    HISTORY_EVERY = 600                      # seconds: at most one earlier version kept per ten minutes
    HISTORY_KEEP = 50                        # the latest ones kept

    def save_doc(self, pid, fid, doc, keep=False):
        d = os.path.join(self.pdir(pid), "fixes")
        os.makedirs(d, exist_ok=True)
        out = {"version": 1}
        out.update({k: doc.get(k, t()) for k, t in self.SECTIONS.items()})
        text = json.dumps(out, indent=2, ensure_ascii=False) + "\n"
        p = os.path.join(d, fid + ".json")
        self._keep_version(d, fid, p, text, force=keep)
        with open(p, "w", encoding="utf-8") as f:
            f.write(text)

    def _keep_version(self, d, fid, p, text, force=False):
        """The editor saves by itself, so a mistake saves too: before the fixes file changes, its earlier
        version is copied to fixes/history/<font>/<time>.json, if the last copy is older than
        HISTORY_EVERY; the latest HISTORY_KEEP are kept."""
        if not os.path.exists(p):
            return
        with open(p, encoding="utf-8") as f:
            old = f.read()
        if old == text:
            return
        hd = os.path.join(d, "history", fid)
        os.makedirs(hd, exist_ok=True)
        have = sorted(n for n in os.listdir(hd) if n.endswith(".json"))
        if have and not force and time.time() - os.path.getmtime(os.path.join(hd, have[-1])) < self.HISTORY_EVERY:
            return
        stamp = time.strftime("%Y-%m-%d_%H-%M-%S")
        if os.path.exists(os.path.join(hd, stamp + ".json")): stamp += "-%d" % (time.time_ns() % 1000)
        with open(os.path.join(hd, stamp + ".json"), "w", encoding="utf-8") as f:
            f.write(old)
        for n in sorted(n for n in os.listdir(hd) if n.endswith(".json"))[:-self.HISTORY_KEEP]:
            os.remove(os.path.join(hd, n))

    def base_entry(self, pid, fid, name):
        """A glyph's analysis as found (before any centreline edits) from the font's ductus.json."""
        p = os.path.join(self.bdir(pid, fid), "ductus.json")
        if not os.path.exists(p): raise ValueError("pen paths are not computed yet")
        with open(p, encoding="utf-8") as f:
            e = json.load(f)["glyphs"].get(name)
        if not e: raise KeyError(f"{name}: no pen path")
        if "base" in e:
            from .headline import FIELDS
            e = {k: v for k, v in dict(e, **e["base"]).items() if k not in FIELDS}   # (the edited lines' headline cuts)
        else: e = dict(e)
        from .build import LINKED
        for k in LINKED: e.pop(k, None)
        e.pop("headline", None)
        return e

    def head_of(self, pid, fid):
        """The font's headline band and its glyphs of a headline script (ductus.json's "headline"), or None."""
        try: return self.ductus_read(pid, fid).get("headline")
        except (ValueError, OSError): return None

    def font_profile(self, pid, fid, pr=None):
        """The project's writing habits (or pr) with the font's headline band (headline.cut uses it), and the band."""
        import dataclasses
        pr = self.with_model(pid, pr) if pr else self.profile(pid)
        hd = self.head_of(pid, fid)
        return (dataclasses.replace(pr, head={k: hd[k] for k in ("y", "tol", "w")}) if hd else pr), hd

    def fixes(self, pid, fid):
        return self.doc(pid, fid)["ductus"]

    def paths_key(self, pid, fid, d):
        """A fingerprint of the letters' pen paths as drawn (what the stroke inventory is cut from), so a save that
        changes no path (a review, a link, the Strokes tab's own level) keeps the inventory: ~0.02 s on 1,500 glyphs."""
        hit = self._strokes.get(("fp", pid, fid))
        if hit and hit[0] == id(d): return hit[1]
        fp = hashlib.sha1(json.dumps([(n, e.get("strokeWidth"), e.get("strokes")) for n, e in d["glyphs"].items()]).encode()).hexdigest()
        self._strokes[("fp", pid, fid)] = (id(d), fp)
        return fp

    def strokes(self, pid, fid, level, progress=None):
        """The font's stroke inventory at a level (strokes.inventory), kept while the pen paths are the same
        (paths_key). One at a time per level (a second caller waits for the first's)."""
        with self._strk_lock:
            lock = self._strokes.setdefault(("lock", pid, fid, level), threading.Lock())
        pk = ("prog", pid, fid, level)                # how far it has got, whoever asked (strokes_job reports it)
        def tick(f, what):
            self._strokes[pk] = (f, what)
            if progress: progress(f, what)
        if progress and pk in self._strokes: progress(*self._strokes[pk])
        with lock:
            p = os.path.join(self.bdir(pid, fid), "ductus.json")
            st = os.stat(p) if os.path.exists(p) else None
            if not st or (self._ductus.get((pid, fid)) or (None,))[0] != (st.st_mtime_ns, st.st_size):
                tick(0.0, "Reading the pen paths")     # (only when it has to be read: no flash back to 0 for a result kept)
            d = self.ductus_read(pid, fid)
            key, hit = self.paths_key(pid, fid, d), self._strokes.get((pid, fid, level))
            if hit and hit[0] == key: return hit[1]
            sp = os.path.join(self.bdir(pid, fid), f"strokes-{level}.json")       # (kept on disk too: a restart keeps it)
            if os.path.exists(sp):
                try:
                    with open(sp, encoding="utf-8") as fh: got = json.load(fh)
                    if got.get("key") == [key, STROKES_VERSION]:
                        self._strokes[(pid, fid, level)] = (key, got["inventory"])
                        return got["inventory"]
                except (OSError, ValueError):
                    pass
            out = stroke_inventory(d["glyphs"], level, tick)
            self._strokes[(pid, fid, level)] = (key, out)
            with open(sp + ".tmp", "w", encoding="utf-8") as fh:
                json.dump(dict(key=[key, STROKES_VERSION], inventory=out), fh, separators=(",", ":"))
            os.replace(sp + ".tmp", sp)
            return out

    def strokes_job(self, pid, fid, level):
        """The inventory if it is ready, else {busy, done (0..1), what}: worked out in the background (the Strokes tab
        asks again until it is ready, showing how far it has got)."""
        p = os.path.join(self.bdir(pid, fid), "ductus.json")
        if not os.path.exists(p): raise ValueError("pen paths are not computed yet")
        st = os.stat(p)
        dk, d = self._ductus.get((pid, fid)) or (None, None)
        hit = self._strokes.get((pid, fid, level))
        if d is not None and dk == (st.st_mtime_ns, st.st_size) and hit and hit[0] == self.paths_key(pid, fid, d): return hit[1]
        jk = ("job", pid, fid, level)
        job = self._strokes.get(jk)
        if job and job["thread"].is_alive():
            f, what = self._strokes.get(("prog", pid, fid, level), (job["done"], job["what"]))
            return dict(busy=True, done=round(f, 3), what=what)
        if job and job.get("error") and job.get("stat") == (st.st_mtime_ns, st.st_size):
            self._strokes.pop(jk, None)
            raise ValueError(job["error"])
        if job and not job.get("error") and job.get("stat") == (st.st_mtime_ns, st.st_size): return job["out"]
        job = dict(done=0.0, what="Starting", stat=(st.st_mtime_ns, st.st_size))
        def tick(f, what): job["done"], job["what"] = f, what
        def run():
            try: job["out"] = self.strokes(pid, fid, level, tick)
            except Exception as e: job["error"] = f"{type(e).__name__}: {e}"
        job["thread"] = threading.Thread(target=run, daemon=True)
        self._strokes[jk] = job
        job["thread"].start()
        return dict(busy=True, done=0.0, what=job["what"])

    # ---- what is found from the centrelines (miniatures, composites, derived glyphs) and kept up in the background
    def found_key(self, pid, fid, d):
        """A fingerprint of the centrelines as found (an edited glyph's base; glyphs left out too, so leaving one out
        or bringing it back finds nothing again) and of the font file, which the finders read: what they found holds
        while it is the same, whatever a save rewrites in ductus.json (paths, links, reviews)."""
        hit = self._found.get((pid, fid, "fp"))
        if hit and hit[0] == id(d): return hit[1]
        G = dict(d.get("setAside") or {}, **d["glyphs"])
        lines = [(n, e.get("strokeWidth"), e.get("cp"), (e.get("base") or e).get("nodes"), (e.get("base") or e).get("edges"))
                 for n, e in sorted(G.items())]
        fp = self.fpath(pid, fid)
        st = os.stat(fp) if os.path.exists(fp) else None
        out = hashlib.sha1(json.dumps([lines, st and [st.st_mtime_ns, st.st_size]]).encode()).hexdigest()
        self._found[(pid, fid, "fp")] = (id(d), out)
        return out

    def found(self, pid, fid, kind, wait=False):
        """What the finder of kind (FINDERS) found in the font: kept in build/F/KIND.json while found_key is the same;
        else looked for in a thread. -> the list, or None while it is being looked for (wait: until it is found)."""
        d = self.ductus_read(pid, fid)
        key, k = [self.found_key(pid, fid, d), FINDERS[kind]], (pid, fid, kind)
        got = self.found_kept(pid, fid, kind, key)
        if got is not None: return got
        cp = os.path.join(self.bdir(pid, fid), kind + ".json")
        with self._find_lock:
            if (self._found.get(k) or (None,))[0] == key: return self._found[k][1]     # (found meanwhile)
            job = self._finding.get(k)
            if job and job["key"] == key and job.get("error"):
                self._finding.pop(k, None)
                raise ValueError(job["error"])
            if not (job and job["key"] == key and job["thread"].is_alive()):
                job = dict(key=key, what="start", done=0, total=0)
                def run(job=job):
                    try:
                        found = self._find(pid, fid, kind, d, job)
                        with open(cp + ".tmp", "w", encoding="utf-8") as fh: json.dump(dict(key=key, found=found), fh, separators=(",", ":"))
                        os.replace(cp + ".tmp", cp)
                        self._found[k] = (key, found)
                    except Exception as e:
                        job["error"] = f"{type(e).__name__}: {e}"
                job["thread"] = threading.Thread(target=run, daemon=True)
                self._finding[k] = job
                job["thread"].start()
        if not wait: return None
        job["thread"].join()
        if job.get("error"): raise ValueError(job["error"])
        return self._found[k][1]

    def found_kept(self, pid, fid, kind, key=None):
        """What the finder found, if it is kept (in memory or in build/F/KIND.json) for these centrelines; else None."""
        if key is None: key = [self.found_key(pid, fid, self.ductus_read(pid, fid)), FINDERS[kind]]
        k = (pid, fid, kind)
        mem = self._found.get(k)
        if mem and mem[0] == key: return mem[1]
        cp = os.path.join(self.bdir(pid, fid), kind + ".json")
        if os.path.exists(cp):
            try:
                with open(cp, encoding="utf-8") as fh: got = json.load(fh)
                if got.get("key") == key:
                    self._found[k] = (key, got["found"])
                    return got["found"]
            except (OSError, ValueError):
                pass
        return None

    def finding(self, pid, fid, kind):
        """How far the finder of kind has got: None if it isn't looking now, else {what, done, total} (what: start,
        compare (done / total glyphs), propose (pairs), or look)."""
        job = self._finding.get((pid, fid, kind))
        if not (job and job["thread"].is_alive()): return None
        return dict(what=job["what"], done=job["done"], total=job["total"])

    def finders(self, pid, fid):
        """Each finder's state, for the font page: {kind: {ready} | {busy, what, done, total} | {idle}} (idle: not looked
        for since the centrelines last changed, and not looking: the tab starts it)."""
        out = {}
        if not os.path.exists(os.path.join(self.bdir(pid, fid), "ductus.json")): return out
        for kind in FINDERS:
            if self.found_kept(pid, fid, kind) is not None: out[kind] = dict(ready=True)
            else:
                pr = self.finding(pid, fid, kind)
                out[kind] = dict(busy=True, **pr) if pr else dict(idle=True)
        return out

    def _find(self, pid, fid, kind, d, job=None):
        G, bd = d["glyphs"], self.bdir(pid, fid)
        job = job if job is not None else {}
        job.update(what="look")
        if kind == "miniatures":
            from . import minis
            return minis.find(G)
        if kind == "composites":
            from . import composites
            return composites.find(G, composites.ligatures(self.fpath(pid, fid)), composites.components(self.fpath(pid, fid)))
        from .derived import find_all
        gi, scripts = os.path.join(bd, "glyphinfo.json"), None
        if os.path.exists(gi):
            with open(gi, encoding="utf-8") as fh: scripts = json.load(fh).get("scripts")
        return find_all(G, self.profile(pid), scripts=scripts, progress=lambda what, done, total: job.update(what=what, done=done, total=total))

    def refresh_derived(self, pid, fid):
        """The derived glyphs found, their proposals worked out again where the glyph's or its base's path has changed
        since (a save): so the Derived tab shows them at once. -> how many."""
        k = (pid, fid, "derived")
        if self.found_kept(pid, fid, "derived") is None: return 0     # (not found yet: nothing to bring up to date)
        mem = self._found[k]
        from .derived import proposed
        d, prof, n = self.ductus_read(pid, fid), self.profile(pid), 0
        G = d["glyphs"]
        out = []
        for f in mem[1]:
            g, b = G.get(f["glyph"]), G.get(f["base"])
            if g and b and (g["chosen"].get("path") != f.get("nowPath") or b["chosen"].get("path") != f.get("basePath")):
                try: f = proposed(G, f, prof); n += 1
                except Exception: pass
            out.append(f)
        if n and self._found.get(k) is mem:
            self._found[k] = (mem[0], out)
            cp = os.path.join(self.bdir(pid, fid), "derived.json")
            with open(cp + ".tmp", "w", encoding="utf-8") as fh: json.dump(dict(key=mem[0], found=out), fh, separators=(",", ":"))
            os.replace(cp + ".tmp", cp)
        return n

    def keep_up(self, pid, fid, full=False, delay=0.0):
        """Work out in the background what the font's tabs show: after a Compute (full) the miniatures, composites and
        derived glyphs (each kept while the centrelines are the same) and the stroke inventory at every level; after a
        save, once the saves have stopped for delay seconds, the derived proposals and the stroke levels whose paths
        changed. One worker per font; a request while it works runs it again after."""
        k = (pid, fid)
        with self._keep_lock:
            st = self._keep.setdefault(k, dict(full=False, due=0.0, dirty=False, thread=None, error=None))
            st["full"] = st["full"] or full
            st["due"] = max(st["due"], time.time() + delay)
            st["dirty"] = True
            if st["thread"] and st["thread"].is_alive(): return
            def run():
                while True:
                    while time.time() < st["due"]: time.sleep(0.25)
                    with self._keep_lock:
                        if not st["dirty"]:
                            st["thread"] = None
                            return
                        full, st["full"], st["dirty"] = st["full"], False, False
                    try:
                        if any(j.get("running") for (p, f), j in self.jobs.items() if (p, f) == k): continue   # (Compute starts it again)
                        if not os.path.exists(os.path.join(self.bdir(pid, fid), "ductus.json")): continue
                        if full:                       # the three at once (derived shares itself out over processes)
                            for kind in FINDERS: self.found(pid, fid, kind)
                            for kind in FINDERS: self.found(pid, fid, kind, wait=True)
                        self.refresh_derived(pid, fid)
                        for lv in range(4):
                            if full or (pid, fid, lv) in self._strokes: self.strokes(pid, fid, lv)
                        st["error"] = None
                    except Exception as e:
                        st["error"] = f"{type(e).__name__}: {e}"
            st["thread"] = threading.Thread(target=run, daemon=True)
            st["thread"].start()

    def ductus_read(self, pid, fid):
        """The font's ductus.json, parsed, kept while the file is the same (read only: copy what you change)."""
        p = os.path.join(self.bdir(pid, fid), "ductus.json")
        if not os.path.exists(p): raise ValueError("pen paths are not computed yet")
        st = os.stat(p)
        key, hit = (st.st_mtime_ns, st.st_size), self._ductus.get((pid, fid))
        if hit and hit[0] == key:
            return hit[1]
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        self._ductus[(pid, fid)] = (key, d)
        return d

    def follow_preview(self, pid, fid, names, fixes, miniatures, composites=None, derived=None):
        """The miniatures as they would follow their big glyphs with the page's fixes and links, not
        saved: names (the glyphs to give back) and the miniatures that follow them, each entry as
        refinalize makes it. fixes: {glyph: fix or None} of the page, for those that differ from the
        saved ones (a big glyph changed, a miniature's own fix dropped); miniatures: the page's links."""
        import copy
        saved = self.doc(pid, fid)
        ductus = dict(saved["ductus"])
        for n, e in fixes.items():
            if e: ductus[n] = e
            else: ductus.pop(n, None)
        doc = self.check_doc(dict(saved, ductus=ductus, miniatures=miniatures, **({} if composites is None else {"composites": composites}),
                                  **({} if derived is None else {"derived": derived})))
        d, links = self.ductus_read(pid, fid), doc["miniatures"]
        want = set(names) | set(fixes)
        need = set(want)
        for n in list(want):                          # their big glyphs, up a chain of miniatures
            k, i = n, 0
            while k in links and i < 20:
                k, i = links[k], i + 1; need.add(k)
        follow = followers(doc, want)
        need |= {x for pair in follow for x in pair}
        dv = derivers(doc, want | {s for s, _ in follow})        # derived from these, and their bases
        need |= {x for pair in dv for x in pair}
        comp = composers(doc, want | {s for s, _ in follow} | {g for g, _ in dv})      # composites of these, and their parts (as they are)
        need |= {g for g, _ in comp} | {p for _, ps in comp for p in ps}
        dv2 = derivers(doc, {g for g, _ in comp})               # derived from those composites
        need |= {x for pair in dv2 for x in pair}
        part = {"glyphs": {n: copy.deepcopy(d["glyphs"][n]) for n in need if n in d["glyphs"]}, "units": {},
                **({"headline": d["headline"]} if d.get("headline") else {})}
        refinalize_in(part, doc, sorted(want), self.profile(pid))
        back = set(names) | {s for s, _ in follow} | {g for g, _ in comp} | {g for g, _ in dv} | {g for g, _ in dv2}
        return {n: part["glyphs"][n] for n in back if n in part["glyphs"]}

    def save_fixes(self, pid, fid, fixes):
        doc = self.doc(pid, fid)
        doc["ductus"] = fixes
        self.save_doc(pid, fid, doc)

    @staticmethod
    def check_doc(doc):
        """A fixes file as the page sends it; ValueError if it is not one."""
        out = {}
        for k, t in Store.SECTIONS.items():
            v = doc.get(k, t())
            if not isinstance(v, t): raise ValueError(f'"{k}" should be a {"map" if t is dict else "list"}')
            out[k] = v
        for sec in ("ductus", "paths"):
            for n, e in out[sec].items():
                try: check_fix(e)
                except ValueError as err: raise ValueError(f"{n}: {err}")
                if sec == "paths" and "graph" in e: raise ValueError(f"{n}: a syllable's centreline comes from its glyphs (edit theirs)")
        for sign, rule in out["joins"].items():
            ex = (rule or {}).get("except", [])
            if not isinstance(rule, dict) or set(rule) - {"except"} or not all(isinstance(b, str) and b for b in ex):
                raise ValueError(f'joins: {sign}: a rule is {{}} or {{"except": [base, ...]}}')
        for k in ("together", "apart"):
            if not all(isinstance(t, str) and t.strip() for t in out[k]): raise ValueError(f"{k}: a list of syllables")
        if not all(isinstance(t, str) and t for t in out["reviewed"]): raise ValueError("reviewed: a list of glyph names")
        if not all(isinstance(t, str) and t for t in out["leftOut"]): raise ValueError("leftOut: a list of glyph names")
        if not all(isinstance(k, str) and k and isinstance(v, str) and v and k != v for k, v in out["miniatures"].items()):
            raise ValueError("miniatures: {smaller glyph: bigger glyph}")
        if not all(isinstance(t, str) and t.count(">") == 1 for t in out["notMiniatures"]): raise ValueError('notMiniatures: a list of "small>big"')
        for g, parts in out["composites"].items():
            if not (isinstance(g, str) and g and isinstance(parts, list) and 2 <= len(parts) <= 8 and all(isinstance(p, str) and p and p != g for p in parts)
                    and parts.count("*") <= 1):               # (a part may come twice: ja + virama + ja)
                raise ValueError("composites: {glyph: [its parts in writing order, \"*\" for the rest]}")
        if not all(isinstance(t, str) and t for t in out["notComposites"]): raise ValueError("notComposites: a list of glyph names")
        if not all(isinstance(k, str) and k and isinstance(v, str) and v and k != v for k, v in out["derived"].items()):
            raise ValueError("derived: {glyph: the glyph it is derived from}")
        if not all(isinstance(t, str) and t for t in out["notDerived"]): raise ValueError("notDerived: a list of glyph names")
        for n, h in out["headline"].items():
            if not isinstance(n, str) or not n: raise ValueError("headline: {glyph: [marks]}")
            try: check_marks(h)
            except ValueError as e: raise ValueError(f"headline: {n}: {e}")
        st = out["strokes"]
        num = lambda v, lo, hi: isinstance(v, (int, float)) and not isinstance(v, bool) and lo <= v <= hi
        if ("level" in st and not (isinstance(st["level"], int) and 0 <= st["level"] <= 3)) or ("threshold" in st and not num(st["threshold"], 0, 2)):
            raise ValueError("strokes: level 0 to 3, threshold 0 to 2")
        if "size" in st and not isinstance(st["size"], bool): raise ValueError("strokes: size is true or false")
        if "join" in st and not (isinstance(st["join"], int) and not isinstance(st["join"], bool) and 0 <= st["join"] <= 100000):
            raise ValueError("strokes: join is a number of letters (0: off)")
        if "joinAcross" in st and not isinstance(st["joinAcross"], bool): raise ValueError("strokes: joinAcross is true or false")
        for lv, x in (st.get("levels") or {}).items():
            if lv not in ("0", "1", "2", "3") or not isinstance(x, dict): raise ValueError("strokes: levels are \"0\" to \"3\"")
            if not all(isinstance(k, str) and isinstance(v, str) and len(v) <= 60 for k, v in (x.get("names") or {}).items()):
                raise ValueError("strokes: names are {piece: name}, 60 characters at most")
            if not all(isinstance(m, list) and len(m) == 2 and all(isinstance(k, str) for k in m) for m in x.get("merges") or []):
                raise ValueError("strokes: merges are [piece, piece] pairs")
            if not all(isinstance(k, str) and num(v, 0, 2) for k, v in (x.get("splits") or {}).items()):
                raise ValueError("strokes: splits are {piece: threshold}")
        out["notComposites"] = sorted(set(out["notComposites"]))
        out["notDerived"] = sorted(set(out["notDerived"]))
        out["notMiniatures"] = sorted(set(out["notMiniatures"]))
        out["reviewed"] = sorted(set(out["reviewed"]))
        out["leftOut"] = sorted(set(out["leftOut"]))
        both = set(out["together"]) & set(out["apart"])
        if both: raise ValueError(f"{', '.join(sorted(both))}: both written as one and kept separate")
        return out

    # ---- categories: groups of glyphs the user makes (a glyph can be in several, or none)
    def categories(self, pid, fid):
        p = os.path.join(self.pdir(pid), "categories", fid + ".json")
        if not os.path.exists(p):
            return []
        with open(p, encoding="utf-8") as f:
            return json.load(f).get("categories", [])

    def save_categories(self, pid, fid, cats):
        self.font(pid, fid)
        if not isinstance(cats, list): raise ValueError("categories is a list")
        out, seen = [], set()
        for c in cats:
            name = c.get("name") if isinstance(c, dict) else None
            gl = c.get("glyphs", []) if isinstance(c, dict) else None
            if not isinstance(name, str) or not name.strip(): raise ValueError("a category needs a name")
            name = name.strip()
            if name.casefold() in seen: raise ValueError(f"two categories named {name!r}")
            if not (isinstance(gl, list) and all(isinstance(n, str) for n in gl)): raise ValueError(f"{name}: glyphs is a list of names")
            seen.add(name.casefold())
            out.append(dict(name=name, glyphs=list(dict.fromkeys(gl))))
        d = os.path.join(self.pdir(pid), "categories")
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, fid + ".json"), "w", encoding="utf-8") as f:
            json.dump(dict(version=1, categories=out), f, indent=1, ensure_ascii=False)
            f.write("\n")
        return out

    # ---- texts: what the join check reads
    def texts_dir(self, pid):
        return os.path.join(self.pdir(pid), "texts")

    def texts(self, pid):
        d = self.texts_dir(pid)
        out = []
        if os.path.isdir(d):
            for n in sorted(os.listdir(d)):
                if n.endswith(".txt"):
                    with open(os.path.join(d, n), encoding="utf-8") as f:
                        out.append(dict(name=n, text=f.read()))
        return out

    def add_text(self, pid, text, name=None):
        d = self.texts_dir(pid)
        os.makedirs(d, exist_ok=True)
        base = slug(os.path.splitext(name)[0]) if name else "text"
        n, k = base + ".txt", 2
        while os.path.exists(os.path.join(d, n)):
            n = f"{base}-{k}.txt"; k += 1
        with open(os.path.join(d, n), "w", encoding="utf-8") as f:
            f.write(text)
        return n

    def remove_text(self, pid, name):
        p = os.path.join(self.texts_dir(pid), os.path.basename(name))
        if not p.endswith(".txt") or not os.path.exists(p): raise KeyError(f"no text {name!r}")
        os.remove(p)

    def add_font(self, pid, filename, body):
        m, pd = self.meta(pid), self.pdir(pid)
        if m.get("fonts"):                   # a project is one font: a new version goes through update_font
            raise ValueError(f"this project has its font ({m['fonts'][0]['id']}): Update font… takes a new version of it; another font is a new project")
        name = os.path.basename(filename or "font")
        stem, ext = os.path.splitext(name)
        ext = ext.lower()
        ids = {f["id"] for f in m.get("fonts", [])}
        fid = slug(stem)
        k = 2
        while fid in ids:
            fid = f"{slug(stem)}-{k}"; k += 1
        fonts_dir = os.path.join(pd, "fonts")
        os.makedirs(fonts_dir, exist_ok=True)
        if ext in FONT_EXT:
            rel = os.path.join("fonts", fid + ext)
            with open(os.path.join(pd, rel), "wb") as f:
                f.write(body)
        elif ext == ".zip":
            rel = os.path.join("fonts", fid + ".ufo")
            self._unzip_ufo(body, os.path.join(pd, rel))
        else:
            raise ValueError("drop a .ttf, an .otf, or a .zip holding a .ufo folder")
        try:
            glyphs = read_glyphs(os.path.join(pd, rel))
        except Exception as e:
            p = os.path.join(pd, rel)
            shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
            raise ValueError(f"could not read {name}: {type(e).__name__}: {e}")
        bd = os.path.join(pd, "build", fid)
        os.makedirs(bd, exist_ok=True)
        with open(os.path.join(bd, "glyphs.json"), "w", encoding="utf-8") as f:
            json.dump(glyphs, f, ensure_ascii=False, separators=(",", ":"))
        first = not m.get("fonts")
        m.setdefault("fonts", []).append(dict(id=fid, file=rel, name=name, added=time.strftime("%Y-%m-%d %H:%M")))
        # a new project's writing habits by its script: a Latin font lifts the pen readily (t, f, x, A, E: the
        # crossbar and stems apart), others keep the Indic preset (never by choice); the editor says which
        try: untouched = self.profile_json(self.to_profile(m.get("profile"))) == self.profile_json(INDIC)
        except ValueError: untouched = False
        if first and untouched:
            from .sitekit import main_script
            letters = [chr(u) for g in glyphs for u in g["unicodes"] if not g["empty"]]
            script, _ = main_script(letters, name)
            m["profile"] = self.profile_json(LATIN if script == "Latin" else INDIC)
            m["profileFrom"] = dict(preset="latin" if script == "Latin" else "indic", script=script or "")
        self.save_meta(pid, m)
        return fid

    @staticmethod
    def _unzip_ufo(body, dest):
        z = zipfile.ZipFile(io.BytesIO(body))
        names = [n for n in z.namelist() if not n.startswith("__MACOSX/")]
        meta = [n for n in names if n.endswith("metainfo.plist")]
        if not meta:
            raise ValueError("the .zip holds no UFO (no metainfo.plist)")
        prefix = min(meta, key=len)[: -len("metainfo.plist")]
        os.makedirs(dest)
        for n in names:
            if not n.startswith(prefix) or n.endswith("/"): continue
            rel = n[len(prefix):]
            out = os.path.normpath(os.path.join(dest, rel))
            if not out.startswith(os.path.abspath(dest) + os.sep):
                continue                     # no paths outside the folder
            os.makedirs(os.path.dirname(out), exist_ok=True)
            with z.open(n) as src, open(out, "wb") as f:
                shutil.copyfileobj(src, f)

    def update_font(self, pid, fid, filename, body):
        """A new version of a font (more glyphs, improved ones): its file replaces the font's (the old file, its
        glyph list and pen paths kept in fonts/history/<font>/<time>/), and the glyphs are compared by outline:
        unchanged / changed / new / removed. The next Compute redoes only the changed and new (its cache is by
        outline) and then carries the changed glyphs' fixes over (build.update_fixes). -> the comparison."""
        m, pd = self.meta(pid), self.pdir(pid)
        f = next((x for x in m.get("fonts", []) if x["id"] == fid), None)
        if f is None: raise KeyError(f"no font {fid!r}")
        name = os.path.basename(filename or "font")
        ext = os.path.splitext(name)[1].lower()
        if ext not in FONT_EXT and ext != ".zip":
            raise ValueError("drop a .ttf, an .otf, or a .zip holding a .ufo folder")
        job = self.jobs.get((pid, fid))
        if job and job["running"]:
            raise ValueError("Compute is running: let it finish first")
        rel = os.path.join("fonts", fid + (".ufo" if ext == ".zip" else ext))
        tmp = os.path.join(pd, "fonts", f".{fid}.new" + (".ufo" if ext == ".zip" else ext))
        if os.path.isdir(tmp): shutil.rmtree(tmp)
        elif os.path.exists(tmp): os.remove(tmp)
        if ext == ".zip": self._unzip_ufo(body, tmp)
        else:
            with open(tmp, "wb") as fh: fh.write(body)
        try:
            glyphs = read_glyphs(tmp)
        except Exception as e:
            shutil.rmtree(tmp) if os.path.isdir(tmp) else os.remove(tmp)
            raise ValueError(f"could not read {name}: {type(e).__name__}: {e}")
        bd = self.bdir(pid, fid)
        os.makedirs(bd, exist_ok=True)
        old = []
        if os.path.exists(os.path.join(bd, "glyphs.json")):
            with open(os.path.join(bd, "glyphs.json"), encoding="utf-8") as fh: old = json.load(fh)
        # the old version kept: its file, glyph list and pen paths
        stamp = time.strftime("%Y-%m-%d_%H-%M-%S")
        hd = os.path.join(pd, "fonts", "history", fid, stamp)
        os.makedirs(hd, exist_ok=True)
        cur = os.path.join(pd, f["file"])
        if os.path.exists(cur): shutil.move(cur, os.path.join(hd, os.path.basename(cur)))
        for n in ("glyphs.json", "ductus.json"):
            if os.path.exists(os.path.join(bd, n)): shutil.copy2(os.path.join(bd, n), os.path.join(hd, n))
        self._keep_version(os.path.join(pd, "fixes"), fid, os.path.join(pd, "fixes", fid + ".json"),
                           json.dumps(self.doc(pid, fid)) + " ", force=True)
        shutil.move(tmp, os.path.join(pd, rel))
        with open(os.path.join(bd, "glyphs.json"), "w", encoding="utf-8") as fh:
            json.dump(glyphs, fh, ensure_ascii=False, separators=(",", ":"))
        # compared by outline (what Compute's cache goes by)
        was = {g["name"]: g for g in old}
        now = {g["name"]: g for g in glyphs}
        changed = sorted(n for n in now if n in was and (now[n]["d"] != was[n]["d"]))
        new = sorted(n for n in now if n not in was)
        removed = sorted(n for n in was if n not in now)
        report = dict(at=time.strftime("%Y-%m-%d %H:%M"), name=name, before=f.get("name"), history=os.path.relpath(hd, pd),
                      unchanged=len(now) - len(changed) - len(new), changed=changed, new=new, removed=removed, pending=True)
        with open(os.path.join(bd, "update.json"), "w", encoding="utf-8") as fh:
            json.dump(report, fh, ensure_ascii=False)
        f.update(file=rel, name=name, updated=report["at"])
        self.save_meta(pid, m)
        return report

    def update_report(self, pid, fid):
        p = os.path.join(self.bdir(pid, fid), "update.json")
        if not os.path.exists(p): return None
        with open(p, encoding="utf-8") as fh: return json.load(fh)

    def after_update(self, pid, fid):
        """After the Compute that follows an update: the changed glyphs' fixes carried over to their new
        centrelines (build.update_fixes), the fixes saved and applied. -> the report, completed."""
        from .build import refinalize, update_fixes
        rep_ = self.update_report(pid, fid)
        if not rep_ or not rep_.get("pending"): return rep_
        pd, bd = self.pdir(pid), self.bdir(pid, fid)
        old_p = os.path.join(pd, rep_["history"], "ductus.json")
        old_d = {}
        if os.path.exists(old_p):
            with open(old_p, encoding="utf-8") as fh: old_d = json.load(fh)
        with open(os.path.join(bd, "ductus.json"), encoding="utf-8") as fh: new_d = json.load(fh)
        doc, profile = self.doc(pid, fid), self.profile(pid)
        res = update_fixes(old_d, new_d, doc, rep_["changed"], rep_["removed"], profile)
        self.save_doc(pid, fid, doc, keep=True)
        refinalize(bd, doc, [n for n in rep_["changed"] if n in new_d.get("glyphs", {})], profile)
        rep_.update(res, pending=False)
        with open(os.path.join(bd, "update.json"), "w", encoding="utf-8") as fh:
            json.dump(rep_, fh, ensure_ascii=False)
        return rep_

    def remove_font(self, pid, fid):
        m, pd = self.meta(pid), self.pdir(pid)
        f = self.font(pid, fid)
        p = os.path.join(pd, f["file"])
        if os.path.isdir(p): shutil.rmtree(p)
        elif os.path.exists(p): os.remove(p)
        shutil.rmtree(os.path.join(pd, "build", fid), ignore_errors=True)
        fx = os.path.join(pd, "fixes", fid + ".json")
        if os.path.exists(fx): os.rename(fx, fx + ".removed")      # hand work is kept aside, not deleted
        cx = os.path.join(pd, "categories", fid + ".json")
        if os.path.exists(cx): os.rename(cx, cx + ".removed")
        m["fonts"] = [x for x in m["fonts"] if x["id"] != fid]
        self.save_meta(pid, m)

    def font_info(self, pid, f):
        bd = self.bdir(pid, f["id"])
        dp = os.path.join(bd, "ductus.json")
        doc = self.doc(pid, f["id"])
        info = dict(f, computed=os.path.exists(dp), fixes=len(doc["ductus"]) + len(doc["paths"]))
        up = self.update_report(pid, f["id"])
        if up: info["update"] = up
        if info["computed"]:
            with open(dp, encoding="utf-8") as fh:
                head = fh.read(400)          # {"version":1,"profile":[...],...: no need to load it all
            key = _json_list_at(head, '"profile":')
            info["stale"] = key is not None and key != self.profile(pid).key()
        gp = os.path.join(bd, "glyphs.json")
        if os.path.exists(gp):
            with open(gp, encoding="utf-8") as fh:
                gl = json.load(fh)
            info.update(glyphs=len(gl), withOutline=sum(1 for g in gl if not g["empty"]))
        job = self.jobs.get((pid, f["id"]))
        if job: info["job"] = {k: v for k, v in job.items() if k != "cancel"}
        return info

    # ---- compute
    def start(self, pid, fid):
        key = (pid, fid)
        with self.lock:
            job = self.jobs.get(key)
            if job and job["running"]:
                return job
            job = dict(running=True, done=0, total=0, current=None, slow=[], result=None, error=None,
                       started=time.time(), cancel=False)
            self.jobs[key] = job
        path, bd = self.fpath(pid, fid), self.bdir(pid, fid)
        with open(os.path.join(bd, "glyphs.json"), encoding="utf-8") as f:
            glyphs = json.load(f)
        doc, profile, texts = self.doc(pid, fid), self.profile(pid), [t["text"] for t in self.texts(pid)]

        def progress(done, total, name, slow, phase="glyphs"):
            job.update(done=done, total=total, current=name, slow=slow, phase=phase)

        def run():
            try:
                job["result"] = compute(path, glyphs, bd, doc, profile, progress, lambda: job["cancel"], texts=texts)
                if not job["result"].get("cancelled"):
                    up = self.update_report(pid, fid)
                    if up and up.get("pending"):          # a font just updated: its changed glyphs' fixes carried over
                        job["result"]["update"] = self.after_update(pid, fid)
            except Exception as e:
                job["error"] = f"{type(e).__name__}: {e}"
            finally:
                job["running"] = False
                job["seconds"] = round(time.time() - job["started"], 1)
                if job["result"] and not job["result"].get("cancelled") and not job["error"]:
                    self.keep_up(pid, fid, full=True)          # the tabs' searches and the stroke inventory, ready when opened
        threading.Thread(target=run, daemon=True).start()
        return job


# the pages, at the names a static copy of the site has too (scripts/build_site.py)
PAGES = {"/": "index.html", "/index.html": "index.html", "/try.html": "try.html", "/teach.html": "teach.html",
         "/help.html": "help.html", "/motion.html": "motion.html", "/playground.html": "playground.html"}
OLD_PAGES = {"/try": "/try.html", "/teach": "/teach.html", "/help": "/help.html", "/motion": "/motion.html",
             "/playground": "/playground.html"}


def make_handler(store, native=False):
    """The server's requests. native: the pages use this server's API (anulekha serve --native); otherwise their
    Python runs in the browser (web/), the projects kept in the browser's database, and store is None here: this
    server only serves the pages (the Python in the browser answers api/ with a handler of its own, webrun.start)."""
    app_dir = resources.files(__package__).joinpath("app")
    pkg = resources.files(__package__)

    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def send_json(self, obj, code=200):
            body = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def send_file(self, data, ctype):
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def body(self):
            n = int(self.headers.get("Content-Length", 0))
            return self.rfile.read(n) if n else b""

        def send_cached(self, data, ctype, tag):
            """A file the browser may keep, asking again each time (304 while it is the same): the Python bundle."""
            etag = f'"{tag}"'
            if self.headers.get("If-None-Match") == etag:
                self.send_response(304)
                self.send_header("ETag", etag)
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-cache")
            self.send_header("ETag", etag)
            self.end_headers()
            self.wfile.write(data)

        def redirect(self, to):
            self.send_response(301)
            self.send_header("Location", to)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def page(self, name):
            data = app_dir.joinpath(name).read_bytes()
            if native:                     # (the page talks to this server: web/runtime.js stands aside)
                data = data.replace(b"<head>", b"<head><script>window.ANULEKHA_NATIVE = true</script>", 1)
            return self.send_file(data, "text/html; charset=utf-8")

        def route(self, method):
            path = urlparse(self.path).path
            query = urlparse(self.path).query
            if method == "GET" and path in PAGES:
                return self.page(PAGES[path])
            if method == "GET" and path.rstrip("/") in OLD_PAGES:      # (the pages' old addresses)
                return self.redirect(OLD_PAGES[path.rstrip("/")] + ("?" + query if query else ""))
            if method == "GET" and path == "/sw.js":     # the service worker (web/sw.js), at the root: its scope is the site
                extra = sorted("help/" + n for n in os.listdir(str(app_dir.joinpath("help"))) if re.fullmatch(r"[a-z0-9-]+\.(png|webp)", n))
                body = pkg.joinpath("web", "sw.js").read_text(encoding="utf-8").replace("__HEAVY__", webbundle.heavy_version(str(HARFBUZZ))) \
                    .replace("__EXTRA__", json.dumps(extra))
                return self.send_file(body.encode("utf-8"), "text/javascript; charset=utf-8")
            if method == "GET" and path == "/lib/settings.json":
                return self.send_file(pkg.joinpath("settings.json").read_bytes(), "application/json")
            if method == "GET" and path in ("/lib/banner.anulekha", "/lib/banner-OFL.txt"):
                # the start page's banner (scripts/make_banner.py)
                f = app_dir.joinpath(path[5:])
                return self.send_file(f.read_bytes(), "application/zip" if path.endswith(".anulekha") else "text/plain; charset=utf-8")
            if method == "GET" and path in ("/lib/writer.js", "/lib/elements.js"):
                return self.send_file(pkg.joinpath(path[5:]).read_bytes(), "text/javascript; charset=utf-8")
            # the help page's pictures (app/help/, made by scripts/make_help_shots.py)
            if method == "GET" and path.startswith("/help/"):
                name = path[len("/help/"):]
                f = app_dir.joinpath("help", name)
                if not re.fullmatch(r"[a-z0-9-]+\.(png|webp)", name) or not f.is_file():
                    return self.send_json({"error": "no such picture"}, 404)
                return self.send_file(f.read_bytes(), "image/png" if name.endswith(".png") else "image/webp")
            if method == "GET" and path == "/lib/pen-demo.js":
                return self.send_file(app_dir.joinpath("pen-demo.js").read_bytes(), "text/javascript; charset=utf-8")
            if method == "GET" and path == "/lib/controls.js":
                return self.send_file(app_dir.joinpath("controls.js").read_bytes(), "text/javascript; charset=utf-8")
            if method == "GET" and path in ("/lib/unicode-names", "/api/unicode-names"):      # {character: its Unicode name} (the Teach page's order)
                import unicodedata
                chars = parse_qs(query).get("c", [""])[0][:20000]
                return self.send_json({c: unicodedata.name(c, "") for c in dict.fromkeys(chars)})
            if method == "GET" and path.startswith("/lib/harfbuzz/"):
                name = path.rsplit("/", 1)[1]
                types = {"index.mjs": "text/javascript; charset=utf-8", "harfbuzz.js": "text/javascript; charset=utf-8", "harfbuzz.wasm": "application/wasm"}
                f = HARFBUZZ / name
                if name not in types or not f.is_file():
                    return self.send_json({"error": "HarfBuzz is not here (vendor/harfbuzzjs)"}, 404)
                return self.send_file(f.read_bytes(), types[name])
            # Python in the browser (webbundle, webrun): the runtime, Pyodide and its packages, Anulekha's own Python
            if method == "GET" and path == "/lib/web/bundle.json":
                return self.send_json(webbundle.manifest())
            if method == "GET" and path.startswith("/lib/web/"):
                name = path[len("/lib/web/"):]
                f = pkg.joinpath("web", name)
                if not re.fullmatch(r"[a-z]+\.js", name) or not f.is_file():
                    return self.send_json({"error": "not found"}, 404)
                return self.send_file(f.read_bytes(), "text/javascript; charset=utf-8")
            if method == "GET" and path == "/lib/anulekha.zip":
                data = webbundle.source_zip()
                return self.send_cached(data, "application/zip", hashlib.sha1(data).hexdigest()[:16])
            if method == "GET" and (path.startswith("/lib/pyodide/") or path.startswith("/lib/wheels/")):
                f = webbundle.files().get(path[len("/lib/"):])
                if not f:
                    return self.send_json({"error": "not here (anulekha serve fetches it at the start)"}, 404)
                st = os.stat(f)
                ctype = {".mjs": "text/javascript; charset=utf-8", ".wasm": "application/wasm", ".json": "application/json"}.get(os.path.splitext(f)[1], "application/octet-stream")
                return self.send_cached(open(f, "rb").read(), ctype, f"{st.st_size}-{st.st_mtime_ns}")
            parts = [unquote(p) for p in path.strip("/").split("/")]
            if parts[:2] != ["api", "projects"]:
                return self.send_json({"error": "not found"}, 404)
            if store is None:
                return self.send_json({"error": "this server keeps no projects: they are kept in the browser, whose "
                                                "Python answers this (or run anulekha serve --native)"}, 404)
            parts = parts[2:]
            try:
                if not parts:
                    if method == "GET": return self.send_json(store.projects())
                    if method == "POST" and self.headers.get("X-Filename"):     # a font: its project made for it
                        body = self.body()
                        if store.is_project_file(body):                      # a project file (Download project)
                            pid, fid = store.import_project(body)
                            return self.send_json({"id": pid, "font": fid, "name": store.meta(pid).get("name", pid), "imported": True})
                        pid, fid = store.create_from_font(unquote(self.headers.get("X-Filename", "")), body)
                        return self.send_json({"id": pid, "font": fid, "name": store.meta(pid).get("name", pid)})
                    if method == "POST":
                        name = json.loads(self.body() or b"{}").get("name", "")
                        return self.send_json({"id": store.create(name)})
                pid = parts[0]
                if len(parts) == 1 and method == "DELETE":
                    return self.send_json({"ok": True, "to": store.remove(pid)})
                if parts[1:] == ["name"] and method == "POST":
                    return self.send_json({"name": store.rename(pid, json.loads(self.body() or b"{}").get("name"))})
                if len(parts) == 1 and method == "GET":
                    m = store.meta(pid)
                    return self.send_json(dict(id=pid, name=m.get("name", pid), profile=store.profile_out(m), profileFrom=m.get("profileFrom"), handwriting=m.get("handwriting", {}), defaults=store.defaults(pid), hands=m.get("hands", []), defaultHand=m.get("defaultHand"),
                                               fonts=[store.font_info(pid, f) for f in m.get("fonts", [])]))
                if parts[1:] == ["export"] and method == "GET":        # Download project: the project as one file
                    name, data = store.export_project(pid)
                    self.send_response(200)
                    self.send_header("Content-Type", "application/zip")
                    self.send_header("Content-Disposition", f'attachment; filename="{name}"')
                    self.send_header("Content-Length", str(len(data)))
                    self.send_header("Cache-Control", "no-store")
                    self.end_headers()
                    self.wfile.write(data)
                    return
                if parts[1:] == ["teaser"] and method == "GET":
                    t = store.teaser(pid)
                    return self.send_json(dict(font=t[0], text=t[1]) if t else dict(font=None))
                if parts[1:] == ["texts"]:
                    if method == "GET": return self.send_json(store.texts(pid))
                    if method == "POST":
                        req = json.loads(self.body() or b"{}")
                        text = req.get("text", "")
                        if not isinstance(text, str) or not text.strip(): raise ValueError("an empty text")
                        return self.send_json({"name": store.add_text(pid, text, req.get("name"))})
                if len(parts) == 3 and parts[1] == "texts" and method == "DELETE":
                    store.remove_text(pid, parts[2]); return self.send_json({"ok": True})
                if parts[1:] == ["hands"] and method == "POST":
                    req = json.loads(self.body() or b"{}")
                    hands = store.set_hands(pid, req.get("hands"), req.get("defaultHand"))
                    return self.send_json(dict(hands=hands, defaultHand=store.meta(pid).get("defaultHand")))
                if parts[1:] == ["defaults"] and method == "POST":
                    return self.send_json(dict(defaults=store.set_defaults(pid, json.loads(self.body() or b"{}").get("defaults"))))
                if parts[1:] == ["handwriting"] and method == "POST":
                    return self.send_json(dict(handwriting=store.set_handwriting(pid, json.loads(self.body() or b"{}").get("handwriting"))))
                if parts[1:] == ["profile"] and method == "POST":
                    pr, frozen = store.set_profile(pid, json.loads(self.body() or b"{}").get("profile"))
                    return self.send_json(dict(profile=store.profile_json(pr), frozen=frozen))
                if parts[1:] == ["fonts"] and method == "POST":
                    fid = store.add_font(pid, unquote(self.headers.get("X-Filename", "")), self.body())
                    return self.send_json(store.font_info(pid, store.font(pid, fid)))
                if len(parts) >= 3 and parts[1] == "fonts":
                    fid, rest = parts[2], parts[3:]
                    f = store.font(pid, fid)
                    if not rest and method == "DELETE":
                        store.remove_font(pid, fid); return self.send_json({"ok": True})
                    if not rest and method == "GET":
                        return self.send_json(store.font_info(pid, f))
                    if rest == ["update"] and method == "POST":
                        return self.send_json(store.update_font(pid, fid, unquote(self.headers.get("X-Filename", "")), self.body()))
                    bd = store.bdir(pid, fid)
                    if rest == ["categories"]:
                        if method == "GET": return self.send_json(store.categories(pid, fid))
                        if method == "POST":
                            cats = json.loads(self.body() or b"{}").get("categories")
                            return self.send_json(store.save_categories(pid, fid, cats))
                    if rest == ["glyphs"] and method == "GET":
                        return self.send_file(open(os.path.join(bd, "glyphs.json"), "rb").read(), "application/json")
                    if rest == ["glyphinfo"] and method == "GET":
                        # each glyph's scripts and its characters' Unicode names (scripts.py), for the grid's
                        # script groups and search; kept in build/<font>/glyphinfo.json while the font is the same
                        from .scripts import cached_info
                        from .fontfile import is_ufo
                        p = store.fpath(pid, fid)
                        if is_ufo(p):
                            from .units import compile_ufo
                            os.makedirs(bd, exist_ok=True); p = compile_ufo(p, bd)
                        return self.send_json(cached_info(p, bd))
                    if rest == ["teaser.anulekha"] and method == "GET":
                        t = store.teaser(pid, fid)
                        if not t: return self.send_json({"error": "pen paths not computed yet"}, 404)
                        return self.send_file(open(t[2], "rb").read(), "application/zip")
                    if rest == ["file"] and method == "GET":
                        p = store.fpath(pid, fid)
                        if os.path.isdir(p): p = os.path.join(bd, "compiled.ttf")     # a UFO: its compiled copy, if any
                        if not os.path.exists(p): return self.send_json({"error": "no compiled font yet"}, 404)
                        return self.send_file(open(p, "rb").read(), "font/ttf")
                    if rest == ["compute"]:
                        if method == "POST":
                            job = store.start(pid, fid)
                            return self.send_json({k: v for k, v in job.items() if k != "cancel"})
                        if method == "GET":
                            job = store.jobs.get((pid, fid))
                            return self.send_json({k: v for k, v in job.items() if k != "cancel"} if job else {"running": False})
                        if method == "DELETE":
                            job = store.jobs.get((pid, fid))
                            if job: job["cancel"] = True
                            return self.send_json({"ok": True})
                    if rest == ["package"] and method == "GET":
                        from .package import from_project
                        data = from_project(store.pdir(pid), fid)
                        import zipfile as _zf
                        m = json.loads(_zf.ZipFile(io.BytesIO(data)).read("manifest.json"))
                        self.send_response(200)
                        self.send_header("Content-Type", "application/zip")
                        self.send_header("Content-Disposition", f'attachment; filename="{fid}.anulekha"')
                        # what is in it, for the editor's message (Export package)
                        self.send_header("X-Anulekha-Glyphs", str(m.get("glyphs", 0)))
                        self.send_header("X-Anulekha-Hands", str(len(m.get("hands") or [])))
                        self.send_header("X-Anulekha-Letters", str(len(m.get("letters") or "")))
                        self.send_header("Content-Length", str(len(data)))
                        self.send_header("Cache-Control", "no-store")
                        self.end_headers()
                        self.wfile.write(data)
                        return
                    if rest == ["syllables"] and method == "POST":
                        # text split into syllables as Compute shapes it (HarfBuzz clusters), each with its glyphs:
                        # what "Write as one" lists (a run of syllables typed without spaces is several)
                        from .units import clusters, hb_font, compile_ufo
                        from .fontfile import is_ufo
                        from fontTools.ttLib import TTFont
                        text = (json.loads(self.body() or b"{}").get("text") or "")[:20000]
                        path = store.fpath(pid, fid)
                        if is_ufo(path): os.makedirs(bd, exist_ok=True); path = compile_ufo(path, bd)
                        order = TTFont(path, lazy=True).getGlyphOrder()
                        out = [dict(text=c, glyphs=[g for g, _, _ in gl]) for w in re.split(r"[\s,;、，]+", text) if w
                               for c, gl in clusters(hb_font(path), order, w)]
                        return self.send_json(dict(syllables=out))
                    if rest == ["sitekit"] and method in ("GET", "POST"):
                        # a site kit (sitekit.py): the package, a page, the library and HarfBuzz in one zip;
                        # GET ?hand=&outline=&speed=&publish= : the zip; POST {hand, outline, speed, publish}: the snippet and the sample;
                        # both take the look too (sitekit.check_look: surface, tint, ink, ink-color, tool, controls, hide, autoplay, loop)
                        from . import sitekit
                        from .package import from_project
                        q = {k: v[0] for k, v in parse_qs(urlparse(self.path).query).items()} if method == "GET" else json.loads(self.body() or b"{}")
                        hand, outline, speed = q.get("hand") or None, q.get("outline") or "auto", q.get("speed") or 1
                        if outline not in ("auto", "font", "hand", "off"): raise ValueError("outline: auto, font, hand or off")
                        look = sitekit.check_look({k: (v if isinstance(v, (str, int, float)) else "") for k, v in q.items()})
                        try: speed = float(speed); assert 0.5 <= speed <= 8
                        except (ValueError, AssertionError, TypeError): raise ValueError("speed: 0.5 to 8")
                        speed = int(speed) if speed == int(speed) else speed
                        names = [h["name"] for h in store.meta(pid).get("hands", [])] + ["Default", "Default freehand"]   # + the library's two
                        if hand and hand not in names: raise ValueError(f"no saved hand {hand!r}")
                        if hand == "Default": hand = None
                        # publish: the saved hands readers may pick (a JSON list; none given: all); the one it opens in always
                        pub = q.get("publish")
                        if isinstance(pub, str): pub = json.loads(pub) if pub.strip().startswith("[") else [x for x in pub.split(",") if x]
                        if pub is not None:
                            if not isinstance(pub, list) or not all(isinstance(x, str) for x in pub): raise ValueError("publish: a list of hand names")
                            pub = [x for x in pub if x in names] + ([hand] if hand and hand not in pub else [])
                        data = from_project(store.pdir(pid), fid, hands=pub)
                        import zipfile as _zf
                        manifest = json.loads(_zf.ZipFile(io.BytesIO(data)).read("manifest.json"))
                        texts = [t["text"] for t in store.texts(pid)]
                        if method == "POST":
                            text = sitekit.sample_text(manifest.get("letters", ""), texts, manifest.get("name", ""))
                            return self.send_json(dict(snippet=sitekit.snippet(manifest["name"], manifest.get("family") or manifest["name"], hand, outline, speed, text, look)))
                        z = sitekit.build(data, manifest, hand, outline, speed, texts, look=look)
                        self.send_response(200)
                        self.send_header("Content-Type", "application/zip")
                        self.send_header("Content-Disposition", f'attachment; filename="{fid}-site.zip"')
                        self.send_header("Content-Length", str(len(z)))
                        self.send_header("Cache-Control", "no-store")
                        self.end_headers()
                        self.wfile.write(z)
                        return
                    if rest == ["derived"] and method == "GET":
                        # ?glyph=NAME: the glyphs whose shape lies in it (for Derived from…), best first;
                        # ?glyph=NAME&base=B: what linking them would write (derived.proposal), from the paths as saved;
                        # neither: every glyph found to be another with more written on, each with its proposal,
                        # looked for in the background like composites (keyed by Compute's cache: the proposals are
                        # as the paths were then; the editor asks again for one whose glyph or base has changed)
                        q = parse_qs(urlparse(self.path).query)
                        name, base = (q.get("glyph") or [""])[0], (q.get("base") or [""])[0]
                        doc = store.doc(pid, fid)
                        links = dict(confirmed=doc["derived"], rejected=doc["notDerived"])
                        if name and base:
                            from .derived import proposal
                            G = store.ductus_read(pid, fid)["glyphs"]
                            if name not in G or base not in G: raise ValueError("no pen path for one of them")
                            pr = proposal(G, dict(glyph=name, base=base), store.profile(pid)); pr.pop("now", None)
                            return self.send_json(dict(pr, nowPath=G[name]["chosen"]["path"], basePath=G[base]["chosen"]["path"]))
                        if name:
                            from .derived import suggest
                            return self.send_json(dict(suggest=suggest(store.ductus_read(pid, fid)["glyphs"], name)))
                        if not os.path.exists(os.path.join(bd, "ductus.json")): return self.send_json(dict(found=[], computed=False, **links))
                        got = store.found(pid, fid, "derived")      # (kept while the centrelines are the same; else a thread)
                        if got is None: return self.send_json(dict(found=[], computed=True, busy=True, progress=store.finding(pid, fid, "derived"), **links))
                        # (kin: named as its base with more, aa from a: Confirm all takes only those)
                        from .derived import kin
                        G = store.ductus_read(pid, fid)["glyphs"]
                        lo = set(doc["leftOut"])
                        found = [dict(f, kin=kin(G, f["glyph"], f["base"])) for f in got if f["glyph"] not in lo and f["base"] not in lo]
                        return self.send_json(dict(found=found, computed=True, **links))
                    if rest == ["miniatures"] and method == "GET":
                        # found from the centrelines as found (kept while they are the same: Store.found);
                        # ?glyph=NAME: the glyphs most like it and bigger; ?pair=SMALL>BIG: that pair measured
                        if not os.path.exists(os.path.join(bd, "ductus.json")): return self.send_json(dict(found=[], computed=False))
                        q = parse_qs(urlparse(self.path).query)
                        if "glyph" in q or "pair" in q:
                            from . import minis
                            fk = store.found_key(pid, fid, store.ductus_read(pid, fid))
                            if store._minis.get((pid, fid), (None,))[0] != fk:
                                store._minis[(pid, fid)] = (fk, minis.clouds(store.ductus_read(pid, fid)["glyphs"], strict=False))
                            C = store._minis[(pid, fid)][1]
                            if "glyph" in q: return self.send_json(dict(suggest=minis.suggest(C, q["glyph"][0])))
                            small, _, big = q["pair"][0].partition(">")
                            if small not in C or big not in C: raise ValueError("no centreline to compare for one of them")
                            return self.send_json(dict(mini=small, base=big, **minis.measure(C[big], C[small])))
                        found = store.found(pid, fid, "miniatures", wait=True)     # (a second or two)
                        doc = store.doc(pid, fid)                # (left out since: not offered)
                        found = [f for f in found if f["mini"] not in doc["leftOut"] and f["base"] not in doc["leftOut"]]
                        return self.send_json(dict(found=found, computed=True, confirmed=doc["miniatures"], rejected=doc["notMiniatures"]))
                    if rest == ["strokes"] and method == "GET":
                        # the stroke inventory at a level (strokes.py): under a second on a large font, kept per ductus.json
                        q = parse_qs(urlparse(self.path).query)
                        lv = int((q.get("level") or ["2"])[0])
                        if not 0 <= lv <= 3: raise ValueError("level: 0 to 3")
                        if not q.get("odd"):        # the whole inventory: in the background, how far it has got meanwhile
                            return self.send_json(store.strokes_job(pid, fid, lv))
                        inv = store.strokes(pid, fid, lv)
                        if q.get("odd"):            # only the direction check: {glyph: [[stroke, piece, other, same]]}
                            odd = {}
                            for i, (o, s) in inv["odd"].items():
                                p = inv["pieces"][int(i)]
                                odd.setdefault(p[0], []).append([p[1], p[2], o, s])
                            return self.send_json(dict(level=lv, odd=odd))
                        return self.send_json(inv)
                    if rest == ["finders"] and method == "GET":
                        # each finder's state (Store.finders): the font page shows the ones still looking after a Compute
                        return self.send_json(store.finders(pid, fid))
                    if rest == ["composites"] and method == "GET":
                        # looked for in the background (tens of seconds on a large font), kept beside ductus.json
                        doc = store.doc(pid, fid)
                        links = dict(confirmed=doc["composites"], rejected=doc["notComposites"])
                        if not os.path.exists(os.path.join(bd, "ductus.json")): return self.send_json(dict(found=[], computed=False, **links))
                        got = store.found(pid, fid, "composites")   # (kept while the centrelines are the same; else a thread)
                        if got is None: return self.send_json(dict(found=[], computed=True, busy=True, progress=store.finding(pid, fid, "composites"), **links))
                        lo = set(doc["leftOut"])
                        return self.send_json(dict(found=[f for f in got if f["glyph"] not in lo and not lo & set(f["parts"])], computed=True, **links))
                    if rest == ["ductus"] and method == "GET":
                        p = os.path.join(bd, "ductus.json")
                        d = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {"glyphs": {}}
                        return self.send_json(dict(glyphs=compact(d, lambda name, g: name, cut=False),
                                                   aside=compact(dict(glyphs=d.get("setAside") or {}), lambda name, g: name, cut=False),
                                                   units=compact_units(d, lambda part: part["name"], cut=False),
                                                   joinReport=d.get("joinReport", {}), unitsSkipped=d.get("unitsSkipped", {}),
                                                   unitsProblems=d.get("unitsProblems", []), unitsNote=d.get("unitsNote"),
                                                   doc=store.doc(pid, fid), computed=os.path.exists(p)))
                    if rest == ["follow"] and method == "POST":
                        # miniatures following their big glyphs as the page has them (unsaved fixes, links)
                        req = json.loads(self.body() or b"{}")
                        names, fixes, links = req.get("glyphs") or [], req.get("fixes") or {}, req.get("miniatures") or {}
                        comps, dvs = req.get("composites"), req.get("derived")
                        if not (isinstance(names, list) and all(isinstance(n, str) for n in names) and isinstance(fixes, dict) and isinstance(links, dict)):
                            raise ValueError("glyphs: [names], fixes: {glyph: fix or null}, miniatures: {small: big}")
                        out = store.follow_preview(pid, fid, names, fixes, links, comps if isinstance(comps, dict) else None,
                                                   dvs if isinstance(dvs, dict) else None)
                        return self.send_json(dict(glyphs=compact(dict(glyphs=out), lambda name, g: name, cut=False)))
                    if rest == ["graph"] and method == "POST":
                        # a glyph's centreline edited (not saved): from the analysis as found
                        req = json.loads(self.body() or b"{}")
                        name, ops = req.get("glyph"), req.get("graph") or []
                        if ops: check_fix({"graph": ops})
                        base = store.base_entry(pid, fid, name)
                        pr, hd = store.font_profile(pid, fid)
                        res = edited(base, {"graph": ops}, pr)
                        chosen, strokes, flags = finalize(res, None, profile=pr)
                        e = dict(res, chosen=chosen, strokes=strokes, flags=flags)
                        marks = req["headline"] if "headline" in req else store.doc(pid, fid)["headline"].get(name)
                        if marks: check_marks(marks)
                        if hd or marks:
                            from .headline import apply as head_apply
                            head_apply(e, pr.head, marks, pr, None, bool(hd) and name in hd.get("glyphs", ()))
                        return self.send_json(dict(entry=compact_entry(name, e, cut=False), problems=res.get("graphProblems", []),
                                                   merged=res.get("graphMerged", [])))
                    if rest == ["fit"] and method == "POST":
                        # a line's spline (the Line tool): {points, w, tol?, n?} -> {ctrl}: the fewest control points within
                        # tol stroke widths, or exactly n (spline.fit); or every line of a glyph at once: {lines: {id:
                        # points}, w, tol?} -> {ctrl: {id: ctrl}}
                        from .spline import MAX_CTRL, fit
                        req = json.loads(self.body() or b"{}")
                        w, n = req.get("w"), req.get("n")
                        num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
                        line = lambda P: isinstance(P, list) and 2 <= len(P) <= 20000 and all(isinstance(q, list) and len(q) == 2 and all(map(num, q)) for q in P)
                        if not (num(w) and w > 0): raise ValueError("w: the stroke width")
                        if n is not None and not (isinstance(n, int) and 2 <= n <= MAX_CTRL): raise ValueError(f"n: 2 to {MAX_CTRL}")
                        tol = req.get("tol", 0.15)
                        if not (num(tol) and 0.02 <= tol <= 2): raise ValueError("tol: 0.02 to 2 stroke widths")
                        rnd = lambda C: [[round(float(x), 1), round(float(y), 1)] for x, y in C]
                        if "lines" in req:
                            L = req["lines"]
                            if not (isinstance(L, dict) and len(L) <= 500 and all(isinstance(k, str) and line(P) for k, P in L.items())):
                                raise ValueError("lines: {id: a list of [x, y]}")
                            return self.send_json(dict(ctrl={k: rnd(fit(P, w, tol, n=n)) for k, P in L.items()}, max=MAX_CTRL))
                        P = req.get("points")
                        if not line(P): raise ValueError("points: a list of [x, y]")
                        return self.send_json(dict(ctrl=rnd(fit(P, w, tol, n=n)), max=MAX_CTRL))
                    if rest == ["preview"] and method == "POST":
                        req = json.loads(self.body() or b"{}")
                        pr = store.font_profile(pid, fid, store.to_profile(req.get("profile")))[0]
                        name = req.get("glyph")
                        from .geometry import IDENT
                        from .paths import analyse
                        t0 = time.time()
                        if req.get("graph"):           # an edited centreline: those edits, ranked with these settings
                            check_fix({"graph": req["graph"]})
                            res = edited(store.base_entry(pid, fid, name), {"graph": req["graph"]}, pr)
                        else:
                            res = analyse(store.glyphset(pid, fid), name, [(name, IDENT)], None, profile=pr)
                            if res and pr.head:        # (its lines cut at the headline, as the font's are)
                                from .headline import cut as head_cut
                                res = head_cut(res, pr.head)
                        if not res:
                            raise ValueError(f"{name}: no centreline")
                        k = [[c["cost"], c["path"], c["length"], c["turning_deg"], c["direction"]] for c in res["candidates"]]
                        return self.send_json(dict(k=k, seconds=round(time.time() - t0, 2)))
                    if rest == ["fixes"] and method == "POST":
                        req = json.loads(self.body() or b"{}")
                        if "fixes" in req and "ductus" not in req: req["ductus"] = req.pop("fixes")   # the first editor's form
                        old = store.doc(pid, fid)
                        doc = store.check_doc(dict(old, **{k: v for k, v in req.items() if k in store.SECTIONS}))
                        return self.send_json(store.apply_doc(pid, fid, old, doc))
                    if rest == ["history"] and method == "GET":
                        return self.send_json(dict(versions=store.versions(pid, fid)))
                    if rest == ["history", "restore"] and method == "POST":
                        # an earlier version of the fixes file back (what there is now is kept as a version first)
                        req = json.loads(self.body() or b"{}")
                        old = store.doc(pid, fid)
                        doc = store.check_doc(store.version(pid, fid, req.get("name")))
                        return self.send_json(store.apply_doc(pid, fid, old, doc, keep=True))
                return self.send_json({"error": "not found"}, 404)
            except KeyError as e:
                return self.send_json({"error": str(e).strip("'\"")}, 404)
            except ValueError as e:
                return self.send_json({"error": str(e)}, 400)
            except Exception as e:                # say what went wrong rather than drop the connection
                import traceback
                traceback.print_exc()
                return self.send_json({"error": f"{type(e).__name__}: {e} (a bug: see the server's output)"}, 500)

        def do_GET(self): self.route("GET")
        def do_POST(self): self.route("POST")
        def do_DELETE(self): self.route("DELETE")

    return Handler


def answer(handler, method, url, headers=None, body=b""):
    """One request answered by a Handler class (make_handler) in memory, no socket: (status, [(header, value)], body).
    The browser's server (webrun.handle) and the static site (scripts/build_site.py) go through it."""
    import http.client
    h = handler.__new__(handler)
    h.command, h.path, h.request_version = method, url, "HTTP/1.1"
    h.requestline = f"{method} {url} HTTP/1.1"
    h.client_address, h.server, h.close_connection = ("memory", 0), None, True
    msg = http.client.HTTPMessage()
    for k, v in (headers or {}).items():
        msg[k] = v
    if body and "Content-Length" not in msg:
        msg["Content-Length"] = str(len(body))
    h.headers, h.rfile, h.wfile = msg, io.BytesIO(body or b""), io.BytesIO()
    h.route(method)
    head, _, rest = h.wfile.getvalue().partition(b"\r\n\r\n")
    lines = head.decode("latin-1").split("\r\n")
    return int(lines[0].split(" ")[1]), [tuple(ln.split(": ", 1)) for ln in lines[1:] if ": " in ln], rest


class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def serve(root=None, port=8791, host="127.0.0.1", native=False):
    """The editor at http://host:port/. Its Python runs in the browser (web/), the projects kept in the browser's
    database; native: run here instead, the projects in the folder root (quicker; for browsers without JSPI)."""
    if native:
        store = Store(root or os.path.expanduser("~/anulekha-projects"))
        how = f"Python here (--native), projects in {store.root}"
    else:
        store = None
        webbundle.ensure(lambda s: print(s, flush=True))
        how = "Python and projects in the browser"
    httpd = Server((host, port), make_handler(store, native))
    print(f"Anulekha: {how}\n  open http://{host}:{port}/   (Ctrl+C to stop)", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
