"""Form 1120 (2025) Schedule K, Other Information: questions 1-12 and 14-31 (calculation only).

Question 13 is answered in `taxora/form1120_return.py`. This module checks the entered answers
against the printed form (f1120--2025.pdf pages 4-5) and ties them to the return where the
instructions (i1120--2025.pdf, Schedule K) give a rule:
  - 12: "the total of all NOLs generated in prior years but not used ... prior to 2025. Do not
    reduce the amount by any NOL deduction reported on line 29a" -> at least line 29a, and equal
    to the pre-2018 plus post-2017 carryovers when the return was given them;
  - 14: Schedule UTP is required only when total assets equal or exceed $10 million (with audited
    financial statements and a reported uncertain position), so "Yes" needs item D >= $10 million;
  - 22: gross receipts of at least $500 million -> Form 8991; a base erosion minimum tax on
    Schedule J line 1f needs "Yes";
  - 28: a controlled group member attaches Schedule O; "Yes" on 3 (parent-subsidiary controlled
    group) or a Form 3800 controlled group share needs "Yes" here;
  - 29: Form 4626 is required on 29b "Yes" or 29c "No" (29b only after 29a "Yes"); a corporate
    alternative minimum tax on Schedule J line 3 needs Form 4626.
Each "Yes" that the form ties to an attachment adds it to `attachments`. Ownership and other
facts are the corporation's reviewed answers; nothing here guesses them.
"""
from taxora.diagnostics import DiagnosticError
import re
from decimal import Decimal

from taxora.money import money

ZERO = Decimal("0.00")
UTP_ASSETS = Decimal("10000000")
BOOLS = ("3", "4a", "4b", "6", "8", "11", "14", "15a", "16", "17", "18", "19", "20", "22", "23",
         "24a", "24b", "24c", "27", "28", "29a", "30a", "30b", "30c", "31")
KEYS = set(BOOLS) | {"1", "1_other", "2a", "2b", "2c", "3_parent", "5a", "5b", "7", "9", "10",
                     "12", "15b", "21", "25", "26", "29b", "29c"}
OPTIONAL = {"1_other", "3_parent", "15b", "29b", "29c"}
EIN = re.compile(r"\d{2}-\d{7}\Z")


class ScheduleKError(DiagnosticError):
    default_form = 'Schedule K (Form 1120)'
    default_fix = 'Correct the Schedule K question answer named in the message, then recalculate.'
    pass


def _text(label, value, limit=120):
    if type(value) is not str or not value.strip() or not value.isprintable() or len(value) > limit:
        raise ScheduleKError(f"Schedule K {label} needs printable text.")
    return value.strip()


def _percent(label, value, low, high=Decimal("100")):
    pct = money(value)
    if not low <= pct <= high:
        raise ScheduleKError(f"Schedule K {label} percentage must be from {low} to {high}.")
    return pct


def _amount(label, value):
    amount = money(value)
    if amount < 0:
        raise ScheduleKError(f"Schedule K {label} cannot be negative.")
    return amount


def _owned(label, rows, keys):
    if type(rows) is not list:
        raise ScheduleKError(f"Schedule K {label} needs a list (empty for No).")
    out = []
    for row in rows:
        if type(row) is not dict or set(row) != keys:
            raise ScheduleKError(f"Schedule K {label} rows need: {', '.join(sorted(keys))}.")
        ein = row["ein"]
        if ein is not None and (type(ein) is not str or not EIN.fullmatch(ein)):
            raise ScheduleKError(f"Schedule K {label} EIN must be NN-NNNNNNN or null.")
        out.append({"name": _text(f"{label} name", row["name"]), "ein": ein,
                    "country": _text(f"{label} country", row["country"], 40),
                    "percent": _percent(label, row["percent"], Decimal("20"))})
    return out


