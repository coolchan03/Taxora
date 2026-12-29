"""Ohio 2025 RITA Form 37 Schedule P and Worksheet R (pass-through income).

Pinned sources (references/state-local/US-OH/2025; SHA-256 in data/oh-2025-sources-sha256.json):
  rita37.pdf  - RITA Form 37 (2025), page 5: Schedule P and Worksheet R;
  rita37i.pdf - 2025 Form 37 instructions, pages 5-6: Schedule P and Worksheet R instructions.

Schedule P (RITA residents only): pass-through income or loss from taxing municipalities other than the
RITA resident municipality. Columns 3-6 hold up to four non-resident taxing municipalities; column 7 is the
total.
  26a partnership income/loss, 26b S-corporation income/loss and 26c trust income/loss from federal
      Schedule E; 26d = 26a + 26b + 26c in each column (column 7 adds 26d across columns 3-6 and goes on
      Schedule J, column 7, line 26).
  Line 1 = each municipality's tax rate (percent).
  Line 2 = 26d x line 1 when 26d is a gain (potential tax); zero for a loss.
  Line 3 = tax paid by the partnership/S-corporation/trust to that municipality on the taxpayer's share.
  Line 4 = if line 3 is less than line 2, line 3 divided by line 1 (income eligible for credit); otherwise
      the line 26d amount. Each line 4 total goes on Worksheet L, Row P, Columns 3-6.
  Line 5 = 26d minus line 4. The column 7 total goes on Worksheet L, Row P, Column 2.
For a loss column, line 2 is zero, line 3 must be zero, line 4 is the loss (the line 26d amount) and line 5
is zero; the loss itself goes on Worksheet L, Row P in that column (the form says to enter the loss from
line 26d).

Worksheet R (RITA residents with pass-through income in the RITA resident municipality):
  Rows 1-4 = gain only from Schedule J, column 1, lines 23, 24, 25 and 26.
  Row 5 = rows 1-4 added. Column 2 = each row divided by row 5 (the gain percentage, four decimals).
  Row 6 = Worksheet L, Row 7, Column 1 only (total gain offset by allocated loss).
  Row 7: column 1 = row 6 x row 4 column 2 gain percentage; column 2 = resident municipality tax rate;
  column 3 = column 1 x column 2; column 4 = pass-through payments made to the RITA resident municipality
  on the taxpayer's share; column 5 = lesser of columns 3 and 4, entered on Form 37 page 2, line 7b.

Refused: unreviewed input, a residence municipality that is not a RITA member in the 2025 rate table, more
than four locations, a column location equal to the RITA residence municipality, a missing location with an
amount or rate, a non-RITA municipality without an entered rate, negative tax paid, tax paid on a loss
column, negative Worksheet R gains or payments, and a zero gain percentage with a nonzero row 6. Entered,
not computed: S-corporation special-rule adjustments and the underlying Schedule J lines.
"""
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from taxora._state_lines import ZERO
from taxora.money import money
from taxora.release_scope import require_state_package
from taxora.state_oh_local import _rita, _rita_row
from .diagnostics import refuse

_P = "OH RITA Schedule P"
_W = "OH RITA Worksheet R"
CENT = Decimal("0.01")
FOUR = Decimal("0.0001")

SOURCES = {
    "form": "references/state-local/US-OH/2025/rita37.pdf",
    "instructions": "references/state-local/US-OH/2025/rita37i.pdf",
}

