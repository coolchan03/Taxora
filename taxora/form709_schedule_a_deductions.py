"""Form 709 (2025) Schedule A, Part 4 with the marital deduction (lines 4-6) and charitable deduction
(line 7), for gifts to non-spouse donees, a U.S. citizen spouse and charities. Feeds Part II line 1
(taxora/form709_tax.py gift_tax).

Sources (pinned, verified against data/irs-2025-pdf-sha256.json): f709--2025.pdf Schedule A Part 4 lines
1-11; i709--2025.pdf Line 4 (marital deduction: "all of the gifts to your U.S. citizen spouse ... for
which the box in column (l) is checked", nonterminable interests, QTIP by listing and deducting), Line 5
("the annual exclusions that were claimed for the gifts listed on line 4"), Line 7 ("total charitable,
public, or similar gifts (minus annual exclusions allowed)"), and "Annual Exclusion" ($19,000 per donee,
present interests only).
Computed: 1 = total gifts; 2 = annual exclusions (per donee: lesser of present-interest gifts and
$19,000); 3 = 1 - 2; 4 = marital gifts; 5 = exclusions attributable to line 4; 6 = 4 - 5; 7 = charitable
gifts less their exclusions; 8 = 6 + 7; 9 = 3 - 8; 10 = GST tax payable (must be 0); 11 = 9 + 10.

Each donee's gifts must all be one kind ("other", "marital" or "charitable"): the exclusion is allocated
per donee, and a donee with mixed treatment can't be split without a statement, so it is refused.
A marital gift needs spouse_us_citizen True and a stated treatment: "nonterminable" (the whole amount
qualifies), "qtip" (deducted and listed, the QTIP election is presumed), or "life_estate_power" (the four
life estate with power of appointment tests are met). A terminable interest that is none of these is
refused (no deduction is guessed).

A spouse who isn't a U.S. citizen is kind "noncitizen_spouse": no marital deduction (line 4 tip: "Do not
enter on line 4 any gifts to your spouse who was not a U.S. citizen"), and the annual exclusion for present
interests is $190,000 "provided the additional $171,000 gift (above the $19,000 annual exclusion) would
otherwise qualify for the gift tax marital deduction" (i709--2025 Annual Exclusion note). So the $190,000
applies when every gift to that spouse states treatment nonterminable or life_estate_power; with no
treatment stated, only the $19,000 exclusion applies. A QTIP treatment for that spouse is refused.

Refused (ValueError): terminable interests without a qualifying treatment, mixed kinds or mixed
noncitizen-spouse treatments for one donee, split gifts, non-zero GST tax (Schedule D), a missing donee,
interest or amount, an unreviewed input set.
A marital gift may carry ``deductible_fraction`` (0 < f < 1, at most six decimals): the portion that
qualifies, when the spouse's income right or power covers only a fractional or percentile share, or the
fraction of a trust elected as QTIP (i709--2025 Line 4: "only to the extent that the rights of your
spouse meet all four of the above conditions"). Treatment ``joint_survivor_annuity`` is the automatic
section 2523(f)(6) QTIP; ``elect_out`` True lists its item on line 12 instead of deducting it. A partial
share for a donee who also has an annual exclusion is refused, since the line 5 exclusion on a partly
deducted gift isn't settled by the instructions. ``special_qtip`` True (column (m)) is carried for
Schedule D and changes no amount here.
Not built: Schedule B/C/D (see form709_return).
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.form709_annual_exclusion import excluded_by_donee
from taxora.money import money

ZERO = Decimal("0.00")
KINDS = ("other", "marital", "charitable", "noncitizen_spouse")
NONCITIZEN_SPOUSE_EXCLUSION_2025 = Decimal("190000.00")
NONCITIZEN_TREATMENTS = ("nonterminable", "life_estate_power")
MARITAL_TREATMENTS = ("nonterminable", "qtip", "life_estate_power", "joint_survivor_annuity")


def _share(g):
    """The part of a marital gift deducted on line 4 (1, a fraction, or 0 for a line 12 election out)."""
    from decimal import Decimal as _D, InvalidOperation
    if "special_qtip" in g and (type(g["special_qtip"]) is not bool
                                or (g["special_qtip"] and (g.get("treatment") not in ("qtip", "joint_survivor_annuity")
                                                           or g.get("elect_out") is True))):
        raise ValueError("Form 709 column (m): the special QTIP election goes only with a QTIP gift.")
    if g.get("elect_out") is not None:
        if g.get("treatment") != "joint_survivor_annuity" or type(g["elect_out"]) is not bool:
            raise ValueError("Form 709 line 12: elect_out (True or False) goes only with a joint and survivor "
                             "annuity (section 2523(f)(6)).")
        if g["elect_out"]:
            if not str(g.get("item") or "").strip():
                raise ValueError("Form 709 line 12 lists the Schedule A item number: give the annuity's item.")
            return _D("0")
    if "deductible_fraction" not in g:
        return _D("1")
    try:
        f = _D(str(g["deductible_fraction"]))
    except (InvalidOperation, ValueError):
        f = _D("NaN")
    if not f.is_finite() or not _D("0") < f < _D("1") or f.as_tuple().exponent < -6:
        raise ValueError("Form 709 deductible_fraction must be more than 0 and less than 1, at most six decimals.")
    if g.get("treatment") == "nonterminable":
        raise ValueError("Form 709 deductible_fraction is for a life estate with power or a QTIP share.")
    return f


def schedule_a_part4_deductions(*, gifts, gst_tax_payable="0.00", reviewed):
    """gifts: dicts {donee, amount, interest 'present'|'future', kind, and for marital: spouse_us_citizen,
    treatment}."""
    if reviewed is not True:
        raise ValueError("Form 709 Schedule A requires an explicitly reviewed input set.")
    if not gifts:
        raise ValueError("Form 709 Schedule A needs at least one gift.")
    if money(str(gst_tax_payable)) != ZERO:
        raise ValueError("Form 709 line 10 GST tax needs Schedule D; not built, refused.")
    kinds = {}
    noncitizen_treatment = {}
    plain = []
    for g in gifts:
        if g.get("split"):
            raise ValueError("Form 709 split gifts are not built; refused.")
        kind = g.get("kind")
        if kind not in KINDS:
            raise ValueError("Each gift must state kind 'other', 'marital', 'charitable' or "
                             "'noncitizen_spouse'.")
        donee = g.get("donee")
        if not donee:
            raise ValueError("Each gift must name the donee; refusing.")
        if kinds.setdefault(donee, kind) != kind:
            raise ValueError(f"Form 709 donee {donee}: gifts of different kinds can't be split here; "
                             "attach a statement and enter the totals by hand.")
        if kind == "marital":
            if g.get("spouse_us_citizen") is not True:
                raise ValueError("Form 709 marital deduction needs a spouse who is a U.S. citizen "
                                 "(the noncitizen spouse rules are not built).")
            if g.get("treatment") not in MARITAL_TREATMENTS:
                raise ValueError("Form 709 marital gift: state treatment nonterminable, qtip or "
                                 "life_estate_power; a terminable interest otherwise isn't deductible.")
        if kind == "noncitizen_spouse":
            treatment = g.get("treatment")
            if treatment is not None and treatment not in NONCITIZEN_TREATMENTS:
                raise ValueError("Form 709 gift to a spouse who isn't a U.S. citizen: treatment must be "
                                 "nonterminable or life_estate_power, or left out (QTIP isn't available).")
            if noncitizen_treatment.setdefault(donee, treatment) != treatment:
                raise ValueError(f"Form 709 donee {donee}: state the same treatment for every gift.")
        if kind != "marital" and any(k in g for k in ("deductible_fraction", "elect_out", "special_qtip")):
            raise ValueError("Form 709 deductible_fraction, elect_out and special_qtip go only with a marital gift.")
        share = _share(g) if kind == "marital" else None
        plain.append({"donee": donee, "amount": g.get("amount"), "interest": g.get("interest"), "share": share,
                      "line12": g.get("item") if kind == "marital" and g.get("elect_out") is True else None})
    donees = excluded_by_donee([{k: p[k] for k in ("donee", "amount", "interest")} for p in plain])
    for donee, treatment in noncitizen_treatment.items():
        if treatment is not None:
            present = sum((money(p["amount"] if isinstance(p["amount"], str) else str(p["amount"]))
                           for p in plain if p["donee"] == donee and p["interest"] == "present"), ZERO)
            excluded = min(present, NONCITIZEN_SPOUSE_EXCLUSION_2025)
            donees[donee] = {**donees[donee], "excluded": excluded,
                             "taxable_gifts": donees[donee]["total_gifts"] - excluded}
    line1 = sum((d["total_gifts"] for d in donees.values()), ZERO)
    line2 = sum((d["excluded"] for d in donees.values()), ZERO)
    line3 = line1 - line2
    line4 = ZERO
    for n, d in donees.items():
        if kinds[n] != "marital":
            continue
        rows = [p for p in plain if p["donee"] == n]
        if all(p["share"] == 1 for p in rows):
            line4 += d["total_gifts"]
            continue
        if d["excluded"] != ZERO:
            raise ValueError(f"Form 709 donee {n}: a partly deducted or elected-out gift with an annual exclusion "
                             "isn't built; enter lines 4 and 5 by hand.")
        line4 += sum(((money(p["amount"] if isinstance(p["amount"], str) else str(p["amount"])) * p["share"])
                      .quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) for p in rows), ZERO)
    line5 = sum((d["excluded"] for n, d in donees.items() if kinds[n] == "marital"), ZERO)
    line6 = line4 - line5
    line7 = sum((d["total_gifts"] - d["excluded"] for n, d in donees.items()
                 if kinds[n] == "charitable"), ZERO)
    line8 = line6 + line7
    line9 = line3 - line8
    line10 = ZERO
    return {"1": line1, "2": line2, "3": line3, "4": line4, "5": line5, "6": line6, "7": line7,
            "8": line8, "9": line9, "10": line10, "11": line9 + line10, "by_donee": donees,
            "line12_elect_out": sorted({str(p["line12"]) for p in plain if p["line12"]})}
