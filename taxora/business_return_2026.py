"""2026 Forms 1065 and 1120-S as one review set: every page computed, tied together and printed.

Each schedule is figured by taxora.business_2026 from reviewed entries; this module joins them (page 1 to Schedule K,
Schedule K to the K-1s, Schedule K to M-1, Schedule L to item F), lists what is still open, and fills the pinned 2026
official pages through their visually checked maps. An index page names every document in the set and every document
the entries call for that is not in it. Every page is stamped DRAFT - NOT FOR FILING: the 2026 instructions are not
posted, so no result here can be complete.

Not printed on official pages: Schedule K-1 (its 2026 PDF has no field map yet). The K-1 amounts are printed as a
labelled review statement, and the official form is listed as omitted.

Input (JSON, amounts as text): header, page1, schedule_b, schedule_k, k1s; schedule_l {beginning, ending},
schedule_m1, schedule_m2 unless the form says they are not required; optional types {"K.11": text}, tables
{"3a": rows}, statements {"page1.21": [[description, amount]], "L.13": [[description, beginning, ending]]},
representative {"pr": {...}, "di": {...}}, analysis {"2a": {"ii": amount}} (Form 1065 page 6),
payments {"28a", "28b", "form2220"; routing, account, account_type}. See examples/1065-return-2026-synthetic.json.

Usage: python -m taxora.business_return_2026 1065|1120s INPUT.json OUTPUT.pdf [--require-complete]
"""
import argparse
import json
import sys
from decimal import Decimal
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from textwrap import wrap

from pypdf import PdfReader, PdfWriter

from taxora import business_2026 as b
from taxora import field_map_generated as maps
from taxora import print_2026
from taxora.corporate_filing import _stamped_page
from taxora.money import money
from taxora.pdf_fill import fill_form
from taxora.print_set import text_page
from taxora.text_fit import width

from .diagnostics import refuse

ZERO = Decimal("0.00")
TITLES = {"1065": "Form 1065 (2026)", "1120s": "Form 1120-S (2026)"}
K1_TITLES = {"1065": "Schedule K-1 (Form 1065)", "1120s": "Schedule K-1 (Form 1120-S)"}
PARTS = {"header", "page1", "schedule_b", "schedule_k", "schedule_l", "schedule_m1", "schedule_m2", "k1s", "types",
         "tables", "statements", "representative", "analysis", "payments"}
HEADER_NEEDED = {"1065": ("name", "street", "city", "state", "zip", "ein", "activity", "product", "code", "started"),
                 "1120s": ("name", "street", "city", "state", "zip", "ein", "code", "incorporated", "election_date")}
COMPUTED_HEADER = ("total_assets", "k1_count", "shareholders")

