"""Form 706-GS(T) (2025), Generation-Skipping Transfer Tax Return for Terminations: one Schedule A,
Part I lines 7-10, Part II lines 11-16, Part III lines 17-21 and Part IV lines 22-28, plus Part III
lines 6a1, 7, 8, 9 and 10a for that single schedule.

Sources (pinned, data/irs-2025-pdf-sha256.json):
  f706gst--2025.pdf (hash 02e2692b..., printed Rev. December 2025, "Use for terminations made after
    December 31, 2024"): Schedule A Part I line 7, Part II lines 11-16, Part III lines 17-21, Part IV
    lines 22-28, Part III lines 6a-10a.
  i706gst--2025.pdf (hash a1082c20...): Line 15 (percentage of expense), Line 25 (inclusion ratio is
    1 minus the applicable fraction, rounded to at least 0.001), Line 26 maximum tax rate table
    ("After December 31, 2012 ... 40%").

Computed for one schedule:
  line 8 = sum of Part I line 7 values; line 10 = line 8 + line 9 (line 9 = 0);
  line 12 = sum of Part II items; line 14 = line 12 + line 13 (line 13 = 0);
  line 16 = line 14 x line 15 (percent), rounded half-up to the cent;
  line 18 = sum of Part III items; line 20 = line 18 + line 19 (line 19 = 0); line 21 = line 16 + line 20;
  line 22 = line 10; line 23 = line 21; line 24 = line 22 - line 23 (taxable amount, must not be negative);
  line 25 = inclusion ratio (entered, 0 through 1, exactly three decimals);
  line 26 = 40% for a termination after December 31, 2012;
  line 27 = line 25 x line 26; line 28 = line 24 x line 27, rounded half-up to the cent.
  Part III: line 6a1 = line 28; line 7 = line 6a1 + line 6b (6b = 0); line 9 = max(line 7 - line 8, 0);
  line 10a = max(line 8 - line 7, 0).

``form706gst_return`` takes any number of Schedules A (lines 6a1-6a6, and line 6b for those past six)
and the Part II answers (lines 3-5 need the Part IV lines 11-13 statements). Schedule A Part I "Yes"
answers on lines 1-3 and 6 are taken with their statements; alternate valuation (line 6) needs each
item's termination-date value too, and the return refuses it unless it lowers both the total value and
the total GST tax of the electing schedules (i706gst--2025, Line 6).
Refused (ValueError), not built: Part I line 9 and Part II line 13 and Part III
line 19 additional schedules, an inclusion ratio the caller has not computed to three decimals, and
terminations before 2013 (the Part IV table is not built for earlier rates). The inclusion ratio itself
(section 2632 allocation rules, Part V line 29) is entered by the reviewer, not derived here.
"""
import datetime
from decimal import Decimal, ROUND_HALF_UP, localcontext

from taxora.money import arithmetic_context, money

ZERO = Decimal("0.00")
HUNDRED = Decimal("100")
MAX_RATE_AFTER_2012 = Decimal("0.40")  # i706gst--2025 Line 26 table
FIRST_RATE_YEAR = 2013
REFUSED_FLAGS = (
    "contributions_since_last",   # Part II line 3 (return level: form706gst_return)
    "unreported_terminations",    # Part II line 4
    "not_explicit_trust",         # Part II line 5
)
PART1_FLAGS = {  # Schedule A Part I answers taken, with what the form then asks for
    "deemed_allocation": "Part V line 29: how the inclusion ratio was figured under the deemed allocation rules.",
    "unreported_contributions": "Part V line 30: why the contributions were not in the inclusion ratio.",
    "special_qtip": "Section 2652(a)(3) special QTIP election made by the settlor spouse or that spouse's executor.",
    "alternate_valuation": "Line 6 checked: alternate valuation for all terminations at the same death.",
}
SOURCES = {
    "f706gst--2025.pdf": "02e2692bd45c688f6f505b2d3e4e80bfdfd8055b1283d40f4dad4777a6306d1e",
    "i706gst--2025.pdf": "a1082c204c40ceb78c96a91a9c9fae2f640881b09c0cfc3c8bbe2d9dc34ff264",
}


def _money_value(text, label):
    if isinstance(text, Decimal):
        text = str(text)
    try:
        value = money(str(text))
    except ValueError:
        raise ValueError(f"Form 706-GS(T) {label} must be a dollar amount with at most two cents.")
    if value < ZERO:
        raise ValueError(f"Form 706-GS(T) {label} cannot be negative.")
    return value


def _percent(text):
    try:
        value = Decimal(str(text))
    except Exception:
        raise ValueError("Form 706-GS(T) Part II line 15 must be a percentage from 0 through 100.")
    if not value.is_finite() or value < ZERO or value > HUNDRED or value.as_tuple().exponent < -4:
        raise ValueError("Form 706-GS(T) Part II line 15 must be a percentage from 0 through 100 "
                         "with at most four decimals.")
    return value


