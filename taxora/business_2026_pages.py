"""2026 business return schedules beyond page 1, from the printed 2026 form faces.

Sources are the pinned final 2026 forms in references/federal/irs/2026/:
- Form 1065 pages 2-6 (Schedule B questions, Schedule K, Analysis of Net Income,
  Schedule L, Schedule M-1 and Schedule M-2);
- Form 1120-S pages 2-5 (Schedule B questions, Schedule K, Schedule L,
  Schedule M-1 and Schedule M-2);
- Schedule K-1 (Form 1065) and Schedule K-1 (Form 1120-S), Part III and item L;
- Form 1120-H page 1 (the 2026 form has only one page).

The 2026 instructions (i1065, i1120s, i1120h) are not pinned or reviewed here. Every amount is a
reviewed entry and only the arithmetic printed on the 2026 form face is figured. Nothing is
reconciled to a 2025 workpaper and no output is filing-ready.
"""
from __future__ import annotations

from decimal import Decimal
from typing import Mapping

from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")
UNVERIFIED = (
    "2026 form-face arithmetic only. The 2026 instructions are not pinned or reviewed; "
    "supporting amounts are reviewed entries and are not reconciled. Not for filing."
)
PRINTED_FORM_1065 = ("f1065--2026.pdf",)
PRINTED_FORM_1120S = ("f1120s--2026.pdf",)
PRINTED_FORM_1120H = ("f1120h--2026.pdf",)
PRINTED_FORM_K1_1065 = ("f1065sk1--2026.pdf",)
PRINTED_FORM_K1_1120S = ("f1120ssk--2026.pdf",)


def _reviewed(form, reviewed):
    if reviewed is not True:
        raise refuse(
            "Business 2026", "n/a", f"{form} requires an explicitly reviewed input set.",
            f"{form} requires an explicitly reviewed input set.",
        )


def _money(form, line, value, *, signed=False, nonnegative=False):
    if value is None:
        raise refuse(
            "Business 2026", line, f"{form} 2026: line {line} is missing; enter 0 if none.",
            f"{form} 2026: line {line} is missing; enter 0 if none.",
        )
    if isinstance(value, bool):
        raise refuse("Business 2026", line, f"{form} 2026: line {line} is not an amount.",
                     f"{form} 2026: line {line} is not an amount.")
    try:
        amount = money(str(value))
    except ValueError as exc:
        raise refuse("Business 2026", line, f"{form} 2026: line {line}: {exc}",
                     f"{form} 2026: line {line}: enter a finite amount with at most two decimals.") from None
    if amount < ZERO and nonnegative:
        raise refuse("Business 2026", line, f"{form} 2026: line {line} cannot be negative.",
                     f"{form} 2026: line {line} cannot be negative.")
    if amount < ZERO and not signed:
        raise refuse("Business 2026", line, f"{form} 2026: line {line} cannot be negative.",
                     f"{form} 2026: line {line} cannot be negative.")
    return amount


def _mapping(form, label, given, keys, *, required=True, extra=None):
    if type(given) is not dict:
        raise refuse("Business 2026", label, f"{form} 2026: {label} must be a mapping.",
                     f"{form} 2026: {label} must be a mapping keyed by printed line.")
    unknown = sorted(set(given) - set(keys))
    if unknown:
        raise refuse("Business 2026", unknown[0],
                     f"{form} 2026: {label} has unknown line(s) {unknown}.",
                     f"{form} 2026: {label} has unknown line(s) {unknown}.")
    if required:
        missing = [k for k in keys if k not in given]
        if missing:
            raise refuse("Business 2026", missing[0],
                         f"{form} 2026: {label} line {missing[0]} is missing; enter 0 if none.",
                         f"{form} 2026: {label} line {missing[0]} is missing; enter 0 if none.")
    return dict(given)


def _out(form, schedule, lines, *, pages=(), extra=None):
    out = {
        "tax_year": 2026,
        "form": form,
        "schedule": schedule,
        "pages": list(pages),
        "lines": lines,
        "unverified": UNVERIFIED,
        "instructions_reviewed": False,
        "can_file": False,
        "can_efile": False,
    }
    if extra:
        out.update(extra)
    return out


def _yes_no(form, line, value):
    if type(value) is bool:
        return value
    if isinstance(value, str):
        text = value.strip().lower()
        if text in ("yes", "y", "true"):
            return True
        if text in ("no", "n", "false"):
            return False
    raise refuse("Business 2026", line, f"{form} 2026: line {line} must be yes or no.",
                 f"{form} 2026: line {line}: choose yes or no.")


def _count(form, line, value):
    if isinstance(value, bool):
        raise refuse("Business 2026", line, f"{form} 2026: line {line} must be a whole number.",
                     f"{form} 2026: line {line} must be a whole number.")
    try:
        number = int(str(value))
    except (TypeError, ValueError):
        raise refuse("Business 2026", line, f"{form} 2026: line {line} must be a whole number.",
                     f"{form} 2026: line {line} must be a whole number.") from None
    if number < 0 or str(number) != str(value).strip():
        raise refuse("Business 2026", line, f"{form} 2026: line {line} must be a whole number zero or more.",
                     f"{form} 2026: line {line} must be a whole number zero or more.")
    return number


def _percent(form, line, value):
    if isinstance(value, bool):
        raise refuse("Business 2026", line, f"{form} 2026: line {line} must be a percentage.",
                     f"{form} 2026: line {line} must be a percentage from 0 to 100.")
    try:
        from decimal import Decimal as D
        number = D(str(value))
    except Exception:
        raise refuse("Business 2026", line, f"{form} 2026: line {line} must be a percentage.",
                     f"{form} 2026: line {line} must be a percentage from 0 to 100.") from None
    if not number.is_finite() or number < ZERO or number > Decimal("100"):
        raise refuse("Business 2026", line, f"{form} 2026: line {line} must be a percentage from 0 to 100.",
                     f"{form} 2026: line {line} must be a percentage from 0 to 100.")
    return number


def _text(form, line, value):
    if not isinstance(value, str) or not value.strip():
        raise refuse("Business 2026", line, f"{form} 2026: line {line} must be nonblank text.",
                     f"{form} 2026: line {line} must be nonblank text.")
    return value.strip()


# ---------------------------------------------------------------------------
# Form 1065 printed line sets (2026)
# ---------------------------------------------------------------------------

F1065_B_ENTITY = ("1a", "1b", "1c", "1d", "1e", "1f")
F1065_B_YES_NO = ("2a", "2b", "3a", "3b", "4a", "4b", "4c", "4d", "5", "6", "7", "8", "9",
                  "10a", "10b", "10c", "10d", "11", "12", "16a", "16b", "19", "20", "21",
                  "22", "23", "24", "25", "27", "28", "29a", "29b", "30", "32", "33")
F1065_B_TEXT = ("10a_date", "13a", "13b", "14", "15", "17", "18", "26", "28a", "28b")
F1065_B_DUAL = {"10a": ("date",), "10b": ("positive", "negative"), "10c": ("positive", "negative"),
                "10d": ("amount",), "22": ("amount",), "25": ("amount",), "33": ("amount",)}
F1065_B_KEYS = F1065_B_ENTITY + F1065_B_YES_NO + F1065_B_TEXT

F1065_K_AMOUNT = (
    "1", "2", "3a", "3b", "4a", "4b", "5", "6a", "6b", "6c", "7", "8", "9a", "9b", "9c", "10",
    "11", "12", "13a", "13b", "13c", "13d", "13e", "14a", "14b", "14c", "15a", "15b", "15c",
    "15d", "15e", "15f", "17a", "17b", "17c", "17d", "17e", "17f", "18a", "18b", "18c",
    "19a", "19b", "20a", "20b", "20c", "21",
)
F1065_K_CHECKBOX = ("16a", "16b")
F1065_K_SIGNED = {"2", "3a", "6c", "8", "9a", "9b", "9c", "10", "11", "14a", "17a", "17b",
                  "17c", "17d", "17e", "17f", "20c"}
F1065_K_NONNEG = {"3b", "4a", "4b", "12", "13a", "13b", "13c", "13d", "13e", "14b", "14c",
                  "15a", "15b", "15c", "15d", "15e", "15f", "18a", "18b", "18c", "19a",
                  "19b", "20a", "20b", "21"}
