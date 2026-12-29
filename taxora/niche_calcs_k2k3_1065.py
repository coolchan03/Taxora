"""Calculate adapters for the Schedules K-2 and K-3 (Form 1065) 2025 parts.

These adapters are answers-driven because the K-2/K-3 2025 field maps are positional: the
screen has no reliable named line fields. Each adapter validates that the answers mapping
names only supported part keys, calls the reviewed calculation module and returns the
result. Blank, non-mapping and unknown-part answers are refused.

New parts computed here (see taxora/k2k3_remaining.py for sources and rules):
- ``part7``: PFIC rows (column (o) = (m) minus (n)).
- ``part8`` (K-2): section 960 income-group totals and line 5; (K-3): {"k2": ..., "shares": ...}
  gives each partner's Part VIII share.
- ``part9`` (K-2): BEAT Section 1 lines 1-5 and Section 2 line 19, column (c).
- ``part10``: foreign partner Section 1/2 totals and Section 3 line 1a/1b.
- ``part11``: section 871(m) line 3(e) totals (four decimals, rounded up).
- ``part12``: QDD section 871(m) tax liability column (c) and line 6 total.
Partner-side K-3 parts already built elsewhere are also accepted: ``part9`` (Part IX column
(c) line 19), ``part10`` (Part X lines 21, 24 and 25), ``part13`` (Part XIII lower-of rule).
"""
from __future__ import annotations

import json

from taxora import k2k3_remaining as _remaining
from taxora.diagnostics import refuse

ENTRY_LINES = {"1065sk2": (), "1065sk3": ()}
_K2_PARTS = ("part7", "part8", "part9", "part10", "part11", "part12")
_K3_PARTS = ("part7", "part8", "part9", "part10", "part11", "part12", "part13")


def _answers(form, answers):
    if answers is None:
        return {}
    if not isinstance(answers, dict):
        raise refuse(form, "Calculate", "Calculation answers must be a mapping.",
                     "Enter the calculation answers as name/value pairs.")
    return dict(answers)


def _json(form, label, value):
    if isinstance(value, str):
        try:
            return json.loads(value)
        except ValueError:
            raise refuse(form, "Calculate", f"{label} is not valid JSON.",
                         f"Enter {label} as JSON.") from None
    return value


def _parts(form, answers, allowed):
    raw = answers.get("parts", answers) if "parts" in answers else answers
    raw = _json(form, "The part answers", raw)
    if not isinstance(raw, dict):
        raise refuse(form, "Calculate", "The part answers must be a mapping under 'parts'.",
                     "Enter each part name mapped to its inputs.")
    unknown = set(raw) - set(allowed)
    if unknown:
        raise refuse(form, "Calculate", "Unknown Schedule K-2/K-3 part(s): "
                     + ", ".join(sorted(unknown)) + ".",
                     "Use only: " + ", ".join(allowed) + ".")
    if not raw:
        raise refuse(form, "Calculate", "Enter at least one Schedule K-2/K-3 part input in answers.",
                     "Supply one of: " + ", ".join(allowed) + ".")
    return raw


def form1065sk2(entries, answers):
    """Schedule K-2 (Form 1065) 2025 remaining parts from answers (JSON or a dict)."""
    form = "Schedule K-2 (Form 1065)"
    parts = _parts(form, _answers(form, answers), _K2_PARTS)
    out = {}
    if "part7" in parts:
        value = _json(form, "part part7", parts["part7"])
        rows = value.get("rows") if isinstance(value, dict) else value
        out["part7"] = _remaining.pfic_disposition_rows(rows, reviewed=True)
    if "part8" in parts:
        value = _json(form, "part part8", parts["part8"])
        out["part8"] = _remaining.part8_960(value, reviewed=True)
    if "part9" in parts:
        value = _json(form, "part part9", parts["part9"])
        if not isinstance(value, dict) or "section1" not in value or "section2" not in value:
            raise refuse(form, "Part IX", "Part IX needs a mapping with section1 and section2.",
                         "Give section1 and section2 inputs.")
        out["part9"] = _remaining.part9_beat(section1=value["section1"],
                                             section2=value["section2"], reviewed=True)
    if "part10" in parts:
        value = _json(form, "part part10", parts["part10"])
        if not isinstance(value, dict) or "gross_income" not in value or "deductions" not in value:
            raise refuse(form, "Part X", "Part X needs a mapping with gross_income and deductions.",
                         "Give Section 1 gross_income and Section 2 deductions.")
        out["part10"] = _remaining.part10_foreign_partner(
            gross_income=value["gross_income"], deductions=value["deductions"],
            section4_reserved=value.get("section4_reserved"), reviewed=True)
    if "part11" in parts:
        value = _json(form, "part part11", parts["part11"])
        if isinstance(value, dict) and "periods" in value:
            out["part11"] = _remaining.part11_871m(
                periods=value["periods"], covered=value.get("covered"),
                units=value.get("units"), reviewed=True)
        else:
            out["part11"] = _remaining.part11_871m(periods=value, reviewed=True)
    if "part12" in parts:
        value = _json(form, "part part12", parts["part12"])
        lines = value.get("lines", value) if isinstance(value, dict) else value
        out["part12"] = _remaining.part12_qdd(lines=lines, reviewed=True,
                                               qdd=value.get("qdd") if isinstance(value, dict) else None)
    return {"parts": out, "lines": {}}