def compute(raw, *, item_d, nol_deduction, nol_carryover=None, schedule_j=None,
            controlled_group_member=False):
    """Check Schedule K answers; returns {"answers": ..., "attachments": [...]}."""
    if type(raw) is not dict or set(raw) - KEYS or (KEYS - OPTIONAL) - set(raw):
        missing = sorted((KEYS - OPTIONAL) - set(raw or {})) if type(raw) is dict else []
        raise ScheduleKError("Schedule K needs every question 1-12 and 14-31"
                             + (f"; missing {', '.join(missing)}." if missing else "."))
    for key in BOOLS:
        if type(raw[key]) is not bool:
            raise ScheduleKError(f"Schedule K question {key} must be true or false.")
    j = schedule_j or {}
    answers = {k: raw[k] for k in BOOLS}
    attach = []

    if raw["1"] not in ("cash", "accrual", "other"):
        raise ScheduleKError("Schedule K question 1 is cash, accrual or other.")
    answers["1"] = raw["1"]
    if raw["1"] == "other":
        answers["1_other"] = _text("question 1c method", raw.get("1_other"))
    elif "1_other" in raw:
        raise ScheduleKError("Specify a method only when question 1 is other.")
    if type(raw["2a"]) is not str or not re.fullmatch(r"\d{6}", raw["2a"]):
        raise ScheduleKError("Schedule K question 2a is the six-digit business activity code.")
    answers.update({"2a": raw["2a"], "2b": _text("question 2b", raw["2b"]),
                    "2c": _text("question 2c", raw["2c"])})

    if raw["3"]:
        parent = raw.get("3_parent")
        if type(parent) is not dict or set(parent) != {"name", "ein"} or \
                type(parent["ein"]) is not str or not EIN.fullmatch(parent["ein"]):
            raise ScheduleKError("Question 3 Yes needs the parent's name and EIN (NN-NNNNNNN).")
        answers["3_parent"] = {"name": _text("question 3 parent", parent["name"]), "ein": parent["ein"]}
    elif "3_parent" in raw:
        raise ScheduleKError("Give the parent only when question 3 is Yes.")
    if raw["4a"]:
        attach.append("Schedule G (Form 1120) Part I")
    if raw["4b"]:
        attach.append("Schedule G (Form 1120) Part II")
    answers["5a"] = _owned("question 5a", raw["5a"], {"name", "ein", "country", "percent"})
    answers["5b"] = _owned("question 5b", raw["5b"], {"name", "ein", "country", "percent"})
    if raw["6"]:
        attach.append("Form 5452")
    seven = raw["7"]
    if seven is not None:
        if type(seven) is not dict or set(seven) != {"percent", "country", "forms_5472"} or \
                type(seven["forms_5472"]) is not int or seven["forms_5472"] < 0:
            raise ScheduleKError("Question 7 Yes needs percent, country and the number of Forms 5472.")
        seven = {"percent": _percent("question 7", seven["percent"], Decimal("25")),
                 "country": _text("question 7 country", seven["country"], 40),
                 "forms_5472": seven["forms_5472"]}
        if seven["forms_5472"]:
            attach.append(f"Form 5472 ({seven['forms_5472']})")
    answers["7"] = seven
    if raw["8"]:
        attach.append("Form 8281")
    answers["9"] = _amount("question 9 tax-exempt interest", raw["9"])
    holders = raw["10"]
    if holders is not None and (type(holders) is not int or not 1 <= holders <= 100):
        raise ScheduleKError("Question 10 is the number of shareholders from 1 to 100, or null if more.")
    answers["10"] = holders

    q12 = _amount("question 12 NOL carryover", raw["12"])
    if q12 < nol_deduction:
        raise ScheduleKError(f"Question 12 ({q12}) can't be less than the line 29a NOL deduction "
                             f"({nol_deduction}); it isn't reduced by line 29a.")
    if nol_carryover is not None and q12 != nol_carryover:
        raise ScheduleKError(f"Question 12 ({q12}) must equal the NOL carryovers into 2025 "
                             f"({nol_carryover}).")
    answers["12"] = q12

    if raw["14"]:
        if item_d is not None and item_d < UTP_ASSETS:
            raise ScheduleKError("Schedule UTP is required only with total assets of $10 million or more "
                                 f"(item D is {item_d}).")
        attach.append("Schedule UTP (Form 1120)")
    if raw["15a"]:
        if type(raw.get("15b")) is not bool:
            raise ScheduleKError("Question 15a Yes needs question 15b true or false.")
        answers["15b"] = raw["15b"]
    elif "15b" in raw:
        raise ScheduleKError("Skip question 15b when question 15a is No.")
    answers["21"] = None if raw["21"] is None else _amount("question 21", raw["21"])
    if j.get("1f", ZERO) > 0 and not raw["22"]:
        raise ScheduleKError("Schedule J line 1f base erosion minimum tax needs question 22 Yes.")
    if raw["22"]:
        attach.append("Form 8991")
    if raw["24a"] or raw["24b"] or raw["24c"]:
        attach.append("Form 8990")
    answers["25"] = None if raw["25"] is None else _amount("question 25", raw["25"])
    if raw["25"] is not None:
        attach.append("Form 8996")
    twenty_six = raw["26"]
    if twenty_six is not None:
        if type(twenty_six) is not dict or set(twenty_six) != {"vote", "value"}:
            raise ScheduleKError("Question 26 Yes needs the percentage by vote and by value.")
        twenty_six = {k: _percent(f"question 26 {k}", v, ZERO) for k, v in twenty_six.items()}
        if max(twenty_six.values()) <= 50:
            raise ScheduleKError("Question 26 Yes is for an ownership percentage greater than 50%.")
    answers["26"] = twenty_six
    if (raw["3"] or controlled_group_member) and not raw["28"]:
        raise ScheduleKError("A controlled group member (question 3 or a Form 3800 share) answers "
                             "question 28 Yes.")
    if raw["28"]:
        attach.append("Schedule O (Form 1120)")

    b, c = raw.get("29b"), raw.get("29c")
    if raw["29a"]:
        if type(b) is not bool:
            raise ScheduleKError("Question 29a Yes needs question 29b true or false.")
    elif "29b" in raw:
        raise ScheduleKError("Question 29a No skips to question 29c.")
    if b is True:
        if "29c" in raw:
            raise ScheduleKError("Question 29b Yes means Form 4626; skip question 29c.")
        form_4626 = True
    else:
        if type(c) is not bool:
            raise ScheduleKError("Answer question 29c true or false.")
        form_4626 = not c
    answers.update({"29b": b, "29c": c})
    if j.get("3", ZERO) > 0 and not form_4626:
        raise ScheduleKError("Schedule J line 3 corporate AMT needs Form 4626 (question 29).")
    if form_4626:
        attach.append("Form 4626")
    if raw["30a"] or raw["30b"] or raw["30c"]:
        attach.append("Form 7208")
    if raw["31"]:
        attach.append("Question 31 statement")
    return {"answers": answers, "attachments": attach}