F1065_K_ANALYSIS_ADD = ("1", "2", "3c", "4c", "5", "6a", "7", "8", "9a", "10", "11")
F1065_K_ANALYSIS_SUBTRACT = ("12", "13a", "13b", "13c", "13d", "13e", "21")
F1065_K1_BOXES = ("1", "2", "3", "4a", "4b", "5", "6a", "6b", "6c", "7", "8", "9a", "9b",
                  "9c", "10", "11", "12", "13", "14", "15", "17", "18", "19", "20", "21")
F1065_K1_ITEM_L = ("beginning", "contributions", "current_year_income_loss",
                   "other_increase_decrease", "withdrawals_distributions", "ending")
F1065_K1_SIGNED = {"1", "2", "3", "4a", "4b", "5", "6a", "6b", "6c", "7", "8", "9a", "9b",
                   "9c", "10", "11", "14"}
F1065_K1_NONNEG = {"12", "13", "15", "17", "18", "19", "20", "21"}

F1065_L_ASSET_INPUT = ("1", "2a", "2b", "3", "4", "5", "6", "7a", "7b", "8", "9a", "9b",
                       "10a", "10b", "11", "12a", "12b", "13")
F1065_L_LIABILITY_INPUT = ("15", "16", "17", "18", "19a", "19b", "20", "21")
F1065_L_ASSET_CONTRA = {"2b": "2a", "9b": "9a", "10b": "10a", "12b": "12a"}


def form1065_schedule_b(answers, *, reviewed):
    """2026 Form 1065 Schedule B (pages 2-4) reviewed questions.

    ``answers`` uses the printed question line keys. Entity-type and yes/no items are booleans
    (or "yes"/"no"); count/percent/text items accept text. Lines that print both a yes/no box
    and an amount (10b, 10c, 10d, 22, 25, 33) take a mapping with "yes" plus the printed
    subfield(s). This validates the reviewed answers only; the 2026 instructions are not
    reviewed and no question is inferred.
    """
    _reviewed("Form 1065 Schedule B", reviewed)
    if type(answers) is not dict:
        raise refuse("Business 2026", "Schedule B", "Form 1065 2026 Schedule B answers must be a mapping.",
                     "Pass the reviewed Schedule B answers keyed by printed question line.")
    unknown = sorted(set(answers) - set(F1065_B_KEYS) - set(F1065_B_DUAL))
    if unknown:
        raise refuse("Business 2026", unknown[0],
                     f"Form 1065 2026 Schedule B: unknown line(s) {unknown}.",
                     "Use only printed 2026 Schedule B question lines.")
    lines = {}
    entity_selected = [k for k in F1065_B_ENTITY if answers.get(k) is True]
    for key in F1065_B_ENTITY:
        if key in answers:
            if type(answers[key]) is not bool:
                raise refuse("Business 2026", key, f"Form 1065 2026 Schedule B line {key} must be true or false.",
                             f"Form 1065 2026 Schedule B line {key}: use true or false.")
            lines[key] = answers[key]
    if len(entity_selected) > 1:
        raise refuse("Business 2026", "1", "Form 1065 2026 Schedule B line 1: check only one entity type.",
                     "Select exactly one of lines 1a through 1f.")
    # A dual line may be present in either its simple yes/no form (for 10b/10c/10d/22/25/33
    # the printed form also has a second box or amount) or as {yes, ...} with its amount.
    for key, subs in F1065_B_DUAL.items():
        if key not in answers:
            continue
        value = answers[key]
        if type(value) is dict:
            allowed = {"yes"} | set(subs)
            extra = sorted(set(value) - allowed)
            if extra:
                raise refuse("Business 2026", key,
                             f"Form 1065 2026 Schedule B line {key}: unknown subfield(s) {extra}.",
                             f"Use yes and {', '.join(subs)} for line {key}.")
            if "yes" not in value:
                raise refuse("Business 2026", key, f"Form 1065 2026 Schedule B line {key}: yes/no is missing.",
                             f"Give yes and {', '.join(subs)} for line {key}.")
            lines[key] = {"yes": _yes_no("Form 1065 Schedule B", key, value["yes"])}
            for sub in subs:
                if sub in value:
                    if sub in ("positive", "negative", "amount") and sub in ("positive", "negative", "amount") and key in ("10b", "10c"):
                        lines[key][sub] = _money("Form 1065 Schedule B", f"{key} {sub}", value[sub], nonnegative=True)
                    elif sub == "amount":
                        lines[key][sub] = _money("Form 1065 Schedule B", f"{key} {sub}", value[sub], nonnegative=True)
                    else:
                        lines[key][sub] = str(value[sub])
        else:
            lines[key] = _yes_no("Form 1065 Schedule B", key, value)
    for key in F1065_B_YES_NO:
        if key in answers and key not in lines:
            lines[key] = _yes_no("Form 1065 Schedule B", key, answers[key])
    for key in F1065_B_TEXT:
        if key in answers:
            value = answers[key]
            if key in ("13a", "14", "15", "17", "18", "26"):
                lines[key] = _count("Form 1065 Schedule B", key, value)
            elif key in ("28a", "28b"):
                lines[key] = _percent("Form 1065 Schedule B", key, value)
            elif key == "13b":
                if type(value) is bool:
                    lines[key] = value
                elif isinstance(value, str):
                    lines[key] = value.strip()
                else:
                    raise refuse("Business 2026", key,
                                 "Form 1065 2026 Schedule B line 13b must be text or a checkbox.",
                                 "Leave reserved line 13b blank or give the reviewed entry.")
            else:
                lines[key] = _text("Form 1065 Schedule B", key, value)
    return _out("1065", "Schedule B", lines, pages=(2, 3, 4),
                extra={"answers": lines})


def form1065_schedule_k(items, *, reviewed, page1=None, line23=None, line10=None,
                        other_guaranteed_payments="0"):
    """2026 Form 1065 Schedule K (page 5) and Analysis of Net Income line 1.

    Every printed amount line is required as a reviewed entry; lines 3c and 4c are figured
    here and must not be supplied. Schedule K line 1 must equal Form 1065 page 1 line 23
    and Schedule K line 4c must equal page 1 line 10 plus reviewed guaranteed payments
    reported elsewhere. Lines 6b and 9b/9c are detail of lines 6a and 9a and are not added
    again. A nonzero line 6c (dividend equivalents) is refused in the analysis because the
    2026 instructions that say whether it is included are not available.
    """
    _reviewed("Form 1065 Schedule K", reviewed)
    precomputed = {"3c", "4c"}
    bad = sorted(set(items) & precomputed) if isinstance(items, dict) else []
    if bad:
        raise refuse("Business 2026", bad[0],
                     f"Form 1065 2026 Schedule K line {bad[0]} is figured here; leave it out.",
                     "Enter lines 3a and 3b (or 4a and 4b) instead.")
    unknown = sorted(set(items) - set(F1065_K_AMOUNT) - set(F1065_K_CHECKBOX)) if isinstance(items, dict) else []
    if unknown:
        raise refuse("Business 2026", unknown[0],
                     f"Form 1065 2026 Schedule K: unknown line(s) {unknown}.",
                     "Use only printed 2026 Schedule K lines.")
    missing = [k for k in F1065_K_AMOUNT if not isinstance(items, dict) or k not in items]
    if missing:
        raise refuse("Business 2026", missing[0],
                     f"Form 1065 2026 Schedule K: line {missing[0]} is missing; enter 0 if none.",
                     f"Form 1065 2026 Schedule K: line {missing[0]} is missing; enter 0 if none.")
    _reviewed("Form 1065 Schedule K", reviewed)
    v = {}
    for key in F1065_K_AMOUNT:
        v[key] = _money("Form 1065 Schedule K", key, items[key], signed=key in F1065_K_SIGNED)
    if v["3b"] > v["3a"] and v["3a"] >= 0:
        # 3a carries "(loss)" and may be negative; only refuse when both are positive and 3b > 3a.
        raise refuse("Business 2026", "3b", "Form 1065 2026 Schedule K: line 3b expenses exceed line 3a income.",
                     "Correct lines 3a and 3b.")
    v["3c"] = v["3a"] - v["3b"]
    v["4c"] = v["4a"] + v["4b"]
    if line23 is None and type(page1) is dict and type(page1.get("lines")) is dict:
        line23 = page1["lines"].get("23")
        if line10 is None:
            line10 = page1["lines"].get("10")
    if line23 is None:
        raise refuse("Business 2026", "1", "Form 1065 2026 Schedule K needs page 1 line 23.",
                     "Give page1 (the form1065_page1 result) or line23.")
    l23 = _money("Form 1065 Schedule K", "page 1 line 23", line23, signed=True)
    if v["1"] != l23:
        raise refuse("Business 2026", "1",
                     f"Form 1065 2026 Schedule K line 1 {v['1']} does not equal page 1 line 23 {l23}.",
                     "Make Schedule K line 1 equal Form 1065 page 1 line 23 ordinary business income.")
    other_gp = _money("Form 1065 Schedule K", "other guaranteed payments", other_guaranteed_payments, nonnegative=True)
    if line10 is not None:
        l10 = _money("Form 1065 Schedule K", "page 1 line 10", line10, nonnegative=True)
        if v["4c"] != l10 + other_gp:
            raise refuse("Business 2026", "4c",
                         f"Form 1065 2026 Schedule K line 4c {v['4c']} does not equal page 1 line 10 {l10} "
                         f"plus other guaranteed payments {other_gp}.",
                         "Make lines 4a plus 4b equal page 1 line 10 plus guaranteed payments reported elsewhere.")
    if v["6c"] != ZERO:
        raise refuse("Business 2026", "6c",
                     "Form 1065 2026 Schedule K line 6c dividend equivalents is nonzero; the 2026 instructions "
                     "are not available to confirm its treatment in Analysis line 1.",
                     "Review line 6c against the final 2026 instructions before completing Analysis line 1.")
    analysis1 = sum((v[k] for k in F1065_K_ANALYSIS_ADD), ZERO) - sum((v[k] for k in F1065_K_ANALYSIS_SUBTRACT), ZERO)
    lines = dict(v)
    for key in F1065_K_CHECKBOX:
        if key in items:
            lines[key] = _yes_no("Form 1065 Schedule K", key, items[key])
    return _out("1065", "Schedule K", lines, pages=(5,),
                extra={"analysis": {"line1": analysis1},
                       "checkboxes": {k: lines[k] for k in F1065_K_CHECKBOX if k in lines},
                       "tied_to_page1_line23": True,
                       "guaranteed_payments_other": other_gp})


