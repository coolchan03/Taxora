"""Schedule K-2 / K-3 (Form 1065) line captions and foreign-item validation (2025).

Review-only workpaper data model. Captions are copied from the printed 2025
Schedule K-2 (Form 1065) and Schedule K-3 (Form 1065) text layers (pdftotext
-layout) of the local copies f1065sk2_2025_ed9fdea03.pdf (sha256
f309b5afea77110c95356d4105a7b83b836069103b73aa60fbe4d17fa4660a98) and
f1065sk3_2025_de45434b8.pdf (sha256
6285dcb7162786d5d79c4cb38e95ff5fe7cba18c61de7f5ca84c6686a49a3bfd). Captions
that wrap in print are stored as the first printed line only. Lines not
listed here are refused, never guessed.

This module validates items only. It does not compute foreign tax credits,
Form 1116/1118 amounts, or any apportionment.
"""
import re
from .individual_payroll import WorkpaperError, cents, usd, guided

# Printed category captions (K-3 Part III and Form 1116 categories). Category
# code letters are blank in the text layer, so only the caption is stored.
CATEGORIES = {
    "passive category income",
    "general category income",
    "foreign branch category income",
    "section 951A category income",
    "other",
}

_K2_PART_I = {
    "1": "Gain on personal property sale",
    "2": "Foreign oil and gas taxes",
    "3": "Splitter arrangements",
    "4": "Foreign tax translation",
    "5": "High-taxed income",
    "6": "Section 267A disallowed deduction",
    "7": "Reserved for future use",
    "8": "Form 5471 information",
    "9": "Other forms",
    "10": "Partner loan transactions",
    "11": "Dual consolidated loss",
    "12": "Reserved for future use",
    "13": "Other international items",
}

_K3_PART_I = dict(_K2_PART_I, **{
    "5": "High-taxed income",
    "11": "Dual consolidated loss",
    "12": "Form 8865 information",
    "13": "Other international items",
})
_K3_PART_I["7"] = "Reserved for future use"
_K3_PART_I["10"] = "Partner loan transactions"

_FTC_LINES = {
    "1": "Sales", "2": "Gross income from performance of services",
    "3": "Gross rental real estate income", "4": "Other gross rental income",
    "5": "Guaranteed payments", "6": "Interest income",
    "7": "Ordinary dividends (exclude amount",
    "8": "Qualified dividends", "9": "Reserved for future use",
    "10": "Royalties and license fees", "11": "Net short-term capital gain",
    "12": "Net long-term capital gain", "13": "Collectibles (28%) gain",
    "14": "Unrecaptured section 1250 gain", "15": "Net section 1231 gain",
    "16": "Section 986(c) gain", "17": "Section 987 gain",
    "18": "Section 988 gain", "19": "Reserved for future use",
    "20": "Other income (see instructions)", "21": "Reserved for future use",
    "22": "Reserved for future use", "23": "Reserved for future use",
    "24": "Total gross income (combine lines 1",
    "25": "Expenses allocable to sales income",
    "26": "Expenses allocable to gross income",
    "27": "Net short-term capital loss", "28": "Net long-term capital loss",
    "29": "Collectibles loss", "30": "Net section 1231 loss",
    "31": "Other losses", "32": "Research & experimental (R&E) expenses",
    "33": "Allocable rental expenses--",
    "34": "Allocable rental expenses--other than",
    "35": "Allocable royalty and licensing",
    "36": "Allocable royalty and licensing",
    "37": "Depreciation not included on line 33",
    "38": "Charitable contributions", "39": "Interest expense specifically allocable",
    "40": "Other interest expense specifically",
    "41": "Other interest expense--business",
    "42": "Other interest expense--investment",
    "43": "Other interest expense--passive activity",
    "44": "Section 59(e)(2) expenditures,",
    "45": "Foreign taxes not creditable but",
    "46": "Section 986(c) loss", "47": "Section 987 loss", "48": "Section 988 loss",
    "49": "Other allocable deductions (see",
    "50": "Other apportioned share of",
    "51": "Reserved for future use", "52": "Reserved for future use",
    "53": "Reserved for future use",
    "54": "Total deductions (combine lines 25",
    "55": "Net income (loss) (subtract line 54",
}

