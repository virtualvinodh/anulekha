"""
Anulekha's server in a browser (Pyodide), imported by the server worker (web/server.js) before anything else; nothing
here runs natively.

The server (server.py) is written for a computer: requests come over HTTP, long work runs in threads, Compute and the
finders share work out over processes. In a browser there is one Python, in one worker, and no threads or processes.
So, without changing that code:

- `handle(method, url, headers, body)`: one request, answered by the server's own Handler (make_handler) writing into
  memory instead of a socket.
- threads: `threading.Thread` runs its target as a job of its own beside the requests. While it waits (for the pool, a
  sleep, a lock), requests are answered: the browser's JavaScript Promise Integration (JSPI) lets Python wait
  without blocking the worker (`run_sync`). Work that never waits holds the worker until it is done.
- `threading.Lock`: waits by sleeping that way.
- process pools: `concurrent.futures.ProcessPoolExecutor` sends each call, pickled, to a pool of workers (web/pool.js,
  each its own Python), with the files under the projects folder as they are now; `as_completed` waits on them.
- `time.sleep` sleeps that way; `os.cpu_count` is the browser's.
"""
import concurrent.futures as cf
import io
import itertools
import os
import pickle
import threading
import time
import zipfile

import js
from pyodide.ffi import can_run_sync, create_proxy, run_sync, to_js

ROOT = "/projects"
_ids = itertools.count(1)
_busy_sleep = time.sleep


# ---------------------------------------------------------------- waiting
def sleep(s):
    if s > 0 and can_run_sync():
        run_sync(js.anulekhaSleep(s * 1000))
    elif s > 0:
        _busy_sleep(s)


class Lock:
    """A lock for jobs that take turns in one worker: waiting for it lets the others run."""
    def __init__(self):
        self._held = False

    def acquire(self, blocking=True, timeout=-1):
        t0 = time.monotonic()
        while self._held:
            if not blocking or (timeout >= 0 and time.monotonic() - t0 >= timeout):
                return False
            if not can_run_sync():
                raise RuntimeError("a lock is held by a job, and this call can't wait for it")
            sleep(0.02)
        self._held = True
        return True

    def release(self):
        if not self._held:
            raise RuntimeError("release unlocked lock")
        self._held = False

    def locked(self):
        return self._held

    __enter__ = acquire

    def __exit__(self, *a):
        self.release()


class Thread:
    """A job beside the requests (web/server.js runs it, and saves the files it writes when it ends)."""
    def __init__(self, group=None, target=None, name=None, args=(), kwargs=None, daemon=None):
        self._target, self._args, self._kwargs = target, args, kwargs or {}
        self.name, self.daemon = name or f"job-{next(_ids)}", daemon
        self._alive = self._started = False

    def start(self):
        if self._started:
            raise RuntimeError("threads can only be started once")
        self._started = self._alive = True
        js.anulekhaSpawn(create_proxy(self._run))

    def _run(self):
        try:
            if self._target:
                self._target(*self._args, **self._kwargs)
        except Exception:
            import traceback
            traceback.print_exc()
        finally:
            self._alive = False

    def run(self):
        self._run()

    def is_alive(self):
        return self._alive

    def join(self, timeout=None):
        t0 = time.monotonic()
        while self._alive and (timeout is None or time.monotonic() - t0 < timeout):
            sleep(0.05)


# ---------------------------------------------------------------- the pool
def _files_now():
    """The files the pool's workers see: everything under the projects folder but histories and dot-folders."""
    out = []
    for d, dirs, files in os.walk(ROOT):
        dirs[:] = sorted(x for x in dirs if not x.startswith(".") and x != "history")
        for f in sorted(files):
            p = os.path.join(d, f)
            st = os.stat(p)
            out.append((p, st.st_mtime_ns, st.st_size))
    return out


_snap = {"files": None, "version": 0}


def _snapshot():
    """(version, zip of the files or None if the workers have them already)."""
    now = _files_now()
    if now == _snap["files"]:
        return _snap["version"], None
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as z:
        for p, mt, _ in now:
            z.write(p, os.path.relpath(p, ROOT))
    _snap["files"], _snap["version"] = now, _snap["version"] + 1
    return _snap["version"], buf.getvalue()