def form1065sk3(entries, answers):
    """Schedule K-3 (Form 1065) 2025 remaining parts from answers (JSON or a dict)."""
    from taxora.k3_part5 import part5
    from taxora.k3_part6 import part6
    from taxora.k3_part8_deemed_paid import deemed_paid
    from taxora.k3_parts_4_9_10 import part10 as k3_part10
    from taxora.k3_parts_4_9_10 import part9_line19
    from taxora.k3_parts_11_12_13 import part13 as k3_part13

    form = "Schedule K-3 (Form 1065)"
    parts = _parts(form, _answers(form, answers), _K3_PARTS + ("part5", "part6", "deemed_paid"))
    out = {}
    if "part7" in parts:
        value = _json(form, "part part7", parts["part7"])
        rows = value.get("rows") if isinstance(value, dict) else value
        out["part7"] = _remaining.pfic_disposition_rows(rows, reviewed=True)
    if "part8" in parts:
        value = _json(form, "part part8", parts["part8"])
        if not isinstance(value, dict) or "k2" not in value or "shares" not in value:
            raise refuse(form, "Part VIII", "K-3 Part VIII needs k2 inputs and partner shares.",
                         "Give k2 (the Part VIII inputs) and shares for every partner.")
        out["part8"] = _remaining.part8_schedules_k3(value["k2"], value["shares"], reviewed=True)
    if "part9" in parts:
        value = _json(form, "part part9", parts["part9"])
        if not isinstance(value, dict):
            raise refuse(form, "Part IX", "K-3 Part IX inputs must be a mapping.",
                         "Give lines_7_to_16, line17 and line18.")
        out["part9"] = part9_line19(
            lines_7_to_16=value.get("lines_7_to_16"), line17=value.get("line17"),
            line18=value.get("line18"), reserved=value.get("reserved", {}), reviewed=True)
    if "part10" in parts:
        value = _json(form, "part part10", parts["part10"])
        if not isinstance(value, dict):
            raise refuse(form, "Part X", "K-3 Part X inputs must be a mapping.",
                         "Give gross_income and deductions.")
        out["part10"] = k3_part10(gross_income=value.get("gross_income"),
                                  deductions=value.get("deductions"), reviewed=True)
    if "part11" in parts:
        value = _json(form, "part part11", parts["part11"])
        if isinstance(value, dict) and "periods" in value:
            out["part11"] = _remaining.part11_871m(
                periods=value["periods"], covered=value.get("covered"),
                units=value.get("units"), reviewed=True)
        else:
            out["part11"] = _remaining.part11_871m(periods=value, reviewed=True)
    if "part12" in parts:
        value = _json(form, "part part12", parts["part12"])
        lines = value.get("lines", value) if isinstance(value, dict) else value
        out["part12"] = _remaining.part12_qdd(lines=lines, reviewed=True,
                                               qdd=value.get("qdd") if isinstance(value, dict) else None)
    if "part13" in parts:
        value = _json(form, "part part13", parts["part13"])
        if not isinstance(value, dict):
            raise refuse(form, "Part XIII", "K-3 Part XIII inputs must be a mapping.",
                         "Give the Part XIII lower-of-rule inputs.")
        out["part13"] = k3_part13(**{k: v for k, v in value.items() if k != "reviewed"},
                                  reviewed=True)
    if "part5" in parts:
        value = _json(form, "part part5", parts["part5"])
        out["part5"] = part5(rows=value.get("rows") if isinstance(value, dict) else value,
                             reviewed=True)
    if "part6" in parts:
        value = _json(form, "part part6", parts["part6"])
        if not isinstance(value, dict):
            raise refuse(form, "Part VI", "K-3 Part VI inputs must be a mapping.",
                         "Give separate_category, cfcs and reviewed.")
        out["part6"] = part6(separate_category=value.get("separate_category"),
                             cfcs=value.get("cfcs"), reviewed=True)
    if "deemed_paid" in parts:
        value = _json(form, "part deemed_paid", parts["deemed_paid"])
        if not isinstance(value, dict):
            raise refuse(form, "Part VIII", "K-3 deemed-paid inputs must be a mapping.",
                         "Give column6_net_income, column7_taxes_usd and column8a_inclusion.")
        out["deemed_paid"] = deemed_paid(**{k: v for k, v in value.items() if k != "reviewed"},
                                         reviewed=True)
    return {"parts": out, "lines": {}}
