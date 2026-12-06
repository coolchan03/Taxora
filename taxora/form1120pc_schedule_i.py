"""Form 1120-PC (2025) Schedule I, Other Information: captions, answer entry and print model.

Note on the name: Form 1120-PC has no Schedule K. Its other-information schedule is Schedule I, which is what
this module covers.

Sources and licence:
- Line numbers and captions: the printed 2025 Form 1120-PC, references/federal/irs/2025/f1120pc--2025.pdf
  (Schedule I, pages 7 and 8). U.S. government work. Captions were read from the extracted PDF text.
- OpenTaxSolver has no Form 1120-PC code; nothing is copied from it.

Rules enforced here:
- Only printed line keys are accepted; unknown keys are refused.
- Yes/No questions take True (Yes) or False (No); a missing answer prints MISSING, never a default.
- Choice questions (line 1 method of accounting, line 2 kind of company) take one printed option or None.
- Amounts and percentages are entered as printed; a blank prints MISSING, never 0.00.
- No line is computed here. Schedule I has no arithmetic that this module performs.
"""
from taxora.money import money

# Yes/No questions, printed caption, dot leaders removed. Sub-items are printed as their own keys.
YES_NO_LINES = (
    ("3", "At the end of the tax year, did the corporation own, directly or indirectly, 50% or more of the voting "
          "stock of a domestic corporation? (For rules of attribution, see section 267(c).)"),
    ("4", "Is the corporation a subsidiary in an affiliated group or a parent-subsidiary controlled group?"),
    ("5", "At the end of the tax year, did any individual, partnership, corporation, estate, or trust own, directly "
          "or indirectly, 50% or more of the corporation's voting stock? (For rules of attribution, see section 267(c).)"),
    ("6", "At any time during the tax year, did one foreign person own, directly or indirectly, at least 25% of "
          "(a) the total voting power of all classes of stock of the corporation entitled to vote, or (b) the total "
          "value of all classes of stock of the corporation?"),
    ("8", "Does the corporation discount any of the loss reserves shown on its annual statement?"),
    ("10", "If the corporation has an NOL for the tax year and is electing to forgo the carryback period, check here"),
    ("12", "Is the corporation required to file Schedule UTP (Form 1120), Uncertain Tax Position Statement? "
           "See instructions"),
    ("13", "If the corporation is a Blue Cross or Blue Shield organization described in section 833(c)(2), or other "
           "organization described in section 833(c)(3), did it meet the medical loss ratio (MLR) requirements of "
           "section 833(c)(5)?"),
    ("14a", "If a small company as defined in section 831(b)(2) and elects under section 831(b)(2)(A)(iii) to be "
            "taxed on taxable investment income: Does the corporation satisfy the diversification requirements of "
            "section 831(b)(2)(B)(i)(l) because no more than 20% of the net written premiums (or, if greater, direct "
            "written premiums) of the corporation for the tax year is attributable to any one policyholder?"),
    ("14b", "If \"No\" to line 14a, does the corporation satisfy the diversification requirements of section "
            "831(b)(2)(B)(i)(II)?"),
    ("15", "Does the corporation have gross receipts of at least $500 million in any of the 3 preceding tax years? "
           "(See section 59A(e)(2) and (3).) If \"Yes,\" complete and attach Form 8991."),
    ("16", "During the tax year, did the corporation pay or accrue any interest or royalty for which the deduction is "
           "not allowed under section 267A? See instructions."),
    ("17", "Did the corporation have an election under section 163(j) for any real property trade or business or any "
           "farming business in effect during the tax year? See instructions"),
    ("18", "Is the corporation required to file Form 8990, Limitation on Business Interest Expense Under Section "
           "163(j), to calculate the amount of deductible business interest? See instructions"),
    ("19", "Is the corporation a member of a controlled group? If \"Yes,\" attach Schedule O (Form 1120). "
           "See instructions"),
    ("20a", "Corporate Alternative Minimum Tax: Was the corporation an applicable corporation under section 59(k)(1) "
            "in any prior tax year?"),
    ("20b", "Is the corporation an applicable corporation under section 59(k)(1) in the current tax year because the "
            "corporation was an applicable corporation in the prior tax year? If \"Yes,\" complete and attach Form 4626."),
    ("20c", "Does the corporation meet the requirements of the safe harbor method as provided under section "
            "59(k)(3)(A) for the current tax year? See instructions. If \"No,\" complete and attach Form 4626."),
)

