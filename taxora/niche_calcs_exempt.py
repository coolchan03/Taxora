"""Calculate adapters for exempt-organization and split-interest 2025 forms.

The adapters connect the entry screens to the existing reviewed calculation engines.
They do not add tax rules: every amount, rate and threshold comes from the engine it
calls. Screen fields that are simple and unambiguous are read from ``entries``;
lists, prior-year figures and nested inputs are passed as structured ``answers``.

Each adapter returns ``{"lines": {...}, "result": ...}``. ``lines`` holds only screen
line ids that are printed on exactly one page of the checked field map, so
``taxora.print_from_calc.entry_values`` can apply them without guessing a page. The
full engine result stays under ``result``. A blank call never calculates a form: the
adapter refuses (ValueError) until the minimum inputs are present.
"""
from __future__ import annotations

import json

from .diagnostics import refuse


def _json(value, form, name):
    if isinstance(value, str):
        text = value.strip()
        if not text:
            raise refuse(form, "Calculate", f"{form}: {name} is blank.",
                         f"Give {name} as JSON.")
        try:
            value = json.loads(text)
        except (ValueError, TypeError):
            raise refuse(form, "Calculate", f"{form}: {name} is not valid JSON.",
                         f"Give {name} as JSON.") from None
    return value


def _mapping(value, form, name):
    value = _json(value, form, name)
    if not isinstance(value, dict):
        raise refuse(form, "Calculate", f"{form}: {name} must be a mapping of answers.",
                     f"Give {name} as a JSON object.")
    return value


def _list(value, form, name):
    value = _json(value, form, name)
    if not isinstance(value, list):
        raise refuse(form, "Calculate", f"{form}: {name} must be a list.",
                     f"Give {name} as a JSON array.")
    return value


def _yesno(value, form, name):
    if value is True or value is False:
        return value
    if isinstance(value, str):
        low = value.strip().lower()
        if low in ("yes", "true", "1"):
            return True
        if low in ("no", "false", "0"):
            return False
    raise refuse(form, "Calculate", f"{form}: {name} must be Yes or No.",
                 f"Answer {name} Yes or No.")


def _given(data, *keys):
    return [k for k in keys if k in data and data[k] not in ("", None)]


def _nonempty(value, form, name):
    data = _mapping(value, form, name)
    if not data:
        raise refuse(form, "Calculate", f"{form}: {name} has no entries.",
                     f"Enter the {name} answers before calculating.")
    return data


def _call(form, fn, data, *, extra=None, required=()):
    args = dict(_mapping(data, form, "answers"))
    if extra:
        args.update(extra)
    missing = [k for k in required if k not in args]
    if missing:
        raise refuse(form, "Calculate", f"{form}: missing input(s) {', '.join(missing)}.",
                     f"Give {', '.join(missing)} in the calculation answers.")
    try:
        return fn(**args)
    except TypeError as exc:
        raise refuse(form, "Calculate", f"{form}: incomplete or invalid inputs ({exc}).",
                     "Check the answer names and values.") from None
    except KeyError as exc:
        raise refuse(form, "Calculate", f"{form}: an input key is missing ({exc}).",
                     "Check the answer names and values.") from None
    except ArithmeticError as exc:
        raise refuse(form, "Calculate", f"{form}: an amount or percentage is invalid ({exc}).",
                     "Check the answer values.") from None


def _pack(result, lines=None):
    return {"lines": dict(lines or {}), "result": result}


def _blank(entries, answers, form):
    if not isinstance(entries, dict) or not isinstance(answers, dict):
        raise refuse(form, "Calculate", f"{form}: entries and answers must be mappings.",
                     "Open the form screen and enter the values before calculating.")
    if not entries and not answers:
        raise refuse(form, "Calculate", f"{form}: no entries or answers were given.",
                     f"Enter the {form} inputs or answers, then calculate again.")


# ---------------------------------------------------------------------------
# Form 990 and its schedules


_990_KEYS = ("revenue", "expenses", "beginning", "end", "net_assets_style", "all_columns",
             "part11_entries", "ubti_990t", "prior_year")


