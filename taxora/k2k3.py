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
from .individual_payroll import WorkpaperError, cents, usd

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
        raise WorkpaperError("Unknown Schedule K-2/K-3 form, part or line.")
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
            raise WorkpaperError("Missing or unknown K-2/K-3 item fields.")
        caption(it["form"], it["part"], it["line"])
        amount = usd(cents(it["amount"], True))
        if it["source"] not in SOURCES:
            raise WorkpaperError("Item source must be 'us' or 'foreign'.")
        country = _text(it["country_code"])
        category = _text(it["category"]).lower()
        if it["source"] == "foreign":
            if not _CC.fullmatch(country):
                raise WorkpaperError("Foreign-source item needs a two-letter country code.")
            if category not in CATEGORIES:
                raise WorkpaperError("Foreign-source item needs a printed category.")
        out.append(dict(form=it["form"], part=it["part"], line=it["line"], amount=amount,
                        source=it["source"], country_code=country if it["source"] == "foreign" else "",
                        category=category if it["source"] == "foreign" else ""))
    return out
