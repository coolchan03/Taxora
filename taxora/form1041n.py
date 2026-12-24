"""Form 1041-N (2025), U.S. Income Tax Return for Electing Alaska Native Settlement Trusts: page 1
lines 1a-22, Schedule D Parts I-IV, the Capital Loss Carryover Worksheet and the Schedule K distribution tiers.

Sources (pinned, data/irs-2025-pdf-sha256.json):
  f1041n--2025.pdf (Rev. December 2025): page 1 lines 1a-22; Schedule D lines 1-28.
  i1041n--2025.pdf: line 11 exemption ($300 if the governing instrument requires all income to be
    distributed currently, otherwise $100), line 14 (10% of line 13, or Schedule D Part IV), the
    Capital Loss Carryover Worksheet lines 1-14, and "Schedule K - Distributions to Beneficiaries"
    (section 646(e) ordering).

Built: Schedule D totals from reviewed line amounts, the $3,000 loss limit, taxable income, Part IV,
the carryover worksheet, credits and the balance due or overpayment.
Refused (DiagnosticError): credits above the tax, negative entries where the form has none. Not
built: Schedule D transaction rows (enter line 1 and line 5 totals), the Unrecaptured Section 1250
and 28% Rate Gain worksheets (their sum is entered for line 23), Part III questions and printing.

Schedule K: tier I is taxable income (line 13), less the income tax on it (line 16), plus
tax-exempt interest (line 1b); tier II is earlier electing years' undistributed tier I; tier III is
the rest to the extent of the sponsoring ANC's earnings and profits; tier IV is what remains. The
instructions order the year's distributions but do not say how to share a tier among several
beneficiaries, so when more than one beneficiary and more than one tier are involved the
preparer's split is required and checked; nothing is prorated here.
"""
from decimal import ROUND_HALF_UP, Decimal, localcontext

from taxora.diagnostics import refuse
from taxora.money import arithmetic_context, money

