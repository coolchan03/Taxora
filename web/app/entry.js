import { rpc, h, field, fieldError, reveal, select, action, refusal, warning, toast, table } from "./ui.js";
import { gridView } from "./grid.js";
import { previewPanel } from "./preview.js";
import { sectionForm } from "./sections.js";

let current = "";  // form shown
// Typed but unsaved values, kept in this page's memory while the user looks at another form or section.
const drafts = new Map();
const gridState = { dirty: false, flush: () => null };
export const clearDrafts = () => { plan = null; current = ""; drafts.clear(); gridState.dirty = false; gridState.flush = () => null; };
export const savedNote = () => (window.taxora.inSession
  ? "Kept in this page. Use Save on the Return screen to download your file." : "Saved, encrypted, on this device.");
export const hasDrafts = () => drafts.size > 0 || gridState.dirty;
// Everything typed goes into the return before it is written to a file or printed.
export async function flushDrafts() {
  await gridState.flush();
  for (const [form, values] of [...drafts]) {
    await rpc("save_screen", { form, values });
    drafts.delete(form);
  }
}
addEventListener("beforeunload", (event) => { if (drafts.size || gridState.dirty) event.preventDefault(); });
let previewOn = false;

// The one-person flow asks what happened this year and walks through only that.
const HAD = [["job", "A job (W-2)", ["grid:w2"]], ["business", "My own business or freelance work (1099-NEC)", ["grid:1099nec", "1040sc"]],
  ["retire", "A pension or retirement withdrawal (1099-R)", ["grid:1099r"]], ["interest", "Bank interest (1099-INT)", ["grid:1099int"]],
  ["dividends", "Dividends (1099-DIV)", ["grid:1099div"]], ["sales", "Sold stock, crypto or other assets", ["grid:8949"]],
  ["k1", "A partnership, S corporation or trust (K-1)", ["grid:k1p", "grid:k1s", "grid:k1t"]], ["rental", "Rental or royalty property", ["grid:rentals"]],
  ["farm", "A farm", ["1040sf"]], ["other", "Unemployment or other income", ["1040s1"]], ["itemize", "Mortgage interest, taxes paid or gifts to charity", ["1040sa"]],
  ["kids", "Children or other dependents", ["grid:dependents"]]];
let plan = null;   // {had: Set, asking: boolean}; in memory only, rebuilt from the sheets when a file is opened

function interview(root, grids) {
  const had = plan?.had || new Set(HAD.filter(([, , steps]) => steps.some((s) => grids.some((g) => `grid:${g.key}` === s && g.rows))).map(([k]) => k));
  const boxes = HAD.map(([key, title]) => {
    const box = h("input", { type: "checkbox", name: `had_${key}` });
    box.checked = had.has(key);
    return [key, box, h("label", { class: "check pick" }, box, " " + title)];
  });
  root.append(h("h2", null, "What did you have in 2025?"), h("p", { class: "note" }, "Choose all that apply. You can change this later."),
    h("div", { class: "picks" }, boxes.map(([, , node]) => node)),
    h("div", { class: "actions" }, h("button", { type: "button", class: "primary", id: "had-next", onclick: () => {
      plan = { had: new Set(boxes.filter(([, box]) => box.checked).map(([key]) => key)), asking: false };
      current = "";
      dispatchEvent(new HashChangeEvent("hashchange"));
    } }, "Continue")));
}

