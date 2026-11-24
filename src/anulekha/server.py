"""
anulekha serve: the editor as a local app. Projects are folders under one directory:

    <projects>/<project>/anulekha.json        {"name", "fonts": [{"id", "file"}], "profile": {...}}
    <projects>/<project>/fonts/<font file or .ufo folder>
    <projects>/<project>/fixes/<font id>.json  {"version": 1, "ductus": {glyph: fix}}  (hand fixes)
    <projects>/<project>/build/<font id>/      glyphs.json (the grid), ductus.json, cache.json

API (JSON): GET/POST /api/projects; GET /api/projects/P; POST /api/projects/P/fonts (the file as
the body, its name in X-Filename: a .ttf / .otf, or a .zip holding a .ufo); DELETE …/fonts/F;
GET …/fonts/F/glyphs; POST / GET / DELETE …/fonts/F/compute (start, progress, cancel);
GET …/fonts/F/ductus; POST …/fonts/F/fixes {"fixes": {glyph: fix}}. The page is app/index.html.
"""
import http.server
import io
import json
import os
import re
import shutil
import socketserver
import threading
import time
import zipfile
from importlib import resources
from urllib.parse import unquote, urlparse

from .build import check_fix, compute, refinalize
from .compact import compact
from .fontfile import read_glyphs
from .profile import INDIC, Profile

FONT_EXT = (".ttf", ".otf")


def slug(s):
    s = re.sub(r"[^A-Za-z0-9._-]+", "-", s.strip()).strip("-.")
    return s or "untitled"


class Store:
    def __init__(self, root):
        self.root = os.path.abspath(root)
        os.makedirs(self.root, exist_ok=True)
        self.jobs = {}                       # (project, font) -> job dict
        self.lock = threading.Lock()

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
        out = []
        for d in sorted(os.listdir(self.root)):
            p = os.path.join(self.root, d, "anulekha.json")
            if os.path.isfile(p):
                with open(p, encoding="utf-8") as f:
                    m = json.load(f)
                out.append(dict(id=d, name=m.get("name", d), fonts=len(m.get("fonts", []))))
        return out

    def create(self, name):
        pid = slug(name)
        d = os.path.join(self.root, pid)
        if os.path.exists(d):
            raise ValueError(f"a project {pid!r} already exists")
        os.makedirs(os.path.join(d, "fonts"))
        with open(os.path.join(d, "anulekha.json"), "w", encoding="utf-8") as f:
            json.dump(dict(name=name.strip() or pid, fonts=[], profile=dict(horizontal="ltr", vertical="ttb",
                                                                           weights=[0.4, 0.4, 0.2])), f, indent=2)
        return pid

    def profile(self, pid):
        p = self.meta(pid).get("profile") or {}
        try:
            return Profile(weights=tuple(p.get("weights", INDIC.weights)), horizontal=p.get("horizontal", "ltr"),
                           vertical=p.get("vertical", "ttb"))
        except ValueError:
            return INDIC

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

    def fixes(self, pid, fid):
        p = os.path.join(self.pdir(pid), "fixes", fid + ".json")
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                return json.load(f).get("ductus", {})
        return {}

    def save_fixes(self, pid, fid, fixes):
        d = os.path.join(self.pdir(pid), "fixes")
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, fid + ".json"), "w", encoding="utf-8") as f:
            json.dump({"version": 1, "ductus": fixes}, f, indent=2, ensure_ascii=False)
            f.write("\n")

    def add_font(self, pid, filename, body):
        m, pd = self.meta(pid), self.pdir(pid)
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
        m.setdefault("fonts", []).append(dict(id=fid, file=rel, name=name, added=time.strftime("%Y-%m-%d %H:%M")))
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

    def remove_font(self, pid, fid):
        m, pd = self.meta(pid), self.pdir(pid)
        f = self.font(pid, fid)
        p = os.path.join(pd, f["file"])
        if os.path.isdir(p): shutil.rmtree(p)
        elif os.path.exists(p): os.remove(p)
        shutil.rmtree(os.path.join(pd, "build", fid), ignore_errors=True)
        fx = os.path.join(pd, "fixes", fid + ".json")
        if os.path.exists(fx): os.rename(fx, fx + ".removed")      # hand work is kept aside, not deleted
        m["fonts"] = [x for x in m["fonts"] if x["id"] != fid]
        self.save_meta(pid, m)

    def font_info(self, pid, f):
        bd = self.bdir(pid, f["id"])
        info = dict(f, computed=os.path.exists(os.path.join(bd, "ductus.json")), fixes=len(self.fixes(pid, f["id"])))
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
        fixes, profile = self.fixes(pid, fid), self.profile(pid)

        def progress(done, total, name, slow):
            job.update(done=done, total=total, current=name, slow=slow)

        def run():
            try:
                job["result"] = compute(path, glyphs, bd, fixes, profile, progress, lambda: job["cancel"])
            except Exception as e:
                job["error"] = f"{type(e).__name__}: {e}"
            finally:
                job["running"] = False
                job["seconds"] = round(time.time() - job["started"], 1)
        threading.Thread(target=run, daemon=True).start()
        return job


