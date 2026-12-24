// The web app is for one person: pick the year and return type, work, then save a file (password optional) and the PDF.
import { rpc, send, h, field, passwordField, select, action, refusal, session } from "./ui.js";
import { saveFile } from "./files.js";
import { clearDrafts, flushDrafts, hasDrafts } from "./entry.js";
import { makePdf } from "./print.js";

const TYPES = [["1040", "Individual (Form 1040)"], ["1065", "Partnership (Form 1065)"], ["1120", "Corporation (Form 1120)"],
  ["1120-S", "S corporation (Form 1120-S)"]];

addEventListener("beforeunload", (event) => { if (session.unsaved || hasDrafts()) event.preventDefault(); });
const mayReplace = () => !(session.unsaved || hasDrafts()) || confirm("The open return has changes that are not in a saved file. Discard them?");
const opened = () => { clearDrafts(); session.unsaved = false; location.hash = "#entry"; };

export async function startView(root) {
  const state = window.taxora.storage;
  root.append(h("h1", null, "Your return"));
  if (!state.ready) return root.append(refusal(new Error(state.reason)));
  const data = await rpc("list_clients");
  if (data.open?.session) root.append(savePanel(data.open));

  const year = select([["2025", "2025"]], "2025", { name: "year" });
  const type = select(TYPES, "1040", { name: "entity" });
  const out = h("div", { "aria-live": "polite" });
  const start = action(h("button", { type: "submit", class: "primary", id: "start-return" }, "Start"), out, async () => {
    if (!mayReplace()) return;
    await rpc("start_return", { entity: type.value, year: year.value });
    opened();
  });
  root.append(h("h2", null, "Start a return"),
    h("p", { class: "note" }, "Nothing is kept in this browser. Save your file before you close this page, or your work is lost."),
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

function savePanel(open) {
  const first = h("input", { type: "password", name: "save-password", autocomplete: "new-password" });
  const second = h("input", { type: "password", name: "save-password2", autocomplete: "new-password" });
  const out = h("div", { "aria-live": "polite", id: "save-out" });
  const download = action(h("button", { type: "button", class: "primary", id: "download-file" }, "Download file"), out, async () => {
    if (first.value !== second.value) throw new Error("The passwords do not match.");
    await flushDrafts();
    const made = await rpc("save_file", { password: first.value });
    saveFile(`my-2025-${open.primary}.taxora`, await send("get", { path: made.path }));
    session.unsaved = false;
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
    h("p", { class: "note" }, "Leave both blank for no password. The PDF is never password protected."),
    h("div", { class: "actions" }, download, pdf), out, pdfOut);
  const show = h("button", { type: "button", class: "primary", id: "save-return", onclick: () => { panel.hidden = false; show.hidden = true; first.focus(); } }, "Save");
  return h("section", { class: "card", id: "open-return" }, h("p", null, `Open: Form ${open.primary}, tax year 2025`),
    h("div", { class: "actions" }, h("a", { href: "#entry" }, "Go to entry"), show), panel);
}
