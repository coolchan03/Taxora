"""Schedule J (Form 990), Part II: compensation rows, column totals and the Part VII tie.

Sources (pinned, data/irs-990-schedules-pdf-sha256.json): f990sj--2024.pdf and i990sj--2024.pdf
(both Rev. December 2024, the continuous-use revision before the Rev. December 2026 posting; no
2025-named file exists, so confirm the revision before filing).
- Row (i) is compensation from the organization, row (ii) from related organizations.
- Column (E) is the total of columns (B)(i)-(D); column (F) is the part of column (B) reported as
  deferred on a prior Form 990.
- The sum of columns (B)(i)-(iii) equals the Form 990 Part VII, Section A, columns (D) and (E)
  amounts; related compensation left out of column (E) under the $10,000-per-related-organization
  exception is still included here.

Refused (DiagnosticError): a tie mismatch, column (F) above column (B), negative entries. Not
built: who must be listed, Part I questions, Part III, printing.
"""
from decimal import Decimal

from taxora.diagnostics import refuse
from taxora.money import money

FORM = "Schedule J (Form 990)"
ZERO = Decimal("0.00")
COLUMNS = ("B(i)", "B(ii)", "B(iii)", "C", "D", "F")


def _amount(value, column):
    try:
        v = money(str(value))
    except ValueError:
        raise refuse(FORM, f"II column {column}", "Entry is not a dollar amount.", "Enter the amount or 0.")
    if v < ZERO:
        raise refuse(FORM, f"II column {column}", "Entry cannot be negative.", "Correct the amount.")
    return v


def _row(entries, column_label):
    if set(entries) != set(COLUMNS):
        raise refuse(FORM, f"II row {column_label}", f"Each row needs exactly {', '.join(COLUMNS)}.",
                     "Enter -0- where there is no compensation.")
    r = {k: _amount(entries[k], k) for k in COLUMNS}
    r["B"] = r["B(i)"] + r["B(ii)"] + r["B(iii)"]
    r["E"] = r["B"] + r["C"] + r["D"]
    if r["F"] > r["B"]:
        raise refuse(FORM, f"II row {column_label} column F", "Column (F) is more than column (B).",
                     "Column (F) only repeats column (B) amounts reported earlier.")
    return r


def part2(persons, *, reviewed):
    """persons: list of {"name", "i", "ii", "part7_d", "part7_e", "related_excluded_from_e"}."""
    if reviewed is not True:
        raise refuse(FORM, "II", "Inputs are not reviewed.", "Review the payroll records and set reviewed.")
    if not persons:
        raise refuse(FORM, "II", "No individual was entered.", "Enter the listed individuals.")
    out, totals = [], {k: ZERO for k in ("B(i)", "B(ii)", "B(iii)", "B", "C", "D", "E", "F")}
    for p in persons:
        name = str(p.get("name") or "").strip()
        if not name:
            raise refuse(FORM, "II column A", "Name is blank.", "Enter the name and title.")
        org, rel = _row(p["i"], "(i)"), _row(p["ii"], "(ii)")
        d = _amount(p.get("part7_d"), "B (Part VII column D)")
        e = _amount(p.get("part7_e"), "B (Part VII column E)")
        excluded = _amount(p.get("related_excluded_from_e", "0"), "B (excluded from Part VII)")
        if org["B"] != d:
            raise refuse(FORM, "II row (i) column B", f"{name}: columns (B) total {org['B']} but Part VII "
                         f"column (D) is {d}.", "Make the breakdown agree with Part VII.")
        if rel["B"] != e + excluded:
            raise refuse(FORM, "II row (ii) column B", f"{name}: columns (B) total {rel['B']} but Part VII "
                         f"column (E) plus excluded amounts is {e + excluded}.",
                         "Make the breakdown agree with Part VII.")
        for r in (org, rel):
            for k in totals:
                totals[k] += r[k]
        out.append({"name": name, "i": org, "ii": rel})
    return {"persons": out, "totals": totals, "confirm_revision": "Rev. December 2024"}