# Schedule B lines that must be answered yes or no, and the follow-up each "yes" calls for.
QUESTIONS = {
    "1065": ("2a", "2b", "3a", "3b", "4", "5", "6", "7", "8", "9", "10a", "10b", "10c", "10d", "12", "14", "16a", "19",
             "20", "21", "22", "23", "24", "25", "27", "28", "29a", "29b", "30", "33"),
    "1120s": ("3", "4a", "4b", "5a", "5b", "6", "9", "10", "11", "12a", "13", "14a", "15a", "16"),
}
FOLLOW_UPS = {
    "1065": {"3a": "tables.3a", "3b": "tables.3b", "8": "8.country", "10a": "10a.date", "10d": "10d.amount",
             "14": "14.count", "16a": "16b", "22": "22.amount", "33": "33.amount"},
    "1120s": {"4a": "tables.4a", "4b": "tables.4b", "5a": "5a(i)", "5b": "5b(i)", "12a": "12b", "14a": "14b"},
}
# {question: document its "yes" calls for, as printed on the form}
YES_ATTACH = {
    "1065": {"2a": "Schedule B-1 (Form 1065)", "2b": "Schedule B-1 (Form 1065)", "24": "Form 8990", "25": "Form 8996",
             "29a": "Form 7208", "29b": "Form 7208", "33": "Schedule B-2 (Form 1065)",
             "10b": "Statement: section 743(b) basis adjustments", "10c": "Statement: section 734(b) basis adjustments",
             "10d": "Statement: substantial built-in loss or basis reduction"},
    "1120s": {"3": "Schedule B-1 (Form 1120-S)", "10": "Form 8990", "15a": "Form 8996"},
}
# {part.line: document a nonzero amount calls for, as printed on the form}. "statement" can be given in the input.
ATTACH = {
    "1065": {"page1.2": "Form 1125-A", "page1.4": "statement", "page1.5": "Schedule F (Form 1040)",
             "page1.6": "Form 4797", "page1.7": "statement", "page1.16a": "Form 4562 (if required)",
             "page1.20": "Form 7205", "page1.21": "statement", "page1.24": "Form 8697", "page1.25": "Form 8866",
             "page1.29": "Form 3800", "K.2": "Form 8825", "K.3b": "statement", "K.8": "Schedule D (Form 1065)",
             "K.9a": "Schedule D (Form 1065)", "K.9c": "statement", "K.10": "Form 4797", "K.12": "Form 4562",
             "K.15c": "Form 3468 (if applicable)", "K.17f": "statement", "K.20c": "statement",
             "L.6": "statement", "L.8": "statement", "L.13": "statement", "L.17": "statement", "L.20": "statement",
             "M1.2": "statement", "M1.4": "statement", "M1.6": "statement", "M1.7": "statement", "M2.4": "statement",
             "M2.7": "statement"},
    "1120s": {"page1.2": "Form 1125-A", "page1.4": "Form 4797", "page1.5": "statement", "page1.7": "Form 1125-E",
              "page1.14": "Form 4562", "page1.19": "Form 7205", "page1.20": "statement",
              "page1.23b": "Schedule D (Form 1120-S)", "page1.24c": "Form 4136", "page1.24d": "Form 3800",
              "K.2": "Form 8825", "K.3b": "statement", "K.7": "Schedule D (Form 1120-S)",
              "K.8a": "Schedule D (Form 1120-S)", "K.8c": "statement", "K.9": "Form 4797", "K.11": "Form 4562",
              "K.13c": "Form 3468 (if applicable)", "K.13f": "Form 6478", "K.15f": "statement", "K.17d": "statement",
              "L.6": "statement", "L.9": "statement", "L.14": "statement", "L.18": "statement", "L.21": "statement",
              "L.25": "statement", "M1.2": "statement", "M1.3": "statement", "M1.5": "statement",
              "M1.6": "statement"},
}
# Lines with a "Type:" blank on Schedule K.
TYPES = {"1065": ("11", "13d", "13e", "15d", "15e", "15f"), "1120s": ("10", "12d", "12e", "13d", "13e", "13g")}
# K-1 box -> Schedule K lines whose sum the K-1s must equal. Boxes with codes carry the sum of their codes.
K1_TIES = {
    "1065": {**{k: (k,) for k in ("1", "2", "4a", "4b", "4c", "5", "6a", "6b", "6c", "7", "8", "9a", "9b", "9c", "10",
                                  "11", "12", "21")},
             "3": ("3c",), "13": ("13a", "13b", "13c", "13d", "13e"), "14": ("14a", "14b", "14c"),
             "15": ("15a", "15b", "15c", "15d", "15e", "15f"), "17": ("17a", "17b", "17c", "17d", "17e", "17f"),
             "18": ("18a", "18b", "18c"), "19": ("19a", "19b"), "20": ("20a", "20b", "20c")},
    "1120s": {**{k: (k,) for k in ("1", "2", "4", "5a", "5b", "6", "7", "8a", "8b", "8c", "9", "10", "11")},
              "3": ("3c",), "12": ("12a", "12b", "12c", "12d", "12e"),
              "13": ("13a", "13b", "13c", "13d", "13e", "13f", "13g"),
              "15": ("15a", "15b", "15c", "15d", "15e", "15f"), "16": ("16a", "16b", "16c", "16d", "16e", "16f"),
              "17": ("17a", "17b", "17c", "17d")},
}
L_GROSS = {"1065": {"2a", "9a", "10a", "12a"}, "1120s": {"2a", "10a", "11a", "13a"}}
L_NET = {"1065": {"2b": "2a", "9b": "9a", "10b": "10a", "12b": "12a"},
         "1120s": {"2b": "2a", "10b": "10a", "11b": "11a", "13b": "13a"}}
M2_COLUMNS = {"2": "a", "3": "ad", "4": "a", "5": "ad"}          # unshaded cells; other rows use all four columns
COMPUTED = {"1065": {"1c", "3", "8", "16c", "22", "23", "28", "31", "32a"},
            "1120s": {"1c", "3", "6", "21", "22", "23c", "24z", "26", "27"},
            "K": {"1", "3c", "4c", "18"}, "M1": {"4", "5", "7", "8", "9"}, "M2": {"5", "6", "8", "9"}}


def _no(form, line, message, fix):
    return refuse(TITLES.get(form, "2026 business return"), line, message, fix)


def _k1_boxes(form, who, boxes):
    """Box totals: a coded box may be given as {code: amount}."""
    if type(boxes) is not dict:
        raise _no(form, "K-1", f"{who}: boxes must be amounts keyed by printed box.", "Give every Part III box.")
    return {k: str(sum((money(str(v)) for v in value.values()), ZERO)) if type(value) is dict else value
            for k, value in boxes.items()}


def _not_required(form, answers):
    """Whether Schedule B says Schedules L and M-1 (1065: and M-2) are not required."""
    if form == "1065":
        return all(answers.get(k) is True for k in ("4a", "4b", "4c", "4d"))
    return answers.get("11") is True


