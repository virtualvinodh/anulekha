// Where the projects are kept, for the Python in the browser (web/server.js): loaded whole into its memory at the
// start (/projects), then each file the server writes, deletes or moves is written back (webrun.changes()).
//   folder: anulekha serve's projects folder, through its /fs/ (storage the server keeps; times kept as written)
//   handle: a folder handle: the browser's own storage (OPFS) or a folder picked on this computer (Chrome, Edge); a
//           handle's files can't be given a time, so .anulekha-times.json keeps each file's own (the caches keyed by
//           a file's time hold across visits)
// Folders whose names start with a dot (.removed) are not loaded; nothing there is touched but what is written to it.

const TIMES = '.anulekha-times.json';

export function folderStore(site) {
  const fs = site + 'fs/';
  const ok = async r => { if (!r.ok) throw new Error(`${r.status} ${(await r.text()).slice(0, 200)}`); return r; };
  return {
    kind: 'folder',
    async load(W) {
      const r = await ok(await fetch(fs + 'load', { cache: 'no-store' }));
      W.load_zip(new Uint8Array(await r.arrayBuffer()));
    },
    async write(path, data, mtime) {
      await ok(await fetch(`${fs}file?p=${encodeURIComponent(path)}&mtime=${mtime}`, { method: 'PUT', body: data }));
    },
    async mkdir(path) { await ok(await fetch(`${fs}dir?p=${encodeURIComponent(path)}`, { method: 'PUT' })); },
    async remove(path) { await ok(await fetch(`${fs}file?p=${encodeURIComponent(path)}`, { method: 'DELETE' })); },
    async rmdir(path) { await ok(await fetch(`${fs}dir?p=${encodeURIComponent(path)}`, { method: 'DELETE' })); },
    async done() { },
  };
}

export function handleStore(root) {
  let times = {}, dirty = false;
  const dirOf = async (path, create) => {
    let d = root;
    const parts = path.split('/').filter(Boolean);
    const name = parts.pop();
    for (const p of parts) d = await d.getDirectoryHandle(p, { create });
    return [d, name];
  };
  async function walk(d, prefix, out) {
    for await (const [name, h] of d.entries()) {
      if (!prefix && name.startsWith('.')) continue;
      if (h.kind === 'file') out.push([prefix + name, h]);
      else { out.push([prefix + name + '/', null]); await walk(h, prefix + name + '/', out); }
    }
  }
  return {
    kind: 'handle',
    async load(W) {
      try { times = JSON.parse(await (await (await root.getFileHandle(TIMES)).getFile()).text()); } catch (e) { times = {}; }
      const found = [];
      await walk(root, '', found);
      const entries = [];
      for (const [path, h] of found) {
        if (!h) { entries.push([path, null, 0]); continue; }
        const f = await h.getFile();
        const t = times[path];
        const mtime = t && t[1] === f.lastModified && t[2] === f.size ? t[0] : f.lastModified;
        entries.push([path, new Uint8Array(await f.arrayBuffer()), mtime]);
      }
      W.load_entries(entries);
    },
    async write(path, data, mtime) {
      const [d, name] = await dirOf(path, true);
      const fh = await d.getFileHandle(name, { create: true });
      const w = await fh.createWritable();
      await w.write(data); await w.close();
      const f = await fh.getFile();
      times[path] = [mtime, f.lastModified, f.size]; dirty = true;
    },
    async mkdir(path) { await dirOf(path + '/x', true); },
    async remove(path) {
      try { const [d, name] = await dirOf(path, false); await d.removeEntry(name); } catch (e) { if (e.name !== 'NotFoundError') throw e; }
      if (path in times) { delete times[path]; dirty = true; }
    },
    async rmdir(path) {
      try { const [d, name] = await dirOf(path.replace(/\/$/, ''), false); await d.removeEntry(name); } catch (e) { /* not empty, or gone */ }
    },
    async done() {
      if (!dirty) return;
      const fh = await root.getFileHandle(TIMES, { create: true });
      const w = await fh.createWritable(); await w.write(JSON.stringify(times)); await w.close();
      dirty = false;
    },
  };
}
