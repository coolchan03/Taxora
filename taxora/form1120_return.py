"""Form 1120 (2025) return set: entered data to page 1, Schedule J, L, M-1 and M-2 (calculation).

One builder ties the existing pieces together and checks them against each other (calculation only;
printing belongs to the UI and printing work):
  - page 1 lines 1a-30, Schedule C and Schedule J lines 1a-23 from `taxora/form1120_chain.py`
    (f1120--2025.pdf pages 1-3);
  - line 32 (first installment of section 1062 net tax liability, Form 1062 line 15) comes
    from the chain; line 34 estimated tax penalty, then line 35 amount owed and line 36
    overpayment, measured against lines 31, 32 and 34 together (f1120--2025 line 35: "If line 33
    is smaller than the total of lines 31, 32, and 34, enter amount owed"; line 36: "If line 33
    is larger than the total of lines 31, 32, and 34, enter amount overpaid");
  - Schedule L lines 15 and 28 are added up from the entered lines at both dates and must agree;
    item D is Schedule L line 15, column (d) (i1120 2025, "Item D. Total Assets");
  - Schedule M-1 line 10 must equal page 1 line 28. A corporation with total assets of
    $10 million or more at the end of the year must file Schedule M-3 instead of Schedule M-1
    (i1120 2025, Schedules L, M-1, and M-2); Schedule M-3 isn't built here, so that return lists
    it as an open item and takes no Schedule M-1;
  - Schedule M-2 (analysis of Schedule L line 25) starts from Schedule L line 25 at the beginning
    of the year and must end at Schedule L line 25 at the end of the year.
Schedule K question 13 is answered from the figures: "Yes" when total receipts (page 1 line 1a
plus lines 4 through 10) and total assets at the end of the year are both less than $250,000
(f1120--2025 Schedule K question 13; i1120 2025 "Schedules L, M-1, and M-2" and Item D). On
"Yes" the return may leave Schedules L, M-1 and M-2 out (all three as null) and instead give
`small_corporation` with the end-of-year total assets (item D) and the question 13 amount
(cash distributions plus the book value of property distributions). When the schedules are
given, total assets come from Schedule L line 15(d) and the question 13 amount from the
Schedule M-2 cash and property distributions.
Schedule M-3 (f1120sm3, Rev. 12-2019, which the June 2025 instructions say to use): when total
assets are $10 million or more (i1120sm3 2025 "Who Must File": Schedule L line 15(d)), or when
a smaller corporation files it voluntarily instead of Schedule M-1 (i1120 2025), `schedule_m3`
gives Part I lines 4a-10c, Part II rows 1-25 and 28, and Part III rows 1-38, each Part II/III row
in columns (a)-(d). Part I line 11 combines lines 4 through 10 with lines 5a and 6a (printed in
parentheses) subtracted and the losses on 5b and 6b, entered as positive amounts, added. Part III
line 39 goes to Part II line 27 with its sign reversed; line 29a = 26 + 27 + 28 and line 30 =
29a (lines 29b and 29c are for mixed 1120/L/PC groups, which aren't built). Line 30(a) must equal
Part I line 11 and line 30(d) must equal page 1 line 28 (form notes). Each row must satisfy
(a) + (b) + (c) = (d), as every worked example in i1120sm3 2025 does (Part III line 28: 6,000 +
3,000 = 9,000; line 26: 5,000 + (5,000) = 0), and line 28 ("Other items with no differences")
must carry nothing in columns (b) and (c).
Form 4562 Part VI amortization and Part V Section C (`form4562_amortization`, wired through
`taxora/form4562_amortization.return_wiring`): Part VI line 44 goes on page 1 line 26 other
deductions (2025 Instructions for Form 4562, page 19: line 44, "Other deductions or Other
expenses"). The entered `page1.other_deductions` is the line 26 base without that amortization;
the return adds line 44 to it, so the amount is never entered twice. Section C records whether
Section B can be skipped for covered employee vehicles and changes no amount. Both inputs pin
2025 sources, so tax year 2024 refuses them.
`whole_dollars: true` follows i1120 2025 "Rounding Off to Whole Dollars": every amount on the
return is in whole dollars or every amount uses cents. Schedule J lines 1a and 11c are rounded
to the dollar (50 cents and over up), and any entered or computed amount left with cents is
refused, naming its line.
The result is a review draft, never a filed return.
"""
from taxora.diagnostics import DiagnosticError
from decimal import Decimal, ROUND_HALF_UP

