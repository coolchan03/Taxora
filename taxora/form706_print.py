"""Draft text rendering for the reviewed Form 706 estate workpaper."""

from datetime import date
from decimal import Decimal

from taxora.diagnostics import DiagnosticError, make


class Form706PrintError(DiagnosticError):
    """Structured refusal for incomplete Form 706 draft output."""


CAPTIONS = {
    "gross_estate_total": ("gross estate", "Gross estate total"),
    "deductions_total": ("deductions", "Total deductions"),
    "adjusted_taxable_gifts": ("adjusted taxable gifts", "Adjusted taxable gifts"),
    "taxable_estate": ("taxable estate", "Taxable estate"),
    "taxable_base_before_credits": ("taxable base", "Taxable base before credits"),
}
TAX_LINES = {
    "1": "Gross estate", "2": "Allowable deductions", "3c": "Taxable estate before gifts",
    "4": "Adjusted taxable gifts", "5": "Taxable estate plus adjusted taxable gifts",
    "6": "Tax on line 5", "7": "Gift tax payable from Line 7 Worksheet",
    "8": "Line 6 less line 7", "9e": "Tentative tax on exclusion amount",
    "11": "Unified credit", "12": "Estate tax after unified credit",
    "17": "Other credits", "18": "Tax after credits", "20": "Total tax",
    "21": "Payments", "22": "Balance due", "23a": "Overpayment",
}


def _refused(line, message, fix):
    raise Form706PrintError(make("blocker", "Form 706", line, message, fix))


def _amount(line, value):
    try:
        return f"{Decimal(value):,.2f}"
    except Exception:
        _refused(line, "Form 706 draft result contains an invalid amount.",
                 "Recalculate the reviewed Form 706 workpaper before printing.")


