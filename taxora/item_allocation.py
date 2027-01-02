"""Which government each item belongs to, and how much of it: federal only, states or localities only, or both.

One item is one box of one source document (or one workpaper amount). The preparer says where it applies. For each
state or locality the preparer also says how the amount is split: the whole amount, an exact dollar amount, a percent,
or resident days. Nothing is assumed: a missing split is an error, never zero, and no state rule is applied here. The
state's own sourcing rule stays with its reviewed form.

``allocate`` returns totals by destination line, totals by jurisdiction, a trace from each document box to each line,
and findings. An "error" finding means the amount can't be used, and then nothing at all is posted, so a partial total
never looks like a whole one. A "check" needs a look.

Item: {"id", "document", "box", "kind", "applies", "amount", "federal": {"form", "line"}, "states": [row, ...]}
State row: {"state": "NY", "locality": "", "method": "all|dollars|percent|days", "value", "form", "line"}
residency: {"NY": "resident|part_year_resident|nonresident"}, the filer's status in each state.

Usage: python -m taxora.item_allocation ITEMS.json --year 2025|2026
"""
import json
import re
import sys
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path

from .diagnostics import refuse
from .money import money
from .state_registry import NO_INDIVIDUAL_INCOME_TAX_2025, STATE_CODES, jurisdiction_status
from .state_residency import NONRESIDENT, RESIDENCY_STATUSES, RESIDENT, allocate_by_days

KINDS = ("Income", "Deduction", "Credit", "Withholding", "Adjustment")
APPLIES = ("Federal only", "State or local only", "Federal and state or local")
METHODS = ("all", "dollars", "percent", "days")
YEARS = (2025, 2026)
CENT = Decimal("0.01")
# Lines the return figures itself or carries from a schedule. An item may only go to an entry line.
_FROM_SCHEDULES = {"8", "10", "17", "20", "23", "31"}
TOTALS = {
    "1040": {"1z", "9", "11a", "11b", "14", "15", "16", "18", "21", "22", "24", "24a", "24c", "25d", "32", "32a", "32c",
             "33", "34", "37"} | _FROM_SCHEDULES,
    "1040s1": {"9", "10", "25", "26"}, "1040s3": {"7", "8", "14", "15"}, "1040sa": {"3", "4", "5d", "5e", "7", "10", "14", "17"},
}
TOTALS_S2 = {2025: {"1z", "3", "7", "18", "21"}, 2026: {"1z", "3", "14", "15", "16c", "17d", "19c", "20", "21"}}


def _amount(value, label):
    if not isinstance(value, str) or not value.strip():
        raise refuse("Item allocation", label, f"{label} is missing.", "Enter the amount from the document; type 0.00 only "
                     "when the document shows zero.")
    return money(value)


def _split(amount, row, year):
    """The part of ``amount`` that belongs to one state row."""
    method, value = row.get("method"), str(row.get("value") or "").strip()
    if method not in METHODS:
        raise refuse("Item allocation", "Split", "say how this amount is split: all, dollars, percent or days.",
                     "Choose a split for the state.")
    if method == "all":
        if value:
            raise refuse("Item allocation", "Split", "the whole amount takes no dollars, percent or days.",
                         "Clear the value, or choose the split it belongs to.")
        return amount
    if not value:
        raise refuse("Item allocation", "Split", f"the {method} for this state are blank.", "Enter them; blank is not zero.")
    if method == "dollars":
        part = money(value)
    elif method == "percent":
        try:
            percent = Decimal(value.rstrip("% "))
        except InvalidOperation:
            percent = Decimal("NaN")
        if not percent.is_finite() or not 0 <= percent <= 100:
            raise refuse("Item allocation", "Split", f"{value!r} is not a percent from 0 to 100.", "Enter a percent such as 62.5.")
        part = (amount * percent / 100).quantize(CENT, ROUND_HALF_UP)
    else:
        if not value.isascii() or not value.isdigit():
            raise refuse("Item allocation", "Split", f"{value!r} is not a whole number of days.", "Enter the resident days.")
        part = Decimal(str(allocate_by_days(amount, int(value), year)["resident"]))
    if part * amount < 0 or abs(part) > abs(amount):
        raise refuse("Item allocation", "Split", f"{part:.2f} is not part of {amount:.2f}.",
                     "A state's share cannot be more than the item or have the other sign.")
    return part