_K3_PART_III = {
    "1": "Direct (section 901 or 903)",
    "2": "Reduction of taxes (total)",
    "3": "Foreign tax redeterminations",
}

# (form, part) -> {line: printed caption}. K-2 Part III is intentionally absent.
CAPTIONS = {
    ("K-2", "I"): _K2_PART_I,
    ("K-2", "II"): _FTC_LINES,
    ("K-3", "I"): _K3_PART_I,
    ("K-3", "II"): _FTC_LINES,
    ("K-3", "III"): _K3_PART_III,
}

SOURCES = {"us", "foreign"}
_CC = re.compile(r"[A-Z]{2}")
_ITEM_KEYS = {"form", "part", "line", "amount", "source", "country_code", "category"}


def caption(form, part, line):
    table = CAPTIONS.get((form, part))
    if table is None or line not in table:
        raise guided("Schedule K-2 / K-3 (Form 1065)", "Line captions",
            "Unknown Schedule K-2/K-3 form, part or line.",
            "Use a listed form, part and line.")
    return table[line]


def _text(v):
    return v.strip() if type(v) is str else ""


def validate_items(items):
    """Validate a batch of K-2/K-3 items. Any refused item refuses the batch.

    Each item needs form, part, line, amount (bounded decimal string), source
    ("us" or "foreign"). A foreign item also needs a two-letter uppercase
    country_code and a category from CATEGORIES. Returns normalized copies.
    """
    out = []
    for it in items:
        if type(it) is not dict or set(it) != _ITEM_KEYS:
            raise guided("Schedule K-2 / K-3 (Form 1065)", "Foreign items",
                "Missing or unknown K-2/K-3 item fields.",
                "Supply exactly the K-2/K-3 item fields.")
        caption(it["form"], it["part"], it["line"])
        amount = usd(cents(it["amount"], True))
        if it["source"] not in SOURCES:
            raise guided("Schedule K-2 / K-3 (Form 1065)", "Item source",
                "Item source must be 'us' or 'foreign'.",
                "Set source to us or foreign.")
        country = _text(it["country_code"])
        category = _text(it["category"]).lower()
        if it["source"] == "foreign":
            if not _CC.fullmatch(country):
                raise guided("Schedule K-2 / K-3 (Form 1065)", "Country code",
                    "Foreign-source item needs a two-letter country code.",
                    "Enter a two-letter country code for the foreign-source item.")
            if category not in CATEGORIES:
                raise guided("Schedule K-2 / K-3 (Form 1065)", "Category",
                    "Foreign-source item needs a printed category.",
                    "Enter a printed category for the foreign-source item.")
        out.append(dict(form=it["form"], part=it["part"], line=it["line"], amount=amount,
                        source=it["source"], country_code=country if it["source"] == "foreign" else "",
                        category=category if it["source"] == "foreign" else ""))
    return out


# Part I attachments named in the 2025 Partnership Instructions for Schedules K-2 and
# K-3 (Form 1065), https://www.irs.gov/pub/irs-pdf/i1065s23.pdf (read 2026-12-14).
# Box 11's attachment is not named in the text read; it is a reviewed statement.
PART_I_ATTACHMENTS = {
    "1": "statement",
    "2": "partially completed Schedule I (Form 1118)",
    "3": "statement (Section 1, potentially suspended taxes; Section 2 if applicable)",
    "4": "statement",
    "5": "statement with Worksheet 1, Worksheet 2, or both",
    "6": "Section 267A Disallowed Deduction statement",
    "8": "Form(s) 5471",
    "9": "applicable forms",
    "10": "Table 2 or Table 3 statement",
    "11": "reviewed statement",
    "12": "section 6038B information (Schedule K-3 only)",
    "13": "description and statement",
}
# Boxes the instructions say carry the partner's distributive share on Schedule K-3.
K3_SHARE_BOXES = ("1", "2", "3", "4", "5", "10", "11")