def _form1065_schedule_l_period(name, data):
    allowed = set(F1065_L_ASSET_INPUT) | set(F1065_L_LIABILITY_INPUT)
    unknown = sorted(set(data) - allowed)
    if unknown:
        raise refuse("Business 2026", unknown[0],
                     f"Form 1065 2026 Schedule L {name}: unknown or computed line(s) {unknown}.",
                     "Give the printed input lines 1-13 and 15-21 for each period; lines 14 and 22 are computed.")
    missing = [k for k in F1065_L_ASSET_INPUT + F1065_L_LIABILITY_INPUT if k not in data]
    if missing:
        raise refuse("Business 2026", missing[0],
                     f"Form 1065 2026 Schedule L {name}: line {missing[0]} is missing; enter 0 if none.",
                     f"Form 1065 2026 Schedule L {name}: enter every printed line; enter 0 if none.")
    vals = {}
    for key in F1065_L_ASSET_INPUT:
        if key in F1065_L_ASSET_CONTRA:
            # Accept either the printed positive amount or a negative input; both are subtracted.
            vals[key] = abs(_money("Form 1065 Schedule L", key, data[key], signed=True))
        else:
            vals[key] = _money("Form 1065 Schedule L", key, data[key], nonnegative=True)
    for key in F1065_L_LIABILITY_INPUT:
        vals[key] = _money("Form 1065 Schedule L", key, data[key], signed=(key == "21"))
    for contra, gross in F1065_L_ASSET_CONTRA.items():
        if vals[contra] > vals[gross]:
            raise refuse("Business 2026", contra,
                         f"Form 1065 2026 Schedule L line {contra} exceeds line {gross}.",
                         f"Reduce line {contra} to line {gross} or less.")
    assets = (vals["1"] + vals["2a"] - vals["2b"] + vals["3"] + vals["4"] + vals["5"] + vals["6"]
              + vals["7a"] + vals["7b"] + vals["8"] + vals["9a"] - vals["9b"] + vals["10a"]
              - vals["10b"] + vals["11"] + vals["12a"] - vals["12b"] + vals["13"])
    liabilities_capital = sum((vals[k] for k in F1065_L_LIABILITY_INPUT), ZERO)
    if assets != liabilities_capital:
        raise refuse("Business 2026", "14",
                     f"Form 1065 2026 Schedule L {name}: total assets {assets} do not equal total liabilities "
                     f"and capital {liabilities_capital} (difference {assets - liabilities_capital}).",
                     "Correct the balance sheet entries so line 14 equals line 22.")
    vals["14"] = assets
    vals["22"] = liabilities_capital
    return vals


def form1065_schedule_l(beginning, end, *, reviewed):
    """2026 Form 1065 Schedule L (page 6), both balance columns, refusing an unbalanced sheet."""
    _reviewed("Form 1065 Schedule L", reviewed)
    for label, data in (("beginning", beginning), ("end", end)):
        if type(data) is not dict:
            raise refuse("Business 2026", "Schedule L",
                         f"Form 1065 2026 Schedule L {label} must be a mapping of printed lines.",
                         "Pass beginning and end balances keyed by printed line.")
    return _out("1065", "Schedule L",
                {"beginning": _form1065_schedule_l_period("beginning", beginning),
                 "ending": _form1065_schedule_l_period("ending", end)},
                pages=(6,), extra={"balanced": True})


def form1065_schedule_m1(items, *, reviewed, analysis_line1=None, schedule_k=None):
    """2026 Form 1065 Schedule M-1 (page 6); line 9 must equal Analysis line 1 when supplied."""
    _reviewed("Form 1065 Schedule M-1", reviewed)
    allowed = {"1", "2", "3", "4", "4a", "4b", "5", "6", "6a", "7", "7a", "8", "9"}
    computed = {"5", "8", "9"}
    if type(items) is not dict:
        raise refuse("Business 2026", "Schedule M-1",
                     "Form 1065 2026 Schedule M-1 items must be a mapping of printed lines.",
                     "Pass Schedule M-1 lines keyed by printed line.")
    bad = sorted(set(items) & computed)
    if bad:
        raise refuse("Business 2026", bad[0],
                     f"Form 1065 2026 Schedule M-1 line {bad[0]} is figured here; leave it out.",
                     "Enter the printed input lines instead.")
    unknown = sorted(set(items) - allowed)
    if unknown:
        raise refuse("Business 2026", unknown[0],
                     f"Form 1065 2026 Schedule M-1: unknown line(s) {unknown}.",
                     "Use only printed 2026 Schedule M-1 lines.")
    for key in ("1", "2", "3"):
        if key not in items:
            raise refuse("Business 2026", key,
                         f"Form 1065 2026 Schedule M-1: line {key} is missing; enter 0 if none.",
                         f"Form 1065 2026 Schedule M-1: line {key} is missing; enter 0 if none.")
    l1 = _money("Form 1065 Schedule M-1", "1", items["1"], signed=True)
    l2 = _money("Form 1065 Schedule M-1", "2", items["2"], signed=True)
    l3 = _money("Form 1065 Schedule M-1", "3", items["3"], nonnegative=True)
    if "4" in items:
        l4 = _money("Form 1065 Schedule M-1", "4", items["4"], nonnegative=True)
        if "4a" in items or "4b" in items:
            l4a = _money("Form 1065 Schedule M-1", "4a", items.get("4a", "0"), nonnegative=True)
            l4b = _money("Form 1065 Schedule M-1", "4b", items.get("4b", "0"), nonnegative=True)
            if l4 != l4a + l4b:
                raise refuse("Business 2026", "4",
                             f"Form 1065 2026 Schedule M-1 line 4 {l4} does not equal lines 4a plus 4b {l4a + l4b}.",
                             "Make line 4 equal the sum of lines 4a and 4b or remove the detail.")
        else:
            l4a, l4b = l4, ZERO
    else:
        if "4a" not in items or "4b" not in items:
            raise refuse("Business 2026", "4",
                         "Form 1065 2026 Schedule M-1 needs line 4 or both lines 4a and 4b.",
                         "Give line 4 or both printed detail lines 4a and 4b.")
        l4a = _money("Form 1065 Schedule M-1", "4a", items["4a"], nonnegative=True)
        l4b = _money("Form 1065 Schedule M-1", "4b", items["4b"], nonnegative=True)
        l4 = l4a + l4b
    if "6" in items and "6a" in items:
        l6 = _money("Form 1065 Schedule M-1", "6", items["6"], nonnegative=True)
        l6a = _money("Form 1065 Schedule M-1", "6a", items["6a"], nonnegative=True)
        if l6 != l6a:
            raise refuse("Business 2026", "6a",
                         "Form 1065 2026 Schedule M-1 line 6a detail does not equal line 6.",
                         "Make line 6a equal line 6 or remove the detail.")
    elif "6" in items:
        l6a = _money("Form 1065 Schedule M-1", "6", items["6"], nonnegative=True)
        l6 = l6a
    elif "6a" in items:
        l6a = _money("Form 1065 Schedule M-1", "6a", items["6a"], nonnegative=True)
        l6 = l6a
    else:
        raise refuse("Business 2026", "6", "Form 1065 2026 Schedule M-1 line 6 is missing; enter 0 if none.",
                     "Enter line 6 (or line 6a) with 0 if none.")
    if "7" in items:
        l7 = _money("Form 1065 Schedule M-1", "7", items["7"], nonnegative=True)
        if "7a" in items:
            l7a = _money("Form 1065 Schedule M-1", "7a", items["7a"], nonnegative=True)
            if l7 != l7a:
                raise refuse("Business 2026", "7a",
                             "Form 1065 2026 Schedule M-1 line 7a detail does not equal line 7.",
                             "Make line 7a equal line 7 or remove the detail.")
        else:
            l7a = l7
    elif "7a" in items:
        l7a = _money("Form 1065 Schedule M-1", "7a", items["7a"], nonnegative=True)
        l7 = l7a
    else:
        raise refuse("Business 2026", "7", "Form 1065 2026 Schedule M-1 line 7 is missing; enter 0 if none.",
                     "Enter line 7 (or line 7a) with 0 if none.")
    l5 = l1 + l2 + l3 + l4
    l8 = l6 + l7
    l9 = l5 - l8
    target = analysis_line1
    if target is None and type(schedule_k) is dict:
        target = (schedule_k.get("analysis") or {}).get("line1")
    if target is not None:
        target = _money("Form 1065 Schedule M-1", "Analysis line 1", target, signed=True)
        if l9 != target:
            raise refuse("Business 2026", "9",
                         f"Form 1065 2026 Schedule M-1 line 9 {l9} does not equal Analysis line 1 {target}.",
                         "Correct the M-1 reconciling items or the Analysis line 1 amount so they agree.")
    lines = {"1": l1, "2": l2, "3": l3, "4a": l4a, "4b": l4b, "4": l4, "5": l5,
             "6": l6, "6a": l6a, "7": l7, "7a": l7a, "8": l8, "9": l9}
    return _out("1065", "Schedule M-1", lines, pages=(6,),
                extra={"tied_to_analysis_line1": target is not None})