ENTRY_CAPTIONS = {
    "residence_municipality": "RITA municipality of residence",
    "location_3": "Column 3: non-resident taxing municipality",
    "location_4": "Column 4: non-resident taxing municipality",
    "location_5": "Column 5: non-resident taxing municipality",
    "location_6": "Column 6: non-resident taxing municipality",
    "rate_3": "Column 3 line 1: tax rate percent (blank uses the 2025 RITA table for a RITA member)",
    "rate_4": "Column 4 line 1: tax rate percent (blank uses the 2025 RITA table for a RITA member)",
    "rate_5": "Column 5 line 1: tax rate percent (blank uses the 2025 RITA table for a RITA member)",
    "rate_6": "Column 6 line 1: tax rate percent (blank uses the 2025 RITA table for a RITA member)",
    "partnership_3": "Column 3 line 26a: partnership income or loss",
    "partnership_4": "Column 4 line 26a: partnership income or loss",
    "partnership_5": "Column 5 line 26a: partnership income or loss",
    "partnership_6": "Column 6 line 26a: partnership income or loss",
    "s_corp_3": "Column 3 line 26b: S-corporation income or loss",
    "s_corp_4": "Column 4 line 26b: S-corporation income or loss",
    "s_corp_5": "Column 5 line 26b: S-corporation income or loss",
    "s_corp_6": "Column 6 line 26b: S-corporation income or loss",
    "trust_3": "Column 3 line 26c: trust income or loss",
    "trust_4": "Column 4 line 26c: trust income or loss",
    "trust_5": "Column 5 line 26c: trust income or loss",
    "trust_6": "Column 6 line 26c: trust income or loss",
    "tax_paid_3": "Column 3 line 3: tax paid by the entity to the municipality",
    "tax_paid_4": "Column 4 line 3: tax paid by the entity to the municipality",
    "tax_paid_5": "Column 5 line 3: tax paid by the entity to the municipality",
    "tax_paid_6": "Column 6 line 3: tax paid by the entity to the municipality",
    "schedule_j_line_23_gain": "Row 1: gain only from Schedule J column 1 line 23",
    "schedule_j_line_24_gain": "Row 2: gain only from Schedule J column 1 line 24",
    "schedule_j_line_25_gain": "Row 3: gain only from Schedule J column 1 line 25",
    "schedule_j_line_26_gain": "Row 4: gain only from Schedule J column 1 line 26 (pass-through)",
    "worksheet_l_row7_col1": "Row 6: Worksheet L Row 7 Column 1 only",
    "resident_pass_through_payments": "Row 7 column 4: pass-through payments to the resident municipality",
}


def _reviewed(form, reviewed):
    if not reviewed:
        raise refuse(form, "Review", f"{form} input must be reviewed.", "Review every entered amount before calculating.")


def _amount(value, form, label, *, signed=False):
    try:
        raw = money("0" if value in (None, "") else str(value))
    except Exception:
        raise refuse(form, label, f"{form} {label} is not a dollar amount.", "Enter a dollar amount, for example 1250.00.") from None
    amount = raw.quantize(CENT, rounding=ROUND_HALF_UP)
    if amount < 0 and not signed:
        raise refuse(form, label, f"{form} {label} cannot be negative.", f"Enter {label} as zero or more.")
    return amount


def _percent(value, form, label):
    text = "" if value in (None, "") else str(value).strip()
    try:
        pct = Decimal(text)
    except (InvalidOperation, ValueError):
        raise refuse(form, label, f"{form} {label} is not a percentage.", "Enter the tax rate as a percent, for example 2.5.") from None
    if not pct.is_finite() or pct < 0 or pct > 100:
        raise refuse(form, label, f"{form} {label} must be between 0 and 100 percent.", "Enter the tax rate as a percent, for example 2.5.")
    return pct


def _place(text):
    return " ".join(str(text or "").split())


def _home(value, form):
    home = _place(value)
    if not home:
        raise refuse(form, "Residence", f"{form}: enter the RITA municipality of residence.", "This schedule is for RITA residents only.")
    _rita_row(home)                       # refuses a non-RITA municipality and a 2025 part-year rate
    return home


