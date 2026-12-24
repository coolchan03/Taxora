"""Form 8978, Partner's Additional Reporting Year Tax, with Schedule A (Form 8978).

Sources: Form 8978 (Rev. January 2023) line captions (irs.gov/pub/irs-pdf/f8978.pdf) and
the Instructions for Form 8978 (Including Schedule A) (Rev. December 2024, irs.gov web
version, read 2026-12-14).

Every partner (except a pass-through partner) that receives a Form 8986 files Form 8978 with
its return for the reporting year, the tax year that includes the date the audited or AAR
partnership furnished the Form 8986. Columns (a) through (d) are the partner's first affected
year and the years after it. Part I: line 1a total income per the original return or as
previously adjusted, 1b the Schedule A line 2 total, line 2 = 1a + 1b; line 3a total
deductions, 3b the Schedule A line 4 total, line 4 = 3a + 3b; line 5 = line 2 - line 4 (a
different figure from changed tax attributes needs an attached statement); line 6 income tax
and line 7 alternative minimum tax on line 5, each from a separate computation; line 8 = 6 +
7; line 9a credits, 9b the Schedule A line 6 total, line 10 = 9a + 9b; line 11 = line 8 -
line 10 (non-income taxes left out; a different figure needs a statement); line 12 the income
tax shown on the original return or as previously adjusted; line 13 = line 11 - line 12; line
14 adds line 13 across the columns and goes on the appropriate line of the reporting year
return. Part II line 15 penalties from Form 8986 Part V with a statement, line 16 their
total; Part III line 17 interest with its computation attached, line 18 the total. Interest
is not figured on a decrease in tax on line 13.

Schedule A lines 1, 3 and 5 list each income, deduction and credit adjustment from Form 8986
Part V and any related partner-level change (for example a suspended passive loss now
allowed, or the amount of an inconsistent position on the original return). The amounts are
the adjustments net of approved modifications. The instructions call that column (h) of Form
8986 Part V, but on the Form 8986 (Rev. December 2024) that column is the corrected amount
and column (g) is the adjustment net of modifications; Example 4 in the instructions ($50
audit adjustment plus a $30 inconsistency giving $80 on line 2) only works with column (g),
so Taxora uses column (g) and says so in its review notes.

The tax figures on lines 6 and 7 are reviewed inputs tied to statements, or are figured by
`form8978_tax` from line 5 where Taxora has that year's rules (an individual's 2024 or 2025
calendar year, or a corporation's 21% rate); the interest computation and the penalties are
reviewed inputs. Taxora does the line arithmetic, the Schedule A totals, the
reporting year test and the no-interest-on-a-decrease rule.
"""
import datetime

from .individual_payroll import WorkpaperError, shape, ident, reviewed, cents, usd, digest, rows, guided
from . import form8978_tax

SOURCE = "Form 8978 (Rev. January 2023); Instructions for Form 8978 (Rev. December 2024)"
ROOT = ("source", "partner_id", "tracking_number", "reporting_year_begins", "reporting_year_end",
        "form_8986_furnished_date", "columns", "income", "deductions", "credits", "source_id", "reviewed")
COLUMN = ("tax_year_end", "total_income", "total_deductions", "income_tax", "alternative_minimum_tax",
          "total_credits", "tax_shown", "taxable_income_by_statement", "tax_liability_by_statement",
          "tax_statement_id", "penalties", "penalty_statement_id", "interest", "interest_statement_id")
BY_STATEMENT = ("amount", "statement_id")
ROW = ("line", "description", "kind", "amounts")
SOURCES = ("bba_audit", "aar")
KINDS = ("form_8986", "related_change", "inconsistent_position")
SCHEDULE_A = (("income", "1", "2", "1b"), ("deductions", "3", "4", "3b"), ("credits", "5", "6", "9b"))


def _day(v, what):
    try:
        if type(v) is str and len(v) == 10:
            return datetime.date.fromisoformat(v)
    except ValueError:
        pass
    raise guided("Form 8978", what,
        f"{what} must be a YYYY-MM-DD date.",
        "Enter " + what + " as YYYY-MM-DD.")


def _statement_id(v, needed, what):
    if needed:
        return ident(v)
    if v is not None:
        raise guided("Form 8978", what,
            f"{what} has a statement id but nothing to support; use null.",
            "Set the statement id for " + what + " to null.")
    return None