def _answer(form, answers, question):
    """True, False or None (not answered) for a yes/no question."""
    if form == "1065" and question == "4":
        four = [answers.get(k) for k in ("4a", "4b", "4c", "4d")]
        return False if False in four else True if all(v is True for v in four) else None
    value = answers.get(question)
    if type(value) is dict:
        return value["yes"]
    return value if type(value) is bool else None


def _schedules(form, q, parts):
    """Schedules L, M-1 and M-2, or a refusal naming the question that decides whether they are required."""
    answers = parts["schedule_b"]["lines"]
    excused = _not_required(form, answers)
    optional = ("schedule_l", "schedule_m1", "schedule_m2") if form == "1065" else ("schedule_l", "schedule_m1")
    missing = [p for p in ("schedule_l", "schedule_m1", "schedule_m2") if p not in q]
    for part in missing:
        name = {"schedule_l": "Schedule L", "schedule_m1": "Schedule M-1", "schedule_m2": "Schedule M-2"}[part]
        if part in optional and excused:
            continue
        why = (f"Schedule B question {'4' if form == '1065' else '11'} does not excuse it"
               if part in optional else "the form does not excuse it")
        raise _no(form, name, f"{name} is missing and {why}.", f"Enter {name}.")
    if "schedule_l" in q:
        sheet = q["schedule_l"]
        if type(sheet) is not dict or set(sheet) != {"beginning", "ending"}:
            raise _no(form, "Schedule L", "Schedule L needs beginning and ending.", "Give both balance columns.")
        make = b.form1065_schedule_l if form == "1065" else b.form1120s_schedule_l
        parts["schedule_l"] = make(sheet["beginning"], sheet["ending"], reviewed=True)
    if "schedule_m1" in q:
        make = b.form1065_schedule_m1 if form == "1065" else b.form1120s_schedule_m1
        parts["schedule_m1"] = make(q["schedule_m1"], reviewed=True, schedule_k=parts["schedule_k"])
    if "schedule_m2" in q:
        make = b.form1065_schedule_m2 if form == "1065" else b.form1120s_schedule_m2
        parts["schedule_m2"] = make(q["schedule_m2"], reviewed=True)
    if form == "1120s":
        ordinary = parts["page1"]["lines"]["22"]
        aaa = parts["schedule_m2"]["lines"]["a"]
        if (aaa["2"], aaa["4"]) != (max(ordinary, ZERO), max(-ordinary, ZERO)):
            raise _no(form, "M-2", f"Schedule M-2 column (a) lines 2 and 4 do not carry page 1 line 22, {ordinary}.",
                      "Enter ordinary income on line 2, or a loss as a positive amount on line 4.")


def _k1s(form, q, parts):
    """K-1 results by owner, tied box by box to Schedule K."""
    owners = q["k1s"]
    if type(owners) is not dict or not owners:
        raise _no(form, "K-1", "At least one Schedule K-1 is needed.", "Give k1s keyed by a unique owner id.")
    results = {}
    for who, entry in owners.items():
        if type(entry) is not dict or set(entry) - {"name", "boxes", "item_l"} or "boxes" not in entry:
            raise _no(form, "K-1", f"K-1 {who} takes name, boxes and item_l.", "Correct the K-1 entry.")
        boxes = _k1_boxes(form, who, entry["boxes"])
        if form == "1065":
            results[who] = b.form1065_k1(boxes, reviewed=True, item_l=entry.get("item_l"))
        elif "item_l" in entry:
            raise _no(form, "K-1", f"K-1 {who}: Form 1120-S has no item L.", "Leave item_l out.")
        else:
            results[who] = b.form1120s_k1(boxes, reviewed=True)
    k = parts["schedule_k"]["lines"]
    for box, lines in K1_TIES[form].items():
        total = sum((r["lines"][box] for r in results.values()), ZERO)
        want = sum((k[line] for line in lines), ZERO)
        if total != want:
            raise _no(form, box, f"K-1 box {box} adds to {total}, but Schedule K line {' + '.join(lines)} is {want}.",
                      "Correct the K-1 shares or Schedule K so they agree.")
    return results


def _analysis(form, q, parts):
    """Analysis line 2 by partner type, adding to line 1. {} when not given."""
    given = q.get("analysis") or {}
    if not given:
        return {}
    columns = ("i", "ii", "iii", "iv", "v", "vi")
    if form != "1065" or type(given) is not dict or set(given) - {"2a", "2b"} or any(
            type(row) is not dict or set(row) - set(columns) for row in given.values()):
        raise _no(form, "Analysis", "The Analysis takes lines 2a and 2b with columns i to vi, on Form 1065 only.",
                  "Correct the entries.")
    out = {f"{line}.{c}": money(str(v)) for line, row in given.items() for c, v in row.items()}
    want = parts["schedule_k"]["analysis"]["line1"]
    if sum(out.values(), ZERO) != want:
        raise _no(form, "Analysis", f"Analysis lines 2a and 2b add to {sum(out.values(), ZERO)}, not line 1, {want}.",
                  "Correct the amounts by partner type.")
    return out


