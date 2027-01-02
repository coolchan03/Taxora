// Runs the Python engine (Pyodide) off the page thread. Everything is loaded from this origin.
import { loadPyodide } from "./pyodide/pyodide.mjs";

let py, api, build;

async function get(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`Could not load ${url} (${response.status}).`);
  return response;
}

async function boot() {
  build = await (await get("build.json")).json();
  const base = new URL("pyodide/", self.location.href).href;
  py = await loadPyodide({ indexURL: base, env: { HOME: "/home/pyodide" } });
  await py.loadPackage(build.wheels.map((name) => base + name), { messageCallback: () => {} });
  py.unpackArchive(await (await get("app.zip")).arrayBuffer(), "zip", { extractDir: "/app" });
  py.runPython("import sys; sys.path.insert(0, '/app')");
  api = py.pyimport("taxora_web");
  py.pyimport("web_clients");
  py.pyimport("web_print");
  py.pyimport("web_years");
  py.pyimport("web_grids");
  py.pyimport("web_parity");
  py.pyimport("web_filing");
  py.pyimport("web_approvals");
  return { build, storage: await openStorage() };
}

const call = (name, params) => JSON.parse(api.call(name, JSON.stringify(params || {})));
function must(name, params) {
  const reply = call(name, params);
  if (!reply.ok) throw new Error(reply.error);
  return reply.result;
}

// ---- encrypted client files <-> IndexedDB ----
const CLIENTS = "/home/pyodide/clients";
let db = null;            // null when this tab may not write
const saved = new Map();  // file name -> sha256 already in IndexedDB

const done = (request) => new Promise((resolve, reject) => {
  request.onsuccess = () => resolve(request.result);
  request.onerror = () => reject(request.error);
});
const RECOVERY_STORE = "recovery";
const RECOVERY_KEY = "snapshot";
const DRAFT_STORE = "draft";
const DRAFT_KEY = "key";
const DRAFT_SNAPSHOT = "snapshot";
let recoveryNote = null;
let draftNote = null;

const b64 = (bytes) => btoa(String.fromCharCode(...new Uint8Array(bytes)));
const unb64 = (text) => Uint8Array.from(atob(text), (c) => c.charCodeAt(0));

async function readDraftMeta() {
  if (!db) return null;
  const tx = db.transaction(DRAFT_STORE, "readonly");
  return (await done(tx.objectStore(DRAFT_STORE).get(DRAFT_SNAPSHOT))) || null;
}

// The automatic draft uses a non-extractable AES-GCM key kept in IndexedDB. The
// worker encrypts before writing, so IndexedDB never contains plaintext return data.
async function draftKey(create) {
  if (!db) return null;
  let tx = db.transaction(DRAFT_STORE, "readonly");
  let key = await done(tx.objectStore(DRAFT_STORE).get(DRAFT_KEY));
  if (key || !create) return key || null;
  key = await crypto.subtle.generateKey({ name: "AES-GCM", length: 256 }, false, ["encrypt", "decrypt"]);
  tx = db.transaction(DRAFT_STORE, "readwrite");
  tx.objectStore(DRAFT_STORE).put(key, DRAFT_KEY);
  await new Promise((resolve, reject) => { tx.oncomplete = resolve; tx.onerror = tx.onabort = () => reject(tx.error || new Error("draft key was not saved")); });
  return key;
}

async function writeDraft(snapshot) {
  if (!db) return;
  if (!snapshot) {
    const tx = db.transaction(DRAFT_STORE, "readwrite");
    tx.objectStore(DRAFT_STORE).delete(DRAFT_SNAPSHOT);
    await new Promise((resolve, reject) => { tx.oncomplete = resolve; tx.onerror = tx.onabort = () => reject(tx.error || new Error("draft was not cleared")); });
    return;
  }
  const key = await draftKey(true);
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const body = await crypto.subtle.encrypt({ name: "AES-GCM", iv }, key,
    new TextEncoder().encode(JSON.stringify(snapshot)));
  const record = { iv: b64(iv), body: b64(body), savedAt: snapshot.savedAt,
                   title: snapshot.title, year: snapshot.year };
  const tx = db.transaction(DRAFT_STORE, "readwrite");
  tx.objectStore(DRAFT_STORE).put(record, DRAFT_SNAPSHOT);
  await new Promise((resolve, reject) => { tx.oncomplete = resolve; tx.onerror = tx.onabort = () => reject(tx.error || new Error("local draft was not saved")); });
}