def form990_adapter(entries, answers):
    """Form 990 core: Parts VIII, IX, X, XI and I.

    answers: revenue, expenses, beginning, end, net_assets_style ("fasb" or "other"),
    all_columns (bool for 501(c)(3)/(c)(4)), and optional part11_entries, ubti_990t,
    prior_year.  These match taxora.form990.form990.
    """
    _blank(entries, answers, "Form 990")
    data = _mapping(answers, "Form 990", "answers")
    clean = dict(data)
    for key in ("revenue", "expenses", "beginning", "end"):
        if key not in data:
            raise refuse("Form 990", "Calculate", f"Form 990: answers['{key}'] is required.",
                         f"Enter the {key} lines by Part and column.")
        clean[key] = _mapping(data[key], "Form 990", key)
    if clean.get("net_assets_style") not in ("fasb", "other"):
        raise refuse("Form 990", "Calculate", "Form 990: net_assets_style must be 'fasb' or 'other'.",
                     "Say whether the organization follows FASB ASC 958.")
    clean["all_columns"] = _yesno(clean.get("all_columns"), "Form 990", "all_columns")
    for key in ("part11_entries", "ubti_990t", "prior_year"):
        if clean.get(key) in ("", None):
            clean.pop(key, None)
    from .form990 import form990
    kwargs = {k: clean[k] for k in _990_KEYS if k in clean}
    result = _call("Form 990", form990, kwargs)
    lines = {"7a": result["part1"]["7a"], "10": result["part11"]["10"]}
    return _pack(result, lines)



def form990ez_adapter(entries, answers):
    """Form 990-EZ whole-return core: Part I, Part II and Part III line 32.

    answers: part1 (Part I input object), beginning and end (Part II lines
    22, 23, 24 and 26), and optional program_expenses (Part III lines 28a,
    29a, 30a, 31a). A blank call refuses: at least part1, beginning and end
    are required.
    """
    data = _mapping(answers, "Form 990-EZ", "answers")
    required = [k for k in ("part1", "beginning", "end") if _given(data, k)]
    if not required:
        raise refuse("Form 990-EZ", "Calculate", "Form 990-EZ Part I, beginning and end inputs are blank.",
                     "Enter the Part I and Part II inputs as answers.")
    if len(required) != 3:
        missing = [k for k in ("part1", "beginning", "end") if k not in required]
        raise refuse("Form 990-EZ", "Calculate", f"Form 990-EZ needs part1, beginning and end; missing {missing}.",
                     "Enter all three Part I and Part II input objects.")
    from .form990ez_return import form990ez

    part1 = _nonempty(data["part1"], "Form 990-EZ", "part1")
    beginning = _nonempty(data["beginning"], "Form 990-EZ", "beginning")
    end = _nonempty(data["end"], "Form 990-EZ", "end")
    missing_lines = [str(k) for k in ("1", "2", "3", "4", "5a", "5b", "6a", "6b", "6c", "7a", "7b", "8",
                                      "10", "11", "12", "13", "14", "15", "16", "20") if str(k) not in
                     {str(x) for x in part1}]
    if missing_lines:
        raise refuse("Form 990-EZ", "Calculate", "Form 990-EZ Part I is incomplete.",
                     "Enter Part I lines 1-8, 10-16 and 20 (enter 0 if none).")
    missing_begin = [k for k in ("22", "23", "24", "26") if str(k) not in {str(x) for x in beginning}]
    missing_end = [k for k in ("22", "23", "24", "26") if str(k) not in {str(x) for x in end}]
    if missing_begin or missing_end:
        raise refuse("Form 990-EZ", "Calculate", "Form 990-EZ Part II needs lines 22, 23, 24 and 26 for both columns.",
                     "Enter lines 22, 23, 24 and 26 for beginning and end (enter 0 if none).")
    result = _call("Form 990-EZ", form990ez, {
        "part1_inputs": part1, "beginning": beginning, "end": end,
        "program_expenses": data.get("program_expenses") or {},
    })
    lines = {"L": result["L"]}
    lines.update(result["part1"])
    lines.update(result["part3"])
    return {"lines": lines, "result": result}

