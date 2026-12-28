"""Michigan 2025 Schedule 1, the credit for tax paid to other states and Form MI-1040CR. UNVERIFIED.

UNVERIFIED SECONDARY SOURCE: michigan.gov answered HTTP 403, so every rule below comes from third-party copies. Not pinned, not counted as
verified, not final. Official sources control.
  https://ftp.zillionforms.com/2025/I2542800996.PDF (prints "2025 MICHIGAN ... MI-1040 Instructions", pages 10-34)
  https://www.incometaxpro.com/forms/2025/mi/mi-1040cr-form.pdf (prints "2025 MICHIGAN ... MI-1040CR", Rev. 04-25)
Rules read: Schedule 1 additions are lines 1-8 (total 9) and subtractions lines 10-30 (total 31).
  25 / 26 standard deduction: $20,000 ($40,000 joint), plus $15,000 or $30,000 for the line 24 boxes, less military pay and line 11 benefits;
  the tier 3 amount is also reduced by taxable social security and MI-1040 lines 9a and 9d.
  28 = interest, dividends and capital gains up to $14,688 ($29,376 joint) less lines 11, 27 and the line 23 elderly credit amount.
  MI-1040 18b = the least of the other tax and the income share (whole percent, as in the booklet's 19% example) x line 17.
  MI-1040CR: 13 = 10 + 23% of rent; 33 = 28 - 32, not over $71,500; 34 = 3.2% (0 to 3% for seniors and disabled up to $6,000);
  seniors take Table A of line 35, disabled all of it, others 60%; at most $1,900; Table B takes 10% for each started $1,000 over $62,500;
  Worksheet 4 for FIP benefits; Worksheet 5 for renters 65 or older.
Refused: negative entries, taxable value over $165,400 (unless farmland), household resources over $71,500, a line 27 subtraction with lines 25 or 26,
  a wrong birth year for a line. Part-year property tax claims (annualized resources) are refused.
Not built: Schedule NR and its instructions, Schedule W, Forms 4884, MI-1040D, MI-1040H, 5674 (amounts are typed); line 21 and 29 captions were not found.
"""
from decimal import Decimal, ROUND_CEILING

from taxora._state_lines import ZERO, form_lines, nonneg, signed, whole
from taxora.entry_state_tables import record, rows
from taxora.release_scope import require_state_package
from .diagnostics import refuse

ADDITIONS = form_lines(
    "1 Other states' bond interest; 2 Self-employment and income taxes deducted; 3 Gains from the Michigan column, MI-1040D and MI-4797; "
    "4 Losses in other states; 5 Net loss from the federal column; 6 Oil, gas and mineral expenses; 7 Federal NOL deduction; 8 Other additions")
SUBTRACTIONS = form_lines(
    "10 U.S. government obligations; 11 Military, National Guard, railroad retirement; 12 Gains from the federal column; "
    "13 Income of another state; 14 Military pay and taxable social security; 15 Renaissance Zone; 16 State and city refunds, property tax credit; "
    "17 Michigan 529 and MiABLE contributions; 18 Michigan Education Trust; 19 Oil, gas and mineral income; 20 Resident tribal member income; "
    "22 Marihuana business expenses; 23 Miscellaneous; 27 Retirement benefits, Form 4884; 30 Michigan NOL deduction")
STANDARD = record(("birth_year", "Birth year of the older spouse", "count"), ("boxes", "Line 24 increase boxes (SSA-exempt), 0 to 2", "count"),
                  ("military_pay", "Military pay in line 14"), ("social_security", "Taxable social security in line 14"))
INVESTMENT = record(("income", "Interest, dividends and capital gains"), ("elderly_credit", "Line 23: elderly credit amount"))
OTHER_STATES = rows(("state", "State", "text"), ("tax", "Line 18a: tax paid there"), ("income", "Income taxed by both"))
_RESOURCES = form_lines(
    "14 Wages and other pay; 15 Interest and dividends, all; 16 Net business and farm income; 17 Net rent and royalty; 18 Retirement and IRA; "
    "19 Capital gains less losses; 20 Alimony and other taxable income; 21 Social security, SSI, railroad; 22 Child support, foster parent; "
    "23 Unemployment; 24 Gifts and expenses paid for you; 25 Other nontaxable income; 26 Workers' or veterans' compensation; 27 FIP and MDHHS benefits; "
    "30 Other adjustments; 31 Medical insurance premiums")
PROPERTY_TAX = record(("9", "Line 9: taxable value of the homestead"), ("10", "Line 10: property taxes levied"), ("rent", "Line 11: rent paid"),
                      *((b.name, b.caption) for b in _RESOURCES.boxes))


def standard_deduction(prefix, *, joint, exemptions, line_11="0", birth_year=0, boxes=0, military_pay="0", social_security="0"):
    """(Schedule 1 line, amount) for a filer born 1946 through 1958 (Worksheet 2)."""
    require_state_package("MI")
    year, checked = int(birth_year), int(boxes)
    if not 1946 <= year <= 1958:
        raise refuse('State MI Schedules', '25', f"{prefix} Schedule 1 lines 25 and 26 are for an older spouse born 1946 through 1958.", f"{prefix} Schedule 1 lines 25 and 26 are for an older spouse born 1946 through 1958.")
    if not 0 <= checked <= (2 if joint else 1):
        raise refuse('State MI Schedules', '24', f"{prefix} Schedule 1 line 24: too many boxes.", f"{prefix} Schedule 1 line 24: too many boxes.")
    n = lambda label, v: nonneg(prefix, label, v or "0")
    left = max(ZERO, Decimal((40000 if joint else 20000) + 15000 * checked) - n("military pay", military_pay) - n("line 11", line_11))
    if year <= 1952:
        return "25", left
    return "26", max(ZERO, left - n("taxable social security", social_security) - exemptions)


