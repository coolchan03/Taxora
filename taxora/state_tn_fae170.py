"""Tennessee 2025 Form FAE 170 Franchise and Excise Tax Return: Schedules A, B, C (franchise tax, excise tax, total tax due).

Sources (pinned): Instructions for Franchise and Excise Tax Return, 2025 (`fae170instructions2025.pdf`), SHA-256 in data/tn-2025-sources-sha256.json.
  Schedule F1: line 3 = net worth + inadequate-capitalization addback (line 2); line 5 = line 3 x apportionment ratio (100% when the entity cannot apportion);
    a manufacturer's franchise tax base is limited to $2 billion (Tenn. Code Ann. 67-4-2121).
  Schedule A: line 3 = $0.25 per $100 or major fraction thereof of the greater of line 1 (F1 line 5) or line 2 (optional property measure); the minimum is $100.
    "Major fraction" is applied as ANY partial $100 counts as a full $100 (base rounded UP to the next $100). Owner decision; an inference from
    "or major fraction thereof" that the owner accepted, not a reading confirmed against the printed form.
  Schedule B: line 5 = 6.5% of line 4 (Schedule J line 39), zero when line 4 is a loss; line 7 = lines 5 + 6.
  Schedule C: line 8 = Schedule A line 3 + Schedule B line 7; line 9 credits may not exceed line 8; line 10 = 8 - 9; line 16 = lines 10 + 12 + 13 + 14 + 15 - line 11.
  Delinquent filing penalty (line 12): 5% of the delinquent amount for each 30-day period or portion, up to 25%, with a $15 minimum when delinquent.
Refused (ValueError): short-period franchise proration, 52/53-week filers who ask for it, and consolidated net worth (Schedule F2) are not built; negative amounts;
credits above line 8; a ratio outside 0-1; an unreviewed input.
Entered, not computed: net worth (GAAP or federal-method), Schedule J line 39 net earnings, Schedule T tax, credits (Schedule D), payments (Schedule E), the optional
property measure (Schedule G), interest (lines 13 and 15) and the estimated-payment penalty (line 14).
Not built: Schedules D, E, G, J, N-R, T, the short period worksheets, Schedule F2, the Industrial Machinery Credit.
"""
from decimal import Decimal, ROUND_CEILING, ROUND_HALF_UP

from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

ZERO = Decimal("0.00")
CENT = Decimal("0.01")
EXCISE_RATE = Decimal("0.065")
FRANCHISE_PER_100 = Decimal("0.25")
FRANCHISE_MIN = Decimal("100.00")
MANUFACTURER_CAP = Decimal("2000000000")
HUNDRED = Decimal("100")


def _a(label, v, signed=False):
    m = money(v if isinstance(v, str) else str(v))
    if m < 0 and not signed:
        raise refuse('State TN Fae170', 'n/a', f"Tennessee FAE 170 {label} cannot be negative.", f"Tennessee FAE 170 {label} cannot be negative.")
    return m


def franchise_units(base):
    """Number of $100 units in the base. Owner decision: any partial $100 counts as a full $100 (round UP)."""
    require_state_package("TN")
    base = _a("franchise tax base", base)
    return int((base / HUNDRED).to_integral_value(rounding=ROUND_CEILING))


def franchise_tax(base):
    require_state_package("TN")
    units = franchise_units(base)
    return max(FRANCHISE_MIN, (units * FRANCHISE_PER_100).quantize(CENT, rounding=ROUND_HALF_UP))


def delinquent_penalty(delinquent_amount, days_late):
    require_state_package("TN")
    amount = _a("delinquent amount", delinquent_amount)
    if isinstance(days_late, bool) or not isinstance(days_late, int) or days_late < 0:
        raise refuse('State TN Fae170', 'n/a', "Tennessee FAE 170 days late must be a non-negative whole number.", "Tennessee FAE 170 days late must be a non-negative whole number.")
    if days_late == 0 or amount == 0:
        return ZERO
    periods = min(5, -(-days_late // 30))
    return max(Decimal("15.00"), (amount * Decimal(periods) * Decimal("0.05")).quantize(CENT, rounding=ROUND_HALF_UP))


def compute_fae170(*, net_worth, inadequate_capitalization_addback="0", apportionment_ratio="1", manufacturer=False,
                   property_measure="0", net_earnings_schedule_j_line39, schedule_t_tax="0", credits="0",
                   payments="0", delinquent_penalty_amount="0", interest_late="0", estimated_penalty="0",
                   estimated_interest="0", short_period=False, consolidated_net_worth=False, reviewed=False):
    require_state_package("TN")
    if not reviewed:
        raise refuse('State TN Fae170', 'n/a', "Tennessee FAE 170 input must be reviewed.", "Tennessee FAE 170 input must be reviewed.")
    if short_period:
        raise refuse('State TN Fae170', 'n/a', "Tennessee FAE 170 short-period franchise proration is not supported.", "Tennessee FAE 170 short-period franchise proration is not supported.")
    if consolidated_net_worth:
        raise refuse('State TN Fae170', 'n/a', "Tennessee FAE 170 Schedule F2 (consolidated net worth) is not supported.", "Tennessee FAE 170 Schedule F2 (consolidated net worth) is not supported.")
    ratio = Decimal(str(apportionment_ratio))
    if ratio < 0 or ratio > 1:
        raise refuse('State TN Fae170', 'n/a', "Tennessee FAE 170 apportionment ratio must be between 0 and 1.", "Tennessee FAE 170 apportionment ratio must be between 0 and 1.")
    f1l1 = _a("net worth", net_worth, signed=True)
    f1l2 = _a("inadequate capitalization addback", inadequate_capitalization_addback)
    f1l3 = f1l1 + f1l2
    f1l5 = (f1l3 * ratio).quantize(CENT, rounding=ROUND_HALF_UP)
    if manufacturer:
        f1l5 = min(f1l5, MANUFACTURER_CAP)
    a_l2 = _a("Schedule A line 2", property_measure)
    a_l3 = franchise_tax(max(f1l5, a_l2, ZERO))
    b_l4 = _a("Schedule J line 39", net_earnings_schedule_j_line39, signed=True)
    b_l5 = (max(ZERO, b_l4) * EXCISE_RATE).quantize(CENT, rounding=ROUND_HALF_UP)
    b_l6 = _a("Schedule T tax", schedule_t_tax)
    b_l7 = b_l5 + b_l6
    l8 = a_l3 + b_l7
    l9 = _a("line 9", credits)
    if l9 > l8:
        raise refuse('State TN Fae170', '9', "Tennessee FAE 170 credits (line 9) cannot exceed line 8.", "Tennessee FAE 170 credits (line 9) cannot exceed line 8.")
    l10 = l8 - l9
    l11 = _a("line 11", payments)
    l12, l13, l14, l15 = (_a("line 12", delinquent_penalty_amount), _a("line 13", interest_late),
                          _a("line 14", estimated_penalty), _a("line 15", estimated_interest))
    l16 = l10 + l12 + l13 + l14 + l15 - l11
    return {"f1_line3": f1l3, "f1_line5": f1l5, "a_line3": a_l3, "b_line4": b_l4, "b_line5": b_l5, "b_line7": b_l7,
            "line8": l8, "line9": l9, "line10": l10, "line11": l11, "line16": l16,
            "balance_due": max(ZERO, l16), "overpayment": max(ZERO, -l16)}