def render(result, *, fileable=False):
    if not isinstance(result, dict) or result.get("tax_year") != 2025:
        _refused("result", "A reviewed 2025 Form 706 result is required.",
                 "Provide the result from the reviewed 2025 Form 706 calculation.")
    for key in CAPTIONS:
        if key not in result:
            _refused(key, "Reviewed Form 706 result is incomplete.",
                     "Recalculate the reviewed Form 706 workpaper before printing.")
    try:
        gross = Decimal(result["gross_estate_total"])
        deductions = Decimal(result["deductions_total"])
        gifts = Decimal(result["adjusted_taxable_gifts"])
        taxable_estate = Decimal(result["taxable_estate"])
        taxable_base = Decimal(result["taxable_base_before_credits"])
    except Exception:
        _refused("result", "Reviewed Form 706 totals contain an invalid amount.",
                 "Recalculate the reviewed Form 706 workpaper before printing.")
    if taxable_estate != max(gross - deductions, Decimal("0.00")):
        _refused("taxable estate", "Form 706 taxable estate does not reconcile to gross estate less deductions.",
                 "Reconcile gross estate, deductions, and taxable estate before printing.")
    if taxable_base != taxable_estate + gifts:
        _refused("taxable base", "Form 706 taxable base does not reconcile to taxable estate plus adjusted taxable gifts.",
                 "Reconcile taxable estate, adjusted taxable gifts, and taxable base before printing.")
    out = [] if fileable else ["DRAFT - NOT FOR FILING. Reviewed Form 706 summary."]
    out += ["Form 706 (2025) - Estate and taxable-estate workpaper", "-" * 88]
    for key, (line, caption) in CAPTIONS.items():
        out.append(f"  {caption:<42} {_amount(line, result[key]):>18}")
    estate_tax = result.get("estate_tax")
    if estate_tax is not None:
        if not isinstance(estate_tax, dict) or any(line not in estate_tax for line in TAX_LINES):
            _refused("Part II", "Form 706 draft tax calculation is incomplete.",
                     "Recalculate Part II before printing the reviewed draft summary.")
        out += ["", "Part II tax calculation"]
        for line, caption in TAX_LINES.items():
            out.append(f"  Line {line:<4} {caption:<40} {_amount(line, estate_tax[line]):>18}")
    line7 = result.get("line7_workpaper")
    if line7 is not None:
        if (not isinstance(line7, dict)
                or set(line7) != {"part_a", "line7", "cumulative_taxable_gifts_taxed",
                                  "pre1977_specific_exemption", "pre1977_taxable_gifts",
                                  "special_gift_tax_adjustments_confirmed_zero", "return_complete"}
                or line7["return_complete"] is not False
                or line7["special_gift_tax_adjustments_confirmed_zero"] is not True
                or not isinstance(line7["part_a"], list)):
            _refused("Line 7 worksheet", "Calculated Line 7 history is malformed.",
                     "Recalculate the reviewed Form 706 Line 7 worksheet before printing.")
        try:
            line7_total = Decimal(line7["line7"])
            gifts_taxed = Decimal(line7["cumulative_taxable_gifts_taxed"])
            Decimal(line7["pre1977_specific_exemption"])
            pre1977_gifts = Decimal(line7["pre1977_taxable_gifts"])
            sum_tax = sum((Decimal(row["o"]) for row in line7["part_a"]), Decimal("0.00"))
            sum_gifts_taxed = sum((Decimal(row["r"]) for row in line7["part_a"]), Decimal("0.00"))
        except Exception:
            _refused("Line 7 worksheet", "Calculated Line 7 history contains an invalid amount.",
                     "Recalculate the reviewed Form 706 Line 7 worksheet before printing.")
        if (line7_total < 0 or gifts_taxed < 0 or pre1977_gifts < 0 or sum_tax != line7_total
                or sum_gifts_taxed != gifts_taxed
                or (estate_tax is not None and Decimal(estate_tax["7"]) != line7_total)):
            _refused("Line 7 worksheet", "Calculated Line 7 history does not reconcile to Form 706 Part II.",
                     "Reconcile worksheet Part A rows and Part B totals to Form 706 lines 4 and 7.")
        if len(line7["part_a"]) > 50:
            _refused("Line 7 worksheet", "Calculated Line 7 history has too many rows.",
                     "Recalculate the reviewed Form 706 Line 7 worksheet.")
        out += ["", "Line 7 Worksheet - Part A",
                f"  Pre-1977 taxable gifts in cumulative base: {_amount('Line 7 worksheet', pre1977_gifts)}"]
        for index, row in enumerate(line7["part_a"], 1):
            expected = {"a", *("bcdefghijklmnopqr")}
            if not isinstance(row, dict) or set(row) != expected or not isinstance(row["a"], str):
                _refused(f"Line 7 worksheet row {index}", "Calculated Line 7 row is malformed.",
                         "Recalculate the reviewed Form 706 Line 7 worksheet before printing.")
            try:
                values = {key: Decimal(row[key]) for key in "bcdefghijklmnopqr"}
            except Exception:
                _refused(f"Line 7 worksheet row {index}", "Calculated Line 7 row contains an invalid amount.",
                         "Recalculate the reviewed Form 706 Line 7 worksheet before printing.")
            if any(value < 0 for value in values.values()):
                _refused(f"Line 7 worksheet row {index}", "Calculated Line 7 row contains a negative amount.",
                         "Recalculate the reviewed Form 706 Line 7 worksheet before printing.")
            out.append(f"  Gift period {row['a']}")
            for keys in ("bcd", "efg", "hijk", "lmn", "opq", "r"):
                out.append("    " + "  ".join(
                    f"({key}) {_amount(f'Line 7 worksheet {key}', values[key])}"
                    for key in keys))
        out += ["", "Line 7 Worksheet - Part B",
                f"  Line 1  Tax on post-1976 gifts: {_amount('Line 7 worksheet', line7_total)}",
                "  Line 2  Special-treatment gift tax: 0.00 (reviewed as not applicable)",
                f"  Line 3  Line 1 less line 2: {_amount('Line 7 worksheet', line7_total)}",
                "  Line 4  Spouse-paid tax on special split gifts: 0.00 (reviewed as not applicable)",
                f"  Line 5  Form 706 Part II line 7: {_amount('Line 7 worksheet', line7_total)}",
                f"  Line 6  Cumulative taxable gifts on which tax was paid or payable: "
                f"{_amount('Line 7 worksheet', gifts_taxed)}"]
    prior_dsue = result.get("prior_dsue")
    if prior_dsue is not None:
        if (not isinstance(prior_dsue, dict)
                or set(prior_dsue) != {"section_d", "return_complete"}
                or prior_dsue["return_complete"] is not False
                or not isinstance(prior_dsue["section_d"], dict)
                or set(prior_dsue["section_d"]) != {"1", "2", "3", "4"}
                or not isinstance(prior_dsue["section_d"]["2"], list)):
            _refused("Part VI Section D", "Prior-spouse DSUE result is incomplete.",
                     "Recalculate the reviewed Part VI Section D workpaper before printing.")
        section_d = prior_dsue["section_d"]
        rows = [section_d["1"], *section_d["2"]]
        if not rows or len(rows) > 50:
            _refused("Part VI Section D", "Prior-spouse DSUE rows are invalid.",
                     "Recalculate the reviewed Part VI Section D workpaper before printing.")
        rows = []
        for index, row in enumerate([section_d["1"], *section_d["2"]], 1):
            if not isinstance(row, dict) or set(row) != {"A", "B", "C", "D", "E", "F", "G"}:
                _refused(f"Part VI Section D spouse {index}", "Prior-spouse result row is malformed.",
                         "Recalculate the reviewed Part VI Section D workpaper before printing.")
            try:
                spouse_death = date.fromisoformat(row["B"])
                received = Decimal(row["D"])
                used = Decimal(row["E"])
                remaining = Decimal(row["G"])
            except Exception:
                _refused(f"Part VI Section D spouse {index}", "Prior-spouse result contains an invalid date or amount.",
                         "Recalculate the reviewed Part VI Section D workpaper before printing.")
            if (not isinstance(row["A"], str) or not row["A"].strip()
                    or type(row["C"]) is not bool or spouse_death.year <= 2010
                    or received < 0 or used < 0 or used > received
                    or remaining != received - used
                    or (not row["C"] and (received != 0 or used != 0))
                    or not isinstance(row["F"], list)
                    or any(type(year) is not int or year < spouse_death.year or year > 2025
                           for year in row["F"])
                    or row["F"] != sorted(set(row["F"]))):
                _refused(f"Part VI Section D spouse {index}", "Prior-spouse DSUE row does not reconcile.",
                         "Reconcile the election, received DSUE, applied DSUE, use years, and remaining amount.")
            rows.append(row)
        try:
            line3 = Decimal(section_d["3"])
            line4 = Decimal(section_d["4"])
        except Exception:
            _refused("Part VI Section D", "Prior-spouse DSUE totals contain invalid amounts.",
                     "Recalculate the reviewed Part VI Section D workpaper before printing.")
        if line3 < 0 or line4 < 0:
            _refused("Part VI Section D", "Prior-spouse DSUE totals cannot be negative.",
                     "Recalculate the reviewed Part VI Section D workpaper before printing.")
        death_dates = [date.fromisoformat(row["B"]) for row in rows]
        if (any(death_dates[0] <= prior for prior in death_dates[1:])
                or any(later <= earlier for earlier, later in
                       zip(death_dates[1:], death_dates[2:]))):
            _refused("Part VI Section D", "Prior-spouse rows do not identify a unique last deceased spouse.",
                     "Recalculate Section D with the last deceased spouse on line 1 and earlier spouses on line 2.")
        expected_line3 = sum((Decimal(row["E"]) for row in rows[1:]), Decimal("0.00"))
        expected_line4 = expected_line3 + Decimal(rows[0]["D"])
        if line3 != expected_line3 or line4 != expected_line4:
            _refused("Part VI Section D", "DSUE totals on lines 3-4 do not reconcile to prior-spouse rows.",
                     "Reconcile Section D line 3 to earlier-spouse uses and line 4 to line 3 plus the last spouse's DSUE.")
        try:
            reported_line9b = Decimal(estate_tax["9b"]) if estate_tax is not None else None
        except Exception:
            reported_line9b = None
        if reported_line9b != line4:
            _refused("Part II line 9b", "The Section D DSUE total does not match the Part II DSUE amount.",
                     "Reconcile Part II line 9b to Part VI Section D line 4.")
        out += ["", "Part VI, Section D - DSUE from predeceased spouses",
                f"{'Spouse':<24} {'Date of death':<12} {'Election':>9} "
                f"{'DSUE received':>16} {'DSUE used':>16} {'Use year(s)':>14} {'Remaining':>16}"]
        for row in rows:
            years = ", ".join(str(year) for year in row["F"]) or "—"
            out.append(f"{row['A'][:24]:<24} {row['B']:<12} "
                       f"{'Yes' if row['C'] else 'No':>9} "
                       f"{_amount('Part VI Section D', row['D']):>16} "
                       f"{_amount('Part VI Section D', row['E']):>16} "
                       f"{years:>14} {_amount('Part VI Section D', row['G']):>16}")
        out += [f"  Line 3  DSUE used from earlier spouses: {_amount('Part VI line 3', line3)}",
                f"  Line 4  Total DSUE for Part II line 9b: {_amount('Part VI line 4', line4)}"]
    return "\n".join(out) + "\n"