def _payments(form, q, parts):
    """Overpayment split, direct deposit and the Form 2220 box."""
    given = q.get("payments") or {}
    allowed = {"routing", "account", "account_type"} | ({"28a", "28b", "form2220"} if form == "1120s" else set())
    if type(given) is not dict or set(given) - allowed:
        raise _no(form, "payments", "payments takes only: " + ", ".join(sorted(allowed)) + ".", "Correct the entries.")
    if given.get("account_type") not in (None, "checking", "savings") or type(given.get("form2220", False)) is not bool:
        raise _no(form, "payments", "account_type is checking or savings; form2220 is true or false.", "Correct it.")
    out = dict(given)
    if "28a" in given or "28b" in given:
        out |= {k: money(str(given.get(k, "0"))) for k in ("28a", "28b")}
        over = parts["page1"]["lines"]["27"]
        if min(out["28a"], out["28b"]) < 0 or out["28a"] + out["28b"] != over:
            raise _no(form, "28", f"Lines 28a and 28b must add to the line 27 overpayment, {over}.", "Correct the split.")
    return out


def _amounts(form, parts):
    """{"page1.2": amount, "K.2": ..., "M1.4": ...}; Schedule L as (beginning, ending); M-1 itemized lines as the
    amount beyond the printed examples."""
    out = {f"page1.{k}": v for k, v in parts["page1"]["lines"].items()}
    out |= {f"K.{k}": v for k, v in parts["schedule_k"]["lines"].items() if isinstance(v, Decimal)}
    if "schedule_l" in parts:
        sheet = parts["schedule_l"]["lines"]
        out |= {f"L.{k}": (sheet["beginning"][k], sheet["ending"][k]) for k in sheet["beginning"]}
    if "schedule_m1" in parts:
        lines = parts["schedule_m1"]["lines"]
        out |= {f"M1.{k}": lines.get(k + "_other", v) for k, v in lines.items() if not k.endswith("_other")}
    if "schedule_m2" in parts and form == "1065":
        out |= {f"M2.{k}": v for k, v in parts["schedule_m2"]["lines"].items()}
    return out


def _statements(form, q, amounts):
    """Checked statements: {key: [(description, amount, ...)]}, each adding to its line."""
    given = q.get("statements") or {}
    allowed = {k for k, doc in ATTACH[form].items() if doc == "statement"}
    out = {}
    for key, rows in given.items():
        if key not in allowed:
            raise _no(form, key, f"Line {key} does not take a statement.", "Use: " + ", ".join(sorted(allowed)) + ".")
        size = 3 if key.startswith("L.") else 2
        if type(rows) is not list or not rows or any(type(r) is not list or len(r) != size for r in rows):
            raise _no(form, key, f"Statement {key} needs rows of description and {size - 1} amount(s).",
                      "Correct the statement rows.")
        checked = []
        for row in rows:
            if type(row[0]) is not str or not row[0].strip():
                raise _no(form, key, f"Statement {key} has a row without a description.", "Describe every amount.")
            checked.append((row[0].strip(), *(money(str(v)) for v in row[1:])))
        want = amounts.get(key)
        if want is None:
            raise _no(form, key, f"Statement {key} belongs to a schedule that was not entered.", "Remove it.")
        want = want if isinstance(want, tuple) else (want,)
        got = tuple(sum((r[i + 1] for r in checked), ZERO) for i in range(size - 1))
        if got != want:
            raise _no(form, key, f"Statement {key} adds to {', '.join(map(str, got))}, not {', '.join(map(str, want))}.",
                      "Make the statement add to its line.")
        out[key] = checked
    return out


def _place(key):
    part, line = key.split(".", 1)
    names = {"page1": "page 1", "K": "Schedule K", "L": "Schedule L", "M1": "Schedule M-1", "M2": "Schedule M-2"}
    return f"{names[part]} line {line}"


