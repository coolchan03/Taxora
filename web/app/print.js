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
  const rows = manifest.forms.map((f) => [f.form, `${f.first_page}-${f.last_page}`]);
  return [
    h("p", { role: "status" }, `${manifest.pages} pages. Review every page before use; this is not an e-file.`),
    manifest.warning ? h("p", { class: "warning" }, manifest.warning) : null,
    h("div", { class: "actions" },
      h("button", { type: "button", id: "save-pdf", onclick: () => saveFile(name, bytes, "application/pdf") }, "Save PDF"),
      window.TaxoraAndroid ? h("button", { type: "button", onclick: () => printFile(name, bytes) }, "Print")
        : h("span", { class: "note" }, "To print, open the saved PDF in your PDF viewer.")),
    table(["Form", "Pages"], rows),
  ];
}

export async function printView(root) {
  const state = window.taxora.storage;
  root.append(h("h1", null, "Print"));
  if (!state.ready) return root.append(refusal(new Error(state.reason)));
  const { open } = await rpc("list_clients");
  if (!open) return root.append(h("p", null, "Unlock a client first. ", h("a", { href: "#clients" }, "Go to Clients")));
  const data = await rpc("print_choices");
  const boxes = data.forms.map((f) => {
    const box = h("input", { type: "checkbox", name: `print_${f.form}` });
    box.checked = true;
    return { ...f, box };
  });
  const copy = select(["client", "government", "preparer"], "client", { name: "copy" });
  const out = h("div", { id: "print-out", "aria-live": "polite" });
  const button = action(h("button", { type: "button", class: "primary", id: "make-pdf" }, "Make PDF"), out, async () => {
    const chosen = boxes.filter((b) => b.box.checked);
    await loadForms("2025", chosen.map((b) => b.file));
    const made = await rpc("print_return", { forms: chosen.map((b) => b.form), copy: copy.value });
    return pdfResult(made.path, `taxora-2025-${copy.value}.pdf`, made.manifest);
  });
  root.append(h("p", null, `${open.number} ${open.name}, tax year 2025. Only forms with saved entries are listed.`),
    boxes.length ? h("div", null, boxes.map((b) => h("label", { class: "check" }, b.box, " " + b.title)), field("Copy", copy),
      h("div", { class: "actions" }, button), out) : h("p", null, "No form has saved entries yet. ", h("a", { href: "#entry" }, "Enter values")));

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
