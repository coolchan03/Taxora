"""2025 Form 1120 Schedule C, domestic dividends and section 246(b) worksheet.

Supported input: reviewed domestic dividends on lines 1, 2, 4 and 5, qualified
U.S.-source section 245(a) foreign dividends on lines 6 and 7, qualifying
wholly owned foreign-subsidiary dividends on line 8, specified foreign-source
section 245A dividends on line 13, qualifying FSC foreign-trade dividends on
line 12, licensed SBIC dividends on line 10, and
qualifying nonconsolidated section 243(b) affiliated-
group dividends on line 11. Line 3 takes reviewed dividends on debt-financed
portfolio stock (qualification "section246a_debt_financed_portfolio_stock", with
a "debt_financed" entry of the average indebtedness percentage and the interest
deduction allocable to the dividend): column (c) is 50% (65% for a 20%-owned
corporation) times (100% less the average indebtedness percentage), the reduction
being no more than the allocable interest (sections 246A(a) and 246A(e); i1120
2025 line 3 "Attach a statement ... showing how the amount on line 3, column
(c), was figured" -- ``line3_statement``). The amount entered is the part that
would otherwise qualify under section 243(a)(1), 243(c) or 245(a) (the U.S.-source
portion for a foreign payer; a RIC's notice amount under section 854(b)).
Line 14 takes foreign dividends not reportable on lines 3, 6, 7, 8, 11, 12 or 13
(qualification "line14_no_deduction" with a "provision" naming why no deduction is
allowed), column (a) only, with ``line14_statement``; it lets a foreign payer's
foreign-source remainder of a line 3 dividend tie to page 1 line 4.
Lines 16a-20 (f1120--2025; i1120--2025 lines 16a-20 column (a)) take reviewed amounts from their
own forms: 16a the foreign-source section 964(e)(4) subpart F inclusion eligible for section 245A
(100% in column (c); Form 5471 Schedule I line 1a), 16b and 16c the other subpart F inclusions,
17 GILTI (Form 8992 Part II line 5), 18 the section 78 gross-up, 19 IC-DISC or former DISC
dividends not eligible for a deduction, 20 other dividends (column (a) only; 16b-20 need no
holding-period answer of True). Line 21 (``section247``) is 40% of the smaller of a public utility's
dividends paid on its section 247 preferred stock or taxable income without that deduction (in an
NOL year without the taxable-income limit). Other categories require source workpapers and are
refused here, except section 250 which is supplied by the bounded Form 8993 calculator
from reviewed allocation inputs. Worksheet lines follow the IRS 2025
instructions for lines 9 and 22; unsupported deductions are zero only because
this restricted schema prohibits those categories.
"""
import re
from decimal import Decimal, ROUND_HALF_UP
from urllib.parse import urlsplit

from .money import money
from .source_registry import require_verified

from .diagnostics import refuse

FORM = "Form 1120 Schedule C"


def _line(label):
    match = re.search(r"\bline\s+([0-9]+[A-Za-z]?)", str(label))
    return match.group(1) if match else "n/a"

FORM_SOURCE = require_verified("f1120", 2025)
INSTRUCTIONS_SOURCE = require_verified("i1120", 2025)
ZERO = Decimal("0.00")


def _cent(value):
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _amount(value, label):
    if value is None or isinstance(value, bool):
        raise refuse('Form 1120 Schedule C', _line(label), f"Form 1120 Schedule C {label} is required.", f"Enter Form 1120 Schedule C {label} on the workpaper; enter 0 if none.")
    amount = money(value)
    if amount < ZERO:
        raise refuse('Form 1120 Schedule C', _line(label), f"Form 1120 Schedule C {label} cannot be negative.", f"Enter Form 1120 Schedule C {label} as zero or more.")
    return amount


