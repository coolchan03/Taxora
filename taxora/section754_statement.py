"""Section 754 election statement (26 CFR 1.754-1).

Source: 26 CFR 1.754-1 (law.cornell.edu, read 2026-12-14):
- (a): the election applies to all property distributions and transfers of interests in the year of the
  election and later years until revoked, and covers both section 734(b) and section 743(b).
- (b)(1): a written statement filed with the partnership return for the year of the distribution or
  transfer, filed by the due date including extensions; it sets forth the partnership's name and address
  and declares that the partnership elects under section 754 to apply the provisions of section 734(b)
  and section 743(b); no new election is needed while one is in effect; late elections go under 1.9100-1.
- (c)(1): revocation needs IRS approval, applied for within 30 days after the close of the year.
The statement wording below follows those elements; it carries no signature line because (b)(1) does
not call for one.
"""
import datetime

from .individual_payroll import WorkpaperError, guided

SOURCE = "26 CFR 1.754-1(a), (b)(1), (c)(1)"


def election_statement(*, partnership_name, address, ein, tax_year_ends, return_filed_on, due_date_with_extensions,
                       election_already_in_effect):
    """Return the election statement text and its timing check for the Form 1065 of the given year."""
    for label, v in (("partnership name", partnership_name), ("address", address)):
        if type(v) is not str or not v.strip() or len(v) > 200:
            raise guided("Section 754 election statement", label,
                f"Enter the {label}.",
                "Enter the " + label + ".")
    if type(ein) is not str or len(ein) != 10 or ein[2] != "-" or not (ein[:2] + ein[3:]).isdigit():
        raise guided("Section 754 election statement", "EIN",
            "Enter the EIN as 12-3456789.",
            "Enter the EIN as 12-3456789.")
    for d in (tax_year_ends, return_filed_on, due_date_with_extensions):
        if not isinstance(d, datetime.date):
            raise guided("Section 754 election statement", "Dates",
                "Give the dates as dates.",
                "Pass the dates as date values.")
    if type(election_already_in_effect) is not bool:
        raise guided("Section 754 election statement", "Existing election",
            "Say whether a section 754 election is already in effect.",
            "Answer whether a section 754 election is already in effect.")
    if election_already_in_effect:
        return {"statement": None, "timely": True,
                "note": "A valid election is in effect and not revoked, so no new election is needed.",
                "source": SOURCE}
    timely = return_filed_on <= due_date_with_extensions
    text = "\n".join([
        "Election under Section 754 of the Internal Revenue Code",
        f"{partnership_name.strip()}",
        f"{address.strip()}",
        f"EIN {ein}",
        f"Tax year ending {tax_year_ends.isoformat()}",
        (f"{partnership_name.strip()} hereby elects under section 754 to apply the provisions of section 734(b) "
         "and section 743(b) of the Internal Revenue Code."),
    ])
    note = ("Attach to the Form 1065 for this year; the election applies to this year and later years until "
            "revoked, and Schedule B question 10a is Yes with this year's effective date.")
    if not timely:
        note = ("The return is past its due date with extensions, so the election is late; relief is only under "
                "26 CFR 301.9100 (1.754-1(b)(1)).")
    return {"statement": text if timely else None, "draft_statement": text, "timely": timely, "note": note,
            "source": SOURCE}
