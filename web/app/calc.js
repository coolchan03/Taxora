// Form 1040 from entered data: the desktop engine's form1040_from_data, nothing figured here.
import { rpc, h, field, select, action, table, raw, warning } from "./ui.js";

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
  const info = await rpc("form1040_fields");
  const year = select(["2025", "2024", "2026"], "2025", { name: "tax_year" });
  const status = select(STATUSES, "single", { name: "filing_status" });
  const itemized = h("input", { type: "checkbox", name: "itemized" });
  const line7 = h("input", { inputmode: "decimal", autocomplete: "off" });
  const inputs = {};
  const grid = h("div", { class: "grid" }, info.entered.map(([line, caption]) => {
    inputs[line] = h("input", { inputmode: "decimal", autocomplete: "off", name: `line_${line}` });
    return field(`${line}. ${caption}`, inputs[line]);
  }));
  const advanced = h("textarea", { rows: "6", spellcheck: "false", name: "advanced", placeholder: "{}" });
  const out = h("div", { id: "calc-out", "aria-live": "polite" });
  const button = action(h("button", { type: "button", class: "primary", id: "calc-run" }, "Calculate Form 1040"), out, async () => {
    let extra = {};
    if (advanced.value.trim()) {
      try { extra = JSON.parse(advanced.value); }
      catch { throw new Error("Schedules and worksheets: the text is not valid JSON."); }
    }
    const lines = {};
    for (const [line, input] of Object.entries(inputs)) {
      if (input.value.trim()) lines[line] = input.value.trim();
    }
    const data = { ...extra, filing_status: status.value, tax_year: Number(year.value), itemized: itemized.checked,
      lines: { ...lines, ...(extra.lines || {}) } };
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
  root.append(h("h1", null, "Form 1040 calculation"),
    h("p", null, "Enter every line; type 0 where there is none. A blank is refused, never treated as zero."),
    h("div", { class: "grid" }, field("Tax year", year), field("Filing status", status),
      field("Schedule A line 7 (only when itemizing)", line7)),
    h("label", { class: "check" }, itemized, " This return itemizes"),
    grid,
    h("details", null, h("summary", null, "Schedules and worksheets (JSON)"),
      field("Extra arguments for the engine", advanced,
        `Keys: ${info.advanced.join(", ")}. The same structure the desktop engine takes.`)),
    h("div", { class: "actions" }, button), out);
}