def _line3_row(row, ownership, qualification):
    """Section 246A on one dividend: (50% or 65%) x (100% - average indebtedness percentage), the
    reduction capped at the interest deduction allocable to the dividend (246A(a), (e))."""
    if qualification != "section246a_debt_financed_portfolio_stock" or row["consolidated_return_member"]:
        raise refuse('Form 1120 Schedule C', '3', "Schedule C line 3 requires a reviewed dividend on debt-financed portfolio stock (section 246A).", 'Mark the dividend section246a_debt_financed_portfolio_stock and give its debt_financed entry, or move it to its own line.')
    if ownership >= 50:
        raise refuse('Form 1120 Schedule C', '3', "Stock owned 50% or more isn't portfolio stock (section 246A(c)(2)).", 'Move the dividend to its own line; section 246A applies only to portfolio stock.')
    d = row["debt_financed"]
    if type(d) is not dict or set(d) != {"average_indebtedness_percent", "allocable_interest", "payer"}:
        raise refuse('Form 1120 Schedule C', '3', "Schedule C line 3 needs the payer, the average indebtedness percentage and the interest deduction allocable to the dividend.", 'Give debt_financed with payer (domestic, foreign_245a or ric), average_indebtedness_percent (0-100) and allocable_interest.')
    if d["payer"] not in ("domestic", "foreign_245a", "ric"):
        raise refuse('Form 1120 Schedule C', '3', "Schedule C line 3 payer must be domestic, foreign_245a or ric.", 'Name the payer: a domestic corporation, a foreign corporation under section 245(a), or a RIC.')
    if d["payer"] == "foreign_245a" and ownership < 10:
        raise refuse('Form 1120 Schedule C', '3', "A section 245(a) dividend needs at least 10% ownership, as on lines 6 and 7.", 'Move the dividend to line 14 if no deduction is allowed.')
    try:
        aip = Decimal(str(d["average_indebtedness_percent"]))
    except Exception:
        aip = Decimal("NaN")
    if not aip.is_finite() or not ZERO < aip <= Decimal("100"):
        raise refuse('Form 1120 Schedule C', '3', "The average indebtedness percentage must be more than 0 and no more than 100 (section 246A(d)).", 'Enter the average portfolio indebtedness over the average adjusted basis for the base period, as a percentage.')
    amount = _amount(row["amount"], "line 3 dividend")
    interest = _amount(d["allocable_interest"], "line 3 allocable interest")
    twenty = ownership >= 20
    rate = Decimal("0.65") if twenty else Decimal("0.50")
    full = _cent(amount * rate)
    reduced = _cent(amount * rate * (Decimal("100") - aip) / Decimal("100"))
    reduction = min(full - reduced, interest)
    return {"source_id": row["source_id"], "payer": d["payer"], "amount": amount, "twenty_percent_owned": twenty,
            "rate": rate, "average_indebtedness_percent": aip, "allocable_interest": interest,
            "reduction": reduction, "deduction": full - reduction}


INCLUSION_LINES = {  # column (a) only (f1120--2025 Schedule C; i1120--2025 lines 16b-20, column (a))
    "16b": "subpart_f_tiered_hybrid", "16c": "subpart_f_other", "17": "section951a_gilti",
    "18": "section78_gross_up", "19": "icdisc_no_drd", "20": "other_dividend"}


def _section247(raw, ti_without, nol_year):
    """i1120 line 21 column (c): section 247 allows public utilities 40% of the smaller of the dividends
    paid on their preferred stock or taxable income figured without this deduction; in an NOL year,
    without the taxable-income limit (section 247(a)(1)(B))."""
    if type(raw) is not dict or set(raw) != {"preferred_dividends_paid", "public_utility", "reviewed"} \
            or raw["public_utility"] is not True or raw["reviewed"] is not True:
        raise refuse('Form 1120 Schedule C', '21', "Schedule C line 21 needs a reviewed public utility's dividends paid on its section 247 preferred stock.", 'Give section247 with preferred_dividends_paid, public_utility True and reviewed True.')
    paid = _amount(raw["preferred_dividends_paid"], "line 21 preferred dividends paid")
    base = paid if nol_year else min(paid, max(ti_without, ZERO))
    return _cent(base * Decimal("0.40"))


