"""Illinois 2025 business returns: Form IL-1120 (corporation), IL-1120-ST (S corporation) and IL-1065 (partnership), entered by line.

Sources (pinned, data/il-2025-sources-sha256.json): the three forms (R-12/25) and their instructions. Rates printed on the forms: replacement tax 2.5% (corporation) and 1.5%
(S corporation, partnership), income tax 7%; pass-through entity tax 4.95% of the entity's PTE income unless Schedule B gives another amount (IL-1065 instructions, line 61).
Net loss deduction: at most $500,000 for a corporation (IL-1120 instructions, line 38). IL-1065 exemption: $1,000 by the Illinois share, none when line 13 is over $250,000.
Typed, not computed: amounts from Schedules M, NB, 80/20, 1299, 4255, NLD, B and Forms IL-4562, IL-477, IL-2220, and the surcharges.
Refused: a unitary (combined) return with Schedule UB, and special apportionment formulas; the factor is sales in Illinois over sales everywhere, six decimals.
"""
from decimal import Decimal

from taxora._state_business import over, read, reviewed_only, share, split_ratio, times, total
from taxora.entry_state_tables import record
from taxora.release_scope import require_state_package
from taxora.whole_dollars import ZERO, amount
from .diagnostics import refuse

S = lambda a, z: [str(i) for i in range(a, z + 1)]
_b = lambda text: tuple((k.strip(), f"Line {k.strip()}: {v.strip()}") for k, v in (x.split("=") for x in text.split(";")))
INCOME_1120 = _b("1=federal taxable income; 2=federal net operating loss deduction; 3=state and municipal interest; 4=Illinois taxes deducted; 5=special depreciation addition; 6=related-party expense additions; "
                 "7=share of additions, K-1-P or K-1-T; 8=other additions, Schedule M")
LESS_1120 = _b("10=U.S. Treasury interest; 11=River Edge dividend subtraction; 12=River Edge interest subtraction; 13=High Impact Business dividends; 14=High Impact Business interest; 15=contribution subtraction; "
               "16=job training contributions; 17=foreign dividend subtraction; 18=special depreciation subtraction; 19=related-party expense subtraction; 20=share of subtractions, K-1-P or K-1-T; "
               "21=other subtractions, Schedule M")
APPORTION_1120 = _b("24=nonbusiness income; 25=business income from pass-through entities; 28=sales everywhere; 29=sales inside Illinois; 32=Illinois nonbusiness income; 33=Illinois income from pass-through entities")
TAX_1120 = _b("36=discharge of indebtedness adjustment; 38=net loss deduction; 41=recapture, replacement tax credits; 43=investment credits; 46=recapture, income tax credits; 48=income tax credits; "
              "51=foreign insurer reduction, replacement tax; 54=foreign insurer reduction, income tax; 56=medical cannabis surcharge; 57=gaming licensee surcharge; 59=underpayment penalty; "
              "61a=previous overpayments; 61b=payments made; 61c=pass-through withholding; 61d=pass-through entity tax credit; 61e=withholding, W-2G; 64=credited forward")
INCOME_K = _b("1=ordinary income; 2=rental real estate income; 3=other rental income; 4=portfolio income; 5=section 1231 gain; 6=other income; 8=charitable contributions; 9=section 179 expense; "
              "10=interest on investment debt; 11=other expense")
_ADD = "15=state and municipal interest; 16=Illinois taxes deducted; 17=special depreciation addition; 18=related-party expense addition; 19=share of additions, K-1-P or K-1-T; "
_LESS = "30=special depreciation subtraction; 31=related-party expense subtraction; 32=share of subtractions, K-1-P or K-1-T; 33=other subtractions, Schedule M"
CHANGES_ST = _b(_ADD + "20=loss of shareholders subject to replacement tax; 21=other additions, Schedule M; 23=U.S. Treasury interest; 24=income of shareholders subject to replacement tax; "
                "25=River Edge dividends; 26=River Edge interest; 27=High Impact Business dividends; 28=High Impact Business interest; 29=contribution subtraction; " + _LESS)
CHANGES_1065 = _b(_ADD + "20=guaranteed payments; 21=loss of partners subject to replacement tax; 22=other additions, Schedule M; 24=U.S. Treasury interest; 25=1969 valuation limitation; "
                  "26=personal service income or partner compensation; 27=income of partners subject to replacement tax; 28=River Edge dividends; 29=High Impact Business dividends; " + _LESS)
APPORTION_K = _b("36=nonbusiness income; 37=business income from pass-through entities; 40=sales everywhere; 41=sales inside Illinois; 44=Illinois nonbusiness income; 45=Illinois income from pass-through entities")
_PAY = "60=pass-through entity income; 61=pass-through entity tax, when not 4.95% of line 60; 63=underpayment penalty; 65a=previous overpayments; 65b=payments made; 65c=pass-through withholding; 65d=withholding, W-2G; 68=credited forward"
TAX_ST = _b("48=discharge of indebtedness adjustment; 50=net loss deduction; 53=recapture of investment credits; 55=investment credits; 57=medical cannabis surcharge; 58=gaming licensee surcharge; "
            "59=pass-through withholding owed; " + _PAY)
