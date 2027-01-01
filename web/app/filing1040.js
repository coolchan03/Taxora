// The typed Form 1040 filing copy. The questions come from taxora/individual_filing_form.py.
import { rpc, h, field, fieldError, reveal, select, action, session } from "./ui.js";
import { saveFile } from "./files.js";

// What is typed stays here while the app is open, so moving between screens loses nothing.
let kept = { fields: {}, tables: {} };

const shown = (when, answers) => !when.length || when.some(([path, value]) => answers[path] === value);

function control(f, values, changed) {
  const given = values[f.path] || "";
  let input;
  if (f.kind === "fact") {
    input = h("input", { type: "checkbox" });
    input.checked = given === "yes";
  } else if (f.choices.length) input = select([["", "Choose"], ...f.choices], given);
  else input = h("input", { autocomplete: "off", type: f.kind === "date" ? "date" : "text", value: given,
    inputmode: f.kind === "money" ? "decimal" : f.kind === "whole" ? "numeric" : null });
  input.name = f.path;
  const keep = () => {
    values[f.path] = f.kind === "fact" ? (input.checked ? "yes" : "") : input.value;
    fieldError(input, "");
    changed();
  };
  input.addEventListener("input", keep);
  const node = f.kind === "fact" ? h("div", { class: "wide" }, h("label", { class: "check" }, input, ` ${f.label}`))
    : field(f.label + (f.optional && f.kind === "text" ? " (if any)" : ""), input, f.help);
  return { f, input, node, values };
}

export async function form1040() {
  const screens = await rpc("filing_form");
  const root = h("div", { class: "detail", id: "form1040" }), out = h("div", { "aria-live": "polite", class: "form-out" });
  let live = [];   // every drawn control, with a test for whether it is on show

  const draw = () => {
    const parts = [];
    live = [];
    const refresh = () => { for (const part of parts) part(); };
    const changed = () => { session.typedReturn = true; refresh(); };
    const place = (f, values, visible) => {
      const made = control(f, values, changed);
      const on = () => visible() && shown(f.when, kept.fields);
      live.push({ ...made, on });
      parts.push(() => { made.node.hidden = !on(); });
      return made.node;
    };
    root.replaceChildren(...screens.map((s) => {
      const here = () => shown(s.when, kept.fields);
      const open = () => here() && (!s.gate || kept.fields[s.gate.path] === "yes");
      const box = h("fieldset", null, h("legend", null, s.title), s.note ? h("p", { class: "note" }, s.note) : null);
      if (s.gate) box.append(h("div", { class: "grid" }, place(s.gate, kept.fields, here)));
      const body = h("div", null, h("div", { class: "grid" }, s.fields.filter((f) => f.kind !== "fact").map((f) => place(f, kept.fields, open))));
      for (const t of s.tables) body.append(rows(t, open, place, refresh));
      const facts = s.fields.filter((f) => f.kind === "fact");
      if (facts.length) {
        body.append(h("p", { class: "note facts" }, "Check each statement that is true. Taxora can print this only when all of them are."),
          h("div", null, facts.map((f) => place(f, kept.fields, open))));
      }
      if (s === screens[screens.length - 1]) {
        body.append(h("div", { class: "actions" }, h("button", { type: "button", id: "rest-no", onclick: () => {
          for (const c of live.filter((c) => s.fields.includes(c.f) && !c.input.value)) {
            c.input.value = "no";
            c.input.dispatchEvent(new Event("input"));
          }
        } }, "Answer No to the ones left blank")));
      }
      box.append(body);
      parts.push(() => { box.hidden = !here(); body.hidden = !open(); });
      return box;
    }));
    refresh();
  };

  // A list with one fieldset for each row, such as dependents or sales.
  const rows = (t, open, place, refresh) => {
    const list = kept.tables[t.path] ||= [];
    const redraw = (focus) => {
      draw();
      (root.querySelector(focus) || root.querySelector(`[data-add="${t.path}"]`))?.focus();
    };
    const full = list.length >= t.limit;
    const add = h("button", { type: "button", "data-add": t.path, disabled: full, onclick: () => {
      list.push({});
      session.typedReturn = true;
      redraw(`[data-row="${t.path}-${list.length - 1}"] input, [data-row="${t.path}-${list.length - 1}"] select`);
    } }, t.add);
    return h("div", null, list.map((row, n) => h("fieldset", { "data-row": `${t.path}-${n}` }, h("legend", null, `${t.title} ${n + 1}`),
      h("div", { class: "grid" }, t.fields.map((f) => place(f, row, open))),
      h("div", { class: "actions" }, h("button", { type: "button", "aria-label": `Remove ${t.title.toLowerCase()} ${n + 1}`, onclick: () => {
        list.splice(n, 1);
        session.typedReturn = true;
        redraw(`[data-add="${t.path}"]`);
      } }, "Remove")))),
    h("div", { class: "actions" }, add, full ? h("span", { class: "note" }, `The form holds ${t.limit}.`) : null));
  };

  // The return file for what is typed. Marks every question still blank and goes to the first one.
  const text = async () => {
    const blank = live.filter((c) => c.on() && (c.f.kind === "fact" ? !c.input.checked : !c.f.optional && !c.input.value.trim()));
    for (const c of live) fieldError(c.input, "");
    for (const c of blank) fieldError(c.input, c.f.kind === "fact" ? "Taxora can't print the return unless this is true." : "Answer this.");
    if (blank.length) {
      reveal(blank[0].input);
      throw new Error(blank.length === 1 ? "One question still needs an answer. It is marked." : `${blank.length} questions still need an answer. They are marked.`);
    }
    return rpc("filing_form_text", { values: kept });
  };
  const load = async (content) => {
    kept = await rpc("filing_form_load", { text: content });
    session.typedReturn = false;
    draw();
  };
  const save = action(h("button", { type: "button", id: "save-return" }, "Save return file"), out, async () => {
    const made = await text();
    await saveFile("return-1040.json", new TextEncoder().encode(made), "application/json");
    session.typedReturn = false;
    return h("p", { role: "status" }, "Return file saved. Load it here to continue later. It holds SSNs, so keep it somewhere safe.");
  });
  const clear = h("button", { type: "button", id: "new-return", onclick: () => {
    if (session.typedReturn && !confirm("The typed return is not in a saved file. Discard it?")) return;
    kept = { fields: {}, tables: {} };
    session.typedReturn = false;
    out.replaceChildren();
    draw();
  } }, "Start a new return");
  draw();
  return { node: h("div", null, root, h("div", { class: "actions" }, save, clear), out), text, load };
}
