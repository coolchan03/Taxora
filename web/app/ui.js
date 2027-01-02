// Small DOM helpers. Text always goes through textContent, never innerHTML.
const worker = new Worker(new URL("worker.js", import.meta.url), { type: "module" });
const waiting = new Map();
let seq = 0;

worker.onmessage = ({ data }) => {
  const entry = waiting.get(data.id);
  waiting.delete(data.id);
  if (data.error) entry.reject(new Error(data.error));
  else entry.resolve(data.value);
};
worker.onerror = (event) => {
  for (const entry of waiting.values()) entry.reject(new Error(event.message || "The engine stopped."));
  waiting.clear();
};

export function send(op, args) {
  return new Promise((resolve, reject) => {
    const id = ++seq;
    waiting.set(id, { resolve, reject });
    worker.postMessage({ id, op, args });
  });
}

// Whether the open return has changes that are not in a downloaded file yet.
// `typedReturn` is the same for the Form 1040 typed under Filing copies, which is a file of its own.
export const session = { unsaved: false, typedReturn: false };
const CHANGES = /^(save_screen|calculate_screen|apply_1040|grid_put|grid_paste|put_screen|save_section_g|k1_load|screens_2026_save|restore_revision|import_prior_year|approvals_approve|approvals_remove)$/;

// A refusal from the engine becomes an Error carrying the module's own words.
export async function rpc(name, params) {
  const reply = await send("call", { name, params });
  if (!reply.ok) {
    const error = new Error(reply.error);
    error.kind = reply.kind;
    throw error;
  }
  if (CHANGES.test(name)) session.unsaved = true;
  return reply.result;
}

export function h(tag, attrs, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs || {})) {
    if (value === null || value === undefined || value === false) continue;
    if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else if (key === "value") node.value = value;
    else node.setAttribute(key, value === true ? "" : value);
  }
  node.append(...children.flat().filter((c) => c !== null && c !== undefined && c !== false));
  return node;
}

let fieldId = 0;
export function field(label, control, help) {
  control.id = control.id || `f${++fieldId}`;
  return h("div", { class: "field" }, h("label", { for: control.id }, label), control,
    help ? h("small", null, help) : null);
}

// Error text beside its field, tied to it for screen readers. "" clears it.
export function fieldError(control, text) {
  const id = `${control.id}-error`;
  const old = document.getElementById(id) || control.parentElement?.querySelector(".error");
  if (old) old.remove();
  if (!text) { control.removeAttribute("aria-invalid"); control.removeAttribute("aria-describedby"); return; }
  if (!control.id) control.id = `f${++fieldId}`;
  control.setAttribute("aria-invalid", "true");
  control.setAttribute("aria-describedby", `${control.id}-error`);
  control.after(h("span", { class: "error", id: `${control.id}-error` }, text));
}

export function reveal(control) {
  if (!control) return;
  for (let node = control.parentElement; node; node = node.parentElement) if (node.tagName === "DETAILS") node.open = true;
  control.focus();
  control.scrollIntoView({ block: "center" });
}

export function select(options, value, attrs) {
  const node = h("select", attrs, options.map((o) => {
    const [v, text] = Array.isArray(o) ? o : [o, o];
    return h("option", { value: v }, text);
  }));
  if (value !== undefined) node.value = value;
  return node;
}

export const refusal = (error) => h("div", { class: "refusal", role: "alert" },
  h("strong", null, "Not calculated or not done"), h("p", null, error.message || String(error)));

export const warning = (text) => h("div", { class: "warning", role: "note" }, h("strong", null, "Unverified"), h("p", null, text));

export function toast(text) {
  const node = document.getElementById("toast");
  node.textContent = text;
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => (node.textContent = ""), 5000);
}