def make_handler(store):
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

        def route(self, method):
            path = urlparse(self.path).path
            if method == "GET" and path in ("/", "/index.html"):
                return self.send_file(app_dir.joinpath("index.html").read_bytes(), "text/html; charset=utf-8")
            if method == "GET" and path in ("/lib/writer.js", "/lib/elements.js"):
                return self.send_file(pkg.joinpath(path[5:]).read_bytes(), "text/javascript; charset=utf-8")
            parts = [unquote(p) for p in path.strip("/").split("/")]
            if parts[:2] != ["api", "projects"]:
                return self.send_json({"error": "not found"}, 404)
            parts = parts[2:]
            try:
                if not parts:
                    if method == "GET": return self.send_json(store.projects())
                    if method == "POST":
                        name = json.loads(self.body() or b"{}").get("name", "")
                        return self.send_json({"id": store.create(name)})
                pid = parts[0]
                if len(parts) == 1 and method == "GET":
                    m = store.meta(pid)
                    return self.send_json(dict(id=pid, name=m.get("name", pid), profile=m.get("profile"),
                                               fonts=[store.font_info(pid, f) for f in m.get("fonts", [])]))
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
                    bd = store.bdir(pid, fid)
                    if rest == ["glyphs"] and method == "GET":
                        return self.send_file(open(os.path.join(bd, "glyphs.json"), "rb").read(), "application/json")
                    if rest == ["file"] and method == "GET":
                        p = store.fpath(pid, fid)
                        if os.path.isdir(p): return self.send_json({"error": "a UFO has no font file"}, 404)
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
                    if rest == ["ductus"] and method == "GET":
                        p = os.path.join(bd, "ductus.json")
                        d = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {"glyphs": {}}
                        return self.send_json(dict(glyphs=compact(d, lambda name, g: name, cut=False),
                                                   fixes=store.fixes(pid, fid), computed=os.path.exists(p)))
                    if rest == ["fixes"] and method == "POST":
                        fixes = json.loads(self.body() or b"{}").get("fixes")
                        if not isinstance(fixes, dict):
                            raise ValueError("expected {fixes: {glyph: fix}}")
                        for n, e in fixes.items():
                            try: check_fix(e)
                            except ValueError as err: raise ValueError(f"{n}: {err}")
                        old = store.fixes(pid, fid)
                        store.save_fixes(pid, fid, fixes)
                        changed = [n for n in set(old) | set(fixes) if old.get(n) != fixes.get(n)]
                        upd = refinalize(bd, fixes, changed, store.profile(pid))
                        d = dict(glyphs={n: e for n, e in upd.items()})
                        return self.send_json(dict(saved=len(fixes), changed=len(changed),
                                                   glyphs=compact(d, lambda name, g: name, cut=False)))
                return self.send_json({"error": "not found"}, 404)
            except KeyError as e:
                return self.send_json({"error": str(e).strip("'\"")}, 404)
            except ValueError as e:
                return self.send_json({"error": str(e)}, 400)

        def do_GET(self): self.route("GET")
        def do_POST(self): self.route("POST")
        def do_DELETE(self): self.route("DELETE")

    return Handler


class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def serve(root, port=8791, host="127.0.0.1"):
    store = Store(root)
    httpd = Server((host, port), make_handler(store))
    print(f"Anulekha: projects in {store.root}\n  open http://{host}:{port}/   (Ctrl+C to stop)", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