def form1065_schedule_m2(items, *, reviewed, m1_line9=None, schedule_m1=None,
                         k1_ending_capital=None, ending=None):
    """2026 Form 1065 Schedule M-2 (page 6), partners' capital analysis.

    Lines 5, 8 and 9 are figured here. When an ending balance, M-1 line 9 or total K-1 item L
    ending capital is supplied, the roll-forward must agree with it.
    """
    _reviewed("Form 1065 Schedule M-2", reviewed)
    allowed = {"1", "2a", "2b", "3", "4", "6a", "6b", "7", "6", "8", "9"}
    computed = {"5", "6", "8", "9"}
    if type(items) is not dict:
        raise refuse("Business 2026", "Schedule M-2",
                     "Form 1065 2026 Schedule M-2 items must be a mapping of printed lines.",
                     "Pass Schedule M-2 lines keyed by printed line.")
    bad = sorted(set(items) & computed)
    if bad:
        raise refuse("Business 2026", bad[0],
                     f"Form 1065 2026 Schedule M-2 line {bad[0]} is figured here; leave it out.",
                     "Enter the printed input lines instead.")
    unknown = sorted(set(items) - allowed)
    if unknown:
        raise refuse("Business 2026", unknown[0],
                     f"Form 1065 2026 Schedule M-2: unknown line(s) {unknown}.",
                     "Use only printed 2026 Schedule M-2 lines.")
    required = ("1", "2a", "2b", "3", "4", "6a", "6b", "7")
    for key in required:
        if key not in items:
            raise refuse("Business 2026", key,
                         f"Form 1065 2026 Schedule M-2: line {key} is missing; enter 0 if none.",
                         f"Form 1065 2026 Schedule M-2: line {key} is missing; enter 0 if none.")
    l1 = _money("Form 1065 Schedule M-2", "1", items["1"], signed=True)
    l2a = _money("Form 1065 Schedule M-2", "2a", items["2a"], nonnegative=True)
    l2b = _money("Form 1065 Schedule M-2", "2b", items["2b"], nonnegative=True)
    l3 = _money("Form 1065 Schedule M-2", "3", items["3"], signed=True)
    l4 = _money("Form 1065 Schedule M-2", "4", items["4"], signed=True)
    l6a = _money("Form 1065 Schedule M-2", "6a", items["6a"], nonnegative=True)
    l6b = _money("Form 1065 Schedule M-2", "6b", items["6b"], nonnegative=True)
    l7 = _money("Form 1065 Schedule M-2", "7", items["7"], nonnegative=True)
    l5 = l1 + l2a + l2b + l3 + l4
    l8 = l6a + l6b + l7
    l9 = l5 - l8
    m1 = m1_line9
    if m1 is None and type(schedule_m1) is dict and type(schedule_m1.get("lines")) is dict:
        m1 = schedule_m1["lines"].get("9")
    if m1 is not None:
        m1 = _money("Form 1065 Schedule M-2", "M-1 line 9", m1, signed=True)
        if l3 != m1:
            raise refuse("Business 2026", "3",
                         f"Form 1065 2026 Schedule M-2 line 3 {l3} does not equal Schedule M-1 line 9 {m1}.",
                         "Make Schedule M-2 line 3 equal Schedule M-1 line 9.")
    reported = ending if ending is not None else (items.get("9") if "9" in items else None)
    if reported is not None:
        reported = _money("Form 1065 Schedule M-2", "9", reported, signed=True)
        if reported != l9:
            raise refuse("Business 2026", "9",
                         f"Form 1065 2026 Schedule M-2 ending balance {l9} does not equal the reported ending {reported}.",
                         "Correct the capital activity or the reported ending balance so they agree.")
    if k1_ending_capital is not None:
        kap = _money("Form 1065 Schedule M-2", "total K-1 item L ending capital", k1_ending_capital, signed=True)
        if l9 != kap:
            raise refuse("Business 2026", "9",
                         f"Form 1065 2026 Schedule M-2 line 9 {l9} does not equal total K-1 item L ending capital {kap}.",
                         "Correct the partners' K-1 ending capital or the M-2 roll-forward.")
    lines = {"1": l1, "2a": l2a, "2b": l2b, "3": l3, "4": l4, "5": l5,
             "6a": l6a, "6b": l6b, "7": l7, "8": l8, "9": l9}
    return _out("1065", "Schedule M-2", lines, pages=(6,),
                extra={"tied_to_m1": m1 is not None,
                       "tied_to_k1_ending_capital": k1_ending_capital is not None})


def _form1065_item_l(item_l):
    if type(item_l) is not dict:
        raise refuse("Business 2026", "item L",
                     "Schedule K-1 (Form 1065) 2026 item L must be a mapping.",
                     "Pass item L with beginning, contributions, current_year_income_loss, "
                     "other_increase_decrease, withdrawals_distributions and ending.")
    unknown = sorted(set(item_l) - set(F1065_K1_ITEM_L))
    if unknown:
        raise refuse("Business 2026", "item L",
                     f"Schedule K-1 (Form 1065) 2026 item L: unknown key(s) {unknown}.",
                     "Use the printed item L captions.")
    for key in F1065_K1_ITEM_L[:-1]:
        if key not in item_l:
            raise refuse("Business 2026", "item L",
                         f"Schedule K-1 (Form 1065) 2026 item L: {key} is missing; enter 0 if none.",
                         f"Schedule K-1 (Form 1065) 2026 item L: {key} is missing; enter 0 if none.")
    start = _money("Schedule K-1 (Form 1065) item L", "beginning", item_l["beginning"], signed=True)
    contributed = _money("Schedule K-1 (Form 1065) item L", "contributions", item_l["contributions"], nonnegative=True)
    income = _money("Schedule K-1 (Form 1065) item L", "current_year_income_loss",
                    item_l["current_year_income_loss"], signed=True)
    other = _money("Schedule K-1 (Form 1065) item L", "other_increase_decrease",
                   item_l["other_increase_decrease"], signed=True)
    withdrawals = _money("Schedule K-1 (Form 1065) item L", "withdrawals_distributions",
                         item_l["withdrawals_distributions"], nonnegative=True)
    computed = start + contributed + income + other - withdrawals
    if "ending" in item_l and item_l["ending"] is not None:
        reported = _money("Schedule K-1 (Form 1065) item L", "ending", item_l["ending"], signed=True)
        if reported != computed:
            raise refuse("Business 2026", "item L ending",
                         f"Schedule K-1 (Form 1065) 2026 item L ending capital {computed} does not equal the "
                         f"reported ending capital {reported}.",
                         "Correct the capital activity or the reported ending capital account.")
    return {"beginning": start, "contributions": contributed, "current_year_income_loss": income,
            "other_increase_decrease": other, "withdrawals_distributions": withdrawals,
            "ending": computed, "tied_to_reported_ending": "ending" in item_l and item_l["ending"] is not None}


