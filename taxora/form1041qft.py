"""Form 1041-QFT (2025), U.S. Income Tax Return for Qualified Funeral Trusts: Part II lines 1a-21,
for one QFT or a composite return.

Sources (pinned, data/irs-2025-pdf-sha256.json):
  f1041qft--2025.pdf (Rev. December 2025): Part II lines 1a-21b.
  i1041qft--2025.pdf: each QFT (or separate interest) is a separate trust; composite return Part II
    totals with line 12 = the total of the tax figured separately for each QFT; 2025 Tax Rate
    Schedule; Schedule D (Form 1041) Part V tax when the QFT has a net capital gain or qualified
    dividends and taxable income; no personal exemption; line 15 is Form 8960 line 21.

Built: per-QFT total income (line 5), deductions (line 10), taxable income (line 11) and tax (line
12, rate schedule, or the reviewed Schedule D tax), composite totals, then lines 13-20.
Refused (DiagnosticError): a QFT that needs Schedule D tax without it, credits above the tax, and
negative entries other than capital gain/loss (line 3) and other income (line 4). Not built:
Schedule D, Form 8960 (NIIT is a reviewed entry), additional taxes on line 16, printing.
"""
from decimal import ROUND_HALF_UP, Decimal, localcontext

from taxora.diagnostics import refuse
from taxora.form1041_chain import rate_tax
from taxora.money import arithmetic_context, money

FORM = "Form 1041-QFT"
ZERO = Decimal("0.00")
CENT = Decimal("0.01")
INCOME = ("1a", "2a", "3", "4")
DEDUCTIONS = ("6", "7", "8", "9")
ENTRY_KEYS = INCOME + DEDUCTIONS + ("1b", "2b", "name", "schedule_d_tax", "net_capital_gain")
SOURCES = {
    "f1041qft--2025.pdf": "4d2bb9980e7f55bf83b7705b47b719cac4c4235732b869030833a42eb8328bc1",
    "i1041qft--2025.pdf": "a20893a7753e17581b9886f7fefe80f001dd14ea09dc3f7bdcf22a8bef1b1788",
}


def _amount(value, line, *, signed=False):
    try:
        v = money(str(value))
    except ValueError:
        raise refuse(FORM, line, "Entry is not a dollar amount with at most two cents.",
                     f"Enter line {line} from the trust records.")
    if v < ZERO and not signed:
        raise refuse(FORM, line, "Entry cannot be negative.", f"Correct line {line}.")
    return v


def _one_trust(q):
    extra = set(q) - set(ENTRY_KEYS)
    if extra:
        raise refuse(FORM, "1a", f"Unknown entry: {', '.join(sorted(extra))}.", "Remove it.")
    out = {k: _amount(q.get(k, "0"), k, signed=k in ("3", "4")) for k in INCOME + DEDUCTIONS + ("1b", "2b")}
    if out["2b"] > out["2a"]:
        raise refuse(FORM, "2b", "Qualified dividends exceed ordinary dividends.", "Correct line 2b.")
    out["5"] = sum((out[k] for k in INCOME), ZERO)
    out["10"] = sum((out[k] for k in DEDUCTIONS), ZERO)
    out["11"] = out["5"] - out["10"]
    gain = _amount(q.get("net_capital_gain", "0"), "3")
    if out["11"] > ZERO and (gain > ZERO or out["2b"] > ZERO):
        if q.get("schedule_d_tax") is None:
            raise refuse(FORM, "12", "Qualified dividends or net capital gain need the Schedule D "
                         "(Form 1041) Part V tax.", "Enter schedule_d_tax from Schedule D line 45.")
        out["12"] = _amount(q["schedule_d_tax"], "12")
        out["12_method"] = "Schedule D (Form 1041), reviewed entry"
    else:
        if q.get("schedule_d_tax") is not None:
            raise refuse(FORM, "12", "Schedule D tax was entered but this QFT does not need it.",
                         "Remove schedule_d_tax or enter the gain and dividends.")
        out["12"] = rate_tax(out["11"]).quantize(CENT, rounding=ROUND_HALF_UP)
        out["12_method"] = "2025 tax rate schedule"
    out["name"] = q.get("name", "")
    return out


def qft_return(*, trusts, reviewed, credits="0.00", niit="0.00", payments="0.00",
               elective_payment="0.00", credited_to_next_year="0.00"):
    """trusts: one dict per QFT (or separate interest) keyed by line numbers 1a-9."""
    if reviewed is not True:
        raise refuse(FORM, "11", "Inputs are not reviewed.", "Review the trust records and set reviewed.")
    if not trusts:
        raise refuse(FORM, "4", "No QFT was entered.", "Enter at least one trust.")
    with localcontext(arithmetic_context()):
        rows = [_one_trust(t) for t in trusts]
        total = {k: sum((r[k] for r in rows), ZERO)
                 for k in ("1a", "1b", "2a", "2b", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12")}
        total["13"] = _amount(credits, "13")
        if total["13"] > total["12"]:
            raise refuse(FORM, "13", "Credits are more than the tax on line 12.", "Limit the credits.")
        total["14"] = total["12"] - total["13"]
        total["15"] = _amount(niit, "15")
        total["16"] = total["14"] + total["15"]
        total["17"] = _amount(payments, "17")
        total["18"] = _amount(elective_payment, "18")
        paid = total["17"] + total["18"]
        total["19"] = max(total["16"] - paid, ZERO)
        total["20"] = max(paid - total["16"], ZERO)
        total["21a"] = _amount(credited_to_next_year, "21a")
        if total["21a"] > total["20"]:
            raise refuse(FORM, "21a", "Credited amount is more than the overpayment.", "Lower line 21a.")
        total["21b"] = total["20"] - total["21a"]
    return {"number_of_qfts": len(rows), "composite": len(rows) > 1, "trusts": rows, "lines": total,
            "sources": dict(SOURCES)}
