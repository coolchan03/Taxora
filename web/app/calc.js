// Form 1040 from entered data: the desktop engine's form1040_from_data, nothing figured here.
import { rpc, h, field, fieldError, reveal, select, action, table, raw, warning } from "./ui.js";
import { sectionForm } from "./sections.js";

const STATUSES = [["single", "Single"], ["mfj", "Married filing jointly"], ["mfs", "Married filing separately"],
  ["hoh", "Head of household"], ["qss", "Qualifying surviving spouse"]];

export function resultView(result, captions) {
  const rows = Object.entries(result.form1040).sort((a, b) => parseInt(a[0]) - parseInt(b[0]) || a[0].localeCompare(b[0]))
    .map(([line, amount]) => [line, captions[line] || "", h("span", { class: "money", "data-line": line }, amount)]);
  const flagged = (result.trace && result.trace.unverified_forms) || [];
  return [
    h("h2", null, `Form 1040, tax year ${result.tax_year}`),
    h("p", { class: "note" }, "Calculation only. Not a filing-ready return."
      + (result.tax_year === 2026 ? " 2026 results are a review copy; 2026 instructions are not all published." : "")),
    ...flagged.map((w) => warning(`${w.header}: ${w.message}`)),
    Object.keys(result.overrides || {}).length ? warning("Entered amounts replaced figured ones on lines "
      + Object.keys(result.overrides).join(", ") + ".") : null,
    table(["Line", "Printed caption", "Amount"], rows),
    raw(result),
  ];
}

export async function calcView(root) {
  const year = select(["2025", "2024", "2026"], "2025", { name: "tax_year" });
  const status = select(STATUSES, "single", { name: "filing_status" });
  const itemized = h("input", { type: "checkbox", name: "itemized" });
  const line7 = h("input", { inputmode: "decimal", autocomplete: "off", name: "schedule_a_line7" });
  const line7Field = field("Schedule A line 7, state and local taxes", line7);
  line7Field.hidden = true;
  itemized.addEventListener("change", () => { line7Field.hidden = !itemized.checked; });
  const body = h("div", null);
  const kept = {};                                       // typed text stays when only the year changes
  let ticket = 0;
  const load = async () => {
    const mine = ++ticket;
    const taxYear = Number(year.value);
    const info = await rpc("form1040_screen", { year: taxYear });
    if (mine !== ticket) return;
    const inputs = {};
    const grid = h("div", { class: "grid" }, info.entered.map(([key, line, caption]) => {
      inputs[key] = h("input", { inputmode: "decimal", autocomplete: "off", name: `line_${key}`, value: kept[key] || "" });
      inputs[key].addEventListener("input", () => { kept[key] = inputs[key].value; fieldError(inputs[key], ""); });
      return field(`${line}. ${caption}`, inputs[key], key === "7a" ? "Leave blank when Schedule D is entered below." : null);
    }));
    const schedules = sectionForm(info.sections, { open: 0, values: kept.schedules, onInput: () => { kept.schedules = schedules.values(); } });
    const advanced = h("textarea", { rows: "6", spellcheck: "false", name: "advanced", placeholder: "{}" });
    const out = h("div", { id: "calc-out", "aria-live": "polite" });
    const button = action(h("button", { type: "button", class: "primary", id: "calc-run" }, "Calculate Form 1040"), out, async () => {
      let extra = {};
      if (advanced.value.trim()) {
        try { extra = JSON.parse(advanced.value); }
        catch { throw new Error("Other worksheets: the text is not valid JSON."); }
      }
      const lines = Object.fromEntries(info.zero.map((k) => [k, "0"]));
      const missing = [];
      for (const [key, input] of Object.entries(inputs)) {
        fieldError(input, "");
        if (input.value.trim()) lines[key] = input.value.trim();
        else if (key !== "7a" && !(key === "12e" && extra.schedule_a) && !(extra.lines || {})[key]) missing.push(input);
      }
      missing.forEach((input) => fieldError(input, "Enter an amount; type 0 where there is none."));
      if (missing.length) {
        reveal(missing[0]);
        throw new Error(`${missing.length} ${missing.length === 1 ? "line is" : "lines are"} blank. A blank is refused, never treated as zero.`);
      }
      const typed = schedules.values();
      const data = { ...extra, filing_status: status.value, tax_year: taxYear, itemized: itemized.checked, lines: { ...lines, ...(extra.lines || {}) } };
      if (Object.keys(typed.s1).length) {
        const pick = (want) => Object.fromEntries(Object.entries(typed.s1).filter(([k]) => info.part1.includes(k) === want));
        data.schedule1 = { ...extra.schedule1, part1: { ...extra.schedule1?.part1, ...pick(true) }, part2: { ...extra.schedule1?.part2, ...pick(false) } };
      }
      for (const [key, name] of [["s2", "schedule2"], ["s3", "schedule3"]]) {
        if (typed[key] && Object.keys(typed[key]).length) data[name] = { ...extra[name], ...typed[key] };
      }
      if (itemized.checked && line7.value.trim()) data.schedule_a_line7 = line7.value.trim();
      const result = await rpc("compute_1040", { data });
      const applied = h("div", { "aria-live": "polite" });
      const copy = window.taxora.storage.ready && result.tax_year === 2025
        ? action(h("button", { type: "button", id: "apply-1040" }, "Put on the unlocked client's Form 1040 screen"), applied, async () => {
          const { unmapped } = await rpc("apply_1040", { data });
          return h("p", null, "Copied to the Form 1040 screen." + (unmapped.length ? ` Not placed: ${unmapped.join(", ")}.` : ""));
        }) : null;
      return [...resultView(result, info.captions), copy, applied];
    });
    body.replaceChildren(h("h2", null, `Form 1040 lines (${taxYear})`), grid, h("h2", null, "Schedules"),
      schedules.node, h("details", null, h("summary", null, "Other worksheets (JSON)"),
        field("Extra arguments for the engine", advanced,
          `Keys: ${info.advanced.join(", ")}. The same structure the desktop engine takes.`)),
      h("div", { class: "actions save-bar" }, button), out);
  };
  year.addEventListener("change", load);
  root.append(h("h1", null, "Form 1040 calculation"),
    h("p", null, "Enter every line; type 0 where there is none. A blank is refused, never treated as zero."),
    h("div", { class: "grid" }, field("Tax year", year), field("Filing status", status)),
    h("label", { class: "check" }, itemized, " This return itemizes"), line7Field, body);
  await load();
}
