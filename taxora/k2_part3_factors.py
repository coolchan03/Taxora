"""Schedule K-2 (Form 1065) 2025 Part III Sections 1, 2, 3 and 5, with each partner's
Schedule K-3 share.

Sources (pinned, verified against data/irs-2025-pdf-sha256.json):
- Schedule K-2 (Form 1065) 2025, pages 5-8 Part III:
  Section 1 R&E expenses apportionment factors: line 1 gross receipts by SIC code (rows A-F),
    line 2A R&E for activity performed in the United States and line 2B outside the United
    States (rows (i)-(iii) each), columns (a) U.S. source, (b) foreign branch category income,
    (c) passive category income, (d) general category income, (e) other category income
    (category code), (f) sourced by partner and (g) total. The R&E in line 2A and 2B must add
    up to the Part II line 32 R&E expenses total.
  Section 2 interest expense apportionment factors: lines 1-5, 6a-6d, 7 and 8; line 6a =
    lines 1 + 2 - (lines 3 + 4 + 5); lines 6b, 6c and 6d are parts of line 6a and cannot
    exceed it; columns (a)-(f) are entered and (g) total is the sum of (a)-(f).
  Section 3 FDII deduction apportionment factors: lines 1-4; columns (a)-(e) are entered and
    (f) total is the sum of (a)-(e).
  Section 5 other tax information: line 1 section 743(b) positive income adjustment and line
    2 section 743(b) negative income adjustment, columns (a)-(g) entered and (h) total = sum
    of (a)-(g); lines 3 and 4 are reserved and must be zero.
- Partner Instructions for Schedule K-3 (Form 1065) (2025), i1065sk3--2025.pdf: each partner's
  Schedule K-3 reports the partner's distributive share of the Schedule K-2 amounts, using the
  same line and column layout but with (g) (Section 1, Section 2) or (f) (Section 3) or (h)
  (Section 5) printed as the total column. The partners' K-3 totals must add up to K-2.

Amounts are non-negative dollars and cents (Decimal). Each entered K-2 cell is split to the
partners by largest remainders (ties by partner id), so the partners' Schedules K-3 add up to
Schedule K-2 cell by cell. Computed columns (totals and line 6a) are recomputed on each
partner's K-3 from that partner's split input cells and are checked against K-2.

Refused (WorkpaperError): an unreviewed input set, unknown or missing fields, a bad SIC code, a
duplicate SIC code, too many rows (6 for gross receipts, 3 for each R&E list), negative or
non-cent amounts, section 1 line 2 not equal to the Part II line 32 total, a negative line 6a,
6b-6d above line 6a, a nonzero reserved line, missing or invalid partner shares, or K-3 totals
that do not tie to K-2.
"""
from decimal import Decimal
import re

from .individual_payroll import WorkpaperError, guided
from .k2_part2 import ZERO, _amount, _fractions, split

SIC = re.compile(r"\d{4}\Z")
S1_INPUT_COLUMNS = ("a", "b", "c", "d", "e", "f")
S1_COLUMNS = ("a", "b", "c", "d", "e", "f", "g")
S1_TOTAL_COLUMN = "g"
S2_INPUT_COLUMNS = ("a", "b", "c", "d", "e", "f")
S2_TOTAL_COLUMN = "g"
S2_LINES = ("1", "2", "3", "4", "5", "6b", "6c", "6d", "7", "8")
S3_INPUT_COLUMNS = ("a", "b", "c", "d", "e")
S3_TOTAL_COLUMN = "f"
S3_LINES = ("1", "2", "3", "4")
S5_COLUMNS = ("a", "b", "c", "d", "e", "f", "g")
S5_TOTAL_COLUMN = "h"
S5_LINES = ("1", "2")
_CONFIG_KEYS = {"reviewed", "gross_receipts", "rd_us", "rd_foreign", "part2_line32_total",
                "section2", "section3", "section5"}
_SECTION1_KEYS = {"gross_receipts", "rd_us", "rd_foreign", "part2_line32_total"}


def _nonneg(value, what):
    amount = _amount(value, what)
    if amount < ZERO:
        raise guided("Schedule K-2 (Form 1065)", what,
            f"{what} cannot be negative.",
            "Enter " + what + " as zero or more.")
    return amount