export async function entryView(root) {
  const state = window.taxora.storage;
  root.append(h("h1", null, "Entry screens"));
  if (!state.ready) return root.append(refusal(new Error(state.reason)));
  const { open } = await rpc("list_clients");
  if (!open) return root.append(h("p", null, "Start or open a return first. ", h("a", { href: window.taxora.home }, "Go there")));
  window.taxora.inSession = open.session;
  const forms = await rpc("screen_list");
  const grids = await rpc("grid_list");
  const guided = open.session && open.primary === "1040";
  if (guided && (!plan || plan.asking)) return interview(root, grids);
  if (!forms.some((f) => f.form === current) && !grids.some((g) => `grid:${g.key}` === current)) current = open.primary;
  const option = (value, title) => h("option", { value }, title);
  const picker = h("select", { name: "form" },
    grids.length ? h("optgroup", { label: "Spreadsheet entry" }, grids.map((g) => option(`grid:${g.key}`, g.rows ? `${g.title} (${g.rows})` : g.title))) : null,
    h("optgroup", { label: "Forms and schedules" }, forms.map((f) => option(f.form, f.title))));
  picker.value = current;
  const body = h("div", { class: "entry-body" });
  const work = h("div", { class: "work" }, body);
  let panel = null;
  const toggle = h("button", { type: "button", id: "preview-toggle", "aria-pressed": "false" }, "Live preview");
  const setPreview = (on) => {
    previewOn = on;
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
    await gridState.flush();
    gridState.flush = () => null;
    current = picker.value;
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
          onDependents: () => openForm("grid:dependents"), onInput: () => panel && previewSoon(), onFocus: (name) => panel?.follow({ form: current, name }), onSaved: () => panel?.refresh(0) }));
      }
      follow();
    } catch (error) { body.replaceChildren(refusal(error)); }
    steps?.mark();
  };
  let soon = 0;
  const previewSoon = () => {
    clearTimeout(soon);
    const form = current;
    soon = setTimeout(async () => { await rpc("put_screen", { form, values: drafts.get(form) || {} }); panel?.refresh(0); }, 350);
  };
  picker.addEventListener("change", load);
  const steps = guided ? stepBar(["1040", ...HAD.filter(([key]) => plan.had.has(key)).flatMap(([, , list]) => list)], openForm,
    () => current, (value) => [...picker.options].find((o) => o.value === value)?.textContent.replace(/ \(\d+\)$/, "")) : null;
  root.append(h("p", null, open.session ? `Form ${open.primary}, tax year 2025. ` : `${open.number} ${open.name}, tax year 2025. `,
    h("a", { href: window.taxora.home, class: "link" }, open.session ? "Save or start over" : "Lock or switch")),
    steps?.node, h("div", { class: "pickbar" }, field(guided ? "Or go to any form" : "Form or schedule", picker), field("Find a line", finder), toggle), hits, work);
  await load();
  if (previewOn) setPreview(true);
}

function stepBar(list, openForm, at, title) {
  const name = (value) => (value === "1040" ? "About you" : title(value) || value);
  const buttons = list.map((value) => h("button", { type: "button", "data-step": value, onclick: () => openForm(value) }, name(value)));
  const move = (by) => { const i = list.indexOf(at()) + by; if (i >= list.length) location.hash = window.taxora.home; else openForm(list[Math.max(0, i)]); };
  const next = h("button", { type: "button", class: "primary", id: "step-next", onclick: () => move(1) }, "Next");
  const back = h("button", { type: "button", onclick: () => move(-1) }, "Back");
  const change = h("button", { type: "button", id: "had-change", onclick: () => { plan.asking = true; dispatchEvent(new HashChangeEvent("hashchange")); } }, "Change what I had");
  return { node: h("div", { class: "steps", role: "group", "aria-label": "Your steps" }, h("div", { class: "actions" }, buttons), h("div", { class: "actions" }, back, next, change)),
    mark: () => {
      buttons.forEach((b, i) => { if (list[i] === at()) b.setAttribute("aria-current", "step"); else b.removeAttribute("aria-current"); });
      next.textContent = list.indexOf(at()) === list.length - 1 ? "Finish and save" : "Next";
    } };
}