def form990ezb_adapter(entries, answers):
    """Schedule B (Form 990-EZ): contributors to list.

    answers: organization, contributions (list of {contributor, amount, noncash}),
    meets_third_support_test, and line_1h (total contributions) when the special rule applies.
    """
    _blank(entries, answers, "Schedule B (Form 990-EZ)")
    data = _mapping(answers, "Schedule B (Form 990-EZ)", "answers")
    if not data.get("organization"):
        raise refuse("Schedule B (Form 990-EZ)", "Calculate", "Organization type is required.",
                     "Enter the organization type from Schedule B.")
    contributions = _list(data.get("contributions"), "Schedule B (Form 990-EZ)", "contributions")
    if not contributions:
        raise refuse("Schedule B (Form 990-EZ)", "Calculate", "At least one contribution is required.",
                     "Enter the contributions as a list.")
    from .form990_schedule_b import contributors_to_list
    kwargs = {
        "organization": data["organization"], "filer": "990-EZ",
        "contributions": contributions,
        "meets_third_support_test": _yesno(data.get("meets_third_support_test", False),
                                           "Schedule B (Form 990-EZ)", "meets_third_support_test"),
        "line_1h": data.get("line_1h"), "reviewed": True,
    }
    result = _call("Schedule B (Form 990-EZ)", contributors_to_list, kwargs)
    return _pack(result)


def form990pf_adapter(entries, answers):
    """Form 990-PF: Parts V, IX, X and XI (one or more under answers).

    answers keys: part5, part9, part10, part11; each value is the argument mapping of the
    matching taxora.form990pf_core function.  reviewed is set true by the adapter.
    """
    _blank(entries, answers, "Form 990-PF")
    data = _mapping(answers, "Form 990-PF", "answers")
    from . import form990pf_core as core
    parts = {}
    for key, fn in (("part5", core.part5), ("part9", core.part9),
                    ("part10", core.part10), ("part11", core.part11)):
        if key in _given(data, key):
            part = dict(_nonempty(data[key], "Form 990-PF", key))
            if key == "part5":
                part.setdefault("part1_line12b", None)
            parts[key] = _call("Form 990-PF", fn, part, extra={"reviewed": True})
    if not parts:
        raise refuse("Form 990-PF", "Calculate", "Give at least one of part5, part9, part10 or part11.",
                     "Enter the Part V, IX, X or XI answers.")
    lines = {}
    if "part9" in parts:
        lines["1d"] = parts["part9"]["1d"]
    return _pack(parts, lines)


def form990sa_adapter(entries, answers):
    """Schedule A (Form 990) Parts II and III.

    answers keys: part2 and/or part3; each is the argument mapping of the matching
    taxora.form990_schedule_a function (entries, donors/payers and switches).
    """
    _blank(entries, answers, "Schedule A (Form 990)")
    data = _mapping(answers, "Schedule A (Form 990)", "answers")
    from .form990_schedule_a import part2, part3
    out, lines = {}, {}
    if _given(data, "part2"):
        p2 = _nonempty(data["part2"], "Schedule A (Form 990)", "part2")
        if not isinstance(p2.get("entries"), dict) or not p2["entries"]:
            raise refuse("Schedule A (Form 990)", "Calculate", "Part II needs a nonempty entries mapping.",
                         "Enter the Part II support schedule lines.")
        out["part2"] = _call("Schedule A (Form 990)", part2, p2)
        for key in ("12", "14"):
            if key in out["part2"] and out["part2"][key] is not None:
                lines[key] = out["part2"][key]
    if _given(data, "part3"):
        p3 = _nonempty(data["part3"], "Schedule A (Form 990)", "part3")
        if not isinstance(p3.get("entries"), dict) or not p3["entries"]:
            raise refuse("Schedule A (Form 990)", "Calculate", "Part III needs a nonempty entries mapping.",
                         "Enter the Part III support schedule lines.")
        out["part3"] = _call("Schedule A (Form 990)", part3, p3)
        for key in ("16", "17", "18"):
            if key in out["part3"] and out["part3"][key] is not None:
                lines[key] = out["part3"][key]
    if not out:
        raise refuse("Schedule A (Form 990)", "Calculate", "Give part2 and/or part3 answers.",
                     "Enter the support schedule for Part II or Part III.")
    return _pack(out, lines)


def form990sc_adapter(entries, answers):
    """Schedule C (Form 990) Part II-A lobbying limits and averaging.

    answers keys: limits (line1a, line1b, line1d, form4720_filed_4911) and/or averaging
    (years: {2022..2025: {2a,2c,2d,2f}}).
    """
    _blank(entries, answers, "Schedule C (Form 990)")
    data = _mapping(answers, "Schedule C (Form 990)", "answers")
    from .form990_schedule_c_part2a import part2a_averaging, part2a_limits
    out = {}
    if _given(data, "limits"):
        out["limits"] = _call("Schedule C (Form 990)", part2a_limits,
                              _nonempty(data["limits"], "Schedule C (Form 990)", "limits"),
                              extra={"reviewed": True})
    if _given(data, "averaging"):
        out["averaging"] = _call("Schedule C (Form 990)", part2a_averaging,
                                 _nonempty(data["averaging"], "Schedule C (Form 990)", "averaging"),
                                 extra={"reviewed": True})
    if not out:
        raise refuse("Schedule C (Form 990)", "Calculate", "Give limits and/or averaging answers.",
                     "Enter the Part II-A lines.")
    return _pack(out)


