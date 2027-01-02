import { rpc, send, h, field, passwordField, select, action, refusal, toast, auditLog, revisionHistory } from "./ui.js";
import { saveFile } from "./files.js";
import { clearDrafts } from "./entry.js";

const password = (autocomplete) => h("input", { type: "password", autocomplete, autocapitalize: "off", spellcheck: "false" });
const text = (name) => h("input", { name, autocomplete: "off" });
const go = (hash) => { if (location.hash === hash) dispatchEvent(new HashChangeEvent("hashchange")); else location.hash = hash; };

// Labels are the user's own reminder for a locked file. They are not encrypted.
const LABELS = "taxora-labels";
const labels = () => JSON.parse(localStorage.getItem(LABELS) || "{}");
function setLabel(file, label) {
  const all = labels();
  if (label) all[file] = label; else delete all[file];
  localStorage.setItem(LABELS, JSON.stringify(all));
}

export async function clientsView(root) {
  const state = window.taxora.storage;
  root.append(h("h1", null, "Clients"));
  if (!state.ready) return root.append(refusal(new Error(state.reason)));
  const data = await rpc("list_clients");
  if (data.open) root.append(openCard(data.open));
  root.append(h("p", { class: "note" }, "Client files are encrypted with your password (AES-256-GCM, scrypt) and stay on "
    + "this device. There is no password recovery, and clearing the app's or site's data deletes them: export a copy of "
    + "each client." + (state.persisted ? "" : " Storage is not marked permanent here; export regularly.")));

  const known = labels();
  const list = h("ul", { class: "list", id: "client-list" }, data.files.map((file) => {
    const secret = password("current-password");
    const out = h("div", { "aria-live": "polite" });
    const opened = data.open?.file === file;
    const title = opened ? `${data.open.number} ${data.open.name}` : known[file] || `Locked client ${file.slice(7, 13)}`;
    const unlock = action(h("button", { type: "submit", class: "primary" }, "Unlock"), out, async () => {
      await rpc("open_client", { file, password: secret.value });
      clearDrafts();
      go("#entry");
    });
    const remove = h("button", { type: "button", class: "danger", onclick: async () => {
      if (!confirm(`Delete ${title} from this device? This cannot be undone.`)) return;
      await rpc("delete_client", { file });
      setLabel(file, "");
      go("#clients");
    } }, "Delete");
    const exportButton = h("button", { type: "button", onclick: async () => {
      saveFile(file, await send("get", { path: `/home/pyodide/clients/${file}` }));
    } }, "Export encrypted file");
    return h("li", null, h("strong", null, title),
      h("form", { class: "actions", onsubmit: (e) => e.preventDefault() },
        opened ? h("span", { class: "note" }, "Unlocked now") : passwordField(`Password for ${title}`, secret),
        opened ? null : unlock, exportButton, h("span", { class: "grow" }), remove), out);
  }));
  root.append(h("h2", null, `On this device (${data.files.length})`), data.files.length ? list : h("p", null, "No clients yet."));

  const number = text("number"), code = text("code"), name = text("name"), label = text("label");
  const entity = select(data.entities, "1040", { name: "entity" });
  const first = password("new-password"), second = password("new-password");
  first.name = "password"; second.name = "password2";
  const real = h("input", { type: "checkbox", name: "real" });
  const out = h("div", { "aria-live": "polite" });
  const create = action(h("button", { type: "submit", class: "primary", id: "create-client" }, "Create client"), out, async () => {
    if (first.value !== second.value) throw new Error("The passwords do not match.");
    const made = await rpc("create_client", { number: number.value, code: code.value, name: name.value, entity: entity.value,
      password: first.value, real_data: real.checked });
    setLabel(made.file, label.value.trim());
    go("#entry");
  });
  root.append(h("h2", null, "New client"), h("form", { onsubmit: (e) => e.preventDefault() },
    h("div", { class: "grid" }, field("Client number", number), field("Client code", code), field("Client name", name),
      field("Return type", entity), passwordField("Password (8 or more characters)", first), passwordField("Repeat password", second),
      field("Label shown while locked (optional)", label, "Not encrypted. Do not put a name or number you need kept private.")),
    h("label", { class: "check" }, real, " Real taxpayer data (leave clear for practice data)"),
    h("div", { class: "actions" }, create), out));

  const file = h("input", { type: "file", name: "import" });
  const secret = password("current-password");
  secret.name = "import-password";
  const importLabel = text("import-label");
  const importOut = h("div", { "aria-live": "polite" });
  const keyFile = h("input", { type: "file", name: "import-key" });
  const importButton = action(h("button", { type: "submit" }, "Import"), importOut, async () => {
    if (!file.files[0]) throw new Error("Choose a file first.");
    const source = "/tmp/inbox/import.taxora";
    await send("put", { path: source, bytes: await file.files[0].arrayBuffer() });
    let keyPath = "";
    if (keyFile.files[0]) {
      keyPath = "/tmp/inbox/import.key";
      await send("put", { path: keyPath, bytes: await keyFile.files[0].arrayBuffer() });
    }
    const made = await rpc("import_client", { source, password: secret.value, key_file: keyPath });
    setLabel(made, importLabel.value.trim());
    go("#clients");
    toast("Client imported and stored encrypted.");
  });
  root.append(h("h2", null, "Import from the desktop app"), h("form", { onsubmit: (e) => e.preventDefault() },
    h("div", { class: "grid" }, field("Client file (.taxora) or password backup", file),
      passwordField("Its password, or a new one if the file is not encrypted", secret),
      field("Key file (only for a backup made with one)", keyFile),
      field("Label shown while locked (optional)", importLabel, "The label is not in the file, so type it again here. Not encrypted.")),
    h("div", { class: "actions" }, importButton), importOut));
}

function openCard(client) {
  const current = password("current-password"), next = password("new-password");
  current.name = "current-password"; next.name = "new-password";
  const out = h("div", { "aria-live": "polite" });
  return h("section", { class: "card", id: "open-client" },
    h("p", null, `Unlocked: ${client.number} ${client.name} (${client.entity})${client.synthetic ? ", practice data" : ""}`),
    h("div", { class: "actions" },
      h("a", { href: "#entry" }, "Open entry screens"),
      h("button", { type: "button", onclick: async () => { await rpc("lock"); clearDrafts(); go("#clients"); } }, "Lock")),
    h("details", null, h("summary", null, "Change password"),
      h("div", { class: "grid" }, passwordField("Current password", current), passwordField("New password", next)),
      action(h("button", { type: "button" }, "Change"), out, async () => {
        await rpc("change_password", { current: current.value, new: next.value });
        current.value = next.value = "";
        return h("p", null, "Password changed. Earlier exported copies still open with the old one.");
      }), out),
    auditLog(), revisionHistory());
}
