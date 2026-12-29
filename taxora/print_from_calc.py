"""Turn a calculation module's result into entry-screen values for the matching official form (2025).

entry_values(form, result) reads the result's line keys ("line6a", "6a", "l6a", a column line such as "1.A" or "1a.d", or the entries of a nested "lines" dictionary), finds the printed
line on a visually checked page of the form's field map, and returns ({screen field name: text}, unmapped) where unmapped lists every
result key that did not become a printed value (flags, memo amounts, lines with no mapped box) so nothing disappears silently. The caller
applies the values to a screen (Workspace.apply_calculation), where the preparer can review or change them before printing.
Money values (Decimal, int, or decimal strings) print with two decimals; a value with more decimals is refused unless the line is a ratio
or percentage line registered in form_screens.RATIO_LINES (printed as given). Booleans and None are never printed.
Refused (ValueError): a form with no visually checked map; a line that is mapped on more than one checked page (pass page=); a money
value with more than two decimals on a line not registered as a ratio; a non-numeric value on a money line.
Not built: composite boxes printed in two widgets (a decimal split across boxes) and per-student or per-property tables; those stay manual.
"""
import re
from decimal import Decimal, InvalidOperation

from taxora import form_screens
from .diagnostics import refuse

_LINE_KEY = re.compile(r"^(?:line_?|l_?)?(\d{1,2}[a-z]{0,2}(?:\.[A-Za-z0-9]+)?)$")   # "line6a", "l6a", "6a", "1.A", "1a.d"
_LINE_ID = re.compile(r"^(\d{1,2}[a-z]{0,2}(?:\.[A-Za-z0-9]+)?)$")
_CHECK_ID = re.compile(r"^cb\d{1,3}$")


def _lines_of(result):
    """{line id: raw value} from a flat result, plus the keys that are not line keys."""
    lines, other = {}, []
    for key, value in result.items():
        if key == "lines" and isinstance(value, dict):
            for k, v in value.items():
                m = _LINE_KEY.match(str(k)) or _LINE_ID.fullmatch(str(k))
                if m:
                    lines[m.group(1)] = v
                elif _CHECK_ID.fullmatch(str(k)):
                    lines[str(k)] = v
                else:
                    other.append(f"lines.{k}")
            continue
        m = _LINE_KEY.match(str(key))
        if m:
            lines[m.group(1)] = value
        elif _CHECK_ID.fullmatch(str(key)):
            lines[str(key)] = value
        else:
            other.append(str(key))
    return lines, other


def _page_of(form, line, page):
    data = form_screens._map(form)
    checked = (data.get("review") or {}).get("pages", [])
    found = [p for p in checked if f"p{p}:{line}" in data["mapped"]]
    if page is not None:
        return page if page in found else None
    if len(found) > 1:
        raise refuse('Print From Calc', 'n/a', f"Line {line} of {form_screens.TITLES.get(form, form)} is mapped on pages {found}; say which page.", f"Line {line} of {form_screens.TITLES.get(form, form)} is mapped on pages {found}; say which page.")
    return found[0] if found else None


def _money(name, value, ratio):
    try:
        number = value if isinstance(value, Decimal) else Decimal(str(value))
    except InvalidOperation:
        raise refuse('Print From Calc', 'n/a', f"{name}: {value!r} is not a number.", f"{name}: {value!r} is not a number.") from None
    if not number.is_finite():
        raise refuse('Print From Calc', 'n/a', f"{name}: {value!r} is not a number.", f"{name}: {value!r} is not a number.")
    if ratio:
        return format(number.normalize() if number == number.to_integral() else number, "f")
    if number.as_tuple().exponent < -2:
        raise refuse('Print From Calc', 'n/a', f"{name}: {value!r} has more than two decimals; register the line as a ratio or enter it by hand.", f"{name}: {value!r} has more than two decimals; register the line as a ratio or enter it by hand.")
    return f"{number:.2f}"


def entry_values(form, result, *, page=None, nested=None):
    """({field name: text}, unmapped keys) for the form's entry screen.

    nested={"schedule_j": 3} prints the dictionary under that result key on page 3 of the same form (chain results carry a schedule
    inside the return); such keys are not reported as unmapped.
    """
    if form not in form_screens.available_forms():
        raise refuse('Print From Calc', 'n/a', f"{form} has no visually checked field map.", f"{form} has no visually checked field map.")
    nested = nested or {}
    lines, unmapped = _lines_of({k: v for k, v in result.items() if k not in nested})
    out = {}
    for key, where in nested.items():
        if isinstance(result.get(key), dict):
            sub, sub_unmapped = entry_values(form, result[key], page=where)
            out.update(sub)
            unmapped += [f"{key}.{u}" for u in sub_unmapped]
    for line, value in sorted(lines.items()):
        if value is None or isinstance(value, bool):
            unmapped.append(f"line{line}")
            continue
        where = _page_of(form, line, page)
        if where is None:
            unmapped.append(f"line{line}")
            continue
        name = form_screens.field_name(form, where, line)
        if form_screens.is_check_line(form, line):
            if value not in ("X", ""):
                raise refuse('Print From Calc', 'n/a', f"{name}: check boxes take X or an empty string.",
                             f"Use X to check {name} or an empty string to clear it.")
            out[name] = value
        elif form_screens.is_text_line(form, line) and not form_screens.is_ratio_line(form, line):
            out[name] = str(value)
        else:
            out[name] = _money(name, value, form_screens.is_ratio_line(form, line))
    return out, unmapped


def form1045_lines(result):
    """Flatten a Form 1045 result to print keys: claim lines, year-column lines and line 33."""
    out = {line: value for line, value in result["claim"].items()}
    for index, column in enumerate(result["columns"], start=1):
        for line, value in column["before"].items():
            if line == "32" or line.isdigit() and 10 <= int(line) <= 30 and line != "28":
                out[f"{line}.y{index}b"] = value
        for line, value in column["after"].items():
            if line == "31" or line.isdigit() and 10 <= int(line) <= 30 and line != "28":
                out[f"{line}.y{index}a"] = value
    out["33"] = result["line33"]
    return out


def form1139_lines(result):
    """Flatten a Form 1139 result to print keys: claim lines, year-column lines and line 29."""
    out = {line: value for line, value in result["claim"].items()}
    for index, column in enumerate(result["columns"], start=1):
        for line, value in column["before"].items():
            if line == "28" or line.isdigit() and 11 <= int(line) <= 26:
                out[f"{line}.y{index}b"] = value
        for line, value in column["after"].items():
            if line == "27" or line.isdigit() and 11 <= int(line) <= 26:
                out[f"{line}.y{index}a"] = value
    out["29"] = result["line29"]
    return out
