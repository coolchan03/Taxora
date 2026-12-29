"""One data-driven entry screen model for the state workpapers (tax year 2025).

FORMS lists each state's entry point. The fields of a screen are that function's keyword parameters, so the screen cannot
drift from the calculation. Nothing is computed here: the text typed is converted and passed to the state module, which
validates it and refuses what it does not support. A parameter that takes a table or list has one named box per amount
(taxora/entry_state_tables.py); its boxes are stored as "parameter.box" or "parameter.row.box". Every call goes through
release_scope.require_state_package, so the screens are inactive unless TAXORA_STATES is switched on.
"""
import importlib
import inspect
import json
import re
from dataclasses import dataclass
from decimal import Decimal

from pathlib import Path

from taxora import entry_state_rows_a, entry_state_rows_b, entry_state_rows_c, entry_state_tables
from taxora.diagnostics import refuse
from taxora.entry_state_tables import caption
from taxora.release_scope import require_state_package

def _extra_rows():
    """Import entry rows added by parallel workers (taxora/entry_state_rows_extra_*.py)."""
    import importlib
    rows, unverified = [], set()
    for path in sorted(Path(__file__).resolve().parent.glob("entry_state_rows_extra_*.py")):
        module = importlib.import_module("taxora." + path.stem)
        rows.extend(getattr(module, "ROWS", ()))
        unverified.update(getattr(module, "UNVERIFIED", ()))
    return tuple(rows), unverified


_EXTRA_ROWS, _EXTRA_UNVERIFIED = _extra_rows()

# (state code, printed form name, module, function)
_ROWS = (
    ("AL", "Form 40", "al_form40", "form40"), ("AL", "Form 20C", "al_business", "compute_al20c"),
    ("AR", "AR1000F", "ar_return", "compute_ar1000f"), ("AZ", "Form 140", "az_140", "compute_az140"),
    ("CA", "Form 540", "ca_540", "compute_540"), ("CO", "DR 0104", "co_0104", "compute_dr0104"),
    ("CT", "CT-1040", "ct_1040", "compute_ct1040"), ("DC", "D-40", "dc_d40", "compute_d40"),
    ("DE", "PIT-RES", "de_pitres", "compute_pitres"), ("FL", "F-1120", "fl_f1120", "compute_f1120"),
    ("GA", "Form 600", "ga_form600", "compute_600"), ("HI", "N-11", "hi_n11", "compute_n11"),
    ("IA", "IA 1040", "ia_1040", "compute_ia1040"), ("ID", "Form 40", "id_40", "compute_id40"),
    ("IL", "IL-1040", "il_il1040", "compute_il1040"), ("IN", "IT-40", "in_it40", "compute_it40"),
    ("KS", "K-40", "ks_k40", "compute_k40"), ("KY", "Form 740", "ky_740", "compute_ky740"),
    ("MA", "Form 1", "ma_form1", "compute_ma1"), ("MD", "Form 502", "md_502", "compute_502"),
    ("ME", "Form 1040ME", "me_1040me", "compute_1040me"), ("MI", "MI-1040", "mi_1040", "compute_mi1040"),
    ("MN", "Form M1", "mn_m1", "compute_m1"), ("MO", "MO-1040", "mo_1040", "compute_mo1040"),
    ("MS", "Form 80-105", "ms_form80_105", "compute_80_105"), ("MS", "Form 83-105", "ms_entity_returns", "compute_corporation"),
    ("MS", "Form 84-105", "ms_entity_returns", "compute_pass_through"), ("MT", "Form 2", "mt_form2", "compute_mt2"),
    ("NC", "D-400", "nc_d400", "compute_d400"), ("ND", "ND-1", "nd_nd1", "compute_nd1"),
    ("NE", "Form 1040N", "ne_1040n", "compute_1040n"), ("NJ", "NJ-1040", "nj_nj1040", "compute_nj1040"),
    ("NM", "PIT-1", "nm_pit1", "compute_pit1"), ("NY", "IT-201", "ny_it201", "compute_it201"),
    ("OH", "IT 1040", "oh_it1040", "compute_it1040"), ("OK", "Form 511 tax", "ok_form511", "compute_511_tax"),
    ("OR", "Form OR-40", "or_form40", "compute_or40"), ("PA", "PA-40", "pa_pa40", "compute_pa40"),
    ("RI", "RI-1040", "ri_1040", "compute_ri1040"), ("SC", "SC1040", "sc_sc1040", "compute_sc1040"),
    ("TN", "FAE170", "tn_fae170", "compute_fae170"), ("TX", "Franchise tax", "tx_franchise", "compute_tx_franchise_tax"),
    ("UT", "TC-40", "ut_tc40", "compute_tc40"), ("VA", "Form 760", "va_form760", "compute_760"),
    ("VT", "IN-111", "vt_in111", "compute_in111"), ("WI", "Form 1", "wi_form1", "compute_form1"),
    ("WV", "IT-140", "wv_it140", "compute_it140"),
) + entry_state_rows_a.ROWS + entry_state_rows_b.ROWS + entry_state_rows_c.ROWS + _EXTRA_ROWS
# Built from non-official copies (official site answered HTTP 403). See KNOWN_ISSUES.md and the module docstrings.
UNVERIFIED = frozenset({"MI"})
UNVERIFIED_FORMS = (entry_state_rows_a.UNVERIFIED | entry_state_rows_b.UNVERIFIED | entry_state_rows_c.UNVERIFIED
                    | frozenset(_EXTRA_UNVERIFIED))  # form keys
