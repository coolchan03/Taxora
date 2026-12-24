"""Form 1041-ES (2025): 2025 Estimated Tax Worksheet lines 1-17 and the 2025 Tax Rate Schedule.

Source (pinned, data/irs-2025-pdf-sha256.json): f1041es--2025.pdf (exemptions $600 estate, $300 simple trust,
$100 other trust, $5,100 qualified disability trust; rate schedule; lines 14a-16; under $1,000 note).

Line 7 with qualified dividends or net capital gain: the 40-line 2025 Tax Computation Worksheet Using Maximum Capital
Gains Rates (capital_gain_worksheet, from the expected lines 2-4), or its line 40 entered. Line 14b is the prior-year tax; the 110% rate applies when
prior-year AGI is over $150,000 and farming/fishing is under two thirds of gross income. Installment =
line 16 / 4, half-up to the cent; annualized installments are not built.
"""
from decimal import ROUND_HALF_UP, Decimal, localcontext

from taxora.diagnostics import refuse
from taxora.money import arithmetic_context
from taxora.niche_inputs import ZERO, amount, lines, require_reviewed

FORM = "Form 1041-ES"
CENT = Decimal("0.01")
EXEMPTIONS = {"estate": Decimal("600.00"), "simple-trust": Decimal("300.00"), "trust": Decimal("100.00"),
              "qdist": Decimal("5100.00")}
BRACKETS = ((Decimal("15650"), Decimal("3777"), Decimal("0.37")), (Decimal("11450"), Decimal("2307"), Decimal("0.35")),
            (Decimal("3150"), Decimal("315"), Decimal("0.24")), (Decimal("0"), Decimal("0"), Decimal("0.10")))
SOURCES = {
    "f1041es--2025.pdf": "acd29eebaf6c08f615eaf1fbbf971d0ff51c1e00f37fcc200e6cad9b36d65b76",
}


def rate_schedule(taxable):
    """2025 estate and trust tax on a taxable income, half-up to the cent."""
    for over, base, rate in BRACKETS:
        if taxable > over:
            return (base + rate * (taxable - over)).quantize(CENT, rounding=ROUND_HALF_UP)
    return ZERO


def capital_gain_worksheet(*, line1, line2, line3="0", line4="0"):
    """2025 Tax Computation Worksheet Using Maximum Capital Gains Rates (f1041es--2025.pdf, lines 1-40), as printed.
    line1 = Estimated Tax Worksheet line 6; line2 = qualified dividends and net capital gain expected; line3 = 28% rate
    gain; line4 = unrecaptured section 1250 gain. Returns (line 40, the worksheet lines)."""
    with localcontext(arithmetic_context()):
        l = {"1": amount(FORM, "7", "worksheet line 1", line1), "2": amount(FORM, "7", "worksheet line 2", line2),
             "3": amount(FORM, "7", "worksheet line 3", line3), "4": amount(FORM, "7", "worksheet line 4", line4)}
        if l["3"] + l["4"] > l["2"]:
            raise refuse(FORM, "7", "The 28% rate gain and unrecaptured section 1250 gain can't be more than line 2.",
                         "Correct worksheet lines 2-4.")
        r = lambda x, pct: (x * pct).quantize(CENT, rounding=ROUND_HALF_UP)
        l["5"] = min(l["3"] + l["4"], l["2"])
        l["6"] = max(l["2"] - l["5"], ZERO)
        l["7"] = max(l["1"] - l["6"], ZERO)
        l["8"] = min(l["1"], Decimal("3250"))
        l["9"] = min(l["7"], l["8"])
        l["10a"] = max(l["1"] - l["2"], ZERO)
        l["10b"] = min(l["1"], Decimal("11450"))
        l["10c"] = min(l["7"], l["10b"])
        l["11"] = max(l["10a"], l["10c"])
        l["12"] = rate_schedule(l["11"])
        l["15"] = ZERO
        if l["8"] != l["9"]:
            l["13"], l["14"] = l["8"], l["7"]
            l["15"] = max(l["13"] - l["14"], ZERO)
        l["23"] = l["27"] = l["33"] = l["37"] = ZERO
        if l["1"] != l["8"]:
            l["16"] = min(l["1"], l["6"])
            l["17"] = l["15"]
            l["18"] = max(l["16"] - l["17"], ZERO)
            l["19"] = min(l["1"], Decimal("15900"))
            l["20"] = l["11"] + l["15"]
            l["21"] = max(l["19"] - l["20"], ZERO)
            l["22"] = min(l["18"], l["21"])
            l["23"] = r(l["22"], Decimal("0.15"))
            l["24"] = l["16"]
            l["25"] = l["15"] + l["22"]
            l["26"] = max(l["24"] - l["25"], ZERO)
            l["27"] = r(l["26"], Decimal("0.20"))
            if l["5"]:
                l["28"] = min(l["2"], l["4"])
                l["29"] = l["2"] + l["11"]
                l["30"] = l["1"]
                l["31"] = max(l["29"] - l["30"], ZERO)
                l["32"] = max(l["28"] - l["31"], ZERO)
                l["33"] = r(l["32"], Decimal("0.25"))
                if l["3"]:
                    l["34"] = l["1"]
                    l["35"] = l["11"] + l["15"] + l["22"] + l["26"] + l["32"]
                    l["36"] = l["34"] - l["35"]
                    l["37"] = r(l["36"], Decimal("0.28"))
        l["38"] = l["12"] + l["23"] + l["27"] + l["33"] + l["37"]
        l["39"] = rate_schedule(l["1"])
        l["40"] = min(l["38"], l["39"])
    return l["40"], l


