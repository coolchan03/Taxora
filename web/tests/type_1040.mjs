/** Type web/tests/case_1040.json into the 1040 screen. Used by the browser test and the Android device test. */
export async function type1040(page, data) {
  await page.selectOption("[name=filing_status]", data.filing_status);
  for (const [line, value] of Object.entries(data.lines)) await page.fill(`[name=line_${line}]`, value);
  const { filing_status, tax_year, itemized, lines, ...extra } = structuredClone(data);
  await page.waitForSelector("text=Schedule 1");
  const typed = { s1: { ...extra.schedule1?.part1, ...extra.schedule1?.part2 }, s2: extra.schedule2 || {}, s3: extra.schedule3 || {} };
  for (const key of ["s1", "s2", "s3"]) {                 // Schedules 1 to 3 have entry fields; only the rest is typed as JSON
    if (!Object.keys(typed[key]).length) continue;
    await page.click(`[data-section=${key}] > summary`);
    for (const [line, value] of Object.entries(typed[key])) await page.fill(`[name="${key}_${line}"]`, value);
    if (key === "s1") { delete extra.schedule1.part1; delete extra.schedule1.part2; } else delete extra[{ s2: "schedule2", s3: "schedule3" }[key]];
  }
  if (extra.schedule1 && !Object.keys(extra.schedule1).length) delete extra.schedule1;
  await page.click("text=Other worksheets (JSON)");
  await page.fill("[name=advanced]", JSON.stringify(extra));
}
