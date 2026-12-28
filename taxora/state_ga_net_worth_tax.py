"""Georgia 2025 net worth tax (Forms 600 and 600S, Schedule 3 and Schedule 4 net worth tax): table lookup, foreign ratio and short periods.

Sources (pinned): 2025 IT-611S S Corporation booklet pages 15-16 (`it611s.pdf`) and the 2025 IT-611 corporate booklet, SHA-256 in
data/ga-2025-sources-sha256.json. The table amounts were read from the rendered page 16 because the text layer drops the first and last amounts.
  Net worth is issued capital stock + paid-in surplus + retained earnings, with treasury stock NOT deducted. Domestic and domesticated foreign
  corporations use 100% of net worth; foreign corporations use net worth employed in Georgia (Schedule 3 line 6 = line 4 x the Schedule 2 ratio, entered).
  Table (net worth over / not exceeding / tax): 0-100,000 $0; 100,000-150,000 $125; -200,000 $150; -300,000 $200; -500,000 $250; -750,000 $300;
  -1,000,000 $500; -2,000,000 $750; -4,000,000 $1,000; -6,000,000 $1,250; -8,000,000 $1,500; -10,000,000 $1,750; -12,000,000 $2,000;
  -14,000,000 $2,500; -16,000,000 $3,000; -18,000,000 $3,500; -20,000,000 $4,000; -22,000,000 $4,500; over 22,000,000 $5,000.
  A corporation with a deficit net worth owes no net worth tax but must still file. A short period return other than initial or final prorates the tax
  by the months in the period; an initial return covering less than six months pays 50%. Short periods ending on the 1st-15th are backed up to the last
  day of the prior month; those ending on the 16th or later move forward to the month end. Example in the booklet: $900,000 net worth, 3 months ->
  $500 x 3/12 = $125.00.
Refused (ValueError): months outside 1-12; a foreign corporation without the Georgia-employed net worth; a Georgia-employed amount above total net worth;
a proration flag together with an initial return; non-money inputs; an unreviewed input.
Entered, not computed: the components of net worth (federal Schedule L amounts) and the Schedule 2 ratio.
Not built: Schedule 2 apportionment ratio, the income tax side of Form 600, Schedule 4 penalties and interest.
"""
from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

ZERO = Decimal("0.00")
TABLE = (
    (Decimal("100000"), Decimal("0")), (Decimal("150000"), Decimal("125")), (Decimal("200000"), Decimal("150")),
    (Decimal("300000"), Decimal("200")), (Decimal("500000"), Decimal("250")), (Decimal("750000"), Decimal("300")),
    (Decimal("1000000"), Decimal("500")), (Decimal("2000000"), Decimal("750")), (Decimal("4000000"), Decimal("1000")),
    (Decimal("6000000"), Decimal("1250")), (Decimal("8000000"), Decimal("1500")), (Decimal("10000000"), Decimal("1750")),
    (Decimal("12000000"), Decimal("2000")), (Decimal("14000000"), Decimal("2500")), (Decimal("16000000"), Decimal("3000")),
    (Decimal("18000000"), Decimal("3500")), (Decimal("20000000"), Decimal("4000")), (Decimal("22000000"), Decimal("4500")),
)
TOP_TAX = Decimal("5000")


def tax_per_scale(net_worth):
    require_state_package("GA")
    nw = money(net_worth if isinstance(net_worth, str) else str(net_worth))
    if nw <= 0:
        return Decimal("0.00")
    for limit, tax in TABLE:
        if nw <= limit:
            return tax.quantize(Decimal("0.01"))
    return TOP_TAX.quantize(Decimal("0.01"))


def normalized_period_end(end):
    """Short periods ending on the 1st-15th move back to the prior month end; the 16th or later move to this month end."""
    require_state_package("GA")
    if end.day <= 15:
        return date(end.year, end.month, 1) - timedelta(days=1)
    return date(end.year, end.month, monthrange(end.year, end.month)[1])


def net_worth_tax(*, net_worth, corporation_type, georgia_net_worth=None, months=12, short_period=False, initial_return=False,
                  reviewed=False):
    require_state_package("GA")
    if not reviewed:
        raise refuse('State GA Net Worth Tax', 'n/a', "Georgia net worth tax input must be reviewed.", "Georgia net worth tax input must be reviewed.")
    if corporation_type not in ("domestic", "foreign"):
        raise refuse('State GA Net Worth Tax', 'n/a', "Georgia net worth tax corporation_type must be domestic or foreign.", "Georgia net worth tax corporation_type must be domestic or foreign.")
    if isinstance(months, bool) or not isinstance(months, int) or not 1 <= months <= 12:
        raise refuse('State GA Net Worth Tax', 'n/a', "Georgia net worth tax months must be a whole number from 1 through 12.", "Georgia net worth tax months must be a whole number from 1 through 12.")
    if initial_return and short_period:
        raise refuse('State GA Net Worth Tax', 'n/a', "Georgia net worth tax: an initial return is not a prorated short period; use initial_return only.", "Georgia net worth tax: an initial return is not a prorated short period; use initial_return only.")
    nw = money(net_worth if isinstance(net_worth, str) else str(net_worth))
    if corporation_type == "foreign":
        if georgia_net_worth is None:
            raise refuse('State GA Net Worth Tax', 'n/a', "Georgia net worth tax for a foreign corporation needs the net worth employed in Georgia.", "Georgia net worth tax for a foreign corporation needs the net worth employed in Georgia.")
        base = money(georgia_net_worth if isinstance(georgia_net_worth, str) else str(georgia_net_worth))
        if base > nw and nw > 0:
            raise refuse('State GA Net Worth Tax', 'n/a', "Georgia-employed net worth cannot exceed total net worth.", "Georgia-employed net worth cannot exceed total net worth.")
    else:
        if georgia_net_worth is not None:
            raise refuse('State GA Net Worth Tax', 'n/a', "Domestic corporations use 100% of net worth; do not enter a Georgia-employed amount.", "Domestic corporations use 100% of net worth; do not enter a Georgia-employed amount.")
        base = nw
    scale = tax_per_scale(base)
    if short_period:
        tax = (scale * months / Decimal(12)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    elif initial_return and months < 6:
        tax = (scale * Decimal("0.5")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    else:
        tax = scale
    return {"tax_per_scale": scale, "net_worth_tax": tax, "deficit_net_worth": base <= 0}
