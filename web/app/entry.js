import { rpc, h, field, fieldError, reveal, select, action, refusal, warning, toast, table } from "./ui.js";
import { gridView } from "./grid.js";
import { previewPanel } from "./preview.js";
import { sectionForm } from "./sections.js";

let current = "";  // form shown
let owner = "";    // which open return the memory drafts belong to
let draftRev = 0;
// Typed but unsaved values, kept in this page's memory while the user looks at another form or section.
// Each draft has its own revision, keyed by return + form, so a slow reply never deletes newer typing.
const drafts = new Map();
// The same for the 2026 screens (more.js): {screen: values} of the open return.
export const typed2026 = new Map();
const gridState = { dirty: false, flush: () => Promise.resolve() };
let sectionGDirty = false;
const formKey = (form) => `${owner}::${form}`;
export const clearDrafts = () => { drafts.clear(); typed2026.clear(); gridState.dirty = false; gridState.flush = () => Promise.resolve(); sectionGDirty = false; };
export const savedNote = () => (window.taxora.inSession
  ? "Kept in this page. Use Save on the Return screen to download your file." : "Saved, encrypted, on this device.");
export const hasDrafts = () => drafts.size > 0 || typed2026.size > 0 || gridState.dirty || sectionGDirty;
// Everything typed goes into the return before it is written to a file or printed.
export async function flushDrafts() {
  if (sectionGDirty) throw new Error("Section G has changes that are not saved. Open Form 6765 and click Save Section G first.");
  await gridState.flush();
  for (const [key, draft] of [...drafts]) {
    await rpc("save_screen", { form: draft.form, values: draft.values });
    if (drafts.get(key)?.rev === draft.rev) drafts.delete(key);
  }
  for (const [key, values] of [...typed2026]) {
    await rpc("screens_2026_save", { key, values });
    if (typed2026.get(key) === values) typed2026.delete(key);
  }
}
addEventListener("beforeunload", (event) => { if (hasDrafts()) event.preventDefault(); });
// Display preference only: the preview toggle and the last form per return are kept in this browser.
let previewOn = localStorage.getItem("taxora-preview") === "1";

