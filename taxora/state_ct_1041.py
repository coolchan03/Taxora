"""Connecticut 2025 Form CT-1041, income tax return for trusts and estates, with Schedules CT-1041B, CT-1041C and CT-1041FA.

Sources (pinned in data/ct-2025-sources-sha256.json): ct-1041_1225.pdf, ct-1041-instructions_1225.pdf, schedule-ct-1041b_1225.pdf,
  schedule-ct-1041c_1225.pdf, schedule-ct-1041fa_1225.pdf (each schedule with its instructions).
  Tax = 6.99%. Resident: CT-1041C line 14. Nonresident or part-year: CT-1041FA Part 1, the tax on the greater of lines 3 and 4 x line 11.
  Resident inter vivos trusts with nonresident noncontingent beneficiaries tax non-Connecticut income by the resident share (CT-1041B Part 2).
  Credit for other jurisdictions: tax x (their income / line 1), at most the tax paid there; the same resident share applies to lines 2 and 6.
Readings: percentages are kept to 0.01%, the largest share takes the rounding; CT-1041FA Part 2 column 3 is filled for every beneficiary.
Refused: unreviewed input, more than four beneficiaries or two jurisdictions, Connecticut source amounts missing where Part 3 is needed, the
  jurisdiction credit on a nonresident return, credits above the tax, line 15 above the overpayment.
Entered, not computed: Schedule I (minimum tax), CT-IT Credit, CT-2210, penalty and interest. Not built: CT-1041 ESBT, CT-1041 K-1.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import Sheet, ZERO, count, form_lines, nonneg, ratio, signed, split, whole
from taxora.entry_state_tables import grid, rows
from taxora.release_scope import require_state_package
from .diagnostics import refuse

RATE = Decimal("0.0699")
_DETAILS = (("1", "Interest"), ("2", "Dividends"), ("3", "Business income or loss"), ("4", "Capital gain or loss"),
            ("5", "Rents, partnerships, other trusts"), ("6", "Farm income or loss"), ("7", "Ordinary gain or loss"), ("8", "Other income"),
            ("10", "Interest expense"), ("11", "Taxes"), ("12", "Fiduciary fees"), ("13", "Charitable deductions"),
            ("14", "Attorney and preparer fees"), ("15", "Other deductions"), ("18", "Federal Schedule B line 3"),
            ("19", "Capital gain in Schedule B line 5"), ("20", "Federal Schedule B line 4"))
ENTRY_CHOICES = {"residency": ("resident", "part-year trust", "nonresident")}
ENTRY_TABLES = {
    "adjustments": form_lines("1 Other states' interest; 2 Other states' exempt dividends; 3 Loss on Connecticut bonds; 4 Connecticut income tax deducted;"
                              " 5 Other additions; 7 U.S. interest; 8 U.S. exempt dividends; 9 Gain on Connecticut bonds; 10 Connecticut tax refunds;"
                              " 10a Cannabis business expenses; 11 Other subtractions"),
    "beneficiaries": rows(("income", "Share of distributable net income"), ("pe_credit", "PE tax credit"), limit=4),
    "connecticut_sources": grid(_DETAILS, ("a", "Federal, as modified"), ("b", "Connecticut")),
    "noncontingent": form_lines("1 Resident noncontingent beneficiaries; 2 Nonresident noncontingent beneficiaries"),
    "residency_portion": form_lines("4d Line 24 column B from outside Connecticut; 4g Line 4b from outside Connecticut"),
    "jurisdictions": rows(("income", "Income taxed there"), ("tax", "Tax paid there"), limit=2),
    "taxes": form_lines("6 Alternative minimum tax (Schedule I); 8 Credits (Schedule CT-IT Credit)"),
    "payments": form_lines("10 Withholding; 11 Estimated payments; 12 Paid with extension; 15 Applied to 2026; 20 Penalty; 21 Interest;"
                           " 22 Underpayment interest (CT-2210)")}
ENTRY_CAPTIONS = {"adjustments": "Schedule A fiduciary adjustments", "fiduciary_income": "Trust's share of distributable net income",
                  "fiduciary_pe_credit": "Trust's PE tax credit", "connecticut_sources": "Schedule CT-1041FA Part 3",
                  "noncontingent": "Inter vivos trust: number of beneficiaries", "residency_portion": "Part-year trust: residency period amounts",
                  "jurisdictions": "Schedule B other jurisdictions", "jurisdiction_loss": "Net loss of a jurisdiction added to Schedule B line 1"}


def compute_ct1041(*, residency="resident", federal_taxable_income="0", adjustments=None, beneficiaries=(), fiduciary_income=0, fiduciary_pe_credit=0,
                   connecticut_sources=None, noncontingent=None, residency_portion=None, jurisdictions=(), jurisdiction_loss=0, taxes=None, payments=None,
                   reviewed=False):
    require_state_package("CT")
    p = "Connecticut CT-1041"
    if not reviewed:
        raise refuse('State CT 1041', 'n/a', f"{p} input must be reviewed.", f"{p} input must be reviewed.")
    if residency not in ENTRY_CHOICES["residency"]:
        raise refuse('State CT 1041', 'n/a', f"{p}: residency must be one of " + ", ".join(ENTRY_CHOICES["residency"]) + ".", f"{p}: residency must be one of " + ", ".join(ENTRY_CHOICES["residency"]) + ".")
    resident, partyear = residency == "resident", residency == "part-year trust"
    s, a = Sheet(p), Sheet(p + " Schedule A", "a").typed(adjustments, "1 2 3 4 5 7 8 9 10 10a 11", label="line")
    a.total("6", "1 2 3 4 5")
    a.total("12", "7 8 9 10 10a 11")
    a.total("13", "6 -12")
    b, f, c = Sheet(p + " CT-1041B", "b"), Sheet(p + " CT-1041FA", "f"), Sheet(p + " CT-1041C", "c")
    # CT-1041B
    people = [r for r in beneficiaries if r.get("income") or r.get("pe_credit")]
    if len(people) > 4:
        raise refuse('State CT 1041', 'n/a', f"{p}: room for four beneficiaries.", f"{p}: room for four beneficiaries.")
    weights = [nonneg(p, "beneficiary's share", r.get("income") or 0) for r in people] + [nonneg(p, "trust's share", fiduciary_income)]
    cents = lambda v: v.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    letters = [*"abcd"[:len(people)], "e"]
    shares = split(a["a13"], weights, cents)
    if people and not shares:
        raise refuse('State CT 1041', 'n/a', f"{p}: enter the shares of distributable net income.", f"{p}: enter the shares of distributable net income.")
    for k, w, (percent, amount) in zip(letters, weights, shares):
        b["b3" + k], b["b4" + k], b["b5" + k] = w, percent, amount
    own = b("4e") if shares else Decimal(100)
    b["b5e"] = b("5e") if shares else a["a13"]
    b["b3f"], b["b5f"] = sum(weights), a["a13"]
    fraction = None
    if noncontingent:
        n = {str(k): count(p, "noncontingent beneficiaries", v) for k, v in noncontingent.items() if v not in (None, "")}
        if set(n) - {"1", "2"}:
            raise refuse('State CT 1041', '1', f"{p}: CT-1041B Part 2 takes lines 1 and 2.", f"{p}: CT-1041B Part 2 takes lines 1 and 2.")
        if n.get("2"):
            if residency == "nonresident":
                raise refuse('State CT 1041', 'n/a', f"{p}: CT-1041B Part 2 is for resident inter vivos trusts.", f"{p}: CT-1041B Part 2 is for resident inter vivos trusts.")
            b["n1"], b["n2"] = Decimal(n.get("1", 0)), Decimal(n["2"])
            b["n3"] = b["n1"] + b["n2"]
            fraction = b["n4"] = ratio(b["n1"], b["n3"])
    # CT-1041FA Parts 3 and 2
    if not connecticut_sources and (not resident or fraction is not None):
        raise refuse('State CT 1041', 'n/a', f"{p}: Schedule CT-1041FA Part 3 is needed for this return.", f"{p}: Schedule CT-1041FA Part 3 is needed for this return.")
    if connecticut_sources:
        f.columns(connecticut_sources, {n: "ab" for n, _ in _DETAILS}, tuple("345678"))
        for k in "ab":
            f.total("9" + k, " ".join(f"{n}{k}" for n in range(1, 9)))
            f.total("16" + k, " ".join(f"{n}{k}" for n in range(10, 16)))
            f.total("17" + k, f"9{k} -16{k}")
            f["f21" + k], f["f23" + k] = max(-f("4" + k), ZERO), max(f("4" + k), ZERO)
            f.total("22" + k, " ".join(f"{n}{k}" for n in range(17, 22)))
            f.total("24" + k, f"22{k} -23{k}")
    source = f("24b")
    credits = [nonneg(p, "PE tax credit", v or 0) for v in [*(r.get("pe_credit") for r in people), fiduciary_pe_credit]]
    parts = [amount for _, amount in split(source, weights, cents)] or [ZERO] * len(people) + [source]
    if connecticut_sources or any(credits):
        for k, w, share, amount, credit in zip(letters, weights, [x for x, _ in shares] or [Decimal(100)], parts, credits):
            f["g1" + k], f["g2" + k], f["g3" + k], f["g4" + k] = w, share / 100, amount, credit
        f["g1t"], f["g3t"], f["g4t"] = sum(weights), source, sum(credits)
    # the tax
    if resident:
        c["c4"], c["c5"] = signed(federal_taxable_income), b["b5e"]
        c.total("6", "4 5")
        c["c14"] = c["c6"]
        if fraction is not None:
            c["c7"], c["c8a"], c["c8b"], c["c11"] = parts[-1], f("4b"), f("18b"), fraction
            c.total("8c", "8a -8b")
            c.total("9", "7 8c")
            c.total("10", "6 -9")
            c["c12"] = whole(c["c10"] * fraction)
            c["c14"] = c.total("13", "9 12")
        s["1"] = c["c14"]
        s["2"] = tax = whole(max(s["1"], ZERO) * RATE)
        base = s["1"]
    else:
        f["f1"], f["f2"], f["f4a"], f["f4bb"] = signed(federal_taxable_income), b["b5e"], parts[-1], f("4b") - f("18b")
        f.total("3", "1 2")
        f["f4c"] = f["f4"] = f["f4a"] + f["f4bb"]
        special = partyear and fraction is not None
        if special:
            f.typed(residency_portion, "", "4d 4g", label="line")
            f["f4e"] = own / 100
            f["f4f"] = whole(f("4d") * f["f4e"])
            f["f6"] = f["f4h"] = f["f4f"] + f("4g")
            f["f4"], f["f5"], f["f7"] = f["f4c"] - f["f4h"], fraction, whole(f["f6"] * fraction)
            f["f9"] = f["f8"] = f["f4"] + f["f7"]
        else:
            if residency_portion:
                raise refuse('State CT 1041', '4d', f"{p}: lines 4d and 4g are for part-year trusts with nonresident noncontingent beneficiaries.", f"{p}: lines 4d and 4g are for part-year trusts with nonresident noncontingent beneficiaries.")
            f["f9"] = max(f["f3"], f["f4"])
        f["f10"] = whole(max(f["f9"], ZERO) * RATE)
        if special:
            f["f11"] = Decimal(1) if f["f9"] > 0 else ZERO
        else:
            f["f11"] = ZERO if f["f4"] <= 0 else Decimal(1) if f["f4"] >= f["f3"] else ratio(f["f4"], f["f3"])
        s["3"] = tax = f["f12"] = whole(f["f10"] * f["f11"])
        base = f["f9"]
    d = Sheet(p + " Schedule B", "d")
    places = [r for r in jurisdictions if r.get("income") or r.get("tax")]
    if places:
        if residency == "nonresident" or len(places) > 2:
            raise refuse('State CT 1041', 'n/a', f"{p} Schedule B is for resident estates and trusts, with room for two jurisdictions.", f"{p} Schedule B is for resident estates and trusts, with room for two jurisdictions.")
        d["d1"] = base + nonneg(p, "jurisdiction loss", jurisdiction_loss)
        factor = Decimal(1) if fraction is None else fraction
        for k, r in zip("ab", places):
            d["d2" + k], d["d6" + k] = (whole(nonneg(p, "Schedule B " + n, r.get(n) or 0) * factor) for n in ("income", "tax"))
            d["d3" + k] = min(ratio(d["d2" + k], d["d1"]), Decimal(1)) if d["d1"] > 0 else ZERO
            d["d4" + k] = tax
            d["d5" + k] = whole(d["d3" + k] * tax)
            d["d7" + k] = min(d["d5" + k], d["d6" + k])
        s["4"] = d.total("8", "7a 7b")
    s["5"] = max(tax - s("4"), ZERO)
    s.typed(taxes, "6 8", label="tax line")
    s.total("7", "5 6")
    s.total("9", "7 -8")
    if s["9"] < 0:
        raise refuse('State CT 1041', '8', f"{p} line 8: credits cannot be more than line 7.", f"{p} line 8: credits cannot be more than line 7.")
    s.typed(payments, "10 11 12 15 20 21 22", label="payment line")
    s["12a"] = credits[-1]
    s.total("13", "10 11 12 12a")
    s.total("14", "13 -9", least=0)
    if s("15") > s["14"]:
        raise refuse('State CT 1041', '15', f"{p} line 15 cannot be more than the overpayment.", f"{p} line 15 cannot be more than the overpayment.")
    s["18"] = s.total("16", "14 -15")
    s.total("19", "9 -13", least=0)
    s.total("23", "19 20 21 22")
    out = {**s, **a, **d}
    if shares or a["a13"] or fraction is not None:
        out["schedule_1041b"] = dict(b)
    if c:
        out["schedule_1041c"] = dict(c)
    if f:
        out["schedule_1041fa"] = dict(f)
    return out
