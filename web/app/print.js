import { rpc, send, h, field, select, action, refusal, table, toast } from "./ui.js";
import { saveFile, printFile } from "./files.js";

const loaded = new Set();

// Copies blank official forms from the app's own files into the engine; the engine checks each SHA-256.
export async function loadForms(year, files) {
  const index = Object.values(window.taxora.build.forms[year] || {});
  if (!index.length) throw new Error("This build does not include the official forms, so nothing can be printed.");
  for (const file of files) {
    if (loaded.has(year + file) || !index.includes(file)) continue;
    const response = await fetch(`forms/${year}/${file}`);
    if (!response.ok) throw new Error(`The blank form ${file} is not available offline yet. Connect once and try again.`);
    await send("put", { path: `/tmp/forms${year}/${file}`, bytes: await response.arrayBuffer() });
    loaded.add(year + file);
  }
}

export async function pdfResult(path, name, manifest) {
  const bytes = await send("get", { path });
  const rows = (manifest.forms || manifest.included).map((f) => [f.form || f.document, `${f.first_page}-${f.last_page}`]);
  const list = (title, items) => (items?.length ? [h("h2", null, title), h("ul", null, items.map((text) => h("li", null, text)))] : []);
  return [
    h("p", { role: "status" }, `${manifest.pages} pages. Review every page before use; this is not an e-file.`),
    manifest.warning ? h("p", { class: "warning" }, manifest.warning) : null,
    h("div", { class: "actions" },
      h("button", { type: "button", id: "save-pdf", onclick: () => saveFile(name, bytes, "application/pdf") }, "Save PDF"),
      window.TaxoraAndroid ? h("button", { type: "button", onclick: () => printFile(name, bytes) }, "Print")
        : h("span", { class: "note" }, "To print, open the saved PDF in your PDF viewer.")),
    table(["Form", "Pages"], rows),
    ...list("Not in this set", manifest.omitted?.map((o) => `${o.document}: ${o.why}`)),
    ...list("Still open", manifest.open_items),
  ];
}

// `forms` are rows from print_choices.
export async function makePdf(forms, copy) {
  await loadForms("2025", forms.map((f) => f.file));
  const made = await rpc("print_return", { forms: forms.map((f) => f.form), copy });
  return pdfResult(made.path, `taxora-2025-${copy}.pdf`, made.manifest);
}

export async function printView(root) {
  const state = window.taxora.storage;
  root.append(h("h1", null, "Print"));
  if (!state.ready) return root.append(refusal(new Error(state.reason)));
  const { open } = await rpc("list_clients");
  if (!open) return root.append(h("p", null, "Start or open a return first. ", h("a", { href: window.taxora.home }, "Go there")));
  const data = await rpc("print_choices");
  const boxes = data.forms.map((f) => {
    const box = h("input", { type: "checkbox", name: `print_${f.form}` });
    box.checked = true;
    return { ...f, box };
  });
  const copy = select([["client", "Client copy"], ["government", "Government copy"], ["preparer", "Preparer copy"]], "client", { name: "copy" });
  const out = h("div", { id: "print-out", "aria-live": "polite" });
  const button = action(h("button", { type: "button", class: "primary", id: "make-pdf" }, "Make PDF"), out, async () => {
    return makePdf(boxes.filter((b) => b.box.checked), copy.value);
  });
  root.append(h("p", null, `${open.session ? `Form ${open.primary}` : `${open.number} ${open.name}`}, tax year 2025. Only forms with saved entries are listed.`),
    boxes.length ? h("div", null, boxes.map((b) => h("label", { class: "check" }, b.box, " " + b.title)), field("Copy", copy),
      h("div", { class: "actions" }, button), out) : h("p", null, "No form has saved entries yet. ", h("a", { href: "#entry" }, "Enter values")));

  root.append(h("h2", null, "Schedule K-1s for partners and shareholders"), k1Loader());

  if (window.TaxoraAndroid || !("serviceWorker" in navigator)) return;
  const offline = h("div", { "aria-live": "polite" });
  root.append(h("h2", null, "Printing offline"),
    h("p", { class: "note" }, "Each blank form is kept for offline use once printed. Get all of them now to print anything offline."),
    action(h("button", { type: "button" }, "Get all forms for offline use"), offline, async () => {
      for (const [year, index] of Object.entries(window.taxora.build.forms)) {
        for (const file of Object.values(index)) await fetch(`forms/${year}/${file}`);
      }
      toast("All forms are stored.");
    }), offline);
}

// One K-1 per owner from an allocation workpaper; the engine figures nothing new here, it places the reviewed boxes.
function k1Loader() {
  const file = h("input", { type: "file", accept: "application/json,.json", name: "k1_file" });
  const body = h("div", null);
  file.addEventListener("change", async () => {
    if (!file.files[0]) return;
    try {
      const text = await file.files[0].text();
      const read = await rpc("k1_read", { text });
      const who = read.scorp ? "shareholder" : "partner";
      const ein = h("input", { name: "k1_ein", autocomplete: "off" }), entity = h("input", { name: "k1_entity", autocomplete: "off" });
      const inputs = {};
      const people = read.owners.map((owner, i) => {
        const tin = h("input", { name: `k1_${i}_tin`, autocomplete: "off" }), name = h("input", { name: `k1_${i}_name`, autocomplete: "off" }),
          extra = h("input", { name: `k1_${i}_extra`, autocomplete: "off", spellcheck: "false" });
        inputs[owner] = { tin, name, extra };
        return h("fieldset", null, h("legend", null, `${who[0].toUpperCase()}${who.slice(1)} ${owner}`),
          h("div", { class: "grid" }, field("E. SSN or TIN", tin), field(`${read.scorp ? "F1" : "F"}. Name, address, city, state and ZIP code`, name),
            field("Other items (optional)", extra, `key=value, separated by commas. Examples: ${read.help}`)),
          h("details", null, h("summary", null, `Amounts to check (${read.boxes[owner].length} boxes)`),
            table(["Box", "Amount"], read.boxes[owner].map(([box, amount]) => [box, h("span", { class: "money" }, amount)]))));
      });
      const reviewed = h("input", { type: "checkbox", name: "k1_reviewed" });
      const out = h("div", { "aria-live": "polite", id: "k1-out" });
      body.replaceChildren(h("div", { class: "grid" }, field("A. Entity's employer identification number", ein), field("B. Entity's name, address, city, state and ZIP code", entity)),
        ...people, h("label", { class: "check" }, reviewed, ` I reviewed the K-1 amounts of all ${read.owners.length} ${who}s`),
        h("div", { class: "actions" }, action(h("button", { type: "button", class: "primary", id: "k1-load" }, `Load ${read.owners.length} K-1s`), out, async () => {
          const made = await rpc("k1_load", { text, ein: ein.value, entity: entity.value, reviewed: reviewed.checked,
            owners: Object.fromEntries(Object.entries(inputs).map(([k, v]) => [k, Object.fromEntries(Object.entries(v).map(([n, i]) => [n, i.value]))])) });
          return h("p", null, `Loaded ${made.count} ${who} K-1s, one sheet each. `, h("button", { type: "button", onclick: () => dispatchEvent(new HashChangeEvent("hashchange")) }, "Show them in the print list"));
        })), out);
    } catch (error) { body.replaceChildren(refusal(error)); }
  });
  return h("div", null, field("Allocation workpaper (JSON) from Taxora", file, "Made by the partnership-allocation or scorp-allocation workpaper. Loading replaces K-1s loaded before."), body);
}
