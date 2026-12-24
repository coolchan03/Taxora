"""Oklahoma Form 513 (resident estates and trusts), 2025. Official packet, hash-pinned in data/ok-2025-sources-sha256.json.

Column B deductions are the federal amount times Oklahoma income over federal income (at most 100 percent), unless an Oklahoma amount is entered
because it is allocated directly. The tax is the packet's trusts and estates table, which equals the single column of the Form 511 table up to 81,000.
Entered: taxes and capital gain deduction (Form 561-F) in column B, the distribution deduction, Form 511-CR credits, late charges; line 39 unless Form OW-8-P is given as ow8p (state_ok_ow8p: line 1 = line 25,
  2 = lines 26 and 31, 5 = line 30, payments = lines 28 and 29).
Refused: the special tax of electing small business and charitable trusts; nonresidents (Form 513-NR is `state_ok_513nr`).
"""
from decimal import Decimal

from taxora._state_lines import ZERO, whole
from taxora._state_sheet import at_most, sheet, total
from taxora.release_scope import require_state_package
from taxora.state_ok_form511 import tax_2025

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
       signed=" ".join(f"{n}{c}" for n in range(5, 11) for c in "ab"), nonresident=False, special_trust=False, ow8p=None)
def compute(l, nonresident, special_trust, ow8p):
    require_state_package("OK")
    if nonresident:
        raise ValueError(f"{FORM} is for residents. A nonresident estate or trust uses Form 513-NR (state_ok_513nr.compute_513nr).")
    if special_trust:
        raise ValueError(f"{FORM}: an electing small business or charitable trust attaches its own tax computation, which is not supported.")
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
    if ow8p is not None:
        from taxora.state_ok_ow8p import compute_ow8p
        given = dict(ow8p)
        if l["39"] or {"line1", "line2", "line5", "payments_total"} & set(given):
            raise ValueError(f"{FORM}: Form OW-8-P takes its tax, credits, withholding and payments from this return and fills line 39.")
        l["ow8p"] = compute_ow8p(line1=l["25"], line2=l["26"] + l["31"], line5=l["30"], payments_total=l["28"] + l["29"], **given)
        l["39"] = l["ow8p"]["penalty"]
    l["41"] = total(l, "38", "39", "40a", "40b")


from taxora.state_ok_511 import ENTRY_TABLES as _OK511_TABLES  # noqa: E402

ENTRY_TABLES = {**globals().get("ENTRY_TABLES", {}), "ow8p": _OK511_TABLES["ow8p"]}
