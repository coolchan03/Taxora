"""Form 990 (2025) Part VII Compensation: Section A lines 1b-5 and Section B lines 1-2, feeding
Part IV line 23 (Schedule J).

Source (pinned, verified against data/irs-2025-pdf-sha256.json): f990--2025.pdf Part VII.
  Section A: persons listed on line 1a with columns (D) reportable compensation from the
    organization, (E) from related organizations, (F) estimated other compensation; (C) one
    position box unless the person is both an officer and a director/trustee; 1b subtotal;
    1c continuation-sheet totals; 1d = 1b + 1c; line 2 count of individuals with more than
    $100,000 of reportable compensation from the organization; line 3 (a former officer,
    director, trustee, key employee or highest compensated employee is listed); line 4 (the sum
    of reportable and other compensation from the organization and related organizations is
    greater than $150,000 for anyone listed); line 5 (compensation from an unrelated
    organization or individual for services rendered to the organization).
  Section B: up to five highest compensated independent contractors paid more than $100,000;
    line 2 count of all such contractors.

Listing rules enforced (printed on line 1a): a current highest compensated employee must have
more than $100,000 of reportable compensation (columns D + E) and at most five are listed; a
former officer, key employee or highest compensated employee needs more than $100,000 and a
former director or trustee more than $10,000.

Refused (ValueError): a negative amount; a person with no position box or with more than one box
other than officer together with a director or trustee; a listing below its printed threshold;
more than five highest compensated employees or independent contractors; a line 2 count smaller
than the people listed above $100,000; an unreviewed input set.
Not built: key employee and officer definitions, the order of listing, hours, and Schedule J.
"""
from decimal import Decimal

from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")
HUNDRED_K = Decimal("100000")
TEN_K = Decimal("10000")
LINE4_LIMIT = Decimal("150000")
BOXES = ("individual_trustee", "institutional_trustee", "officer", "key_employee",
         "highest_compensated", "former")
FORMER_ROLES = ("officer", "key_employee", "highest_compensated", "director_trustee")


def _amt(label, value):
    if value is None:
        raise refuse('Form 990', 'n/a', f"Missing Form 990 Part VII amount: {label}; enter 0.00 if none.", f"Missing Form 990 Part VII amount: {label}; enter 0.00 if none.")
    amount = money(value if isinstance(value, str) else str(value))
    if amount < ZERO:
        raise refuse('Form 990', 'n/a', f"Form 990 Part VII {label} can't be negative.", f"Form 990 Part VII {label} can't be negative.")
    return amount


def _check_boxes(person):
    boxes = [b for b in BOXES if person.get(b) is True]
    if not boxes:
        raise refuse('Form 990', 'n/a', f"Form 990 Part VII {person.get('name')}: check a position box.", f"Form 990 Part VII {person.get('name')}: check a position box.")
    if len(boxes) > 1:
        allowed = ({"officer", "individual_trustee"}, {"officer", "institutional_trustee"})
        if set(boxes) not in allowed:
            raise refuse('Form 990', 'n/a', f"Form 990 Part VII {person.get('name')}: only a person who is both "
                             "an officer and a director/trustee may check more than one box.", f"Form 990 Part VII {person.get('name')}: only a person who is both "
                             "an officer and a director/trustee may check more than one box.")
    return boxes