def schedule_1(prefix, additions, subtractions, *, joint=False, exemptions=ZERO, standard=None, investment=None):
    require_state_package("MI")
    s = {}
    for table, value in ((ADDITIONS, additions), (SUBTRACTIONS, subtractions)):
        allowed = [b.name for b in table.boxes]
        for line, v in value.items():
            if line not in allowed:
                raise refuse('State MI Schedules', 'see message', f"{prefix} Schedule 1 has no typed line {line}; use {', '.join(allowed)}.", f"{prefix} Schedule 1 has no typed line {line}; use {', '.join(allowed)}.")
            s[line] = nonneg(prefix, "Schedule 1 line " + line, v)
    if s.get("17", ZERO) > (20000 if joint else 10000):
        raise refuse('State MI Schedules', '17', f"{prefix} Schedule 1 line 17 is limited to $10,000, or $20,000 on a joint return.", f"{prefix} Schedule 1 line 17 is limited to $10,000, or $20,000 on a joint return.")
    if standard:
        if s.get("27"):
            raise refuse('State MI Schedules', '27', f"{prefix} Schedule 1: claim the standard deduction or line 27 retirement benefits, not both.", f"{prefix} Schedule 1: claim the standard deduction or line 27 retirement benefits, not both.")
        line, amount = standard_deduction(prefix, joint=joint, exemptions=exemptions, line_11=str(s.get("11", ZERO)), **standard)
        s[line] = amount
    if investment:
        income, elderly = (nonneg(prefix, "Schedule 1 line 28", investment.get(k) or "0") for k in ("income", "elderly_credit"))
        s["28"] = min(income, max(ZERO, Decimal(29376 if joint else 14688) - s.get("11", ZERO) - s.get("27", ZERO) - elderly))
    s["9"] = sum((s.get(str(i), ZERO) for i in range(1, 9)), ZERO)
    s["31"] = sum((s.get(str(i), ZERO) for i in range(10, 31)), ZERO)
    return s


def other_state_credit(prefix, row, *, income, tax):
    """MI-1040 line 18b for one state: `income` is line 14 and `tax` line 17."""
    require_state_package("MI")
    paid, both = (nonneg(prefix, "line 18 " + k, row.get(k) or "0") for k in ("tax", "income"))
    percent = min(Decimal(100), whole(both / income * 100)) if income > 0 else ZERO
    return paid, min(paid, whole(tax * percent / 100))


def property_tax_credit(prefix, amounts, *, senior=False, disabled=False, farmland=False):
    """MI-1040CR lines 9-44 for a full-year resident."""
    require_state_package("MI")
    prefix += " MI-1040CR"
    allowed = [b.name for b in PROPERTY_TAX.boxes]
    for line in amounts:
        if line not in allowed:
            raise refuse('State MI Schedules', 'see message', f"{prefix} has no typed line {line}.", f"{prefix} has no typed line {line}.")
    n = lambda line: nonneg(prefix, "line " + line, amounts.get(line) or "0")
    s = {"9": n("9"), "10": n("10"), "11": n("rent")}
    if s["9"] > 165400 and not farmland:
        raise refuse('State MI Schedules', '9', f"{prefix} line 9: a taxable value over $165,400 is not eligible.", f"{prefix} line 9: a taxable value over $165,400 is not eligible.")
    s["12"] = whole(s["11"] * Decimal("0.23"))
    s["13"] = s["10"] + s["12"]
    for i in (*range(14, 28), 30, 31):
        s[str(i)] = signed(amounts.get(str(i)) or "0") if i in (19, 30) else n(str(i))
    s["28"] = s["29"] = sum((s[str(i)] for i in range(14, 28)), ZERO)
    s["32"] = s["30"] + s["31"]
    s["33"] = r = s["29"] - s["32"]
    if r > 71500:
        raise refuse('State MI Schedules', '33', f"{prefix} line 33: total household resources over $71,500 are not eligible.", f"{prefix} line 33: total household resources over $71,500 are not eligible.")
    rate = Decimal("3.2")
    if (senior or disabled) and r <= 6000:
        rate = max(ZERO, ((r - 3000) / 1000).to_integral_value(ROUND_CEILING))
    s["34"] = max(ZERO, whole(r * rate / 100))
    s["35"] = max(ZERO, s["13"] - s["34"])
    if disabled:
        s["39"] = s["35"]
        base = min(Decimal(1900), s["39"])
    elif senior:
        s["36"] = s["35"]
        s["37"] = max(Decimal(60), 100 - 4 * max(ZERO, ((r - 21000) / 1000).to_integral_value(ROUND_CEILING)))
        base = s["38"] = min(Decimal(1900), whole(s["36"] * s["37"] / 100))
    else:
        s["40"] = s["35"]
        base = s["41"] = min(Decimal(1900), whole(s["40"] * Decimal("0.60")))
    if s["27"] and r > 0:                                                              # Worksheet 4
        base = whole(base * whole(max(ZERO, r - s["27"]) / r * 100) / 100)
    s["42"] = base
    s["43"] = Decimal(100) - 10 * max(ZERO, ((r - 62500) / 1000).to_integral_value(ROUND_CEILING))
    s["44"] = whole(base * s["43"] / 100)
    if senior and s["11"]:                                                             # Worksheet 5
        s["44"] = max(s["44"], min(Decimal(1900), max(ZERO, s["11"] - whole(max(ZERO, r) * Decimal("0.40")))))
    return s
