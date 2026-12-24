"""Form 709 (2025) return assembly: Schedule A Part 4, Schedules B, C and D, and Part 2 lines 1-19.

Sources (pinned): f709--2025.pdf; i709--2025.pdf (annual exclusion $19,000, basic exclusion
$13,990,000, basic credit $5,541,800, Table for Computing Gift Tax). The parts are computed by the
already-reviewed modules:
  - Schedule A Part 4: ``form709_schedule_a_deductions`` or, for split gifts, ``form709_split_gifts``
    (lines 1-3, 8-11 on the one-half shares; lines 4-7 are zero because gifts to the spouse and
    charities are not split here);
  - Schedule B lines 1-3 and Schedule C lines 1-5;
  - Schedule D when GST is present (its tax goes to Schedule A Part 4 line 10 and Part 2 line 16);
  - Part 2 lines 1-19 through ``form709_tax.gift_tax``.
Part 2 line 8 is Schedule B line 1, column (c) (credit allowable for prior periods); a
``prior_credits`` entry is accepted only when it equals that total. Line 10 is 20% of the
specific exemption allowed for gifts made after September 8, 1976, and before January 1, 1977
(f709--2025 line 10; ``specific_exemption_1976`` is that exemption, not the line 10 amount; the specific exemption was $30,000 at most, so more is refused). The caller
also supplies the foreign gift tax credit (line 13) and tax prepaid (line 18), each defaulting
to zero. Line 20a is the overpayment, line 18 less line 17 when line 18 is more.

On a split-gift return, gifts to the spouse and gifts that are not split are entered in the
Schedule A Part 4 form (with ``kind``) next to the split gifts (with ``by``); a charitable gift
to a third party is split like any other (``by`` and ``kind`` "charitable").

Schedule D on a split-gift return: each split gift that is a direct skip carries
``direct_skip: True``. The Schedule D items for a donee (both spouses' gifts, as the instructions
list "Gifts made by spouse" in the same Part) must add up to that donee's one-half shares, and their
nontaxable portions can't exceed the annual exclusion Schedule A gave that donee.

Refused (ValueError): a tax year other than 2025; an unreviewed input set; on a split-gift return
with GST, Schedule D items that don't add up to the split direct skips, nontaxable portions above
the donee's exclusion, or a donee with both direct-skip and other split gifts (the exclusion would
have to be divided between them); any refusal from the part modules.
"""
from decimal import Decimal

from taxora.form709_schedule_a_deductions import schedule_a_part4_deductions
from taxora.form709_schedule_d import schedule_d
from taxora.form709_schedules_b_c import BASIC_EXCLUSION_2025, schedule_b, schedule_c
from taxora.form709_split_gifts import split_schedule_a_part4
from taxora.form709_tax import gift_tax
from taxora.money import CENT, money

ZERO = Decimal("0.00")
SPECIFIC_EXEMPTION_MAX = Decimal("30000.00")
FORM = "Form 709"
SCHEMA = "taxora/form709-return/2025/1"


def _amount(label, value):
    if value is None:
        raise ValueError(f"Missing Form 709 {label}; enter 0 if none.")
    amount = money(value if isinstance(value, str) else str(value))
    if amount < 0:
        raise ValueError(f"Form 709 {label} can't be negative.")
    return amount