def form1065_k1(boxes, *, reviewed, item_l=None):
    """Schedule K-1 (Form 1065) 2026 Part III amounts and optional item L capital account."""
    _reviewed("Schedule K-1 (Form 1065)", reviewed)
    allowed = set(F1065_K1_BOXES) | {"4c"}
    if type(boxes) is not dict:
        raise refuse("Business 2026", "Schedule K-1",
                     "Schedule K-1 (Form 1065) 2026 boxes must be a mapping of printed box amounts.",
                     "Pass Part III boxes keyed by printed box.")
    unknown = sorted(set(boxes) - allowed)
    if unknown:
        raise refuse("Business 2026", unknown[0],
                     f"Schedule K-1 (Form 1065) 2026: unknown box(es) {unknown}.",
                     "Use only printed Part III amount boxes.")
    missing = [k for k in F1065_K1_BOXES if k not in boxes]
    if missing:
        raise refuse("Business 2026", missing[0],
                     f"Schedule K-1 (Form 1065) 2026: box {missing[0]} is missing; enter 0 if none.",
                     f"Schedule K-1 (Form 1065) 2026: box {missing[0]} is missing; enter 0 if none.")
    v = {}
    for key in F1065_K1_BOXES:
        v[key] = _money("Schedule K-1 (Form 1065)", key, boxes[key], signed=key in F1065_K1_SIGNED)
    computed = v["4a"] + v["4b"]
    if "4c" in boxes and boxes["4c"] is not None:
        supplied = _money("Schedule K-1 (Form 1065)", "4c", boxes["4c"], nonnegative=True)
        if supplied != computed:
            raise refuse("Business 2026", "4c",
                         f"Schedule K-1 (Form 1065) 2026 box 4c {supplied} does not equal boxes 4a plus 4b {computed}.",
                         "Make box 4c equal box 4a plus box 4b or leave box 4c out.")
    v["4c"] = computed
    il = _form1065_item_l(item_l) if item_l is not None else None
    return _out("1065", "Schedule K-1 (Form 1065)", v, pages=(1,),
                extra={"checkboxes": {}, "item_l": il})


def form1065_k1_summary(partners, *, reviewed, page1=None, line23=None):
    """Sum reviewed 2026 Schedules K-1 (Form 1065) by printed box and tie box 1 to page 1 line 23."""
    _reviewed("Schedule K-1 (Form 1065) summary", reviewed)
    if type(partners) is not dict or not partners:
        raise refuse("Business 2026", "Schedule K-1 summary",
                     "Form 1065 2026 K-1 summary needs at least one partner keyed by a unique id.",
                     "Pass partners as {partner_id: Schedule K-1 result or box mapping}.")
    if line23 is None and type(page1) is dict and type(page1.get("lines")) is dict:
        line23 = page1["lines"].get("23")
    if line23 is None:
        raise refuse("Business 2026", "Schedule K-1 summary",
                     "Form 1065 2026 K-1 summary needs page 1 line 23.",
                     "Give page1 (the form1065_page1 result) or line23.")
    l23 = _money("Schedule K-1 summary", "page 1 line 23", line23, signed=True)
    totals = dict.fromkeys(F1065_K1_BOXES, ZERO)
    totals["4c"] = ZERO
    item_l_total = None
    for partner_id, entry in partners.items():
        result = entry if type(entry) is dict and "lines" in entry and "schedule" in entry else form1065_k1(
            entry, reviewed=True)
        v = result["lines"]
        for key in totals:
            totals[key] += v.get(key, ZERO)
        il = result.get("item_l")
        if il is not None:
            item_l_total = il["ending"] if item_l_total is None else item_l_total + il["ending"]
    if totals["1"] != l23:
        raise refuse("Business 2026", "1",
                     f"Form 1065 2026 K-1 box 1 total {totals['1']} does not equal page 1 line 23 {l23}.",
                     "Correct the partner K-1 allocations or the page 1 ordinary business income.")
    return _out("1065", "Schedule K-1 (Form 1065) summary", totals, pages=(1,),
                extra={"partner_count": len(partners), "tied_to_page1_line23": True,
                       "item_l_ending_capital_total": item_l_total})


# ---------------------------------------------------------------------------
# Form 1120-S printed line sets (2026)
# ---------------------------------------------------------------------------

F1120S_B_TEXT = ("1a", "1b", "1c", "2a", "2b", "4a", "4b", "5a(i)", "5a(ii)",
                 "5b(i)", "5b(ii)", "11", "12b", "15b")
F1120S_B_YES_NO = ("3", "4a", "4b", "5a", "5b", "6", "9", "10", "11a", "11b", "12a",
                   "13", "14a", "14b", "15a", "16", "17")

# Printed 1120-S Schedule B line keys. The two 5a/5b yes/no questions share their number with
# the 5a(i)/(ii) and 5b(i)/(ii) amount rows, so the yes/no answers use the printed question
# keys "5a" and "5b" while the amount rows are "5a(i)", "5a(ii)", "5b(i)" and "5b(ii)".
F1120S_B_KEYS = (
    "1a", "1b", "1c", "2a", "2b", "3", "4a", "4b", "5a", "5a(i)", "5a(ii)", "5b",
    "5b(i)", "5b(ii)", "6", "7", "8", "9", "10", "11", "11a", "11b", "12a", "12b",
    "13", "14a", "14b", "15a", "15b", "16", "17",
)
F1120S_B_QUESTION = ("3", "4a", "4b", "5a", "5b", "6", "9", "10", "11a", "11b", "12a", "13",
                     "14a", "14b", "15a", "16")
F1120S_B_CHECKBOX = ("7",)
F1120S_B_MONEY = ("8", "11", "12b", "15b")

F1120S_K_AMOUNT = (
    "1", "2", "3a", "3b", "4", "5a", "5b", "6", "7", "8a", "8b", "8c", "9", "10",
    "11", "12a", "12b", "12c", "12d", "12e", "13a", "13b", "13c", "13d", "13e", "13f",
    "13g", "15a", "15b", "15c", "15d", "15e", "15f", "16a", "16b", "16c", "16d", "16e",
    "16f", "17a", "17b", "17c", "17d",
)
F1120S_K_CHECKBOX = ("14a", "14b")
F1120S_K_SIGNED = {"1", "2", "3a", "6", "7", "8a", "8b", "8c", "10", "15a", "15b", "15c",
                   "15d", "15e", "15f", "17d"}
F1120S_K_NONNEG = {"3b", "5a", "5b", "11", "12a", "12b", "12c", "12d", "12e", "13a",
                   "13b", "13c", "13d", "13e", "13f", "13g", "16a", "16b", "16c", "16d",
                   "16e", "16f", "17a", "17b"}
F1120S_K_LINE18_ADD = ("1", "2", "3c", "4", "5a", "6", "7", "8a", "9", "10")
F1120S_K_LINE18_SUBTRACT = ("11", "12a", "12b", "12c", "12d", "12e", "16f")

F1120S_K1_BOXES = ("1", "2", "3", "4", "5a", "5b", "6", "7", "8a", "8b", "8c", "9",
                   "10", "11", "12", "13", "15", "16", "17")
F1120S_K1_SIGNED = {"1", "2", "3", "7", "8a", "8b", "8c", "9", "10", "15", "16", "17"}

F1120S_L_ASSET_INPUT = ("1", "2a", "2b", "3", "4", "5", "6", "7", "8", "9", "10a", "10b",
                        "11a", "11b", "12", "13a", "13b", "14")
