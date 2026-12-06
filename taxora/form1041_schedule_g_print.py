"""Form 1041 (2025) Schedule G, Tax Computation and Payments, Parts I and II, and Other Information lines 1-15.

Sources and licence:
- Line numbers and captions: the printed 2025 Form 1041, references/federal/irs/2025/f1041--2025.pdf, page 3
  (Schedule G) and the Other Information block that follows it. U.S. government work. Captions were read from
  the extracted PDF text.
- OpenTaxSolver has no Form 1041 Schedule G code; nothing is copied from it.

Rules enforced here:
- Only printed line keys are accepted; unknown keys are refused.
- Amount lines print MISSING when blank, never 0.00. This module does not compute totals; the arithmetic for
  Schedule G line 1e, 2e, 3, 9, 12 and 19 is in taxora/form1041_chain.py and is not repeated here.
- Yes/No questions and "check here" boxes take True or False; a missing answer prints MISSING.
- Other Information questions use the key prefix "oi" (oi1 is printed line 1 of Other Information) so they do
  not collide with the Part I/II line numbers. Two fill-ins sit under Yes/No questions: "oi1amt" (tax-exempt
  income amount) and "oi3country" (name of the foreign country).
"""
from taxora.money import money

# Schedule G Part I and Part II amounts, printed caption, dot leaders removed.
AMOUNT_LINES = (
    ("1a", "Tax on taxable income. See instructions"),
    ("1b", "Tax on lump-sum distributions. Attach Form 4972"),
    ("1c", "Alternative minimum tax (from Schedule I (Form 1041), line 54)"),
    ("1d", "Amount from Form 4255, Part I, line 3, column (q)"),
    ("1e", "Total. Add lines 1a through 1d"),
    ("2a", "Foreign tax credit. Attach Form 1116"),
    ("2b", "General business credit. Attach Form 3800"),
    ("2c", "Credit for prior year minimum tax. Attach Form 8801"),
    ("2d", "Bond credits. Attach Form 8912"),
    ("2e", "Total credits. Add lines 2a through 2d"),
    ("3", "Subtract line 2e from line 1e. If zero or less, enter -0-"),
    ("4", "Tax on the ESBT portion of the trust (from ESBT Tax Worksheet, line 17). See instructions"),
    ("5", "Net investment income tax from Form 8960, line 21"),
    ("6a", "Amount from Form 4255, Part I, line 3, column (r)"),
    ("6b", "Recapture tax from Form 8611"),
    ("6c", "Other recapture taxes"),
    ("7", "Household employment taxes. Attach Schedule H (Form 1040)"),
    ("8", "Other taxes and amounts due"),
    ("9", "Total tax. Add lines 3 through 8. Enter here and on page 1, line 24"),
    ("10", "Current year's estimated tax payments and amount applied from preceding year's return"),
    ("11", "Estimated tax payments allocated to beneficiaries (from Form 1041-T)"),
    ("12", "Subtract line 11 from line 10"),
    ("13", "Tax paid with Form 7004. See instructions"),
    ("14", "Federal income tax withheld"),
    ("15", "Current year net 965 tax liability from Form 965-A, Part I, column (f) (see instructions)"),
    ("16", "Payments from Form 2439"),
    ("17", "Payments from Form 4136"),
    ("18a", "Elective payment election amount from Form 3800"),
    ("18b", "Other credits or payments (see instructions)"),
    ("18c", "Section 1062 applicable net tax liability. Enter amount from Form 1062, line 14"),
    ("19", "Total payments and section 1062 net tax liability deferred. Add lines 12 through 18c. Enter here "
           "and on page 1, line 26"),
)