def form990sd_adapter(entries, answers):
    """Schedule D (Form 990) Parts V, VI, XI and XII.

    answers keys: part5, part6, part11, part12; each is the argument mapping of the
    matching taxora.form990_schedule_d function.
    """
    _blank(entries, answers, "Schedule D (Form 990)")
    data = _mapping(answers, "Schedule D (Form 990)", "answers")
    from . import form990_schedule_d as sd
    out = {}
    for key, fn in (("part5", sd.part5), ("part6", sd.part6),
                    ("part11", sd.part11), ("part12", sd.part12)):
        if key in _given(data, key):
            out[key] = _call("Schedule D (Form 990)", fn,
                             _nonempty(data[key], "Schedule D (Form 990)", key),
                             extra={"reviewed": True})
    if not out:
        raise refuse("Schedule D (Form 990)", "Calculate", "Give at least one Schedule D part.",
                     "Enter part5, part6, part11 or part12 answers.")
    return _pack(out)


def form990se_adapter(entries, answers):
    """Schedule E (Form 990) schools: all lines and Part II explanations."""
    _blank(entries, answers, "Schedule E (Form 990)")
    data = _mapping(answers, "Schedule E (Form 990)", "answers")
    school_answers = _mapping(data.get("answers"), "Schedule E (Form 990)", "answers")
    if not school_answers:
        raise refuse("Schedule E (Form 990)", "Calculate", "Schedule E needs the Yes/No answers mapping.",
                     "Answer every Schedule E line.")
    school_answers = {k: _yesno(v, "Schedule E (Form 990)", f"line {k}")
                      for k, v in school_answers.items()}
    from .form990_schedule_e import schedule_e
    result = _call("Schedule E (Form 990)", schedule_e, {
        "answers": school_answers,
        "explanations": _mapping(data.get("explanations") or {}, "Schedule E (Form 990)", "explanations"),
    }, extra={"reviewed": True})
    return _pack(result)


def form990sf_adapter(entries, answers):
    """Schedule F (Form 990) Parts I-IV.

    answers keys: part1, part2, part3, part4; each is the argument mapping of the
    matching taxora.form990_schedule_f function.
    """
    _blank(entries, answers, "Schedule F (Form 990)")
    data = _mapping(answers, "Schedule F (Form 990)", "answers")
    from . import form990_schedule_f as sf
    out = {}
    for key, fn in (("part1", sf.part1), ("part2", sf.part2),
                    ("part3", sf.part3), ("part4", sf.part4)):
        if key in _given(data, key):
            out[key] = _call("Schedule F (Form 990)", fn,
                             _nonempty(data[key], "Schedule F (Form 990)", key),
                             extra={"reviewed": True})
    if not out:
        raise refuse("Schedule F (Form 990)", "Calculate", "Give at least one Schedule F part.",
                     "Enter part1, part2, part3 or part4 answers.")
    return _pack(out)


def form990sg_adapter(entries, answers):
    """Schedule G (Form 990) Part II fundraising and Part III gaming."""
    _blank(entries, answers, "Schedule G (Form 990)")
    data = _mapping(answers, "Schedule G (Form 990)", "answers")
    from .form990_schedule_g import part2, part3
    out = {}
    for key, fn in (("part2", part2), ("part3", part3)):
        if key in _given(data, key):
            out[key] = _call("Schedule G (Form 990)", fn,
                             _nonempty(data[key], "Schedule G (Form 990)", key),
                             extra={"reviewed": True})
    if not out:
        raise refuse("Schedule G (Form 990)", "Calculate", "Give part2 and/or part3 answers.",
                     "Enter the fundraising or gaming columns.")
    return _pack(out)