from taxora.form1120_chain import compute as compute_page1, settle_page
from taxora.diagnostics import refuse
from taxora.form1120_print import SCHEDULE_L_LINES
from taxora.form2220 import Form2220Error, compute as compute_2220
from taxora import form1120_interest, form1120_sources, form4562_amortization
from taxora.form1120_schedule_k import ScheduleKError, compute as compute_schedule_k
from taxora.money import money
from taxora.schedule_m1 import reconcile as reconcile_m1
from taxora.schedule_m2 import roll_forward as roll_m2
from taxora.schedule_m3_draft import part1_line11 as m3_part1_line11
from taxora import unsupported_forms
from taxora.schedule_m3_part23 import COLUMNS as M3_COLUMNS, PART2_ROWS as M3_PART2_ROWS, \
    PART3_ROWS as M3_PART3_ROWS, part2_totals as m3_part2_totals

ZERO = Decimal("0.00")
M3_THRESHOLD = Decimal("10000000")
ROOT = {"header", "page1", "schedule_l", "schedule_m1", "schedule_m2"}
OPTIONAL = {"credit_to_next_year", "form_8990", "estimated_tax_penalty", "small_corporation", "whole_dollars", "schedule_m3", "form_2220", "sources", "schedule_k", "form4562_amortization"}
PAYMENT_KINDS = {"overpayment_credit": "13", "estimated": "14", "extension_deposit": "17"}
M3_PART1 = ("4a", "5a", "5b", "6a", "6b", "7a", "7b", "7c", "8", "9", "10a", "10b", "10c")
SMALL_LIMIT = Decimal("250000")
RECEIPT_LINES = ("1a", "4", "5", "6", "7", "8", "9", "10")
L_ENTERED = tuple(k for k, _ in SCHEDULE_L_LINES if k not in ("15", "28"))
ASSET_ADD = ("1", "2a", "3", "4", "5", "6", "7", "8", "9", "10a", "11a", "12", "13a", "14")
ASSET_LESS = ("2b", "10b", "11b", "13b")
EQUITY_ADD = ("16", "17", "18", "19", "20", "21", "22a", "22b", "23", "24", "25", "26")
EQUITY_LESS = ("27",)
L_SIGNED = {"25", "26"}  # retained earnings and equity adjustments may be negative


class ReturnError(DiagnosticError):
    """The entered Form 1120 data doesn't make a consistent return."""
    default_form = 'Form 1120'
    default_fix = 'Supply the reviewed Form 1120 schedule input named in the message, then recalculate.'


def _amount(label, value, signed=False):
    try:
        out = money(value)
    except ValueError as exc:
        raise ReturnError(f"Form 1120 {label}: {exc}") from None
    if not signed and out < ZERO:
        raise ReturnError(f"Form 1120 {label} is entered as a positive amount.")
    return out


def _schedule_l(raw):
    if type(raw) is not dict or set(raw) != {"beginning", "ending"}:
        raise ReturnError("schedule_l needs beginning and ending balances.")
    out = {}
    for period in ("beginning", "ending"):
        lines = raw[period]
        if type(lines) is not dict:
            raise ReturnError(f"Schedule L {period} must be an object of line -> amount.")
        unknown = sorted(set(lines) - set(L_ENTERED))
        if unknown:
            raise ReturnError(f"Schedule L {period}: lines 15 and 28 are added up, not entered, and "
                              f"{', '.join(unknown)} isn't an entered line.")
        values = {line: _amount(f"Schedule L line {line} ({period})", lines.get(line, "0"),
                                line in L_SIGNED) for line in L_ENTERED}
        values["15"] = sum((values[l] for l in ASSET_ADD), ZERO) - sum((values[l] for l in ASSET_LESS), ZERO)
        values["28"] = sum((values[l] for l in EQUITY_ADD), ZERO) - sum((values[l] for l in EQUITY_LESS), ZERO)
        if values["15"] != values["28"]:
            raise ReturnError(f"Schedule L {period} of year: total assets {values['15']} do not equal total "
                              f"liabilities and shareholders' equity {values['28']}.")
        out[period] = values
    return out