async function readDraftPayload() {
  const record = await readDraftMeta();
  if (!record) return null;
  const key = await draftKey(false);
  if (!key) throw new Error("The local draft key is missing.");
  const plain = await crypto.subtle.decrypt({ name: "AES-GCM", iv: unb64(record.iv) }, key, unb64(record.body));
  return JSON.parse(new TextDecoder().decode(plain));
}

async function refreshDraft() {
  if (!db) return;
  const snap = call("draft_snapshot");
  if (!snap.ok) {
    draftNote = `Local draft was not updated (${snap.error}).`;
    return;
  }
  if (!snap.result) return;   // no open one-person session: keep an existing draft for resume
  try {
    await writeDraft(snap.result);
    draftNote = null;
  } catch (error) {
    draftNote = String(error && error.message || error);
  }
}

async function readRecovery() {
  if (!db) return null;
  const tx = db.transaction(RECOVERY_STORE, "readonly");
  return (await done(tx.objectStore(RECOVERY_STORE).get(RECOVERY_KEY))) || null;
}

async function writeRecovery(snapshot) {
  const tx = db.transaction(RECOVERY_STORE, "readwrite");
  const store = tx.objectStore(RECOVERY_STORE);
  if (snapshot) store.put(snapshot, RECOVERY_KEY); else store.delete(RECOVERY_KEY);
  await new Promise((resolve, reject) => {
    tx.oncomplete = resolve;
    tx.onerror = tx.onabort = () => reject(new Error(`Recovery copy was not saved: ${tx.error?.message || "storage refused"}`));
  });
}

async function openStorage() {
  // One tab at a time: two tabs would overwrite each other's client files.
  const mine = !navigator.locks || await new Promise((resolve) => {
    navigator.locks.request("taxora-storage", { ifAvailable: true }, (lock) => {
      resolve(Boolean(lock));
      return lock ? new Promise(() => {}) : undefined;
    });
  });
  if (!mine) return { ready: false, reason: "Taxora is open in another tab or window. Close it, then reload this one." };
  try { must("self_test_crypto"); }
  catch (error) { return { ready: false, reason: `Encryption does not work in this browser, so no client data is stored: ${error.message}` }; }
  const request = indexedDB.open("taxora", 3);
  request.onupgradeneeded = () => {
    const idb = request.result;
    if (!idb.objectStoreNames.contains("files")) idb.createObjectStore("files");
    if (!idb.objectStoreNames.contains(RECOVERY_STORE)) idb.createObjectStore(RECOVERY_STORE);
    if (!idb.objectStoreNames.contains(DRAFT_STORE)) idb.createObjectStore(DRAFT_STORE);
  };
  db = await done(request);
  const store = db.transaction("files").objectStore("files");
  const [names, blobs] = await Promise.all([done(store.getAllKeys()), done(store.getAll())]);
  py.FS.mkdirTree(CLIENTS);
  names.forEach((name, i) => py.FS.writeFile(`${CLIENTS}/${name}`, blobs[i]));
  for (const file of must("stored_files")) saved.set(file.name, file.sha256);
  return { ready: true, persisted: navigator.storage?.persist ? await navigator.storage.persist() : false };
}

// Runs after every request, before the page is told it succeeded.
async function sync() {
  if (!db) return;
  const now = new Map(must("stored_files").map((f) => [f.name, f.sha256]));
  const changed = [...now].filter(([name, sha]) => saved.get(name) !== sha);
  const removed = [...saved.keys()].filter((name) => !now.has(name));
  if (!changed.length && !removed.length) return;
  const tx = db.transaction("files", "readwrite");
  const store = tx.objectStore("files");
  for (const [name] of changed) store.put(py.FS.readFile(`${CLIENTS}/${name}`), name);
  for (const name of removed) store.delete(name);
  await new Promise((resolve, reject) => {
    tx.oncomplete = resolve;
    tx.onabort = tx.onerror = () => reject(new Error(`Not saved on this device: ${tx.error?.message || "storage refused"}`));
  });
  saved.clear();
  for (const [name, sha] of now) saved.set(name, sha);
}

