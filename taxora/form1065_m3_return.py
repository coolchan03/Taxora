"""Schedule M-3 (Form 1065) in the Form 1065 return: Part I, and Parts II and III or Schedule M-1.

Sources: Schedule M-3 (Form 1065) (Rev. December 2021) and its instructions (Rev. November 2023), pinned
as f1065sm3 and i1065sm3:
  - Part II line 26 column (a) must equal Part I line 11, and column (d) must equal Analysis of Net
    Income (Loss) per Return line 1 (`taxora/form1065_m3_part23.py`);
  - a partnership required to file Schedule M-3 with at least $50 million total assets at year end
    completes it entirely; one with less, or a voluntary filer, may complete Part I and Schedule M-1
    instead of Parts II and III, and then Schedule M-1 line 1 must equal Part I line 11 (Purpose of
    Schedule).
Whether Schedule M-3 is required (the four $10 million / $35 million / reportable entity partner tests) is
the preparer's answer; this module checks the schedule given.
"""
from decimal import Decimal

from taxora.form1065_m3 import part1_income_reconciliation
from taxora.form1065_m3_part23 import reconcile_parts2_3
from taxora.individual_payroll import guided
from taxora.money import money

FIFTY_MILLION = Decimal("50000000.00")


def _fail(line, message, fix):
    raise guided("Schedule M-3 (Form 1065)", line, message, fix)


def build(raw, *, analysis_line1, schedule_m1_line1, total_assets_end, tax_year=2025):
    """Schedule M-3 (Form 1065) (Rev. December 2021) Parts I-III with its Rev. November 2023 instructions,
    the revision for both 2024 and 2025 (the 2025 return references point to the same files)."""
    if tax_year not in (2024, 2025) or type(tax_year) is not int:
        _fail("tax year", "Schedule M-3 (Form 1065) is built for tax years 2024 and 2025.", "Use 2024 or 2025.")
    out = _build(raw, analysis_line1=analysis_line1, schedule_m1_line1=schedule_m1_line1,
                 total_assets_end=total_assets_end)
    for part in ("part1", "part2", "part3"):
        if type(out[part]) is dict and "tax_year" in out[part]:
            out[part] = dict(out[part], tax_year=tax_year)
    out["tax_year"] = tax_year
    return out


def _build(raw, *, analysis_line1, schedule_m1_line1, total_assets_end):
    if type(raw) is not dict or "part1" not in raw or set(raw) - {"part1", "part2", "part3"}:
        _fail("Parts I-III", "schedule_m3 needs part1, and part2 and part3 unless Schedule M-1 is completed instead.",
              "Give schedule_m3 with part1 (and part2 and part3).")
    try:
        p1 = part1_income_reconciliation(**raw["part1"])
    except (TypeError, ValueError) as exc:
        _fail("Part I", f"Part I: {exc}", "Correct the Part I input named in the message.")
    if ("part2" in raw) != ("part3" in raw):
        _fail("Parts II and III", "Give both Parts II and III, or neither.", "Add the missing part.")
    if "part2" not in raw:
        if money(str(total_assets_end)) >= FIFTY_MILLION:
            _fail("Parts II and III", "With total assets of $50 million or more at year end, Schedule M-3 is "
                  "completed entirely.", "Give Parts II and III.")
        if schedule_m1_line1 is None or money(str(schedule_m1_line1)) != p1["line11"]:
            _fail("Part I line 11", f"Schedule M-1 line 1 must equal Part I line 11 ({p1['line11']}) when "
                  "Schedule M-1 is completed instead of Parts II and III.", "Make Schedule M-1 line 1 equal it.")
        return {"part1": p1, "part2": None, "part3": None}
    try:
        p23 = reconcile_parts2_3(part2_rows=raw["part2"], part3_rows=raw["part3"],
                                 part1_line11=p1["line11"], analysis_line1=analysis_line1)
    except (TypeError, ValueError) as exc:
        _fail("Parts II and III", f"Parts II and III: {exc}", "Correct the row named in the message.")
    if not p23["reconciled"]:
        first = p23["diagnostics"][0]
        _fail(first.line, first.message, first.fix)
    return {"part1": p1, "part2": p23["part2"], "part3": p23["part3"]}
