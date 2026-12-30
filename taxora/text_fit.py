"""Whether a line of Helvetica fits a printed box, and whether an SSN can be a real one."""
import re

from pypdf._codecs.core_font_metrics import CORE_FONT_METRICS

_WIDTHS = CORE_FONT_METRICS["Helvetica"].character_widths


def width(text, size):
    return sum(_WIDTHS.get(c, _WIDTHS["default"]) for c in text) * size / 1000


def too_wide(entries, size):
    """[problem] for each (name, text, box width in points) that would run out of its box."""
    return [f"{name} is too long to fit its box" for name, text, box in entries
            if isinstance(text, str) and width(text, size) > box - 3]


def ssn_problems(people):
    """``people`` maps who to their SSN as entered."""
    out, seen = [], set()
    for who, ssn in people.items():
        digits = str(ssn).replace("-", "")
        if not re.fullmatch(r"[0-9]{9}", digits) or digits == "0" * 9:
            out.append(f"{who} ssn must be a nine digit number")
        elif digits in seen:
            out.append("the spouses have the same ssn")
        seen.add(digits)
    return out