F1120S_L_LIABILITY_INPUT = ("16", "17", "18", "19", "20", "21", "22", "23", "24", "25", "26")
F1120S_L_CONTRA = {"2b": "2a", "10b": "10a", "11b": "11a", "13b": "13a", "26": None}


def form1120s_schedule_b(answers, *, reviewed):
    """2026 Form 1120-S Schedule B (pages 2-3): validate the reviewed printed answers."""
    _reviewed("Form 1120-S Schedule B", reviewed)
    if type(answers) is not dict:
        raise refuse("Business 2026", "Schedule B",
                     "Form 1120-S 2026 Schedule B answers must be a mapping.",
                     "Pass the reviewed Schedule B answers keyed by printed line.")
    unknown = sorted(set(answers) - set(F1120S_B_KEYS))
    if unknown:
        raise refuse("Business 2026", unknown[0],
                     f"Form 1120-S 2026 Schedule B: unknown line(s) {unknown}.",
                     "Use only printed 2026 Schedule B lines.")
    lines = {}
    for key in F1120S_B_KEYS:
        if key not in answers:
            continue
        value = answers[key]
        if key in F1120S_B_QUESTION:
            lines[key] = _yes_no("Form 1120-S Schedule B", key, value)
        elif key in F1120S_B_CHECKBOX:
            if type(value) is not bool:
                raise refuse("Business 2026", key,
                             f"Form 1120-S 2026 Schedule B line {key} must be true or false.",
                             f"Form 1120-S 2026 Schedule B line {key}: use true or false.")
            lines[key] = value
        elif key in F1120S_B_MONEY:
            lines[key] = _money("Form 1120-S Schedule B", key, value, nonnegative=(key != "8"))
        else:
            if key in ("1a", "1b", "1c") and type(value) is bool:
                lines[key] = value
            elif key in ("1c", "2a", "2b", "4a", "4b", "5a(i)", "5a(ii)", "5b(i)", "5b(ii)",
                         "11a", "11b"):
                lines[key] = _text("Form 1120-S Schedule B", key, value)
            else:
                lines[key] = value
    method = [k for k in ("1a", "1b") if lines.get(k) is True]
    if len(method) > 1:
        raise refuse("Business 2026", "1", "Form 1120-S 2026 Schedule B line 1: check only one accounting method.",
                     "Select cash (1a), accrual (1b), or other (1c).")
    return _out("1120-S", "Schedule B", lines, pages=(2, 3), extra={"answers": lines})


def form1120s_schedule_k(items, *, reviewed, page1=None, line22=None):
    """2026 Form 1120-S Schedule K (pages 3-4) with lines 3c and 18 figured."""
    _reviewed("Form 1120-S Schedule K", reviewed)
    computed = {"3c", "18"}
    if type(items) is not dict:
        raise refuse("Business 2026", "Schedule K",
                     "Form 1120-S 2026 Schedule K items must be a mapping of printed lines.",
                     "Pass Schedule K lines keyed by printed line.")
    bad = sorted(set(items) & computed)
    if bad:
        raise refuse("Business 2026", bad[0],
                     f"Form 1120-S 2026 Schedule K line {bad[0]} is figured here; leave it out.",
                     "Enter the printed input lines instead.")
    unknown = sorted(set(items) - set(F1120S_K_AMOUNT) - set(F1120S_K_CHECKBOX))
    if unknown:
        raise refuse("Business 2026", unknown[0],
                     f"Form 1120-S 2026 Schedule K: unknown line(s) {unknown}.",
                     "Use only printed 2026 Schedule K lines.")
    missing = [k for k in F1120S_K_AMOUNT if k not in items]
    if missing:
        raise refuse("Business 2026", missing[0],
                     f"Form 1120-S 2026 Schedule K: line {missing[0]} is missing; enter 0 if none.",
                     f"Form 1120-S 2026 Schedule K: line {missing[0]} is missing; enter 0 if none.")
    v = {key: _money("Form 1120-S Schedule K", key, items[key],
                     signed=key in F1120S_K_SIGNED) for key in F1120S_K_AMOUNT}
    v["3c"] = v["3a"] - v["3b"]
    v["18"] = (sum((v[k] for k in F1120S_K_LINE18_ADD), ZERO)
               - sum((v[k] for k in F1120S_K_LINE18_SUBTRACT), ZERO))
    if line22 is None and type(page1) is dict and type(page1.get("lines")) is dict:
        line22 = page1["lines"].get("22")
    if line22 is None:
        raise refuse("Business 2026", "1", "Form 1120-S 2026 Schedule K needs page 1 line 22.",
                     "Give page1 (the form1120s_page1 result) or line22.")
    l22 = _money("Form 1120-S Schedule K", "page 1 line 22", line22, signed=True)
    if v["1"] != l22:
        raise refuse("Business 2026", "1",
                     f"Form 1120-S 2026 Schedule K line 1 {v['1']} does not equal page 1 line 22 {l22}.",
                     "Make Schedule K line 1 equal Form 1120-S page 1 line 22 ordinary business income.")
    lines = dict(v)
    for key in F1120S_K_CHECKBOX:
        if key in items:
            lines[key] = _yes_no("Form 1120-S Schedule K", key, items[key])
    return _out("1120-S", "Schedule K", lines, pages=(3, 4),
                extra={"line18": v["18"], "tied_to_page1_line22": True})


def form1120s_schedule_l(beginning, ending, *, reviewed):
    """2026 Form 1120-S Schedule L (page 4), both book balance columns; refuses unbalanced."""
    _reviewed("Form 1120-S Schedule L", reviewed)
    out = {}
    for period, data in (("beginning", beginning), ("ending", ending)):
        if type(data) is not dict:
            raise refuse("Business 2026", "Schedule L",
                         f"Form 1120-S 2026 Schedule L {period} must be a mapping of printed lines.",
                         "Pass beginning and ending balances keyed by printed line.")
        allowed = set(F1120S_L_ASSET_INPUT) | set(F1120S_L_LIABILITY_INPUT)
        unknown = sorted(set(data) - allowed)
        if unknown:
            raise refuse("Business 2026", unknown[0],
                         f"Form 1120-S 2026 Schedule L {period}: unknown or computed line(s) {unknown}.",
                         "Give printed input lines 1-14, 16-26; totals 15 and 27 are computed.")
        missing = [k for k in F1120S_L_ASSET_INPUT + F1120S_L_LIABILITY_INPUT if k not in data]
        if missing:
            raise refuse("Business 2026", missing[0],
                         f"Form 1120-S 2026 Schedule L {period}: line {missing[0]} is missing; enter 0 if none.",
                         f"Form 1120-S 2026 Schedule L {period}: enter every printed line; enter 0 if none.")
        vals = {}
        for key in F1120S_L_ASSET_INPUT:
            if key in F1120S_L_CONTRA:
                # Accept either the printed positive amount or a negative input; both are subtracted.
                vals[key] = abs(_money("Form 1120-S Schedule L", key, data[key], signed=True))
            else:
                vals[key] = _money("Form 1120-S Schedule L", key, data[key], nonnegative=True)
        for key in F1120S_L_LIABILITY_INPUT:
            if key in F1120S_L_CONTRA:
                vals[key] = abs(_money("Form 1120-S Schedule L", key, data[key], signed=True))
            else:
                vals[key] = _money("Form 1120-S Schedule L", key, data[key], signed=(key in ("24", "25")))
        for contra, gross in F1120S_L_CONTRA.items():
            if gross is not None and vals[contra] > vals[gross]:
                raise refuse("Business 2026", contra,
                             f"Form 1120-S 2026 Schedule L line {contra} exceeds line {gross}.",
                             f"Reduce line {contra} to line {gross} or less.")
        assets = (vals["1"] + vals["2a"] - vals["2b"] + vals["3"] + vals["4"] + vals["5"]
                  + vals["6"] + vals["7"] + vals["8"] + vals["9"] + vals["10a"] - vals["10b"]
                  + vals["11a"] - vals["11b"] + vals["12"] + vals["13a"] - vals["13b"] + vals["14"])
        liab = (vals["16"] + vals["17"] + vals["18"] + vals["19"] + vals["20"] + vals["21"]
                + vals["22"] + vals["23"] + vals["24"] + vals["25"] - vals["26"])
        if assets != liab:
            raise refuse("Business 2026", "15",
                         f"Form 1120-S 2026 Schedule L {period}: total assets {assets} do not equal total "
                         f"liabilities and shareholders' equity {liab} (difference {assets - liab}).",
                         "Correct the balance sheet entries so line 15 equals line 27.")
        vals["15"] = assets
        vals["27"] = liab
        out[period] = vals
    return _out("1120-S", "Schedule L", out, pages=(4,), extra={"balanced": True})