def _sic_rows(rows, label, max_rows):
    if type(rows) is not list:
        raise guided("Schedule K-2 (Form 1065)", "Part III Section 1",
            f"Part III Section 1 {label} must be a list of SIC rows.",
            "Supply the SIC rows as a list.")
    if len(rows) > max_rows:
        raise guided("Schedule K-2 (Form 1065)", "Part III Section 1",
            f"Part III Section 1 {label} allows at most {max_rows} SIC rows.",
            "Combine or remove SIC rows to stay within the row limit.")
    seen = set()
    out = []
    for row in rows:
        if type(row) is not dict or set(row) != {"sic", "columns"}:
            raise guided("Schedule K-2 (Form 1065)", "Part III Section 1",
                f"Part III Section 1 {label} rows need only sic and columns.",
                "Give each row only sic and columns.")
        sic = row["sic"]
        if type(sic) is not str or not SIC.fullmatch(sic):
            raise guided("Schedule K-2 (Form 1065)", "Part III Section 1",
                f"Part III Section 1 {label}: SIC code must be four digits.",
                "Enter the SIC code as four digits.")
        if sic in seen:
            raise guided("Schedule K-2 (Form 1065)", "Part III Section 1",
                f"Part III Section 1 {label}: SIC code {sic} is listed twice.",
                "List each SIC code once and combine its amounts.")
        seen.add(sic)
        cols = row["columns"]
        if type(cols) is not dict or set(cols) != set(S1_INPUT_COLUMNS):
            raise guided("Schedule K-2 (Form 1065)", "Part III Section 1",
                f"Part III Section 1 {label} {sic}: enter columns (a) through (f).",
                "Supply columns (a) through (f) for this SIC row.")
        vals = {c: _nonneg(cols[c], f"Part III Section 1 {label} {sic} column ({c})")
                for c in S1_INPUT_COLUMNS}
        vals[S1_TOTAL_COLUMN] = sum((vals[c] for c in S1_INPUT_COLUMNS), ZERO)
        out.append({"sic": sic, "columns": vals})
    return out


def _section1_totals(rows):
    vals = {c: sum((r["columns"][c] for r in rows), ZERO) for c in S1_INPUT_COLUMNS}
    vals[S1_TOTAL_COLUMN] = sum((vals[c] for c in S1_INPUT_COLUMNS), ZERO)
    return vals


def section1(*, gross_receipts, rd_us, rd_foreign, part2_line32_total, reviewed):
    """Build K-2 Part III Section 1 and tie line 2 (2A and 2B) to Part II line 32."""
    if reviewed is not True:
        raise guided("Schedule K-2 (Form 1065)", "Part III Section 1",
            "Part III Section 1 requires an explicitly reviewed input set.",
            "Review the inputs and set reviewed to true.")
    l1 = _sic_rows(gross_receipts, "line 1", 6)
    a = _sic_rows(rd_us, "line 2A", 3)
    b = _sic_rows(rd_foreign, "line 2B", 3)
    ta, tb = _section1_totals(a), _section1_totals(b)
    line2_total = ta[S1_TOTAL_COLUMN] + tb[S1_TOTAL_COLUMN]
    if line2_total != _nonneg(part2_line32_total, "Part II line 32 R&E expenses total"):
        raise guided("Schedule K-2 (Form 1065)", "Part III Section 1 line 2",
            "Part III Section 1 line 2 (2A and 2B) must add up to the Part II line 32 "
                             "R&E expenses total.",
            "Make line 2A and 2B total the Part II line 32 amount.")
    return {"line1_rows": l1, "line2A_rows": a, "line2B_rows": b,
            "line1_by_column": _section1_totals(l1), "line2A_by_column": ta,
            "line2B_by_column": tb, "line2_total": line2_total}