export async function entryView(root) {
  const state = window.taxora.storage;
  root.append(h("h1", null, "Entry screens"));
  if (!state.ready) return root.append(refusal(new Error(state.reason)));
  const { open } = await rpc("list_clients");
  if (!open) return root.append(h("p", null, "Start or open a return first. ", h("a", { href: window.taxora.home }, "Go there")));
  window.taxora.inSession = open.session;
  const mine = open.file || "session";
  if (mine !== owner) { drafts.clear(); sectionGDirty = false; owner = mine; }   // drafts never cross returns
  const taxYear = open.year || "";
  const forms = await rpc("screen_list");
  const grids = await rpc("grid_list");
  const memoryKey = `taxora-last-form-${owner}`;
  const known = (value) => forms.some((f) => f.form === value) || grids.some((g) => `grid:${g.key}` === value);
  if (!known(current)) {
    let remembered = null;
    try { remembered = localStorage.getItem(memoryKey); } catch { /* private mode: no remembered form */ }
    current = remembered && known(remembered) ? remembered : open.primary;
  }
  const option = (value, title) => h("option", { value }, title);
  const picker = h("select", { name: "form" },
    grids.length ? h("optgroup", { label: "Spreadsheet entry" }, grids.map((g) => option(`grid:${g.key}`, g.rows ? `${g.title} (${g.rows})` : g.title))) : null,
    h("optgroup", { label: "Forms and schedules" }, forms.map((f) => option(f.form, f.capability?.level === "calculates_standalone" ? `${f.title} (calculates)` : f.title))));
  picker.value = current;
  const body = h("div", { class: "entry-body" });
  const work = h("div", { class: "work" }, body);
  let panel = null;
  const toggle = h("button", { type: "button", id: "preview-toggle", "aria-pressed": "false" }, "Live preview");
  const setPreview = (on) => {
    previewOn = on;
    try { localStorage.setItem("taxora-preview", on ? "1" : "0"); } catch { /* display preference only */ }
    toggle.setAttribute("aria-pressed", String(on));
    work.classList.toggle("split", on);
    panel?.close();
    panel?.node.remove();
    panel = on ? previewPanel(() => { setPreview(false); toggle.focus(); }) : null;
    if (panel) { work.append(panel.node); follow(); }
  };
  toggle.addEventListener("click", () => setPreview(!previewOn));
  const follow = () => {
    if (!panel) return;
    if (current.startsWith("grid:")) panel.follow({ key: current.slice(5), row: 0, part: gridFirst }).then(() => panel?.refresh(0));
    else panel.show(current);
  };
  let gridFirst = null;
  const openForm = async (form, target) => {
    picker.value = form;
    await load();
    if (target) reveal(body.querySelector(`[name="${CSS.escape(target)}"]`));
  };
  const hits = h("div", { "aria-live": "polite" });
  const finder = h("input", { type: "search", name: "find-line", autocomplete: "off", placeholder: "wages, W-2, social security" });
  let finding = 0;
  finder.addEventListener("input", () => {
    clearTimeout(finding);
    finding = setTimeout(async () => {
      const words = finder.value.trim();
      if (!words) return hits.replaceChildren();
      const found = await rpc("find_lines", { text: words });
      const sheets = grids.filter((g) => g.title.toLowerCase().includes(words.toLowerCase()));
      if (words !== finder.value.trim()) return;
      const pick = (label, form, target) => h("li", null, h("button", { type: "button", onclick: () => { finder.value = ""; hits.replaceChildren(); openForm(form, target); } }, label));
      hits.replaceChildren(found.length || sheets.length ? h("ul", { class: "hits" }, sheets.map((g) => pick(g.title, `grid:${g.key}`)),
        found.slice(0, 12).map((f) => pick(`${f.title}: ${f.label}`, f.form, f.field)))
        : h("p", { class: "note" }, `No line matches "${words}". Try a shorter word.`));
    }, 250);
  });
  const load = async () => {
    clearTimeout(soon);
    previewTicket += 1;
    try { await gridState.flush(); }
    catch (error) {
      picker.value = current;
      toast(`The grid could not be saved: ${error.message || error}. Your rows stay on screen.`);
      return;
    }
    gridState.flush = () => Promise.resolve();
    current = picker.value;
    try { localStorage.setItem(memoryKey, current); } catch { /* display preference only */ }
    body.replaceChildren(h("p", { role: "status" }, "Loading..."));
    try {
      if (current.startsWith("grid:")) {
        const data = await rpc("grid_open", { key: current.slice(5) });
        gridFirst = data.sections.flatMap((s) => s.parts).find((p) => p.col && p.kind === "money")?.id || data.sections[0].parts[0].id;
        const view = gridView(data, { state: gridState, onChange: () => panel?.refresh(),
          onPlace: (row, part) => panel?.follow({ key: data.key, row, part }),
          onJump: (form, name) => (panel ? panel.follow({ form, name }) : openForm(form, name)) });
        body.replaceChildren(view);
        view.ready();
      } else {
        body.replaceChildren(screenView(await rpc("screen", { form: current }), {
          onInput: () => previewSoon(), onFocus: (name) => panel?.follow({ form: current, name }), onSaved: () => panel?.refresh(0),
          onBeforeSave: () => { clearTimeout(soon); previewTicket += 1; } }));
      }
      follow();
    } catch (error) { body.replaceChildren(refusal(error)); }
  };
  let soon = 0, previewTicket = 0;
  // A failed or obsolete preview update never removes typed entries; it only reports "Preview unavailable".
  // An explicit Save or Calculate cancels the pending autosave so it cannot run after the save and mark the screen dirty again.
  const previewSoon = () => {
    clearTimeout(soon);
    const form = current;
    const mine = ++previewTicket;
    soon = setTimeout(async () => {
      if (mine !== previewTicket || form !== current) return;
      const draft = drafts.get(formKey(form));
      try {
        await rpc("put_screen", { form, values: draft?.values || {} });
        if (mine !== previewTicket || form !== current) return;
        panel?.refresh(0);
      } catch (error) {
        if (mine === previewTicket) panel?.notice(`Preview unavailable: ${error.message || error}. Your entries are kept.`);
      }
    }, 350);
  };
  picker.addEventListener("change", load);
  root.append(h("p", null, open.session ? `Form ${open.primary}, tax year ${taxYear}. ` : `${open.number} ${open.name}, tax year ${taxYear}. `,
    h("span", { class: "note" }, "Draft, not for filing. "),
    h("a", { href: window.taxora.home, class: "link" }, open.session ? "Save or start over" : "Lock or switch")),
    h("div", { class: "pickbar" }, field("Form or schedule", picker), field("Find a line", finder), toggle), hits, work);
  await load();
  if (previewOn) setPreview(true);
}