def form990sh_adapter(entries, answers):
    """Schedule H (Form 990) Parts I, II and III line 7."""
    _blank(entries, answers, "Schedule H (Form 990)")
    data = _mapping(answers, "Schedule H (Form 990)", "answers")
    from . import form990_schedule_h_parts1_3 as sh
    out = {}
    for key, fn in (("part1_line7", sh.part1_line7), ("part2", sh.part2)):
        if key in _given(data, key):
            out[key] = _call("Schedule H (Form 990)", fn,
                             _nonempty(data[key], "Schedule H (Form 990)", key),
                             extra={"reviewed": True})
    if _given(data, "part3_line7"):
        out["part3_line7"] = _call("Schedule H (Form 990)", sh.part3_line7,
                                   _nonempty(data["part3_line7"], "Schedule H (Form 990)", "part3_line7"))
    if not out:
        raise refuse("Schedule H (Form 990)", "Calculate", "Give at least one Schedule H part.",
                     "Enter part1_line7, part2 or part3_line7 answers.")
    return _pack(out)


def form990si_adapter(entries, answers):
    """Schedule I (Form 990) Part II domestic organizations and Part III individuals."""
    _blank(entries, answers, "Schedule I (Form 990)")
    data = _mapping(answers, "Schedule I (Form 990)", "answers")
    from .form990_schedule_i import part2, part3
    out = {}
    for key, fn in (("part2", part2), ("part3", part3)):
        if key in _given(data, key):
            out[key] = _call("Schedule I (Form 990)", fn,
                             _nonempty(data[key], "Schedule I (Form 990)", key),
                             extra={"reviewed": True})
    if not out:
        raise refuse("Schedule I (Form 990)", "Calculate", "Give part2 and/or part3 answers.",
                     "Enter the grant totals or recipient rows.")
    return _pack(out)


def form990sj_adapter(entries, answers):
    """Schedule J (Form 990) Part II compensation rows and Parts I and III answers."""
    _blank(entries, answers, "Schedule J (Form 990)")
    data = _mapping(answers, "Schedule J (Form 990)", "answers")
    from .form990_schedule_j import part1_and_3, part2
    out = {}
    if _given(data, "part2"):
        out["part2"] = _call("Schedule J (Form 990)", part2,
                             _nonempty(data["part2"], "Schedule J (Form 990)", "part2"),
                             extra={"reviewed": True})
    if _given(data, "part1_and_3"):
        out["part1_and_3"] = _call("Schedule J (Form 990)", part1_and_3,
                                   _nonempty(data["part1_and_3"], "Schedule J (Form 990)", "part1_and_3"),
                                   extra={"reviewed": True})
    if not out:
        raise refuse("Schedule J (Form 990)", "Calculate", "Give part2 and/or part1_and_3 answers.",
                     "Enter the compensation rows or the Part I answers.")
    return _pack(out)


def form990sk_adapter(entries, answers):
    """Schedule K (Form 990) Part II bond proceeds and Part III private business use."""
    _blank(entries, answers, "Schedule K (Form 990)")
    data = _mapping(answers, "Schedule K (Form 990)", "answers")
    from .form990_schedule_k import part2, part3
    out = {}
    for key, fn in (("part2", part2), ("part3", part3)):
        if key in _given(data, key):
            out[key] = _call("Schedule K (Form 990)", fn,
                             _nonempty(data[key], "Schedule K (Form 990)", key),
                             extra={"reviewed": True})
    if not out:
        raise refuse("Schedule K (Form 990)", "Calculate", "Give part2 and/or part3 answers.",
                     "Enter the bond issue rows or percentages.")
    return _pack(out)


def form990sl_adapter(entries, answers):
    """Schedule L (Form 990) Parts I-IV.

    answers keys: schedule_l (Part I and II arguments), part3 (grants), part4 (persons).
    """
    _blank(entries, answers, "Schedule L (Form 990)")
    data = _mapping(answers, "Schedule L (Form 990)", "answers")
    from .form990_schedule_l import part3, part4, schedule_l
    out = {}
    if _given(data, "schedule_l"):
        out["schedule_l"] = _call("Schedule L (Form 990)", schedule_l,
                                  _nonempty(data["schedule_l"], "Schedule L (Form 990)", "schedule_l"),
                                  extra={"reviewed": True})
    for key, fn in (("part3", part3), ("part4", part4)):
        if key in _given(data, key):
            out[key] = _call("Schedule L (Form 990)", fn,
                             _nonempty(data[key], "Schedule L (Form 990)", key),
                             extra={"reviewed": True})
    if not out:
        raise refuse("Schedule L (Form 990)", "Calculate", "Give schedule_l, part3 or part4 answers.",
                     "Enter the Schedule L part answers.")
    return _pack(out)


