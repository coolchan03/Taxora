"""Ohio 2025 city net profit returns: Columbus BR-25, RITA Form 27 and CCA 120-17-BR.

Sources: the 2025 forms pinned in data/oh-2025-sources-sha256.json (columbus-br25 with instructions, rita27, cca-br). City rates come from
state_oh_local.py. Income is apportioned by the average of the property, wage and receipts percentages; a factor with nothing everywhere is left out.
A loss carried forward (tax years beginning in 2018 and later) is taken before apportionment, the same amount for every city.
Refused: unknown cities, more loss than income, the ORC 718.021 remote work election, different loss amounts for different cities, a RITA city whose
tax began during 2025. Entered, not computed: Columbus jobs credit, consolidated return adjustments.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, whole
from taxora._state_sheet import sheet, total
from taxora.release_scope import require_state_package
from taxora.state_oh_local import CCA, _c, _cca_rate, _over_ten, _refund, _rita_row
from .diagnostics import refuse

FOUR = Decimal("0.0001")
FIVE_PERCENT = Decimal("0.05")
ENTRY_CHOICES = {"federal_form": ("1120", "1120S", "1065", "1041", "990-T"), **{f"city_{n}": ("",) + tuple(CCA) for n in range(1, 5)}}


def _average(form, city, inside, everywhere):
    """The percentage of each factor (None when nothing is everywhere) and their average, all to four decimals of a percent."""
    percents = []
    for part, whole_amount in zip(inside, everywhere):
        if part > whole_amount:
            raise refuse('State OH Local Business', 'n/a', f"{form}: a {city} property, wage or receipts amount is more than the amount everywhere.", f"{form}: a {city} property, wage or receipts amount is more than the amount everywhere.")
        percents.append((part / whole_amount * 100).quantize(FOUR) if whole_amount else None)
    used = [p for p in percents if p is not None]
    if not used:
        raise refuse('State OH Local Business', 'n/a', f"{form}: enter property, wages or receipts everywhere to apportion income.", f"{form}: enter property, wages or receipts everywhere to apportion income.")
    return percents, (sum(used) / len(used)).quantize(FOUR)


def _loss(form, line, loss, income):
    if loss > max(ZERO, income):
        raise refuse('State OH Local Business', 'see message', f"{form} line {line}: the loss used cannot be more than the income before it.", f"{form} line {line}: the loss used cannot be more than the income before it.")


@sheet("OH", "Columbus BR-25", "x1 income per federal return; x4a capital losses; x4c income taxes; x4d guaranteed payments not in income; "
       "x4e excess charitable contributions; x4f excess section 179; x4g owner retirement and insurance; x4h deductions not allowed a corporation; "
       "x4i other not deductible; x5a capital gains; x5b interest; x5c dividends; x5d intangible royalties; x5e other exempt income; "
       "k pass through income to remove; x2e suspended section 179; x2f suspended charitable; x2g other city income; "
       + "; ".join(f"n{y}{c} {year} loss {words}" for y, year in enumerate(range(2020, 2025), 1)
                   for c, words in (("a", "incurred"), ("b", "used before"), ("d", "used now")))
       + "; y1 property everywhere; y2 annual rent everywhere; y4 receipts everywhere; y5 wages everywhere; c1 columbus property; c2 columbus annual rent; "
       "c3 columbus receipts; c4 columbus wages; 3 jobs credit; 5 estimated payments and prior overpayment; 7a credit to next year",
       signed="x1 k x5e x4i", cents=True, apportion=False)
def compute_columbus_br25(l, apportion):
    """x is Schedule X, y Schedule Y and n the loss worksheet (rows 1 to 5 are 2020 to 2024)."""
    require_state_package("OH")
    form = "Columbus BR-25"
    l["x4b"] = _c((l["x5b"] + l["x5c"] + l["x5d"]) * FIVE_PERCENT)
    l["x4j"] = l["x2a"] = total(l, *("x4" + c for c in "abcdefghi"))
    l["x5f"] = l["x2b"] = total(l, *("x5" + c for c in "abcde"))
    l["x2c"] = l["x2a"] - l["x2b"]
    l["x2d"] = -l.pop("k")
    for n in range(1, 6):
        row = f"n{n}"
        l[row + "c"] = l[row + "a"] - l[row + "b"]
        l[row + "e"] = l[row + "c"] - l[row + "d"]
        if l[row + "c"] < 0 or l[row + "e"] < 0:
            raise refuse('State OH Local Business', 'n/a', f"{form} loss worksheet {2019 + n}: more loss is used than was incurred.", f"{form} loss worksheet {2019 + n}: more loss is used than was incurred.")
    l["n6"] = l["x2h"] = total(l, *(f"n{n}d" for n in range(1, 6)))
    before = total(l, "x1", "x2c", "x2d", "x2g") - l["x2e"] - l["x2f"]
    _loss(form, "2H", l["x2h"], before)
    l["x3"] = before - l["x2h"]
    income = l["x3"]
    inside = (l.pop("c1") + 8 * l.pop("c2"), l.pop("c3"), l.pop("c4"))
    if apportion:
        l["y2"] *= 8
        l["y3"] = l["y1"] + l["y2"]
        everywhere = (l["y3"], l["y4"], l["y5"])
        percents, average = _average(form, "Columbus", inside, everywhere)
        for n, percent in enumerate(percents):
            if percent is not None:
                l[f"y{n + 1}a"], l[f"y{n + 1}b"] = inside[n], percent
                l[f"y{n + 1}c"], l[f"y{n + 1}d"] = everywhere[n] - inside[n], 100 - percent
        l["y6a"], l["y6c"] = average, 100 - average
        income = l["y7a"] = _c(max(ZERO, l["x3"]) * average / 100)
        l["y7c"] = max(ZERO, l["x3"]) - income
    elif any(inside) or any(l[n] for n in ("y1", "y2", "y4", "y5")):
        raise refuse('State OH Local Business', 'n/a', f"{form}: Schedule Y is used only when income is apportioned. Turn on apportion or clear it.", f"{form}: Schedule Y is used only when income is apportioned. Turn on apportion or clear it.")
    l["1"] = max(ZERO, income)
    l["2"] = _c(l["1"] * Decimal("0.025"))
    if l["3"] > l["2"]:
        raise refuse('State OH Local Business', '3', f"{form} line 3: the jobs credit cannot be more than the tax on line 2.", f"{form} line 3: the jobs credit cannot be more than the tax on line 2.")
    l["4"] = l["2"] - l["3"]
    l["6"] = l["4"] - l["5"]
    l["7"] = max(ZERO, -l["6"])
    _refund(l, form, "7", "7a", "7b")


_ROWS = "abc"


@sheet("OH", "RITA Form 27", "1 income per federal return; w1 excess section 179; w2 excess charitable; w3 other worksheet; a losses on section 1221 and 1231; "
       "b income taxes; d owner retirement and insurance; e reit and ric dividends; f other not deductible; n gains on section 1221 and 1231; "
       "o intangible income; p other or pass through income; 3bii loss carryforward; "
       "s1 property everywhere; s2 annual rent everywhere; s4 wages everywhere; s5 receipts everywhere; "
       + "; ".join(f"s{n}{c} city {i} {words}" for i, c in enumerate(_ROWS, 1)
                   for n, words in ((1, "property"), (2, "annual rent"), (4, "wages"), (5, "receipts")))
       + "; 6a estimated payments; 6b prior year credit; " + "; ".join(f"v1{c} city {i} expected 2026 income" for i, c in enumerate(_ROWS, 1))
       + "; 8d estimate paid now; y rita wages on withholding returns", signed="1 w1 w2 w3 f p",
       federal_form="1120", municipality_1="", municipality_2="", municipality_3="", apportion=False, credit_overpayment=False,
       remote_work_election=False, different_losses_by_city=False)
def compute_rita27(l, federal_form, municipality_1, municipality_2, municipality_3, apportion, credit_overpayment, remote_work_election,
                   different_losses_by_city):
    """Up to three municipalities; rows a, b and c are municipality 1, 2 and 3."""
    require_state_package("OH")
    form = "RITA Form 27"
    if remote_work_election or different_losses_by_city:
        raise refuse('State OH Local Business', 'n/a', f"{form}: the ORC 718.021 election and different losses by city need RITA's own worksheets, which are not supported.", f"{form}: the ORC 718.021 election and different losses by city need RITA's own worksheets, which are not supported.")
    names = [str(n).strip() for n in (municipality_1, municipality_2, municipality_3)]
    cities = [(c, name, _rita_row(name)[0]) for c, name in zip(_ROWS, names) if name]
    if not cities or len({name.lower() for _, name, _ in cities}) != len(cities):
        raise refuse('State OH Local Business', 'n/a', f"{form}: name each RITA municipality once.", f"{form}: name each RITA municipality once.")
    if len(cities) > 1 and not apportion:
        raise refuse('State OH Local Business', 'n/a', f"{form}: income in more than one municipality has to be apportioned. Turn on apportion and fill Schedule Y.", f"{form}: income in more than one municipality has to be apportioned. Turn on apportion and fill Schedule Y.")
    column = {"1120S": "s", "1065": "p", "1041": "f"}.get(federal_form)
    if column:
        for row, name in enumerate(("1", "w1", "w2", "w3"), 1):
            l[f"w{row}{column}"] = l[name]
        l["1"] = l[f"w5{column}"] = total(l, "1", "w1", "w2", "w3")
    elif l["w1"] or l["w2"] or l["w3"]:
        raise refuse('State OH Local Business', 'n/a', f"{form}: the AFTI worksheet is for Forms 1120S, 1065 and 1041.", f"{form}: the AFTI worksheet is for Forms 1120S, 1065 and 1041.")
    for name in ("w1", "w2", "w3"):
        l.pop(name)
    l["c"] = whole(l["o"] * FIVE_PERCENT)
    l["g"] = l["2a"] = total(l, *"abcdef")
    l["q"] = l["2b"] = total(l, *"nop")
    l["2c"] = l["2a"] - l["2b"]
    l["3a"] = l["1"] + l["2c"]
    _loss(form, "3B(ii)", l["3bii"], l["3a"])
    l["3biii"] = l["3a"] - l["3bii"]
    schedule_y = [f"s{n}{c}" for n in (1, 2, 4, 5) for c in ("",) + tuple(_ROWS)]
    if apportion:
        for c in ("",) + tuple(_ROWS):
            l["s2" + c] *= 8
            l["s3" + c] = l["s1" + c] + l["s2" + c]
        unnamed = [c for c, name in zip(_ROWS, names) if not name]
        if any(l[f"s{n}{c}"] for n in (3, 4, 5) for c in unnamed):
            raise refuse('State OH Local Business', 'n/a', f"{form} Schedule Y: name the municipality for each column with amounts.", f"{form} Schedule Y: name the municipality for each column with amounts.")
        l["3c"] = ZERO
        for c, name, _ in cities:
            for n in range(1, 6):
                l[f"e{n}{c}"] = l[f"s{n}"]
            percents, l["z5" + c] = _average(form, name, [l[f"s{n}{c}"] for n in (3, 4, 5)], [l[f"s{n}"] for n in (3, 4, 5)])
            for n, percent in enumerate(percents, 1):
                if percent is not None:
                    l[f"z{n}{c}"] = percent
            l["z4" + c] = sum(p for p in percents if p is not None)
            l["3c"] += l["z5" + c]
        if l["3c"] > 100:
            raise refuse('State OH Local Business', 'n/a', f"{form} Schedule Y: the municipalities add up to more than 100 percent.", f"{form} Schedule Y: the municipalities add up to more than 100 percent.")
        l["z6"] = l["3c"]
    elif any(l[n] for n in schedule_y):
        raise refuse('State OH Local Business', 'n/a', f"{form}: Schedule Y is used only when income is apportioned. Turn on apportion or clear it.", f"{form}: Schedule Y is used only when income is apportioned. Turn on apportion or clear it.")
    else:
        l["3c"] = Decimal(100)
    l["4"] = whole(l["3biii"] * l["3c"] / 100)
    l["5"] = l["8a"] = ZERO
    for c, name, rate in cities:
        l["t" + c] = whole(l["3biii"] * l["z5" + c] / 100) if apportion else l["3biii"]
        tax = whole(max(ZERO, l["t" + c]) * rate)
        l["r" + c] = (rate * 100).normalize()
        l["u" + c] = tax if tax > 10 else ZERO
        l["5"] += l["u" + c]
        l["x" + c] = whole(l["v1" + c] * rate)
        l["8a"] += l["x" + c]
    l["6c"] = l["6a"] + l["6b"]
    l["7a"], l["7b"] = max(ZERO, l["5"] - l["6c"]), max(ZERO, l["6c"] - l["5"])
    l["8b"] = l["7b"] if credit_overpayment else ZERO
    l["8c"] = max(ZERO, l["8a"] - l["8b"])
    l["9"] = l["7a"] + l["8d"]


@sheet("OH", "CCA business return", "1 income per federal return; a capital and ordinary losses; c income taxes; d owner retirement and insurance; e other added; "
       "n capital gains; o dividends; p interest; q royalties; r other deducted; k loss carryforward from 2020 to 2024; "
       "y1 property everywhere; y2 annual rent everywhere; y4 wages everywhere; y5 receipts everywhere; "
       + "; ".join(f"i{n}{c} city {n} {words}" for n in range(1, 5) for c, words in (
           ("a", "property"), ("b", "annual rent"), ("c", "wages"), ("d", "receipts"), ("e", "prior year credit"), ("f", "estimates paid"))),
       signed="1 e r", cents=True, city_1="", city_2="", city_3="", city_4="", apportion=False, credit_overpayments=False, different_losses_by_city=False)
def compute_cca_business(l, city_1, city_2, city_3, city_4, apportion, credit_overpayments, different_losses_by_city):
    """i are the entered city amounts; results f<column><city> are the distribution, j<step><city> the Schedule Y percentages."""
    require_state_package("OH")
    form = "CCA business return"
    if different_losses_by_city:
        raise refuse('State OH Local Business', 'n/a', f"{form}: different losses by city are not supported. Fill Schedule Y Part B with CCA.", f"{form}: different losses by city are not supported. Fill Schedule Y Part B with CCA.")
    names = [str(n).strip() for n in (city_1, city_2, city_3, city_4)]
    cities = [(n, name, _cca_rate(name)[0]) for n, name in enumerate(names, 1) if name]
    if not cities or len({name for _, name, _ in cities}) != len(cities):
        raise refuse('State OH Local Business', 'n/a', f"{form}: name each CCA city once.", f"{form}: name each CCA city once.")
    if len(cities) > 1 and not apportion:
        raise refuse('State OH Local Business', 'n/a', f"{form}: income in more than one city has to be apportioned. Turn on apportion and fill Schedule Y.", f"{form}: income in more than one city has to be apportioned. Turn on apportion and fill Schedule Y.")
    given = {n: {c: l.pop(f"i{n}{c}") for c in "abcdef"} for n in range(1, 5)}
    if any(any(row.values()) for n, row in given.items() if not names[n - 1]):
        raise refuse('State OH Local Business', 'n/a', f"{form}: name the city for each row with amounts.", f"{form}: name the city for each row with amounts.")
    l["b"] = _c(total(l, *"opqr") * FIVE_PERCENT)
    l["m"] = l["2a"] = total(l, *"abcde")
    l["z"] = l["2b"] = total(l, *"nopqr")
    l["2c"] = l["2a"] - l["2b"]
    l["3a"] = l["1"] + l["2c"]
    loss = l.pop("k")
    _loss(form, "3C", loss, l["3a"])
    adjusted = l["3a"] - loss
    everywhere = None
    if apportion:
        l["y2"] *= 8
        l["y3"] = l["y1"] + l["y2"]
        everywhere = (l["y3"], l["y4"], l["y5"])
        l["y6"] = adjusted
    elif any(row[c] for row in given.values() for c in "abcd") or any(l[n] for n in ("y1", "y2", "y4", "y5")):
        raise refuse('State OH Local Business', 'n/a', f"{form}: Schedule Y is used only when income is apportioned. Turn on apportion or clear it.", f"{form}: Schedule Y is used only when income is apportioned. Turn on apportion or clear it.")
    percent_total = ZERO
    taxable = ZERO
    for n, name, rate in cities:
        row = given[n]
        average = Decimal(100)
        if apportion:
            inside = (row["a"] + 8 * row["b"], row["c"], row["d"])
            percents, average = _average(form, name, inside, everywhere)
            for step, percent in enumerate(percents, 1):
                if percent is not None:
                    l[f"g{step}{'abcd'[n - 1]}"], l[f"j{step}{'abcd'[n - 1]}"] = inside[step - 1], percent
            l["j4" + "abcd"[n - 1]] = average
        percent_total += average
        c = "abcd"[n - 1]
        l["f2" + c] = _c(adjusted * average / 100)
        if apportion:
            l["j5" + c] = l["f2" + c]
        if loss:
            l["h1" + c], l["h2" + c], l["h3" + c] = l["3a"], -loss, adjusted
        taxable += l["f2" + c]
        l["f3" + c] = rate
        l["f4" + c] = _c(max(ZERO, l["f2" + c]) * rate / 100)
        l["f5" + c], l["f6" + c] = row["e"], row["f"]
        due = l["f4" + c] - row["e"] - row["f"]
        l["f7" + c] = _over_ten(due)
        l["f8" + c] = _over_ten(-due) if credit_overpayments else ZERO
        l["f9" + c] = ZERO if credit_overpayments else _over_ten(-due)
    if percent_total > 100:
        raise refuse('State OH Local Business', 'n/a', f"{form} Schedule Y: the cities add up to more than 100 percent.", f"{form} Schedule Y: the cities add up to more than 100 percent.")
    if apportion:
        l["y7"] = l["3b0"] = percent_total
        l["y8"] = taxable
        l["3b"] = _c(l["3a"] * percent_total / 100)
    l["3c"] = (l["3b"] if apportion else l["3a"]) - taxable
    l["4"] = taxable
    for column in "2456789":
        l["f" + column] = total(l, *(f"f{column}{'abcd'[n - 1]}" for n, _, _ in cities))