UNVERIFIED_LABEL = ("UNVERIFIED: built without a pinned official copy of the form (official access refused or form not pinned). "
                    "Check every figure against the official form and instructions.")
# Numeric filing statuses the module checks without naming them in STATUSES.
NUMERIC_STATUSES = {"VA": (1, 2, 3), "WV": (1, 2, 3, 4, 5)}
# These modules take money as Decimal, not text.
DECIMAL_STATES = frozenset({"MS", "TX"})
# Head counts the module wants as int even though the parameter has no int default.
_COUNT = re.compile(r"(^|_)exemptions$|_count$|_boxes$|(^|_)dependents$|(^|_)county$")
PARTIAL_LABEL = ("Partial 2025 resident or entity workpaper. No second person has reviewed the line rules. "
                 "Not a filing-ready return.")


@dataclass(frozen=True)
class StateField:
    name: str
    caption: str
    kind: str            # "text", "bool", "choice" or "table"
    required: bool
    choices: tuple = ()
    default: str = ""
    table: object = None  # the entry_state_tables.Table of a "table" field


@dataclass(frozen=True)
class StateForm:
    key: str
    code: str
    title: str
    module: str
    function: str

    @property
    def label(self):
        return UNVERIFIED_LABEL if self.code in UNVERIFIED or self.key in UNVERIFIED_FORMS else PARTIAL_LABEL


FORMS = {f"{code} {name}": StateForm(f"{code} {name}", code, name, "taxora.state_" + module, function)
         for code, name, module, function in _ROWS}


def _form(key):
    if key not in FORMS:
        raise refuse("State returns", "Form", f"No state entry screen {key!r}.",
                     "Choose one of the state forms listed on the State returns page.")
    return FORMS[key]


def _function(form):
    module = importlib.import_module(form.module)
    return module, getattr(module, form.function)


def _statuses(form, module):
    return NUMERIC_STATUSES.get(form.code) or tuple(getattr(module, "STATUSES", ()))


def fields(key):
    """Entry fields for one state form, in the function's parameter order. Refused while states are off."""
    form = _form(key)
    require_state_package(form.code)
    module, function = _function(form)
    tables = entry_state_tables.tables(module)
    captions, picks = getattr(module, "ENTRY_CAPTIONS", {}), getattr(module, "ENTRY_CHOICES", {})
    out = []
    for p in inspect.signature(function).parameters.values():
        if p.name in ("pins", "allow_unverified_credits"):
            continue
        required = p.default is inspect.Parameter.empty
        statuses = _statuses(form, module) if p.name in ("filing_status", "status") else ()
        choices = statuses or picks.get(p.name, ())
        label = captions.get(p.name) or caption(p.name)
        if p.name in tables:
            out.append(StateField(p.name, label, "table", required, table=tables[p.name]))
        elif isinstance(p.default, bool) or p.name == "reviewed":
            out.append(StateField(p.name, "I reviewed these entries" if p.name == "reviewed" else label, "bool",
                                  False, default="1" if p.default is True else ""))
        elif choices:
            default = "" if required or p.default is None else str(p.default)
            out.append(StateField(p.name, label, "choice", required, tuple(str(s) for s in choices), default))
        else:
            default = "" if required or p.default is None else str(p.default)
            out.append(StateField(p.name, label, "text", required, default=default))
    return tuple(out)


def _check_names(key, names, specs):
    for name in sorted(names):
        head = specs.get(name.split(".", 1)[0])
        if name not in specs and not (head is not None and head.kind == "table"
                                      and entry_state_tables.owns(head.table, head.name, name)):
            raise refuse(str(key), str(name), f"{key} has no field {name!r}.",
                         "Use a box name shown on this state form.")