def section2(*, columns, reviewed):
    """K-2 Part III Section 2; columns: {a..f: {line: amount}}. Returns the entered columns
    with line 6a and column (g) total figured."""
    if reviewed is not True:
        raise guided("Schedule K-2 (Form 1065)", "Part III Section 2",
            "Part III Section 2 requires an explicitly reviewed input set.",
            "Review the inputs and set reviewed to true.")
    if type(columns) is not dict or set(columns) != set(S2_INPUT_COLUMNS):
        raise guided("Schedule K-2 (Form 1065)", "Part III Section 2",
            "Part III Section 2 needs columns (a) through (f).",
            "Supply columns (a) through (f).")
    out = {}
    for col in S2_INPUT_COLUMNS:
        vals = columns[col]
        if type(vals) is not dict or set(vals) != set(S2_LINES):
            raise guided("Schedule K-2 (Form 1065)", "Part III Section 2",
                f"Part III Section 2 column ({col}): enter lines 1-5, 6b-6d, 7 and 8.",
                "Supply lines 1-5, 6b-6d, 7 and 8 for this column.")
        a = {k: _nonneg(vals[k], f"Part III Section 2 column ({col}) line {k}") for k in S2_LINES}
        l6a = a["1"] + a["2"] - (a["3"] + a["4"] + a["5"])
        if l6a < ZERO:
            raise guided("Schedule K-2 (Form 1065)", "Part III Section 2 line 6a",
                f"Part III Section 2 column ({col}) line 6a is negative.",
                "Check lines 1 to 5 so line 6a is not negative.")
        for k in ("6b", "6c", "6d"):
            if a[k] > l6a:
                raise guided("Schedule K-2 (Form 1065)", "Part III Section 2",
                    f"Part III Section 2 column ({col}) line {k} is more than line 6a.",
                    "Lower lines 6b to 6d to no more than line 6a.")
        a["6a"] = l6a
        out[col] = a
    out[S2_TOTAL_COLUMN] = {
        k: sum((out[c][k] for c in S2_INPUT_COLUMNS), ZERO) for k in S2_LINES + ("6a",)
    }
    for k in ("6b", "6c", "6d"):
        if out[S2_TOTAL_COLUMN][k] > out[S2_TOTAL_COLUMN]["6a"]:
            raise guided("Schedule K-2 (Form 1065)", "Part III Section 2",
                f"Part III Section 2 total column line {k} is more than line 6a.",
                "Lower the total column amounts so lines 6b to 6d do not exceed line 6a.")
    return {"columns": out, "total": dict(out[S2_TOTAL_COLUMN])}


def section3(*, columns, reviewed):
    """K-2 Part III Section 3; columns: {a..e: {line: amount}}. Returns the entered columns
    with column (f) total figured."""
    if reviewed is not True:
        raise guided("Schedule K-2 (Form 1065)", "Part III Section 3",
            "Part III Section 3 requires an explicitly reviewed input set.",
            "Review the inputs and set reviewed to true.")
    if type(columns) is not dict or set(columns) != set(S3_INPUT_COLUMNS):
        raise guided("Schedule K-2 (Form 1065)", "Part III Section 3",
            "Part III Section 3 needs columns (a) through (e).",
            "Supply columns (a) through (e).")
    out = {}
    for col in S3_INPUT_COLUMNS:
        vals = columns[col]
        if type(vals) is not dict or set(vals) != set(S3_LINES):
            raise guided("Schedule K-2 (Form 1065)", "Part III Section 3",
                f"Part III Section 3 column ({col}): enter lines 1 through 4.",
                "Supply lines 1 through 4 for this column.")
        out[col] = {k: _nonneg(vals[k], f"Part III Section 3 column ({col}) line {k}")
                    for k in S3_LINES}
    out[S3_TOTAL_COLUMN] = {
        k: sum((out[c][k] for c in S3_INPUT_COLUMNS), ZERO) for k in S3_LINES
    }
    return {"columns": out, "total": dict(out[S3_TOTAL_COLUMN])}


def section5(*, positive, negative, reserved_3="0", reserved_4="0", reviewed):
    """K-2 Part III Section 5; positive/negative are {column a..g: amount} for lines 1 and 2."""
    if reviewed is not True:
        raise guided("Schedule K-2 (Form 1065)", "Part III Section 5",
            "Part III Section 5 requires an explicitly reviewed input set.",
            "Review the inputs and set reviewed to true.")
    for label, value in (("line 3", reserved_3), ("line 4", reserved_4)):
        if _nonneg(value, f"Part III Section 5 reserved {label}") != ZERO:
            raise guided("Schedule K-2 (Form 1065)", "Part III Section 5",
                f"Part III Section 5 {label} is reserved for future use; enter 0.",
                "Enter 0 for reserved lines 3 and 4.")
    out = {}
    for name, cols in (("1", positive), ("2", negative)):
        if type(cols) is not dict or set(cols) != set(S5_COLUMNS):
            raise guided("Schedule K-2 (Form 1065)", "Part III Section 5",
                f"Part III Section 5 line {name} needs columns (a) through (g).",
                "Supply columns (a) through (g) for the line.")
        vals = {c: _nonneg(cols[c], f"Part III Section 5 line {name} column ({c})")
                for c in S5_COLUMNS}
        vals[S5_TOTAL_COLUMN] = sum((vals[c] for c in S5_COLUMNS), ZERO)
        out[name] = vals
    return out