function screenView(data, { onInput, onFocus, onSaved, onDependents }) {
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
  const touched = (name, input) => {
    dirty.add(name);
    fieldError(input, "");
    drafts.set(data.form, changes());
    unsaved.textContent = "Not saved yet";
    onInput();
  };
  const fill = (values) => {
    for (const [name, input] of Object.entries(inputs)) {
      if (input.members) { if (name === input.name) input.value = input.members.find((m) => values[m]) || ""; continue; }
      if (input.type === "checkbox") input.checked = values[name] === "X";
      else input.value = values[name] || "";
    }
    dirty.clear();
    drafts.delete(data.form);
    unsaved.textContent = "";
  };
  const changes = () => Object.fromEntries([...dirty].flatMap((n) => (inputs[n].members
    ? inputs[n].members.map((m) => [m, inputs[n].value === m ? "X" : ""])
    : [[n, inputs[n].type === "checkbox" ? (inputs[n].checked ? "X" : "") : inputs[n].value]])));

  const sections = data.sections.map((section, index) => h("details", { open: (section.open ?? index === 0) || null },
    h("summary", null, `${section.title} (${section.fields.length})`),
    h("div", { class: "grid" }, section.fields.map((f) => {
      if (f.kind === "one") {
        const list = select([["", "Choose one"], ...f.options], "", { name: f.name });
        list.members = f.options.map(([m]) => m);
        list.addEventListener("change", () => touched(f.name, list));
        list.addEventListener("focus", () => onFocus(list.members[0]));
        inputs[f.name] = list;
        for (const m of list.members) inputs[m] = list; // problems are reported by the box's own name
        return field(f.label, list);
      }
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
    const saved = await rpc("save_screen", { form: data.form, values: changes() });
    fill(saved.values);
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
      const result = await rpc("calculate_screen", { form: data.form, values: changes(), reviewed: reviewed.checked,
        answers: Object.fromEntries(Object.entries(answers).map(([k, v]) => [k, v.value])) });
      fill(result.values);
      showProblems(result.problems, true);
      onSaved();
      return h("p", null, "Calculated."
        + (result.unmapped.length ? ` Not placed on the screen: ${result.unmapped.join(", ")}.` : ""));
    });
    calc = h("details", null, h("summary", null, "Calculate this form"), h("p", { class: "note" }, data.calc.scope),
      h("div", { class: "grid" }, questions), h("label", { class: "check" }, reviewed, " I reviewed the entries"), button);
  }
  const draft = drafts.get(data.form);
  fill(data.values);
  showProblems(data.problems);
  for (const [name, value] of Object.entries(draft || {})) {
    if (!inputs[name]) continue;
    if (inputs[name].members) { if (value) { inputs[name].value = name; touched(inputs[name].name, inputs[name]); } continue; }
    if (inputs[name].type === "checkbox") inputs[name].checked = value === "X"; else inputs[name].value = value;
    touched(name, inputs[name]);
  }
  const extra = data.form === "6765" ? sectionG(onSaved) : null;
  return h("div", null, h("h2", null, data.title),
    warning("Line captions are read from the official PDF by machine or typed by hand and are only a reading aid; "
      + "the line number and the official form govern. No screen here makes a filing-ready return."),
    data.dependents ? h("p", null, "Dependents are entered one row each. ",
      h("button", { type: "button", id: "add-dependents", onclick: () => onDependents() }, "Enter dependents")) : null,
    problems, sections, extra, calc, h("div", { class: "actions save-bar" }, save, unsaved), out);
}

// Form 6765 Section G: business components, figured by the same module as the desktop window.
function sectionG(onSaved) {
  const body = h("div", null, h("p", { role: "status" }, "Loading..."));
  const load = async () => {
    const data = await rpc("section_g");
    const form = sectionForm(data.sections, { values: data.values, open: 2, onInput: () => { reviewed.checked = false; note.textContent = "Not saved yet"; } });
    const reviewed = h("input", { type: "checkbox", name: "g_reviewed" });
    const note = h("span", { class: "note", role: "status" });
    const out = h("div", { "aria-live": "polite", id: "g-out" });
    const save = action(h("button", { type: "button", id: "save-g" }, "Save Section G"), out, async () => {
      const made = await rpc("save_section_g", { values: form.values(), reviewed: reviewed.checked });
      note.textContent = savedNote();
      onSaved();
      return [table(["Line", "Amount"], made.lines.map(([k, v]) => [k, h("span", { class: "money" }, v)])),
        made.excluded.length ? h("p", { class: "note" }, `No qualified expenses, so not listed on the form: ${made.excluded.join(", ")}.`) : null,
        made.attachment ? h("p", { class: "warning" }, "More than 15 rows: the rest go on an attachment sheet you prepare.") : null].filter(Boolean);
    });
    const clear = data.values.components.length ? h("button", { type: "button", class: "danger", onclick: async () => {
      if (!confirm("Remove every Section G component from this client?")) return;
      await rpc("save_section_g", { values: null, reviewed: false });
      onSaved();
      await load();
    } }, "Remove all of Section G") : null;
    body.replaceChildren(form.node, h("label", { class: "check" }, reviewed, " I have reviewed these components"),
      h("div", { class: "actions" }, save, clear || "", note), out);
  };
  load().catch((error) => body.replaceChildren(refusal(error)));
  return h("details", { id: "section-g" }, h("summary", null, "Section G: business components"), body);
}
