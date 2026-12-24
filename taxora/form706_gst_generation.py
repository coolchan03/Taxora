"""Generation assignment and skip persons for the GST tax (Form 706 Schedules R and R-1, Form 709
Schedule D), from the i706 (Rev. 9-2025) "Determining Which Transfers Are Direct Skips" rules.

Generations count down from the transferor (0); a natural person two or more generations below is a skip
person.
  1. A lineal descendant of a grandparent of the transferor: generations between the grandparent and the
     beneficiary less those between the grandparent and the transferor (2) -- a child is 1, a grandchild 2,
     a niece or nephew 1, a grandniece 2.
  2. A lineal descendant of a grandparent of a spouse or former spouse: generations between the grandparent and
     the beneficiary less those between the grandparent and the spouse (2).
  3. Anyone ever married to a person in (1) or (2) takes that person's generation; anyone ever married to the
     transferor is in the transferor's generation. Adoption and half-blood count as whole-blood.
  5. Anyone else by birth date: born not more than 12 1/2 years after the transferor, generation 0; more than
     12 1/2 but not more than 37 1/2, generation 1; a new generation every 25 years after that.
  When more than one rule applies, the youngest generation that applies is used.
  Predeceased parent (section 2651(e)): a descendant of a parent of the transferor (or of the transferor's
  spouse or former spouse) whose parent (also such a descendant) died before the transfer was subject to estate or gift tax -- or, for a transfer at death, no
  later than 90 days after it -- is one generation below the lower of the transferor's generation or that
  of the youngest living ancestor who is also a descendant of the transferor's parent. It doesn't apply to an
  individual who isn't a lineal descendant of the transferor (or of the transferor's spouse or former spouse) when
  the transferor has living lineal descendants (lineal_descendant_of_transferor covers both).
  Charitable organizations and trusts described in sections 511(a)(2) and 511(b)(2) are in the transferor's
  generation. A trust is a skip person if all interests in it are held by skip persons, or if no one holds an
  interest and future distributions or terminations can go only to skip persons; charitable remainder annuity
  trusts, unitrusts and pooled income funds are never skip persons.
Whether a person holds an "interest" in a trust (a present right to, or permissible current recipient of,
income or corpus) is entered.
"""
import datetime


def _add_months(d, months):
    y, m = divmod(d.month - 1 + months, 12)
    year, month = d.year + y, m + 1
    last = (datetime.date(year + (month == 12), month % 12 + 1, 1) - datetime.timedelta(days=1)).day
    return datetime.date(year, month, min(d.day, last))


def _by_birth(transferor_birth, birth):
    """Born not more than 12 1/2 years after the transferor: 0; not more than 37 1/2: 1; then every 25 years."""
    a, b = datetime.date.fromisoformat(transferor_birth), datetime.date.fromisoformat(birth)
    gen, months = 0, 150  # 12 1/2 years
    while b > _add_months(a, months):
        gen, months = gen + 1, months + 300
    return gen


def generation(person, *, transferor_birth=None):
    """person: {"kind": "family" | "spouse_family" | "married_to" | "spouse" | "unrelated" | "charity",
    "generations_from_grandparent" (family / spouse_family: the beneficiary's generations below the common
    grandparent), "married_to_generation" (married_to), "birth_date" (unrelated only, section 2651(d)),
    "predeceased_parent": {"lineal_descendant_of_transferor": bool, "transferor_has_living_descendants": bool,
    "youngest_living_ancestor_generation": int or None}} (only for a descendant of the transferor's parent)."""
    if type(person) is not dict or person.get("kind") not in ("family", "spouse_family", "married_to", "spouse",
                                                               "unrelated", "charity"):
        raise ValueError("Each GST transferee needs a kind: family, spouse_family, married_to, spouse, unrelated or "
                         "charity.")
    kind = person["kind"]
    options = []
    if kind in ("family", "spouse_family"):
        n = person.get("generations_from_grandparent")
        if type(n) is not int or n < 0:
            raise ValueError("Give generations_from_grandparent as a whole number.")
        options.append(n - 2)
    elif kind == "married_to":
        g = person.get("married_to_generation")
        if type(g) is not int:
            raise ValueError("Give married_to_generation as a whole number.")
        options.append(g)
    elif kind in ("spouse", "charity"):
        options.append(0)
    if person.get("birth_date") and kind != "unrelated":
        raise ValueError("The birth-date rule applies only to a transferee not placed by family or marriage "
                         "(section 2651(d)); give no birth_date for this kind.")
    if kind == "unrelated" and person.get("birth_date"):
        if not transferor_birth:
            raise ValueError("A generation by birth date needs the transferor's birth date.")
        options.append(_by_birth(transferor_birth, person["birth_date"]))
    if not options:
        raise ValueError("An unrelated transferee needs a birth date.")
    gen = max(options)  # the youngest generation that applies
    pp = person.get("predeceased_parent")
    if pp is not None and kind in ("family", "spouse_family"):
        if type(pp) is not dict:
            raise ValueError("predeceased_parent must be a dict.")
        lineal = pp.get("lineal_descendant_of_transferor")
        if lineal is True or not pp.get("transferor_has_living_descendants"):
            anc = pp.get("youngest_living_ancestor_generation")
            gen = min(gen, max(0, anc if anc is not None else 0) + 1)
    return gen


def is_skip_person(person, *, transferor_birth=None):
    return generation(person, transferor_birth=transferor_birth) >= 2


def trust_is_skip_person(*, interest_holders, future_beneficiaries=(), charitable_remainder=False,
                         transferor_birth=None):
    """interest_holders: persons with a present right to, or who are permissible current recipients of, income
    or corpus; future_beneficiaries: those who can take on later distributions or terminations."""
    if charitable_remainder:
        return False
    if interest_holders:
        return all(is_skip_person(p, transferor_birth=transferor_birth) for p in interest_holders)
    return bool(future_beneficiaries) and all(is_skip_person(p, transferor_birth=transferor_birth)
                                              for p in future_beneficiaries)