def compute_rita_schedule_p(*, residence_municipality, location_3="", location_4="", location_5="", location_6="",
                            rate_3="", rate_4="", rate_5="", rate_6="",
                            partnership_3="0", partnership_4="0", partnership_5="0", partnership_6="0",
                            s_corp_3="0", s_corp_4="0", s_corp_5="0", s_corp_6="0",
                            trust_3="0", trust_4="0", trust_5="0", trust_6="0",
                            tax_paid_3="0", tax_paid_4="0", tax_paid_5="0", tax_paid_6="0", reviewed=False):
    """RITA Form 37 (2025) Schedule P, columns 3-6 and total column 7 (lines 26a-26d and 1-5)."""
    require_state_package("OH")
    _reviewed(_P, reviewed)
    home = _home(residence_municipality, _P)
    places = {3: location_3, 4: location_4, 5: location_5, 6: location_6}
    rates = {3: rate_3, 4: rate_4, 5: rate_5, 6: rate_6}
    incomes = {3: (partnership_3, s_corp_3, trust_3), 4: (partnership_4, s_corp_4, trust_4),
               5: (partnership_5, s_corp_5, trust_5), 6: (partnership_6, s_corp_6, trust_6)}
    paid_in = {3: tax_paid_3, 4: tax_paid_4, 5: tax_paid_5, 6: tax_paid_6}
    out, used = {}, 0
    totals = {"26a": ZERO, "26b": ZERO, "26c": ZERO, "26d": ZERO, "5": ZERO}
    row_p = {}
    for col in (3, 4, 5, 6):
        place = _place(places[col])
        p26a = _amount(incomes[col][0], _P, f"column {col} line 26a partnership income", signed=True)
        p26b = _amount(incomes[col][1], _P, f"column {col} line 26b S-corporation income", signed=True)
        p26c = _amount(incomes[col][2], _P, f"column {col} line 26c trust income", signed=True)
        paid = _amount(paid_in[col], _P, f"column {col} line 3 tax paid")
        raw_rate = "" if rates[col] is None else str(rates[col]).strip()
        if not place:
            if any((p26a, p26b, p26c, paid)) or raw_rate:
                raise refuse(_P, f"Column {col}", f"{_P}: name the municipality in column {col}.",
                             "Print the city, village or township where the income or loss was earned, or clear the column.")
            continue
        if place.lower() == home.lower():
            raise refuse(_P, f"Column {col}", f"{_P}: column {col} is your RITA residence municipality ({home}); Schedule P covers taxing municipalities other than your RITA residence municipality.",
                         "Report income in your residence municipality on Schedule J and Worksheet R instead.")
        used += 1
        if raw_rate:
            pct = _percent(raw_rate, _P, f"column {col} line 1 tax rate")
        elif place.lower() in _rita():
            pct = (_rita_row(place)[0] * 100).quantize(CENT, rounding=ROUND_HALF_UP)
        else:
            raise refuse(_P, f"Column {col}", f"{_P}: enter the line 1 tax rate for {place}, which is not a RITA municipality in the 2025 table.",
                         "Enter the municipality's 2025 tax rate as a percent, for example 2.5.")
        rate = pct / 100
        p26d = p26a + p26b + p26c
        if p26d > 0:
            line2 = (p26d * rate).quantize(CENT, rounding=ROUND_HALF_UP)
            line3 = paid
            if line3 < line2:
                line4 = (line3 / rate).quantize(CENT, rounding=ROUND_HALF_UP)
                line4 = min(line4, p26d)
            else:
                line4 = p26d
            line5 = p26d - line4
        else:
            if paid > 0:
                raise refuse(_P, f"Column {col} line 3", f"{_P}: column {col} line 26d is a loss or zero; tax paid cannot be claimed on a non-resident pass-through loss.",
                             "Leave line 3 at zero for a loss column and claim the loss on Worksheet L, Row P.")
            line2 = line3 = line5 = ZERO
            line4 = p26d
        for key, value in ((f"p_26a_{col}", p26a), (f"p_26b_{col}", p26b), (f"p_26c_{col}", p26c),
                           (f"p_26d_{col}", p26d), (f"p_1_{col}", pct), (f"p_2_{col}", line2),
                           (f"p_3_{col}", line3), (f"p_4_{col}", line4), (f"p_5_{col}", line5)):
            out[key] = value
        totals["26a"] += p26a
        totals["26b"] += p26b
        totals["26c"] += p26c
        totals["26d"] += p26d
        totals["5"] += line5
        row_p[str(col)] = line4 if p26d > 0 else p26d
    if not used:
        raise refuse(_P, "Columns 3-6", f"{_P}: enter at least one non-resident taxing municipality in columns 3 to 6.",
                     "Name each municipality and enter its pass-through income or loss.")
    out["p_26a_7"], out["p_26b_7"], out["p_26c_7"] = totals["26a"], totals["26b"], totals["26c"]
    out["p_26d_7"], out["p_5_7"] = totals["26d"], totals["5"]
    out["worksheet_l_row_p"] = row_p                 # columns 3-6: gain from line 4 or loss from line 26d
    out["worksheet_l_row_p_col2"] = totals["5"]      # line 5, column 7
    out["verification"] = "Official pinned 2025 RITA Form 37 page 5 Schedule P and 2025 Form 37 instructions pages 5-6."
    out["sources"] = dict(SOURCES)
    return out


