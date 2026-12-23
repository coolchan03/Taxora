import { rpc, h, field, select, action, refusal, warning, toast } from "./ui.js";

let current = "";  // form shown

export async function entryView(root) {
  const state = window.taxora.storage;
  root.append(h("h1", null, "Entry screens"));
  if (!state.ready) return root.append(refusal(new Error(state.reason)));
  const { open } = await rpc("list_clients");
  if (!open) return root.append(h("p", null, "Unlock or create a client first. ", h("a", { href: "#clients" }, "Go to Clients")));
  const forms = await rpc("screen_list");
  if (!forms.some((f) => f.form === current)) current = open.primary;
  const picker = select(forms.map((f) => [f.form, f.title]), current, { name: "form" });
  const body = h("div", null);
  const load = async () => {
    current = picker.value;
    body.replaceChildren(h("p", { role: "status" }, "Loading..."));
    try { body.replaceChildren(screenView(await rpc("screen", { form: current }))); }
    catch (error) { body.replaceChildren(refusal(error)); }
  };
  picker.addEventListener("change", load);
  root.append(h("p", null, `${open.number} ${open.name}, tax year 2025. `, h("a", { href: "#clients" }, "Lock or switch")),
    field(`Form or schedule (${forms.length} with checked field maps)`, picker), body);
  await load();
}

function screenView(data) {
  const inputs = {};
  const dirty = new Set();
  const problems = h("div", { "aria-live": "polite" });
  const showProblems = (list) => problems.replaceChildren(...list.map((p) => refusal(new Error(p))));
  const fill = (values) => {
    for (const [name, input] of Object.entries(inputs)) {
      if (input.type === "checkbox") input.checked = values[name] === "X";
      else input.value = values[name] || "";
    }
    dirty.clear();
  };
  const changes = () => Object.fromEntries([...dirty].map((n) => [n, inputs[n].type === "checkbox"
    ? (inputs[n].checked ? "X" : "") : inputs[n].value]));

  const sections = data.sections.map((section, index) => h("details", { open: index === 0 || null },
    h("summary", null, `${section.title} (${section.fields.length})`),
    h("div", { class: "grid" }, section.fields.map((f) => {
      const input = f.kind === "choice" ? h("input", { type: "checkbox" })
        : h("input", { inputmode: f.kind === "money" ? "decimal" : "text", autocomplete: "off" });
      input.name = f.name;
      input.addEventListener("input", () => dirty.add(f.name));
      inputs[f.name] = input;
      const label = /^(w|cb)\d+$/.test(f.line) ? f.label : `${f.line}. ${f.label}`;
      return f.kind === "choice" ? h("label", { class: "check" }, input, " " + label) : field(label, input);
    }))));

  const out = h("div", { "aria-live": "polite" });
  const save = action(h("button", { type: "button", class: "primary", id: "save-screen" }, "Save"), out, async () => {
    const saved = await rpc("save_screen", { form: data.form, values: changes() });
    fill(saved.values);
    showProblems(saved.problems);
    toast("Saved, encrypted, on this device.");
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
      showProblems(result.problems);
      return h("p", null, "Calculated."
        + (result.unmapped.length ? ` Not placed on the screen: ${result.unmapped.join(", ")}.` : ""));
    });
    calc = h("details", null, h("summary", null, "Calculate this form"), h("p", { class: "note" }, data.calc.scope),
      h("div", { class: "grid" }, questions), h("label", { class: "check" }, reviewed, " I reviewed the entries"), button);
  }
  fill(data.values);
  showProblems(data.problems);
  return h("div", null, h("h2", null, data.title),
    warning("Line captions are read from the official PDF by machine or typed by hand and are only a reading aid; "
      + "the line number and the official form govern. No screen here makes a filing-ready return."),
    problems, sections, calc, h("div", { class: "actions" }, save), out);
}
