"""Form 4136 (2024), Credit for Federal Tax Paid on Fuels: lines 1-17 column (d).

Sources (read 2026-12-24 from irs.gov):
- Form 4136 (2024), https://www.irs.gov/pub/irs-prior/f4136--2024.pdf: the rate (column (b)) and CRN
  (column (e)) of every row are transcribed below.
- Instructions for Form 4136 (2024), https://www.irs.gov/pub/irs-prior/i4136--2024.pdf: the allowable
  types of use for lines 1c, 2b, 3a, 4a (also used here for 4e and 4f, as the 2025 module does), 5c-5d,
  11 and 14a; the type of use 5 (bus) claim rates for line 11 ($.109, $.110, $.109, $.110, $.17, $.17,
  $.169, $.110 for 11a-11h) and line 14a ($.124); line 13c taxed at $.244 uses $.243; lines 6-8, 10, 12,
  13 and 15 need the Form 637 registration number; line 10 needs the certificates attached; any line 10
  mixture credit and line 12 alternative fuel credit "must first be claimed on Form 720, Schedule C"
  (only the excess is claimed here).

The 2024 form differs from 2025 (no Part I or Schedule A, no actual-cost column; lines 10 and 12 are
live), so this is a separate calculation from taxora.form4136. Column (c) is entered as gallons, or
gasoline or diesel gallon equivalents for lines 11 and 12, as the form's column heading says.
Column (d) is column (b) x column (c), rounded to the cent. Not built: line 10d (the SAF mixture rate
depends on the certified emissions reduction), lines 9 and 12d (reserved), and printing.
Claimant status, tax paid, the period of claim and no other claim for the same gallon are reviewed
facts (reviewed true); this module checks the arithmetic, rates, types of use and the required items.
"""
from decimal import Decimal, ROUND_HALF_UP

from .diagnostics import refuse

FORM = "Form 4136 (2024)"
SOURCE = "Form 4136 (2024) and its instructions (f4136--2024.pdf, i4136--2024.pdf)"
D = Decimal
USES_1C = {"4", "5", "7", "11", "13", "14", "15"}
USES_2B = {"1", "2", "9", "10", "11", "13", "14", "15"}
USES_3A = {"2", "6", "7", "8", "11", "13", "14", "15"}
USES_5CD = {"1", "9", "10", "11", "13", "15", "16"}
USES_11 = {"1", "2", "4", "5", "6", "7", "11", "13", "14", "15"}
USES_14A = {"1", "2", "5", "6", "7", "8", "11", "13", "14", "15"}

