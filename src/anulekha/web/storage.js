// Where the projects are kept, for the Python in the browser (web/server.js): the browser's own database, IndexedDB
// "anulekha", object store "files", one record per file {path, data, mtime} (mtime in ms, kept as the Python wrote
// it, so the caches keyed by a file's time hold across visits); a folder of its own (an empty one) is {path: "x/",
// data: null}. Loaded whole into the Python's memory at the start (/projects); then each write-back
// (webrun.changes(): the files written, the folders made, the files and folders gone) is one transaction, so a save
// that writes several files is kept whole or not at all. Records under a top folder whose name starts with a dot are
// not loaded; .removed (where Remove puts a project) is emptied at the next start, so Remove frees the space.
//
// The database belongs to this browser and this address (http://127.0.0.1:8791 and http://localhost:8791 are two),
// and goes when the site's data is cleared.

const NAME = 'anulekha', FILES = 'files';

function openDb() {
  return new Promise((ok, bad) => {
    const r = indexedDB.open(NAME, 1);
    r.onupgradeneeded = () => r.result.createObjectStore(FILES, { keyPath: 'path' });
    r.onsuccess = () => ok(r.result);
    r.onerror = () => bad(r.error);
    r.onblocked = () => bad(new Error('the database is held by another tab of an older version: close it and reload'));
  });
}

export function dbStore() {
  let db = null;
  return {
    kind: 'browser',
    async load(W) {
      db = await openDb();
      const all = await new Promise((ok, bad) => {
        const s = db.transaction(FILES, 'readwrite').objectStore(FILES);
        s.delete(IDBKeyRange.bound('.removed/', '.removed/\uffff'));
        const q = s.getAll();
        q.onsuccess = () => ok(q.result); q.onerror = () => bad(q.error);
      });
      W.load_entries(all.filter(f => !f.path.startsWith('.')).map(f => [f.path, f.data, f.mtime || 0]));
    },
    // one write-back, in one transaction (throws if it was not kept)
    apply(c) {
      return new Promise((ok, bad) => {
        const t = db.transaction(FILES, 'readwrite'), s = t.objectStore(FILES);
        t.oncomplete = () => ok();
        t.onerror = () => bad(t.error);
        t.onabort = () => bad(t.error || new Error('not saved'));
        for (const d of c.dirs) s.put({ path: d + '/', data: null, mtime: 0 });
        for (const [path, data, mtime] of c.writes) s.put({ path, data, mtime });
        for (const p of c.removes) s.delete(p);
        for (const d of c.rmdirs) s.delete(d + '/');
      });
    },
  };
}
