"""IRA and pension money that isn't taxed because of what was done with it, on a Form 1040 filing copy: rollovers, qualified
charitable distributions (QCD) and a public safety officer's health premiums (PSO), with the check boxes on lines 4c and 5c.

Sources: f1040--2025.pdf, pinned; the 2025 Form 1040 instructions (lines 4a to 5b) and Publication 590-B (2025), read as stored
web copies on 2027-01-01: $108,000 of QCDs for each filer, and $3,000 of premiums. The preparer enters the taxable amounts; this
checks that they leave out the money moved or given. Refused rather than guessed: gifts beside Form 8606 or after an IRA
deduction at 70 1/2, a split-interest gift, and an HSA funding distribution.

For 2026: f1040--2026.pdf, pinned, and $111,000 of QCDs from IRS Notice 2025-67, read as a stored web copy on 2027-01-02. The 2026
instructions are not posted, so the facts asked follow the 2025 ones.
"""
from decimal import Decimal

from .individual_schedules import _no, _whole_amount, check_age_blind

ENTRIES = {"rollovers": ("ira", "pension"), "charitable_ira_gifts": ("taxpayer", "spouse"), "public_safety_premiums": ("amount",)}
FACTS = {
    "rollovers": ("moved_directly_or_within_60_days", "no_more_than_one_ira_to_ira_rollover_by_hand_in_12_months",
                  "nothing_moved_to_a_roth_account_from_another_kind"),
    "charitable_ira_gifts": ("each_giver_was_70_and_a_half_on_the_day_of_each_gift", "paid_by_the_ira_directly_to_public_charities_with_receipts",
                             "no_ira_deduction_ever_taken_for_a_year_the_giver_was_70_and_a_half", "not_also_deducted_on_schedule_a",
                             "not_from_an_active_sep_or_simple_ira"),
    "public_safety_premiums": ("retired_public_safety_officer_because_of_age_or_disability", "premiums_for_the_officer_spouse_or_dependents",
                               "plan_is_from_the_officers_former_agency", "premiums_not_also_deducted")}
GIFT_LIMIT, PREMIUM_LIMIT = {2025: Decimal("108000"), 2026: Decimal("111000")}, Decimal("3000")
BOXES_2026 = {"ira_moved": "cb48", "given": "cb49", "pension_moved": "cb51", "premiums": "cb52"}
BOXES = {"ira_moved": "cb44", "given": "cb45", "pension_moved": "cb47", "premiums": "cb48"}


def _amounts(q, name):
    """{part: amount} of one entry, zeros without it."""
    parts = [part for part in ENTRIES[name] if part != "spouse" or "spouse" in q]
    if name not in q:
        return dict.fromkeys(parts, Decimal(0))
    given = q[name]
    if type(given) is not dict or set(given) != {*parts, "facts"}:
        raise _no(f"{name} needs exactly: " + ", ".join([*parts, "facts"]) + ".")
    facts = given["facts"]
    wrong = [fact for fact in FACTS[name] if type(facts) is not dict or facts.get(fact) is not True]
    if wrong or set(facts) != set(FACTS[name]):
        raise _no(f"{name} needs these facts true: " + ", ".join(wrong or FACTS[name]) + ".", "Otherwise figure the taxable amount by hand.")
    have = {part: _whole_amount(given[part], f"{name} {part}") for part in parts}
    if not any(have.values()):
        raise _no(f"{name} has no amount.", f"Remove the {name} entry.")
    return have


def figure(q):
    """{"ira": untaxed IRA money, "boxes": Form 1040 check boxes}, or None without any of the entries."""
    if not set(ENTRIES) & set(q):
        return None
    if "retirement" not in q:
        raise _no("Rollovers, charitable IRA gifts and public safety premiums need the retirement entry too.")
    old = {who for who, row in check_age_blind(q).items() if row.get("born_before_1961_01_02")}
    rows = [q["retirement"].get(account, {"gross": "0", "taxable": "0"}) for account in ("ira", "pension")]
    return _checked(q, [[_whole_amount(row[key], f"{account} {key}") for key in ("gross", "taxable")]
                        for account, row in zip(("ira", "pension"), rows)], old, 2025, BOXES)


def figure_2026(q, income):
    """The same for a 2026 return. `income` has the amounts of Form 1040 lines 4a to 5b."""
    if not set(ENTRIES) & set(q):
        return None
    old = {who for who in ("taxpayer", "spouse") if q.get(who, {}).get("born_before_1962")}
    return _checked(q, [(income["ira_distributions"], income["ira_taxable"]), (income["pensions"], income["pensions_taxable"])], old, 2026, BOXES_2026)


def _checked(q, accounts, old, year, boxes):
    moved, gifts, premiums = (_amounts(q, name) for name in ENTRIES)
    given, most = sum(gifts.values()), GIFT_LIMIT[year]
    for who, gift in gifts.items():
        if gift > most:
            raise _no(f"The {who}'s charitable IRA gifts are over ${most:,.0f}, the most that can be left out for {year}.")
        if gift and who not in old:
            raise _no(f"charitable_ira_gifts {who} must be at least 70 1/2, but the age question says under 65.", "Correct one of them.")
    if given and "ira_basis" in q:
        raise _no("Charitable IRA gifts beside Form 8606 are not figured here.", "Prepare Form 8606 by hand.")
    if premiums["amount"] > PREMIUM_LIMIT:
        raise _no("No more than $3,000 of a public safety officer's premiums can be left out.")
    for (gross, taxable), label, untaxed in zip(accounts, ("IRA", "pension"), (moved["ira"] + given, moved["pension"] + premiums["amount"])):
        if taxable + untaxed > gross:
            raise _no(f"The {label} total of ${gross:,.2f} is less than its taxable part of ${taxable:,.2f} and the ${untaxed:,.2f} "
                      "moved, given or used for premiums.", "The total includes that money, and the taxable part leaves it out.")
    used = {"ira_moved": moved["ira"], "given": given, "pension_moved": moved["pension"], "premiums": premiums["amount"]}
    return {"ira": moved["ira"] + given, "boxes": {(1, boxes[name]): "X" for name, amount in used.items() if amount}}
