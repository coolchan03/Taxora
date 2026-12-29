"""Oklahoma Form 513 (resident estates and trusts), 2025. Official packet, hash-pinned in data/ok-2025-sources-sha256.json.

Column B deductions are the federal amount times Oklahoma income over federal income (at most 100 percent), unless an Oklahoma amount is entered
because it is allocated directly. The tax is the packet's trusts and estates table, which equals the single column of the Form 511 table up to 81,000.
Entered: taxes and capital gain deduction (Form 561-F) in column B, the distribution deduction, Form 511-CR credits, late charges.
Form 513-NR (Oklahoma Nonresident Fiduciary Return of Income, 2025 packet pages 20-24) is computed by compute_513_nr:
income lines 1-9 in the federal and Oklahoma columns; additions and subtractions (lines 10-18); Oklahoma income
percentage line 20 = line 19 Oklahoma source / line 19a all sources, capped at 100% (four decimals); line 26 taxable
income = 19a - 24 - 25b + 25a; tax line 27 from the trusts and estates table; line 29 = line 27 x line 20 percentage;
credits line 30, payments lines 32-37, overpayment lines 39-41 and tax due, interest and penalty lines 42-45.
Refused: the special tax of electing small business and charitable trusts on Form 513; Form 513 itself stays for residents.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, whole
from taxora._state_sheet import at_most, sheet, total
from taxora.release_scope import require_state_package
from taxora.state_ok_form511 import tax_2025
from .diagnostics import refuse

FORM = "Form 513"
_INCOME = (("1", "interest"), ("4", "dividends"), ("5", "business income"), ("6", "capital gain"), ("7", "rents partnerships and trusts"),
           ("8", "farm income"), ("9", "ordinary gain"), ("10", "other income"))
_PRORATED = (("12", "interest paid"), ("14", "fiduciary fees"), ("15", "charitable"), ("16", "professional fees"), ("18", "other deductions"),
             ("20", "federal estate tax"))


def fiduciary_tax(taxable_income):
    require_state_package("OK")
    income = max(ZERO, whole(Decimal(taxable_income)))
    return whole(3660 + (income - 81000) * Decimal("0.0475")) if income >= 81000 else tax_2025("single", str(income))


@sheet("OK", FORM, "; ".join(f"{n}a {w} federal; {n}b {w} oklahoma" for n, w in _INCOME) + "; 2a us obligation interest; 3b state and municipal interest; "
       + "; ".join(f"{n}a {w} federal; {n}b {w} allocated directly" for n, w in _PRORATED)
       + "; 13a taxes federal; 13b taxes oklahoma; 17b oklahoma capital gain deduction; 19a distribution deduction federal; 19b distribution deduction oklahoma; "
       "21a exemption federal; 23a federal depreciation added back; 23b oklahoma bonus depreciation; r housing credit recapture or section 965 installment; "
       "26 credits form 511cr; 28 estimated tax payments; 29 paid with extension; 30 oklahoma withholding; 31 refundable credit form 578; "
       "32 paid with original return; 33 refund or overpayment applied before; 36 credited to 2026; 39 underpayment interest; 40a late penalty; 40b late interest",
       signed=" ".join(f"{n}{c}" for n in range(5, 11) for c in "ab"), nonresident=False, special_trust=False)
def compute(l, nonresident, special_trust):
    require_state_package("OK")
    if nonresident:
        raise refuse(FORM, 'n/a', f"{FORM} is for residents. A nonresident estate or trust uses Form 513-NR (compute_513_nr).", f"{FORM} is for residents. Use Form 513-NR for a nonresident estate or trust.")
    if special_trust:
        raise refuse(FORM, 'n/a', f"{FORM}: an electing small business or charitable trust attaches its own tax computation, which is not supported.", f"{FORM}: an electing small business or charitable trust attaches its own tax computation, which is not supported.")
    for c in "ab":
        l["11" + c] = sum((l.get(f"{n}{c}", ZERO) for n in range(1, 11)), ZERO)

    def ratio(bottom):
        return min(Decimal(1), max(ZERO, l["11b"]) / bottom) if bottom > 0 else ZERO
    for n, _ in _PRORATED:
        l[n + "b"] = l[n + "b"] or whole(l[n + "a"] * ratio(l["11a"]))
    l["21b"] = whole(l["21a"] * ratio(l["11a"] - l["2a"]))
    for c in "ab":
        l["22" + c] = sum((l.get(f"{n}{c}", ZERO) for n in range(12, 22)), ZERO)
    l["24a"] = l["11a"] - l["22a"]
    l["24b"] = l["11b"] - l["22b"] + l["23a"] - l["23b"]
    l["25"] = fiduciary_tax(l["24b"]) + l.pop("r")
    at_most(FORM, l, "26", l["25"], "the tax on line 25")
    l["27"] = l["25"] - l["26"]
    l["34"] = total(l, "28", "29", "30", "31", "32") - l["33"]
    l["35"], l["38"] = max(ZERO, l["34"] - l["27"]), max(ZERO, l["27"] - l["34"])
    at_most(FORM, l, "36", l["35"], "the overpayment on line 35")
    l["37"] = l["35"] - l["36"]
    l["41"] = total(l, "38", "39", "40a", "40b")


_NR = "Form 513-NR"
_NR_INCOME = (("1", "interest"), ("2", "dividends"), ("3", "business income or (loss)"), ("4", "capital gain or (loss)"),
              ("5", "rents, royalties, partnerships, other estates and trusts"), ("6", "farm income or (loss)"),
              ("7", "ordinary gain or (loss)"), ("8", "other income"))
_NR_BOXES = ("; ".join(f"{n}a {w} federal; {n}b {w} oklahoma" for n, w in _NR_INCOME)
             + "; 10a state and municipal bond interest federal; 10b state and municipal bond interest oklahoma; "
               "11a other additions federal; 11b other additions oklahoma; 13a interest on us obligations federal; "
               "13b interest on us obligations oklahoma; 14b other year net operating loss oklahoma; "
               "15a oklahoma depletion federal; 15b oklahoma depletion oklahoma; 16a oklahoma capital gain deduction federal; "
               "16b oklahoma capital gain deduction oklahoma; 17a income distribution deduction federal; "
               "17b income distribution deduction oklahoma; 21a interest taxes fiduciary fees attorney accountant and preparer fees; "
               "22a federal estate tax deduction charitable income distribution and other deductions; 23a exemption; "
               "25a addback duplicated federal depreciation; 25b subtract oklahoma bonus depreciation; "
               "30b credits form 511cr; 32b estimated tax payments; 33b paid with extension; 34b oklahoma withholding; "
               "35b refundable credit form 578; 36b paid with original return and after; 37b refunds or overpayment applied; "
               "40b credited to 2026; 43b underpayment of estimated tax interest; 44a delinquent payment penalty; "
               "44b delinquent payment interest")


@sheet("OK", _NR, _NR_BOXES, signed=" ".join(f"{n}{c}" for n in range(3, 9) for c in "ab"))
def compute_513_nr(l):
    """Oklahoma Nonresident Fiduciary Return of Income (Form 513-NR), 2025.

    Lines 1-18 build the federal and Oklahoma columns; line 19 is Oklahoma adjusted gross income from Oklahoma sources,
    line 19a the same from all sources and line 20 the Oklahoma income percentage (four decimals, capped at 100%).
    Line 26 taxable income of the fiduciary is line 19a minus line 24 and line 25b plus line 25a; line 27 is the tax
    from the trusts and estates table and line 29 is line 27 times the line 20 percentage.
    Line 38 totals lines 32 through 36 less line 37 (refunds received or overpayment applied on an amended return);
    the form prints "Total of lines 32 through 37" but line 37 is subtracted as on resident Form 513.
    """
    require_state_package("OK")
    for c in "ab":
        l["9" + c] = sum((l.get(f"{n}{c}", ZERO) for n in range(1, 9)), ZERO)
        l["12" + c] = l["9" + c] + l.get("10" + c, ZERO) + l.get("11" + c, ZERO)
    l["18a"] = sum((l.get(n, ZERO) for n in ("13a", "15a", "16a", "17a")), ZERO)
    l["18b"] = sum((l.get(n, ZERO) for n in ("13b", "14b", "15b", "16b", "17b")), ZERO)
    l["19b"] = l["12b"] - l["18b"]
    l["19a"] = l["12a"] - l["18a"]
    if l["19a"] > 0:
        pct = (l["19b"] * 100 / l["19a"]).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
        pct = min(Decimal("100.0000"), max(ZERO, pct))
    elif l["19b"] == 0:
        pct = ZERO
    else:
        raise refuse(_NR, "20", f"{_NR} line 19a must be positive to figure the Oklahoma income percentage.", "Check the federal and Oklahoma columns on lines 1 through 18.")
    l["20"] = l["28"] = pct
    l["24a"] = sum((l.get(n, ZERO) for n in ("21a", "22a", "23a")), ZERO)
    l["26b"] = l["19a"] - l["24a"] - l.get("25b", ZERO) + l.get("25a", ZERO)
    l["27b"] = fiduciary_tax(l["26b"])
    l["29b"] = whole(l["27b"] * pct / 100)
    at_most(_NR, l, "30b", l["29b"], "the tax on line 29")
    l["31"] = max(ZERO, l["29b"] - l.get("30b", ZERO))
    paid = sum((l.get(n, ZERO) for n in ("32b", "33b", "34b", "35b", "36b")), ZERO)
    l["38"] = max(ZERO, paid - l.get("37b", ZERO))
    l["39"] = max(ZERO, l["38"] - l["31"])
    at_most(_NR, l, "40b", l["39"], "the overpayment on line 39")
    l["41"] = l["39"] - l.get("40b", ZERO)
    l["42"] = max(ZERO, l["31"] - l["38"])
    l["45"] = l["42"] + l.get("43b", ZERO) + l.get("44a", ZERO) + l.get("44b", ZERO)
    return l
