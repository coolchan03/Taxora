// The web app is for one person: pick the year and return type, work, then save a file (password optional) and the PDF.
import { rpc, send, h, field, passwordField, select, action, refusal, session, auditLog, revisionHistory } from "./ui.js";
import { saveFile } from "./files.js";
import { clearDrafts, flushDrafts, hasDrafts } from "./entry.js";
import { makePdf } from "./print.js";

const TYPES = [["1040", "Individual (Form 1040)"], ["1065", "Partnership (Form 1065)"], ["1120", "Corporation (Form 1120)"],
  ["1120-S", "S corporation (Form 1120-S)"]];

addEventListener("beforeunload", (event) => { if (session.unsaved || session.typedReturn || hasDrafts()) event.preventDefault(); });
const mayReplace = () => !(session.unsaved || hasDrafts()) || confirm("The open return has changes that are not in a saved file. Discard them?");
const opened = () => { clearDrafts(); session.unsaved = false; location.hash = "#entry"; };
const when = (iso) => { const d = new Date(iso); return Number.isNaN(d.getTime()) ? "earlier" : d.toLocaleString(); };

export async function startView(root) {
  const state = window.taxora.storage;
  root.append(h("h1", null, "Your return"));
  if (!state.ready) return root.append(refusal(new Error(state.reason)));
  const data = await rpc("list_clients");
  const recovery = await send("recovery_get");
  const draft = await send("draft_get");
  if (data.open?.session) root.append(savePanel(data.open, recovery, await rpc("recovery_state")));
  else {
    if (draft.snapshot) root.append(draftCard(draft));
    if (recovery.snapshot) root.append(recoveryCard(recovery));
  }

  const year = select([["2025", "2025"]], "2025", { name: "year" });
  const type = select(TYPES, "1040", { name: "entity" });
  const out = h("div", { "aria-live": "polite" });
  const start = action(h("button", { type: "submit", class: "primary", id: "start-return" }, "Start"), out, async () => {
    if (!mayReplace()) return;
    if (draft.snapshot && !confirm("Starting a new return deletes the local draft in this browser. Continue?")) return;
    await rpc("start_return", { entity: type.value, year: year.value });
    opened();
  });
  root.append(h("h2", null, "Start a return"),
    h("p", { class: "note" }, "A local draft is kept encrypted in this browser automatically, so a reload or crash does not lose work. Resume it here after the page closes. It is not a backup file: download a file for your records."),
    h("form", { onsubmit: (e) => e.preventDefault() },
      h("div", { class: "grid" }, field("Tax year", year, "Entry and PDFs cover 2025. Other years have calculators under More."),
        field("Return type", type)),
      h("div", { class: "actions" }, start), out));

  const file = h("input", { type: "file", name: "saved-file", accept: ".taxora" });
  const secret = h("input", { type: "password", name: "saved-password", autocomplete: "current-password" });
  const openOut = h("div", { "aria-live": "polite" });
  const open = action(h("button", { type: "submit", id: "open-saved" }, "Open"), openOut, async () => {
    if (!file.files[0]) throw new Error("Choose a file first.");
    if (!mayReplace()) return;
    const source = "/tmp/inbox/saved.taxora";
    await send("put", { path: source, bytes: await file.files[0].arrayBuffer() });
    await rpc("open_saved", { source, password: secret.value });
    opened();
  });
  root.append(h("h2", null, "Open a saved file"), h("form", { onsubmit: (e) => e.preventDefault() },
    h("div", { class: "grid" }, field("Saved file (.taxora)", file), passwordField("Password, if the file has one", secret)),
    h("div", { class: "actions" }, open), openOut));
  if (data.files.length) {
    root.append(h("p", null, h("a", { href: "#clients", class: "link" }, `Returns stored in this browser by an earlier version (${data.files.length})`)));
  }
}

function draftCard(draft) {
  const snap = draft.snapshot;
  const out = h("div", { "aria-live": "polite", id: "draft-out" });
  const resume = action(h("button", { type: "submit", class: "primary", id: "resume-draft" }, "Resume unsaved return"), out, async () => {
    await send("draft_resume");
    clearDrafts();
    session.unsaved = true;
    location.hash = "#entry";
  });
  const discard = action(h("button", { type: "button", id: "discard-draft" }, "Discard draft"), out, async () => {
    await send("draft_delete");
    document.getElementById("draft-card")?.remove();
    return h("p", null, "Local draft discarded.");
  });
  return h("section", { class: "card", id: "draft-card" },
    h("h2", null, "Unsaved return in this browser"),
    h("p", null, `Found ${snap.title || "a return"} saved ${when(snap.savedAt)}.`),
    draft.error ? h("p", { class: "note", role: "alert" }, draft.error) : null,
    h("form", { onsubmit: (e) => e.preventDefault() }, h("div", { class: "actions" }, resume, discard), out),
    h("p", { class: "note" }, "The draft is encrypted in this browser and opens without a password on this device. It is not a backup file: download a file for your records. Clearing this browser's data deletes the draft."));
}