def _text(value):
    # The UI uses "" for an unchecked box. A numeric zero is a real amount.
    if value is None or value is False:
        return ""
    if value is True:
        return "1"
    if type(value) not in (str, int, Decimal):
        raise refuse("State entry", "Value", "Expected exact money or text.", "Use text, integers or Decimal.")
    return str(value).strip()


def _normalized(key, values, specs):
    if not isinstance(values, dict) or any(type(name) is not str or not name.strip() for name in values):
        raise refuse("State entry", "Fields", "Invalid field names.", "Use saved state field names.")
    _check_names(key, values, specs)
    normalized = {}
    for name, raw in values.items():
        head = specs[name.split(".", 1)[0]]
        box = head if head.name == name else entry_state_tables.lookup(head.table, head.name, name)
        if type(raw) is bool and box.kind != "bool":
            raise refuse(str(key), name, "Boolean in a non-checkbox field.", "Use an exact amount or text.")
        text = _text(raw)
        if box.kind == "bool" and text not in ("", "0", "1"):
            raise refuse(str(key), name, "Invalid checkbox.", "Use 1 or 0.")
        if isinstance(raw, Decimal) and not raw.is_finite():
            raise refuse(str(key), name, "Invalid amount.", "Use a finite decimal.")
        normalized[name] = text
    for name, spec in specs.items():
        if spec.kind == "table" and normalized.get(name) and any(
                k.startswith(name + ".") and v for k, v in normalized.items()):
            raise refuse(str(key), spec.caption, "Both a table and its individual boxes were supplied.",
                         "Keep one representation and reconcile the amounts.")
    return normalized


def entered(key, values):
    """The boxes worth saving: known names that differ from the default. This is what the client file keeps."""
    specs = {f.name: f for f in fields(key)}
    values = _normalized(key, values, specs)
    out = {}
    for name, text in values.items():
        head = specs[name.split(".", 1)[0]]
        box = head if name == head.name else entry_state_tables.lookup(head.table, head.name, name)
        if text != box.default:
            out[name] = text
    return out


def _pairs(text):
    """"a=1, b=2" (or one pair per line) -> {"a": "1", "b": "2"}."""
    out = {}
    for part in re.split(r"[\n;,]+", text):
        if not part.strip():
            continue
        name, sep, value = part.partition("=")
        if not sep or not name.strip() or not value.strip():
            raise refuse("State entry", "Value", f"{part.strip()!r} is not a name=value pair.",
                         "Type each value as name=value, for example line1=100.00.")
        if name.strip() in out:
            raise refuse("State entry", "Value", "Duplicate line name.", "Enter each line only once.")
        out[name.strip()] = value.strip()
    return out


def _unique_fields(pairs):
    result = {}
    for name, value in pairs:
        if name in result:
            raise refuse("State entry", "Value", "Duplicate field name in the table.", "Enter each field only once.")
        result[name] = value
    return result


def _invalid_number(token):
    raise refuse("State entry", "Value", "Amounts must be finite numbers.", "Type a finite decimal amount.")


def _convert(name, text, parameter, code):
    if text[:1] in "[{":
        try:
            return json.loads(text, parse_float=Decimal, object_pairs_hook=_unique_fields, parse_constant=_invalid_number)
        except ValueError:
            raise refuse("State entry", caption(name), f"{caption(name)}: the list or table is not valid JSON.",
                         "Type the list or table as valid JSON, or clear the box.") from None
    if "=" in text:
        return _pairs(text)
    default = parameter.default
    counted = not isinstance(default, str) and _COUNT.search(name) and text.isdigit()
    if counted or (isinstance(default, int) and not isinstance(default, bool)):
        if not re.fullmatch(r"\d+", text):
            raise refuse("State entry", caption(name), f"{caption(name)}: enter a whole number.",
                         "Type a whole number such as 1.")
        return int(text)
    if code in DECIMAL_STATES and re.fullmatch(r"-?\d+(\.\d+)?", text):
        return Decimal(text)
    return text


