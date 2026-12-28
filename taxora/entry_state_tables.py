"""Named boxes for the table entries of the state screens (docs/plans/STATE_LOCAL_PLAN.md, item A0).

A state function that takes a table or list says how to enter it, so the screen shows one labeled box per amount:

    from taxora.entry_state_tables import record, rows
    ENTRY_TABLES = {"schedule_a": record(("6a", "Line 6a: income"), ("6b", "Line 6b: exempt part")),
                    "w2s": rows(("employer", "Employer"), ("wages", "Wages"))}
    ENTRY_CAPTIONS = {"line4_wages": "Line 4: wages"}       # optional better captions for plain parameters
    ENTRY_CHOICES = {"residency": ("resident", "nonresident")}

Shapes (what the function receives):
    record  {name: value}, blank boxes left out     pair   (value, value), blank is "0"
    grid    {row: {column: value}}                  rows   [{name: value}, ...], blank rows left out
    values  [value, ...]                            tuples [(value, value), ...]
    named   {name typed by the user: value}
A box is ("name", "caption") or ("name", "caption", kind) with kind "text", "count" (whole number), "bool" or another table.
`call(module, function, drop=(...))` builds a record from the parameters of the function that will receive it.
Each box is stored under a dotted path: "schedule_a.6a", "w2s.2.wages" (rows count from 1). Nothing is computed here.
"""
import importlib
import inspect
import re
from dataclasses import dataclass
from .diagnostics import refuse


@dataclass(frozen=True)
class Box:
    name: str
    caption: str
    kind: object = "text"          # "text", "count", "bool" or a Table
    required: bool = False         # refused when the rest of its table is filled in and this is blank
    default: str = ""


@dataclass(frozen=True)
class Table:
    shape: str
    boxes: tuple
    lines: tuple = ()              # grid only: (row name, row caption)
    limit: int = 0                 # rows, values, tuples and named: the most rows the form takes (0: no limit)


def _boxes(items):
    return tuple(item if isinstance(item, Box) else Box(*item) for item in items)


def record(*boxes):
    return Table("record", _boxes(boxes))


def pair(*boxes):
    return Table("pair", _boxes(boxes))


def grid(lines, *boxes):
    return Table("grid", _boxes(boxes), tuple(lines))


def rows(*boxes, limit=0):
    return Table("rows", _boxes(boxes), limit=limit)


def tuples(*boxes, limit=0):
    return Table("tuples", _boxes(boxes), limit=limit)


def values(caption, limit=0):
    return Table("values", (Box("value", caption),), limit=limit)


def named(name_caption, value_caption="Amount", limit=0):
    return Table("named", (Box("name", name_caption), Box("value", value_caption)), limit=limit)


def call(module, function, drop=(), captions=None, tables=None):
    """A record with one box per keyword parameter of `function` (its amounts come from there, so it cannot drift)."""
    boxes = []
    for p in inspect.signature(getattr(importlib.import_module(module), function)).parameters.values():
        if p.name in ("reviewed", *drop):
            continue
        kind = (tables or {}).get(p.name)
        if kind is None:
            is_flag = isinstance(p.default, bool) or p.annotation is bool
            kind = "bool" if is_flag else "count" if isinstance(p.default, int) else "text"
        plain = p.default is inspect.Parameter.empty or p.default is None or isinstance(p.default, tuple)
        default = "" if plain else ("1" if p.default else "") if kind == "bool" else str(p.default)
        if default == "0":
            default = ""
        boxes.append(Box(p.name, (captions or {}).get(p.name) or caption(p.name), kind,
                         p.default is inspect.Parameter.empty and kind != "bool", default))
    return Table("record", tuple(boxes))


def caption(name):
    match = re.match(r"^line_?(\d+[a-z]?)(?:_(.*))?$", name)
    if match:
        rest = (match.group(2) or "").replace("_", " ")
        return f"Line {match.group(1)}" + (f": {rest}" if rest else "")
    text = name.replace("_", " ")
    return text[:1].upper() + text[1:]


REPEATING = ("rows", "values", "tuples", "named")