# row: (rate, CRN, allowed types of use or None, type-5 rate or None)
ROWS = {
    "1a": (D("0.183"), "362", None, None), "1b": (D("0.183"), "362", None, None),
    "1c": (D("0.183"), "362", USES_1C, None), "1d": (D("0.184"), "411", None, None),
    "2a": (D("0.15"), "354", None, None), "2b": (D("0.193"), "324", USES_2B, None),
    "2c": (D("0.194"), "412", None, None), "2d": (D("0.001"), "433", None, None),
    "3a": (D("0.243"), "360", USES_3A, None), "3b": (D("0.243"), "360", None, None),
    "3c": (D("0.243"), "353", None, None), "3d": (D("0.17"), "350", None, None),
    "3e": (D("0.244"), "413", None, None),
    "4a": (D("0.243"), "346", USES_3A, None), "4b": (D("0.243"), "346", None, None),
    "4c": (D("0.17"), "347", None, None), "4d": (D("0.244"), "414", None, None),
    "4e": (D("0.043"), "377", USES_3A, None), "4f": (D("0.218"), "369", USES_3A, None),
    "5a": (D("0.200"), "417", None, None), "5b": (D("0.175"), "355", None, None),
    "5c": (D("0.243"), "346", USES_5CD, None), "5d": (D("0.218"), "369", USES_5CD, None),
    "5e": (D("0.001"), "433", None, None),
    "6a": (D("0.243"), "360", None, None), "6b": (D("0.17"), "350", None, None),
    "7a": (D("0.243"), "346", None, None), "7b": (D("0.243"), "346", None, None),
    "7c": (D("0.17"), "347", None, None),
    "8a": (D("0.175"), "355", None, None), "8b": (D("0.200"), "417", None, None),
    "8c": (D("0.025"), "418", None, None), "8d": (D("0.243"), "346", None, None),
    "8e": (D("0.218"), "369", None, None), "8f": (D("0.001"), "433", None, None),
    "10a": (D("1.00"), "388", None, None), "10b": (D("1.00"), "390", None, None),
    "10c": (D("1.00"), "307", None, None),
    "11a": (D("0.183"), "419", USES_11, D("0.109")), "11b": (D("0.183"), "420", USES_11, D("0.110")),
    "11c": (D("0.183"), "421", USES_11, D("0.109")), "11d": (D("0.183"), "422", USES_11, D("0.110")),
    "11e": (D("0.243"), "423", USES_11, D("0.17")), "11f": (D("0.243"), "424", USES_11, D("0.17")),
    "11g": (D("0.243"), "425", USES_11, D("0.169")), "11h": (D("0.183"), "435", USES_11, D("0.110")),
    "12a": (D("0.50"), "426", None, None), "12b": (D("0.50"), "427", None, None),
    "12c": (D("0.50"), "428", None, None), "12e": (D("0.50"), "430", None, None),
    "12f": (D("0.50"), "431", None, None), "12g": (D("0.50"), "432", None, None),
    "12h": (D("0.50"), "436", None, None), "12i": (D("0.50"), "437", None, None),
    "13a": (D("0.243"), "360", None, None), "13b": (D("0.243"), "346", None, None),
    "13c": (D("0.218"), "369", None, None),
    "14a": (D("0.197"), "309", USES_14A, D("0.124")), "14b": (D("0.198"), "306", None, None),
    "15": (D("0.046"), "310", None, None),
    "16a": (D("0.001"), "415", None, None), "16b": (D("0.001"), "416", None, None),
}
NOT_BUILT = {"10d": "line 10d's SAF mixture rate depends on the certified emissions reduction",
             "9a": "line 9 is reserved", "9b": "line 9 is reserved", "12d": "line 12d is reserved"}
REGISTERED = {"6", "7", "8", "10", "12", "13", "15"}
DYE_LINES = {"3", "4", "6", "7"}
ROOT = {"reviewed", "rows"}
OPTIONAL = {"registration_numbers", "form720_claimed_first", "certificates_attached", "dye_explanation_lines"}
ROW_KEYS = {"row", "gallons"}
ROW_OPTIONAL = {"use_type", "taxed_at_244"}


def _line(row):
    return row.rstrip("abcdefghi") or row


def _gallons(value, row):
    text = str(value)
    try:
        g = Decimal(text)
    except Exception:
        g = None
    if g is None or not g.is_finite() or g <= 0 or g.as_tuple().exponent < -3:
        raise refuse(FORM, row, f"Line {row} column (c) must be a positive number of gallons with up to three decimals.",
                     "Enter the gallons (or gallon equivalents) as a number such as 1250 or 1250.5.")
    return g