def section_a(*, persons, continuation_total, line2_count, line5, reviewed):
    """persons: list of dicts with name, boxes (BOXES flags), d, e, f and, for a former person,
    former_role (FORMER_ROLES). continuation_total: line 1c amount per column {"d","e","f"}."""
    if reviewed is not True:
        raise refuse('Form 990', 'n/a', "Form 990 Part VII requires an explicitly reviewed input set.", "Form 990 Part VII requires an explicitly reviewed input set.")
    if not isinstance(line5, bool):
        raise refuse('Form 990', '5', "Form 990 Part VII line 5 needs an explicit Yes or No.", "Form 990 Part VII line 5 needs an explicit Yes or No.")
    rows = []
    hce = 0
    over_100k = 0
    for person in persons:
        _check_boxes(person)
        d, e, f = (_amt(f"{person.get('name')} column {c}", person.get(c)) for c in "def")
        rows.append((person, d, e, f))
        if person.get("former") is True:
            role = person.get("former_role")
            if role not in FORMER_ROLES:
                raise refuse('Form 990', 'n/a', f"Form 990 Part VII {person.get('name')}: a former person needs "
                                 f"former_role in {FORMER_ROLES}.", f"Form 990 Part VII {person.get('name')}: a former person needs "
                                 f"former_role in {FORMER_ROLES}.")
            limit = TEN_K if role == "director_trustee" else HUNDRED_K
            if d + e <= limit:
                raise refuse('Form 990', 'n/a', f"Form 990 Part VII {person.get('name')}: a former {role} is "
                                 f"listed only above ${limit:,.0f} of reportable compensation.", f"Form 990 Part VII {person.get('name')}: a former {role} is "
                                 f"listed only above ${limit:,.0f} of reportable compensation.")
        elif person.get("highest_compensated") is True:
            hce += 1
            if d + e <= HUNDRED_K:
                raise refuse('Form 990', 'n/a', f"Form 990 Part VII {person.get('name')}: a highest compensated "
                                 "employee is listed only above $100,000 of reportable "
                                 "compensation.", f"Form 990 Part VII {person.get('name')}: a highest compensated "
                                 "employee is listed only above $100,000 of reportable "
                                 "compensation.")
        if d > HUNDRED_K:
            over_100k += 1
    if hce > 5:
        raise refuse('Form 990', 'n/a', "Form 990 Part VII lists at most five highest compensated employees.", "Form 990 Part VII lists at most five highest compensated employees.")
    cont = {c: _amt(f"line 1c column {c}", continuation_total.get(c)) for c in "def"}
    l1b = {c: sum((r[i] for r in rows), ZERO) for i, c in ((1, "d"), (2, "e"), (3, "f"))}
    l1d = {c: l1b[c] + cont[c] for c in "def"}
    l2 = int(line2_count)
    if l2 < over_100k:
        raise refuse('Form 990', '2', "Form 990 Part VII line 2 is smaller than the number of people listed "
                         "with more than $100,000 of reportable compensation.", "Form 990 Part VII line 2 is smaller than the number of people listed "
                         "with more than $100,000 of reportable compensation.")
    line3 = any(p.get("former") is True for p, *_ in rows)
    line4 = any(d + e + f > LINE4_LIMIT for _, d, e, f in rows)
    return {"1b": l1b, "1c": cont, "1d": l1d, "2": l2, "3": line3, "4": line4, "5": line5,
            "part_iv_line_23": line3 or line4 or line5}


def section_b(*, contractors, line2_count, reviewed):
    """contractors: list of {"name", "compensation"} (up to five, each above $100,000)."""
    if reviewed is not True:
        raise refuse('Form 990', 'n/a', "Form 990 Part VII requires an explicitly reviewed input set.", "Form 990 Part VII requires an explicitly reviewed input set.")
    if len(contractors) > 5:
        raise refuse('Form 990', 'n/a', "Form 990 Part VII Section B lists at most five independent contractors.", "Form 990 Part VII Section B lists at most five independent contractors.")
    total = ZERO
    for c in contractors:
        amount = _amt(f"contractor {c.get('name')}", c.get("compensation"))
        if amount <= HUNDRED_K:
            raise refuse('Form 990', 'n/a', f"Form 990 Part VII Section B {c.get('name')}: listed only above "
                             "$100,000 of compensation.", f"Form 990 Part VII Section B {c.get('name')}: listed only above "
                             "$100,000 of compensation.")
        total += amount
    count = int(line2_count)
    if count < len(contractors):
        raise refuse('Form 990', '2', "Form 990 Part VII Section B line 2 is smaller than the number listed.", "Form 990 Part VII Section B line 2 is smaller than the number listed.")
    return {"listed": len(contractors), "total": total, "2": count}
