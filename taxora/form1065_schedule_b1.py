"""Schedule B-1 (Form 1065), Rev. August 2019: partners owning 50% or more of the partnership.

Printed wording read from the IRS draft of Schedule B-1 (Rev. August 2019,
https://www.irs.gov/pub/irs-dft/f1065sb1--dft.pdf, marked "DRAFT AS OF July 3, 2019"); the
final August 2019 revision is the one Form 1065 still points to, and the wording should be
re-checked against the final printed copy before release. Part I lists each corporation,
partnership, trust, tax-exempt organization or foreign government owning, directly or
indirectly, 50% or more of profit, loss or capital (Schedule B question 2a). Part II lists each
individual or estate owning 50% or more (question 2b). Column (v)/(iv) is the maximum
percentage owned, directly or indirectly, so the column need not total 100% (the
instructions' Example 1 lists an owner at 50% and a lower-tier partnership at 70%). A
disregarded entity is not listed: its owner is, in Part I or, for an individual owner, Part II.
For an estate, the country is the decedent's citizenship. A text preview, not a filing copy.
"""
import re
from decimal import Decimal

from .individual_payroll import WorkpaperError, guided

PART_I = ("Entities Owning 50% or More of the Partnership (Form 1065, Schedule B, Question 2a "
          "(Question 3a for 2009 through 2017))")
PART_II = ("Individuals or Estates Owning 50% or More of the Partnership (Form 1065, Schedule B, Question 2b "
           "(Question 3b for 2009 through 2017))")
COLUMNS_I = ("(i) Name of Entity", "(ii) Employer Identification Number (if any)", "(iii) Type of Entity",
             "(iv) Country of Organization", "(v) Maximum Percentage Owned in Profit, Loss, or Capital")
COLUMNS_II = ("(i) Name of Individual or Estate", "(ii) Identifying Number (if any)",
              "(iii) Country of Citizenship (see instructions)",
              "(iv) Maximum Percentage Owned in Profit, Loss, or Capital")
ENTITY_TYPES = ("corporation", "partnership", "trust", "tax-exempt organization", "foreign government")
OWNER_TYPES = ("individual", "estate")
PCT = re.compile(r"(?:100|[0-9]{1,2})(?:\.[0-9]{1,4})?")
EIN = re.compile(r"[0-9]{2}-[0-9]{7}")
TIN = re.compile(r"[0-9]{3}-[0-9]{2}-[0-9]{4}|[0-9]{2}-[0-9]{7}")


def _text(v, label, required=True):
    if v is None and not required:
        return None
    if type(v) is not str or not v.strip() or len(v) > 200:
        raise guided("Schedule B-1 (Form 1065)", label,
            f"Schedule B-1 {label} needs an entry.",
            f"Enter {label} as 1 to 200 characters.")
    return v.strip()


def _pct(v, label):
    if type(v) is not str or not PCT.fullmatch(v) or Decimal(v) > 100:
        raise guided("Schedule B-1 (Form 1065)", label,
            f"Schedule B-1 {label} needs a percentage from 50 to 100.",
            f"Enter {label} as a percentage string from 50 to 100 with at most four decimals.")
    if Decimal(v) < 50:
        raise guided("Schedule B-1 (Form 1065)", label,
            f"Schedule B-1 {label}: only owners of 50% or more are listed.",
            f"Remove the owner from {label} if below 50%, or correct the percentage.")
    return v


def _rows(rows, keys, label):
    if type(rows) is not list or len(rows) > 500:
        raise guided("Schedule B-1 (Form 1065)", label,
            f"Schedule B-1 {label} rows must be a list.",
            f"Give {label} rows as a list of no more than 500 owners.")
    for r in rows:
        if type(r) is not dict or set(r) != set(keys):
            raise guided("Schedule B-1 (Form 1065)", label,
                f"Schedule B-1 {label} rows need {', '.join(keys)}.",
                f"Give each {label} row exactly these keys: {', '.join(keys)}.")
    return rows