// Runs an action with the button disabled; errors are shown in `out`.
// `out` itself is not a live region: a long result table would be read aloud whole. A short line is announced instead.
export function action(button, out, fn) {
  out.removeAttribute("aria-live");
  button.addEventListener("click", async () => {
    button.disabled = true;
    button.setAttribute("aria-busy", "true");
    out.replaceChildren(h("p", { role: "status" }, "Working..."));
    document.getElementById("announce").textContent = "";
    try {
      const result = await fn();
      out.replaceChildren(...[result].flat().filter(Boolean));
      if (out.childNodes.length) document.getElementById("announce").textContent = `${button.textContent}: done. The result follows the button.`;
    } catch (error) {
      out.replaceChildren(refusal(error));
    } finally {
      button.disabled = false;
      button.removeAttribute("aria-busy");
    }
  });
  return button;
}

export const table = (head, rows) => h("div", { class: "scroll" }, h("table", null,
  h("thead", null, h("tr", null, head.map((t) => h("th", { scope: "col", class: t === "Amount" ? "num" : null }, t)))),
  h("tbody", null, rows.map((r) => h("tr", null, r.map((c) => h("td", null, c)))))));

export const raw = (value, label = "Full result and trace (JSON)") => h("details", null, h("summary", null, label),
  h("pre", { tabindex: "0" }, JSON.stringify(value, null, 1)));

// Read-only audit log of the open client: who did what, when, in order.
export function auditLog(label = "History (audit log)") {
  const out = h("div", { "aria-live": "polite", id: "audit-out" });
  const show = action(h("button", { type: "button", id: "show-audit" }, "Show history"), out, async () => {
    const rows = await rpc("audit");
    if (!rows.length) return h("p", null, "No history entries yet.");
    return table(["No.", "When (UTC)", "Who", "Action", "Detail"],
      rows.map((r) => [String(r.sequence), r.at, r.actor, r.action, r.detail]));
  });
  return h("details", { id: "audit-log" }, h("summary", null, label), h("div", { class: "actions" }, show), out);
}

const revisionTable = (rows) => table(["Revision", "Saved (UTC)", "Action"],
  rows.map((r) => [String(r.revision), r.saved_at, r.action]));

// Saved revisions of the open client and year. A restore adds a new revision; earlier ones stay in the history.
export function revisionHistory(label = "Saved revisions") {
  const out = h("div", { "aria-live": "polite", id: "revision-out" });
  const show = action(h("button", { type: "button", id: "show-revisions" }, "Show revisions"), out, async () => {
    const rows = await rpc("revisions");
    if (!rows.length) return h("p", null, "No saved revisions yet.");
    const pick = select(rows.map((r) => [String(r.revision), `Revision ${r.revision} (${r.action})`]).reverse(),
      String(rows[rows.length - 1].revision), { name: "revision" });
    const restore = action(h("button", { type: "button", id: "restore-revision" }, "Restore this revision"), out, async () => {
      const made = await rpc("restore_revision", { revision: Number(pick.value) });
      session.unsaved = true;
      return [h("p", { role: "status" }, `Restored revision ${made.restored_from} as revision ${made.revision}. Open the screens again to see the restored values.`),
        revisionTable(made.revisions)];
    });
    return [revisionTable(rows), h("div", { class: "actions" }, pick, restore),
      h("p", { class: "note" }, "A restore adds a new revision. Earlier revisions stay in the history.")];
  });
  return h("details", { id: "revision-log" }, h("summary", null, label),
    h("div", { class: "actions" }, show), out);
}

// A password box with a button to show what is typed.
export function passwordField(label, input, help) {
  const eye = h("button", { type: "button", "aria-pressed": "false", "aria-label": `Show ${label.toLowerCase()}` }, "Show");
  eye.addEventListener("click", () => {
    const show = input.type === "password";
    input.type = show ? "text" : "password";
    eye.textContent = show ? "Hide" : "Show";
    eye.setAttribute("aria-pressed", String(show));
  });
  const row = h("div", { class: "reveal" }, input, eye);
  input.id = input.id || `f${++fieldId}`;
  return h("div", { class: "field" }, h("label", { for: input.id }, label), row, help ? h("small", null, help) : null);
}
