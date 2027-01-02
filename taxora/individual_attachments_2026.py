"""Supporting schedules and forms of a 2026 Form 1040 review copy, filled from the results the return already carries.

``attachments(result)`` turns each calculator result in ``form1040_from_data(...)["trace"]`` into the values of its
official 2026 form, in the attachment sequence printed on the forms. Most calculators keep totals, not the detail
behind them, so the preparer's own ``entries`` fill names, descriptions, questions and detail lines. An entry may not
replace a computed amount, and detail lines must add up to the computed total they explain. Anything still blank that
the form needs is listed as an open item; nothing is guessed.

``entries`` is {form: {key: text}}, or {form: [{...}, {...}]} for more than one copy of a form. A key is a printed
line ("8"), a column ("20.B"), or "p2:45.yes" when the same key is on two pages. A check box takes True or "X".
"""
import re
from decimal import ROUND_HALF_UP, Decimal

from taxora import field_map_generated as maps
from taxora.farm_rental_4835 import INCOME_LINES, expense_lines
from taxora.money import money
from taxora.print_2026 import CALCULATOR_FORMS, calculation_lines
from taxora.print_set import PrintSetError

ZERO = Decimal("0.00")
# Attachment sequence numbers printed at the top right of each pinned 2026 form.
SEQUENCE = {"1040": 0, "1040s1": 1, "1040s2": 2, "1040s3": 3, "1040sb": 8, "1040sc": 9, "1040sd": 12, "1040se": 13,
            "1040sf": 14, "1040sse": 17, "2441": 21, "4137": 24, "4684": 26, "5329": 29, "6251": 32, "4835": 37,
            "8839": 38, "1040sei": 43, "1040s8": 47, "8606": 48, "8863": 50, "4952": 51, "8889": 52, "8880": 54, "8995": 55,
            "8919": 61, "461": 64, "8941": 65, "6252": 67, "8959": 71, "5695": 75, "8824": 109, "8829": 176, "8801": 801,
            "8582": 858}
TITLES = {"1040": "Form 1040", "1040s1": "Schedule 1 (Form 1040)", "1040s2": "Schedule 2 (Form 1040)",
          "1040s3": "Schedule 3 (Form 1040)", "1040s8": "Schedule 8812 (Form 1040)", "1040sb": "Schedule B (Form 1040)",
          "1040sc": "Schedule C (Form 1040)", "1040sd": "Schedule D (Form 1040)", "1040se": "Schedule E (Form 1040)",
          "1040sf": "Schedule F (Form 1040)", "1040sse": "Schedule SE (Form 1040)",
          "1040sei": "Schedule EIC (Form 1040)", "4684": "Form 4684 Section B"}
# Trace entry of form1040_from_data -> official form. Each has a visually checked 2026 map.
SOURCES = {"schedule_b": "1040sb", "schedule_c": "1040sc", "schedule_e": "1040se", "schedule_f": "1040sf",
           "form2441": "2441", "form4137": "4137", "form4684_b": "4684", "form5329": "5329", "form4835": "4835",
           "form8839": "8839", "form8606": "8606", "form4952": "4952", "form8880": "8880", "form8919": "8919",
           "form461": "461", "form8941": "8941", "form6252": "6252", "form8959": "8959", "form5695": "5695",
           "form8824": "8824", "form8829": "8829", "form8801": "8801", "form8582": "8582",
           "qbi": "8995"}
# These ask for one person's name, so a joint return's two names may not be copied onto them.
ONE_PERSON = {"1040sc", "1040sf", "1040sse", "4137", "5329", "8606", "8889", "8919"}

_C = ("8", "9", "10", "11", "12", "13", "14", "15", "16a", "16b", "16c", "17", "18", "19", "20a", "20b", "21", "22",
      "23", "24a", "24b", "25", "26", "27a", "27b")
_F = (*map(str, range(10, 21)), "21a", "21b", "21c", "22", "23", "24a", "24b", *map(str, range(25, 32)),
      *(f"32{x}" for x in "abcdef"))