def _form_2220(raw, result):
    """Form 2220 (2025) from the return itself: line 1 = page 1 line 31 less Schedule J line 3 (CAMT),
    line 2c = Schedule J line 20b (i2220 2025 lines 1 and 2c). Each payment's kind ties it to the
    Schedule J line it is reported on: overpayment credit line 13, estimated payments line 14 and
    deposits with Form 7004 line 17 (i2220 line 11 includes the overpayment credited from 2024;
    a later payment shortens the Part IV period). A Form 4466 quick refund (line 15) isn't built."""
    keys = {"tax_year_begins", "tax_year_ends", "section_338_tax", "line_2a", "line_2b", "prior_year",
            "large_corporation", "payments"}
    if type(raw) is not dict or not keys <= set(raw) or set(raw) - keys - {"adjusted_seasonal", "annualized"}:
        raise ReturnError(f"form_2220 needs exactly: {', '.join(sorted(keys))} (and may give adjusted_seasonal, "
                          "annualized).")
    j = result["schedule_j"]
    if "20b" not in j:
        raise ReturnError("form_2220 needs the reviewed Schedule J payment lines (lines 13-22b), so its "
                          "payments can be tied to lines 13, 14 and 17 and line 2c to line 20b.")
    if j["15"] != 0:
        raise ReturnError("form_2220 with a Form 4466 quick refund (Schedule J line 15) isn't built.")
    # f2220--2025 line 2a: PHC tax (Schedule PH line 26) included on line 1 = Schedule J line 8;
    # line 2b: look-back interest under sections 460(b)(2) and 167(g) = Schedule J lines 9c and 9d.
    for key, expected, where in (("line_2a", j["8"], "Schedule J line 8"),
                                 ("line_2b", j["9c"] + j["9d"], "Schedule J lines 9c and 9d")):
        if _amount(f"Form 2220 {key.replace('_', ' ')}", raw[key]) != expected:
            raise ReturnError(f"Form 2220 {key.replace('_', ' ')} must equal {where} ({expected}).")
    if type(raw["payments"]) is not list:
        raise ReturnError("form_2220 payments must be a list.")
    totals = {line: ZERO for line in PAYMENT_KINDS.values()}
    payments = []
    for i, p in enumerate(raw["payments"], 1):
        if type(p) is not dict or set(p) != {"date", "amount", "kind"} or p["kind"] not in PAYMENT_KINDS:
            raise ReturnError(f"form_2220 payment {i} needs date, amount and kind "
                              f"({', '.join(PAYMENT_KINDS)}).")
        totals[PAYMENT_KINDS[p["kind"]]] += _amount(f"Form 2220 payment {i}", p["amount"])
        payments.append({"date": p["date"], "amount": p["amount"]})
    for line, total in totals.items():
        if total != j[line]:
            raise ReturnError(f"Form 2220 payments reported on Schedule J line {line} add up to {total}, but "
                              f"line {line} is {j[line]}.")
    q2220 = {k: v for k, v in raw.items() if k != "payments"}
    q2220.update(payments=payments, line_1_total_tax=f"{result['31']:.2f}", camt=f"{j['3']:.2f}",
                 line_2c=f"{j['20b']:.2f}")
    try:
        return compute_2220(q2220)
    except Form2220Error as exc:
        raise ReturnError(str(exc)) from None


def build(q, *, tax_year=2025):
    out = _build(q, tax_year=tax_year)
    out["schedule_k"] = _schedule_k(q, out, tax_year=tax_year) if "schedule_k" in q else None
    if q.get("whole_dollars") is True:
        _check_whole(out)
    return out


def _schedule_k(q, out, tax_year=2025):
    """Schedule K questions 1-12 and 14-31 tied to the return (taxora/form1120_schedule_k.py)."""
    result = _schedule_k_compute(q, out)
    seven = result["answers"].get("7") if type(result) is dict else None
    if tax_year == 2025 and seven and seven.get("forms_5472"):
        result["unverified_forms"] = [unsupported_forms.warning("5472", "Schedule K question 7")]
    return result