def row_count(path, entered):
    """Count explicit unchecked defaults too. The builder skips unused rows."""
    head, found = path + ".", 0
    for name, text in entered.items():
        if name.startswith(head):
            number = name[len(head):].split(".", 1)[0]
            if re.fullmatch(r"[1-9][0-9]{0,2}", number) and int(number) <= 200:
                found = max(found, int(number))
    return found


def leaves(table, path, count=1):
    """(path, box) for every box of the table; repeating tables give `count` rows."""
    if table.shape in REPEATING:
        prefixes = [f"{path}.{n}" for n in range(1, count + 1)]
    elif table.shape == "grid":
        prefixes = [f"{path}.{name}" for name, _caption in table.lines]
    else:
        prefixes = [path]
    out = []
    for prefix in prefixes:
        for box in table.boxes:
            if isinstance(box.kind, Table):
                out += leaves(box.kind, f"{prefix}.{box.name}", count)
            else:
                out.append((f"{prefix}.{box.name}", box))
    return out


def lookup(table, path, name):
    """Resolve one saved path without expanding rows. Each nested table has its own limit."""
    if not name.startswith(path + "."):
        return None
    rest = name[len(path)+1:]
    if table.shape in REPEATING:
        row, _, rest = rest.partition(".")
        if not re.fullmatch(r"[1-9][0-9]{0,2}", row) or int(row) > min(200, table.limit or 200):
            return None
    elif table.shape == "grid":
        row, _, rest = rest.partition(".")
        if not any(str(key) == row for key, _ in table.lines):
            return None
    for box in table.boxes:
        if isinstance(box.kind, Table):
            found = lookup(box.kind, box.name, rest)
            if found is not None:
                return found
        elif rest == box.name:
            return box
    return None


def owns(table, path, name):
    return lookup(table, path, name) is not None


def _leaf(box, text, where, convert):
    if box.kind == "bool":
        if text not in ("", "0", "1"):
            raise refuse("State table", box.caption, "Invalid checkbox.", "Use 1 or 0.")
        return text == "1"
    if box.kind == "count":
        if not re.fullmatch(r"\d+", text):
            raise refuse('Entry State Tables', 'n/a', f"{where}{box.caption}: enter a whole number.", f"{where}{box.caption}: enter a whole number.")
        return int(text)
    return convert(text)


def _group(boxes, prefix, entered, where, convert):
    """({name: value} of the boxes filled in, whether anything was typed)."""
    out, used = {}, False
    for box in boxes:
        path = f"{prefix}.{box.name}"
        if isinstance(box.kind, Table):
            value = build(box.kind, path, entered, f"{where}{box.caption}, ", convert)
            if value is not None:
                out[box.name], used = value, True
            continue
        text = str(entered.get(path, box.default) or "").strip()
        used = used or text != box.default
        if text or box.kind == "bool":
            out[box.name] = _leaf(box, text, where, convert)
    return out, used


def _require(boxes, out, where):
    for box in boxes:
        if box.required and box.name not in out:
            raise refuse('Entry State Tables', 'n/a', f"{where}{box.caption} is required.", f"{where}{box.caption} is required.")


def build(table, path, entered, where="", convert=str):
    """The value the state function receives, or None when every box is blank."""
    if table.shape in ("record", "pair"):
        out, used = _group(table.boxes, path, entered, where, convert)
        if not used:
            return None
        _require(table.boxes, out, where)
        return out if table.shape == "record" else tuple(out.get(box.name, convert("0")) for box in table.boxes)
    if table.shape == "grid":
        result = {}
        for name, row_caption in table.lines:
            out, used = _group(table.boxes, f"{path}.{name}", entered, f"{where}{row_caption}, ", convert)
            if used:
                result[name] = {box.name: out.get(box.name, convert("0")) for box in table.boxes}
        return result or None
    found = []
    for number in range(1, row_count(path, entered) + 1):
        place = f"{where}row {number}, "
        out, used = _group(table.boxes, f"{path}.{number}", entered, place, convert if table.shape != "named" else str)
        if not used:
            continue
        if table.shape == "rows":
            _require(table.boxes, out, place)
            found.append(out)
        elif table.shape == "tuples":
            found.append(tuple(out.get(box.name, convert("0")) for box in table.boxes))
        elif table.shape == "values":
            found.append(out["value"])
        else:
            if len(out) < 2:
                raise refuse('Entry State Tables', 'n/a', f"{place}enter both the name and the amount.", f"{place}enter both the name and the amount.")
            found.append((out["name"], convert(out["value"])))
    if table.limit and len(found) > table.limit:
        raise refuse('Entry State Tables', 'n/a', f"{where}the form takes at most {table.limit} rows.", f"{where}the form takes at most {table.limit} rows.")
    if table.shape == "named":
        if len(dict(found)) != len(found):
            raise refuse('Entry State Tables', 'n/a', f"{where}each name can be used once.", f"{where}each name can be used once.")
        return dict(found) or None
    return found or None