FORM = "Form 1041-N"
ZERO = Decimal("0.00")
CENT = Decimal("0.01")
RATE = Decimal("0.10")
EXEMPTION_DISTRIBUTING = Decimal("300.00")
EXEMPTION_OTHER = Decimal("100.00")
LOSS_LIMIT = Decimal("3000.00")
PAGE_KEYS = ("1a", "1b", "2a", "2b", "4", "6", "7", "8", "9")
SOURCES = {
    "f1041n--2025.pdf": "85e5c7ed00f885c07c3b5916e1f79c0fcd4d8ce16b1ce0f5eef5b7c2a4ff239b",
    "i1041n--2025.pdf": "385433db4be9bdb9dc1c7cee1893a42d0f9c3e61249f69be0b33b267727a2b02",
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


def schedule_d(entries):
    """Schedule D lines 1-12. Lines 3 and 9 (loss carryovers) are entered as positive amounts."""
    e = dict(entries or {})
    extra = set(e) - {"1", "2", "3", "5", "6", "7", "8", "9"}
    if extra:
        raise refuse(FORM, "D", f"Unknown Schedule D lines: {', '.join(sorted(extra))}.", "Remove them.")
    d = {k: _amount(e.get(k, "0"), f"D{k}", signed=k in ("1", "2", "5", "6"))
         for k in ("1", "2", "3", "5", "6", "7", "8", "9")}
    d["4"] = d["1"] + d["2"] - d["3"]
    d["10"] = d["5"] + d["6"] + d["7"] + d["8"] - d["9"]
    d["11"] = d["4"] + d["10"]
    d["12"] = min(-d["11"], LOSS_LIMIT) if d["11"] < ZERO else ZERO
    return d


def carryover_worksheet(line13, line11_exemption, d):
    """Capital Loss Carryover Worksheet. Returns None when the instructions do not require it."""
    if not d["12"] or not (-d["11"] > LOSS_LIMIT or line13 < ZERO):
        return None
    w = {"1": line13, "2": d["12"], "3": line11_exemption}
    w["4"] = max(w["1"] + w["2"] + w["3"], ZERO)
    w["5"] = min(w["2"], w["4"])
    w["6"] = max(-d["4"], ZERO)
    short = long = ZERO
    if d["4"] < ZERO:
        w["7"] = max(d["10"], ZERO)
        w["8"] = w["5"] + w["7"]
        short = max(w["6"] - w["8"], ZERO)
    if d["10"] < ZERO:
        w["10"] = -d["10"]
        w["11"] = max(d["4"], ZERO)
        w["12"] = max(w["5"] - w["6"], ZERO)
        w["13"] = w["11"] + w["12"]
        long = max(w["10"] - w["13"], ZERO)
    w["9"], w["14"] = short, long
    return w


def anst_return(*, entries, distributes_all_income, reviewed, capital=None, form4952_4g="0.00",
                form4952_4e="0.00", worksheet_1250_and_28="0.00", credits="0.00",
                tax_965="0.00", payments="0.00", elective_payment="0.00",
                credited_to_next_year="0.00"):
    """entries: page 1 lines 1a, 1b, 2a, 2b, 4, 6, 7, 8, 9. capital: Schedule D lines 1-9."""
    if reviewed is not True:
        raise refuse(FORM, "13", "Inputs are not reviewed.", "Review the trust records and set reviewed.")
    if type(distributes_all_income) is not bool:
        raise refuse(FORM, "11", "Say whether all income must be distributed currently.",
                     "Set distributes_all_income from the governing instrument.")
    extra = set(entries) - set(PAGE_KEYS)
    if extra:
        raise refuse(FORM, "5", f"Unknown page 1 lines: {', '.join(sorted(extra))}.", "Remove them.")
    with localcontext(arithmetic_context()):
        p = {k: _amount(entries.get(k, "0"), k, signed=k == "4") for k in PAGE_KEYS}
        if p["2b"] > p["2a"]:
            raise refuse(FORM, "2b", "Qualified dividends exceed ordinary dividends.", "Correct line 2b.")
        d = schedule_d(capital)
        p["3"] = d["11"] if d["11"] >= ZERO else -d["12"]
        p["5"] = p["1a"] + p["2a"] + p["3"] + p["4"]
        p["11"] = EXEMPTION_DISTRIBUTING if distributes_all_income else EXEMPTION_OTHER
        p["12"] = p["6"] + p["7"] + p["8"] + p["9"] + p["11"]
        p["13"] = p["5"] - p["12"]
        part4 = None
        if p["13"] > ZERO and (p["2b"] > ZERO or (d["10"] > ZERO and d["11"] > ZERO)):
            x = {"13": p["13"], "14": p["2b"], "15": _amount(form4952_4g, "D15"),
                 "16": _amount(form4952_4e, "D16")}
            x["17"] = max(x["15"] - x["16"], ZERO)
            x["18"] = max(x["14"] - x["17"], ZERO)
            x["19"] = max(min(d["10"], d["11"]), ZERO)
            x["20"] = min(x["15"], x["16"])
            x["21"] = max(x["19"] - x["20"], ZERO)
            x["22"] = x["18"] + x["21"]
            x["23"] = _amount(worksheet_1250_and_28, "D23")
            x["24"] = min(x["21"], x["23"])
            x["25"] = x["22"] - x["24"]
            x["26"] = min(x["13"], x["25"])
            x["27"] = x["13"] - x["26"]
            x["28"] = (x["27"] * RATE).quantize(CENT, rounding=ROUND_HALF_UP)
            part4, p["14"] = x, x["28"]
        else:
            p["14"] = (max(p["13"], ZERO) * RATE).quantize(CENT, rounding=ROUND_HALF_UP)
        p["15"] = _amount(credits, "15")
        if p["15"] > p["14"]:
            raise refuse(FORM, "15", "Credits are more than the tax on line 14.", "Limit the credits.")
        p["16"] = p["14"] - p["15"]
        p["17"] = _amount(tax_965, "17")
        p["18"] = _amount(payments, "18")
        p["19"] = _amount(elective_payment, "19")
        owed, paid = p["16"] + p["17"], p["18"] + p["19"]
        p["20"] = max(owed - paid, ZERO)
        p["21"] = max(paid - owed, ZERO)
        p["22a"] = _amount(credited_to_next_year, "22a")
        if p["22a"] > p["21"]:
            raise refuse(FORM, "22a", "Credited amount is more than the overpayment.", "Lower line 22a.")
        p["22b"] = p["21"] - p["22a"]
        carry = carryover_worksheet(p["13"], p["11"], d)
    return {"lines": p, "schedule_d": d, "part4": part4, "carryover": carry, "sources": dict(SOURCES)}


TIERS = ("I", "II", "III", "IV")


def schedule_k(return_result, *, distributions, prior_undistributed_tier1, reviewed,
               anc_earnings_and_profits=None, split=None):
    """distributions: [{"name", "ssn", "amount"}]. split: {name: {"I": x, "II": x, "III": x,
    "IV": x}} when the tiers cannot be assigned without a choice."""
    if reviewed is not True:
        raise refuse(FORM, "K", "Inputs are not reviewed.", "Review the distribution records.")
    lines = return_result["lines"]
    with localcontext(arithmetic_context()):
        rows = []
        for d in distributions:
            name, ssn = str(d.get("name") or "").strip(), str(d.get("ssn") or "").strip()
            if not name or not ssn:
                raise refuse(FORM, "K(a)", "Beneficiary name or SSN is blank.", "Enter both.")
            amount = _amount(d.get("amount"), "K(g)")
            if not amount:
                raise refuse(FORM, "K(g)", "A listed distribution is zero.", "Remove the row.")
            rows.append({"name": name, "ssn": ssn, "g": amount})
        if not rows or len({r["name"] for r in rows}) != len(rows):
            raise refuse(FORM, "K(a)", "List each beneficiary once, with at least one.",
                         "Combine each beneficiary's distributions on one row.")
        total = sum((r["g"] for r in rows), ZERO)
        available1 = max(lines["13"] - lines["16"] + lines["1b"], ZERO)
        available2 = _amount(prior_undistributed_tier1, "K(d)")
        totals = {"I": min(total, available1)}
        totals["II"] = min(total - totals["I"], available2)
        rest = total - totals["I"] - totals["II"]
        if rest:
            if anc_earnings_and_profits is None:
                raise refuse(FORM, "K(e)", "Distributions exceed tiers I and II; the sponsoring ANC's "
                             "earnings and profits decide tier III.",
                             "Get the earnings and profits figure from the sponsoring ANC.")
            totals["III"] = min(rest, _amount(anc_earnings_and_profits, "K(e)"))
        else:
            totals["III"] = ZERO
        totals["IV"] = rest - totals["III"]
        used = [t for t in TIERS if totals[t]]
        if split is None:
            if len(rows) > 1 and len(used) > 1:
                raise refuse(FORM, "K", "Several beneficiaries share more than one tier and the "
                             "instructions give no sharing rule.", "Enter the reviewed split.")
            for r in rows:
                for t in TIERS:
                    r[t] = totals[t] if len(rows) == 1 else (r["g"] if t in used else ZERO)
        else:
            if set(split) != {r["name"] for r in rows}:
                raise refuse(FORM, "K", "The split must cover each beneficiary.", "Correct the split.")
            for r in rows:
                if set(split[r["name"]]) != set(TIERS):
                    raise refuse(FORM, "K", "Each split needs tiers I through IV.", "Enter 0 where none.")
                for t in TIERS:
                    r[t] = _amount(split[r["name"]][t], "K")
                if sum((r[t] for t in TIERS), ZERO) != r["g"]:
                    raise refuse(FORM, "K(g)", f"{r['name']}: tiers do not add to the distribution.",
                                 "Correct the split.")
            for t in TIERS:
                if sum((r[t] for r in rows), ZERO) != totals[t]:
                    raise refuse(FORM, "K", f"Tier {t} split does not total {totals[t]}.",
                                 "Correct the split.")
    return {"rows": rows, "totals": {**totals, "g": total}, "tier1_available": available1,
            "undistributed_carryforward": available1 - totals["I"] + available2 - totals["II"]}