def _k3_config(cfg):
    if type(cfg) is not dict:
        raise guided("Schedule K-2 (Form 1065)", "Part III input",
            "Part III factors input must be a dict.",
            "Supply the factors input as an object.")
    if set(cfg) - _CONFIG_KEYS:
        raise guided("Schedule K-2 (Form 1065)", "Part III input",
            "Part III factors input has unknown fields: "
                             + ", ".join(sorted(set(cfg) - _CONFIG_KEYS)) + ".",
            "Remove the unknown fields this message lists.")
    if cfg.get("reviewed") is not True:
        raise guided("Schedule K-2 (Form 1065)", "Part III input",
            "K-2 Part III factors require an explicitly reviewed input set.",
            "Review the inputs and set reviewed to true.")
    present = set(cfg) & (_SECTION1_KEYS | {"section2", "section3", "section5"})
    if not present:
        raise guided("Schedule K-2 (Form 1065)", "Part III input",
            "K-2 Part III factors need Section 1, 2, 3 or 5 input.",
            "Supply input for at least one of Sections 1, 2, 3 or 5.")
    if set(cfg) & _SECTION1_KEYS and not _SECTION1_KEYS <= set(cfg):
        raise guided("Schedule K-2 (Form 1065)", "Part III Section 1",
            "K-2 Part III Section 1 needs gross_receipts, rd_us, rd_foreign and "
                             "part2_line32_total.",
            "Supply gross_receipts, rd_us, rd_foreign and part2_line32_total together.")
    return cfg