def form1120s_schedule_m1(items, *, reviewed, k_line18=None, schedule_k=None):
    """2026 Form 1120-S Schedule M-1 (page 5); line 8 must equal Schedule K line 18 when supplied."""
    _reviewed("Form 1120-S Schedule M-1", reviewed)
    allowed = {"1", "2", "3", "3a", "3b", "4", "5", "5a", "6", "6a", "7", "8"}
    computed = {"4", "7", "8"}
    if type(items) is not dict:
        raise refuse("Business 2026", "Schedule M-1",
                     "Form 1120-S 2026 Schedule M-1 items must be a mapping of printed lines.",
                     "Pass Schedule M-1 lines keyed by printed line.")
    bad = sorted(set(items) & computed)
    if bad:
        raise refuse("Business 2026", bad[0],
                     f"Form 1120-S 2026 Schedule M-1 line {bad[0]} is figured here; leave it out.",
                     "Enter the printed input lines instead.")
    unknown = sorted(set(items) - allowed)
    if unknown:
        raise refuse("Business 2026", unknown[0],
                     f"Form 1120-S 2026 Schedule M-1: unknown line(s) {unknown}.",
                     "Use only printed 2026 Schedule M-1 lines.")
    for key in ("1", "2"):
        if key not in items:
            raise refuse("Business 2026", key,
                         f"Form 1120-S 2026 Schedule M-1: line {key} is missing; enter 0 if none.",
                         f"Form 1120-S 2026 Schedule M-1: line {key} is missing; enter 0 if none.")
    l1 = _money("Form 1120-S Schedule M-1", "1", items["1"], signed=True)
    l2 = _money("Form 1120-S Schedule M-1", "2", items["2"], signed=True)
    if "3" in items:
        l3 = _money("Form 1120-S Schedule M-1", "3", items["3"], nonnegative=True)
        if "3a" in items or "3b" in items:
            l3a = _money("Form 1120-S Schedule M-1", "3a", items.get("3a", "0"), nonnegative=True)
            l3b = _money("Form 1120-S Schedule M-1", "3b", items.get("3b", "0"), nonnegative=True)
            if l3 != l3a + l3b:
                raise refuse("Business 2026", "3",
                             f"Form 1120-S 2026 Schedule M-1 line 3 {l3} does not equal lines 3a plus 3b {l3a + l3b}.",
                             "Make line 3 equal 3a plus 3b or remove the detail.")
        else:
            l3a, l3b = l3, ZERO
    else:
        if "3a" not in items or "3b" not in items:
            raise refuse("Business 2026", "3",
                         "Form 1120-S 2026 Schedule M-1 needs line 3 or both lines 3a and 3b.",
                         "Give line 3 or both printed detail lines 3a and 3b.")
        l3a = _money("Form 1120-S Schedule M-1", "3a", items["3a"], nonnegative=True)
        l3b = _money("Form 1120-S Schedule M-1", "3b", items["3b"], nonnegative=True)
        l3 = l3a + l3b
    if "5" in items:
        l5 = _money("Form 1120-S Schedule M-1", "5", items["5"], nonnegative=True)
        if "5a" in items:
            l5a = _money("Form 1120-S Schedule M-1", "5a", items["5a"], nonnegative=True)
            if l5 != l5a:
                raise refuse("Business 2026", "5a",
                             "Form 1120-S 2026 Schedule M-1 line 5a detail does not equal line 5.",
                             "Make line 5a equal line 5 or remove the detail.")
        else:
            l5a = l5
    elif "5a" in items:
        l5a = _money("Form 1120-S Schedule M-1", "5a", items["5a"], nonnegative=True)
        l5 = l5a
    else:
        raise refuse("Business 2026", "5",
                     "Form 1120-S 2026 Schedule M-1 line 5 is missing; enter 0 if none.",
                     "Enter line 5 (or line 5a) with 0 if none.")
    if "6" in items:
        l6 = _money("Form 1120-S Schedule M-1", "6", items["6"], nonnegative=True)
        if "6a" in items:
            l6a = _money("Form 1120-S Schedule M-1", "6a", items["6a"], nonnegative=True)
            if l6 != l6a:
                raise refuse("Business 2026", "6a",
                             "Form 1120-S 2026 Schedule M-1 line 6a detail does not equal line 6.",
                             "Make line 6a equal line 6 or remove the detail.")
        else:
            l6a = l6
    elif "6a" in items:
        l6a = _money("Form 1120-S Schedule M-1", "6a", items["6a"], nonnegative=True)
        l6 = l6a
    else:
        raise refuse("Business 2026", "6",
                     "Form 1120-S 2026 Schedule M-1 line 6 is missing; enter 0 if none.",
                     "Enter line 6 (or line 6a) with 0 if none.")
    l4 = l1 + l2 + l3
    l7 = l5 + l6
    l8 = l4 - l7
    target = k_line18
    if target is None and type(schedule_k) is dict:
        target = schedule_k.get("line18")
        if target is None and type(schedule_k.get("lines")) is dict:
            target = schedule_k["lines"].get("18")
    if target is not None:
        target = _money("Form 1120-S Schedule M-1", "Schedule K line 18", target, signed=True)
        if l8 != target:
            raise refuse("Business 2026", "8",
                         f"Form 1120-S 2026 Schedule M-1 line 8 {l8} does not equal Schedule K line 18 {target}.",
                         "Correct the M-1 reconciling items or the Schedule K line 18 amount so they agree.")
    lines = {"1": l1, "2": l2, "3a": l3a, "3b": l3b, "3": l3, "4": l4, "5": l5, "5a": l5a,
             "6": l6, "6a": l6a, "7": l7, "8": l8}
    return _out("1120-S", "Schedule M-1", lines, pages=(5,),
                extra={"tied_to_k_line18": target is not None})


def form1120s_schedule_m2(columns, *, reviewed):
    """2026 Form 1120-S Schedule M-2 (page 5), all four printed columns (a)-(d)."""
    _reviewed("Form 1120-S Schedule M-2", reviewed)
    if type(columns) is not dict or set(columns) != {"a", "b", "c", "d"}:
        raise refuse("Business 2026", "Schedule M-2",
                     "Form 1120-S 2026 Schedule M-2 requires exactly columns a, b, c and d.",
                     "Pass columns a, b, c and d, each with printed lines 1, 2, 3, 4, 5 and 7.")
    input_lines = ("1", "2", "3", "4", "5", "7")
    out = {}
    for column in ("a", "b", "c", "d"):
        data = columns[column]
        if type(data) is not dict:
            raise refuse("Business 2026", "Schedule M-2",
                         f"Form 1120-S 2026 Schedule M-2 column ({column}) must be a mapping.",
                         f"Pass printed lines 1, 2, 3, 4, 5 and 7 for column ({column}).")
        unknown = sorted(set(data) - set(input_lines) - {"6", "8"})
        computed = sorted(set(data) & {"6", "8"})
        if computed:
            raise refuse("Business 2026", computed[0],
                         f"Form 1120-S 2026 Schedule M-2 column ({column}) line {computed[0]} is figured here.",
                         "Leave computed lines 6 and 8 out of the input.")
        if unknown:
            raise refuse("Business 2026", unknown[0],
                         f"Form 1120-S 2026 Schedule M-2 column ({column}): unknown line(s) {unknown}.",
                         "Use printed lines 1, 2, 3, 4, 5 and 7.")
        missing = [k for k in input_lines if k not in data]
        if missing:
            raise refuse("Business 2026", missing[0],
                         f"Form 1120-S 2026 Schedule M-2 column ({column}): line {missing[0]} is missing.",
                         f"Form 1120-S 2026 Schedule M-2 column ({column}): enter every printed input line.")
        l1 = _money("Form 1120-S Schedule M-2", "1", data["1"], signed=True)
        l2 = _money("Form 1120-S Schedule M-2", "2", data["2"], nonnegative=True)
        l3 = _money("Form 1120-S Schedule M-2", "3", data["3"], nonnegative=True)
        l4 = _money("Form 1120-S Schedule M-2", "4", data["4"], nonnegative=True)
        l5 = _money("Form 1120-S Schedule M-2", "5", data["5"], nonnegative=True)
        l7 = _money("Form 1120-S Schedule M-2", "7", data["7"], nonnegative=True)
        l6 = l1 + l2 + l3 - l4 - l5
        l8 = l6 - l7
        out[column] = {"1": l1, "2": l2, "3": l3, "4": l4, "5": l5, "6": l6, "7": l7, "8": l8}
    return _out("1120-S", "Schedule M-2", out, pages=(5,))