def _open_items(form, q, parts):
    """What the preparer still has to answer, in plain words."""
    answers, header = parts["schedule_b"]["lines"], q["header"]
    out = [f"Header: {name} is missing" for name in HEADER_NEEDED[form] if not str(header.get(name) or "").strip()]
    tables = q.get("tables") or {}
    kinds = [k for k in (("1a", "1b", "1c", "1d", "1e", "1f") if form == "1065" else ("1a", "1b", "1c")) if answers.get(k)]
    if not kinds:
        out.append("Schedule B question 1 is not answered")
    if form == "1065" and not any(header.get(k) for k in ("cash", "accrual", "other_method")):
        out.append("Header item H: accounting method is missing")
    if form == "1120s":
        out += [f"Schedule B question {k} is not answered" for k in ("2a", "2b") if not answers.get(k)]
        if type(header.get("electing")) is not bool:
            out.append("Header item G: S election beginning this year is not answered")
    for question in QUESTIONS[form]:
        answer = _answer(form, answers, question)
        if answer is None:
            out.append(f"Schedule B question {question} is not answered")
        follow = FOLLOW_UPS[form].get(question)
        if answer and follow:
            table, _, sub = follow.partition(".")
            value = tables.get(sub) if table == "tables" else (
                answers[question].get(sub) if sub and type(answers[question]) is dict else answers.get(follow))
            if value in (None, "", []):
                out.append(f"Schedule B question {question} is yes: {follow} is missing")
    if form == "1065" and _answer(form, answers, "28") and not (answers.get("28a") and answers.get("28b")):
        out.append("Schedule B question 28 is yes: the percentages are missing")
    if form == "1065" and _answer(form, answers, "33") is False:
        person = (q.get("representative") or {}).get("pr") or {}
        out += [f"Partnership representative: {k} is missing" for k in ("first", "street", "city", "state", "zip", "phone")
                if not str(person.get(k) or "").strip()]
    if form == "1065" and not q.get("analysis") and parts["schedule_k"]["analysis"]["line1"]:
        out.append("Analysis of Net Income lines 2a and 2b (by partner type) are not entered")
    if form == "1120s" and parts["page1"]["lines"]["27"] and not {"28a", "28b"} & set(q.get("payments") or {}):
        out.append("Page 1 line 27 overpayment: lines 28a (credited) and 28b (refunded) are not entered")
    k = parts["schedule_k"]["lines"]
    types = q.get("types") or {}
    out += [f"Schedule K line {line}: the type is missing" for line in TYPES[form]
            if k[line] and not types.get("K." + line)]
    if form == "1065" and "schedule_l" in parts and "schedule_m2" in parts:
        sheet, m2 = parts["schedule_l"]["lines"], parts["schedule_m2"]["lines"]
        for name, have, want in (("beginning", m2["1"], sheet["beginning"]["21"]), ("ending", m2["9"], sheet["ending"]["21"])):
            if have != want:
                out.append(f"Schedule M-2 {name} capital {have} differs from Schedule L line 21, {want}: explain it")
    if form == "1065" and "schedule_m2" in parts:
        capital = [r["item_l"]["ending"] for r in parts["k1s"].values() if r.get("item_l")]
        if len(capital) != len(parts["k1s"]):
            out.append("K-1 item L is missing for at least one partner")
        elif sum(capital, ZERO) != parts["schedule_m2"]["lines"]["9"]:
            out.append("K-1 item L ending capital does not add to Schedule M-2 line 9")
    out += [f"K-1 {who}: the name is missing" for who, entry in q["k1s"].items() if not entry.get("name")]
    return out


def compute(form, q):
    """Every schedule of the return, tied together. Returns parts, statements, open_items and omitted documents."""
    if form not in TITLES:
        raise _no(form, "n/a", f"2026 return {form!r} is not built.", "Use 1065 or 1120s.")
    if type(q) is not dict or set(q) - PARTS:
        extra = sorted(set(q) - PARTS) if type(q) is dict else ["the input"]
        raise _no(form, "n/a", f"Unknown part(s): {', '.join(extra)}.", "Use only: " + ", ".join(sorted(PARTS)) + ".")
    needed = [p for p in ("header", "page1", "schedule_b", "schedule_k", "k1s") if type(q.get(p)) is not dict]
    if needed:
        raise _no(form, "n/a", f"Missing part(s): {', '.join(needed)}.", "Give each as named entries.")
    for part in ("types", "tables", "statements", "representative"):
        if type(q.get(part) or {}) is not dict:
            raise _no(form, part, f"{part} must be named entries.", "See the example input.")
    header_keys = {k[5:].split(".")[0] for k in maps.mapped_lines(form, 2026) if k.startswith("p1:h.")}
    bad = sorted(set(q["header"]) - header_keys) + sorted(set(q["header"]) & set(COMPUTED_HEADER))
    if bad:
        raise _no(form, "header", f"Header entries not used here: {', '.join(bad)}.",
                  "Leave out unknown entries; total assets and the K-1 count are figured.")
    people = q.get("representative") or {}
    if set(people) - {"pr", "di"} or any(type(p) is not dict for p in people.values()):
        raise _no(form, "representative", "representative takes pr and di, each with named entries.", "Correct it.")
    texts = {**q["header"], **(q.get("types") or {}), **{f"{w}.{k}": v for w, p in people.items() for k, v in p.items()}}
    wrong = sorted(k for k, v in texts.items() if type(v) not in (str, bool))
    if wrong:
        raise _no(form, wrong[0], f"These entries must be text: {', '.join(wrong)}.", "Correct the entries.")
    parts = {}
    if form == "1065":
        parts["page1"] = b.form1065_page1(q["page1"], reviewed=True)
        parts["schedule_b"] = b.form1065_schedule_b(q["schedule_b"], reviewed=True)
        parts["schedule_k"] = b.form1065_schedule_k(q["schedule_k"], reviewed=True, page1=parts["page1"])
    else:
        parts["page1"] = b.form1120s_page1(q["page1"], reviewed=True)
        parts["schedule_b"] = b.form1120s_schedule_b(q["schedule_b"], reviewed=True)
        parts["schedule_k"] = b.form1120s_schedule_k(q["schedule_k"], reviewed=True, page1=parts["page1"])
    _schedules(form, q, parts)
    parts["k1s"] = _k1s(form, q, parts)
    amounts = _amounts(form, parts)
    statements = _statements(form, q, amounts)

    omitted = {K1_TITLES[form]: ["one for each owner; the 2026 form has no checked field map yet"]}
    for key, document in ATTACH[form].items():
        value = amounts.get(key)
        if value is None or not any(value if isinstance(value, tuple) else (value,)) or key in statements:
            continue
        name = f"Statement for {_place(key)}" if document == "statement" else document
        omitted.setdefault(name, []).append(_place(key))
    answers = parts["schedule_b"]["lines"]
    analysis, payments = _analysis(form, q, parts), _payments(form, q, parts)
    for question, document in YES_ATTACH[form].items():
        if _answer(form, answers, question):
            omitted.setdefault(document, []).append(f"Schedule B question {question}")
    if form == "1065":
        for line, document in (("13a", "Form 8858"), ("15", "Form 8865"), ("17", "Form 5471")):
            if answers.get(line):
                omitted.setdefault(document, []).append(f"Schedule B line {line}")
        if type(answers.get("14")) is dict and answers["14"].get("count"):
            omitted.setdefault("Form 8805", []).append("Schedule B question 14")
    if q["header"].get("m3"):
        omitted.setdefault("Schedule M-3", []).append("header box")
        if form == "1065":
            omitted.setdefault("Schedule C (Form 1065)", []).append("header box")
    if payments.get("form2220"):
        omitted.setdefault("Form 2220", []).append("page 1 line 25")
    if parts["schedule_k"]["lines"].get("16a" if form == "1065" else "14a") is True:
        omitted.setdefault(f"Schedules K-2 and K-3 ({TITLES[form][:-7]})", []).append("Schedule K international box")
    return {"tax_year": 2026, "form": form, "parts": parts, "statements": statements, "analysis": analysis, "payments": payments,
            "open_items": _open_items(form, q, parts),
            "omitted": [{"document": k, "why": "; ".join(v)} for k, v in omitted.items()],
            "unverified": b.UNVERIFIED, "can_file": False, "can_efile": False}


