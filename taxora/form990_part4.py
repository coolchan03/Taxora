"""Form 990 (2025) Part IV Checklist of Required Schedules: which schedules a return needs.

Source (pinned, verified against data/irs-2025-pdf-sha256.json): f990--2025.pdf Part IV lines
1-38 (the "If Yes, complete Schedule ..." text of each line).

Lines whose Yes/No follows from amounts on Parts VIII, IX and X are derived here from entered
amounts (lines 9 partly, 11a-11e, 15-19, 21, 22, 26); every other line needs an explicit answer.
A line that needs an answer and has none is refused. Sub-questions (20b, 24b-24d, 35b) are only
asked when their parent is Yes.

Derived thresholds, as printed:
  11a: amount in Part X line 10; 11b/11c/11d: Part X line 12/13/15 is 5% or more of line 16;
  11e: amount in Part X line 25; 15: more than $5,000 to any one foreign organization (answered when the total is over $5,000); 16: more than $5,000; 17 and 18 and 19: more than
  $15,000; 21: more than $5,000 to any one domestic organization or government (answered when the total is over
  $5,000); 22: more than $5,000; 26: any amount on Part X line 5 or 22.

Returns {"answers": {line: bool}, "schedules": [(schedule, parts)], "optional": [...]}.
Schedule O is always listed (line 38: all Form 990 filers complete it). Not built: the Part IV
instructions for Schedule B (line 2), the line 9 custodial test beyond Part X line 21, and the
completion of the schedules themselves.
"""
from decimal import Decimal

from taxora.money import money

ZERO = Decimal("0.00")
FIVE_PERCENT = Decimal("0.05")

ANSWER_LINES = ("1", "2", "3", "4", "5", "6", "7", "8", "9_custodian_or_credit_counseling", "10", "11f", "12a", "12b", "13", "14a",
                "14b", "20a", "23", "24a", "25a", "25b", "27", "28a", "28b", "28c", "29", "30",
                "31", "32", "33", "34", "35a", "36", "37", "38")
SUB_QUESTIONS = {"20b": "20a", "24b": "24a", "24c": "24a", "24d": "24a", "35b": "35a"}

# line -> (schedule, parts)
SCHEDULE_FOR = {
    "1": ("A", ""), "2": ("B", ""), "3": ("C", "Part I"), "4": ("C", "Part II"),
    "5": ("C", "Part III"), "6": ("D", "Part I"), "7": ("D", "Part II"), "8": ("D", "Part III"),
    "9": ("D", "Part IV"), "10": ("D", "Part V"), "11a": ("D", "Part VI"),
    "11b": ("D", "Part VII"), "11c": ("D", "Part VIII"), "11d": ("D", "Part IX"),
    "11e": ("D", "Part X"), "11f": ("D", "Part X"), "12a": ("D", "Parts XI and XII"),
    "13": ("E", ""), "14b": ("F", "Parts I and IV"), "15": ("F", "Parts II and IV"),
    "16": ("F", "Parts III and IV"), "17": ("G", "Part I"), "18": ("G", "Part II"),
    "19": ("G", "Part III"), "20a": ("H", ""), "21": ("I", "Parts I and II"),
    "22": ("I", "Parts I and III"), "23": ("J", ""), "24a": ("K", ""),
    "25a": ("L", "Part I"), "25b": ("L", "Part I"), "26": ("L", "Part II"),
    "27": ("L", "Part III"), "28a": ("L", "Part IV"), "28b": ("L", "Part IV"),
    "28c": ("L", "Part IV"), "29": ("M", ""), "30": ("M", ""), "31": ("N", "Part I"),
    "32": ("N", "Part II"), "33": ("R", "Part I"), "34": ("R", "Part II, III or IV and Part V line 1"),
    "35b": ("R", "Part V line 2"), "36": ("R", "Part V line 2"), "37": ("R", "Part VI"),
}