_E = ("5", "6", "7", "8", "9", "10", "11", "12", "13a", "13b", "14", "15", "16", "17", "18", "19")
# Computed lines that are themselves part of a longer total: alone, they say nothing about the detail.
_ALONE = {"1040sc": {"27a", "27b", "5"}, "1040se": {"20", "20.B", "20.C"}, "1040sf": {"1c"}}
# (total line, {detail line: sign}): the detail must add to the total once any of it is entered.
SUMS = {
    "1040sb": [("2", {f"1.{n}.amount": 1 for n in range(1, 15)}), ("6", {f"5.{n}.amount": 1 for n in range(1, 16)})],
    "1040sc": [("3", {"1": 1, "2": -1}), ("7", {"5": 1, "6": 1}), ("28", dict.fromkeys(_C, 1)),
               ("27b", {f"48.{n}.amount": 1 for n in range(1, 10)}), ("4", {"40": 1, "41": -1}),
               ("40", {str(n): 1 for n in range(35, 40)})],
    "1040sf": [("1c", {"1a": 1, "1b": -1}),
               ("9", dict.fromkeys(("1c", "2", "3b", "4b", "5a", "5c", "6b", "6d", "7", "8"), 1)),
               ("33", dict.fromkeys(_F, 1))],
    "1040se": [(f"20{c}", {f"{line}{c}": 1 for line in _E}) for c in ("", ".B", ".C")]
              + [(f"21{c}", {f"3{c}": 1, f"4{c}": 1, f"20{c}": -1}) for c in ("", ".B", ".C")],
    "8995": [("2", {f"w{n}": 1 for n in (5, 8, 11, 14, 17)})],
    "4835": [("7", dict.fromkeys(INCOME_LINES, 1)), ("31", dict.fromkeys(expense_lines(2026), 1))],
}
# Boxes the form asks for that no calculator keeps: any one key of a group is enough.
NEEDED = {
    "1040sb": {"payers of interest (line 1)": ("1.1.payer",), "payers of dividends (line 5)": ("5.1.payer",)},
    "1040sc": {"business (line A)": ("A",), "business code (line B)": ("B",),
               "accounting method (line F)": ("F.cash", "F.accrual", "F.other"),
               "material participation (line G)": ("G.yes", "G.no"), "Forms 1099 question (line I)": ("I.yes", "I.no"),
               "gross receipts (line 1)": ("1",), "expense detail (lines 8 to 27b)": tuple(_C)},
    "1040se": {"Forms 1099 question (line A)": ("A.yes", "A.no"), "property address (line 1a)": ("1a.A.street",),
               "type of property (line 1b)": ("1b.A",), "rental days (line 2)": ("2.A.rental_days",),
               "income (line 3 or 4)": ("3", "4")},
    "1040sf": {"farm activity (line A)": ("A",), "activity code (line B)": ("B",),
               "accounting method (line C)": ("C.cash", "C.accrual"), "material participation (line E)": ("E.yes", "E.no"),
               "Forms 1099 question (line F)": ("F.yes", "F.no"), "expense detail (lines 10 to 32f)": tuple(_F)},
    "2441": {"care provider (line 1)": ("1a.1",), "provider number (line 1c)": ("1c.1",),
             "qualifying person (line 2)": ("2.1.first",), "person's number (line 2)": ("2.1.ssn",),
             "earned income (line 4)": ("4",), "adjusted gross income (line 7)": ("7",)},
    "8995": {"business name (line 1i)": ("w3",), "taxpayer number (line 1i)": ("w4",), "business income (line 1i)": ("w5",)},
    "8839": {"child (line 1)": ("1.1.first",), "child's number (line 1)": ("1.1.ssn",)},
}


def refuse(form, message):
    raise PrintSetError(f"2026 {title(form)}: {message}")


def title(form):
    return TITLES.get(form, f"Form {form}")


def rows(value):
    return list(value) if isinstance(value, (list, tuple)) else [value]


def _cents(value):
    return f"{Decimal(str(value)).quantize(Decimal('0.01'), ROUND_HALF_UP):.2f}"


def _decimals(text, form, line, size):
    """The digits after the point, for a box that prints the point itself."""
    value = Decimal(str(text))
    if not 0 <= value < 1 or value != value.quantize(Decimal(1).scaleb(-size)):
        refuse(form, f"line {line} ({text}) does not fit its printed decimal box.")
    return f"{value:.{size}f}"[2:]