function screenView(data, { onInput, onFocus, onSaved, onBeforeSave }) {
  const inputs = {};
  const dirty = new Set();
  const unsaved = h("span", { class: "note", role: "status" });
  const problems = h("div", { class: "problems" });
  const showProblems = (list, focus) => {
    for (const input of Object.values(inputs)) fieldError(input, "");
    for (const p of list) if (inputs[p.field]) fieldError(inputs[p.field], `${p.message} ${p.fix}`);
    problems.replaceChildren(...(list.length ? [h("div", { class: "refusal", role: "group", tabindex: "-1" },
      h("strong", null, `${list.length} ${list.length === 1 ? "entry needs" : "entries need"} a correction`),
      ...list.map((p) => h("p", null, h("button", { type: "button", onclick: () => reveal(inputs[p.field]) }, `Line ${p.line}: ${p.message}`))))] : []));
    if (focus && list.length) problems.firstChild.focus();
  };
  const key = formKey(data.form);
  const touched = (name, input) => {
    dirty.add(name);
    fieldError(input, "");
    drafts.set(key, { form: data.form, rev: ++draftRev, values: changes() });
    unsaved.textContent = "Not saved yet";
    onInput();
  };
  const fill = (values) => {
    for (const [name, input] of Object.entries(inputs)) {
      if (input.type === "checkbox") input.checked = values[name] === "X";
      else input.value = values[name] || "";
    }
    dirty.clear();
    unsaved.textContent = "";
  };
  const changes = () => Object.fromEntries([...dirty].map((n) => [n, inputs[n].type === "checkbox"
    ? (inputs[n].checked ? "X" : "") : inputs[n].value]));

  const sections = data.sections.map((section, index) => h("details", { open: index === 0 || null },
    h("summary", null, `${section.title} (${section.fields.length})`),
    h("div", { class: "grid" }, section.fields.map((f) => {
      const input = f.kind === "choice" ? h("input", { type: "checkbox" })
        : h("input", { inputmode: f.kind === "money" ? "decimal" : "text", autocomplete: "off" });
      input.name = f.name;
      input.addEventListener("input", () => touched(f.name, input));
      input.addEventListener("focus", () => onFocus(f.name));
      inputs[f.name] = input;
      const label = /^(w|cb)\d+$/.test(f.line) || f.label.toLowerCase().startsWith(`line ${f.line}`.toLowerCase()) ? f.label : `${f.line}. ${f.label}`;
      return f.kind === "choice" ? h("label", { class: "check" }, input, " " + label) : field(label, input);
    }))));

  const out = h("div", { "aria-live": "polite" });
  const save = action(h("button", { type: "button", class: "primary", id: "save-screen" }, "Save"), out, async () => {
    onBeforeSave?.();
    const mine = drafts.get(key)?.rev ?? 0;
    const saved = await rpc("save_screen", { form: data.form, values: changes() });
    const held = drafts.get(key);
    if (held && held.rev !== mine) {          // newer typing during the save: keep it on screen and in memory
      showProblems(saved.problems, false);
      onSaved();
      toast("Saved the earlier entries. Newer typing is not saved yet.");
      return;
    }
    fill(saved.values);
    if (held) drafts.delete(key);
    showProblems(saved.problems, true);
    onSaved();
    toast(savedNote() + (saved.problems.length ? " Some entries need a correction." : ""));
  });

  let calc = null;
  if (data.calc) {
    const answers = {};
    const questions = data.calc.questions.map((q) => {
      answers[q.key] = q.kind === "choice" ? select(["", ...q.choices]) : q.kind === "yesno" ? select(["", "yes", "no"]) : h("input", {});
      answers[q.key].name = `q_${q.key}`;
      return field(q.label, answers[q.key]);
    });
    const reviewed = h("input", { type: "checkbox", name: "reviewed" });
    const button = action(h("button", { type: "button", id: "calculate-screen" }, "Calculate"), out, async () => {
      onBeforeSave?.();
      const mine = drafts.get(key)?.rev ?? 0;
      const result = await rpc("calculate_screen", { form: data.form, values: changes(), reviewed: reviewed.checked,
        answers: Object.fromEntries(Object.entries(answers).map(([k, v]) => [k, v.value])) });
      const held = drafts.get(key);
      if (held && held.rev !== mine) {
        showProblems(result.problems, false);
        onSaved();
        return h("p", null, "Calculated the entries that were on screen when you clicked. Newer typing is kept and not yet calculated.");
      }
      fill(result.values);
      if (held) drafts.delete(key);
      showProblems(result.problems, true);
      onSaved();
      return h("p", null, "Calculated."
        + (result.unmapped.length ? ` Not placed on the screen: ${result.unmapped.join(", ")}.` : ""));
    });
    calc = h("details", null, h("summary", null, "Calculate this form"), h("p", { class: "note" }, data.calc.scope),
      h("div", { class: "grid" }, questions), h("label", { class: "check" }, reviewed, " I reviewed the entries"), button);
  }
  const draft = drafts.get(key);
  fill(data.values);
  showProblems(data.problems);
  for (const [name, value] of Object.entries(draft?.values || {})) {
    if (!inputs[name]) continue;
    if (inputs[name].type === "checkbox") inputs[name].checked = value === "X"; else inputs[name].value = value;
    touched(name, inputs[name]);
  }
  const extra = data.form === "6765" ? sectionG(onSaved) : null;
  return h("div", null, h("h2", null, data.title),
    data.capability ? h("p", { class: "note", "data-capability": data.capability.level }, data.capability.label) : null,
    warning("Line captions are read from the official PDF by machine or typed by hand and are only a reading aid; "
      + "the line number and the official form govern. No screen here makes a filing-ready return."),
    problems, sections, extra, calc, h("div", { class: "actions save-bar" }, save, unsaved), out);
}