# Schedules K-2 and K-3 (Form 1120-S) 2025 Part I (f1120sk2--2025 and f1120sk3--2025 page 1; Instructions for
# Schedules K-2 and K-3 (Form 1120-S) (2025), Specific Instructions, boxes 1-13, read 2026-12-24). Box 7 on both
# schedules is Form 8858 information (not reserved); box 12 is reserved on K-2 and Form 8865 information on K-3.
PART_I_1120S = {
    "1": ("Gain on personal property sale", "statement"),
    "2": ("Foreign oil and gas taxes", "partially completed Schedule I (Form 1118)"),
    "3": ("Splitter arrangements", "statement (Section 1, potentially suspended taxes; Section 2 if applicable)"),
    "4": ("Foreign tax translation", "statement"),
    "5": ("High-taxed income", "statement with Attachment 1, Attachment 2, or both"),
    "6": ("Section 267A disallowed deduction", "Section 267A Disallowed Deduction statement (Schedule K-3)"),
    "7": ("Form 8858 information", "Form(s) 8858 attached to Form 1120-S"),
    "8": ("Form 5471 information", "Form(s) 5471"),
    "9": ("Other forms", "applicable forms"),
    "10": ("Shareholder loan transactions", "Table 2 or Table 3 statement"),
    "11": ("Entity treatment for certain S corporations",
           "none named; the box shows the Proposed Regulations 1.958-1(e)(2) election"),
    "12": ("Form 8865 information", "Form(s) 8865 attached to Form 1120-S (Schedule K-3 only)"),
    "13": ("Other international items", "description and statement"),
}
# "Shareholders will use the information reported in the attachments with respect to boxes 1 through 5 and 10".
K3_SHARE_BOXES_1120S = ("1", "2", "3", "4", "5", "10")


def part_i_1120s(form, checked):
    """Schedule K-2 or K-3 (Form 1120-S) Part I check boxes, each with its attachment and review."""
    if form not in ("K-2", "K-3"):
        raise guided("Schedule K-2 / K-3 (Form 1120-S)", "Part I",
            "Part I check boxes are for Schedule K-2 or K-3.", "Choose Schedule K-2 or K-3.")
    if type(checked) is not dict:
        raise guided("Schedule K-2 / K-3 (Form 1120-S)", "Part I",
            "Part I check boxes must be a mapping of box numbers.", "Supply the check boxes as a mapping of box numbers.")
    out = []
    for box in sorted(checked, key=lambda b: int(b) if type(b) is str and b.isdigit() else 0):
        if box not in PART_I_1120S:
            raise guided("Schedule K-2 / K-3 (Form 1120-S)", "Part I",
                "Unknown Schedule K-2/K-3 (Form 1120-S) Part I box.", "Use box 1 through 13.")
        if box == "12" and form == "K-2":
            raise guided("Schedule K-2 (Form 1120-S)", "Part I box 12",
                "Schedule K-2 (Form 1120-S) Part I box 12 is reserved for future use.",
                "Leave box 12 unchecked on Schedule K-2; it is used on Schedule K-3 for Form 8865 information.")
        v = checked[box]
        if type(v) is not dict or set(v) != {"attached", "reviewed"} or v["attached"] is not True \
                or v["reviewed"] is not True:
            raise guided("Schedule K-2 / K-3 (Form 1120-S)", f"Part I box {box}",
                f"Schedule {form} (Form 1120-S) Part I box {box} needs its attachment and a review.",
                "Attach the required statement or form and mark it reviewed.")
        caption, attachment = PART_I_1120S[box]
        out.append({"box": box, "caption": caption, "attachment": attachment,
                    "shareholder_share": form == "K-3" and box in K3_SHARE_BOXES_1120S})
    return out


# Schedules K-2 and K-3 (Form 8865) 2025 Part I (f8865sk2--2025 and f8865sk3--2025 page 1; Instructions for
# Schedules K-2 and K-3 (Form 8865) (2025), boxes 1-12, read 2026-12-24). Box 7 is reserved on both schedules;
# box 12 is other international items (box 13 on the Form 1065 schedules). The box 8 text says "check box 9",
# but its heading and the printed form give box 8 for Form 5471 information, which is used here.
PART_I_8865 = {
    "1": ("Gain on personal property sale", "statement with Table 1"),
    "2": ("Foreign oil and gas taxes", "completed Schedule I (Form 1118), without Part I columns 12 and 13 "
          "or Part III lines 1 and 3"),
    "3": ("Splitter arrangements", "statement"),
    "4": ("Foreign tax translation", "statement described for Part III, Section 4"),
    "5": ("High-taxed income", "statement with Attachment 1, Attachment 2, or both"),
    "6": ("Section 267A disallowed deduction", "Section 267A Disallowed Deduction statement (Schedule K-3)"),
    "8": ("Form 5471 information", "Form(s) 5471 attached to Form 8865 and Schedule K-3"),
    "9": ("Other forms", "applicable forms attached to Form 8865 and Schedule K-3"),
    "10": ("Partner loan transactions", "completed attachment (Table 2 or Table 3)"),
    "11": ("Dual consolidated loss", "none named"),
    "12": ("Other international items", "statement"),
}