def _schedule_k_compute(q, out):
    page1 = q["page1"]
    carryover = None
    if page1.get("nol_history") is not None:
        ledger = out["page1"]["nol"]["history"]["ledger"]
        carryover = sum((r["opening"] for r in ledger if not r["expired_before_2025"]), ZERO)
    elif "pre2018_nol_carryover" in page1 and "post2017_nol_carryover" in page1:
        carryover = money(page1["pre2018_nol_carryover"]) + money(page1["post2017_nol_carryover"])
    f3800 = (page1.get("schedule_j_inputs") or {}).get("form_3800") or {}
    try:
        return compute_schedule_k(q["schedule_k"], item_d=out["item_d"], nol_deduction=out["page1"]["29a"],
                                  nol_carryover=carryover, schedule_j=out["schedule_j"],
                                  controlled_group_member=f3800.get("controlled_group_member") is True)
    except ScheduleKError as exc:
        raise ReturnError(str(exc)) from None
    except ValueError as exc:
        raise ReturnError(f"Schedule K: {exc}") from None


def _build(q, *, tax_year=2025):
    """Build a Form 1120 review set from entered data. See the module docstring for the gates."""
    if type(tax_year) is not int or tax_year not in (2024, 2025):
        raise ReturnError("Form 1120 return set supports tax years 2024 and 2025.")
    if type(q) is not dict or not ROOT <= set(q) or set(q) - ROOT - OPTIONAL:
        raise ReturnError(f"The Form 1120 return input needs exactly: {', '.join(sorted(ROOT))} "
                          f"(and may give {', '.join(sorted(OPTIONAL))}).")
    if tax_year == 2024:
        for key, label in (("form_8990", "Form 8990 business interest limit"),
                           ("form_2220", "Form 2220 estimated tax penalty worksheet"),
                           ("schedule_m3", "Schedule M-3"),
                           ("form4562_amortization", "Form 4562 Part VI/Section C amortization")):
            if key in q:
                raise ReturnError(f"{label} is not verified for tax year 2024.")
        if "sources" in q:
            if type(q["sources"]) is not dict or set(q["sources"]) - {"form_1125a", "form_1125e"}:
                raise ReturnError("Only Form 1125-A and Form 1125-E sources are verified for tax year 2024 "
                                  "(Form 4797, Schedule D, Form 4562 and the charitable limit are 2025-only).")
    head = q["header"]
    if type(head) is not dict or set(head) != {"name", "ein"} or \
            any(type(head[k]) is not str or not head[k].strip() for k in head):
        raise ReturnError("header needs the corporation's name and EIN.")
    if type(q["page1"]) is not dict:
        raise ReturnError("page1 must be an object of Form 1120 chain inputs.")
    whole = q.get("whole_dollars", False)
    if type(whole) is not bool:
        raise ReturnError("whole_dollars must be true or false.")
    page1_in = dict(q["page1"])
    if {"credit_to_next_year","estimated_tax_penalty","form_2220"} & page1_in.keys():
        raise ReturnError("Enter the settlement election and penalty only at the return level.")
    if "credit_to_next_year" in q and q["credit_to_next_year"] is None:
        raise ReturnError("Supply a credit amount or omit the election.")
    if whole:
        sj = page1_in.get("schedule_j_inputs") or {}
        if type(sj) is not dict:
            raise ReturnError("Form 1120 page 1: Reviewed Schedule J inputs must be an object.")
        page1_in["schedule_j_inputs"] = dict(sj, whole_dollars=True)
    extras = None
    if "form4562_amortization" in q:
        try:
            extras = form4562_amortization.return_wiring(q["form4562_amortization"], tax_year=tax_year)
        except ValueError as exc:
            raise ReturnError(f"Form 4562 amortization: {exc}") from None
        line44 = money(extras["line44"])
        if line44 != ZERO:
            base = _amount("line 26 other deductions", page1_in.get("other_deductions", "0.00"))
            page1_in["other_deductions"] = f"{base + line44:.2f}"
    sources = None
    form8990 = None

    def run_page(page_in, schedule_j=True):
        found = None
        if "sources" in q:
            page_in, found = form1120_sources.apply(page_in, q["sources"])
        if not schedule_j:
            page_in = {k: v for k, v in page_in.items() if k != "schedule_j_inputs"}
        figured = compute_page1(tax_year=tax_year, **page_in)
        if found is not None:
            form1120_sources.check(figured, found)
        return figured, found

    try:
        if "form_8990" in q:
            if "interest_expense" in page1_in:
                raise refuse("Form 1120", "18", "Line 18 interest is figured from form_8990; don't enter interest_expense too.",
                             "Remove interest_expense from the page 1 inputs, or remove form_8990 if line 18 should be entered directly.")
            first_in = dict(page1_in)
            if first_in.get("nol_deduction") is not None and "post2017_nol_carryover" not in first_in and "nol_history" not in first_in:
                # Line 29a entered without vintages: figure it on each page as a post-2017 carryover.
                first_in.update(pre2018_nol_carryover="0.00", post2017_nol_carryover=first_in["nol_deduction"],
                                nol_deduction=None)
            elif "post2017_nol_carryover" in first_in or first_in.get("nol_history") is not None:
                first_in["nol_deduction"] = None
            # Line 6 page: no Schedule J (credits can't change taxable income). Line 29b stays as
            # entered there: the Schedule C and Form 8993 checks tie to the final page's line 28.
            first_in = {k: v for k, v in first_in.items() if k not in ("schedule_c_inputs", "form8993_inputs")}
            pass_a = lambda line18: run_page(dict(first_in, interest_expense=line18), schedule_j=False)[0]
            _, form8990 = form1120_interest.limit(q["form_8990"], pass_a)
            page1_in = dict(page1_in, interest_expense=f"{form8990['line18']:.2f}")
        result, sources = run_page(page1_in)
    except (TypeError, ValueError) as exc:
        raise ReturnError(f"Form 1120 page 1: {exc}") from None

    form2220 = None
    if "form_2220" in q:
        if "estimated_tax_penalty" in q:
            raise ReturnError("Give line 34 either as estimated_tax_penalty or as form_2220, not both.")
        form2220 = _form_2220(q["form_2220"], result)
        penalty = form2220["penalty"]
        if whole:
            penalty = penalty.quantize(Decimal("1"), rounding=ROUND_HALF_UP).quantize(Decimal("0.01"))
            form2220 = dict(form2220, **{"38": penalty, "penalty": penalty})
    else:
        penalty = _amount("line 34 estimated tax penalty", q.get("estimated_tax_penalty", "0"))
    try:
        settlement = settle_page(result["31"], result["32"], result["payments"], format(penalty, ".2f"),
                                 q.get("credit_to_next_year"), tax_year)
    except ValueError as exc:
        raise ReturnError(str(exc)) from None
    if tax_year == 2024:
        settlement.pop("33")
    result = {**result, **settlement}

    total_receipts = sum((result[line] for line in RECEIPT_LINES), ZERO)
    schedules = (q["schedule_l"], q["schedule_m1"], q["schedule_m2"])
    if all(x is None for x in schedules):
        small = q.get("small_corporation")
        if type(small) is not dict or set(small) != {"total_assets_end", "distributions"}:
            raise ReturnError("Without Schedules L, M-1 and M-2, small_corporation needs total_assets_end "
                              "and distributions (Schedule K question 13).")
        item_d = _amount("item D total assets", small["total_assets_end"])
        if not (total_receipts < SMALL_LIMIT and item_d < SMALL_LIMIT):
            raise ReturnError(f"Schedules L, M-1 and M-2 are required: total receipts ({total_receipts}) and "
                              f"total assets ({item_d}) must both be less than $250,000 to answer "
                              f"Schedule K question 13 \"Yes\".")
        return {"page1": _page1(result), "form_2220": form2220, "form_8990": form8990, "sources": sources,
                "form4562_amortization": extras, "schedule_j": result["schedule_j"],
                "form_1118": result.get("form_1118"),
                "schedule_c": result["schedule_c"], "schedule_l": None, "schedule_m1": None,
                "schedule_m2": None, "item_d": item_d, "schedule_m3_required": False, "schedule_m3": None,
                "schedule_k_13": {"total_receipts": total_receipts, "total_assets_end": item_d,
                                  "answer": "Yes",
                                  "distributions": _amount("Schedule K question 13 distributions",
                                                           small["distributions"])},
                "open_items": [], "can_file": False}
    if "small_corporation" in q:
        raise ReturnError("small_corporation is only for a return that leaves Schedules L, M-1 and M-2 out.")
    if q["schedule_l"] is None or q["schedule_m2"] is None:
        raise ReturnError("Schedules L and M-2 are either both given or (with Schedule M-1, under the "
                          "Schedule K question 13 exception) all left out.")
    sched_l = _schedule_l(q["schedule_l"])
    item_d = sched_l["ending"]["15"]
    open_items = []
    m3_required = item_d >= M3_THRESHOLD
    if tax_year == 2024 and m3_required:
        raise ReturnError("Total assets are $10 million or more: 2024 Schedule M-3 is not built, so the "
                          "2024 return is refused rather than leaving Schedule M-1 in its place.")
    m1_raw = q["schedule_m1"]
    m3_raw = q.get("schedule_m3")
    if m3_required or m3_raw is not None:
        if m1_raw is not None:
            raise ReturnError("Schedule M-3 is filed instead of Schedule M-1 (required at total assets of "
                              "$10 million or more); leave schedule_m1 empty (null).")
        m1 = None
        if m3_raw is None:
            raise ReturnError("Total assets are $10 million or more, so Schedule M-3 is required: give "
                              "schedule_m3 (Parts I-III).")
        m3 = _schedule_m3(m3_raw, result["28"])
    else:
        m3 = None
        if type(m1_raw) is not dict:
            raise ReturnError("schedule_m1 must be an object of Schedule M-1 inputs.")
        try:
            m1 = reconcile_m1(**m1_raw)
        except (TypeError, ValueError) as exc:
            raise ReturnError(f"Schedule M-1: {exc}") from None
        if m1["10"] != result["28"]:
            raise ReturnError(f"Schedule M-1 line 10 ({m1['10']}) does not equal page 1 line 28 ({result['28']}).")

    if type(q["schedule_m2"]) is not dict:
        raise ReturnError("schedule_m2 must be an object of Schedule M-2 inputs.")
    try:
        m2 = roll_m2(**q["schedule_m2"])
    except (TypeError, ValueError) as exc:
        raise ReturnError(f"Schedule M-2: {exc}") from None
    if m2["1"] != sched_l["beginning"]["25"]:
        raise ReturnError(f"Schedule M-2 line 1 ({m2['1']}) does not equal Schedule L line 25 at the "
                          f"beginning of the year ({sched_l['beginning']['25']}).")
    if m2["8"] != sched_l["ending"]["25"]:
        raise ReturnError(f"Schedule M-2 line 8 ({m2['8']}) does not equal Schedule L line 25 at the "
                          f"end of the year ({sched_l['ending']['25']}).")

    small_yes = total_receipts < SMALL_LIMIT and item_d < SMALL_LIMIT
    m2_in = q["schedule_m2"]
    k13 = {"total_receipts": total_receipts, "total_assets_end": item_d,
           "answer": "Yes" if small_yes else "No",
           "distributions": (money(m2_in["cash_distributions"]) + money(m2_in["property_distributions"]))
           if small_yes else None}
    return {"page1": _page1(result), "form_2220": form2220, "form_8990": form8990, "sources": sources,
            "form4562_amortization": extras,
            "schedule_j": result["schedule_j"], "form_1118": result.get("form_1118"),
            "schedule_c": result["schedule_c"],
            "schedule_l": sched_l, "schedule_m1": m1, "schedule_m2": m2, "item_d": item_d,
            "schedule_m3_required": m3_required, "schedule_m3": m3, "schedule_k_13": k13,
            "open_items": open_items,
            "can_file": False}