const CLIENT_METHODS = /^(list_clients|create_client|open_client|lock|delete_client|change_password|import_client|screen|save_screen|calculate_screen|apply_1040|audit|preparer|set_preparer|grid_list|grid_open|grid_put|grid_paste|put_screen|preview_forms|preview_page|preview_line|section_g|save_section_g|k1_read|k1_load|print_choices|print_return|screens_2026_saved|screens_2026_save|revisions|restore_revision|prior_year_opening|import_prior_year|recovery_state|recovery_enable|recovery_snapshot|recovery_restore|recovery_disable|draft_snapshot|draft_restore)$/;
// A different return replaces the session, so an older recovery copy or draft must not restore over it.
const REPLACES_RETURN = /^(start_return|open_saved|open_client|import_client|create_client|change_password|delete_client)$/;
// Requests that change saved return data refresh the recovery copy and automatic draft in the browser.
const MUTATING = /^(save_screen|calculate_screen|apply_1040|grid_put|grid_paste|put_screen|save_section_g|k1_load|screens_2026_save|save_file|set_preparer|restore_revision|import_prior_year|recovery_restore)$/;

async function afterCall(name) {
  if (REPLACES_RETURN.test(name)) {
    call("recovery_disable");
    recoveryNote = null;
    draftNote = null;
    await writeRecovery(null);
    await writeDraft(null);
    return;
  }
  if (!MUTATING.test(name) || !db) return;
  const snap = call("recovery_snapshot");
  if (!snap.ok) {
    // Never leave an older recovery copy that looks current: drop it and keep the reason for the page.
    recoveryNote = `Recovery copy was not updated (${snap.error}). It is now off.`;
    try { await writeRecovery(null); } catch { /* storage is already failing; the main result still stands */ }
  } else if (snap.result) {
    try {
      await writeRecovery(snap.result);
      recoveryNote = null;
    } catch (error) {
      recoveryNote = String(error && error.message || error);
    }
  }
  await refreshDraft();
}

const ops = {
  boot,
  async call({ name, params }) {
    if (CLIENT_METHODS.test(name) && !db) throw new Error("Client storage is not available in this window.");
    const reply = call(name, params);
    await sync();
    if (reply.ok) {
      try { await afterCall(name); } catch (error) { recoveryNote = String(error && error.message || error); }
    }
    return reply;
  },
  async draft_get() { return { snapshot: await readDraftMeta(), error: draftNote }; },
  async draft_resume() {
    const snapshot = await readDraftPayload();
    if (!snapshot) throw new Error("There is no local draft to resume.");
    const reply = call("draft_restore", { snapshot });
    if (!reply.ok) throw new Error(reply.error);
    await refreshDraft();
    return reply.result.summary;
  },
  async draft_delete() { await writeDraft(null); draftNote = null; },
  async recovery_get() { return { snapshot: await readRecovery(), error: recoveryNote }; },
  async recovery_put({ snapshot }) {
    if (!snapshot || snapshot.v !== 1) throw new Error("That is not a Taxora recovery copy.");
    await writeRecovery(snapshot);
    recoveryNote = null;
  },
  async recovery_delete() { await writeRecovery(null); recoveryNote = null; },
  // Canonical text exactly as Python wrote it, used to compare with the desktop result.
  raw: ({ name, params }) => api.call(name, JSON.stringify(params || {})),
  put({ path, bytes }) {
    py.FS.mkdirTree(path.slice(0, path.lastIndexOf("/")));
    py.FS.writeFile(path, new Uint8Array(bytes));
  },
  get: ({ path }) => py.FS.readFile(path),
};

let queue = Promise.resolve();
self.onmessage = ({ data: { id, op, args } }) => {
  queue = queue.then(async () => {
    try {
      self.postMessage({ id, value: await ops[op](args || {}) });
    } catch (error) {
      self.postMessage({ id, error: String(error && error.message || error) });
    }
  });
};