// An optional password-protected encrypted copy kept in this browser's IndexedDB (audit BUG-015).
function recoveryCard(recovery) {
  const snap = recovery.snapshot;
  const secret = h("input", { type: "password", name: "recovery-password", autocomplete: "current-password" });
  const out = h("div", { "aria-live": "polite", id: "recovery-out" });
  const recover = action(h("button", { type: "submit", class: "primary", id: "recovery-restore" }, "Recover return"), out, async () => {
    const made = await rpc("recovery_restore", { snapshot: snap, password: secret.value });
    secret.value = "";
    await send("recovery_put", { snapshot: made.snapshot });
    opened();
  });
  return h("section", { class: "card", id: "recovery-card" },
    h("h2", null, "Recovery copy in this browser"),
    h("p", null, `Found ${snap.title || "a return"} saved ${when(snap.savedAt)}. Type the recovery password to open it.`),
    recovery.error ? h("p", { class: "note", role: "alert" }, recovery.error) : null,
    h("form", { onsubmit: (e) => e.preventDefault() },
      h("div", { class: "grid" }, field("Recovery password", secret)),
      h("p", { class: "note" }, "The copy stays in this browser and is encrypted with your recovery password. A wrong password opens nothing. Starting or opening another return deletes it."),
      h("div", { class: "actions" }, recover), out));
}

function recoveryPanel(recovery, state) {
  const snap = recovery.snapshot;
  const secret = h("input", { type: "password", name: "recovery-password-new", autocomplete: "new-password" });
  const status = h("p", { class: "note", id: "recovery-status", role: "status" }, state.enabled
    ? `Recovery copy: on. Last updated ${when(snap?.savedAt)}.` : "Recovery copy: off.");
  const out = h("div", { "aria-live": "polite", id: "recovery-out" });
  const off = h("button", { type: "button", id: "recovery-off", hidden: !state.enabled, onclick: async () => {
    await rpc("recovery_disable");
    await send("recovery_delete");
    status.textContent = "Recovery copy: off. The copy in this browser is deleted.";
    off.hidden = true;
    form.hidden = false;
    out.replaceChildren();
  } }, "Turn off recovery copy");
  const enable = action(h("button", { type: "submit", class: "primary", id: "recovery-on" }, "Turn on recovery copy"), out, async () => {
    await flushDrafts();
    const made = await rpc("recovery_enable", { password: secret.value });
    secret.value = "";
    await send("recovery_put", { snapshot: made });
    status.textContent = `Recovery copy: on. Last updated ${when(made.savedAt)}.`;
    off.hidden = false;
    form.hidden = true;
    return h("p", null, "Recovery copy is on. It is protected with the password you typed and updated after each save.");
  });
  const form = h("form", { hidden: state.enabled || null, onsubmit: (e) => e.preventDefault() },
    h("div", { class: "grid" }, field("Recovery password (8 or more characters)", secret)),
    h("div", { class: "actions" }, enable));
  return h("section", { id: "recovery-panel" },
    h("h3", null, "Recovery copy in this browser (optional)"),
    h("p", { class: "note" }, "Keep a password-protected encrypted copy in this browser. It opens only with the recovery password. The automatic local draft already survives a reload; neither copy is a backup file: download a file for your records. Clearing this browser's data deletes both."),
    recovery.error ? h("p", { class: "note", role: "alert" }, recovery.error) : null,
    status, form, out, h("div", { class: "actions" }, off));
}

function savePanel(open, recovery, recoveryState) {
  const first = h("input", { type: "password", name: "save-password", autocomplete: "new-password" });
  const second = h("input", { type: "password", name: "save-password2", autocomplete: "new-password" });
  const out = h("div", { "aria-live": "polite", id: "save-out" });
  const backup = h("span", { class: "note", id: "backup-status", role: "status" },
    "Backup status: not yet saved to a file. A local encrypted draft is kept in this browser.");
  const download = action(h("button", { type: "button", class: "primary", id: "download-file" }, "Download file"), out, async () => {
    if (first.value !== second.value) throw new Error("The passwords do not match.");
    await flushDrafts();
    const made = await rpc("save_file", { password: first.value });
    saveFile(`my-2025-${open.primary}.taxora`, await send("get", { path: made.path }));
    session.unsaved = false;
    backup.textContent = "Backup status: file downloaded. A local draft remains in this browser until you start another return.";
    return h("p", null, first.value ? "File saved with your password. A lost password cannot be recovered."
      : "File saved without a password. Anyone who gets the file can read it.");
  });
  const pdfOut = h("div", { "aria-live": "polite", id: "pdf-out" });
  const pdf = action(h("button", { type: "button", id: "download-pdf" }, "Make PDF of the forms"), pdfOut, async () => {
    await flushDrafts();
    const { forms } = await rpc("print_choices");
    if (!forms.length) throw new Error("Nothing is entered yet, so there is nothing to print.");
    return makePdf(forms, "client");
  });
  const panel = h("div", { id: "save-panel", hidden: true },
    h("div", { class: "grid" }, passwordField("Password (optional, 8 or more characters)", first), passwordField("Repeat password", second)),
    h("p", { class: "note" }, "Leave both blank for no password. The PDF is never password protected. A PDF is a draft review copy, not a filing."),
    h("div", { class: "actions" }, download, pdf), backup, out, pdfOut);
  const show = h("button", { type: "button", class: "primary", id: "save-return", onclick: () => { panel.hidden = false; show.hidden = true; first.focus(); } }, "Save");
  return h("section", { class: "card", id: "open-return" }, h("p", null, `Open: Form ${open.primary}, tax year ${open.year || ""} (draft, not for filing)`),
    h("div", { class: "actions" }, h("a", { href: "#entry" }, "Go to entry"), show), panel,
    recoveryPanel(recovery, recoveryState), auditLog(), revisionHistory());
}