def compute_rita_worksheet_r(*, residence_municipality, schedule_j_line_23_gain="0", schedule_j_line_24_gain="0",
                             schedule_j_line_25_gain="0", schedule_j_line_26_gain="0",
                             worksheet_l_row7_col1="0", resident_pass_through_payments="0", reviewed=False):
    """RITA Form 37 (2025) Worksheet R, rows 1-7: credit for pass-through tax paid to the RITA residence municipality."""
    require_state_package("OH")
    _reviewed(_W, reviewed)
    home = _home(residence_municipality, _W)
    rate_frac, _factor, _limit = _rita_row(home)
    gains = [_amount(v, _W, label) for v, label in (
        (schedule_j_line_23_gain, "row 1 Schedule J line 23 gain"),
        (schedule_j_line_24_gain, "row 2 Schedule J line 24 gain"),
        (schedule_j_line_25_gain, "row 3 Schedule J line 25 gain"),
        (schedule_j_line_26_gain, "row 4 Schedule J line 26 gain"))]
    row6 = _amount(worksheet_l_row7_col1, _W, "row 6 Worksheet L row 7 column 1")
    payments = _amount(resident_pass_through_payments, _W, "row 7 column 4 resident pass-through payments")
    row5 = sum(gains, ZERO)
    out = {}
    for number, gain in enumerate(gains, 1):
        out[f"r_{number}_1"] = gain
        out[f"r_{number}_2"] = (gain / row5 * 100).quantize(FOUR, rounding=ROUND_HALF_UP) if row5 > 0 else ZERO
    out["r_5_1"] = row5
    out["r_6_1"] = row6
    if row5 > 0:
        col1 = (row6 * out["r_4_2"] / 100).quantize(CENT, rounding=ROUND_HALF_UP)
    elif row6 == 0:
        col1 = ZERO
    else:
        raise refuse(_W, "Row 4 column 2", f"{_W}: row 6 is {row6}, but the rows 1-4 Schedule J column 1 gains are zero, so the gain percentage cannot be figured.",
                     "Enter the Schedule J column 1 gains from lines 23 to 26; a loss is entered as zero on this worksheet.")
    rate_pct = (rate_frac * 100).quantize(CENT, rounding=ROUND_HALF_UP)
    col3 = (col1 * rate_frac).quantize(CENT, rounding=ROUND_HALF_UP)
    col5 = min(col3, payments)
    out.update({"r_7_1": col1, "r_7_2": rate_pct, "r_7_3": col3, "r_7_4": payments, "r_7_5": col5, "line_7b": col5,
                "verification": "Official pinned 2025 RITA Form 37 page 5 Worksheet R and 2025 Form 37 instructions pages 5-6.",
                "sources": dict(SOURCES)})
    return out
