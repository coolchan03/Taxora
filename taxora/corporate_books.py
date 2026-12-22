"""Balance sheets and book reconciliations (Schedules L, M-1, M-2) for the 2025 niche corporate returns,
assembled with each form's calculation into one return package.

Sources (pinned, data/irs-2025-pdf-sha256.json): f1120c--2025.pdf p5, f1120pc--2025.pdf pp8-9,
f1120rei--2025.pdf p5, f1120ric--2025.pdf p4, f1120f--2025.pdf p8, f1120fm1--2025.pdf (Schedules M-1 and M-2,
Rev. 12-2025) and f1120l--2025.pdf p4. Form 1120-L prints a Schedule L of its own and no M-1 or M-2.

Exemptions applied, from each instructions file: 1120-C receipts and total assets under $250,000; 1120-RIC and
1120-F total assets under $25,000 (M-1 and M-2). Schedule M-3 replaces M-1 at $10,000,000 of assets for 1120-C and
1120-PC; it is not built, so M-1 is refused there.

Judgment call (KNOWN_ISSUES ASM-1): 1120-F Schedule M-1 line 10 is tied to Section II line 29, as Form 1120 ties its
line 10 to taxable income before the NOL and special deductions.

Every amount is a reviewed entry; nothing is balanced or plugged. A schedule that does not tie is refused.
Not built: attached statements, Schedule M-3, printing on the official forms, and the schedules each calculation
module lists as not built.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from importlib import import_module

from taxora.diagnostics import refuse
from taxora.niche_inputs import ZERO, amount, lines, require_reviewed


@dataclass(frozen=True)
class Layout:
    name: str
    module: str
    function: str
    assets: tuple
    liabilities: tuple
    contra: tuple           # subtracted from their side
    signed: tuple           # may be negative
    total_assets: str
    total_liabilities: str
    retained: str           # unappropriated retained earnings (ties to M-2)
    m1: str | None          # key into M1
    target: tuple | None    # (result key, line) M-1 income must equal
    m3_at: Decimal | None = None
    exempt_assets_under: Decimal | None = None
    exempt_needs_receipts: bool = False


def _split(text):
    return tuple(text.split())


# M-1 layouts: additions, subtractions, subtraction total line, income line.
M1 = {
    "plain": (_split("1 2 3 4 5"), _split("7 8"), "9", "10"),
    "reit": (_split("1 2a 3 4 5"), _split("7 8 9 10"), "11", "12"),
    "ric": (_split("1 2 3 4 5"), _split("7 8 9 10"), "11", "12"),
}
_LIAB_26 = _split("14 15 16 17 18 19 20a 20b 21 22 23 24 25")

LAYOUTS = {
    "1120-C": Layout(
        "Form 1120-C", "form1120c", "cooperative_return",
        _split("1 2a 2b 3 4 5 6 7 8a 8b 9a 9b 10 11a 11b 12"),
        _split("14 15 16 17 18 19 20a 20b 21 22 23 24 25 26 27"),
        _split("2b 8b 9b 11b 27"), _split("24 25 26"), "13", "28", "25", "plain", ("page1", "25a"),
        m3_at=Decimal("10000000"), exempt_assets_under=Decimal("250000"), exempt_needs_receipts=True),
    "1120-PC": Layout(
        "Form 1120-PC", "form1120pc", "property_casualty_return",
        _split("1 2a 2b 3 4 5 6 7 8 9 10a 10b 11a 11b 12 13a 13b 14"),
        _split("16 17 18 19 20 21 22 23a 23b 24 25 26 27 28"),
        _split("2b 10b 11b 13b 28"), _split("25 26 27"), "15", "29", "26", "plain", ("pc", "35/19"),
        m3_at=Decimal("10000000")),
    "1120-REIT": Layout(
        "Form 1120-REIT", "form1120reit", "reit_return",
        _split("1 2a 2b 3 4 5 6 7 8 9a 9b 10 11a 11b 12"), _LIAB_26,
        _split("2b 9b 11b 25"), _split("22 23 24"), "13", "26", "23", "reit", ("part_i", "23")),
    "1120-RIC": Layout(
        "Form 1120-RIC", "form1120ric", "ric_return",
        _split("1 2a 2b 3 4 5 6 7 8 9a 9b 10 11a 11b 12"),
        _split("14 15 16 17 18 19 20 21 22 23 24 25"),
        _split("2b 9b 11b 25"), _split("22 23 24"), "13", "26", "23", "ric", ("part_i", "26"),
        exempt_assets_under=Decimal("25000")),
    "1120-F": Layout(
        "Form 1120-F", "form1120f", "foreign_corporation_return",
        _split("1 2a 2b 3 4 5 6a 6b 6c 7 8 9a 9b 10a 10b 11a 11b 12 13a 13b 14 15 16a 16b"),
        _split("18 19a 19b 20 21 22a 22b 23 24a 24b 25a 25b 26 27 28 29 30"),
        _split("2b 10b 11b 13b 30"), _split("27 28 29"), "17", "31", "28", "plain", ("section_ii", "29"),
        exempt_assets_under=Decimal("25000")),
}
FORMS = tuple(LAYOUTS) + ("1120-L",)

L_1120L_PART_I = _split("1 2 3 4")
L_1120L_SUBTOTALS = _split("1 2")
L_1120L_RESERVES = tuple(str(n) for n in range(3, 14))
COLUMNS = ("beginning", "end")


def _columns(form, schedule_l):
    if type(schedule_l) is not dict or set(schedule_l) != set(COLUMNS):
        raise refuse(form, "L", "Schedule L needs the beginning and end of year columns.", "Enter both columns.")
    return schedule_l


def _balance_sheet(lay, schedule_l):
    out = {}
    for col, given in _columns(lay.name, schedule_l).items():
        v = lines(lay.name, given, lay.assets + lay.liabilities, signed=lay.signed)

        def side(keys):
            return sum((-v[k] if k in lay.contra else v[k] for k in keys), ZERO)

        v[lay.total_assets] = side(lay.assets)
        v[lay.total_liabilities] = side(lay.liabilities)
        if v[lay.total_assets] != v[lay.total_liabilities]:
            raise refuse(lay.name, lay.total_liabilities,
                         f"Schedule L {col} does not balance: assets {v[lay.total_assets]}, "
                         f"liabilities and equity {v[lay.total_liabilities]}.",
                         f"Correct the {col} column; Taxora does not plug a difference.")
        out[col] = v
    return out


def _m1(lay, given, income):
    adds, subs, sub_total, last = M1[lay.m1]
    known = adds + subs + (("2b",) if lay.m1 == "reit" else ())
    v = lines(lay.name, given, known, signed=("1", "2", "2a", "4", "5", "7", "8"))
    if lay.m1 == "reit":
        v["2c"] = v["2a"] - v["2b"]
        counted = ("1", "2c", "3", "4", "5")
    else:
        counted = adds
    v["6"] = sum((v[k] for k in counted), ZERO)
    v[sub_total] = sum((v[k] for k in subs), ZERO)
    v[last] = v["6"] - v[sub_total]
    if v[last] != income:
        raise refuse(lay.name, last, f"Schedule M-1 line {last} is {v[last]} but the return shows {income} "
                     f"(difference {v[last] - income}).", "Correct the book income or the reconciling items.")
    return v


def _m2(lay, given, sheet, book_income):
    v = lines(lay.name, given, ("3", "5a", "5b", "5c", "6"), signed=("3", "6"))
    v["1"] = sheet["beginning"][lay.retained]
    v["2"] = book_income
    v["4"] = v["1"] + v["2"] + v["3"]
    v["7"] = v["5a"] + v["5b"] + v["5c"] + v["6"]
    v["8"] = v["4"] - v["7"]
    closing = sheet["end"][lay.retained]
    if v["8"] != closing:
        raise refuse(lay.name, "8", f"Schedule M-2 ends at {v['8']} but Schedule L line {lay.retained} ends at "
                     f"{closing} (difference {v['8'] - closing}).", "Correct the other increases or decreases.")
    return v


def _target(lay, result):
    key, line = lay.target
    if key == "pc":
        return result["schedule_a"]["35"] if result["schedule_a"] is not None else result["schedule_b"]["19"]
    part = result[key]
    return None if part is None else part[line]


def _life_schedule_l(schedule_l):
    form = "Form 1120-L"
    out = {}
    for col, given in _columns(form, schedule_l).items():
        if type(given) is not dict or set(given) - {"part_i", "part_ii"}:
            raise refuse(form, "L", "Schedule L columns take part_i and part_ii.", "Enter the two parts.")
        one = lines(form, given.get("part_i"), L_1120L_PART_I)
        one["5"] = sum((one[k] for k in L_1120L_PART_I), ZERO)
        two = lines(form, given.get("part_ii"), L_1120L_SUBTOTALS + L_1120L_RESERVES)
        two["14"] = sum((two[k] for k in L_1120L_RESERVES), ZERO)
        out[col] = {"part_i": one, "part_ii": two}
    return out


def assemble(*, form, inputs, schedule_l=None, m1=None, m2=None, reviewed):
    """Calculate one niche corporate return and attach its balance sheet and reconciliations.

    ``inputs`` are the keyword arguments of the form's calculation (without ``reviewed``). Schedules that are
    required are refused when missing; schedules the instructions excuse may be left out.
    """
    if form not in FORMS:
        raise refuse("Corporate return", "1", f"{form} is not one of {', '.join(FORMS)}.", "Choose a listed form.")
    name = "Form " + form
    require_reviewed(name, "1", reviewed)
    if type(inputs) is not dict or "reviewed" in inputs:
        raise refuse(name, "1", "Return inputs must be an object without its own reviewed flag.",
                     "Pass the calculation's entries as inputs.")
    module, function = (("form1120l", "life_company_return") if form == "1120-L"
                        else (LAYOUTS[form].module, LAYOUTS[form].function))
    calculate = getattr(import_module(f"taxora.{module}"), function)
    try:
        result = calculate(**inputs, reviewed=True)
    except TypeError:
        raise refuse(name, "1", "An entry name is missing or not known for this form's calculation.",
                     "Check the input names against the module.")
    out = {"form": form, "return": result, "schedule_l": None, "schedule_m1": None, "schedule_m2": None,
           "not_required": []}

    if form == "1120-L":
        if m1 is not None or m2 is not None:
            raise refuse(name, "L", "Form 1120-L prints no Schedule M-1 or M-2.", "Remove those entries.")
        if schedule_l is None:
            raise refuse(name, "L", "Schedule L is required.", "Enter both columns.")
        out["schedule_l"] = _life_schedule_l(schedule_l)
        return out

    lay = LAYOUTS[form]
    if schedule_l is None:
        if not (form == "1120-C" and m1 is None and m2 is None):
            raise refuse(name, "L", "Schedule L is required.", "Enter both balance sheet columns.")
        total = amount(name, "L", "total assets", inputs.get("total_assets", "0"))
        page = result["page1"]
        receipts = sum((page[k] for k in ("1a", "4", "5", "6", "7", "8", "9")), ZERO)
        if total >= lay.exempt_assets_under or receipts >= lay.exempt_assets_under:
            raise refuse(name, "L", "Schedules L, M-1 and M-2 are required at $250,000 of receipts or assets.",
                         "Enter them.")
        out["not_required"] = ["L", "M-1", "M-2"]
        return out

    sheet = out["schedule_l"] = _balance_sheet(lay, schedule_l)
    assets = sheet["end"][lay.total_assets]
    if form == "1120-C" and amount(name, "L", "total assets", inputs.get("total_assets", "0")) != assets:
        raise refuse(name, "13", "The total assets entered for the return differ from Schedule L line 13.",
                     "Use the Schedule L end-of-year total.")
    excused = (lay.exempt_assets_under is not None and not lay.exempt_needs_receipts
               and assets < lay.exempt_assets_under)
    if m1 is None or m2 is None:
        if not (excused and m1 is None and m2 is None):
            raise refuse(name, "M-1", "Schedules M-1 and M-2 are required.", "Enter both.")
        out["not_required"] = ["M-1", "M-2"]
        return out
    if lay.m3_at is not None and assets >= lay.m3_at:
        raise refuse(name, "M-1", "Total assets of $10 million or more need Schedule M-3, which is not built.",
                     "Prepare Schedule M-3 outside Taxora.")
    income = _target(lay, result)
    if income is None:
        raise refuse(name, "M-1", "There is no Section II income to reconcile to.",
                     "Schedules M-1 and M-2 apply to a corporation that completes Section II.")
    out["schedule_m1"] = _m1(lay, m1, income)
    out["schedule_m2"] = _m2(lay, m2, sheet, out["schedule_m1"]["1"])
    return out


def _walk(title, value, rows):
    if isinstance(value, dict):
        rows.append(f"\n{title}" if title else "")
        flat = {k: v for k, v in value.items() if not isinstance(v, (dict, list, tuple))}
        for key, item in flat.items():
            if item is None or (isinstance(item, Decimal) and not item):
                continue
            rows.append(f"  {key:<14}{item}")
        for key, item in value.items():
            if isinstance(item, (dict, list, tuple)) and key != "sources":
                _walk(f"{title} / {key}" if title else str(key), item, rows)
    elif isinstance(value, (list, tuple)):
        for index, item in enumerate(value, 1):
            _walk(f"{title} [{index}]", item, rows)
    else:
        rows.append(f"  {title:<14}{value}")


def review_text(package):
    """A plain-text review copy of an assembled package: every non-zero line. Not a filing form."""
    rows = [f"Form {package['form']} (2025) review copy - not for filing"]
    _walk("Return", package["return"], rows)
    for key, title in (("schedule_l", "Schedule L"), ("schedule_m1", "Schedule M-1"), ("schedule_m2", "Schedule M-2")):
        if package[key] is not None:
            _walk(title, package[key], rows)
    if package["not_required"]:
        rows.append(f"\nNot required at this size: Schedule {', '.join(package['not_required'])}")
    rows.append("\nAttached statements, Schedule M-3 and official-form printing are not built.")
    return "\n".join(rows) + "\n"