def form990sm_adapter(entries, answers):
    """Schedule M (Form 990) noncash contributions (all arguments in answers)."""
    _blank(entries, answers, "Schedule M (Form 990)")
    from .form990_schedule_m import schedule_m
    data = dict(_mapping(answers, "Schedule M (Form 990)", "answers"))
    required = ("rows", "part8_line_1g", "line29", "line30a", "line30b_described",
                "line31", "line32a", "line32b_described", "line33_described")
    missing = [k for k in required if k not in data]
    if missing:
        raise refuse("Schedule M (Form 990)", "Calculate",
                     f"Schedule M (Form 990): missing input(s) {', '.join(missing)}.",
                     "Give the Schedule M rows and answers.")
    data["rows"] = _mapping(data["rows"], "Schedule M (Form 990)", "rows")
    for key in ("line30a", "line31", "line32a"):
        data[key] = _yesno(data[key], "Schedule M (Form 990)", key)
    for key in ("line30b_described", "line32b_described", "line33_described"):
        value = data[key]
        data[key] = None if value in (None, "") else _yesno(value, "Schedule M (Form 990)", key)
    result = _call("Schedule M (Form 990)", schedule_m, data, extra={"reviewed": True})
    return _pack(result)


def form990sn_adapter(entries, answers):
    """Schedule N (Form 990) liquidation and significant disposition (all arguments in answers)."""
    _blank(entries, answers, "Schedule N (Form 990)")
    from .form990_schedule_n import schedule_n
    data = dict(_mapping(answers, "Schedule N (Form 990)", "answers"))
    required = ("part4_line31", "part4_line32", "part1", "part2", "distributed_all_assets",
                "part10_eoy_total_assets", "part10_eoy_total_liabilities")
    missing = [k for k in required if k not in data]
    if missing:
        raise refuse("Schedule N (Form 990)", "Calculate",
                     f"Schedule N (Form 990): missing input(s) {', '.join(missing)}.",
                     "Give the Schedule N answers and Part X totals.")
    for key in ("part4_line31", "part4_line32"):
        data[key] = _yesno(data[key], "Schedule N (Form 990)", key)
    value = data["distributed_all_assets"]
    data["distributed_all_assets"] = None if value in (None, "") else _yesno(
        value, "Schedule N (Form 990)", "distributed_all_assets")
    for key in ("part1", "part2"):
        raw = data[key]
        value = None if raw in ("", None) else _json(raw, "Schedule N (Form 990)", key)
        if value is not None and not isinstance(value, dict):
            raise refuse("Schedule N (Form 990)", "Calculate", f"{key} must be a JSON object or null.",
                         f"Give {key} as a JSON object or null.")
        data[key] = value
    result = _call("Schedule N (Form 990)", schedule_n, data, extra={"reviewed": True})
    return _pack(result)


def form990so_adapter(entries, answers):
    """Schedule O (Form 990) supplemental explanations (entries and required references)."""
    _blank(entries, answers, "Schedule O (Form 990)")
    data = _mapping(answers, "Schedule O (Form 990)", "answers")
    explanations = _json(data.get("entries"), "Schedule O (Form 990)", "entries")
    if not isinstance(explanations, (dict, list)) or not explanations:
        raise refuse("Schedule O (Form 990)", "Calculate", "Schedule O needs at least one explanation.",
                     "Enter at least one part and line explanation.")
    from .form990_schedule_o import schedule_o
    raw_required = data.get("required", [])
    required = [] if raw_required in ("", None) else _json(
        raw_required, "Schedule O (Form 990)", "required")
    kwargs = {
        "form": data.get("form", "990"), "entries": explanations,
        "required": required, "name": data.get("name") or None,
        "ein": data.get("ein") or None,
        "amended_return": _yesno(data.get("amended_return", False),
                                 "Schedule O (Form 990)", "amended_return"),
        "reviewed": True,
    }
    result = _call("Schedule O (Form 990)", schedule_o, kwargs)
    return _pack(result)