def part_i_8865(form, checked):
    """Schedule K-2 or K-3 (Form 8865) Part I check boxes, each with its attachment and review. The
    instructions say Schedule K-3 carries the attachments "with the partner's distributive share of the
    amounts"; box 7 is reserved and can't be checked."""
    name = "Schedule K-2 / K-3 (Form 8865)"
    if form not in ("K-2", "K-3"):
        raise guided(name, "Part I", "Part I check boxes are for Schedule K-2 or K-3.", "Choose Schedule K-2 or K-3.")
    if type(checked) is not dict:
        raise guided(name, "Part I", "Part I check boxes must be a mapping of box numbers.",
                     "Supply the check boxes as a mapping of box numbers.")
    out = []
    for box in sorted(checked, key=lambda b: int(b) if type(b) is str and b.isdigit() else 0):
        if box == "7":
            raise guided(name, "Part I box 7", f"Schedule {form} (Form 8865) Part I box 7 is reserved for future use.",
                         "Leave box 7 unchecked.")
        if box not in PART_I_8865:
            raise guided(name, "Part I", "Unknown Schedule K-2/K-3 (Form 8865) Part I box.", "Use box 1 through 12.")
        v = checked[box]
        if type(v) is not dict or set(v) != {"attached", "reviewed"} or v["attached"] is not True \
                or v["reviewed"] is not True:
            raise guided(name, f"Part I box {box}",
                         f"Schedule {form} (Form 8865) Part I box {box} needs its attachment and a review.",
                         "Attach the required statement or form and mark it reviewed.")
        caption, attachment = PART_I_8865[box]
        out.append({"box": box, "caption": caption, "attachment": attachment})
    return out


def part_i(form, checked):
    """Validate Part I check boxes and list the attachment each needs.

    checked maps box number to {"attached": True, "reviewed": True}. Reserved boxes (7
    on both schedules, 12 on Schedule K-2) can't be checked. On Schedule K-3 a box from
    K3_SHARE_BOXES is flagged as carrying the partner's distributive share.
    """
    if form not in ("K-2", "K-3"):
        raise guided("Schedule K-2 / K-3 (Form 1065)", "Part I",
            "Part I check boxes are for Schedule K-2 or K-3.",
            "Choose Schedule K-2 or K-3.")
    if type(checked) is not dict:
        raise guided("Schedule K-2 / K-3 (Form 1065)", "Part I",
            "Part I check boxes must be a mapping of box numbers.",
            "Supply the check boxes as a mapping of box numbers.")
    table = CAPTIONS[(form, "I")]
    out = []
    for box in sorted(checked, key=lambda b: int(b) if type(b) is str and b.isdigit() else 0):
        if box not in table:
            raise guided("Schedule K-2 / K-3 (Form 1065)", "Part I",
                "Unknown Schedule K-2/K-3 Part I box.",
                "Use a listed Part I box number.")
        if table[box] == "Reserved for future use":
            raise guided("Schedule K-2 / K-3 (Form 1065)", f"Part I box {box}",
                f"Schedule {form} Part I box {box} is reserved for future use.",
                "Leave the reserved box unchecked.")
        v = checked[box]
        if type(v) is not dict or set(v) != {"attached", "reviewed"} or v["attached"] is not True \
                or v["reviewed"] is not True:
            raise guided("Schedule K-2 / K-3 (Form 1065)", f"Part I box {box}",
                f"Schedule {form} Part I box {box} needs its attachment and a review.",
                "Attach the required statement and mark it reviewed.")
        out.append({"box": box, "caption": table[box], "attachment": PART_I_ATTACHMENTS[box],
                    "partner_share": form == "K-3" and box in K3_SHARE_BOXES})
    return out