def form_lines(form, result):
    """{box key: text} for one calculator result, in the way the official form prints it."""
    if form == "5329":
        lines = next((result[k] for k in ("computed", "lines") if isinstance(result.get(k), dict)), result)
        if not set(lines) & {"4", "8", "17", "25", "33", "41", "49", "51", "55", "61", "63"}:
            return {}                          # only the Schedule 2 amounts; its "5" and "18" are not Form 5329 lines
        out = {k: v for k, v in lines.items() if re.fullmatch(r"\d+[a-z]?", k)}
        return {k: _cents(v) for k, v in out.items()}
    if form == "8995":
        if result.get("form") != "8995":
            return {}                          # over the income limit: Form 8995-A
        out = {k: _cents(v) for k, v in result["line_candidates"].items()}
        for k in ("3", "7", "18", "19"):       # the form prints brackets around these losses
            loss = money(out.pop(k))
            out.update({k: _cents(abs(loss))} if loss else {})
        return out
    out = calculation_lines(result)
    if form == "4952":
        out = {k: _cents(v) for k, v in result.items() if re.fullmatch(r"\d+[a-z]?", k)} or out
    elif form in ("4137", "8919"):
        out.pop("7", None)                     # the wage base is printed on the form
    elif form == "8606" and "10" in out:
        out["10w"], _, out["10d"] = out.pop("10").partition(".")
    elif form == "2441" and "8" in out:
        out["8"] = _decimals(out["8"], form, "8", 2)
    elif form == "8880":
        if "9" in out:
            out["9"] = _decimals(out["9"], form, "9", 1)
        out.update({k: _cents(out[k]) for k in ("10", "12") if k in out})
        if "credit" in result:
            out["12"] = _cents(result["credit"])
    elif form == "8801" and "10" in out:
        out["10"] = _cents(max(money(out["10"]), ZERO))
    elif form == "8829":
        for line in ("12", "23"):
            if f"{line}a" in out:
                out[line], out[f"{line}.b"] = out.pop(f"{line}a"), out.pop(f"{line}b")
    elif form == "4684":
        for old, new in (("30b_i", "30A"), ("30b_ii", "30B"), ("30c", "30C"), ("35b_i", "35A"), ("35b_ii", "35B")):
            if old in out:
                out[new] = out.pop(old)
    elif form == "8889":
        out.update({f"1.{out.pop('1')}": "X"} if "1" in out else {}, **({"17a": "X"} if result["lines"].get("17a") else {}))
    elif form == "8839":
        out = _form8839(result, out)
    elif form == "1040sc" and {"29", "31"} <= set(out):
        home = money(out["29"]) - money(out["31"])
        if home:
            out["30"] = _cents(home)
        if money(out.get("27b", "0")):
            out["48"] = out["27b"]
    return out


def _form8839(result, out):
    for n, child in enumerate(result.get("children") or (), 1):
        for key, value in child.items():
            out[key[4:] + ("" if n == 1 else f".{n}")] = _cents(value)
    if "18" in out:
        out["18a"] = out.pop("18")
    if "carryforward_to_2027" in result:
        out["18b"] = _cents(result["carryforward_to_2027"])
    ratio = Decimal(out.pop("9", "0"))
    if money(out.get("8", "0")):
        out["8.yes"] = "X"
        out["9.whole"], out["9.decimals"] = f"{ratio:.3f}".split(".")
    elif "8" in out:                           # "No" skips lines 8 and 9
        del out["8"]
        out["8.no"] = "X"
    return out


def _schedule_e(result, total):
    """Copies of Schedule E: three properties each, totals on the first; Form 4835 enters on line 40."""
    trace, copies = result["trace"], []
    part1, farm = trace.get("schedule_e"), trace.get("form4835")
    if part1 is not None and "line26" not in part1:
        return None                            # the K-1 activity review figured it; its pages are not built
    if part1 is not None:
        totals = {k[4:]: v for k, v in part1.items() if k.startswith("line") and v is not None}
        owned = part1.get("properties") or []
        totals["23e"] = _cents(sum((money(p["line20"]) for p in owned), ZERO))
        for start in range(0, max(len(owned), 1), 3):
            page = dict(totals) if start == 0 else {}
            for column, row in zip(("", ".B", ".C"), owned[start:start + 3]):
                page.update({f"{line}{column}": row[f"line{line}"] for line in ("20", "21", "22")
                             if row.get(f"line{line}") is not None})
            copies.append(page)
    if farm is not None:
        copies = copies or [{}]
        line40, line26 = money(str(farm["line32"])), money(copies[0].get("26", "0"))
        if line26 + line40 != money(total):
            refuse("1040se", "lines 26 and 40 do not add to Schedule 1 line 5.")
        copies[0].update({"40": _cents(line40), "41": _cents(total)})
    return [{k: _cents(v) for k, v in page.items()} for page in copies] or None