TAX_1065 = _b("48=net loss deduction; 55=recapture of investment credits; 57=investment credits; 59a=pass-through withholding owed; 59b=investment partnership withholding; " + _PAY)
ENTRY_TABLES = {"income": record(*INCOME_1120), "subtractions": record(*LESS_1120), "apportionment": record(*APPORTION_1120), "tax_lines": record(*TAX_1120), "federal": record(*INCOME_K),
                "changes_st": record(*CHANGES_ST), "changes_1065": record(*CHANGES_1065), "allocation": record(*APPORTION_K), "tax_lines_st": record(*TAX_ST), "tax_lines_1065": record(*TAX_1065)}
ENTRY_CAPTIONS = {"income": "Step 2: income or loss", "subtractions": "Step 3: subtractions", "apportionment": "Step 4: income allocable to Illinois (business outside Illinois)", "tax_lines": "Steps 5-8: tax and payments",
                  "federal": "Steps 2-3: income from federal Schedule K", "changes_st": "Steps 4-5: additions and subtractions", "changes_1065": "Steps 4-5: additions and subtractions",
                  "allocation": "Step 6: income allocable to Illinois (business outside Illinois)", "tax_lines_st": "Steps 7-10: tax and payments", "tax_lines_1065": "Steps 7-10: tax and payments",
                  "investment_partnership": "Investment partnership (no replacement tax)"}


def _allocate(out, base, entered, boxes, first):
    """The allocation step: 11 lines from `first` (nonbusiness, pass-through, sum, business, sales, sales, factor, three Illinois amounts, total)."""
    n = lambda i: str(first + i)
    out.update(read("Illinois", entered, boxes, (n(0), n(1), n(8), n(9))))
    out[n(2)] = out[n(0)] + out[n(1)]
    out[n(3)] = base - out[n(2)]
    factor = share("Illinois", "apportionment factor", out[n(5)], out[n(4)], 6)
    out[n(6) + "w"], out[n(6) + "f"] = split_ratio(factor, 6)
    out[n(7)] = times(out[n(3)], factor)
    out[n(10)] = total(out, (n(7), n(8), n(9)))
    return out[n(10)]


def _loss_deduction(income, claimed, cap=None):
    if claimed and claimed > max(income, ZERO):
        raise refuse('State IL Business', 'n/a', "Illinois net loss deduction cannot be more than the income.", "Illinois net loss deduction cannot be more than the income.")
    if cap and claimed > cap:
        raise refuse('State IL Business', 'n/a', f"Illinois net loss deduction is limited to ${cap:,} for 2025.", f"Illinois net loss deduction is limited to ${cap:,} for 2025.")


def _balance(out, owed, first, pay, credit):
    """Total payments, overpayment, credited forward (typed), refund; the tax due is `credit` + 3."""
    n = lambda i: str(first + i)
    out[n(0)] = total(out, pay)
    out[n(1)] = over(out[n(0)], owed)
    if out[credit] > out[n(1)]:
        raise refuse('State IL Business', 'n/a', "Illinois: the amount credited forward cannot be more than the overpayment.", "Illinois: the amount credited forward cannot be more than the overpayment.")
    out[str(int(credit) + 1)] = out[n(1)] - out[credit]
    out[str(int(credit) + 3)] = over(owed, out[n(0)])


def _debt(out, line, base):
    if out[line] and out[line] > max(-base, ZERO):
        raise refuse('State IL Business', 'n/a', "Illinois discharge of indebtedness adjustment can only reduce a loss to zero.", "Illinois discharge of indebtedness adjustment can only reduce a loss to zero.")


def compute_il1120(*, income=None, subtractions=None, apportionment=None, tax_lines=None, reviewed=False):
    """Form IL-1120, Steps 2 to 8."""
    require_state_package("IL")
    reviewed_only("Illinois", "Form IL-1120", reviewed)
    out = read("Illinois", income, INCOME_1120, ("1", "7", "8"))
    out["9"] = total(out, S(1, 8))
    out.update(read("Illinois", subtractions, LESS_1120))
    out["22"] = total(out, S(10, 21))
    out["23"] = out["35"] = out["9"] - out["22"]
    if apportionment:
        out["35"] = _allocate(out, out["23"], apportionment, APPORTION_1120, 24)
    out.update(read("Illinois", tax_lines, TAX_1120))
    _debt(out, "36", out["35"])
    out["37"] = out["35"] + out["36"]
    _loss_deduction(out["37"], out["38"], 500000)
    out["39"] = out["37"] - out["38"]
    out["40"], out["45"] = (times(max(out["39"], ZERO), r) for r in ("0.025", "0.07"))
    out["42"], out["47"] = out["40"] + out["41"], out["45"] + out["46"]
    out["44"] = out["50"] = over(out["42"], out["43"])
    out["49"] = out["53"] = over(out["47"], out["48"])
    if out["51"] > out["50"] or out["54"] > out["53"]:
        raise refuse('State IL Business', 'n/a', "Illinois foreign insurer reductions cannot be more than the tax.", "Illinois foreign insurer reductions cannot be more than the tax.")
    out["52"], out["55"] = out["50"] - out["51"], out["53"] - out["54"]
    out["58"] = total(out, ("52", "55", "56", "57"))
    out["60"] = out["58"] + out["59"]
    _balance(out, out["60"], 62, ("61a", "61b", "61c", "61d", "61e"), "64")
    return out