def _text(value, *, parens=False):
    """1,234.56, with a loss in parentheses; ``parens`` is for boxes that print the parentheses themselves."""
    if parens:
        return f"{abs(value):,.2f}"
    return f"({-value:,.2f})" if value < 0 else f"{value:,.2f}"


def print_values(form, result, q):
    """{(page, map key): text} for every official page. Zero entries stay blank; figured totals always print."""
    parts, out = result["parts"], {}
    pages = {}
    for key in maps.mapped_lines(form, 2026):
        page, _, line = key.partition(":")
        pages[line] = int(page[1:])

    def put(key, text):
        if key not in pages:
            raise _no(form, key, f"{key} has no box on the 2026 form.", "Remove the entry.")
        out[(pages[key], key)] = text

    def amount(key, value, computed, parens=False):
        if value or computed:
            put(key, _text(value, parens=parens))

    for key, value in q["header"].items():
        if f"h.{key}.yes" in pages:
            if type(value) is not bool:
                raise _no(form, key, f"Header {key} must be true or false.", "Answer yes or no.")
            put(f"h.{key}.{'yes' if value else 'no'}", "X")
        elif type(value) is bool:
            if value:
                put("h." + key, "X")
        elif str(value).strip():
            put("h." + key, str(value).strip())
    put("h.k1_count" if form == "1065" else "h.shareholders", str(len(parts["k1s"])))
    if "schedule_l" in parts:
        put("h.total_assets", _text(parts["schedule_l"]["lines"]["ending"]["14" if form == "1065" else "15"]))
    for line, value in parts["page1"]["lines"].items():
        amount(line, value, line in COMPUTED[form])

    payments, direct = result["payments"], {"1065": ("32b", "32d", "32c"), "1120s": ("28c", "28e", "28d")}[form]
    for key, text in payments.items():
        if key in ("28a", "28b"):
            amount(key, text, False)
        elif key == "form2220":
            if text:
                put("25.form2220", "X")
        elif key == "account_type":
            put(f"{direct[2]}.{text}", "X")
        else:
            put(direct[0] if key == "routing" else direct[1], str(text))

    for line, value in parts["schedule_b"]["lines"].items():
        if form == "1065" and line in ("4a", "4b", "4c", "4d"):
            continue
        if type(value) is dict:
            value = dict(value)
            put(f"B.{line}.{'yes' if value.pop('yes') else 'no'}", "X")
            for sub, entry in value.items():
                if isinstance(entry, Decimal):
                    amount(f"B.{line}.{sub}", entry, False, parens=sub == "negative")
                else:
                    put(f"B.{line}.{sub}", str(entry))
        elif type(value) is bool and f"B.{line}.yes" in pages:
            put(f"B.{line}.{'yes' if value else 'no'}", "X")
        elif type(value) is bool:
            if value and f"B.{line}" in pages:
                put("B." + line, "X")
        elif isinstance(value, Decimal) and line not in ("28a", "28b"):
            amount("B." + line, value, False)
        elif line == "1c":
            put("B.1c", "X")
            put("B.1c.text", str(value))
        elif value not in (None, ""):
            put("B." + line, str(value))
    four = _answer(form, parts["schedule_b"]["lines"], "4") if form == "1065" else None
    if four is not None:
        put(f"B.4.{'yes' if four else 'no'}", "X")
    for table, rows in (q.get("tables") or {}).items():
        columns = sum(1 for key in pages if key.startswith(f"B.{table}.1."))
        room = sum(1 for key in pages if key.startswith(f"B.{table}.") and key.endswith(".1"))
        if not columns or type(rows) is not list or len(rows) > room or any(
                type(r) is not list or len(r) != columns for r in rows):
            raise _no(form, table, f"Table {table} takes up to {room} rows of {columns} entries.",
                      "Correct the rows; a longer list needs an attached statement.")
        for i, row in enumerate(rows, 1):
            for j, text in enumerate(row, 1):
                if str(text).strip():
                    put(f"B.{table}.{i}.{j}", str(text).strip())
    for who, person in (q.get("representative") or {}).items():
        for key, text in person.items():
            put(f"{who}.{key}", str(text))

    for line, value in parts["schedule_k"]["lines"].items():
        if type(value) is bool:
            if value:
                put("K." + line, "X")
        elif line not in ("20c", "17d") or form == "1065" and line == "17d":     # shaded: goes on a statement
            amount("K." + line, value, line in COMPUTED["K"])
    for key, text in (q.get("types") or {}).items():
        if f"{key}.type" not in pages:
            raise _no(form, key, f"{key} has no Type blank.", "Use the Schedule K lines that print Type.")
        put(f"{key}.type", str(text))
    if form == "1065":
        put("A.1", _text(parts["schedule_k"]["analysis"]["line1"]))
        for key, value in result["analysis"].items():
            amount("A." + key, value, False)
    for period, (left, right) in (("beginning", "ab"), ("ending", "cd")) if "schedule_l" in parts else ():
        sheet = parts["schedule_l"]["lines"][period]
        for line, value in sheet.items():
            if line in L_GROSS[form]:
                amount(f"L.{line}.{left}", value, False)
            elif line in L_NET[form]:
                gross = sheet[L_NET[form][line]]
                amount(f"L.{line}.{left}", value, False, parens=True)
                amount(f"L.{line}.{right}", gross - value, bool(gross))
            else:
                amount(f"L.{line}.{right}", value, line in ("14", "22") if form == "1065" else line in ("15", "27"),
                       parens=form == "1120s" and line == "26")
    if "schedule_m1" in parts:
        for line, value in parts["schedule_m1"]["lines"].items():
            if not line.endswith("_other"):
                amount("M1." + line, value, line in COMPUTED["M1"])
    if "schedule_m2" in parts and form == "1065":
        for line, value in parts["schedule_m2"]["lines"].items():
            amount("M2." + line, value, line in COMPUTED["M2"])
    elif "schedule_m2" in parts:
        for column, lines in parts["schedule_m2"]["lines"].items():
            for line, value in lines.items():
                if column in M2_COLUMNS.get(line, "abcd"):
                    amount(f"M2.{line}.{column}", value, line in ("6", "8"), parens=line in ("4", "5"))
                elif value:
                    raise _no(form, f"M-2 line {line}", f"Schedule M-2 line {line} column ({column}) is shaded.",
                              "Move the amount to a column that is open on the form.")
    for key in result["statements"]:
        box = {"M1.3": "M1.3b"}.get(key, key) + ".text"
        if box in pages:
            put(box, "See statement")
    return out