def build_form709(*, gifts, reviewed, split_eligibility=None, prior_periods=(),
                  basic_exclusion=None, dsue_spouses=(), restored_exclusion="0", gst=None,
                  prior_credits=None, specific_exemption_1976="0", foreign_credit="0", prepaid="0",
                  tax_year=2025):
    """Assemble one reviewed 2025 Form 709 from its reviewed parts.

    ``split_eligibility``: when given, the return is a split-gift return and every gift must use the
    split form ``{"by": "self"|"spouse", "donee", "amount", "interest"}``; ``None`` uses the normal
    Schedule A Part 4 gift form (with ``kind``). ``gst``: ``None`` or keyword arguments for
    ``form709_schedule_d.schedule_d`` without ``reviewed``.
    """
    if type(tax_year) is not int or tax_year != 2025:
        raise ValueError("Form 709 return assembly is built for tax year 2025 only.")
    if reviewed is not True:
        raise ValueError("Form 709 return assembly requires an explicitly reviewed input set.")
    gst_result = None
    if split_eligibility is not None:
        schedule_a = _split_return_schedule_a(gifts, split_eligibility)
        if gst is not None:
            gst_result = schedule_d(**gst, reviewed=True)
            _check_split_direct_skips(gifts, gst, schedule_a)
            schedule_a = dict(schedule_a)
            schedule_a["10"] = gst_result["schedule_a_part4_line_10"]
            schedule_a["11"] = schedule_a["9"] + schedule_a["10"]
    else:
        schedule_a = schedule_a_part4_deductions(gifts=gifts, gst_tax_payable="0", reviewed=True)
        if gst is not None:
            gst_result = schedule_d(**gst, reviewed=True)
            schedule_a = dict(schedule_a)
            schedule_a["10"] = gst_result["schedule_a_part4_line_10"]
            schedule_a["11"] = schedule_a["9"] + schedule_a["10"]

    b = schedule_b(periods=prior_periods, reviewed=True)
    c = schedule_c(line1=BASIC_EXCLUSION_2025 if basic_exclusion is None else basic_exclusion,
                   dsue_spouses=dsue_spouses, restored_exclusion=restored_exclusion, reviewed=True)

    line7_credit = c["part2_line_7"]
    line13_credit = _amount("line 13 foreign gift tax credit", foreign_credit)
    line16_gst = ZERO if gst_result is None else gst_result["part2_line_16"]
    line18_prepaid = _amount("line 18 tax prepaid", prepaid)
    exemption_1976 = _amount("specific exemption for gifts after Sept. 8, 1976", specific_exemption_1976)
    if exemption_1976 > SPECIFIC_EXEMPTION_MAX:
        raise ValueError("Form 709 line 10: the specific exemption was $30,000 at most.")
    line10_exemption = (exemption_1976 * Decimal("0.20")).quantize(CENT)
    line8_prior = b["1"]["c"]
    if prior_credits is not None and _amount("line 8 prior credits", prior_credits) != line8_prior:
        raise ValueError("Form 709 line 8 must equal Schedule B line 1, column (c); enter the credit "
                         "on each prior period instead.")
    tax = gift_tax(sched_a_line11_current_taxable=str(schedule_a["11"]),
                   sched_b_line3_prior_taxable=str(b["part2_line_2"]),
                   line7_applicable_credit=str(line7_credit), line8_prior_credits=str(line8_prior),
                   line10_specific_exemption=str(line10_exemption),
                   line13_foreign_credit=str(line13_credit), line16_gst_tax=str(line16_gst),
                   line18_prepaid=str(line18_prepaid))
    lines = {
        "1": schedule_a["11"], "2": b["part2_line_2"], "3": tax["3"], "4": tax["4"], "5": tax["5"],
        "6": tax["6"], "7": line7_credit, "8": line8_prior, "9": tax["9"], "10": line10_exemption,
        "11": tax["11"], "12": tax["12"], "13": line13_credit, "14": tax["14"], "15": tax["15"],
        "16": line16_gst, "17": tax["17"], "18": line18_prepaid, "19": tax["19"],
        "20a": max(line18_prepaid - tax["17"], ZERO),
    }
    return {"schema": SCHEMA, "form": FORM, "tax_year": 2025, "schedule_a_part4": schedule_a,
            "schedule_b": b, "schedule_c": c, "schedule_d": gst_result, "part2": lines,
            "gift_tax_payable": lines["19"]}


def _split_return_schedule_a(gifts, eligibility):
    """Schedule A Part 4 for a split-gift return: split gifts at one-half, other gifts whole."""
    split = [g for g in gifts if "by" in g]
    whole = [g for g in gifts if "by" not in g]
    for g in whole:
        if g.get("kind") not in ("marital", "noncitizen_spouse"):
            raise ValueError("Form 709 split-gift return: every gift to a third party must be split "
                             "(enter it with 'by'); only gifts to the spouse are entered whole.")
    if not split:
        raise ValueError("Form 709 split-gift return needs at least one split gift.")
    check = split_schedule_a_part4(
        gifts=[{k: v for k, v in g.items() if k != "kind"} for g in split],
        eligibility=eligibility, reviewed=True)
    halves = []
    for g, h in zip(split, check["by_donee_gifts"]):
        kind = g.get("kind", "other")
        if kind not in ("other", "charitable"):
            raise ValueError("Form 709 split gifts go to third parties: kind 'other' or 'charitable'.")
        halves.append({"donee": h["donee"], "amount": h["amount"], "interest": h["interest"],
                       "kind": kind})
    result = schedule_a_part4_deductions(gifts=halves + list(whole), gst_tax_payable="0",
                                         reviewed=True)
    result = dict(result)
    result["column_g_total"] = check["column_g_total"]
    return result


def _check_split_direct_skips(gifts, gst, schedule_a):
    """Tie Schedule D Part 1 to the split direct skips (column (c) is Schedule A Part 2 column (i))."""
    halves = {}
    kinds = {}
    for g in gifts:
        if "by" in g:
            kinds.setdefault(g["donee"], set()).add(g.get("direct_skip") is True)
    for donee, flags in kinds.items():
        if len(flags) > 1:
            raise ValueError(f"Form 709 split-gift return with GST: {donee} has both direct skips and "
                             "other gifts; the annual exclusion would have to be divided between them.")
    for g in gifts:
        if "by" in g and g.get("direct_skip") is True:
            amt = money(g["amount"] if isinstance(g["amount"], str) else str(g["amount"]))
            halves[g["donee"]] = halves.get(g["donee"], ZERO) + (amt / 2).quantize(CENT)
    entered, nontaxable = {}, {}
    for it in gst.get("items") or []:
        donee = it.get("donee")
        entered[donee] = entered.get(donee, ZERO) + _amount("Schedule D value", it.get("value"))
        nontaxable[donee] = nontaxable.get(donee, ZERO) + _amount("Schedule D nontaxable portion",
                                                                  it.get("nontaxable"))
    halves = {k: v for k, v in halves.items() if v}
    entered = {k: v for k, v in entered.items() if v}
    if entered != halves:
        raise ValueError("Form 709 Schedule D on a split-gift return: the items for each donee must "
                         "add up to the one-half shares of the split gifts marked direct_skip.")
    by_donee = schedule_a.get("by_donee") or {}
    for donee, amount in nontaxable.items():
        if amount > by_donee.get(donee, {}).get("excluded", ZERO):
            raise ValueError(f"Form 709 Schedule D: the nontaxable portion for {donee} can't be more "
                             "than the annual exclusion Schedule A gave that donee.")