def schedule_b1(*, schedule_b, entities, individuals_or_estates):
    """Validate Parts I and II against Schedule B questions 2a and 2b and return the model."""
    if type(schedule_b) is not dict or "answers" not in schedule_b:
        raise guided("Schedule B-1 (Form 1065)", "Parts I and II",
            "Schedule B-1 needs the Schedule B model for questions 2a and 2b.",
            "Pass the Schedule B model returned by schedule_b.")
    a = schedule_b["answers"]
    keys_i = ("name", "ein", "entity_type", "country_of_organization", "max_percent")
    keys_ii = ("name", "owner_type", "identifying_number", "country_of_citizenship", "max_percent")
    part1, part2, seen = [], [], set()
    for r in _rows(entities, keys_i, "Part I"):
        if r["entity_type"] == "disregarded entity":
            raise guided("Schedule B-1 (Form 1065)", "Part I",
                "Schedule B-1 Part I lists a disregarded entity's owner, not the disregarded "
                "entity; an individual owner goes in Part II.",
                "Replace the disregarded entity with its owner, listing an individual owner in Part II.")
        if r["entity_type"] not in ENTITY_TYPES:
            raise guided("Schedule B-1 (Form 1065)", "Part I, column (iii)",
                "Schedule B-1 Part I type of entity must be one of: " + ", ".join(ENTITY_TYPES) + ".",
                f"Set entity_type to one of: {', '.join(ENTITY_TYPES)}.")
        row = {"name": _text(r["name"], "Part I name"), "ein": _text(r["ein"], "Part I EIN", required=False),
               "entity_type": r["entity_type"],
               "country_of_organization": _text(r["country_of_organization"], "Part I country of organization"),
               "max_percent": _pct(r["max_percent"], "Part I maximum percentage")}
        if row["ein"] is not None and not EIN.fullmatch(row["ein"]):
            raise guided("Schedule B-1 (Form 1065)", "Part I, column (ii)",
                "Schedule B-1 Part I EIN must be NN-NNNNNNN.",
                "Enter the EIN as NN-NNNNNNN, or null if the entity has none.")
        part1.append(row)
    for r in _rows(individuals_or_estates, keys_ii, "Part II"):
        if r["owner_type"] not in OWNER_TYPES:
            raise guided("Schedule B-1 (Form 1065)", "Part II",
                "Schedule B-1 Part II lists only an individual or an estate.",
                "Set owner_type to \"individual\" or \"estate\", or list an entity in Part I.")
        row = {"name": _text(r["name"], "Part II name"), "owner_type": r["owner_type"],
               "identifying_number": _text(r["identifying_number"], "Part II identifying number", required=False),
               "country_of_citizenship": _text(r["country_of_citizenship"], "Part II country of citizenship"),
               "max_percent": _pct(r["max_percent"], "Part II maximum percentage")}
        if row["identifying_number"] is not None and not TIN.fullmatch(row["identifying_number"]):
            raise guided("Schedule B-1 (Form 1065)", "Part II, column (ii)",
                "Schedule B-1 Part II identifying number must be NNN-NN-NNNN or NN-NNNNNNN.",
                "Enter the identifying number as NNN-NN-NNNN or NN-NNNNNNN, or null.")
        part2.append(row)
    for row in part1 + part2:
        ident = (row["name"].casefold(), row.get("ein") or row.get("identifying_number"))
        if ident in seen:
            raise guided("Schedule B-1 (Form 1065)", f"owner {row['name']}",
                f"Schedule B-1 lists {row['name']} twice.",
                f"List {row['name']} only once across Parts I and II.")
        seen.add(ident)
    if bool(part1) != a["2a"]:
        raise guided("Schedule B-1 (Form 1065)", "Part I",
            "Schedule B-1 Part I has rows exactly when Schedule B question 2a is Yes.",
            "Add Part I rows and keep question 2a Yes, or remove them and answer 2a No.")
    if bool(part2) != a["2b"]:
        raise guided("Schedule B-1 (Form 1065)", "Part II",
            "Schedule B-1 Part II has rows exactly when Schedule B question 2b is Yes.",
            "Add Part II rows and keep question 2b Yes, or remove them and answer 2b No.")
    if not part1 and not part2:
        raise guided("Schedule B-1 (Form 1065)", "Parts I and II",
            "Schedule B-1 is attached only after a Yes to Schedule B question 2a or 2b.",
            "Remove schedule_b1, or correct question 2a or 2b to Yes and list the owners.")
    return {"part_i": part1, "part_ii": part2,
            "review": ["Maximum percentages include indirect ownership; confirm each owner's highest direct or "
                       "indirect interest in profit, loss or capital at year end.",
                       "Wording is from the IRS draft of the August 2019 revision; check it against the final form."],
            "source": "Schedule B-1 (Form 1065) (Rev. August 2019), IRS draft dated July 3, 2019"}


def render_text(model):
    """Plain-text preview of Schedule B-1 in printed order."""
    lines = ["SCHEDULE B-1 (Form 1065) (Rev. August 2019)",
             "Information on Partners Owning 50% or More of the Partnership - preview, not a filing copy",
             "Part I  " + PART_I, "  " + " | ".join(COLUMNS_I)]
    for r in model["part_i"]:
        lines.append("  " + " | ".join([r["name"], r["ein"] or "", r["entity_type"], r["country_of_organization"],
                                        r["max_percent"] + "%"]))
    lines += ["Part II  " + PART_II, "  " + " | ".join(COLUMNS_II)]
    for r in model["part_ii"]:
        lines.append("  " + " | ".join([r["name"], r["identifying_number"] or "", r["country_of_citizenship"],
                                        r["max_percent"] + "%"]))
    return "\n".join(lines)
