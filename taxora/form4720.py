"""Form 4720 (2025), excise taxes under chapters 41 and 42: Schedules A-O and Parts I-III.

Sources (pinned, data/irs-niche-2025-pdf-sha256.json): f4720--2025.pdf (every rate and cap below is
printed on the form); i4720--2025.pdf. Each row is a reviewed act the preparer has decided is taxable.
The manager taxes apply only when ``managers`` is true (the knowing-participation tests are a legal
judgment). Caps are applied to each row. Entered: Part I lines 8 and 11, the Schedule J entity tax,
Schedule G lines 1-2. Initial taxes only: second-tier taxes, abatement and proration among several
liable persons are not computed. A person filing Part II enters their prorated shares, which may not
exceed the schedule's manager or person total.
"""
from decimal import ROUND_HALF_UP, Decimal, localcontext

from taxora.diagnostics import refuse
from taxora.money import arithmetic_context
from taxora.niche_inputs import ZERO, amount, lines, require_reviewed

FORM = "Form 4720"
SOURCES = {
    "f4720--2025.pdf": "82004d38faeea579bec47f697b33e8f4f65054c3993d8e1913b227c0748aba51",
    "i4720--2025.pdf": "b9b9a27656243738bdcbfebc2a419a896947eef55c098946d37a6fd889de2662",
}
# schedule: (organization or first-party rate, manager rate, manager cap per row)
ROWS = {
    "A": ("0.10", "0.05", "20000"), "D": ("0.10", "0.10", "10000"), "E": ("0.20", "0.05", "10000"),
    "F": ("0.10", "0.025", "5000"), "H": ("0.05", "0.05", None), "I": ("0.25", "0.10", "20000"),
    "K": ("0.20", "0.05", "10000"), "L": ("1.25", "0.10", "10000"),
}
PART_I = {"3": "D", "4": "E", "5": "F", "7": "H", "10": "K"}
PART_II = {"1": ("A",), "2": ("D",), "3": ("E",), "4": ("F",), "5": ("H",), "6": ("I",), "7": ("J",),
           "8": ("K",), "9": ("L",)}
SCHEDULES = ("A", "B", "C", "D", "E", "F", "G", "H", "I", "J", "K", "L", "M", "N", "O")


def _cent(value):
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _row_schedule(name, rows):
    rate, manager_rate, cap = ROWS[name]
    if type(rows) is not list or not rows:
        raise refuse(FORM, name, f"Schedule {name} needs a list of acts.", "Enter each act with its amount.")
    out = []
    for row in rows:
        if type(row) is not dict or set(row) != {"amount", "managers"} or type(row["managers"]) is not bool:
            raise refuse(FORM, name, f"Each Schedule {name} row needs an amount and a managers answer.",
                         "Set amount and managers.")
        value = amount(FORM, name, f"Schedule {name} amount", row["amount"])
        manager = ZERO
        if row["managers"]:
            manager = _cent(value * Decimal(manager_rate))
            if cap:
                manager = min(manager, Decimal(cap))
        out.append({"amount": value, "tax": _cent(value * Decimal(rate)), "manager_tax": manager})
    # Schedules A, I and L tax the self-dealer, disqualified person or donor, not the organization.
    return {"rows": out, "tax": sum((r["tax"] for r in out), ZERO),
            "manager_tax": sum((r["manager_tax"] for r in out), ZERO)}


