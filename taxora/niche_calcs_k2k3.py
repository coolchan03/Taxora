"""Calculate adapters for the 2025 Schedules K-2 and K-3 (Forms 1120-S and 8865).

Each adapter has the standard ``form_calcs.Calc.run`` signature
``(entries: dict[str, str], answers: dict) -> dict``. It validates the
reviewed inputs in ``answers``, calls the form-specific engine in
``taxora.form1120s_k2k3`` or ``taxora.form8865_k2k3``, and returns the
structured result together with review notes and the form source.

The screen maps for these four schedules are mostly positional (fields named
w1, w2, ...), so no printable line is attached to most screen boxes. The
adapter reads answers as JSON objects or JSON text. For Form 8865 the named
screen lines on Schedule K-2 page 9 and Schedule K-3 page 10 (Part IV Section 1
lines 2a-8) are read from ``entries`` when present and merged into
``part4.section1``; line 1 and the other Part IV sections still come from
answers. All other inputs are answer JSON only, because the pinned maps expose
no line names for them.

Refused (ValueError/DiagnosticError): blank answers, unknown answer keys, bad
JSON, missing shares or K-3 options, and every engine refusal (reserved lines,
bad codes, unbalanced shares, K-3 totals that do not tie to Schedule K-2).
No filing-readiness claim.
"""
from __future__ import annotations

import json

from taxora.diagnostics import refuse
from taxora import form1120s_k2k3 as _s
from taxora import form8865_k2k3 as _p

FORM = "Schedules K-2 and K-3 (Form 1120-S and Form 8865)"
S_KEYS = ("part2", "part3", "part4", "part5", "part6", "part7")
P_KEYS = ("part2", "part3", "part4", "part5", "part6", "part7", "part8")
P4_ENTRY_LINES = ("2a", "2b", "2c", "3a", "3b", "4", "5", "6", "7", "8")

ENTRY_LINES = {
    "1120sk2": (),
    "1120sk3": (),
    "8865sk2": P4_ENTRY_LINES,
    "8865sk3": P4_ENTRY_LINES,
}


def _json(value, label, form):
    if isinstance(value, str):
        try:
            return json.loads(value)
        except ValueError:
            raise refuse(form, "Calculate", f"{label} is not valid JSON.",
                         f"Enter {label} as valid JSON.") from None
    return value


def _answers(answers, allowed, part_keys, form):
    if not isinstance(answers, dict) or not answers:
        raise refuse(form, "Calculate", "Enter the reviewed Schedule K-2/K-3 inputs in answers.",
                     "Supply the part inputs as JSON objects (or JSON text) in answers.")
    unknown = set(answers) - set(allowed)
    if unknown:
        raise refuse(form, "Calculate",
                     "Unknown input key(s): " + ", ".join(sorted(str(k) for k in unknown)) + ".",
                     "Use only the documented Schedule K-2/K-3 input keys.")
    data = {}
    for part in part_keys:
        if part in answers and answers[part] not in (None, ""):
            value = _json(answers[part], f"answers['{part}']", form)
            if not isinstance(value, (dict, list)):
                raise refuse(form, "Calculate", f"answers['{part}'] must be a JSON object or JSON list.",
                             f"Enter {part} as JSON (list for item rows, object for the other parts).")
            data[part] = value
    if not data:
        raise refuse(form, "Calculate", "Supply at least one part (part2 through part7/part8).",
                     "Enter at least one part as a JSON object (part2 as a JSON list).")
    if "category_code" in answers and answers["category_code"] not in (None, ""):
        data["category_code"] = str(answers["category_code"]).strip()
    return data


def _shares(answers, form):
    if "shares" not in answers or answers["shares"] in (None, ""):
        raise refuse(form, "Shares", "Schedule K-3 needs the shareholders'/partners' shares in answers['shares'].",
                     "Give shares as {id: {numerator, denominator}} adding up to 1.")
    shares = _json(answers["shares"], "answers['shares']", form)
    if not isinstance(shares, dict):
        raise refuse(form, "Shares", "answers['shares'] must be a JSON object.",
                     "Give shares as {id: {numerator, denominator}} adding up to 1.")
    return shares