def compute(data):
    """Figure Form 4136 (2024) column (d) for each row and line 17."""
    if type(data) is not dict or not ROOT <= set(data) or set(data) - ROOT - OPTIONAL:
        raise refuse(FORM, "input", "Form 4136 (2024) needs reviewed and rows (and may give "
                     + ", ".join(sorted(OPTIONAL)) + ").", "Give reviewed and the claimed rows.")
    if data["reviewed"] is not True:
        raise refuse(FORM, "all lines", "Review claimant status, tax paid, the period of claim and that no other "
                     "claim is made for the same fuel (i4136 (2024)), then set reviewed true.", "Set reviewed true.")
    rows = data["rows"]
    if type(rows) is not list or not rows:
        raise refuse(FORM, "rows", "List each claimed row.", "Give rows as a list of {row, gallons}.")
    regs = data.get("registration_numbers", {})
    if type(regs) is not dict or any(type(k) is not str or type(v) is not str or not v.strip()
                                     for k, v in regs.items()):
        raise refuse(FORM, "registration", "registration_numbers maps a line number to its registration number.",
                     'Give registration_numbers like {"12": "AL-..."}.')
    dye = data.get("dye_explanation_lines", [])
    if type(dye) is not list or any(x not in DYE_LINES for x in dye):
        raise refuse(FORM, "3, 4, 6, 7", "dye_explanation_lines lists lines 3, 4, 6 or 7 whose fuel showed dye.",
                     "Give only lines 3, 4, 6 or 7.")
    out_rows, seen, totals = [], set(), {}
    for r in rows:
        if type(r) is not dict or not ROW_KEYS <= set(r) or set(r) - ROW_KEYS - ROW_OPTIONAL:
            raise refuse(FORM, "rows", "Each row needs row and gallons (and may give use_type or taxed_at_244).",
                         "Give each claimed row as {row, gallons}.")
        row = r["row"]
        if row in NOT_BUILT:
            raise refuse(FORM, row, f"Not built: {NOT_BUILT[row]}.", f"Figure line {row} by hand.")
        if type(row) is not str or row not in ROWS:
            raise refuse(FORM, "rows", f"Line {row} is not a 2024 Form 4136 row.", "Use a row printed on the 2024 form.")
        use_type = r.get("use_type")
        key = (row, use_type)
        if key in seen:
            raise refuse(FORM, row, f"Line {row} is listed twice" + (f" for type of use {use_type}." if use_type else "."),
                         "Combine the gallons into one row.")
        seen.add(key)
        rate, crn, uses, bus_rate = ROWS[row]
        gallons = _gallons(r["gallons"], row)
        line = _line(row)
        if uses is None and use_type is not None:
            raise refuse(FORM, row, f"Line {row} has no type of use entry.", "Leave use_type out for this row.")
        if uses is not None:
            if type(use_type) is not str or use_type not in uses:
                raise refuse(FORM, row, f"Line {row} needs a type of use from {', '.join(sorted(uses, key=int))} "
                             "(i4136 (2024), Allowable uses).", "Enter the type of use number from the Type of Use Table.")
            if use_type == "5" and bus_rate is not None:
                rate = bus_rate      # i4136 (2024): write "Bus" left of column (a) and enter the type 5 rate
        if "taxed_at_244" in r:
            if row != "13c" or type(r["taxed_at_244"]) is not bool:
                raise refuse(FORM, row, "taxed_at_244 is only for line 13c (true or false).", "Remove taxed_at_244.")
            if r["taxed_at_244"]:
                rate = D("0.243")    # i4136 (2024), line 13c: "Taxed at $.244", enter $.243
        if line in REGISTERED and line not in regs:
            raise refuse(FORM, row, f"Line {line} needs the Form 637 registration number (i4136 (2024)).",
                         f'Give registration_numbers["{line}"].')
        if line == "10" and data.get("certificates_attached") is not True:
            raise refuse(FORM, row, "Line 10 needs the certificates (and any reseller statements) attached.",
                         "Attach them and set certificates_attached true.")
        if line in ("10", "12") and data.get("form720_claimed_first") is not True:
            raise refuse(FORM, row, f"Line {line}: the credit must first be claimed on Form 720, Schedule C; only "
                         "the excess goes on Form 4136.", "Enter only the excess gallons and set form720_claimed_first true.")
        credit = (gallons * rate).quantize(D("0.01"), rounding=ROUND_HALF_UP)
        out_rows.append({"row": row, "use_type": use_type, "rate": rate, "gallons": gallons,
                         "credit": credit, "crn": crn})
        totals[line] = totals.get(line, D("0.00")) + credit
    unused = set(regs) - {_line(r["row"]) for r in out_rows}
    if unused:
        raise refuse(FORM, "registration", "A registration number was given for a line with no claim: "
                     + ", ".join(sorted(unused, key=int)) + ".", "Remove it or add the line's rows.")
    total = sum(totals.values(), D("0.00"))
    statements = [f"Line {x}: attach an explanation of the fuel that contained visible evidence of dye."
                  for x in sorted(dye, key=int)]
    if any(r["use_type"] == "5" for r in out_rows):
        statements.append('Write "Bus" to the left of column (a) for each type of use 5 row.')
    return {"tax_year": 2024, "source": SOURCE, "rows": out_rows, "lines": totals, "17": total,
            "total": total, "registration_numbers": dict(regs), "statements": statements}