def form1120s_k1(boxes, *, reviewed):
    """Schedule K-1 (Form 1120-S) 2026 Part III reviewed amount boxes."""
    _reviewed("Schedule K-1 (Form 1120-S)", reviewed)
    if type(boxes) is not dict:
        raise refuse("Business 2026", "Schedule K-1",
                     "Schedule K-1 (Form 1120-S) 2026 boxes must be a mapping.",
                     "Pass Part III boxes keyed by printed box.")
    unknown = sorted(set(boxes) - set(F1120S_K1_BOXES))
    if unknown:
        raise refuse("Business 2026", unknown[0],
                     f"Schedule K-1 (Form 1120-S) 2026: unknown box(es) {unknown}.",
                     "Use only printed Part III amount boxes.")
    missing = [k for k in F1120S_K1_BOXES if k not in boxes]
    if missing:
        raise refuse("Business 2026", missing[0],
                     f"Schedule K-1 (Form 1120-S) 2026: box {missing[0]} is missing; enter 0 if none.",
                     f"Schedule K-1 (Form 1120-S) 2026: box {missing[0]} is missing; enter 0 if none.")
    v = {key: _money("Schedule K-1 (Form 1120-S)", key, boxes[key],
                     signed=key in F1120S_K1_SIGNED) for key in F1120S_K1_BOXES}
    return _out("1120-S", "Schedule K-1 (Form 1120-S)", v, pages=(1,))


def form1120s_k1_summary(shareholders, *, reviewed, page1=None, line22=None):
    """Sum reviewed 2026 Schedules K-1 (Form 1120-S) by printed box and tie box 1 to page 1 line 22."""
    _reviewed("Schedule K-1 (Form 1120-S) summary", reviewed)
    if type(shareholders) is not dict or not shareholders:
        raise refuse("Business 2026", "Schedule K-1 summary",
                     "Form 1120-S 2026 K-1 summary needs at least one shareholder keyed by a unique id.",
                     "Pass shareholders as {shareholder_id: Schedule K-1 result or box mapping}.")
    if line22 is None and type(page1) is dict and type(page1.get("lines")) is dict:
        line22 = page1["lines"].get("22")
    if line22 is None:
        raise refuse("Business 2026", "Schedule K-1 summary",
                     "Form 1120-S 2026 K-1 summary needs page 1 line 22.",
                     "Give page1 (the form1120s_page1 result) or line22.")
    l22 = _money("Schedule K-1 summary", "page 1 line 22", line22, signed=True)
    totals = dict.fromkeys(F1120S_K1_BOXES, ZERO)
    for shareholder_id, entry in shareholders.items():
        result = entry if type(entry) is dict and "lines" in entry and "schedule" in entry else form1120s_k1(
            entry, reviewed=True)
        for key in totals:
            totals[key] += result["lines"][key]
    if totals["1"] != l22:
        raise refuse("Business 2026", "1",
                     f"Form 1120-S 2026 K-1 box 1 total {totals['1']} does not equal page 1 line 22 {l22}.",
                     "Correct the shareholder K-1 allocations or the page 1 ordinary business income.")
    return _out("1120-S", "Schedule K-1 (Form 1120-S) summary", totals, pages=(1,),
                extra={"shareholder_count": len(shareholders), "tied_to_page1_line22": True})


# ---------------------------------------------------------------------------
# Form 1120-H full return (the printed 2026 form has one page)
# ---------------------------------------------------------------------------

FORM1120H_PAGES = 1
F1120H_HEADER = ("A", "B", "C", "D", "E")


def form1120h_return(lines, *, timeshare=False, association_type=None, qualifies, reviewed,
                     exempt_function_income=None, test_expenditures=None,
                     total_expenditures=None, tax_exempt_interest=None,
                     credited_to_2027="0", refunded="0"):
    """2026 Form 1120-H full return from its single printed page.

    The printed 2026 Form 1120-H has only one page (no page 2 or schedules). This wraps the
    existing page 1 chain and adds the printed header lines A-E and the line 26 overpayment
    allocation. The 60% gross income test and 90% expenditure test are reported as ratios
    from reviewed entries; ``qualifies`` is still the reviewer's statement because the 2026
    instructions that define the tests are not pinned.
    """
    from taxora.business_2026 import F1120H, form1120h

    _reviewed("Form 1120-H", reviewed)
    if qualifies is not True:
        raise refuse("Business 2026", "n/a",
                     "Form 1120-H 2026: confirm the association meets the 60% and 90% tests; they are not "
                     "tested here.", "Confirm the association meets the 60% and 90% tests.")
    if association_type is not None:
        labels = {"condominium": "condominium", "residential": "residential", "timeshare": "timeshare"}
        if association_type not in labels:
            raise refuse("Business 2026", "A", "Form 1120-H 2026 line A must be condominium, residential or timeshare.",
                         "Choose condominium, residential or timeshare.")
        if (association_type == "timeshare") != bool(timeshare):
            raise refuse("Business 2026", "A",
                         "Form 1120-H 2026 line A timeshare choice disagrees with timeshare.",
                         "Make line A and the timeshare flag agree.")
    header_vals = {}
    for label, value in (("B", exempt_function_income), ("C", test_expenditures),
                         ("D", total_expenditures), ("E", tax_exempt_interest)):
        if value is None:
            raise refuse("Business 2026", label,
                         f"Form 1120-H 2026 header line {label} is missing; enter 0 if none.",
                         f"Enter Form 1120-H header line {label}; enter 0 if none.")
        header_vals[label] = _money("Form 1120-H", label, value, nonnegative=True)
    page1 = form1120h(lines, timeshare=timeshare, qualifies=True, reviewed=True)
    v = dict(page1["lines"])
    gross_income = header_vals["B"] + v["8"]
    if gross_income:
        gross_pct = (header_vals["B"] * Decimal("100") / gross_income).quantize(Decimal("0.01"))
    else:
        gross_pct = ZERO
    if header_vals["D"]:
        exp_pct = (header_vals["C"] * Decimal("100") / header_vals["D"]).quantize(Decimal("0.01"))
    else:
        exp_pct = ZERO
    if gross_income and header_vals["B"] * Decimal("100") < gross_income * Decimal("60"):
        raise refuse("Business 2026", "B",
                     "Form 1120-H 2026 line B exempt function income is under 60% of gross income.",
                     "Correct lines B and 8, or do not file Form 1120-H.")
    if header_vals["D"] and header_vals["C"] * Decimal("100") < header_vals["D"] * Decimal("90"):
        raise refuse("Business 2026", "C",
                     "Form 1120-H 2026 line C test expenditures are under 90% of total expenditures on line D.",
                     "Correct lines C and D, or do not file Form 1120-H.")
    credited = _money("Form 1120-H", "26a", credited_to_2027, nonnegative=True)
    refund = _money("Form 1120-H", "26b", refunded, nonnegative=True)
    if credited + refund != v["25"]:
        raise refuse("Business 2026", "26a",
                     f"Form 1120-H 2026 lines 26a and 26b add to {credited + refund}, not the line 25 overpayment {v['25']}.",
                     "Split the line 25 overpayment between lines 26a and 26b.")
    v.update({"A_type": association_type or ("timeshare" if timeshare else None),
              "B": header_vals["B"], "C": header_vals["C"], "D": header_vals["D"],
              "E": header_vals["E"], "26a": credited, "26b": refund,
              "60pct_test_percent": gross_pct, "90pct_test_percent": exp_pct})
    v["18"] = Decimal("100.00")  # the printed specific deduction on line 18
    for key in ("8", "16", "17", "19", "20", "22", "23g", "24", "25"):
        v.setdefault(key, page1["lines"][key])
    return _out("1120-H", "Form 1120-H", v, pages=(1,),
                extra={"page_count": FORM1120H_PAGES,
                       "header": {"A": v["A_type"], "B": header_vals["B"], "C": header_vals["C"],
                                  "D": header_vals["D"], "E": header_vals["E"]},
                       "tests": {"gross_income_reviewed": gross_income,
                                 "60pct_test_percent": gross_pct,
                                 "90pct_test_percent": exp_pct},
                       "overpayment_allocation": {"26a": credited, "26b": refund},
                       "timeshare": bool(timeshare)})
