"""Form 3468 (2025): investment credit arithmetic for Parts II to VII.

Source (pinned, data/irs-2025-pdf-sha256.json): f3468--2025.pdf (printed rates, bonus lines, capacity
limitation ratio, fuel cell and microturbine dollar caps, the 15% bond reduction and Part VII's 4% a year).

Qualification, the applicable energy percentage, prevailing wage status and each bonus are reviewed
answers; the instructions' eligibility rules are not judged. Not built: Part I information, recapture,
transfer elections and printing.

tax_year=2026: f3468--2026.pdf is the pinned final 2026 face. Its line layout and rates match the
2025 form except Part IV line 1c, which prints 35% for 2026 (2025 printed 25%, or 35% for property
placed in service after 2025). The 2026 Instructions for Form 3468 (i3468--2026.pdf) are not
posted; the 2025 instructions are used as a PROVISIONAL placeholder and every 2026 result is marked
provisional_2026 (key f3468), never filing-ready. CHANGE WHEN FINAL 2026 SOURCES POST.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.diagnostics import refuse
from taxora.niche_inputs import ZERO, amount, lines, require_reviewed

FORM = "Form 3468"
SOURCES = {
    "f3468--2025.pdf": "47d5d35246378f5e97a9bef98adfa12fea85dfbb707bc9625362e6472314708d",
}
SOURCES_2026 = {
    "f3468--2026.pdf": "23f4149a1809c2fdac8a56724ae7953ecf4626b32e2fb4a14420e372e24ca42e",
}
COAL = {"1a": "0.20", "2a": "0.15", "3a": "0.30", "4a": "0.30", "5a": "0.20"}
CHANGE_LATER_2026 = (
    "PROVISIONAL 2026: f3468--2026.pdf face is used with the 2025 Form 3468 instructions; "
    "i3468--2026.pdf is not posted. 2025 rules are a placeholder. CHANGE WHEN FINAL 2026 SOURCES POST. "
    "Result is not filing-ready."
)


def _year(tax_year):
    if tax_year not in (2025, 2026):
        raise refuse(FORM, "n/a", "Form 3468 is built for 2025 and 2026.", "Use tax year 2025 or 2026.")
    return tax_year


def _sources(tax_year):
    return dict(SOURCES if tax_year == 2025 else SOURCES_2026)


def _provisional(result, tax_year):
    if tax_year != 2026:
        return result
    from taxora import provisional_2026
    if "f3468" in provisional_2026.CHANGE_LATER:
        return provisional_2026.mark(result, "f3468")
    out = dict(result)
    out.update(unverified=provisional_2026.PROVISIONAL_LABEL + " " + CHANGE_LATER_2026,
               provisional_2026=True, provisional_sources=["f3468"], rules_tax_year=2025,
               change_later=[CHANGE_LATER_2026], can_file=False, can_efile=False)
    return out


def _cents(value):
    return value.quantize(ZERO, ROUND_HALF_UP)


def _rate(line, value, allowed):
    rate = Decimal(str(value))
    if rate not in {Decimal(a) for a in allowed}:
        raise refuse(FORM, line, f"Rate {value} is not one of {', '.join(allowed)}.", "Use the printed percentage.")
    return rate


def part_ii(entries, *, reviewed, tax_year=2025):
    tax_year = _year(tax_year)
    require_reviewed(FORM, "II-1a", reviewed)
    v = lines(FORM, entries, tuple(COAL) + ("6",))
    for line, rate in COAL.items():
        v[line[0] + "b"] = _cents(v[line] * Decimal(rate))
    v["7"] = sum((v[k[0] + "b"] for k in COAL), ZERO) + v["6"]
    return _provisional({"lines": v, "sources": _sources(tax_year)}, tax_year)


def manufacturing(*, advanced_energy="0", advanced_energy_rate="0.06", chips="0", cooperative_48c="0",
                  cooperative_48d="0", reviewed, tax_year=2025):
    """Parts III and IV. The section 48D rate is 25% for 2025 and 35% for 2026 (f3468 line IV-1c)."""
    tax_year = _year(tax_year)
    require_reviewed(FORM, "III-1a", reviewed)
    rate = _rate("III-1b", advanced_energy_rate, ("0.06", "0.30"))
    energy = _cents(amount(FORM, "III-1a", "48C investment", advanced_energy) * rate)
    chip_rate = Decimal("0.35") if tax_year == 2026 else Decimal("0.25")
    chip = _cents(amount(FORM, "IV-1b", "48D basis", chips) * chip_rate)
    return _provisional({"III-3": energy + amount(FORM, "III-2", "cooperative credit", cooperative_48c),
                         "IV-3": chip + amount(FORM, "IV-2", "cooperative credit", cooperative_48d),
                         "sources": _sources(tax_year)}, tax_year)


def facility(*, basis, base_rate, reviewed, domestic_rate="0", community_rate="0", low_income_rate="0",
             capacity_kw=None, allocated_kw=None, chp_factor="1", cap_kw=None, cap_per_kw=None, tax_year=2025):
    """One section of Part V or VI: base credit plus bonuses, then any dollar cap."""
    tax_year = _year(tax_year)
    require_reviewed(FORM, "VI", reviewed)
    cost = amount(FORM, "VI", "basis", basis)
    factor = Decimal(str(chp_factor))
    if not 0 < factor <= 1:
        raise refuse(FORM, "VI-9b", "The capacity factor is above 0 and at most 1.0.", "Refigure line 9b.")
    cost = _cents(cost * factor)
    base = _rate("VI", base_rate, ("0.012", "0.015", "0.02", "0.06", "0.075", "0.10", "0.30"))
    credit = _cents(cost * base)
    credit += _cents(cost * _rate("I-9", domestic_rate, ("0", "0.02", "0.10")))
    credit += _cents(cost * _rate("I-10", community_rate, ("0", "0.02", "0.10")))
    low = _rate("I-11", low_income_rate, ("0", "0.10", "0.20"))
    if low:
        if capacity_kw is None or allocated_kw is None:
            raise refuse(FORM, "I-12", "The low-income bonus needs the capacity and the allocation.", "Enter both.")
        capacity, allocated = Decimal(str(capacity_kw)), Decimal(str(allocated_kw))
        if capacity <= 0 or allocated < 0:
            raise refuse(FORM, "I-12", "Capacity must be positive and the allocation not negative.", "Correct them.")
        if capacity < 5000:
            share = min(allocated / capacity, Decimal(1))
            credit += _cents(cost * low * share)
    if cap_per_kw is not None:
        per = _rate("VI-7l", cap_per_kw, ("200", "3000"))
        if cap_kw is None:
            raise refuse(FORM, "VI-7j", "The capped property needs its kW capacity.", "Enter the capacity.")
        credit = min(credit, _cents(Decimal(str(cap_kw)) * per))
    return _provisional({"credit": credit, "sources": _sources(tax_year)}, tax_year)


def totals(credits, *, reviewed, bond_fraction="0", elective_factor="1", cooperative="0", tax_year=2025):
    """Part V lines 5-11 and Part VI lines 27-32: sum, bond reduction, elective payment haircut, cooperative."""
    tax_year = _year(tax_year)
    require_reviewed(FORM, "VI-27", reviewed)
    total = sum((amount(FORM, "VI-27", "section credit", c) for c in credits), ZERO)
    share = Decimal(str(bond_fraction))
    if not 0 <= share <= 1:
        raise refuse(FORM, "VI-28a", "The bond fraction is from 0 to 1.", "Refigure the fraction.")
    reduction = min(_cents(total * share), _cents(total * Decimal("0.15")))
    after = total - reduction
    allowed = _cents(after * _rate("VI-30", elective_factor, ("1", "0.90", "0.85", "0")))
    return _provisional({"sum": total, "reduction": reduction, "after_bonds": after,
                         "credit": allowed + amount(FORM, "VI-31", "cooperative credit", cooperative),
                         "sources": _sources(tax_year)}, tax_year)


def rehabilitation(*, expenditures, certified_historic, reviewed, cooperative="0", tax_year=2025):
    tax_year = _year(tax_year)
    require_reviewed(FORM, "VII-1g", reviewed)
    cost = amount(FORM, "VII-1g", "rehabilitation expenditures", expenditures)
    current = _cents(cost * Decimal("0.04")) if certified_historic is True else ZERO
    return _provisional({"1j": current, "3": current + amount(FORM, "VII-2", "cooperative credit", cooperative),
                         "sources": _sources(tax_year)}, tax_year)