def schedules_k3(cfg, shares):
    """Build K-2 Part III Sections 1, 2, 3 and 5 from a reviewed config, and each partner's
    Schedule K-3 share. Returns {"k2": {...}, "k3": {partner: {...}}}."""
    cfg = _k3_config(cfg)
    fractions = _fractions(shares)
    k2 = {}
    k3 = {p: {} for p in fractions}

    if _SECTION1_KEYS <= set(cfg):
        s1 = section1(gross_receipts=cfg["gross_receipts"], rd_us=cfg["rd_us"],
                      rd_foreign=cfg["rd_foreign"], part2_line32_total=cfg["part2_line32_total"],
                      reviewed=True)
        k2["section1"] = s1
        for p in sorted(fractions):
            per = {}
            for key, rows_key, cols_key in (("line1_rows", "line1_rows", "line1_by_column"),
                                            ("line2A_rows", "line2A_rows", "line2A_by_column"),
                                            ("line2B_rows", "line2B_rows", "line2B_by_column")):
                split_rows = []
                for row in s1[rows_key]:
                    vals = {c: split(row["columns"][c], fractions)[p] for c in S1_INPUT_COLUMNS}
                    vals[S1_TOTAL_COLUMN] = sum((vals[c] for c in S1_INPUT_COLUMNS), ZERO)
                    split_rows.append({"sic": row["sic"], "columns": vals})
                per[cols_key] = _section1_totals(split_rows)
                per[key] = split_rows
            per["line2_total"] = per["line2A_by_column"][S1_TOTAL_COLUMN] + \
                per["line2B_by_column"][S1_TOTAL_COLUMN]
            k3[p]["section1"] = per
        for key in ("line1_by_column", "line2A_by_column", "line2B_by_column"):
            for c in S1_COLUMNS:
                total = sum((k3[p]["section1"][key][c] for p in k3), ZERO)
                if total != s1[key][c]:
                    raise guided("Schedule K-2 (Form 1065)", "Schedule K-3 Part III Section 1",
                        f"The Schedules K-3 don't add up to Schedule K-2 Part III "
                                         f"Section 1 {key} column ({c}).",
                        "Check the partner shares so the Schedules K-3 add up to Schedule K-2.")
        if sum((k3[p]["section1"]["line2_total"] for p in k3), ZERO) != s1["line2_total"]:
            raise guided("Schedule K-2 (Form 1065)", "Schedule K-3 Part III Section 1 line 2",
                "The Schedules K-3 don't add up to Schedule K-2 Part III Section 1 "
                                 "line 2 total.",
                "Check the partner shares so the Schedules K-3 add up to Schedule K-2.")

    if "section2" in cfg:
        s2 = section2(columns=cfg["section2"], reviewed=True)
        k2["section2"] = s2
        for p in sorted(fractions):
            cols = {c: {k: str(split(s2["columns"][c][k], fractions)[p]) for k in S2_LINES}
                    for c in S2_INPUT_COLUMNS}
            k3[p]["section2"] = section2(columns=cols, reviewed=True)
        for c in S2_INPUT_COLUMNS + (S2_TOTAL_COLUMN,):
            for k in S2_LINES + ("6a",):
                if sum((k3[p]["section2"]["columns"][c][k] for p in k3), ZERO) != s2["columns"][c][k]:
                    raise guided("Schedule K-2 (Form 1065)", "Schedule K-3 Part III Section 2",
                        f"The Schedules K-3 don't add up to Schedule K-2 Part III "
                                         f"Section 2 column ({c}) line {k}.",
                        "Check the partner shares so the Schedules K-3 add up to Schedule K-2.")

    if "section3" in cfg:
        s3 = section3(columns=cfg["section3"], reviewed=True)
        k2["section3"] = s3
        for p in sorted(fractions):
            cols = {c: {k: str(split(s3["columns"][c][k], fractions)[p]) for k in S3_LINES}
                    for c in S3_INPUT_COLUMNS}
            k3[p]["section3"] = section3(columns=cols, reviewed=True)
        for c in S3_INPUT_COLUMNS + (S3_TOTAL_COLUMN,):
            for k in S3_LINES:
                if sum((k3[p]["section3"]["columns"][c][k] for p in k3), ZERO) != s3["columns"][c][k]:
                    raise guided("Schedule K-2 (Form 1065)", "Schedule K-3 Part III Section 3",
                        f"The Schedules K-3 don't add up to Schedule K-2 Part III "
                                         f"Section 3 column ({c}) line {k}.",
                        "Check the partner shares so the Schedules K-3 add up to Schedule K-2.")

    if "section5" in cfg:
        s5_cfg = cfg["section5"]
        if type(s5_cfg) is not dict or set(s5_cfg) - {"positive", "negative", "reserved_3", "reserved_4"} \
                or not {"positive", "negative"} <= set(s5_cfg):
            raise guided("Schedule K-2 (Form 1065)", "Part III Section 5",
                "Part III Section 5 input needs positive and negative (and may give "
                                 "reserved_3 and reserved_4).",
                "Supply positive and negative, with only reserved_3 and reserved_4 besides.")
        s5 = section5(positive=s5_cfg["positive"], negative=s5_cfg["negative"],
                      reserved_3=s5_cfg.get("reserved_3", "0"),
                      reserved_4=s5_cfg.get("reserved_4", "0"), reviewed=True)
        k2["section5"] = s5
        for p in sorted(fractions):
            split_sec = {}
            for name in S5_LINES:
                vals = {c: split(s5[name][c], fractions)[p] for c in S5_COLUMNS}
                vals[S5_TOTAL_COLUMN] = sum((vals[c] for c in S5_COLUMNS), ZERO)
                split_sec[name] = vals
            k3[p]["section5"] = split_sec
        for name in S5_LINES:
            for c in S5_COLUMNS + (S5_TOTAL_COLUMN,):
                if sum((k3[p]["section5"][name][c] for p in k3), ZERO) != s5[name][c]:
                    raise guided("Schedule K-2 (Form 1065)", "Schedule K-3 Part III Section 5",
                        f"The Schedules K-3 don't add up to Schedule K-2 Part III "
                                         f"Section 5 line {name} column ({c}).",
                        "Check the partner shares so the Schedules K-3 add up to Schedule K-2.")

    return {"k2": {**k2, "review": []}, "k3": k3}