def _schedule_k_income(out, federal):
    out.update(read("Illinois", federal, INCOME_K, S(1, 6)))
    out["7"], out["12"] = total(out, S(1, 6)), total(out, S(8, 11))
    out["13"] = out["14"] = out["7"] - out["12"]


def _entity_tax(out, tax_boxes_line61):
    if not out["61"] and not tax_boxes_line61:
        out["61"] = times(out["60"], "0.0495")
    if out["61"] and not out["60"]:
        raise refuse('State IL Business', '60', "Illinois pass-through entity tax needs the entity's income on line 60.", "Illinois pass-through entity tax needs the entity's income on line 60.")


def compute_il1120st(*, federal=None, changes_st=None, allocation=None, tax_lines_st=None, reviewed=False):
    """Form IL-1120-ST, Steps 2 to 10."""
    require_state_package("IL")
    reviewed_only("Illinois", "Form IL-1120-ST", reviewed)
    out = {}
    _schedule_k_income(out, federal)
    out.update(read("Illinois", changes_st, CHANGES_ST, ("19", "21")))
    out["22"], out["34"] = total(out, S(14, 21)), total(out, S(23, 33))
    out["35"] = out["47"] = out["22"] - out["34"]
    if allocation:
        out["47"] = _allocate(out, out["35"], allocation, APPORTION_K, 36)
    out.update(read("Illinois", tax_lines_st, TAX_ST))
    _debt(out, "48", out["47"])
    out["49"] = out["47"] + out["48"]
    _loss_deduction(out["49"], out["50"])
    out["51"] = out["49"] - out["50"]
    out["52"] = times(max(out["51"], ZERO), "0.015")
    out["54"] = out["52"] + out["53"]
    out["56"] = over(out["54"], out["55"])
    _entity_tax(out, (tax_lines_st or {}).get("61"))
    out["62"] = total(out, ("56", "57", "58", "59", "61"))
    out["64"] = out["62"] + out["63"]
    _balance(out, out["64"], 66, ("65a", "65b", "65c", "65d"), "68")
    return out


def compute_il1065(*, investment_partnership=False, federal=None, changes_1065=None, allocation=None, tax_lines_1065=None, reviewed=False):
    """Form IL-1065, Steps 2 to 10."""
    require_state_package("IL")
    reviewed_only("Illinois", "Form IL-1065", reviewed)
    out = {}
    _schedule_k_income(out, federal)
    out.update(read("Illinois", changes_1065, CHANGES_1065, ("19", "22")))
    out["23"], out["34"] = total(out, S(14, 22)), total(out, S(24, 33))
    out["35"] = out["47"] = out["50"] = out["23"] - out["34"]
    if allocation:
        out["47"] = _allocate(out, out["35"], allocation, APPORTION_K, 36)
    out.update(read("Illinois", tax_lines_1065, TAX_1065))
    _loss_deduction(out["47"], out["48"])
    out["49"] = out["47"] - out["48"]
    ratio = ZERO if out["50"] <= 0 or out["47"] <= 0 else min(share("Illinois", "exemption", out["47"], out["50"], 6, limit=False), Decimal(1))
    out["51w"], out["51f"] = split_ratio(ratio, 6)
    out["52"] = ZERO if out["13"] > 250000 or out["49"] <= 0 else min(times(Decimal(1000), ratio), out["49"])
    out["53"] = out["49"] - out["52"]
    if investment_partnership:
        if out["55"] or out["57"]:
            raise refuse('State IL Business', 'n/a', "Illinois: an investment partnership skips Step 8.", "Illinois: an investment partnership skips Step 8.")
    else:
        if out["59b"]:
            raise refuse('State IL Business', '59b', "Illinois line 59b is for an investment partnership.", "Illinois line 59b is for an investment partnership.")
        out["54"] = times(max(out["53"], ZERO), "0.015")
        out["56"] = out["54"] + out["55"]
        out["58"] = over(out["56"], out["57"])
    _entity_tax(out, (tax_lines_1065 or {}).get("61"))
    if out["61"] and out["59a"]:
        raise refuse('State IL Business', '59a', "Illinois: line 59a stays blank when line 61 is completed.", "Illinois: line 59a stays blank when line 61 is completed.")
    out["59"] = out["59a"] + out["59b"]
    out["62"] = total(out, ("58", "59", "61"))
    out["64"] = out["62"] + out["63"]
    _balance(out, out["64"], 66, ("65a", "65b", "65c", "65d"), "68")
    return out