# Other Information, Yes/No questions, printed caption.
YES_NO_LINES = (
    ("oi1", "Did the estate or trust receive tax-exempt income? If \"Yes,\" attach a computation of the allocation "
          "of expenses"),
    ("oi2", "Did the estate or trust receive all or any part of the earnings (salary, wages, and other compensation) "
          "of any individual by reason of a contract assignment or similar arrangement?"),
    ("oi3", "At any time during calendar year 2025, did the estate or trust have an interest in or a signature or other "
          "authority over a bank, securities, or other financial account in a foreign country? See the instructions "
          "for exceptions and filing requirements for FinCEN Form 114."),
    ("oi4", "During the tax year, did the estate or trust receive a distribution from, or was it the grantor of, or "
          "transferor to, a foreign trust? If \"Yes,\" the estate or trust may have to file Form 3520 and/or ensure "
          "that the foreign trust files Form 3520-A. See instructions."),
    ("oi5", "Did the estate or trust receive, or pay, any qualified residence interest on seller-provided financing? "
          "If \"Yes,\" see the instructions for the required attachment"),
    ("oi6", "If this is an estate or a complex trust making the section 663(b) election, check here. See instructions"),
    ("oi7", "To make a section 643(e)(3) election, attach Schedule D (Form 1041), and check here. See instructions"),
    ("oi8", "If the decedent's estate has been open for more than 2 years, attach an explanation for the delay in closing "
          "the estate, and check here"),
    ("oi9", "Are any present or future trust beneficiaries skip persons? See instructions"),
    ("oi10", "Was the trust a specified domestic entity required to file Form 8938 for the tax year? See the Instructions "
           "for Form 8938"),
    ("oi11a", "Did the estate or trust distribute S corporation stock for which it made a section 965(i) election?"),
    ("oi11b", "If \"Yes,\" did each beneficiary enter into an agreement to be liable for the net tax liability? "
            "See instructions"),
    ("oi12", "Did the estate or trust either make a section 965(i) election or enter into a transfer agreement as an "
           "eligible section 965(i) transferee for S corporation stock held on the last day of the tax year? "
           "See instructions"),
    ("oi13", "At any time during the tax year, did the estate or trust (a) receive (as a reward, award, or payment for "
           "property or services); or (b) sell, exchange, or otherwise dispose of a digital asset (or a financial "
           "interest in a digital asset)? See instructions"),
    ("oi14", "ESBTs only. Does the ESBT have a nonresident alien grantor? If \"Yes,\" see instructions"),
    ("oi15", "ESBTs only. Did the S portion of the trust claim a qualified business income deduction? If \"Yes,\" see "
           "instructions"),
)

# Fill-ins under a Yes/No question. Each has its own key because it shares a printed line number.
FILL_IN_LINES = (
    ("oi1amt", "Line 1: enter the amount of tax-exempt interest income and exempt-interest dividends"),
    ("oi3country", "Line 3: if \"Yes,\" enter the name of the foreign country"),
)

_AMOUNT = {k for k, _ in AMOUNT_LINES}
_YES_NO = {k for k, _ in YES_NO_LINES}
_FILL = {k for k, _ in FILL_IN_LINES}
MISSING = "MISSING"


class ScheduleGPrintError(ValueError):
    """Raised for an unknown line or a value of the wrong type."""


def _state(key, value):
    if key in _AMOUNT or key == "oi1amt":
        if value is None:
            return MISSING
        return format(money(value) if isinstance(value, str) else money(str(value)), ".2f")
    if key in _YES_NO:
        if value is None:
            return MISSING
        if not isinstance(value, bool):
            raise ScheduleGPrintError(f"Schedule G Other Information line {key} is a Yes/No question; give True or False.")
        return "Yes" if value else "No"
    if key == "oi3country":
        return MISSING if value is None else str(value)
    raise ScheduleGPrintError(f"Schedule G line {key!r} is not a printed line; refusing it.")


def render_schedule_g(values, *, estate_or_trust_name, ein):
    """Return printable text for Form 1041 Schedule G, Parts I-II and Other Information 1-15."""
    known = _AMOUNT | _YES_NO | _FILL
    unknown = [k for k in values if k not in known]
    if unknown:
        raise ScheduleGPrintError(f"Schedule G line {unknown[0]!r} is not a printed line; refusing it.")
    out = [
        "Form 1041 (2025) - Schedule G Tax Computation and Payments (see instructions)",
        f"Name of estate or trust: {estate_or_trust_name}    Employer identification number: {ein}",
        "-" * 120,
        "Part I -- Tax Computation",
    ]
    for key, caption in AMOUNT_LINES[:19]:
        out.append(f"{key:>5}  {caption[:92]:<92} {_state(key, values.get(key)):>20}")
    out.append("Part II -- Payments")
    for key, caption in AMOUNT_LINES[19:]:
        out.append(f"{key:>5}  {caption[:92]:<92} {_state(key, values.get(key)):>20}")
    out.append("Other Information")
    for key, caption in YES_NO_LINES:
        out.append(f"{key:>5}  {caption[:92]:<92} {_state(key, values.get(key)):>20}")
        if key == "oi1":
            out.append(f"{'oi1amt':>5}  {FILL_IN_LINES[0][1][:92]:<92} {_state('oi1amt', values.get('oi1amt')):>20}")
        if key == "oi3":
            out.append(f"{'oi3cty':>5}  {FILL_IN_LINES[1][1][:92]:<92} {_state('oi3country', values.get('oi3country')):>20}")
    return "\n".join(out) + "\n"
