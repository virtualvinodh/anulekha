"""
An Anulekha package (.anulekha): everything a page needs for one font, in one zip file.

    manifest.json   {"format": "anulekha-package", "version": 1, "name", "project", "created",
                     "font": "font.ttf", "family", "script", "letters", "default": {hand settings},
                     "glyphs", "units", "hands"}
    font.ttf / .otf the font itself (a UFO: its compiled copy)
    ductus.json     the pen paths (anulekha.page_data: upem, asc, desc, glyphs, units, apart),
                    keyed by glyph id in that font file
    hands.json      {"anulekha": "hands", "version": 1, "hands": [{"name", "settings"}, ...]}

"hands" are the ones it offers (beside the library's Default and Default freehand); the page picks the hand it writes
in (the hand attribute). "default" / "defaultHand" are kept in the manifest for older pages but no longer used: a
project has no Default of its own (2026-12-04). A page loads it with <anulekha-font package="X.anulekha">
(or package="#id" with the zip, base64, inside the page), and the library unzips it itself.

    build(font_path, ductus, out_path, hands=(), default=None, name=None, project=None, family=None)
    from_project(project_dir, font_id, out_path)    the editor's project: its pen paths and hands (the
                                                    Handwriting panel's settings are the workbench,
                                                    never published)
    read(path) -> {"manifest", "ductus", "hands", "font": bytes}
    mini(font_path, ductus, text, out_path=None, ...)   a package for one text only: the font cut
                                                    down to the glyphs that write it (fontTools'
                                                    subsetter, every feature kept), their pen paths
    teaser(project_dir, font_id, n=5)               a mini package of the first n letters of a project
                                                    font's own script (the editor's start page)
"""
import io
import json
import os
import time
import unicodedata
import zipfile

from .compact import page_data


def _letters(ductus):
    """The characters with a pen path: the script a page may write, as a regular expression class
    body, and the letters themselves. Every one (Latin too), only not the space and control
    characters; a page keeps its other text out with the font's family (<anulekha-font family>)."""
    cps = sorted({g["cp"] for g in ductus.get("glyphs", {}).values() if g.get("cp") and g["cp"] > 0x20 and not 0x7F <= g["cp"] <= 0x9F})
    return "".join("\\u{%X}" % cp for cp in cps), "".join(chr(cp) for cp in cps)


def _hands_list(hands):
    if isinstance(hands, dict):
        hands = hands.get("hands", [])
    out = []
    for h in hands or []:
        if isinstance(h, dict) and isinstance(h.get("name"), str) and isinstance(h.get("settings"), dict):
            st = {k: v for k, v in h["settings"].items() if k not in ("free", "response")}
            if h["settings"].get("free") is True: st["free"] = True      # a hand variant
            out.append(dict(name=h["name"], settings=st))
    return out


def project_default(meta):
    """(name, settings) of the project's old ★ hand, or (None, {}). Not used by Anulekha any more (a page picks its
    hand); kept for scripts that call it (Ikshu's compile_test_page)."""
    name = meta.get("defaultHand")
    h = next((x for x in meta.get("hands", []) if x.get("name") == name), None) if name else None
    return (name, dict(h["settings"])) if h else (None, {})


def build(font_path, ductus, out_path=None, hands=(), default=None, name=None, project=None, family=None, default_name=None):
    """Write the package to out_path (or return its bytes when out_path is None)."""
    with open(font_path, "rb") as f:
        font_bytes = f.read()
    ext = os.path.splitext(font_path)[1].lower() or ".ttf"
    data = page_data(font_path, ductus)
    script, letters = _letters(ductus)
    data = dict(data, script=script, letters=letters)
    hands = _hands_list(hands)
    name = name or os.path.splitext(os.path.basename(font_path))[0]
    manifest = {
        "format": "anulekha-package", "version": 1, "name": name, "project": project,
        "created": time.strftime("%Y-%m-%d %H:%M"), "font": "font" + ext, "family": family or name,
        "script": script, "letters": letters,
        "default": {k: v for k, v in (default or {}).items() if k != "free"}, "defaultHand": default_name,
        "glyphs": len(data["glyphs"]), "units": len(data.get("units", {})), "hands": [h["name"] for h in hands],
    }
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        z.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=1))
        z.writestr("font" + ext, font_bytes)
        z.writestr("ductus.json", json.dumps(data, ensure_ascii=False, separators=(",", ":")))
        z.writestr("hands.json", json.dumps(dict(anulekha="hands", version=1, hands=hands), ensure_ascii=False, indent=1))
    if out_path is None:
        return buf.getvalue()
    tmp = out_path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(buf.getvalue())
    os.replace(tmp, out_path)
    return manifest