def _by_statement(v, what):
    if v is None:
        return None
    shape(v, BY_STATEMENT)
    return cents(v["amount"], signed=True), ident(v["statement_id"])


def _schedule_a(rows_in, n, name, number):
    out, total = [], [0] * n
    seen = set()
    for r in rows(rows_in, 200):
        shape(r, ROW)
        line = r["line"]
        if type(line) is not str or not line.startswith(number) or len(line) != len(number) + 1 \
                or not line[-1].isalpha() or not line[-1].islower():
            raise guided("Form 8978", f"Schedule A {name}",
                f"Schedule A {name} rows are numbered {number}a, {number}b and so on.",
                "Number the rows " + number + "a, " + number + "b and so on.")
        if line in seen:
            raise guided("Form 8978", f"Schedule A line {line}",
                f"Schedule A line {line} is listed twice.",
                "List each line once.")
        seen.add(line)
        if type(r["description"]) is not str or not 1 <= len(r["description"].strip()) <= 120:
            raise guided("Schedule A", "Description",
                "Describe each Schedule A row with the Schedule K-1 or K-3 line and title.",
                "Describe the row with its Schedule K-1 or K-3 line and title, up to 120 characters.")
        if r["kind"] not in KINDS:
            raise guided("Schedule A", "Kind",
                f"Schedule A row kind must be one of {', '.join(KINDS)}.",
                "Set kind to one of the values this message lists.")
        amounts = r["amounts"]
        if type(amounts) is not list or len(amounts) != n:
            raise guided("Schedule A", "Amounts",
                "Give one Schedule A amount for each Form 8978 column.",
                "Give one amount for each Form 8978 column.")
        vals = [cents(a, signed=True) for a in amounts]
        for i, x in enumerate(vals):
            total[i] += x
        out.append({"line": line, "description": r["description"].strip(), "kind": r["kind"],
                    "amounts": [usd(x) for x in vals]})
    expected = [f"{number}{chr(97 + i)}" for i in range(len(out))]
    if [r["line"] for r in out] != expected:
        raise guided("Form 8978", f"Schedule A {name}",
            f"Schedule A {name} rows must run {number}a, {number}b and so on in order.",
            "Order the row letters from a without gaps.")
    return out, total


