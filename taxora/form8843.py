"""Form 8843 (2025): excluded days and the line 8, 12 and 13 consequences.

Source (pinned, data/irs-niche-2025-pdf-sha256.json): f8843--2025.pdf (line 4; line 8: a teacher or trainee
exempt for any part of 2 of the preceding 6 years cannot exclude days without the exception; line 12: a
student exempt for more than 5 calendar years must establish no intent to reside permanently).

Visa status and whether an exception applies are reviewed answers. The substantial presence test is in
taxora/substantial_presence_test.py. Not built: printing and the athlete and medical attachments.
"""
from taxora.diagnostics import refuse
from taxora.niche_inputs import require_reviewed

FORM = "Form 8843"
SOURCES = {"f8843--2025.pdf": "b685fcb296ae6a86ee47d82ceaa5a7b64f0a04e1749420e89d6ddde5ab5a63c8"}
CATEGORIES = ("teacher_trainee", "student", "athlete", "medical")


def statement(*, category, days_2025, excluded_days, reviewed, exempt_years_prior=0, exception_met=False,
              applied_for_residence=False):
    """exempt_years_prior: calendar years with any exempt status (last 6 for teachers, all for students)."""
    require_reviewed(FORM, "4", reviewed)
    if category not in CATEGORIES:
        raise refuse(FORM, "1", "Unknown category.", "Use teacher_trainee, student, athlete or medical.")
    for line, value, top in (("4a", days_2025, 365), ("4b", excluded_days, 365), ("8", exempt_years_prior, 200)):
        if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= top:
            raise refuse(FORM, line, f"Line {line} needs a whole number.", "Enter it.")
    if excluded_days > days_2025:
        raise refuse(FORM, "4b", "Excluded days exceed days present.", "Correct line 4b.")
    allowed, needs_statement = excluded_days, False
    if category == "teacher_trainee" and exempt_years_prior >= 2 and not exception_met:
        allowed = 0
    if category == "student":
        needs_statement = exempt_years_prior >= 5
        if needs_statement and not exception_met:
            allowed = 0
    return {"4b": allowed, "statement_of_intent_required": needs_statement,
            "applied_for_residence": bool(applied_for_residence), "countable_days_2025": days_2025 - allowed,
            "sources": dict(SOURCES)}