def estimated_tax(*, entity, entries, capital_gain_tax=None, has_capital_gain=False, prior_year_tax=None,
                  prior_year_agi="0", farmer_or_fisherman=False, reviewed, capital_gains=None):
    """entries: {"1","2","3","8","10","12","15"}. prior_year_tax is None when 2024 had no full 12-month return."""
    require_reviewed(FORM, "1", reviewed)
    if entity not in EXEMPTIONS:
        raise refuse(FORM, "4", "Entity type is missing.", "Choose " + ", ".join(EXEMPTIONS) + ".")
    e = lines(FORM, entries, ("1", "2", "3", "8", "10", "12", "15"))
    with localcontext(arithmetic_context()):
        l4 = EXEMPTIONS[entity]
        l5 = e["2"] + e["3"] + l4
        l6 = max(e["1"] - l5, ZERO)
        worksheet = None
        if has_capital_gain and l6 > ZERO:
            if capital_gains is not None:
                if capital_gain_tax is not None or not isinstance(capital_gains, dict) \
                        or not set(capital_gains) <= {"2", "3", "4"}:
                    raise refuse(FORM, "7", "Give the capital gain worksheet's lines 2, 3 and 4 (capital_gains) or "
                                 "its line 40 (capital_gain_tax), not both.", "Remove one of them.")
                l7, worksheet = capital_gain_worksheet(line1=l6, line2=capital_gains.get("2", "0"),
                                                       line3=capital_gains.get("3", "0"),
                                                       line4=capital_gains.get("4", "0"))
            elif capital_gain_tax is None:
                raise refuse(FORM, "7", "With capital gain, give the capital gain worksheet's lines 2-4 (capital_gains).",
                             "Enter the expected qualified dividends and net capital gain, 28% rate gain and "
                             "unrecaptured section 1250 gain.")
            else:
                l7 = min(amount(FORM, "7", "capital gain worksheet tax", capital_gain_tax), rate_schedule(l6))
        else:
            if capital_gain_tax is not None:
                raise refuse(FORM, "7", "A capital gain tax was entered without capital gain.", "Remove it.")
            l7 = rate_schedule(l6)
        l9 = l7 + e["8"]
        l11 = max(l9 - e["10"], ZERO)
        l13 = l11 + e["12"]
        ratio = Decimal(2) / Decimal(3) if farmer_or_fisherman else Decimal("0.90")
        l14a = (l13 * ratio).quantize(CENT, rounding=ROUND_HALF_UP)
        l14b = None
        if prior_year_tax is not None:
            prior = amount(FORM, "14b", "2024 tax", prior_year_tax)
            high = amount(FORM, "14b", "2024 AGI", prior_year_agi) > Decimal("150000") and not farmer_or_fisherman
            l14b = (prior * Decimal("1.10")).quantize(CENT, rounding=ROUND_HALF_UP) if high else prior
        l14c = l14a if l14b is None else min(l14a, l14b)
        l16 = max(l14c - e["15"], ZERO)
        required = l13 - e["15"] >= Decimal("1000") and l16 > ZERO
        l17 = (l16 / 4).quantize(CENT, rounding=ROUND_HALF_UP) if required else ZERO
    return {**e, "4": l4, "5": l5, "6": l6, "7": l7, "9": l9, "11": l11, "13": l13, "14a": l14a,
            "14b": l14b, "14c": l14c, "16": l16, "17": l17, "payments_required": required,
            "capital_gain_worksheet": worksheet, "sources": dict(SOURCES)}