def prepare(q, expected_digest):
    """Return Form 8978 Parts I-III and Schedule A for one partner and one Form 8986 source."""
    if type(expected_digest) is not str or digest(q) != expected_digest:
        raise guided("Form 8978", "Review digest",
            "Form 8978 input changed after review.",
            "Review the changed input again and recompute its digest.")
    shape(q, ROOT)
    reviewed(q["reviewed"])
    ident(q["source_id"])
    ident(q["partner_id"])
    if q["source"] not in SOURCES:
        raise guided("Form 8978", "Source",
            "Source of the review year adjustments is bba_audit or aar.",
            "Set source to bba_audit or aar.")
    if q["tracking_number"] is not None:
        ident(q["tracking_number"])
    begins = _day(q["reporting_year_begins"], "Reporting year start")
    ends = _day(q["reporting_year_end"], "Reporting year end")
    furnished = _day(q["form_8986_furnished_date"], "Form 8986 furnished date")
    if not begins < ends or (ends - begins).days > 371:
        raise guided("Form 8978", "Reporting year",
            "The reporting year must be one tax year.",
            "Enter the first and last days of a single tax year.")
    if not begins <= furnished <= ends:
        raise guided("Form 8978", "Reporting year",
            "The reporting year is the tax year that includes the date the Form 8986 was "
                             "furnished; file Form 8978 with that year's return.",
            "Use the tax year that includes the Form 8986 furnished date.")

    cols_in = rows(q["columns"], 4)
    if not cols_in:
        raise guided("Form 8978", "Columns (a) through (d)",
            "Form 8978 needs at least column (a), the first affected year.",
            "Add column (a) for the first affected year.")
    n = len(cols_in)
    for c in cols_in:
        shape(c, COLUMN)
    years = [_day(c["tax_year_end"], "Tax year end") for c in cols_in]
    if any(b <= a for a, b in zip(years, years[1:])):
        raise guided("Form 8978", "Columns (a) through (d)",
            "Columns (a) through (d) run from the first affected year forward.",
            "Order the columns by tax year end, earliest first.")
    if years[-1] >= begins:
        raise guided("Form 8978", "Columns (a) through (d)",
            "Affected years end before the reporting year begins.",
            "List only affected years ending before the reporting year begins.")

    sched, totals = {}, {}
    for name, number, total_line, part_i in SCHEDULE_A:
        sched[name], totals[part_i] = _schedule_a(q[name], n, name, number)
        sched[f"line_{total_line}"] = [usd(x) for x in totals[part_i]]

    columns, line14, line16, line18 = [], 0, 0, 0
    notes = []
    for i, c in enumerate(cols_in):
        l1a = cents(c["total_income"], signed=True)
        l3a = cents(c["total_deductions"], signed=True)
        l9a = cents(c["total_credits"])
        l12 = cents(c["tax_shown"])
        l2 = l1a + totals["1b"][i]
        l4 = l3a + totals["3b"][i]
        l5 = l2 - l4
        stated5 = _by_statement(c["taxable_income_by_statement"], "Line 5")
        if stated5 is not None:
            if stated5[0] == l5:
                raise guided("Form 8978", "Line 5",
                    "A line 5 statement is for a figure that differs from line 2 minus line 4; "
                                     "use null when they agree.",
                    "Set the line 5 statement to null when line 5 equals line 2 minus line 4.")
            notes.append(f"Column {chr(97 + i)} line 5 is {usd(stated5[0])} from statement {stated5[1]}, "
                         f"not line 2 minus line 4 ({usd(l5)}), because of changed tax attributes.")
            l5 = stated5[0]
        ident(c["tax_statement_id"])
        computed = {}
        if type(c["income_tax"]) is dict:
            l6, computed["line6_statement"] = form8978_tax.income_tax(c["income_tax"], l5, years[i], chr(97 + i))
        else:
            l6 = cents(c["income_tax"])
        if type(c["alternative_minimum_tax"]) is dict:
            l7, computed["line7_statement"] = form8978_tax.alternative_minimum_tax(
                c["alternative_minimum_tax"], years[i], chr(97 + i))
            regular = computed["line7_statement"]["line10"]
            if regular != usd(l6):
                notes.append(f"Column {chr(97 + i)} Form 6251 line 10 regular tax ({regular}) differs from "
                             f"line 6 ({usd(l6)}); check that the difference is Schedule 2 line 1z or Schedule 3 "
                             "line 1 as the Form 6251 instructions say.")
        else:
            l7 = cents(c["alternative_minimum_tax"])
        l8 = l6 + l7
        l10 = l9a + totals["9b"][i]
        if l10 < 0:
            notes.append(f"Column {chr(97 + i)} line 10 corrected credits are negative ({usd(l10)}); "
                         "check the credit adjustments.")
        l11 = l8 - l10
        stated11 = _by_statement(c["tax_liability_by_statement"], "Line 11")
        if stated11 is not None:
            if stated11[0] == l11:
                raise guided("Form 8978", "Line 11",
                    "A line 11 statement is for a figure that differs from line 8 minus line 10; "
                                     "use null when they agree.",
                    "Set the line 11 statement to null when line 11 equals line 8 minus line 10.")
            notes.append(f"Column {chr(97 + i)} line 11 is {usd(stated11[0])} from statement {stated11[1]}, "
                         f"not line 8 minus line 10 ({usd(l11)}).")
            l11 = stated11[0]
        l13 = l11 - l12
        l15 = cents(c["penalties"])
        _statement_id(c["penalty_statement_id"], l15 > 0, "Line 15")
        l17 = cents(c["interest"])
        if l13 <= 0 and l17:
            raise guided("Form 8978", "Line 17",
                "Interest is not figured on a decrease in tax on line 13; enter 0 for that year.",
                "Enter 0 interest for a year with no tax increase on line 13.")
        if l13 > 0 and not l17:
            notes.append(f"Column {chr(97 + i)} shows an increase in tax with no interest on line 17; "
                         "check the interest computation.")
        _statement_id(c["interest_statement_id"], l17 > 0, "Line 17")
        line14 += l13
        line16 += l15
        line18 += l17
        columns.append({"column": chr(97 + i), "tax_year_end": c["tax_year_end"],
                        "1a": usd(l1a), "1b": usd(totals["1b"][i]), "2": usd(l2),
                        "3a": usd(l3a), "3b": usd(totals["3b"][i]), "4": usd(l4), "5": usd(l5),
                        "6": usd(l6), "7": usd(l7), "8": usd(l8),
                        "9a": usd(l9a), "9b": usd(totals["9b"][i]), "10": usd(l10),
                        "11": usd(l11), "12": usd(l12), "13": usd(l13),
                        "15": usd(l15), "17": usd(l17), **computed})

    notes.append("Schedule A amounts are the adjustments net of approved modifications, Form 8986 Part V "
                 "column (g) on the December 2024 Form 8986; the Form 8978 instructions call it column (h).")
    notes.append("Line 14 goes on the appropriate line of the reporting year return under that return's "
                 "instructions; penalties and interest go in the payment figure, not on that line.")
    if q["source"] == "bba_audit":
        notes.append("Interest on an audit push-out uses the underpayment rate with 5 percentage points in place "
                     "of 3 (section 6226(c)(2)(C)); check the attached computation.")
    else:
        notes.append("An AAR push-out has no approved modifications and interest at the regular underpayment "
                     "rate, without the extra 2 percentage points (26 CFR 301.6227-3(b)).")
    if q["tracking_number"] is None:
        notes.append("No tracking number: the instructions say to use the Form 8986 tracking number, or the "
                     "audit control number, or the issuing entity's TIN; it is left blank only for "
                     "partner-level attribute changes.")
    return {"form": "8978", "source": q["source"], "partner_id": q["partner_id"],
            "tracking_number": q["tracking_number"],
            "reporting_year_end": q["reporting_year_end"], "columns": columns,
            "14": usd(line14), "16": usd(line16), "18": usd(line18),
            "schedule_a": sched, "review_notes": notes, "sources": [SOURCE],
            "input_digest": expected_digest}