def compute(key, values):
    """Run the state's own function on the screen text. `values` is {parameter name: text}; blanks use its default."""
    form = _form(key)
    require_state_package(form.code)
    module, function = _function(form)
    parameters = inspect.signature(function).parameters
    specs = {f.name: f for f in fields(key)}
    values = _normalized(key, values, specs)
    kwargs = {}
    for name, spec in specs.items():
        text = values.get(name, "").strip()
        if spec.kind == "table" and not text:
            table = entry_state_tables.build(spec.table, name, values, f"{spec.caption}: ",
                                             lambda t, n=name: _convert(n, t, parameters[n], form.code))
            if table is not None:
                kwargs[name] = table
            elif spec.required:
                raise refuse(str(key), spec.caption, f"{spec.caption} is required.",
                             "Type a value in this box.")
        elif spec.kind == "bool":
            flag = values.get(name, spec.default)
            if flag not in ("", "0", "1"):
                raise refuse(str(key), spec.caption, "Invalid check box.", "Use checked or unchecked.")
            kwargs[name] = flag == "1"
        elif not text:
            if spec.required:
                raise refuse(str(key), spec.caption, f"{spec.caption} is required.",
                             "Type a value in this box.")
        elif spec.kind == "choice":
            allowed = _statuses(form, module) if name in ("filing_status", "status") else ()
            match = [s for s in allowed or spec.choices if str(s) == text]
            if not match:
                raise refuse(str(key), spec.caption,
                             f"{spec.caption}: choose one of {', '.join(spec.choices)}.",
                             "Choose one of the listed values.")
            kwargs[name] = match[0]
        else:
            kwargs[name] = _convert(name, text, parameters[name], form.code)
    try:
        return function(**kwargs)
    except (TypeError, KeyError, AttributeError, ArithmeticError) as exc:
        raise refuse(str(key), "Entries",
                     f"{key} could not read those entries ({type(exc).__name__}: {exc}).",
                     "Check each value on this form and try again.") from None


def result_rows(result, prefix=""):
    """Flatten a state result into (label, value text) rows for display."""
    rows = []
    if isinstance(result, dict):
        for name, value in result.items():
            rows += result_rows(value, f"{prefix}{name}" if not prefix else f"{prefix} / {name}")
    elif isinstance(result, (list, tuple)):
        for index, value in enumerate(result, start=1):
            rows += result_rows(value, f"{prefix} {index}".strip())
    elif hasattr(result, "__dataclass_fields__"):
        for name in result.__dataclass_fields__:
            rows += result_rows(getattr(result, name), name if not prefix else f"{prefix} / {name}")
    elif result is not None:
        label = f"Line {prefix}" if re.fullmatch(r"\d+[A-Za-z]?", prefix) else prefix
        rows.append((label, str(result)))
    return rows


def review_saved(saved, year):
    """Compute each state workpaper independently. Never promote a draft to filing-ready."""
    from taxora.diagnostics import DiagnosticError, make
    if type(saved) is not dict:
        raise refuse("State returns", "Draft", "Invalid state return container.", "Restore a valid client backup.")
    rows = {}
    for key, values in saved.items():
        record = {"tax_year": year, "form": key, "result": None, "diagnostics": [],
                  "status": "blocked", "can_finalize": False, "can_file": False, "can_efile": False}
        rows[key] = record
        try:
            if year == 2024:
                form = FORMS.get(key)
                if form is not None and form.code == "PA":
                    raise refuse("State returns", "Year",
                                 "The 2024 Pennsylvania PA-40 and Schedule SP workpaper is partial only and is "
                                 "not connected to the 2024 entry screen: no 2024 entry forms, printing or filing "
                                 "are built.",
                                 "Use taxora.state_pa_2024.compute_pa40 with reviewed inputs, or use the 2025 "
                                 "state forms.")
                raise refuse("State returns", "Year",
                             "No 2024 state package is built: no official 2024 state form or instructions "
                             "are pinned, and the 2025 state workpapers are not reused for 2024.",
                             "Use the 2025 state forms, or wait until the official 2024 state sources "
                             "are pinned and the 2024 package is built.")
            if year == 2026:
                raise refuse("State returns", "Year",
                             "No 2026 state package is built: no official 2026 state form or instructions "
                             "are pinned, and the 2025 state workpapers are not reused for 2026.",
                             "Use the 2025 state forms, or wait until the official 2026 state sources "
                             "are pinned and the 2026 package is built.")
            if year != 2025:
                raise refuse("State returns", "Year", "The registered state forms are for 2025.",
                             "Keep other years separate.")
            form = _form(key)
            result = compute(key, values)
            if result is None:
                raise refuse(key, "Calculation", "No calculation result.", "Review the form and inputs.")
            record.update(result=result, status="unverified" if form.label == UNVERIFIED_LABEL else "review")
            record["diagnostics"].append(make("warning", key, "Review", form.label,
                                               "Reconcile to the official form before relying on these amounts."))
        except DiagnosticError as exc:
            d = exc.diagnostic
            record["diagnostics"].append(make("blocker", str(key) or "State returns", d.line, d.message, d.fix))
        except (ValueError, TypeError, KeyError, ArithmeticError, IndexError, AttributeError, ImportError, OSError) as exc:
            record["diagnostics"].append(make("blocker", str(key) or "State returns", "Calculation",
                                              str(exc).strip() or type(exc).__name__,
                                              "Open this state form and verify the required inputs and source package."))
    return rows