class _Future(cf.Future):
    def __init__(self, ex, jid):
        super().__init__()
        self._ex, self._jid = ex, jid

    def result(self, timeout=None):
        while not self.done():
            self._ex._pump()
        return super().result(0)

    def exception(self, timeout=None):
        while not self.done():
            self._ex._pump()
        return super().exception(0)

    def cancel(self):
        if self.done():
            return super().cancelled()
        if js.anulekhaPool.cancel(self._ex._id, self._jid):
            self._ex._futs.pop(self._jid, None)
            return super().cancel()
        return False


class Executor:
    """concurrent.futures.ProcessPoolExecutor on the browser's workers (web/pool.js)."""
    def __init__(self, max_workers=None, mp_context=None, initializer=None, initargs=(), **kw):
        self._id, self._futs = next(_ids), {}
        version, files = _snapshot()
        init = to_js(pickle.dumps((initializer, tuple(initargs)))) if initializer else None
        run_sync(js.anulekhaPool.open(self._id, init, max_workers or 0, version, to_js(files) if files else None))

    def submit(self, fn, *args, **kwargs):
        jid = next(_ids)
        f = self._futs[jid] = _Future(self, jid)
        js.anulekhaPool.submit(self._id, jid, to_js(pickle.dumps((fn, args, kwargs))))
        return f

    def _pump(self):
        """Wait for the next call of this pool to come back."""
        r = run_sync(js.anulekhaPool.next(self._id))
        f = self._futs.pop(r.jobId, None)
        if f is None or f.done():
            return
        if r.ok:
            f.set_result(pickle.loads(r.data.to_bytes()))
        else:
            f.set_exception(RuntimeError(r.error))

    def map(self, fn, *iterables, timeout=None, chunksize=1):
        fs = [self.submit(fn, *a) for a in zip(*iterables)]
        return (f.result() for f in fs)

    def shutdown(self, wait=True, cancel_futures=False):
        if cancel_futures:
            for f in list(self._futs.values()):
                f.cancel()
        if wait:
            while any(not f.done() for f in self._futs.values()):
                self._pump()
        js.anulekhaPool.close(self._id)

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.shutdown(wait=True)
        return False


_as_completed = cf.as_completed


def as_completed(fs, timeout=None):
    fs = list(fs)
    if not fs or not all(isinstance(f, _Future) for f in fs):
        yield from _as_completed(fs, timeout)
        return
    pending = set(fs)
    while pending:
        for f in [f for f in pending if f.done()]:
            pending.discard(f)
            yield f
        if pending:
            next(iter(pending))._ex._pump()


def _b(x):
    """bytes from a JavaScript Uint8Array (or bytes)."""
    return x.to_bytes() if hasattr(x, "to_bytes") else bytes(x)


# the pool's side (web/pool.js): its files, then each call
def pool_files(data):
    import shutil
    if os.path.isdir(ROOT):
        shutil.rmtree(ROOT)
    os.makedirs(ROOT)
    with zipfile.ZipFile(io.BytesIO(_b(data))) as z:
        z.extractall(ROOT)


def pool_init(data):
    fn, args = pickle.loads(_b(data))
    fn(*args)


def pool_call(data):
    fn, args, kwargs = pickle.loads(_b(data))
    return to_js(pickle.dumps(fn(*args, **kwargs)))


def setup(cores):
    threading.Thread = Thread
    threading.Lock = Lock
    cf.ProcessPoolExecutor = Executor
    cf.as_completed = as_completed
    time.sleep = sleep
    os.cpu_count = lambda: int(cores) or 2
    # fontTools packs GSUB / GPOS with uharfbuzz's repacker when it can import uharfbuzz: the stand-in shapes only
    from fontTools.ttLib.tables import otBase
    otBase.have_uharfbuzz = False


# ---------------------------------------------------------------- the projects folder in memory (web/storage.js)
_saved = {}            # path under ROOT -> (mtime ns, size), or None for a folder: as the storage has it