def schedule_a_rows(statements_result, partner_id, routing, n_columns):
    """Build Schedule A rows from a Form 8986 statements() result for one partner.

    routing maps "line:code" (code "NA" when none) to (category, column_index, description), where
    category is income, deductions or credits. Every Part V row must be routed; the amount used is
    column (g), the partner's share of the adjustments net of approved modifications.
    """
    if type(statements_result) is not dict or "partners" not in statements_result:
        raise guided("Form 8978", "Form 8986 link",
            "Pass the result of form8986.statements().",
            "Pass the result of form8986.statements().")
    mine = [p for p in statements_result["partners"] if p["partner_id"] == partner_id]
    if len(mine) != 1:
        raise guided("Form 8978", "Form 8986 link",
            "That partner has no Form 8986 in this result.",
            "Use a partner_id that has a Form 8986 in this result.")
    if type(routing) is not dict:
        raise guided("Form 8978", "Schedule A routing",
            "Routing maps each Form 8986 line to a Schedule A category and column.",
            "Supply routing as a map from Form 8986 line to category and column.")
    if type(n_columns) is not int or not 1 <= n_columns <= 4:
        raise guided("Form 8978", "Columns",
            "Form 8978 has one to four columns.",
            "Use one to four columns.")
    picked = {"income": [], "deductions": [], "credits": []}
    used = set()
    for r in mine[0]["part_v"]:
        key = f"{r['a_line']}:{r['c_code'] or 'NA'}"
        if key not in routing:
            raise guided("Form 8978", "Schedule A routing",
                f"Form 8986 line {key} has no Schedule A routing.",
                "Add a routing entry for this Form 8986 line.")
        used.add(key)
        cat, col, desc = routing[key]
        if cat not in picked or type(col) is not int or not 0 <= col < n_columns:
            raise guided("Form 8978", "Schedule A routing",
                "Route to income, deductions or credits and one of the Form 8978 columns.",
                "Route to income, deductions or credits and an existing column.")
        picked[cat].append((col, desc, r["g_adjustment_net_of_modifications"]))
    if set(routing) - used:
        raise guided("Form 8978", "Schedule A routing",
            "Routing names Form 8986 lines the partner does not have.",
            "Remove routing entries for lines the partner does not have.")
    out = {}
    numbers = {"income": "1", "deductions": "3", "credits": "5"}
    for cat, items in picked.items():
        out[cat] = [{"line": f"{numbers[cat]}{chr(97 + i)}", "description": desc, "kind": "form_8986",
                     "amounts": [amt if j == col else "0.00" for j in range(n_columns)]}
                    for i, (col, desc, amt) in enumerate(items)]
    return out
