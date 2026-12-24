"""Form 1120-S (2025) Schedule B, Other Information.

Sources: the 2025 Form 1120-S pages 2-3 (references/federal/irs/2025/f1120s--2025.pdf) and the
Instructions for Form 1120-S (2025), "Schedule B. Other Information" (page 23).

Figured here rather than answered by the caller:
- Question 3 (any shareholder a disregarded entity, a trust, an estate, or a nominee or similar
  person at any time during the year): Yes when any K-1 item F3 isn't an individual. A Yes calls
  for Schedule B-1.
- Questions 4a and 4b: Yes when rows (i)-(v) are given.
- Questions 5a and 5b: Yes when lines (i) and (ii) are given.
- Question 10: Yes when any of 10a, 10b or 10c is true; a Yes calls for Form 8990.
- Question 11: Yes when total receipts (the instructions' list, the same as the $500,000 Form 1125-E
  test) are under $250,000 and total assets at year end (item F) are under $250,000; a Yes means
  Schedules L and M-1 aren't required.
- Question 14b: asked only after a Yes to 14a ("Otherwise, check the No box for question 14a and
  skip question 14b").
- Questions 12 and 15: Yes when an amount is given. Question 12 disregards PPP loan forgiveness.
"""
import re
from decimal import Decimal

from taxora.individual_payroll import WorkpaperError, guided
from taxora.money import money

ZERO = Decimal("0")
LIMIT_11 = Decimal("250000")
METHODS = {"cash", "accrual"}
KEYS = {"1", "2a", "2b", "4a", "4b", "5a", "5b", "6", "7", "8", "9", "10", "12", "13", "14a", "14b", "15", "16"}
ROW_4A = {"name", "ein", "country", "percent", "qsub_date"}
ROW_4B = {"name", "ein", "entity_type", "country", "max_percent"}
PCT = re.compile(r"\d{1,3}(\.\d{1,4})?")
DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


def _yn(answers, key):
    if type(answers[key]) is not bool:
        raise guided("Schedule B (Form 1120-S)", f"question {key}",
            f"Schedule B question {key} needs Yes (true) or No (false).",
            f"Set question {key} to true (Yes) or false (No).")
    return answers[key]


def _text(value, label):
    if type(value) is not str or not value.strip() or len(value) > 200:
        raise guided("Schedule B (Form 1120-S)", label,
            f"Schedule B {label} needs an entry.",
            f"Enter {label} as 1 to 200 characters.")
    return value.strip()


def _pct(value, label):
    if type(value) is not str or not PCT.fullmatch(value) or Decimal(value) > 100:
        raise guided("Schedule B (Form 1120-S)", label,
            f"Schedule B {label} needs a percentage from 0 to 100.",
            f"Enter {label} as a percentage string from 0 to 100 with at most four decimals.")
    return Decimal(value)


def _amount(value, label):
    if value is None:
        return None
    try:
        amount = money(value)
    except (TypeError, ValueError) as exc:
        raise guided("Schedule B (Form 1120-S)", label,
            f"Schedule B {label}: {exc}",
            f"Enter {label} as a dollar amount, or null.") from None
    if amount < ZERO:
        raise guided("Schedule B (Form 1120-S)", label,
            f"Schedule B {label} can't be negative.",
            f"Enter zero or a positive amount for {label}.")
    return amount


def _shares(value, label):
    if type(value) is not int or isinstance(value, bool) or value < 0:
        raise guided("Schedule B (Form 1120-S)", label,
            f"Schedule B {label} needs a whole number of shares.",
            f"Enter {label} as a whole number, 0 or more.")
    return value