def _m3_rows(raw, allowed, part):
    if type(raw) is not dict:
        raise ReturnError(f"Schedule M-3 {part} must be an object of line -> columns (a)-(d).")
    unknown = sorted(set(raw) - set(allowed))
    if unknown:
        raise ReturnError(f"Schedule M-3 {part}: {', '.join(unknown)} isn't an entered line.")
    rows = {}
    for line, cols in raw.items():
        if type(cols) is not dict or set(cols) != set(M3_COLUMNS):
            raise ReturnError(f"Schedule M-3 {part} line {line} needs columns a, b, c and d.")
        vals = {c: _amount(f"Schedule M-3 {part} line {line} column ({c})", cols[c], signed=True)
                for c in M3_COLUMNS}
        if vals["a"] + vals["b"] + vals["c"] != vals["d"]:
            raise ReturnError(f"Schedule M-3 {part} line {line}: column (a) {vals['a']} plus (b) {vals['b']} "
                              f"plus (c) {vals['c']} must equal column (d) {vals['d']}.")
        rows[line] = vals
    return rows


def _schedule_m3(raw, line28):
    if type(raw) is not dict or set(raw) != {"part1", "part2", "part3"}:
        raise ReturnError("schedule_m3 needs part1, part2 and part3.")
    p1 = raw["part1"]
    if type(p1) is not dict or set(p1) != set(M3_PART1):
        raise ReturnError(f"Schedule M-3 Part I needs lines {', '.join(M3_PART1)} (enter 0 if none).")
    try:
        line11 = m3_part1_line11(**{f"line{k}": p1[k] for k in M3_PART1})
    except ValueError as exc:
        raise ReturnError(f"Schedule M-3 Part I: {exc}") from None
    part2 = _m3_rows(raw["part2"], list(M3_PART2_ROWS) + ["28"], "Part II")
    part3 = _m3_rows(raw["part3"], M3_PART3_ROWS, "Part III")
    if "28" in part2 and (part2["28"]["b"] or part2["28"]["c"]):
        raise ReturnError("Schedule M-3 Part II line 28 is for items with no differences: columns (b) and (c) "
                          "must be zero.")
    line28_rows = {"28": part2.pop("28")} if "28" in part2 else None
    totals = m3_part2_totals(part2, part3, line28_rows=line28_rows)
    if totals["30"]["a"] != line11:
        raise ReturnError(f"Schedule M-3 Part II line 30 column (a) ({totals['30']['a']}) does not equal "
                          f"Part I line 11 ({line11}).")
    if totals["30"]["d"] != line28:
        raise ReturnError(f"Schedule M-3 Part II line 30 column (d) ({totals['30']['d']}) does not equal "
                          f"Form 1120 page 1 line 28 ({line28}).")
    return {"part1": {"11": line11}, "part2": {**part2, **totals},
            "part3": {**part3, "39": {c: -totals["27"][c] for c in M3_COLUMNS}}}