_PA = [("1a", "Line 1a: gross compensation"), ("1b", "Line 1b: unreimbursed employee expenses"), ("2", "Line 2: interest"),
       ("3", "Line 3: dividends"), ("4", "Line 4: business income or loss"), ("5", "Line 5: gain or loss on property"),
       ("6", "Line 6: rents and royalties"), ("7", "Line 7: estates and trusts"), ("8", "Line 8: gambling and lottery")]
_COLUMNS = (("0", "You"), ("1", "Spouse"))


def _central(module):
    """Tables of the modules that do not carry their own ENTRY_TABLES."""
    name = module.__name__.rsplit("state_", 1)[-1]
    if name == "al_form20c":
        return {"schedule_a": record(*((k, f"Schedule A line {k}") for k in module.ADDITIONS + module.DEDUCTIONS))}
    if name == "ga_form600":
        return {"schedule4": record(*((k, f"Schedule 4 line {k}") for k in module.SCHEDULE4)),
                "schedule5": record(*((k, f"Schedule 5 line {k}") for k in module.SCHEDULE5)),
                "schedule8": record(("property_georgia", "Property, Georgia"), ("property_everywhere", "Property, everywhere"),
                                    ("receipts_georgia", "Gross receipts, Georgia"),
                                    ("receipts_everywhere", "Gross receipts, everywhere"))}
    if name == "ia_1040":
        return {"tuition_expenses": values("Tuition and textbook expense, one row per dependent")}
    if name == "mo_1040":
        return {k: pair(*_COLUMNS) for k in ("additions", "subtractions", "modification", "resident_credit", "other_taxes")}
    if name == "oh_it1040":
        paid = tuples(("0", "Amount paid"), ("1", "Credit taken before"), limit=2)
        return {"credit_inputs": call(module.__name__, "schedule_of_credits_lines", ("filing_status", "magi"), tables={
            "child_care": record(Box("line_9c", "Federal Form 2441 line 9c", "text", True),
                                 Box("line_11", "Federal Form 2441 line 11", "text", True)),
            "displaced_worker": paid, "home_school": values("Home school expenses, one row per child"),
            "scholarship": values("Scholarship donation, one row per spouse", limit=2)})}
    if name == "pa_pa40":
        lines = record(*((str(n), f"Schedule SP eligibility income line {n}") for n in range(1, 11)))
        return {"taxpayer": record(*_PA), "spouse": record(*_PA),
                "allocation": record(*((str(n), f"Line {n}") for n in range(30, 37))),
                "sp": call(module.__name__, "schedule_sp", ("tax_line_12", "resident_credit_line_22"),
                           tables={"eligibility_income": lines})}
    if name == "tx_franchise":
        return {"compensation_by_person": named("Employee or owner", "Wages and cash compensation"),
                "item28_inputs": call(module.__name__, "compute_tx_item28", ("apportioned_margin",)),
                "credit_available": named("Credit", "Balance available"), "credit_claimed": named("Credit", "Amount claimed"),
                "compensation_other": record(*((k, caption(k)) for k in module.COMP_OTHER_KEYS))}
    if name == "ms_corporate_return":
        county = rows(Box("county_code", "County code (01-82)", "text", True), Box("real_property", "Real property", "text", True),
                      Box("personal_property", "Personal property", "text", True))
        table = call("taxora.state_ms_franchise_capital", "compute_83_110", tables={
            "assessed_property_by_county": county, "is_100_percent_mississippi": "bool", "is_initial_return": "bool",
            "tax_period_months": "count"})
        return {"franchise_capital_inputs": table}
    return {}


def tables(module):
    """{parameter: Table} for a state module."""
    return {**_central(module), **getattr(module, "ENTRY_TABLES", {})}