def compute(*, workpaper, line28, line4_dividends, nol_deduction="0.00",
            section250_deduction="0.00", section247=None):
    """Calculate Schedule C lines 1, 2, 9, 23, 24 and worksheet 1-30.

    `line28` is Form 1120 taxable income before NOL and special deductions;
    reviewed addbacks reconstruct the worksheet's line 1 without section 1059
    adjustments or a section 1212(a)(1) capital-loss carryback.
    """
    required = {"dividends", "section1059_addback", "capital_loss_carryback_addback", "reviewed"}
    if type(workpaper) is dict and "section247" in workpaper:
        if section247 is not None:
            raise refuse('Form 1120 Schedule C', '21', "Give section247 once, in the workpaper or as an argument.", 'Remove one of the two section247 entries.')
        workpaper = dict(workpaper)
        section247 = workpaper.pop("section247")
    if type(workpaper) is not dict or set(workpaper) != required or workpaper["reviewed"] is not True:
        raise refuse('Form 1120 Schedule C', 'n/a', "Provide a reviewed Form 1120 Schedule C domestic-dividend workpaper.", 'Provide a reviewed Form 1120 Schedule C domestic-dividend workpaper.')
    rows = workpaper["dividends"]
    if type(rows) is not list:
        raise refuse('Form 1120 Schedule C', 'n/a', "Form 1120 Schedule C dividends must be a list of reviewed entries.", 'Give the Schedule C dividends as a list of reviewed dividend entries.')
    line_a = {key: ZERO for key in ("1", "2", "3", "4", "5", "6", "7", "8", "10", "11", "12", "13", "14",
                                    "16a", *INCLUSION_LINES)}
    line3_rows, line14_rows = [], []
    seen = set()
    for index, row in enumerate(rows, 1):
        fields = {"line", "amount", "ownership_percent", "holding_period_met", "source_id",
                  "qualification", "consolidated_return_member", "reviewed"}
        extra = ({"debt_financed"} if type(row) is dict and row.get("line") == "3"
                 else {"provision"} if type(row) is dict and row.get("line") == "14" else set())
        if type(row) is not dict or set(row) != fields | extra or row["reviewed"] is not True:
            raise refuse('Form 1120 Schedule C', 'n/a', f"Schedule C dividend {index} needs reviewed source, ownership and holding-period details.", 'Review each Schedule C dividend row and set all source, ownership and holding-period fields.')
        if type(row["line"]) is not str or row["line"] not in line_a:
            raise refuse('Form 1120 Schedule C', '1', "Only Schedule C dividend lines 1-8, 10-14 and 16a-20 are supported.", 'Move each dividend to a supported line: 1-8, 10-14 or 16a-20.')
        if row["line"] in INCLUSION_LINES:
            if row["qualification"] != INCLUSION_LINES[row["line"]]:
                raise refuse('Form 1120 Schedule C', row["line"], f"Schedule C line {row['line']} takes only a reviewed {INCLUSION_LINES[row['line']]} amount (column (a), no deduction).", f"Mark the entry {INCLUSION_LINES[row['line']]} or move it to its own line.")
            if type(row["holding_period_met"]) is not bool:
                raise refuse('Form 1120 Schedule C', row["line"], "Answer the holding-period question with true or false.", 'Answer the holding-period question with true or false.')
        elif type(row["holding_period_met"]) is not bool or row["holding_period_met"] is not True:
            raise refuse('Form 1120 Schedule C', 'n/a', "Schedule C dividends require review that the section 243 holding-period test is met.", 'Confirm that the section 243 holding-period test is met for each dividend.')
        ownership = Decimal(str(row["ownership_percent"]))
        if not ownership.is_finite() or not ZERO <= ownership <= Decimal("100"):
            raise refuse('Form 1120 Schedule C', 'n/a', "Schedule C dividend ownership must be a percentage from 0 through 100.", 'Enter the ownership percentage as a number from 0 through 100.')
        qualification = row["qualification"]
        if type(row["consolidated_return_member"]) is not bool:
            raise refuse('Form 1120 Schedule C', 'n/a', "Review whether the corporation is a member of a consolidated return.", 'Review whether the corporation is a member of a consolidated return.')
        if row["line"] == "1" and (not ownership < 20 or qualification is not None):
            raise refuse('Form 1120 Schedule C', '1', "Schedule C line 1 requires less than 20% ownership.", 'Check the entry meets: less than 20% ownership.')
        if row["line"] == "2" and (not ownership >= 20 or qualification is not None):
            raise refuse('Form 1120 Schedule C', '2', "Schedule C line 2 requires at least 20% ownership.", 'Check the entry meets: at least 20% ownership.')
        if row["line"] == "3":
            line3_rows.append(_line3_row(row, ownership, qualification))
        if row["line"] == "14":
            provision = row["provision"]
            if qualification != "line14_no_deduction" or type(provision) is not str or not provision.strip():
                raise refuse('Form 1120 Schedule C', '14', "Schedule C line 14 needs a reviewed foreign dividend with the provision under which no deduction is allowed.", 'Mark the dividend line14_no_deduction and name the provision (for example section 245A(e) hybrid dividend or the U.S.-source rule of section 245(a)).')
            line14_rows.append({"source_id": row["source_id"], "amount": _amount(row["amount"], "line 14 dividend"),
                                "provision": provision.strip()})
        if row["line"] == "4" and (not ownership < 20 or qualification != "section244_eligible_public_utility_preferred"):
            raise refuse('Form 1120 Schedule C', '4', "Schedule C line 4 requires under-20% ownership and a qualified section 244 public-utility preferred dividend.", 'Check the entry meets: under-20% ownership and a qualified section 244 public-utility preferred dividend.')
        if row["line"] == "5" and (not ownership >= 20 or qualification != "section244_eligible_public_utility_preferred"):
            raise refuse('Form 1120 Schedule C', '5', "Schedule C line 5 requires at-least-20% ownership and a qualified section 244 public-utility preferred dividend.", 'Check the entry meets: at-least-20% ownership and a qualified section 244 public-utility preferred dividend.')
        if row["line"] == "6" and (not Decimal("10") <= ownership < 20
                                      or qualification != "section245a_eligible_us_source_foreign_dividend"):
            raise refuse('Form 1120 Schedule C', '6', "Schedule C line 6 requires 10%-to-under-20% ownership and a reviewed U.S.-source section 245(a) foreign dividend.", 'Check the entry meets: 10%-to-under-20% ownership and a reviewed U.S.-source section 245(a) foreign dividend.')
        if row["line"] == "7" and (not ownership >= 20
                                      or qualification != "section245a_eligible_us_source_foreign_dividend"):
            raise refuse('Form 1120 Schedule C', '7', "Schedule C line 7 requires at-least-20% ownership and a reviewed U.S.-source section 245(a) foreign dividend.", 'Check the entry meets: at-least-20% ownership and a reviewed U.S.-source section 245(a) foreign dividend.')
        if row["line"] == "8" and (ownership != 100
                                      or qualification != "section245b_eligible_wholly_owned_subsidiary"):
            raise refuse('Form 1120 Schedule C', '8', "Schedule C line 8 requires 100% ownership and a reviewed section 245(b) wholly owned subsidiary dividend.", 'Check the entry meets: 100% ownership and a reviewed section 245(b) wholly owned subsidiary dividend.')
        if row["line"] == "16a" and qualification != "section964e4_subpart_f_245a":
            raise refuse('Form 1120 Schedule C', '16a', "Schedule C line 16a takes the foreign-source subpart F inclusion from a CFC's sale of lower-tier stock under section 964(e)(4) that is eligible for section 245A (Form 5471 Schedule I line 1a).", 'Mark the inclusion section964e4_subpart_f_245a; put any ineligible part on line 16c.')
        if row["line"] == "13" and (not ownership >= 10
                                       or qualification != "section245a_eligible_specified_10pct_foreign_dividend"):
            raise refuse('Form 1120 Schedule C', '13', "Schedule C line 13 requires at-least-10% ownership and a reviewed section 245A eligible specified foreign dividend.", 'Check the entry meets: at-least-10% ownership and a reviewed section 245A eligible specified foreign dividend.')
        if row["line"] == "12" and qualification != "section245c1a_eligible_fsc_foreign_trade_dividend":
            raise refuse('Form 1120 Schedule C', '12', "Schedule C line 12 requires a reviewed FSC dividend attributable to foreign trade income and eligible under section 245(c)(1)(A).", 'Use only entries with a reviewed FSC dividend attributable to foreign trade income and eligible under section 245(c)(1)(A).')
        if row["line"] == "10" and qualification != "sbic_federal_licensee":
            raise refuse('Form 1120 Schedule C', '10', "Schedule C line 10 requires review that the corporation was a federal SBIC licensee when it received the dividend.", 'Confirm that the corporation was a federal SBIC licensee when it received the dividend.')
        if row["line"] == "11" and (not ownership >= 80 or row["consolidated_return_member"]
                                     or qualification != "section243b_qualified"):
            raise refuse('Form 1120 Schedule C', '11', "Schedule C line 11 requires a qualifying section 243(b) affiliated-group dividend and nonconsolidated treatment.", 'Check the entry meets: a qualifying section 243(b) affiliated-group dividend and nonconsolidated treatment.')
        source_id = row["source_id"]
        if (type(source_id) is not str or not source_id.strip() or source_id.strip() != source_id
                or not source_id.isprintable() or "|" in source_id or source_id in seen):
            raise refuse('Form 1120 Schedule C', 'n/a', "Each Schedule C dividend needs a unique printable source identifier.", 'Enter a unique printable source identifier.')
        seen.add(source_id)
        line_a[row["line"]] += _amount(row["amount"], f"line {row['line']} dividend")

    dividends_total = sum(line_a.values(), ZERO)
    if dividends_total != _amount(line4_dividends, "line 4 dividends"):
        raise refuse('Form 1120 Schedule C', '23', "Schedule C line 23 dividends must match Form 1120 page 1 line 4.", 'Correct the entries so Schedule C line 23 dividends match Form 1120 page 1 line 4.')
    line28_value = money(line28)
    taxable_base = (line28_value
                    + _amount(workpaper["section1059_addback"], "section 1059 addback")
                    + _amount(workpaper["capital_loss_carryback_addback"], "capital loss carryback addback"))
    line3_20 = sum((r["deduction"] for r in line3_rows if r["twenty_percent_owned"]), ZERO)
    line3_under = sum((r["deduction"] for r in line3_rows if not r["twenty_percent_owned"]), ZERO)
    line3a_20 = sum((r["amount"] for r in line3_rows if r["twenty_percent_owned"]), ZERO)
    col_c = {"1": line_a["1"] * Decimal("0.50"),
             "2": line_a["2"] * Decimal("0.65"),
             "3": line3_20 + line3_under,
             "4": line_a["4"] * Decimal("0.233"),
             "5": line_a["5"] * Decimal("0.267"),
             "6": line_a["6"] * Decimal("0.50"),
             "7": line_a["7"] * Decimal("0.65"),
             "8": line_a["8"],
             "10": line_a["10"], "11": line_a["11"], "12": line_a["12"], "13": line_a["13"], "14": ZERO,
             "16a": line_a["16a"]}
    col_c = {key: value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
             for key, value in col_c.items()}
    reported_nol = _amount(nol_deduction, "line 29a NOL deduction")
    section250 = _amount(section250_deduction, "Form 8993 section 250 deduction before section 246(b)")
    # i1120 2025 worksheet line 1 starts from page 1 line 28 (before the NOL deduction), and the
    # section 246(b)(2) "year in which an NOL occurs" test looks at this year's loss (section 172(d)(1):
    # figured without the NOL deduction), so an NOL carryover deducted on line 29a changes neither.
    unrestricted_drd = sum((col_c[key] for key in ("1", "2", "3", "4", "5", "6", "7", "8")), ZERO)
    unrestricted_special = (unrestricted_drd + col_c["10"] + col_c["11"] + col_c["12"] + col_c["13"] + col_c["16a"]
                            + section250)

    nol_year = taxable_base - unrestricted_special < ZERO  # this year's own loss (section 172(d)(1))

    def extra(special_before_21):
        line21 = (_section247(section247, line28_value - reported_nol - special_before_21, nol_year)
                  if section247 is not None else ZERO)
        out = {f"line{k}a": line_a[k] for k in ("16a", *INCLUSION_LINES)}
        out.update(line16ac=col_c["16a"], line21=line21)
        return out, line21
    if nol_year:
        more, line21 = extra(unrestricted_special)
        return {**more, "form": "1120 Schedule C", "line1a": line_a["1"], "line1c": col_c["1"],
                "line2a": line_a["2"], "line2c": col_c["2"],
                "line3a": line_a["3"], "line3c": col_c["3"], "line3_statement": line3_rows,
            "line14a": line_a["14"], "line14_statement": line14_rows,
                "line4a": line_a["4"], "line4c": col_c["4"],
                "line5a": line_a["5"], "line5c": col_c["5"],
                "line6a": line_a["6"], "line6c": col_c["6"],
                "line7a": line_a["7"], "line7c": col_c["7"],
                "line8a": line_a["8"], "line8c": col_c["8"],
                "line10a": line_a["10"], "line10c": col_c["10"],
                "line11a": line_a["11"], "line11c": col_c["11"],
                "line12a": line_a["12"], "line12c": col_c["12"],
                "line13a": line_a["13"], "line13c": col_c["13"],
                "line9": unrestricted_drd, "line23": dividends_total,
                "line22": section250, "line24": unrestricted_special + line21, "worksheet": None,
                "section246b_limitation_applies": False,
                "source": {"form": FORM_SOURCE, "instructions": INSTRUCTIONS_SOURCE}}
    # Worksheet lines 1-8. Line 2 includes the 100% deductions entered on lines 10-13.
    # Worksheet line 2 takes lines 10-13; line 16a's section 245A deduction is subtracted the same way as
    # line 13's, since section 246(b)(1) leaves only 243(a)(1), 245(a)/(b) and 250 out of its base.
    w1, w2 = taxable_base, col_c["10"] + col_c["11"] + col_c["12"] + col_c["13"] + col_c["16a"]
    w3, w4 = w1 - w2, _cent((w1 - w2) * Decimal("0.65"))
    w5, w6 = col_c["2"] + line3_20 + col_c["5"] + col_c["7"] + col_c["8"], section250
    w7, w8 = w5 + w6, w4 - w5 - w6
    worksheet = {1: w1, 2: w2, 3: w3, 4: w4, 5: w5, 6: w6, 7: w7}
    if w8 >= ZERO:
        # IRS worksheet: enter line 5 on line 8 when its test is nonnegative.
        worksheet[8] = w5
        worksheet[9] = worksheet[10] = worksheet[11] = worksheet[12] = ZERO
        worksheet[13] = worksheet[14] = worksheet[15] = ZERO
        w12_or_8 = w5
        w15_or_6 = w6
    else:
        if w7 <= ZERO:
            raise refuse('Form 1120 Schedule C', 'n/a', "Schedule C section 246(b) worksheet has an invalid zero denominator.", 'Check the Schedule C dividend amounts and section 246(b) inputs so the worksheet total is not zero.')
        ratio_9 = (w5 / w7).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)
        w10 = w7 - w4
        w11 = _cent(w10 * ratio_9)
        w12 = w5 - w11
        w13 = Decimal("1.000000") - ratio_9
        w14 = _cent(w13 * w10)
        w15 = w6 - w14
        worksheet.update({8: None, 9: ratio_9, 10: w10, 11: w11, 12: w12,
                          13: w13, 14: w14, 15: w15})
        w12_or_8, w15_or_6 = w12, w15

    w16 = line_a["2"] + line3a_20 + line_a["5"] + line_a["7"] + line_a["8"]
    w17 = w3 - w16
    w18 = _cent(w17 * Decimal("0.50"))
    w19 = col_c["1"] + line3_under + col_c["4"] + col_c["6"]
    w20 = w15_or_6 + w19
    w21 = w18 - w20
    worksheet.update({16: w16, 17: w17, 18: w18, 19: w19, 20: w20})
    if w21 >= ZERO:
        # IRS worksheet: enter line 19 on line 21 when its test is nonnegative.
        worksheet[21] = w19
        worksheet[22] = worksheet[23] = worksheet[24] = worksheet[25] = ZERO
        worksheet[26] = worksheet[27] = worksheet[28] = ZERO
        w25_or_19 = w19
        w28_or_15_or_6 = w15_or_6
    else:
        if w20 <= ZERO:
            raise refuse('Form 1120 Schedule C', 'n/a', "Schedule C section 246(b) worksheet has an invalid zero denominator.", 'Check the Schedule C dividend amounts and section 246(b) inputs so the worksheet total is not zero.')
        ratio_22 = (w19 / w20).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)
        w23 = w20 - w18
        w24 = _cent(w23 * ratio_22)
        w25 = w19 - w24
        w26 = Decimal("1.000000") - ratio_22
        w27 = _cent(w23 * w26)
        w28 = w15_or_6 - w27
        worksheet.update({21: None, 22: ratio_22, 23: w23, 24: w24, 25: w25,
                          26: w26, 27: w27, 28: w28})
        w25_or_19 = w25
        w28_or_15_or_6 = w28
    line9 = (w12_or_8 + w25_or_19).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    line9 = max(line9, ZERO)
    line22 = w28_or_15_or_6
    line24 = line9 + col_c["10"] + col_c["11"] + col_c["12"] + col_c["13"] + col_c["16a"] + line22
    more, line21 = extra(line24)
    line24 += line21
    worksheet[29] = line9
    worksheet[30] = w28_or_15_or_6
    return {**more, "form": "1120 Schedule C", "line1a": line_a["1"], "line1c": col_c["1"],
            "line2a": line_a["2"], "line2c": col_c["2"],
            "line3a": line_a["3"], "line3c": col_c["3"], "line3_statement": line3_rows,
            "line14a": line_a["14"], "line14_statement": line14_rows,
            "line4a": line_a["4"], "line4c": col_c["4"],
            "line5a": line_a["5"], "line5c": col_c["5"],
            "line6a": line_a["6"], "line6c": col_c["6"],
            "line7a": line_a["7"], "line7c": col_c["7"],
            "line8a": line_a["8"], "line8c": col_c["8"],
            "line10a": line_a["10"], "line10c": col_c["10"],
            "line11a": line_a["11"], "line11c": col_c["11"],
            "line12a": line_a["12"], "line12c": col_c["12"],
            "line13a": line_a["13"], "line13c": col_c["13"], "line9": line9,
            "line22": line22, "line23": dividends_total, "line24": line24, "worksheet": worksheet,
            "section246b_limitation_applies": True,
            "source": {"form": FORM_SOURCE, "instructions": INSTRUCTIONS_SOURCE}}