def _check_fit(form, template, values):
    """Refuse text that would run out of its box, by the widget widths of the official page."""
    data = maps._load(form, 2026)
    wanted = {data["mapped"][f"p{page}:{key}"]: (key, text) for (page, key), text in values.items() if text != "X"}
    for page in PdfReader(str(template)).pages:
        for item in page.get("/Annots") or ():
            widget = item.get_object()
            names, node = [], widget
            while node is not None:
                if node.get("/T") is not None:
                    names.append(str(node["/T"]))
                node = node["/Parent"].get_object() if "/Parent" in node else None
            key, text = wanted.get(".".join(reversed(names)), (None, ""))
            left, _, right, _ = (float(v) for v in widget["/Rect"])
            if key and width(text, 9) > right - left - 2:
                raise _no(form, key, f"{key.removeprefix('h.')}: {text!r} is too long for its box.",
                          "Shorten it; the full text can go on a statement.")


def _pages(lines):
    """Text pages for any number of lines, wrapped so nothing runs off the sheet."""
    flat = [part for line in lines[1:] for part in (wrap(line, 88, subsequent_indent="      ") or [""])]
    flat = [line.encode("latin-1", "replace").decode("latin-1") for line in flat]
    return [text_page([lines[0], *flat[i:i + 34]]) for i in range(0, max(len(flat), 1), 34)]


