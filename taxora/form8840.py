"""Form 8840 (2025): substantial presence test and closer connection exception eligibility.

Source (pinned, data/irs-niche-2025-pdf-sha256.json): f8840--2025.pdf (instructions on the form: at least 31
days in 2025 and 183 days counting all 2025 days, 1/3 of 2024 and 1/6 of 2023; the exception needs fewer
than 183 days in 2025, no green card or application, a foreign tax home and a closer connection; two
countries only when all five listed conditions hold).

Days are reviewed counts after the excluded days (commuters, transit, crew, medical, NATO, exempt
individuals). The closer-connection facts themselves are a reviewed answer, not judged here. Treaty
tie-breaker positions and Form 8843 are not built.
"""
from fractions import Fraction

from taxora.diagnostics import refuse
from taxora.niche_inputs import require_reviewed

FORM = "Form 8840"
SOURCES = {
    "f8840--2025.pdf": "499420fb92335ab764f50bce32e6546e53c6c4348ef87fa72b8041dd077ca62d",
}


def _days(label, value, limit):
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= limit:
        raise refuse(FORM, "5", f"Days for {label} must be a whole number from 0 to {limit}.", f"Count {label} days.")
    return value


def closer_connection(*, days_2025, days_2024, days_2023, green_card_or_application, foreign_tax_home,
                      closer_connection_reviewed, reviewed):
    require_reviewed(FORM, "5", reviewed)
    a, b, c = _days("2025", days_2025, 365), _days("2024", days_2024, 366), _days("2023", days_2023, 365)
    for name, value in (("6", green_card_or_application), ("7", foreign_tax_home), ("8", closer_connection_reviewed)):
        if not isinstance(value, bool):
            raise refuse(FORM, name, f"Line {name} needs a yes or no answer.", "Answer it.")
    weighted = a + Fraction(b, 3) + Fraction(c, 6)
    meets = a >= 31 and weighted >= 183
    exception = (meets and a < 183 and not green_card_or_application and foreign_tax_home
                 and closer_connection_reviewed)
    return {"weighted_days": weighted, "substantial_presence": meets, "closer_connection_exception": exception,
            "file_form_8840": exception, "resident_by_presence": meets and not exception,
            "sources": dict(SOURCES)}
