"""Fill the pinned Form 1125-A (Rev. November 2024) PDF from cost-of-goods-sold inputs.

The printed lines 1-8 come from the reviewed line inputs and the calculated
``taxora.form1125a.cost_of_goods_sold`` result.  The form reconciles: line 6 must
equal lines 1 through 5 added up, and line 8 must equal line 6 less line 7.  The
header Name and EIN come from the return header when given.  Line 9 check boxes
(valuation methods, LIFO and section 263A questions) and line 9d amounts are
filled only from the caller's reviewed ``valuation`` map, because the 2025
instructions make them preparer judgments.  Nothing is guessed: every key is a
mapped field of ``data/pdf_field_maps/1125a-2025.json``.
"""
from decimal import Decimal

from taxora.form1125a import FIELDS
from taxora.individual_payroll import WorkpaperError, guided
from taxora.money import amount

CHECK_KEYS = ("9a_i", "9a_ii", "9a_iii", "9a_iv", "9a_v", "9a_vi", "9b", "9c", "9e_yes", "9e_no",
              "9f_yes", "9f_no")
TEXT_KEYS = ("9a_other", "9d_i", "9d_ii")
YES_NO = (("9e_yes", "9e_no"), ("9f_yes", "9f_no"))


def _header_text(value, label):
    if type(value) is not str or not value.strip():
        raise guided("Form 1125-A", f"Header {label}",
            f"Form 1125-A header {label} must be a non-empty line of text.",
            "Enter " + label + " as a non-empty line of text.")
    text = value.strip()
    if len(text) > 120 or any(ord(c) < 32 for c in text):
        raise guided("Form 1125-A", f"Header {label}",
            f"Form 1125-A header {label} must be one line of at most 120 characters.",
            "Shorten " + label + " to one line of at most 120 characters.")
    return text


def _money_text(value, label):
    try:
        return amount(Decimal(str(value)))
    except Exception:
        raise guided("Form 1125-A", label,
            f"Form 1125-A {label} must be a money amount.",
            "Enter " + label + " as a money amount.") from None


def form_values(result, raw, *, header=None, valuation=None):
    """Return {(1, key): text} for Form 1125-A from the calculated result and its inputs.

    ``result`` is the ``cost_of_goods_sold`` output (lines 6 and 8); ``raw`` is the
    reviewed line input with lines 1-5 and 7.  ``header`` (optional) has name and ein.
    ``valuation`` (optional) maps any of the line 9 keys to a reviewed value: true/false
    for the ``CHECK_KEYS`` boxes, text for ``9a_other``, money for ``9d_i``/``9d_ii``.
    """
    if type(result) is not dict or "6" not in result or "8" not in result:
        raise guided("Form 1125-A", "Lines 6 and 8",
            "Form 1125-A needs the calculated lines 6 and 8.",
            "Pass the calculated cost of goods sold result with lines 6 and 8.")
    if type(raw) is not dict:
        raise guided("Form 1125-A", "Line inputs",
            "Form 1125-A line inputs must be an object.",
            "Supply the line inputs as an object.")
    out = {}
    total = Decimal("0.00")
    for key, line in (("line1", "1"), ("line2", "2"), ("line3", "3"), ("line4", "4"), ("line5", "5")):
        if key not in raw:
            raise guided("Form 1125-A", f"Line {line}",
                f"Form 1125-A {FIELDS[key]} is missing.",
                "Enter this line amount, using zero if there is none.")
        value = Decimal(str(raw[key]))
        if value < 0:
            raise guided("Form 1125-A", f"Line {line}",
                f"Form 1125-A {FIELDS[key]} cannot be negative.",
                "Enter an amount of zero or more.")
        total += value
        out[(1, line)] = _money_text(value, FIELDS[key])
    if "line7" not in raw:
        raise guided("Form 1125-A", "Line 7",
            f"Form 1125-A {FIELDS['line7']} is missing.",
            "Enter ending inventory, using zero if there is none.")
    ending = Decimal(str(raw["line7"]))
    if ending < 0 or ending > total:
        raise guided("Form 1125-A", "Line 7",
            "Form 1125-A line 7 ending inventory must be from zero to line 6.",
            "Enter ending inventory from zero up to line 6.")
    line6 = Decimal(str(result["6"]))
    line8 = Decimal(str(result["8"]))
    if line6 != total:
        raise guided("Form 1125-A", "Line 6",
            "Form 1125-A line 6 does not equal lines 1 through 5 added up.",
            "Recalculate the result so line 6 equals lines 1 through 5.")
    if line8 != line6 - ending:
        raise guided("Form 1125-A", "Line 8",
            "Form 1125-A line 8 does not equal line 6 less line 7.",
            "Recalculate the result so line 8 equals line 6 less line 7.")
    out[(1, "6")] = _money_text(line6, "line 6")
    out[(1, "7")] = _money_text(ending, "line 7")
    out[(1, "8")] = _money_text(line8, "line 8")
    if header is not None:
        if type(header) is not dict:
            raise guided("Form 1125-A", "Header",
                "Form 1125-A header must be an object.",
                "Supply the header as an object.")
        out[(1, "name")] = _header_text(header.get("name"), "name")
        out[(1, "ein")] = _header_text(header.get("ein"), "EIN")
    if valuation is not None:
        if type(valuation) is not dict:
            raise guided("Form 1125-A", "Line 9",
                "Form 1125-A valuation must be an object.",
                "Supply the valuation answers as an object.")
        unknown = sorted(set(valuation) - set(CHECK_KEYS) - set(TEXT_KEYS))
        if unknown:
            raise guided("Form 1125-A", "Line 9",
                f"Form 1125-A line 9 has no reviewed key(s): {', '.join(unknown)}.",
                "Remove the keys this message lists.")
        for yes, no in YES_NO:
            if valuation.get(yes) is True and valuation.get(no) is True:
                raise guided("Form 1125-A", "Line 9",
                    f"Form 1125-A {yes[:2]} cannot be both Yes and No.",
                    "Answer only Yes or No for this question.")
        for key in CHECK_KEYS:
            if key in valuation:
                value = valuation[key]
                if type(value) is not bool:
                    raise guided("Form 1125-A", "Line 9",
                        f"Form 1125-A {key} must be true or false.",
                        "Set this answer to true or false.")
                if value:
                    out[(1, key)] = "X"
        for key in TEXT_KEYS:
            if key in valuation:
                value = valuation[key]
                if key == "9a_other":
                    if type(value) is not str or not value.strip() or len(value) > 200 or any(ord(c) < 32 for c in value):
                        raise guided("Form 1125-A", "Line 9a",
                            "Form 1125-A 9a_other must be one line of 1 to 200 characters.",
                            "Enter the other method as one line of 1 to 200 characters.")
                    out[(1, key)] = value.strip()
                else:
                    if Decimal(str(value)) < 0:
                        raise guided("Form 1125-A", "Line 9",
                            f"Form 1125-A {key} cannot be negative.",
                            "Enter an amount of zero or more.")
                    out[(1, key)] = _money_text(value, key)
    return out
