"""Form 8308 (Rev. November 2025) Part IV and filing dates for a section 751(a) exchange.

Sources read on 2026-12-14:
- Instructions for Form 8308 (11/2025): a separate Form 8308 for each section 751(a) exchange once the
  partnership has notice; none when Form 1099-B is required or the transfer was not a section 751(a)
  exchange; attach Parts I-IV to the Form 1065 for the partnership year that includes the last day of the
  calendar year of the exchange; furnish Parts I-III to the transferor and transferee by January 31 of the
  next year or, if later, 30 days after the partnership has notice; Part IV goes only with Form 1065. Part
  IV lists, for section 751(a) gain or loss, section 1(h)(5) collectibles gain and section 1(h)(6)
  unrecaptured section 1250 gain: column (a) the partnership's deemed-sale amount, column (b1) the
  percentage or (b2) the number of units transferred, and column (c) the partner's share for the interest
  sold, which also goes on Schedule K-1 box 20 under codes AB, AC and AD.
- 2025 Partner's Instructions for Schedule K-1 (Form 1065): the transferor's written notice of a section
  751(a) exchange is due within 30 days of the exchange or, if earlier, by January 15 of the next year.
Due dates on a weekend or legal holiday move to the next business day (26 U.S.C. 7503).
"""
import datetime
from fractions import Fraction

from .individual_payroll import WorkpaperError, cents, usd, ident
from .return_due_dates import next_business_day

SOURCE = "Instructions for Form 8308 (11/2025); 2025 Partner's Instructions for Schedule K-1 (Form 1065)"
ROWS = (("section_751", "Section 751(a) gain (loss)", "AB", True),
        ("collectibles", "Section 1(h)(5) collectibles gain", "AC", False),
        ("unrecaptured_1250", "Section 1(h)(6) unrecaptured section 1250 gain", "AD", False))


def form8308(*, partner_id, exchange_date, notice_date, part_iv, percentage_transferred=None, units_transferred=None):
    """Return Part IV, the K-1 box 20 amounts, and the notice, furnishing and attachment dates.

    part_iv: {"section_751": {"a": str, "c": str}, "collectibles": {...}, "unrecaptured_1250": {...}};
    give either percentage_transferred (a decimal string, 0-100) or units_transferred.
    """
    pid = ident(partner_id)
    for d in (exchange_date, notice_date):
        if not isinstance(d, datetime.date):
            raise WorkpaperError("Give the exchange and notice dates as dates.")
    if notice_date < exchange_date:
        raise WorkpaperError("The partnership cannot have notice before the exchange.")
    if (percentage_transferred is None) == (units_transferred is None):
        raise WorkpaperError("Give the percentage transferred (column b1) or the units transferred (b2), not both.")
    b1 = b2 = None
    if percentage_transferred is not None:
        try:
            b1 = Fraction(percentage_transferred)
        except (TypeError, ValueError, ZeroDivisionError):
            raise WorkpaperError("The percentage transferred must be a number string.") from None
        if not 0 <= b1 <= 100:
            raise WorkpaperError("The percentage transferred is 0 to 100.")
    else:
        if type(units_transferred) is not int or units_transferred < 0:
            raise WorkpaperError("Units transferred must be a whole number.")
        b2 = units_transferred
    if type(part_iv) is not dict or set(part_iv) != {r[0] for r in ROWS}:
        raise WorkpaperError("Part IV needs the section 751, collectibles and unrecaptured 1250 rows.")
    rows_out, box20 = [], []
    for key, caption, code, signed in ROWS:
        r = part_iv[key]
        if type(r) is not dict or set(r) != {"a", "c"}:
            raise WorkpaperError(f"Part IV {caption} needs columns (a) and (c).")
        a, c = cents(r["a"], signed), cents(r["c"], signed)
        if not signed and (a < 0 or c < 0):
            raise WorkpaperError(f"{caption} is a gain amount.")
        if abs(c) > abs(a) or (a and c and (a > 0) != (c > 0)):
            raise WorkpaperError(f"{caption}: the partner's share cannot exceed or run opposite to the "
                                 "partnership amount.")
        rows_out.append({"row": caption, "a": usd(a), "c": usd(c)})
        if c:
            box20.append({"code": code, "amount": usd(c)})
    if not any(cents(r["c"], True) for r in rows_out) and not cents(part_iv["section_751"]["a"], True):
        raise WorkpaperError("With no section 751 property gain or loss, check whether this was a section 751(a) "
                             "exchange at all.")
    jan15 = datetime.date(exchange_date.year + 1, 1, 15)
    notice_due = next_business_day(min(exchange_date + datetime.timedelta(days=30), jan15))
    furnish = next_business_day(max(datetime.date(exchange_date.year + 1, 1, 31),
                                    notice_date + datetime.timedelta(days=30)))
    review = []
    if notice_date > notice_due:
        review.append("The transferor's notice came after it was due; the partnership still files once it has notice.")
    return {"partner_id": pid, "b1": None if b1 is None else str(b1), "b2": b2, "part_iv": rows_out,
            "k1_box_20": box20, "transferor_notice_due": notice_due.isoformat(),
            "furnish_parts_i_iii_by": furnish.isoformat(),
            "attach_to_form_1065_for_year_including": datetime.date(exchange_date.year, 12, 31).isoformat(),
            "review": review, "source": SOURCE}