def _now():
    out = {}
    for d, dirs, files in os.walk(ROOT):
        dirs.sort()
        if d != ROOT and not files and not dirs:
            out[os.path.relpath(d, ROOT) + "/"] = None
        for f in files:
            p = os.path.join(d, f)
            st = os.stat(p)
            out[os.path.relpath(p, ROOT)] = (st.st_mtime_ns, st.st_size)
    return out


def _set_time(p, ms):
    ns = int(ms) * 1_000_000
    os.utime(p, ns=(ns, ns))


def load_zip(data):
    """The folder as anulekha serve sends it (GET fs/load): a zip with .tree.json {path: [mtime ms, size]}."""
    import json
    os.makedirs(ROOT, exist_ok=True)
    with zipfile.ZipFile(io.BytesIO(data.to_bytes() if hasattr(data, "to_bytes") else bytes(data))) as z:
        tree = json.loads(z.read(".tree.json"))
        for path, (ms, _) in tree.items():
            p = os.path.join(ROOT, path)
            if path.endswith("/"):
                os.makedirs(p, exist_ok=True)
                continue
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "wb") as f:
                f.write(z.read(path))
            _set_time(p, ms)
    _saved.clear()
    _saved.update(_now())


def load_entries(entries):
    """The folder as a handle gives it (web/storage.js): [[path, bytes or None for a folder, mtime ms]]."""
    os.makedirs(ROOT, exist_ok=True)
    for path, data, ms in entries.to_py() if hasattr(entries, "to_py") else entries:
        p = os.path.join(ROOT, path)
        if path.endswith("/"):
            os.makedirs(p, exist_ok=True)
            continue
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(data.to_bytes() if hasattr(data, "to_bytes") else bytes(data))
        _set_time(p, ms)
    _saved.clear()
    _saved.update(_now())


def changes():
    """What to write back since the last time: {writes: [[path, bytes, mtime ms]], dirs: [new empty folders],
    removes: [files], rmdirs: [folders, deepest first]}, or None. Taken as written (forget() puts back a failure)."""
    now = _now()
    writes = [[p, v] for p, v in now.items() if v is not None and _saved.get(p) != v]
    dirs = [p for p, v in now.items() if v is None and p not in _saved]
    removes = [p for p, v in _saved.items() if v is not None and p not in now]
    gone = _folders(_saved) - _folders(now)         # folders no longer here (removed, or moved: Remove -> .removed)
    if not (writes or dirs or removes or gone):
        return None
    out = []
    for p, (ns, _) in writes:
        with open(os.path.join(ROOT, p), "rb") as f:
            out.append([p, f.read(), ns // 1_000_000])
    _saved.clear()
    _saved.update(now)
    return to_js(dict(writes=out, dirs=[d.rstrip("/") for d in dirs], removes=removes,
                      rmdirs=sorted(gone, key=lambda d: -d.count("/"))), dict_converter=js.Object.fromEntries)


def _folders(entries):
    out = set()
    for p in entries:
        d = p.rstrip("/") if p.endswith("/") else os.path.dirname(p)
        while d:
            out.add(d)
            d = os.path.dirname(d)
    return out


def forget(paths):
    """These were not written: try them again next time."""
    for p in paths.to_py() if hasattr(paths, "to_py") else paths:
        _saved.pop(p, None)


# ---------------------------------------------------------------- requests
_handler = None


def start(root=ROOT):
    """The server's store on the projects folder (loaded into this worker's memory by web/server.js)."""
    global _handler
    from .server import Store, make_handler
    _handler = make_handler(Store(root))


def handle(method, url, headers, body):
    """One request -> [status, [[header, value]...], body] (the server's Handler, in memory: server.answer)."""
    from .server import answer
    hdrs = headers.to_py() if hasattr(headers, "to_py") else dict(headers or {})
    data = body.to_bytes() if hasattr(body, "to_bytes") else bytes(body or b"")
    status, out, rest = answer(_handler, method, url, hdrs, data)
    return to_js([status, [list(x) for x in out], rest])
