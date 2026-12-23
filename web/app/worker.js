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
  return { build };
}

const call = (name, params) => JSON.parse(api.call(name, JSON.stringify(params || {})));

const ops = {
  boot,
  call: ({ name, params }) => call(name, params),
  // Canonical text exactly as Python wrote it, used to compare with the desktop result.
  raw: ({ name, params }) => api.call(name, JSON.stringify(params || {})),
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