def _federal_target(target, year):
    from . import field_map_generated as maps
    form, line = str((target or {}).get("form") or ""), str((target or {}).get("line") or "")
    if not form or not line:
        raise refuse("Item allocation", "Federal line", "the federal form and line are blank.", "Enter both, such as 1040 and 1a.")
    try:
        lines = {key.partition(":")[2] for key in maps.mapped_lines(form, year)}
    except ValueError:
        lines = set()
    if line not in lines or re.match(r"(w|cb)[\d_a-z]*\Z", line):
        raise refuse("Item allocation", "Federal line", f"{form} line {line} is not a line of a {year} form in Taxora.",
                     "Use the form key and printed line, such as 1040 and 1a.")
    if line in (TOTALS_S2[year] if form == "1040s2" else TOTALS.get(form, ())):
        raise refuse("Item allocation", "Federal line", f"{form} line {line} is a total the return figures.",
                     "Use the entry line above it.")
    return form, line


def _state_target(row, code, year):
    """(form, line), or None when the preparer gave no destination. Refuses one that doesn't exist."""
    form, line = str(row.get("form") or "").strip(), str(row.get("line") or "").strip()
    if not form and not line:
        return None
    if year != 2025:
        raise refuse("Item allocation", "State line", f"no {year} state return is built for {code}, so {form or line} can't "
                     "take an amount.", "Leave the state form and line blank; the amount is kept by state.")
    from . import entry_states
    if form not in entry_states.FORMS or entry_states.FORMS[form].code != code:
        raise refuse("Item allocation", "State line", f"{form!r} is not a {code} return in Taxora.",
                     "Use the form name shown on the State returns page, such as NY IT-203.")
    places = {f.name: f for f in entry_states.fields(form) if f.kind == "text"}
    name = line if line in places else next((n for n, f in places.items() if f.caption.casefold() == line.casefold()), None)
    if name is None:
        raise refuse("Item allocation", "State line", f"{form} has no amount box {line!r}.",
                     "Use a box name or caption from that state's entry screen.")
    return form, name


def _check_shares(item, amount, shares, residency, add):
    """Findings about one item's split across states."""
    total = sum(shares.values(), Decimal(0))
    if item["kind"] == "Withholding":
        if abs(total) > abs(amount):
            add("error", f"{total:.2f} of withholding is given to states, but the document shows {amount:.2f}.")
        elif total != amount:
            add("check", f"{amount - total:.2f} of this withholding is not given to any state.")
        return
    away = {code: part for code, part in shares.items() if residency.get(code) == NONRESIDENT}
    if abs(sum(away.values(), Decimal(0))) > abs(amount):
        add("error", "Nonresident states together are given more than the whole item.")
    homes = [code for code in shares if residency.get(code) == RESIDENT]
    if len(homes) > 1:
        add("check", f"{' and '.join(homes)} are both full-year resident states. Confirm each claim.")
    unknown = sorted(code for code in shares if code not in residency)
    if len(shares) > 1 and unknown:
        add("check", f"Say whether the filer was a resident of {', '.join(unknown)}, so the split can be checked.")
    if abs(total) > abs(amount):
        add("check", f"States together are given {total:.2f} of {amount:.2f}. That is right only when a home state taxes "
            "income another state also taxes. The credit for tax paid to another state is a separate entry.")
    elif total != amount and item["kind"] == "Income" and not homes:
        add("check", f"{amount - total:.2f} of this income is not given to any state.")


def allocate(items, year, residency=None):
    """Totals by destination, totals by jurisdiction, the trace and the findings. See the module text."""
    if year not in YEARS:
        raise refuse("Item allocation", "Year", f"{year!r} is not supported.", "Use 2025 or 2026.")
    if type(items) is not list:
        raise refuse("Item allocation", "Items", "items must be a list.", "Give one entry for each document box.")
    residency = dict(residency or {})
    bad = [c for c, s in residency.items() if c not in STATE_CODES or s not in RESIDENCY_STATUSES]
    if bad:
        raise refuse("Item allocation", "Residency", f"the residency entry for {bad[0]!r} is not usable.",
                     f"Use a state code with one of {', '.join(RESIDENCY_STATUSES)}.")
    findings, trace, federal, states, places, used, seen = [], [], {}, {}, {}, {}, {}
    for index, item in enumerate(items):
        def add(level, message, _index=index):
            findings.append({"item": _index, "level": level, "message": message})
        try:
            _one(item, index, year, residency, add, trace, federal, states, places, used, seen)
        except ValueError as exc:
            add("error", str(exc))
    blocked = any(f["level"] == "error" for f in findings)
    text = (lambda table: {k: f"{v:.2f}" for k, v in sorted(table.items())})
    return {"year": year, "posted": not blocked,
            "federal": {} if blocked else {form: text(lines) for form, lines in sorted(federal.items())},
            "states": {} if blocked else {form: text(lines) for form, lines in sorted(states.items())},
            "by_jurisdiction": {} if blocked else {place: text(kinds) for place, kinds in sorted(places.items())},
            "trace": trace, "findings": findings}


