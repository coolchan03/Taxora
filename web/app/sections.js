import { h, field, select } from "./ui.js";

// Entry fields described by Python ({key, title, fields, item}), folded by section. A section with `item` repeats.
export function sectionForm(sections, { values = {}, open = 1, onInput } = {}) {
  const readers = {};
  const control = (f, value) => {
    const input = f.kind === "check" ? h("input", { type: "checkbox" })
      : f.kind === "choice" ? select(f.choices.some(([v]) => v === "") ? f.choices : [["", ""], ...f.choices], value || "")
        : h("input", { value: value || "", autocomplete: "off", inputmode: f.kind === "money" ? "decimal" : "text", class: f.kind === "money" ? "num" : null });
    if (f.kind === "check") input.checked = value === "X";
    return input;
  };
  const group = (section, name, given, number) => {
    const inputs = {};
    const node = h("div", { class: "grid" }, section.fields.map((f) => {
      const input = inputs[f.name] = control(f, given[f.name]);
      input.name = `${name}_${f.name}`;
      input.addEventListener("input", () => { count(); onInput?.(); });
      if (f.kind !== "check") return field(f.label, input, f.help);
      return h("label", { class: "check" }, input, " " + f.label);
    }));
    const read = () => Object.fromEntries(Object.entries(inputs).map(([k, i]) => [k, i.type === "checkbox" ? (i.checked ? "X" : "") : i.value]).filter(([, v]) => v !== ""));
    return { node, read, first: () => Object.values(inputs)[0].focus() };
  };
  const counters = [];
  const count = () => counters.forEach((fn) => fn());
  const nodes = sections.map((section, index) => {
    const label = h("summary", null);
    let body;
    if (section.item) {
      let serial = 0;
      const rows = new Set();
      const holder = h("div", null);
      const add = (given = {}, focus = false) => {
        const made = group(section, `${section.key}_${serial++}`, given);
        const box = h("fieldset", null, h("legend", null, ""), made.node,
          h("button", { type: "button", class: "danger", onclick: () => { rows.delete(made); box.remove(); number(); count(); onInput?.(); adder.focus(); } }, `Remove this ${section.item}`));
        made.box = box;
        rows.add(made);
        holder.append(box);
        number();
        if (focus) made.first();
      };
      const number = () => [...rows].forEach((r, i) => { r.box.querySelector("legend").textContent = `${section.item[0].toUpperCase()}${section.item.slice(1)} ${i + 1}`; });
      const adder = h("button", { type: "button", "data-add": section.key, onclick: () => add({}, true) }, `Add ${section.item}`);
      (values[section.key] || []).forEach((v) => add(v));
      readers[section.key] = () => [...rows].map((r) => r.read()).filter((r) => Object.keys(r).length);
      body = h("div", null, holder, h("div", { class: "actions" }, adder));
    } else {
      const made = group(section, section.key, values[section.key] || {});
      readers[section.key] = made.read;
      body = made.node;
    }
    counters.push(() => {
      const got = readers[section.key]();
      const n = section.item ? got.length : Object.keys(got).length;
      label.textContent = section.title + (n ? ` (${n} entered)` : "");
    });
    return h("details", { open: index < open || null, "data-section": section.key }, label, body);
  });
  count();
  return { node: h("div", null, nodes), values: () => Object.fromEntries(Object.entries(readers).map(([k, read]) => [k, read()])) };
}