def _inclusion_ratio(text):
    try:
        value = Decimal(str(text))
    except Exception:
        raise ValueError("Form 706-GS(T) line 25 inclusion ratio must be entered as a decimal.")
    if not value.is_finite() or value < ZERO or value > Decimal("1") \
            or value.as_tuple().exponent != -3:
        raise ValueError("Form 706-GS(T) line 25 inclusion ratio must be from 0 through 1 with "
                         "exactly three decimals (instructions: round to at least 0.001).")
    return value


def _termination_date(text):
    try:
        d = datetime.date.fromisoformat(str(text))
    except ValueError:
        raise ValueError("Form 706-GS(T) termination date must be YYYY-MM-DD.")
    if d.year < FIRST_RATE_YEAR:
        raise ValueError("Form 706-GS(T) terminations before 2013 need the older maximum-rate table; "
                         "not built, refused.")
    return d


def _sum_items(items, key, label):
    total = ZERO
    if items is None:
        return total
    if not isinstance(items, (list, tuple)):
        raise ValueError(f"Form 706-GS(T) {label} items must be a list.")
    for item in items:
        if type(item) is not dict or key not in item or not str(item.get("description") or "").strip():
            raise ValueError(f"Form 706-GS(T) each {label} item needs a description and {key}.")
        total += _money_value(item[key], label)
    return total


def schedule_a(*, termination_date, value_items, general_expenses=(), specific_expenses=(),
               allocation_percent, inclusion_ratio, payments="0.00", reviewed,
               additional_schedules=0, **flags):
    """Compute one Form 706-GS(T) Schedule A and the Part III tax lines for it.

    value_items: list of {"description", "value"} (Part I line 7, column (e)).
    general_expenses: list of {"description", "amount"} (Part II line 11, column (c)).
    specific_expenses: list of {"description", "amount"} (Part III line 17, column (c)).
    allocation_percent: Part II line 15, the percentage allocated to this termination (0-100).
    inclusion_ratio: line 25, exactly three decimals (computed by the reviewer under section 2632).
    payments: Part III line 8 (Form 7004 payment).
    """
    if reviewed is not True:
        raise ValueError("Form 706-GS(T) requires an explicitly reviewed input set.")
    for flag in REFUSED_FLAGS:
        if flags.pop(flag, False):
            raise ValueError(f"Form 706-GS(T) '{flag}' is a Part II answer; give it to form706gst_return.")
    answers = {flag: flags.pop(flag, False) for flag in PART1_FLAGS}
    for flag, value in answers.items():
        if type(value) is not bool:
            raise ValueError(f"Form 706-GS(T) '{flag}' must be True or False.")
    if flags:
        raise ValueError(f"Form 706-GS(T) unknown input: {', '.join(sorted(flags))}.")
    if additional_schedules:
        raise ValueError("Form 706-GS(T) additional Schedules A (Part I line 9, Part II line 13, "
                         "Part III line 19) are not built; put every item in the one list. More than one Schedule A "
                         "(line 6b) goes through form706gst_return.")
    _termination_date(termination_date)
    if not value_items:
        raise ValueError("Form 706-GS(T) Schedule A needs at least one property item in Part I line 7.")

    with localcontext(arithmetic_context()):
        line8 = _sum_items(value_items, "value", "Part I line 7 value")
        line10 = line8 + ZERO                       # line 9 (additional schedules) is 0
        line12 = _sum_items(general_expenses, "amount", "Part II line 11 amount")
        line14 = line12                              # line 13 is 0
        pct = _percent(allocation_percent)
        line16 = money(str((line14 * pct / HUNDRED).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)))
        line18 = _sum_items(specific_expenses, "amount", "Part III line 17 amount")
        line20 = line18                              # line 19 is 0
        line21 = line16 + line20
        line22 = line10
        line23 = line21
        line24 = line22 - line23
        if line24 < ZERO:
            raise ValueError("Form 706-GS(T) line 24 taxable amount is negative; refused.")
        line25 = _inclusion_ratio(inclusion_ratio)
        line26 = MAX_RATE_AFTER_2012
        line27 = line25 * line26
        line28 = money(str((line24 * line27).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)))
        line6a1 = line28
        line7 = line6a1
        line8_pay = _money_value(payments, "Part III line 8 payment")
        line9 = max(line7 - line8_pay, ZERO)
        line10a = max(line8_pay - line7, ZERO)

    return {
        "part1_answers": answers,
        "attachments": [PART1_FLAGS[f] for f in PART1_FLAGS if answers[f]],
        "part1_line8": line8, "part1_line10": line10,
        "part2_line12": line12, "part2_line14": line14, "part2_line15": pct, "part2_line16": line16,
        "part3_line18": line18, "part3_line20": line20,
        "part4_line21": line21, "part4_line22": line22, "part4_line23": line23, "part4_line24": line24,
        "part4_line25": line25, "part4_line26": line26, "part4_line27": line27, "part4_line28": line28,
        "part3_line6a1": line6a1, "part3_line7": line7, "part3_line8": line8_pay,
        "part3_line9": line9, "part3_line10a": line10a,
        "sources": dict(SOURCES),
    }