def form990t_adapter(entries, answers):
    """Form 990-T Parts I-III from Schedule A results.

    entries: screen lines 5a, 5b and 6a-6k read from page 2.
    answers: entity ("corporation" or "trust"), schedules (list of Schedule A results),
    and optional part2, part3, payments, contributions, pre2018_nol, section199a,
    local_unit_gross_income, penalty, credited_to_next_year and trust_schedule_d_tax.
    """
    _blank(entries, answers, "Form 990-T")
    data = _mapping(answers, "Form 990-T", "answers")
    if data.get("entity") not in ("corporation", "trust"):
        raise refuse("Form 990-T", "Calculate", "Form 990-T needs entity 'corporation' or 'trust'.",
                     "Enter the entity type.")
    schedules_in = _list(data.get("schedules"), "Form 990-T", "schedules")
    if not schedules_in:
        raise refuse("Form 990-T", "Calculate", "Form 990-T needs at least one Schedule A result.",
                     "Calculate a Schedule A (Form 990-T) first and supply its result.")
    from .form990t import form990t, schedule_a
    schedules = []
    for i, item in enumerate(schedules_in, 1):
        item = _mapping(item, "Form 990-T", f"schedules[{i}]")
        if "18" in item and "part1" in item:
            schedules.append(item)
        else:
            allowed = {k: item[k] for k in ("part1", "cogs", "rents", "debt_financed",
                                            "part2", "nol_carryover") if k in item}
            if not allowed:
                raise refuse("Form 990-T", "Calculate",
                             f"Form 990-T schedules[{i}] is neither a Schedule A result nor raw inputs.",
                             "Give the Schedule A result or its Part I-V answer mappings.")
            schedules.append(_call("Schedule A (Form 990-T)", schedule_a, allowed))
    optional = ("part2", "part3", "payments", "contributions", "pre2018_nol",
                "trust_contributions_50", "trust_contributions_other",
                "local_unit_gross_income", "section199a", "penalty", "line5a", "line5b",
                "credited_to_next_year", "trust_schedule_d_tax")
    kwargs = {k: data[k] for k in optional if k in data and data[k] not in ("", None)}
    for k in ("part2", "part3", "payments"):
        if k in kwargs:
            kwargs[k] = _mapping(kwargs[k], "Form 990-T", k)
    if "local_unit_gross_income" in kwargs:
        kwargs["local_unit_gross_income"] = _list(kwargs["local_unit_gross_income"],
                                                  "Form 990-T", "local_unit_gross_income")
    kwargs["entity"] = data["entity"]
    kwargs["schedules"] = schedules
    payments = dict(kwargs.get("payments") or {})
    for key in [f"6{c}" for c in "abcdefghijk"]:
        value = str((entries or {}).get(key, "")).strip()
        if value:
            payments[key] = value
    if payments:
        kwargs["payments"] = payments
    if "line5a" not in kwargs and str((entries or {}).get("5a", "")).strip():
        kwargs["line5a"] = entries["5a"].strip()
    if "line5b" not in kwargs and str((entries or {}).get("5b", "")).strip():
        kwargs["line5b"] = entries["5b"].strip()
    result = _call("Form 990-T", form990t, kwargs)
    part3 = result["part3"]
    lines = {k: part3[k] for k in ("5a", "5b", "7")}
    for key in [f"6{c}" for c in "abcdefghijk"]:
        lines[key] = part3[key]
    return _pack(result, lines)


def form990tsa_adapter(entries, answers):
    """Schedule A (Form 990-T): Parts I-V from reviewed answers.

    answers keys: part1, cogs, rents, debt_financed, part2 and nol_carryover; each is the
    corresponding argument of taxora.form990t.schedule_a.
    """
    _blank(entries, answers, "Schedule A (Form 990-T)")
    data = _mapping(answers, "Schedule A (Form 990-T)", "answers")
    kwargs = {}
    for k in ("part1", "cogs", "rents", "debt_financed", "part2"):
        if k in _given(data, k):
            kwargs[k] = _mapping(data[k], "Schedule A (Form 990-T)", k)
    if _given(data, "nol_carryover"):
        kwargs["nol_carryover"] = data["nol_carryover"]
    if not kwargs or not any(kwargs.get(k) for k in ("part1", "cogs", "rents", "debt_financed", "part2")):
        raise refuse("Schedule A (Form 990-T)", "Calculate",
                     "Schedule A needs at least one nonempty Part I-V input mapping.",
                     "Enter the Part I, III, IV or V inputs.")
    from .form990t import schedule_a
    result = _call("Schedule A (Form 990-T)", schedule_a, kwargs)
    lines = {k: result[k] for k in ("1c", "16", "17", "18")}
    return _pack(result, lines)


# ---------------------------------------------------------------------------
# Form 4720 and 5227


