import { rpc, h, select, refusal } from "./ui.js";
import { loadForms } from "./print.js";

// The live preview: the official pages filled by the engine and drawn by the pinned pdf.js, in memory only.
const ZOOMS = [1, 1.25, 1.5, 2, 3];
let library = null;
async function pdfjs() {
  if (!library) {
    library = await import("./pdfjs/pdf.min.mjs");
    library.GlobalWorkerOptions.workerSrc = new URL("pdfjs/pdf.worker.min.mjs", location.href).href;
  }
  return library;
}

export function previewPanel(onClose) {
  let form = null, sheet = 0, sheets = 1, page = 0, zoom = 0, target = null, doc = null, ticket = 0, timer = 0, busy = false, again = false;
  const canvas = h("canvas", { role: "img" });
  const outline = h("div", { class: "outline", hidden: true });
  const stage = h("div", { class: "stage" }, canvas, outline);
  const view = h("div", { class: "pages", tabindex: "0", role: "region", "aria-label": "Draft form page" }, stage);
  const message = h("div", { role: "status" });
  const picker = select([], undefined, { name: "preview-form", "aria-label": "Form to preview" });
  const where = h("span", { class: "note" });
  const button = (text, label, run) => h("button", { type: "button", "aria-label": label, onclick: run }, text);
  const back = button("Previous", "Previous page", () => turn(-1)), next = button("Next", "Next page", () => turn(1));
  const size = h("span", { class: "note" }, "100%");
  const node = h("aside", { class: "preview", "aria-label": "Draft preview" },
    h("div", { class: "actions" }, h("strong", null, "Draft preview"), h("span", { class: "warn" }, "Not for filing"), h("span", { class: "grow" }),
      h("button", { type: "button", onclick: onClose }, "Hide")),
    picker, h("div", { class: "actions" }, back, where, next, h("span", { class: "grow" }), button("-", "Zoom out", () => scale(-1)), size,
      button("+", "Zoom in", () => scale(1))), message, view);
  picker.addEventListener("change", () => show(picker.value));

  const scale = (step) => { zoom = Math.max(0, Math.min(ZOOMS.length - 1, zoom + step)); if (doc) paint(ticket); };
  function turn(step) {
    const to = page + step;
    if (to < 0 && sheet > 0) { sheet--; page = 0; refresh(0); }
    else if (to >= doc.numPages && sheet < sheets - 1) { sheet++; page = 0; refresh(0); }
    else if (to >= 0 && to < doc.numPages) { page = to; target = null; paint(ticket); }
  }
  function refresh(wait = 300) { clearTimeout(timer); timer = setTimeout(load, wait); }
  function show(name, at) {
    if (name !== form || (at && at.sheet !== sheet)) { sheet = at?.sheet || 0; page = 0; }
    form = name;
    target = at?.box ? at : null;
    if (at) page = at.page;
    refresh(60);
  }
  function refuse(text) {
    doc = null;
    view.hidden = true;                     // a refusal replaces the page; an older page is never left standing
    where.textContent = "No page";
    back.disabled = next.disabled = true;
    message.replaceChildren(h("p", { class: "warning" }, text));
  }
  // A non-blocking status, such as a failed preview update: the field edits stay where they are.
  function notice(text) {
    message.replaceChildren(h("p", { class: "warning", role: "status" }, text));
  }
  async function load() {
    if (busy) { again = true; return; }
    busy = true;
    const mine = ++ticket;
    try {
      const forms = await rpc("preview_forms");
      if (!forms.some((f) => f.form === form)) form = form || forms[0]?.form;
      picker.replaceChildren(...forms.map((f) => h("option", { value: f.form }, f.title)));
      picker.value = form;
      const found = forms.find((f) => f.form === form);
      if (!found) refuse(form ? "Nothing is entered on this form yet." : "Nothing is entered yet. The form pages appear here as you type.");
      else {
        await loadForms("2025", [found.file]);
        const made = await rpc("preview_page", { form, sheet });
        ({ sheet, sheets } = made);
        const lib = await pdfjs();
        const bytes = Uint8Array.from(atob(made.pdf), (c) => c.charCodeAt(0));
        const old = doc;
        doc = await lib.getDocument({ data: bytes, isEvalSupported: false, disableFontFace: true, useSystemFonts: false, standardFontDataUrl: new URL("pdfjs/standard_fonts/", location.href).href, useWasm: false }).promise;
        old?.destroy();
        await paint(mine);
      }
    } catch (error) { refuse(error.message || String(error)); }
    busy = false;
    if (again) { again = false; refresh(0); }
  }
  async function paint(mine) {
    if (!doc) return;
    page = Math.min(page, doc.numPages - 1);
    const sheetOf = await doc.getPage(page + 1);
    if (mine !== ticket) return;
    view.hidden = false;
    message.replaceChildren();
    const width = Math.max(240, view.clientWidth - 2) * ZOOMS[zoom];
    const plain = sheetOf.getViewport({ scale: 1 });
    const box = sheetOf.getViewport({ scale: (width / plain.width) * Math.min(2, devicePixelRatio || 1) });
    const fresh = document.createElement("canvas");
    fresh.width = box.width; fresh.height = box.height;
    const context = fresh.getContext("2d");
    await sheetOf.render({ canvasContext: context, canvas: fresh, viewport: box }).promise;
    if (mine !== ticket || !doc) return;
    context.save();
    context.translate(box.width / 2, box.height / 2);
    context.rotate(-Math.PI / 5);
    context.fillStyle = "rgba(146,64,14,.18)";
    context.textAlign = "center";
    context.font = `${box.width / 5}px sans-serif`;
    context.fillText("DRAFT", 0, 0);
    context.restore();
    canvas.width = box.width; canvas.height = box.height;
    canvas.getContext("2d").drawImage(fresh, 0, 0);
    const height = (width * plain.height) / plain.width;
    canvas.style.width = stage.style.width = `${width}px`;
    canvas.style.height = stage.style.height = `${height}px`;
    canvas.setAttribute("aria-label", `${picker.selectedOptions[0]?.textContent || form}, page ${page + 1}, draft`);
    outline.hidden = !(target && target.page === page);
    if (!outline.hidden) {
      const [x0, y0, x1, y1] = target.box;
      Object.assign(outline.style, { left: `${x0 * width - 3}px`, top: `${y0 * height - 3}px`, width: `${(x1 - x0) * width + 6}px`, height: `${(y1 - y0) * height + 6}px` });
      view.scrollTop = y0 * height - view.clientHeight / 2;
      view.scrollLeft = x0 * width - view.clientWidth / 2;
    }
    size.textContent = `${ZOOMS[zoom] * 100}%`;
    where.textContent = `Page ${page + 1} of ${doc.numPages}${sheets > 1 ? `, sheet ${sheet + 1} of ${sheets}` : ""}`;
    back.disabled = page === 0 && sheet === 0;
    next.disabled = page >= doc.numPages - 1 && sheet >= sheets - 1;
  }
  // Follows an entry to its printed line. params as in the engine's preview_line.
  async function follow(params) {
    try {
      let at = await rpc("preview_line", params);
      if (at && !at.box) {                    // the blank tells where the line is; fetch it once
        const of = (await rpc("preview_forms")).find((f) => f.form === at.form);
        if (of) { await loadForms("2025", [of.file]); at = await rpc("preview_line", params); }
      }
      if (at) show(at.form, at);
    } catch { /* the drawing itself reports a missing blank */ }
  }
  return { node, refresh, show, follow, notice, close: () => { ticket++; clearTimeout(timer); doc?.destroy(); } };
}