def _amt(label, value):
    if value is None:
        raise ValueError(f"Missing Form 990 Part IV amount: {label}; enter 0.00 if none.")
    amount = money(value if isinstance(value, str) else str(value))
    if amount < ZERO:
        raise ValueError(f"Form 990 Part IV {label} can't be negative.")
    return amount


def part4(*, answers, amounts, reviewed):
    """answers: {line: bool} for ANSWER_LINES (and sub-questions when asked).

    amounts: Part X (column B) lines "5", "10", "12", "13", "15", "16", "21", "22", "25",
    Part VIII "1c", "8a", "9a", Part IX column A "1", "2", "3_foreign_orgs",
    "3_foreign_individuals", "6", "11e".
    """
    if reviewed is not True:
        raise ValueError("Form 990 Part IV requires an explicitly reviewed input set.")
    for line in ANSWER_LINES:
        if not isinstance(answers.get(line), bool):
            raise ValueError(f"Form 990 Part IV line {line} needs an explicit Yes or No answer.")
    out = {line: answers[line] for line in ANSWER_LINES}
    custodian = out.pop("9_custodian_or_credit_counseling")
    for sub, parent in SUB_QUESTIONS.items():
        given = answers.get(sub)
        if out[parent]:
            if not isinstance(given, bool):
                raise ValueError(f"Form 990 Part IV line {sub} needs an answer: line {parent} is Yes.")
            out[sub] = given
        elif given is not None:
            raise ValueError(f"Form 990 Part IV line {sub} is skipped when line {parent} is No.")

    a = {k: _amt(k, amounts.get(k)) for k in
         ("5", "10", "12", "13", "15", "16", "21", "22", "25", "1c", "8a", "9a", "1", "2",
          "3_foreign_orgs", "3_foreign_individuals", "6", "11e")}
    assets = a["16"]
    five = FIVE_PERCENT * assets
    out["9"] = a["21"] > 0 or custodian
    out["11a"] = a["10"] > 0
    out["11b"] = assets > 0 and a["12"] >= five and a["12"] > 0
    out["11c"] = assets > 0 and a["13"] >= five and a["13"] > 0
    out["11d"] = assets > 0 and a["15"] >= five and a["15"] > 0
    out["11e"] = a["25"] > 0
    # Lines 15 and 21 test each recipient ("more than $5,000 ... to any foreign organization"; i990 line 21: two
    # $4,000 grants are No), so a total over $5,000 needs the reviewer's answer and a total of $5,000 or less is No.
    for line, key in (("15", "3_foreign_orgs"), ("21", "1")):
        if a[key] > Decimal("5000"):
            if not isinstance(answers.get(line), bool):
                raise ValueError(f"Form 990 Part IV line {line}: grants total more than $5,000, so answer whether any "
                                 "one recipient got more than $5,000.")
            out[line] = answers[line]
        elif answers.get(line) is True:
            raise ValueError(f"Form 990 Part IV line {line} can't be Yes: the grants total $5,000 or less.")
        else:
            out[line] = False
    out["16"] = a["3_foreign_individuals"] > Decimal("5000")
    out["17"] = a["6"] + a["11e"] > Decimal("15000")
    out["18"] = a["1c"] + a["8a"] > Decimal("15000")
    out["19"] = a["9a"] > Decimal("15000")
    out["22"] = a["2"] > Decimal("5000")
    out["26"] = a["5"] > 0 or a["22"] > 0

    schedules = []
    for line, (sched, parts) in SCHEDULE_FOR.items():
        if out.get(line) is True:
            schedules.append({"line": line, "schedule": sched, "parts": parts})
    schedules.append({"line": "38", "schedule": "O", "parts": "all Form 990 filers"})
    optional = []
    if out["12b"] and not out["12a"]:
        optional.append({"line": "12b", "schedule": "D", "parts": "Parts XI and XII (optional)"})
    return {"answers": out, "schedules": schedules, "optional": optional}
