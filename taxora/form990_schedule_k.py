"""Schedule K (Form 990) Part II proceeds amounts and Part III private business use percentages.

Source: Schedule K (Form 990) and instructions, Rev. 12-2024 (irs.gov/pub/irs-pdf/f990sk.pdf, i990sk.pdf; hashes in
data/irs-990-schedules-pdf-sha256.json); no 2025-named file is posted, so this is the latest posting, to be confirmed
against the 2025 revision.
  Part II: amounts are entered per bond issue (A-D); the instructions state that lines 3 and 5-12 concern proceeds
    but line 4 concerns gross proceeds, so "the aggregate of the amounts entered on lines 4 through 12 may not equal
    the amount entered on line 3" and no tie is enforced; amounts must be zero or more and line 13 is a four-digit year;
  Part III: line 6 = line 4 + line 5 (percentages of financed property in private business use); line 8b applies only
    when line 8a is Yes.
Refused (ValueError): a percentage outside 0-100, a line 6 total above 100, a negative amount, line 13 not a year from
1980 through the filing year, 8b without 8a Yes (or 8a Yes without 8b), more than four issues, and an unreviewed set.
Not built: Part I issue identification, Part III yes/no lines 1-3, 7, 9, Part IV arbitrage, Part V procedures, Part VI.
"""
from decimal import Decimal

from taxora.money import money
from .diagnostics import refuse

HUNDRED = Decimal(100)
PROCEEDS_LINES = ("1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12")


def _pct(label, v):
    if not isinstance(v, str):
        raise refuse('Form 990', 'n/a', f"Schedule K {label} must be an exact decimal string.", f"Schedule K {label} must be an exact decimal string.")
    d = Decimal(v)
    if d < 0 or d > HUNDRED:
        raise refuse('Form 990', 'n/a', f"Schedule K {label} must be between 0 and 100.", f"Schedule K {label} must be between 0 and 100.")
    return d


def part2(*, issues, filing_year, reviewed):
    """issues: list (A-D) of {"1".."12": amount, "13": year}. Returns the validated amounts per issue."""
    if reviewed is not True:
        raise refuse('Form 990', 'n/a', "Schedule K requires an explicitly reviewed input set.", "Schedule K requires an explicitly reviewed input set.")
    if not issues or len(issues) > 4:
        raise refuse('Form 990', 'n/a', "Schedule K takes one to four bond issues (rows A-D).", "Schedule K takes one to four bond issues (rows A-D).")
    out = []
    for i, issue in enumerate(issues):
        amounts = {}
        for k in PROCEEDS_LINES:
            if k not in issue:
                raise refuse('Form 990', 'see message', f"Schedule K Part II line {k} for issue {'ABCD'[i]} is missing; enter 0 if none.", f"Schedule K Part II line {k} for issue {'ABCD'[i]} is missing; enter 0 if none.")
            m = money(issue[k] if isinstance(issue[k], str) else str(issue[k]))
            if m < 0:
                raise refuse('Form 990', 'see message', f"Schedule K Part II line {k} cannot be negative.", f"Schedule K Part II line {k} cannot be negative.")
            amounts[k] = m
        year = issue.get("13")
        if isinstance(year, bool) or not isinstance(year, int) or not 1980 <= year <= filing_year:
            raise refuse('Form 990', '13', "Schedule K Part II line 13 must be a year from 1980 through the filing year.", "Schedule K Part II line 13 must be a year from 1980 through the filing year.")
        amounts["13"] = year
        out.append(amounts)
    return out


def part3(*, issues, reviewed):
    """issues: list of {"4": pct, "5": pct, "8a": bool, "8b": pct or None} -> line 6 per issue."""
    if reviewed is not True:
        raise refuse('Form 990', 'n/a', "Schedule K requires an explicitly reviewed input set.", "Schedule K requires an explicitly reviewed input set.")
    if not issues or len(issues) > 4:
        raise refuse('Form 990', 'n/a', "Schedule K takes one to four bond issues (rows A-D).", "Schedule K takes one to four bond issues (rows A-D).")
    out = []
    for issue in issues:
        l4, l5 = _pct("Part III line 4", issue["4"]), _pct("Part III line 5", issue["5"])
        if l4 + l5 > HUNDRED:
            raise refuse('Form 990', '6', "Schedule K Part III line 6 (lines 4 + 5) cannot exceed 100%.", "Schedule K Part III line 6 (lines 4 + 5) cannot exceed 100%.")
        if not isinstance(issue.get("8a"), bool):
            raise refuse('Form 990', '8a', "Schedule K Part III line 8a needs an explicit Yes/No.", "Schedule K Part III line 8a needs an explicit Yes/No.")
        if issue["8a"] != (issue.get("8b") is not None):
            raise refuse('Form 990', '8b', "Schedule K Part III line 8b is entered only when line 8a is Yes, and then it is required.", "Schedule K Part III line 8b is entered only when line 8a is Yes, and then it is required.")
        if issue["8a"]:
            _pct("Part III line 8b", issue["8b"])
        out.append({"6": l4 + l5})
    return out