PART2_STATEMENTS = {
    "contributions_since_last": "11",
    "unreported_terminations": "12",
    "not_explicit_trust": "13",
}


def form706gst_return(*, schedules, payments="0.00", statements=None, **answers):
    """The whole Form 706-GS(T): Part II lines 3-5 and Part III lines 6a1-10a.

    schedules: list of schedule_a keyword sets (payments left out; each is one Schedule A, numbered in order).
    A schedule with alternate_valuation True gives each value item a "termination_value" too.
    statements: {"11", "12", "13"} Part IV text, required for each Part II "Yes".
    """
    statements = dict(statements or {})
    for flag in answers:
        if flag not in PART2_STATEMENTS:
            raise ValueError(f"Form 706-GS(T) unknown input: {flag}.")
    for flag, line in PART2_STATEMENTS.items():
        value = answers.get(flag, False)
        if type(value) is not bool:
            raise ValueError(f"Form 706-GS(T) '{flag}' must be True or False.")
        if value and not str(statements.get(line) or "").strip():
            raise ValueError(f"Form 706-GS(T) Part II '{flag}' is Yes: give the Part IV line {line} statement.")
        if not value and line in statements:
            raise ValueError(f"Form 706-GS(T) Part IV line {line} goes with a Part II Yes answer.")
    if type(schedules) is not list or not schedules:
        raise ValueError("Form 706-GS(T) needs at least one Schedule A.")
    results, electing = [], []
    for number, sched in enumerate(schedules, 1):
        if type(sched) is not dict or "payments" in sched:
            raise ValueError(f"Form 706-GS(T) Schedule A {number}: give its inputs as a dict, without payments.")
        needed = {"termination_date", "value_items", "allocation_percent", "inclusion_ratio", "reviewed"}
        if not needed <= set(sched):
            raise ValueError(f"Form 706-GS(T) Schedule A {number} needs " + ", ".join(sorted(needed - set(sched))) + ".")
        alt = sched.get("alternate_valuation", False)
        if alt is True:
            items = sched.get("value_items") or []
            if not isinstance(items, (list, tuple)) or not items or any(
                    type(i) is not dict or "termination_value" not in i or "description" not in i for i in items):
                raise ValueError(f"Form 706-GS(T) Schedule A {number}: alternate valuation needs each item's "
                                 "termination_value to test the election.")
            plain = [{k: v for k, v in i.items() if k != "termination_value"} for i in items]
            at_term = [{"description": i["description"], "value": i["termination_value"]} for i in items]
            result = schedule_a(**{**sched, "value_items": plain})
            base_case = schedule_a(**{**sched, "value_items": at_term, "alternate_valuation": False})
            electing.append((str(sched["termination_date"]), result, base_case))
        else:
            result = schedule_a(**sched)
        results.append(result)
    # i706gst--2025 Line 6: the election covers all terminations in the trust at the same time as, and as a
    # result of, one death, and must lower both their total value and their total net GST tax.
    dates = {d for d, _, _ in electing}
    for sched, result in zip(schedules, results):
        if str(sched["termination_date"]) in dates and not result["part1_answers"]["alternate_valuation"]:
            raise ValueError("Form 706-GS(T) alternate valuation must cover every termination at that death; "
                             "check line 6 on each of its Schedules A.")
    for date in sorted(dates):
        group = [(r, b) for d, r, b in electing if d == date]
        alt_value = sum((r["part1_line10"] for r, _ in group), ZERO)
        term_value = sum((b["part1_line10"] for _, b in group), ZERO)
        alt_tax = sum((r["part4_line28"] for r, _ in group), ZERO)
        term_tax = sum((b["part4_line28"] for _, b in group), ZERO)
        if not (alt_value < term_value and alt_tax < term_tax):
            raise ValueError(f"Form 706-GS(T) alternate valuation for the terminations on {date} must lower both "
                             "their total value and total GST tax (i706gst--2025, Line 6); refused.")
    taxes = [r["part4_line28"] for r in results]
    lines6a = {f"6a{n}": taxes[n - 1] for n in range(1, min(6, len(taxes)) + 1)}
    line6b = sum(taxes[6:], ZERO)
    with localcontext(arithmetic_context()):
        line7 = sum(lines6a.values(), ZERO) + line6b
        line8 = _money_value(payments, "Part III line 8 payment")
        line9 = max(line7 - line8, ZERO)
        line10a = max(line8 - line7, ZERO)
    return {"schedules": results, **lines6a, "6b": line6b, "7": line7, "8": line8, "9": line9, "10a": line10a,
            "part2_answers": {k: answers.get(k, False) for k in PART2_STATEMENTS},
            "part4": {line: statements[line] for line in ("11", "12", "13") if line in statements},
            "sources": dict(SOURCES)}