# Amount lines (dollars), printed caption.
AMOUNT_LINES = (
    ("7a1", "Enter the total unpaid losses shown on the corporation's annual statement: For the current tax year"),
    ("7a2", "Enter the total unpaid losses shown on the corporation's annual statement: For the previous tax year"),
    ("7b1", "Enter the total unpaid loss adjustment expenses shown on the corporation's annual statement: "
            "For the current tax year"),
    ("7b2", "Enter the total unpaid loss adjustment expenses shown on the corporation's annual statement: "
            "For the previous tax year"),
    ("9", "Enter the amount of tax-exempt interest received or accrued during the tax year"),
    ("11", "Enter the available NOL carryover from prior tax years. (Don't reduce it by any deduction on "
           "Schedule A, line 36b.)"),
    ("13a", "Section 833(c)(5) MLR numerator"),
    ("13b", "Section 833(c)(5) MLR denominator"),
    ("16amt", "Line 16, \"If 'Yes,' enter the total amount of the disallowed deductions\""),
)

# Fill-in blanks that sit under a Yes/No question. They use their own keys ("5pct", "16amt") because
# the Yes/No question and its fill-in share a printed line number.
PERCENT_LINES = (
    ("5pct", "Line 5, \"If 'Yes,' enter percentage owned\""),
    ("6a", "If \"Yes\" to line 6: a Percentage owned, and"),
    ("13c", "Section 833(c)(5) MLR"),
)

# Choice questions: one printed option, or None when blank.
CHOICE_LINES = (
    ("1", "Check method of accounting", ("Cash", "Accrual", "Other (specify)")),
    ("2", "Check box for kind of company", ("Mutual", "Stock")),
)

_YES_NO = {k for k, _ in YES_NO_LINES}
_AMOUNT = {k for k, _ in AMOUNT_LINES}
_PERCENT = {k for k, _ in PERCENT_LINES}
_CHOICE = {k: opts for k, _, opts in CHOICE_LINES}
MISSING = "MISSING"


class ScheduleIError(ValueError):
    """Raised for an unknown line, a wrong answer type, or an option that is not printed."""


def _amount(value):
    return format(money(value) if isinstance(value, str) else money(str(value)), ".2f")


def _state(key, value):
    if key in _YES_NO:
        if value is None:
            return MISSING
        if not isinstance(value, bool):
            raise ScheduleIError(f"Schedule I line {key} is a Yes/No question; give True or False.")
        return "Yes" if value else "No"
    if key in _CHOICE:
        if value is None:
            return MISSING
        if value not in _CHOICE[key]:
            raise ScheduleIError(f"Schedule I line {key} has no option {value!r}.")
        return value
    if key in _AMOUNT:
        return MISSING if value is None else _amount(value)
    if key in _PERCENT:
        return MISSING if value is None else f"{value}%"
    raise ScheduleIError(f"Schedule I line {key!r} is not a printed line; refusing it.")


def render_schedule_i(values, *, entity_name, ein):
    """Return printable text for Form 1120-PC Schedule I. values maps printed keys to answers."""
    known = _YES_NO | _AMOUNT | _PERCENT | set(_CHOICE)
    unknown = [k for k in values if k not in known]
    if unknown:
        raise ScheduleIError(f"Schedule I line {unknown[0]!r} is not a printed line; refusing it.")
    out = [
        "Form 1120-PC (2025) - Schedule I Other Information (see instructions)",
        f"Name of corporation: {entity_name}    Employer identification number: {ein}",
        "-" * 120,
    ]
    for key, caption, _ in CHOICE_LINES:
        out.append(f"{key:>5}  {caption:<90} {_state(key, values.get(key)):>20}")
    for key, caption in YES_NO_LINES:
        out.append(f"{key:>5}  {caption[:90]:<90} {_state(key, values.get(key)):>20}")
    for key, caption in AMOUNT_LINES:
        out.append(f"{key:>5}  {caption[:90]:<90} {_state(key, values.get(key)):>20}")
    for key, caption in PERCENT_LINES:
        out.append(f"{key:>5}  {caption[:90]:<90} {_state(key, values.get(key)):>20}")
    return "\n".join(out) + "\n"