def place(form, key):
    """(page, box key) for an entry key; refuses a key with no box, or with one on two pages."""
    page, found, line = key.partition(":")
    keys = maps.mapped_lines(form, 2026)
    if found and key in keys:
        return int(page[1:]), line
    places = [k for k in keys if k.partition(":")[2] == key]
    if len(places) != 1:
        refuse(form, f"{key!r} is not a box on the form." if not places else f"{key!r} is on more than one page; write it "
               "with its page, for example p1:" + key + ".")
    return int(places[0].partition(":")[0][1:]), key


def _computed(form, lines):
    """({(page, key): text}, [computed lines that have no box])."""
    values, unprinted = {}, []
    for key, text in lines.items():
        try:
            values[place(form, key)] = text
        except PrintSetError:
            unprinted.append(key)
    return values, sorted(unprinted)


def join(form, values, given):
    """``values`` plus entries; refuses an unknown box, text that is not text, and a changed computed amount."""
    values = dict(values)
    for key, text in given.items():
        where = place(form, str(key))
        if type(text) is bool:
            text = "X" if text else ""
        if type(text) is not str:
            refuse(form, f"the entry for {key} must be text.")
        if where in values and values[where] != text:
            refuse(form, f"line {key} is computed as {values[where]}; an entry can't replace it.")
        values[where] = text
    return values


def copy_entries(form, given, n):
    """The entries for copy ``n`` (from 0) of a form, or an empty mapping."""
    one = given[n] if n < len(given) else {}
    if type(one) is not dict:
        refuse(form, "entries must be a mapping of box keys to text.")
    return one


def _check_sums(form, values):
    plain = {key: text for (_, key), text in values.items() if text}
    for total, parts in SUMS.get(form, ()):
        used = {k: s for k, s in parts.items() if k in plain}
        if total not in plain or used.keys() <= _ALONE.get(form, set()):
            continue
        try:
            found = sum((money(plain[k]) * s for k, s in used.items()), ZERO)
        except ValueError as exc:
            refuse(form, f"line {total} detail: {exc}")
        if found != money(plain[total]):
            refuse(form, f"the detail for line {total} adds to {found:.2f}, but line {total} is {plain[total]}.")


def _open(form, values, copies, number):
    have = {key for (_, key), text in values.items() if text}
    label = title(form) + (f" copy {number}" if copies > 1 else "")
    amounts = {"1040sb": {"payers of interest (line 1)": "2", "payers of dividends (line 5)": "6"},
               "1040sc": {"expense detail (lines 8 to 27b)": "28"}, "1040sf": {"expense detail (lines 10 to 32f)": "33"},
               "8995": dict.fromkeys(NEEDED["8995"], "2")}
    out = []
    for what, keys in NEEDED.get(form, {}).items():
        total = amounts.get(form, {}).get(what)
        if total and not money(next((t for (_, k), t in values.items() if k == total and t), "0")):
            continue
        if form == "1040se" and not have & {"20", "26"}:
            continue                           # only line 40 and 41 are used
        if not have & (set(keys) - _ALONE.get(form, set())):
            out.append(f"{label}: {what} is blank.")
    return out


def attachments(result, entries=None):
    """(parts, open_items, entries not used): parts are (form, {(page, key): text}, [computed lines with no box]) in sequence order."""
    trace, entries = result["trace"], dict(entries or {})
    made = {}
    for key, form in SOURCES.items():
        if key not in trace or form == "1040se":
            continue
        copies = [lines for lines in (form_lines(form, row) for row in rows(trace[key])) if lines]
        if copies:
            made[form] = copies
    schedule_e = _schedule_e(result, result["schedule1"].get("5", "0"))
    if schedule_e:
        made["1040se"] = schedule_e
    parts, open_items = [], []
    for form in sorted(made, key=SEQUENCE.get):
        given = rows(entries.pop(form, {}))
        if len(given) > len(made[form]):
            refuse(form, f"entries are given for {len(given)} copies, but the return has {len(made[form])}.")
        for n, lines in enumerate(made[form]):
            values, unprinted = _computed(form, lines)
            values = join(form, values, {k: v for k, v in copy_entries(form, given, n).items()
                                         if k not in ("w_name", "w_ssn")})
            _check_sums(form, values)
            open_items += _open(form, values, len(made[form]), n + 1)
            open_items += [f"{title(form)}: computed line {k} has no box on the printed form." for k in unprinted]
            parts.append((form, values, unprinted))
    return parts, open_items, entries


assert set(SOURCES.values()) <= {*CALCULATOR_FORMS, "8995"}