def form4720_adapter(entries, answers):
    """Form 4720 initial excise taxes (organization or person filer).

    answers keys: filer, schedules ({schedule: rows or columns}), premiums_tax,
    crt_ubti_tax, person_shares, payments; reviewed is set true.
    """
    _blank(entries, answers, "Form 4720")
    data = _mapping(answers, "Form 4720", "answers")
    filer = data.get("filer")
    if filer not in ("organization", "person"):
        raise refuse("Form 4720", "Calculate", "Form 4720 filer must be 'organization' or 'person'.",
                     "Say who files the return.")
    schedules = _mapping(data.get("schedules") or {}, "Form 4720", "schedules")
    if filer == "organization":
        if not schedules and not data.get("premiums_tax") and not data.get("crt_ubti_tax"):
            raise refuse("Form 4720", "Calculate", "Form 4720 needs at least one schedule or entered tax.",
                         "Enter the schedule rows, premiums tax or trust UBTI tax.")
    elif not data.get("person_shares"):
        raise refuse("Form 4720", "Calculate", "A person filer needs the Part II shares.",
                     "Enter the person's prorated shares.")
    from .form4720 import excise_return
    person_shares = data.get("person_shares")
    if person_shares in ("", None):
        person_shares = None
    else:
        person_shares = _mapping(person_shares, "Form 4720", "person_shares")
    kwargs = {
        "filer": filer, "schedules": schedules,
        "premiums_tax": data.get("premiums_tax") or "0",
        "crt_ubti_tax": data.get("crt_ubti_tax") or "0",
        "person_shares": person_shares,
        "payments": data.get("payments") or "0", "reviewed": True,
    }
    result = _call("Form 4720", excise_return, kwargs)
    return _pack(result)


_5227_ENTRY_LINES = ("1", "2a", "2b", "3", "4", "5", "6", "7", "9", "20", "21",
                     "23", "24a", "25a", "26a")


def form5227_adapter(entries, answers):
    """Form 5227 split-interest trust Parts I-VI and Schedule A Part I.

    entries: Part I page-1 lines 1 through 26a (the mapped input lines).
    answers: kind ("lead", "annuity", "unitrust", "pooled" or "other"), optional income
    mapping (merged over the screen lines), distributable, principal, set_aside,
    balance_sheet, annuity, unitrust and days.
    """
    _blank(entries, answers, "Form 5227")
    data = _mapping(answers, "Form 5227", "answers")
    kind = data.get("kind")
    if kind not in ("lead", "annuity", "unitrust", "pooled", "other"):
        raise refuse("Form 5227", "Calculate", "Form 5227 needs the type of entity (kind).",
                     "Select lead, annuity, unitrust, pooled or other.")
    income = dict(_mapping(data.get("income", {}), "Form 5227", "income"))
    for key in _5227_ENTRY_LINES:
        value = str((entries or {}).get(key, "")).strip()
        if value:
            income[key] = value
    if not income:
        raise refuse("Form 5227", "Calculate", "Form 5227 needs at least one Part I income line.",
                     "Enter the Part I income lines or the income answer mapping.")
    from .form5227 import split_interest_return
    kwargs = {}
    for k in ("distributable", "principal", "set_aside", "balance_sheet", "annuity", "unitrust"):
        if k in _given(data, k):
            kwargs[k] = _mapping(data[k], "Form 5227", k)
    if _given(data, "days"):
        kwargs["days"] = data["days"]
    result = _call("Form 5227", split_interest_return, {
        "kind": kind, "income": income, **kwargs,
    }, extra={"reviewed": True})
    part_i = result["part_i"]
    lines = {k: part_i[k] for k in ("21", "24a", "24b", "25a", "25b", "26a")}
    return _pack(result, lines)


# Proposed CALCS metadata for the caller.  Entry lines are all fields on the screens.
ENTRY_LINES = {
    "990": (),
    "990ezb": (),
    "990pf": (),
    "990sa": (),
    "990sc": (),
    "990sd": (),
    "990se": (),
    "990sf": (),
    "990sg": (),
    "990sh": (),
    "990si": (),
    "990sj": (),
    "990sk": (),
    "990sl": (),
    "990sm": (),
    "990sn": (),
    "990so": (),
    "990t": ("5a", "5b", "6a", "6b", "6c", "6d", "6e", "6f", "6g", "6h", "6i", "6j", "6k"),
    "990tsa": (),
    "4720": (),
    "5227": _5227_ENTRY_LINES,
}

PAGES = {"5227": 1}