def _one(item, index, year, residency, add, trace, federal, states, places, used, seen):
    if type(item) is not dict:
        raise refuse("Item allocation", "Item", "each item must be a mapping.", "Correct the entry.")
    document, box = (str(item.get(k) or "").strip() for k in ("document", "box"))
    kind, applies = item.get("kind"), item.get("applies")
    for label, ok in (("document", document), ("box", box), ("kind", kind in KINDS), ("where it applies", applies in APPLIES)):
        if not ok:
            raise refuse("Item allocation", label, f"the {label} is missing or not on the list.", f"Enter the {label}.")
    amount = _amount(item.get("amount"), "Amount")
    to_federal, rows = applies != APPLIES[1], item.get("states") or []
    if amount < 0 and kind in ("Credit", "Withholding"):
        raise refuse("Item allocation", "Amount", f"{kind.lower()} cannot be negative.", "Enter the amount shown on the document.")
    if type(rows) is not list or any(type(r) is not dict for r in rows):
        raise refuse("Item allocation", "States", "states must be a list of entries.", "Correct the entry.")
    if applies == APPLIES[0] and rows:
        raise refuse("Item allocation", "States", "a federal-only item has state entries.", "Remove them, or change where it applies.")
    if applies != APPLIES[0] and not rows:
        raise refuse("Item allocation", "States", "no state or locality is chosen.", "Add one, or choose Federal only.")
    if kind == "Withholding" and applies == APPLIES[2]:
        raise refuse("Item allocation", "Where it applies", "tax withheld was paid to one government, so it can't be both.",
                     "Enter federal and state withholding as separate boxes.")
    source, taken = (document.casefold(), box.casefold()), []

    def take(place):
        if (source, place) in used:
            raise refuse("Item allocation", "Duplicate", f"{document} box {box} is already used for {place} by item "
                         f"{used[(source, place)] + 1}.", "Remove one of them; the same amount can't count twice.")
        taken.append(place)

    posts = []
    if to_federal:
        target = _federal_target(item.get("federal"), year)
        take("the federal return")
        posts.append((federal, *target, amount, "Federal"))
    elif any((item.get("federal") or {}).values()):
        raise refuse("Item allocation", "Federal line", "a state or local item has a federal line.",
                     "Clear it, or change where it applies.")
    shares = {}
    for row in rows:
        code, local = str(row.get("state") or "").strip().upper(), " ".join(str(row.get("locality") or "").split())
        if code not in STATE_CODES:
            raise refuse("Item allocation", "State", f"{code or 'blank'} is not a state code.", "Use two letters, such as NY.")
        place = f"{code} {local}".strip()
        if place.casefold() in (p.casefold() for p in taken):
            raise refuse("Item allocation", "State", f"{place} is listed twice for this item.", "Combine the two entries.")
        part = _split(amount, row, year)
        target = _state_target(row, code, year)
        take(place)
        posts.append((states, *(target or (None, None)), part, place))
        if not local:
            shares[code] = part
        if target is None:
            status = jurisdiction_status(code, year)
            if not status.get("active"):
                note = NO_INDIVIDUAL_INCOME_TAX_2025.get(code) if year == 2025 else None
                add("check", f"{place}: no {year} return is built. {note or 'The amount is kept by state.'}")
            else:
                add("check", f"{place}: no state line is chosen. {part:.2f} is kept by state and is not on a return.")
    if shares:
        _check_shares(item, amount, shares, residency, add)
    twin = seen.setdefault((box.casefold(), kind, amount), (index, document))
    if twin[0] != index and amount and twin[1].casefold() != document.casefold():
        add("check", f"{document} and {twin[1]} show the same amount in box {box}. Confirm they are two documents.")
    for place in taken:
        used[(source, place)] = index
    for table, form, line, part, place in posts:
        if form:
            lines = table.setdefault(form, {})
            lines[line] = lines.get(line, Decimal(0)) + part
        kinds = places.setdefault(place, {})
        kinds[kind] = kinds.get(kind, Decimal(0)) + part
        trace.append({"item": index, "document": document, "box": box, "kind": kind, "amount": f"{amount:.2f}",
                      "jurisdiction": place, "share": f"{part:.2f}", "to": f"{form} {line}" if form else None})


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    try:
        year = int(args[args.index("--year") + 1])
        data = json.loads(Path(args[0]).read_text(encoding="utf-8"))
        result = allocate(data["items"], year, data.get("residency"))
    except (OSError, ValueError, KeyError, IndexError, TypeError) as exc:
        print(f"Cannot continue: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=1))
    return 0 if result["posted"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