def _merge_entries_part4(data, entries, form):
    """Merge named screen lines (Part IV Section 1 lines 2a-8) into part4.section1."""
    if not isinstance(entries, dict):
        return data
    chosen = {line: entries[line] for line in P4_ENTRY_LINES if str(entries.get(line, "")).strip()}
    if not chosen:
        return data
    part4 = data.get("part4", {})
    if isinstance(part4, str):
        part4 = _json(part4, "answers['part4']", form)
    if not isinstance(part4, dict):
        raise refuse(form, "Part IV", "answers['part4'] must be a JSON object.",
                     "Enter part4 as a JSON object with section1, section2 and section3.")
    part4 = dict(part4)
    section1 = part4.get("section1", {})
    if not isinstance(section1, dict):
        raise refuse(form, "Part IV", "part4.section1 must be a JSON object.",
                     "Enter lines 1-8 for Part IV Section 1.")
    if isinstance(section1.get("lines"), dict):
        part4["section1"] = {**section1, "lines": {**section1["lines"], **chosen}}
    else:
        part4["section1"] = {"lines": {**section1, **chosen}}
    data["part4"] = part4
    return data


def _options(answers, form):
    options = answers.get("options", {})
    options = _json(options, "answers['options']", form)
    if not isinstance(options, dict):
        raise refuse(form, "Calculate", "answers['options'] must be a JSON object.",
                     "Enter options as a JSON object.")
    return options


def form1120sk2(entries, answers):
    """Schedule K-2 (Form 1120-S) from reviewed answer JSON (no named screen lines)."""
    data = _answers(answers, S_KEYS + ("category_code",), S_KEYS, FORM)
    return _s.build_k2(data, reviewed=True)


def form1120sk3(entries, answers):
    """Schedule K-2 and every shareholder's Schedule K-3 (Form 1120-S)."""
    data = _answers(answers, S_KEYS + ("category_code", "shares", "special", "pfic_as_to_shareholder"), S_KEYS, FORM)
    shares = _shares(answers, FORM)
    special = _json(answers.get("special", {}), "answers['special']", FORM)
    if not isinstance(special, dict):
        raise refuse(FORM, "Calculate", "answers['special'] must be a JSON object.",
                     "Enter special as a JSON object keyed by part (part2).")
    pfic = answers.get("pfic_as_to_shareholder")
    pfic = _json(pfic, "answers['pfic_as_to_shareholder']", FORM) if pfic is not None else None
    if pfic is not None and not isinstance(pfic, dict):
        raise refuse(FORM, "Part IV", "answers['pfic_as_to_shareholder'] must be a JSON object.",
                     "Give a yes/no PFIC answer for every shareholder.")
    return _s.build_k3(data, shares=shares, reviewed=True, special=special,
                       pfic_as_to_shareholder=pfic)


def form8865sk2(entries, answers):
    """Schedule K-2 (Form 8865); named page-9 lines 2a-8 are read from entries when present."""
    data = _answers(answers, P_KEYS + ("category_code",), P_KEYS, FORM)
    data = _merge_entries_part4(data, entries, FORM)
    result = _p.build_k2(data, reviewed=True)
    if result.get("part4", {}).get("section1"):
        result["lines"] = {k: v for k, v in result["part4"]["section1"].items() if k in P4_ENTRY_LINES}
    return result


def form8865sk3(entries, answers):
    """Schedule K-2 and every partner's Schedule K-3 (Form 8865)."""
    data = _answers(answers, P_KEYS + ("category_code", "shares", "special", "options"), P_KEYS, FORM)
    data = _merge_entries_part4(data, entries, FORM)
    shares = _shares(answers, FORM)
    special = _json(answers.get("special", {}), "answers['special']", FORM)
    if not isinstance(special, dict):
        raise refuse(FORM, "Calculate", "answers['special'] must be a JSON object.",
                     "Enter special as a JSON object keyed by part (part2).")
    options = _options(answers, FORM)
    for key in ("pfic_as_to_partner", "partner_kinds", "partner_qbai_specific", "partner_info"):
        if key in options and options[key] is not None:
            value = _json(options[key], f"options['{key}']", FORM)
            if not isinstance(value, dict):
                raise refuse(FORM, "Calculate", f"options['{key}'] must be a JSON object.",
                             f"Enter options['{key}'] as a JSON object.")
            options = {**options, key: value}
    return _p.build_k3(data, shares=shares, reviewed=True, special=special, options=options)