def _k1_lines(form, q, result):
    out = [f"2026 {K1_TITLES[form]} AMOUNTS - REVIEW STATEMENT",
           "These are not the official Schedules K-1. Prepare the official forms before filing."]
    for who, k1 in result["parts"]["k1s"].items():
        entry = q["k1s"][who]
        out += ["", f"{entry.get('name') or who}"]
        for box, value in k1["lines"].items():
            given = entry["boxes"].get(box)
            if value or type(given) is dict:
                codes = "; ".join(f"code {c} {_text(money(str(v)))}" for c, v in given.items()) if type(given) is dict else ""
                out.append(f"   Box {box}: {codes or _text(value)}")
        if k1.get("item_l"):
            item = k1["item_l"]
            out.append("   Item L: beginning " + _text(item["beginning"]) + ", ending " + _text(item["ending"]))
    return out


def _statement_lines(result):
    out = ["2026 STATEMENTS"]
    for key, rows in result["statements"].items():
        out += ["", _place(key) + (" (beginning, ending)" if key.startswith("L.") else "")]
        out += ["   " + row[0] + "   " + "   ".join(_text(v) for v in row[1:]) for row in rows]
    return out


def build_pdf(form, q, folder=None, *, require_complete=False):
    """(pdf_bytes, manifest): index page, official pages, K-1 review statement and statements, all stamped."""
    folder = Path(folder or print_2026.REFERENCE_DIR)
    result = compute(form, q)
    missing = [f"{row['document']} ({row['why']})" for row in result["omitted"]] + result["open_items"]
    if require_complete and missing:
        raise _no(form, "package", "The set is not complete: " + "; ".join(missing) + ".",
                  "Add each item, or build the review copy without requiring a complete set.")
    values = print_values(form, result, q)
    print_2026.require_printable(form, folder)
    template = folder / print_2026.PRINT_FORMS_2026[form]
    _check_fit(form, template, values)

    sections = [(TITLES[form], list(PdfReader(BytesIO(fill_form(form, 2026, template, values))).pages)),
                (K1_TITLES[form] + " amounts (review statement)", _pages(_k1_lines(form, q, result)))]
    if result["statements"]:
        sections.append(("Statements", _pages(_statement_lines(result))))

    def index(lead):
        lines = [f"2026 {TITLES[form][:-7]} REVIEW COPY - NOT FOR FILING",
                 f"{q['header'].get('name', '')}   EIN {q['header'].get('ein', '')}",
                 "The 2026 instructions are not posted. Supporting amounts are entries, not recomputed here.",
                 "", "In this set:"]
        rows, page = [], lead + 1
        for name, made in sections:
            rows.append({"document": name, "first_page": page, "last_page": page + len(made) - 1})
            page += len(made)
        lines += [f"   {r['document']}, pages {r['first_page']}-{r['last_page']}" for r in rows]
        lines += ["", "Not in this set. Attach each one that applies:"]
        lines += [f"   {r['document']}: {r['why']}" for r in result["omitted"]]
        lines += ["", "Still open:"] + ([f"   {item}" for item in result["open_items"]] or ["   nothing found"])
        return _pages(lines), rows

    lead = len(index(1)[0])
    front, included = index(lead)
    writer = PdfWriter()
    for page in [*front, *(p for _, made in sections for p in made)]:
        writer.add_page(page).merge_page(_stamped_page(page.mediabox.width, page.mediabox.height))
    out = BytesIO()
    writer.write(out)
    return out.getvalue(), {"form": form, "year": 2026, "review_copy": True, "pages": len(writer.pages),
                            "included": included, "omitted": result["omitted"], "open_items": result["open_items"],
                            "template_sha256": sha256(template.read_bytes()).hexdigest()}


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m taxora.business_return_2026", description=__doc__.splitlines()[0])
    parser.add_argument("form", choices=sorted(TITLES))
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--require-complete", action="store_true", help="refuse a set with anything missing or open")
    args = parser.parse_args(argv)
    try:
        if args.output.resolve() == args.input.resolve():
            raise ValueError("The output file is the input file.")
        pdf, manifest = build_pdf(args.form, json.loads(args.input.read_text(encoding="utf-8")),
                                  require_complete=args.require_complete)
        args.output.write_bytes(pdf)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, ArithmeticError) as exc:
        print(f"Cannot continue: {exc}", file=sys.stderr)
        return 2
    print(f"Review copy written to {args.output}: {manifest['pages']} pages, {len(manifest['omitted'])} document(s) not "
          f"in the set, {len(manifest['open_items'])} open item(s). Not for filing.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