def _rows(answers, key, fields):
    rows = answers[key]
    if type(rows) is not list:
        raise guided("Schedule B (Form 1120-S)", f"question {key}",
            f"Schedule B question {key} needs a list of rows (empty for No).",
            f"Give question {key} a list of rows, or an empty list for No.")
    out = []
    for i, row in enumerate(rows, 1):
        if type(row) is not dict or set(row) != fields:
            raise guided("Schedule B (Form 1120-S)", f"question {key}",
                f"Schedule B question {key} row {i} needs {', '.join(sorted(fields))}.",
                f"Give question {key} row {i} exactly these fields: {', '.join(sorted(fields))}.")
        if row["ein"] is not None and (type(row["ein"]) is not str or not row["ein"].strip()):
            raise guided("Schedule B (Form 1120-S)", f"question {key}",
                f"Schedule B question {key} row {i} column (ii) takes the EIN, or null if none.",
                f"Enter the EIN for question {key} row {i}, or null.")
        out.append(row)
    return out


def compute(answers, *, shareholder_kinds, total_receipts, total_assets, end_shares, tax_year=2025):
    """Return the Schedule B model and its open items.

    shareholder_kinds: K-1 item F3 for each shareholder; total_receipts: the question 11 total;
    total_assets: item F (Schedule L line 15, column (d)); end_shares: K-1 item D at year end.

    Tax year 2024 uses the printed 2024 Form 1120-S Schedule B (pages 2-3): the
    questions and arithmetic are the same as 2025, except question 15 reads
    "Is the corporation attaching Form 8996 to certify as a Qualified Opportunity
    Fund?" and there is no reserved question 17. Both read "Yes" when the
    corporation attaches Form 8996 with the amount from line 15.
    """
    if type(tax_year) is not int or tax_year not in (2024, 2025):
        raise guided("Schedule B (Form 1120-S)", "tax year",
            "Form 1120-S Schedule B supports tax years 2024 and 2025.",
            "Set tax_year to 2024 or 2025.")
    if type(answers) is not dict or set(answers) != KEYS:
        raise guided("Schedule B (Form 1120-S)", "questions",
            f"schedule_b needs exactly questions {', '.join(sorted(KEYS, key=_order))}.",
            f"Give schedule_b exactly these question keys: {', '.join(sorted(KEYS, key=_order))}.")
    out, open_items = {}, []

    method = answers["1"]
    if type(method) is str and method in METHODS:
        out["1"] = method
    elif type(method) is dict and set(method) == {"other"}:
        out["1"] = {"other": _text(method["other"], "question 1c (other method)")}
    else:
        raise guided("Schedule B (Form 1120-S)", "1",
            "Schedule B question 1 needs cash, accrual or {\"other\": description}.",
            "Set question 1 to \"cash\", \"accrual\" or {\"other\": \"description\"}.")
    out["2a"] = _text(answers["2a"], "item 2a (business activity)")
    out["2b"] = _text(answers["2b"], "item 2b (product or service)")

    out["3"] = any(kind != "individual" for kind in shareholder_kinds)
    if out["3"]:
        open_items.append("Schedule B question 3 is Yes (a shareholder isn't an individual), so attach "
                          "Schedule B-1 (the Form 1120-S return fills it from K-1 items F2 and F3).")

    rows_a = []
    for i, row in enumerate(_rows(answers, "4a", ROW_4A), 1):
        percent = _pct(row["percent"], f"question 4a row {i} column (iv)")
        qsub = row["qsub_date"]
        if qsub is not None and (percent != 100 or type(qsub) is not str or not DATE.fullmatch(qsub)):
            raise guided("Schedule B (Form 1120-S)", "4a",
                f"Schedule B question 4a row {i} column (v) takes a QSub election date "
                "(YYYY-MM-DD) only when column (iv) is 100%.",
                f"Set row {i} qsub_date to null, or give a YYYY-MM-DD date with percent 100.")
        rows_a.append({"name": _text(row["name"], f"question 4a row {i} name"), "ein": row["ein"],
                       "country": _text(row["country"], f"question 4a row {i} country"),
                       "percent": percent, "qsub_date": qsub})
    rows_b = []
    for i, row in enumerate(_rows(answers, "4b", ROW_4B), 1):
        rows_b.append({"name": _text(row["name"], f"question 4b row {i} name"), "ein": row["ein"],
                       "entity_type": _text(row["entity_type"], f"question 4b row {i} type of entity"),
                       "country": _text(row["country"], f"question 4b row {i} country"),
                       "max_percent": _pct(row["max_percent"], f"question 4b row {i} column (v)")})
    out["4a"], out["4a_rows"] = bool(rows_a), rows_a
    out["4b"], out["4b_rows"] = bool(rows_b), rows_b

    for key, fields in (("5a", ("restricted", "non_restricted")), ("5b", ("outstanding", "if_executed"))):
        value = answers[key]
        if value is None:
            out[key] = False
            continue
        if type(value) is not dict or set(value) != set(fields):
            raise guided("Schedule B (Form 1120-S)", f"question {key}",
                f"Schedule B question {key} needs {' and '.join(fields)} (or null for No).",
                f"Set question {key} to null for No, or give exactly {' and '.join(fields)}.")
        out[key] = True
        out[key + "_lines"] = {f: _shares(value[f], f"question {key} {f}") for f in fields}
    if out["5b"]:
        lines = out["5b_lines"]
        if lines["if_executed"] < lines["outstanding"]:
            raise guided("Schedule B (Form 1120-S)", "5b",
                "Schedule B question 5b(ii) can't be less than 5b(i).",
                "Correct 5b so that line (ii) is at least line (i).")
        if lines["outstanding"] != end_shares:
            open_items.append(f"Schedule B question 5b(i) ({lines['outstanding']:,} shares) doesn't equal the "
                              f"shares outstanding at year end on the K-1s, item D ({end_shares:,}).")

    for key in ("6", "7", "9", "13", "16"):
        out[key] = _yn(answers, key)
    out["8"] = _amount(answers["8"], "item 8 (net unrealized built-in gain)")

    ten = answers["10"]
    if type(ten) is not dict or set(ten) != {"a", "b", "c"} or any(type(v) is not bool for v in ten.values()):
        raise guided("Schedule B (Form 1120-S)", "10",
            "Schedule B question 10 needs a, b and c as Yes (true) or No (false).",
            "Set question 10 a, b and c each to true or false.")
    out["10_parts"] = dict(ten)
    out["10"] = any(ten.values())
    if out["10"]:
        open_items.append("Schedule B question 10 is Yes, so complete and attach Form 8990.")

    receipts, assets = Decimal(total_receipts), Decimal(total_assets)
    out["11"] = receipts < LIMIT_11 and assets < LIMIT_11
    out["11_parts"] = {"a": receipts < LIMIT_11, "b": assets < LIMIT_11, "total_receipts": receipts,
                       "total_assets": assets}

    out["12_amount"] = _amount(answers["12"], "question 12 (principal reduction)")
    out["12"] = out["12_amount"] is not None
    out["14a"] = _yn(answers, "14a")
    if out["14a"]:
        out["14b"] = _yn(answers, "14b")
        if not out["14b"]:
            open_items.append("Schedule B question 14b is No: the corporation made payments that call for "
                              "Forms 1099 and doesn't plan to file them.")
    elif answers["14b"] is not None:
        raise guided("Schedule B (Form 1120-S)", "14b",
            "Schedule B question 14b is skipped after a No to 14a; give null.",
            "Set question 14b to null, or change 14a to Yes if that is the fact.")
    else:
        out["14b"] = None
    out["15_amount"] = _amount(answers["15"], "question 15 (Form 8996 line 15)")
    out["15"] = out["15_amount"] is not None
    if out["15"]:
        open_items.append("Schedule B question 15 is Yes, so attach Form 8996.")
    return out, open_items


def _order(key):
    m = re.match(r"(\d+)(\w*)", key)
    return int(m.group(1)), m.group(2)