// Form 6765 Section G: business components, figured by the same module as the desktop window.
function sectionG(onSaved) {
  const body = h("div", null, h("p", { role: "status" }, "Loading..."));
  const load = async () => {
    const data = await rpc("section_g");
    sectionGDirty = false;
    const form = sectionForm(data.sections, { values: data.values, open: 2, onInput: () => {
      sectionGDirty = true;
      reviewed.checked = false;
      note.textContent = "Not saved yet";
    } });
    const reviewed = h("input", { type: "checkbox", name: "g_reviewed" });
    const note = h("span", { class: "note", role: "status" });
    const out = h("div", { "aria-live": "polite", id: "g-out" });
    const save = action(h("button", { type: "button", id: "save-g" }, "Save Section G"), out, async () => {
      const made = await rpc("save_section_g", { values: form.values(), reviewed: reviewed.checked });
      sectionGDirty = false;
      note.textContent = savedNote();
      onSaved();
      return [table(["Line", "Amount"], made.lines.map(([k, v]) => [k, h("span", { class: "money" }, v)])),
        made.excluded.length ? h("p", { class: "note" }, `No qualified expenses, so not listed on the form: ${made.excluded.join(", ")}.`) : null,
        made.attachment ? h("p", { class: "warning" }, "More than 15 rows: the rest go on an attachment sheet you prepare.") : null].filter(Boolean);
    });
    const clear = data.values.components.length ? h("button", { type: "button", class: "danger", onclick: async (event) => {
      if (!confirm("Remove every Section G component from this client?")) return;
      const button = event.currentTarget;
      button.disabled = true;
      try {
        await rpc("save_section_g", { values: null, reviewed: false });
        sectionGDirty = false;
        onSaved();
        await load();
      } catch (error) {
        out.replaceChildren(refusal(error));    // the entries on screen stay if the removal fails
      } finally {
        button.disabled = false;
      }
    } }, "Remove all of Section G") : null;
    body.replaceChildren(form.node, h("label", { class: "check" }, reviewed, " I have reviewed these components"),
      h("div", { class: "actions" }, save, clear || "", note), out);
  };
  load().catch((error) => body.replaceChildren(refusal(error)));
  return h("details", { id: "section-g" }, h("summary", null, "Section G: business components"), body);
}