def from_project(project_dir, font_id, out_path=None, hands=None):
    """A package from an editor project: the font's computed pen paths (build/<font>/ductus.json),
    the project's saved hands (the workbench is not published; a page picks its hand); hands: the names
    of those to publish (None: all)."""
    with open(os.path.join(project_dir, "anulekha.json"), encoding="utf-8") as f:
        meta = json.load(f)
    font = next((x for x in meta.get("fonts", []) if x["id"] == font_id), None)
    if not font:
        raise KeyError(f"no font {font_id!r} in the project")
    bdir = os.path.join(project_dir, "build", font_id)
    dp = os.path.join(bdir, "ductus.json")
    if not os.path.exists(dp):
        raise ValueError(f"{font_id}: pen paths not computed yet")
    with open(dp, encoding="utf-8") as f:
        ductus = json.load(f)
    path = os.path.join(project_dir, font["file"])
    if os.path.isdir(path):                       # a UFO: the compiled copy (glyph ids as the page uses them)
        from .units import compile_ufo
        path = compile_ufo(path, bdir)
    saved = meta.get("hands", [])
    if hands is not None:
        saved = [h for h in saved if h.get("name") in set(hands)]
    return build(path, ductus, out_path, hands=saved,
                 name=font_id, project=meta.get("name"))


def mini(font_path, ductus, text, out_path=None, **kw):
    """A package that writes only text: the font cut down to the glyphs that text shapes into (with
    every OpenType feature, so it shapes as in the whole font; its name table kept, licence included),
    and only their pen paths. kw: as build (hands, default, name, family, ...)."""
    import tempfile
    from fontTools import subset
    from fontTools.ttLib import TTFont
    opts = subset.Options()
    opts.layout_features = ["*"]
    opts.glyph_names = True
    opts.name_IDs = ["*"]
    opts.name_languages = ["*"]
    opts.notdef_outline = True
    font = TTFont(font_path)
    sub = subset.Subsetter(opts)
    sub.populate(text=text)
    sub.subset(font)
    keep = set(font.getGlyphOrder())
    d = dict(ductus, glyphs={k: g for k, g in ductus.get("glyphs", {}).items() if g.get("glyph", k) in keep})
    ext = os.path.splitext(font_path)[1].lower() or ".ttf"
    with tempfile.TemporaryDirectory() as tmp:
        cut = os.path.join(tmp, "font" + ext)
        font.save(cut)
        kw.setdefault("name", os.path.splitext(os.path.basename(font_path))[0])
        return build(cut, d, out_path, **kw)


def teaser(project_dir, font_id, n=5):
    """(package bytes, text): the first n letters of the font's own script (sitekit.main_script:
    letters before signs), written in the project's ★ hand, as a mini package."""
    from .sitekit import main_script
    with open(os.path.join(project_dir, "anulekha.json"), encoding="utf-8") as f:
        meta = json.load(f)
    font = next((x for x in meta.get("fonts", []) if x["id"] == font_id), None)
    if not font:
        raise KeyError(f"no font {font_id!r} in the project")
    bdir = os.path.join(project_dir, "build", font_id)
    dp = os.path.join(bdir, "ductus.json")
    if not os.path.exists(dp):
        raise ValueError(f"{font_id}: pen paths not computed yet")
    with open(dp, encoding="utf-8") as f:
        ductus = json.load(f)
    _, letters = _letters(ductus)
    _, own = main_script(letters, font_id)
    named = lambda c, w: w in unicodedata.name(c, "")                  # letters (not ஃ, a sign), else no marks, else any
    text = "".join(c for c in own if named(c, "LETTER"))[:n] or "".join(c for c in own if not unicodedata.category(c).startswith("M"))[:n] \
        or "".join(own[:n])
    path = os.path.join(project_dir, font["file"])
    if os.path.isdir(path):
        from .units import compile_ufo
        path = compile_ufo(path, bdir)
    data = mini(path, ductus, text, None, name=font_id, project=meta.get("name"))
    return data, text


def read(path):
    with zipfile.ZipFile(path) as z:
        manifest = json.loads(z.read("manifest.json"))
        return dict(manifest=manifest, ductus=json.loads(z.read("ductus.json")),
                    hands=json.loads(z.read("hands.json")), font=z.read(manifest["font"]))