def _schedule(name, given):
    if name in ROWS:
        return _row_schedule(name, given)
    if name == "B":
        e = lines(FORM, given, ("1", "2"))
        e["3"] = e["1"] + e["2"]
        e["tax"] = e["4"] = _cent(e["3"] * Decimal("0.30"))
        return e
    if name == "C":
        if type(given) is not list or not 1 <= len(given):
            raise refuse(FORM, "C", "Schedule C needs one entry per business enterprise column.", "Enter lines 3 and 4.")
        cols = []
        for col in given:
            e = lines(FORM, col, ("3", "4"))
            if e["4"] > e["3"]:
                raise refuse(FORM, "4", "Schedule C line 4 is more than line 3.", "Correct line 4.")
            e["5"] = e["3"] - e["4"]
            e["6"] = _cent(e["5"] * Decimal("0.10"))
            cols.append(e)
        return {"columns": cols, "tax": sum((c["6"] for c in cols), ZERO)}
    if name == "G":
        e = lines(FORM, given, ("1", "2"))
        e["3"] = max(e["1"], e["2"])
        e["tax"] = e["4"] = _cent(e["3"] * Decimal("0.25"))
        return e
    if name == "J":
        e = lines(FORM, given, ("entity_tax", "manager_transactions"))
        count = e["manager_transactions"]
        if count != int(count):
            raise refuse(FORM, "J", "The manager transaction count is a whole number.", "Enter the count.")
        return {"tax": e["entity_tax"], "manager_tax": Decimal("20000.00") * int(count)}
    if name == "M":
        if type(given) is not int or given < 1:
            raise refuse(FORM, "M", "Schedule M line 1 is the number of hospital facilities that failed.",
                         "Enter a whole number.")
        return {"1": given, "tax": Decimal("50000.00") * given}
    if name == "N":
        e = lines(FORM, given, ("c", "d"))
        e["total"] = e["c"] + e["d"]
        e["tax"] = _cent(e["total"] * Decimal("0.21"))
        return e
    e = lines(FORM, given, ("6f",))
    e["tax"] = e["7"] = _cent(e["6f"] * Decimal("0.014"))
    return e


def excise_return(*, filer, schedules=None, premiums_tax="0", crt_ubti_tax="0", person_shares=None,
                  payments="0", reviewed):
    require_reviewed(FORM, "1", reviewed)
    if filer not in ("organization", "person"):
        raise refuse(FORM, "1", "Say whether the organization or a person files.", "Enter organization or person.")
    given = dict(schedules or {})
    for name in given:
        if name not in SCHEDULES:
            raise refuse(FORM, str(name), "Unknown schedule.", "Use Schedules A through O.")
    with localcontext(arithmetic_context()):
        sch = {name: _schedule(name, value) for name, value in given.items()}

        def total(name, key="tax"):
            return sch[name][key] if name in sch else ZERO

        part_i = part_ii = None
        if filer == "organization":
            if person_shares is not None:
                raise refuse(FORM, "1", "Part II is for a person, not the organization.", "Remove the shares.")
            part_i = {"1": total("B"), "2": total("C")}
            part_i.update({line: total(name) for line, name in PART_I.items()})
            part_i.update({"6": total("G"), "8": amount(FORM, "8", "tax on premiums", premiums_tax),
                           "9": total("J"), "11": amount(FORM, "11", "trust unrelated business income tax", crt_ubti_tax),
                           "12": total("M"), "13": total("N"), "14": total("O")})
            part_i["15"] = sum(part_i.values(), ZERO)
            due = part_i["15"]
        else:
            if amount(FORM, "8", "tax on premiums", premiums_tax) or amount(FORM, "11", "trust tax", crt_ubti_tax):
                raise refuse(FORM, "8", "Lines 8 and 11 are taxes on the organization.", "Remove them.")
            part_ii = lines(FORM, person_shares, tuple(PART_II))
            for line, names in PART_II.items():
                # A, I and L: the first-party tax and the manager tax are both Part II liabilities.
                limit = sum((total(n, "manager_tax") + (total(n) if n in ("A", "I", "L") else ZERO)
                             for n in names), ZERO)
                if part_ii[line] > limit:
                    raise refuse(FORM, line, f"Part II line {line} is more than the schedule shows ({limit}).",
                                 "Complete the schedule and enter this person's share.")
            part_ii["10"] = sum(part_ii.values(), ZERO)
            due = part_ii["10"]
        paid = amount(FORM, "2", "payments", payments)
        part_iii = {"1": due, "2": paid, "3": max(due - paid, ZERO), "4": max(paid - due, ZERO)}
    return {"schedules": sch, "part_i": part_i, "part_ii": part_ii, "part_iii": part_iii, "sources": dict(SOURCES)}