def _page1(result):
    return {k: v for k, v in result.items()
            if k not in ("schedule_j", "schedule_c", "form_8993", "form_8611", "form_1118", "payments")}


def _check_whole(out):
    """Refuse any amount with cents on a whole-dollar return (i1120 2025 Rounding Off)."""
    parts = [("page 1", out["page1"]), ("Schedule J", out["schedule_j"]),
             ("Schedule K question 13", out["schedule_k_13"])]
    if out.get("schedule_k") is not None:
        parts.append(("Schedule K question", out["schedule_k"]["answers"]))
    if out["schedule_l"] is not None:
        parts += [(f"Schedule L ({p})", out["schedule_l"][p]) for p in ("beginning", "ending")]
    for name in ("schedule_m1", "schedule_m2"):
        if out[name] is not None:
            parts.append((name.replace("schedule_", "Schedule ").replace("m", "M-"), out[name]))
    if out.get("schedule_m3") is not None:
        m3 = out["schedule_m3"]
        parts.append(("Schedule M-3 Part I", m3["part1"]))
        for part in ("part2", "part3"):
            name = "Schedule M-3 Part II" if part == "part2" else "Schedule M-3 Part III"
            parts.append((name, {f"{line}({c})": v for line, cols in m3[part].items() for c, v in cols.items()}))
    for label, lines in parts:
        for line, value in lines.items():
            if isinstance(value, Decimal) and value != value.to_integral_value():
                raise ReturnError(f"whole_dollars: {label} line {line} is {value}; the return must use "
                                  "whole dollars for every amount or cents for every amount.")

