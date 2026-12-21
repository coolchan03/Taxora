"""2025 Form 3800 Part III and IV credit arithmetic and bounded vintage roll.

Sources: 2025 Form 3800 (`references/federal/irs/2025/f3800--2025.pdf`, SHA-256
cdfb169a69206370955214883611058e5d31ec89542e14cb7dccebdb7feef555) and Instructions
(`references/federal/irs/2025/i3800--2025.pdf`, SHA-256
97e4570dab8ffdfad85f43c1582f4167d05fce5a86033f60570d0a39a49a146e).

The roll models one credit class at a time, uses oldest vintages first, and expires
unused credit after the twentieth carryforward year. Credit limits are reviewed inputs.
Carrybacks, specified-credit ordering across classes, passive activity limits, source-form
credit computations, payroll-tax elections, death/cessation deductions, and election details
remain outside this workpaper.
"""
from decimal import Decimal, localcontext
import re

from taxora.money import money, arithmetic_context

from taxora.diagnostics import refuse

FORM = "Form 3800"
ZERO = Decimal("0.00")
FORM_SOURCE = {"title": "IRS 2025 Form 3800", "path": "references/federal/irs/2025/f3800--2025.pdf",
               "sha256": "cdfb169a69206370955214883611058e5d31ec89542e14cb7dccebdb7feef555"}
INSTRUCTIONS_SOURCE = {"title": "IRS Instructions for Form 3800 (2025)",
                       "path": "references/federal/irs/2025/i3800--2025.pdf",
                       "sha256": "97e4570dab8ffdfad85f43c1582f4167d05fce5a86033f60570d0a39a49a146e"}
_CARRYBACK_YEARS = {"general": 1, "marginal_oil_gas": 5, "section_6417_b": 3}
_PART_III_LINES = (
    "1a", "1b", "1c", "1d", "1e", "1f", "1g", "1h", "1i", "1j", "1k", "1l", "1m",
    "1n", "1o", "1p", "1q", "1s", "1t", "1u", "1v", "1w", "1x", "1y", "1aa", "1bb",
    "1cc", "1dd", "1ee", "1ff", "1gg", "1zz", "3", "4a", "4b", "4c", "4d", "4e",
    "4f", "4g", "4h", "4i", "4j", "4k", "4z",
)
_PART_III_REQUIRED = {"line", "passive", "passive_allowed", "nonpassive", "passive_transfer",
                      "nonpassive_transfer", "epe", "applied"}
_PART_III_OPTIONAL = {"item_count", "registration_number", "credit_entity_ein"}
_PART_IV_LINES = (
    "1a", "1b", "1c", "1d", "1e", "1f", "1g", "1h", "1i", "1j", "1k", "1l", "1m",
    "1n", "1o", "1p", "1q", "1s", "1t", "1u", "1v", "1w", "1x", "1y", "1aa", "1bb",
    "1cc", "1dd", "1ee", "1ff", "1gg", "1zz", *("2" + letter for letter in "abcdefghijklmnopqrstuvwx"),
    "2zz", "3", "4a", "4b", "4c", "4d", "4e", "4f", "4g", "4h", "4i", "4j", "4k", "4y", "4z",
)
_PART_IV_REQUIRED = {"line", "origin_year", "passive_before", "passive_after", "nonpassive",
                     "applied", "adjusted"}


def _exact_amount(value, label):
    amount = money(str(value))
    if amount.as_tuple().exponent < -2:
        raise refuse('Form 3800', 'n/a', f"{label} cannot have fractions of a cent.", 'Enter the amount in whole cents (for example 12.34).')
    return amount


def part_iii_detail(items) -> dict:
    """Aggregate reviewed Part III detail into printed rows and lines 2, 5 and 6.

    Transfer amounts are split by passive status because Part I uses them differently.
    Source-form eligibility, passive limitations, registration identifiers, and elections
    remain reviewed facts; this routine only reconciles their entered monetary detail.
    """
    if type(items) is not list:
        raise refuse('Form 3800', 'n/a', "Form 3800 Part III detail must be a list.", 'Give the Part III detail as a list of entries.')
    totals = {line: {key: ZERO for key in ("d", "e", "f", "h", "i")}
              for line in _PART_III_LINES}
    grouped = {line: {"passive": ZERO, "nonpassive": ZERO, "passive_transfer": ZERO,
                      "passive_allowed": ZERO, "nonpassive_transfer": ZERO, "epe": ZERO,
                      "applied": ZERO, "item_count": None, "registration_numbers": set(),
                      "credit_entity_eins": set()}
               for line in _PART_III_LINES}
    with localcontext(arithmetic_context()):
        for item in items:
            if type(item) is not dict or not _PART_III_REQUIRED <= set(item) \
                    or set(item) - (_PART_III_REQUIRED | _PART_III_OPTIONAL):
                raise refuse('Form 3800', 'n/a', "Each Part III item requires line, passive/nonpassive credits, transfer amounts, EPE and applied amount.", 'Check the entry meets: line, passive/nonpassive credits, transfer amounts, EPE and applied amount.')
            line = item["line"]
            if type(line) is not str or line not in _PART_III_LINES:
                raise refuse('Form 3800', 'n/a', "Part III credit line is unknown or reserved.", 'Enter a credit line that Part III of Form 3800 supports.')
            values = {key: _exact_amount(item[key], f"Part III {key}") for key in _PART_III_REQUIRED - {"line"}}
            passive = values["passive"]
            passive_allowed = values["passive_allowed"]
            nonpassive = values["nonpassive"]
            ptransfer = values["passive_transfer"]
            ntransfer = values["nonpassive_transfer"]
            epe = values["epe"]
            applied = values["applied"]
            if min(passive, passive_allowed, nonpassive, epe, applied) < ZERO:
                raise refuse('Form 3800', 'n/a', "Part III passive/nonpassive credits, EPE, and applied amounts cannot be negative.", 'Enter Part III passive/nonpassive credits, EPE, and applied amounts as zero or more.')
            if passive_allowed > passive:
                raise refuse('Form 3800', 'n/a', "Part III passive credit allowed cannot exceed the pre-limit amount.", 'Reduce Part III passive credit allowed so it is not more than the pre-limit amount.')
            if passive + ptransfer < ZERO or nonpassive + ntransfer < ZERO:
                raise refuse('Form 3800', 'n/a', "Part III transfer-out amount exceeds credits in its passive category.", 'Reduce Part III transfer-out amount so it is not more than credits in its passive category.')
            d, e, f = passive, nonpassive, ptransfer + ntransfer
            row = totals[line]
            for key, amount in (("d", d), ("e", e), ("f", f), ("h", epe), ("i", applied)):
                row[key] += amount
            detail = grouped[line]
            for key in ("passive", "passive_allowed", "nonpassive", "passive_transfer",
                        "nonpassive_transfer", "epe", "applied"):
                detail[key] += values[key]
            count = item.get("item_count")
            if count is not None:
                if type(count) is not int or count < 1:
                    raise refuse('Form 3800', 'n/a', "Part III item_count must be a positive integer when supplied.", 'Enter a whole number of 1 or more.')
                detail["item_count"] = (detail["item_count"] or 0) + count
            for key, target in (("registration_number", "registration_numbers"),
                                ("credit_entity_ein", "credit_entity_eins")):
                identifier = item.get(key)
                if identifier is not None:
                    if type(identifier) is not str or not identifier.strip():
                        raise refuse('Form 3800', 'n/a', f"Part III {key} must be nonempty text when supplied.", 'Enter one line of printable text for the field named in the message.')
                    detail[target].add(identifier.strip())

        for line, row in totals.items():
            row["g"] = grouped[line]["passive_allowed"] + row["e"] + row["f"]
            if row["i"] > row["g"]:
                raise refuse('Form 3800', 'n/a', "Part III amount applied cannot exceed column (g).", 'Reduce Part III amount applied so it is not more than column (g).')
            row["j"] = max(min(row["h"], row["g"] - row["i"]), ZERO)
        columns = ("d", "e", "f", "g", "h", "i", "j")
        line2 = {key: sum((totals[line][key] for line in _PART_III_LINES if line.startswith("1")), ZERO)
                 for key in columns}
        line3 = dict(totals["3"])
        line5 = {key: sum((totals[line][key] for line in _PART_III_LINES if line.startswith("4")), ZERO)
                 for key in columns}
        line6 = {key: line2[key] + line3[key] + line5[key] for key in columns}
    detail_rows = {}
    for line, row in totals.items():
        if any(row.values()):
            detail_rows[line] = {**row,
                "a": grouped[line]["item_count"],
                "b": sorted(grouped[line]["registration_numbers"]),
                "c": sorted(grouped[line]["credit_entity_eins"])}
    return {"lines": detail_rows,
            "totals": {"2": line2, "3": line3, "5": line5, "6": line6},
            "part_v_detail_required": any(len(row["b"]) > 1 or len(row["c"]) > 1
                                           for row in detail_rows.values()),
            "part_i": {
                "line1_nonpassive": line2["e"] + sum((grouped[line]["nonpassive_transfer"]
                    for line in grouped if line.startswith("1")), ZERO),
                "line2_passive": line2["d"] + sum((grouped[line]["passive_transfer"]
                    for line in grouped if line.startswith("1")), ZERO),
                "line4_carryforward_nonpassive": ZERO,
                "line5_carryback_nonpassive": ZERO,
            }}


def part_iv_detail(items, *, tax_year: int) -> dict:
    """Reconcile Part IV carryover records into printed rows and lines 5–7.

    The origin-year, passive limitation, applied amount, and recapture/adjustment are
    reviewed per-vintage inputs. Part VI breakdown counts and pass-through EINs are
    retained only when supplied; no unsupported provenance is inferred.
    """
    if type(tax_year) is not int or not 2010 <= tax_year <= 2100:
        raise refuse('Form 3800', 'n/a', "Form 3800 tax_year must be an integer from 2010 through 2100.", 'Enter a whole year from 2010 through 2100.')
    if type(items) is not list:
        raise refuse('Form 3800', 'n/a', "Form 3800 Part IV detail must be a list.", 'Give the Part IV detail as a list of entries.')
    output = {}
    carryforward_nonpassive = ZERO
    carryback_nonpassive = ZERO
    with localcontext(arithmetic_context()):
        for item in items:
            optional = {"part_vi_item_count", "pass_through_ein", "carryback", "history", "history_changed"}
            if type(item) is not dict or set(item) - (_PART_IV_REQUIRED | optional) \
                    or not _PART_IV_REQUIRED <= set(item):
                raise refuse('Form 3800', 'n/a', "Each Part IV vintage requires its source line, year, passive amounts, nonpassive amount, applied and adjusted amounts.", 'Enter its source line, year, passive amounts, nonpassive amount, applied and adjusted amounts.')
            if ("history" in item and (type(item["history"]) is not str or not item["history"].strip()
                                       or not item["history"].isprintable())):
                raise refuse('Form 3800', 'n/a', "Part IV credit history must be nonempty printable text.", 'Enter one line of printable text for the Part IV credit history.')
            if "history_changed" in item and type(item["history_changed"]) is not bool:
                raise refuse('Form 3800', 'n/a', "Part IV history-change review must be true or false.", 'Set the Part IV history-change review flag to true or false.')
            line = item["line"]
            year = item["origin_year"]
            if type(line) is not str or line not in _PART_IV_LINES:
                raise refuse('Form 3800', 'n/a', "Part IV credit line is unknown or reserved.", 'Enter a credit line that Part IV of Form 3800 supports.')
            if type(year) is not int:
                raise refuse('Form 3800', 'n/a', "Part IV origin year must be an integer.", 'Enter a whole number.')
            carryback = item.get("carryback", False)
            if type(carryback) is not bool or (carryback and year != tax_year + 1) \
                    or (not carryback and (year < 1900 or year >= tax_year)):
                raise refuse('Form 3800', 'n/a', "Part IV carrybacks must be explicitly marked and originate in the next tax year; carryforwards must predate the return year.", 'Mark each carryback and use next-year origin; set carryforward origins before the return year.')
            if not carryback and tax_year - year > 20:
                raise refuse('Form 3800', 'n/a', "Part IV carryforward origin year exceeds the 20-year carryforward period.", 'Reduce Part IV carryforward origin year so it is not more than the 20-year carryforward period.')
            if carryback and (type(year) is not int or year != tax_year + 1):
                raise refuse('Form 3800', 'n/a', "Part IV carryback origin year must be exactly one year after the return year.", 'Set the carryback origin year to the return year plus one.')
            numbers = {key: _exact_amount(item[key], f"Part IV {key}") for key in
                       ("passive_before", "passive_after", "nonpassive", "applied", "adjusted")}
            before, after, nonpassive, applied, adjusted = (numbers[k] for k in
                       ("passive_before", "passive_after", "nonpassive", "applied", "adjusted"))
            if min(numbers.values()) < ZERO or after > before:
                raise refuse('Form 3800', 'n/a', "Part IV credit amounts are negative or passive-limited amount exceeds pre-limit amount.", 'Enter zero or positive Part IV credit amounts, and keep the passive-limited amount at or below the pre-limit amount.')
            ein = item.get("pass_through_ein")
            if ein is not None and (type(ein) is not str or not re.fullmatch(r"[0-9]{2}-[0-9]{7}", ein)):
                raise refuse('Form 3800', 'n/a', "Part IV pass-through EIN must use NN-NNNNNNN format.", 'Enter the EIN as NN-NNNNNNN (two digits, hyphen, seven digits).')
            available = after + nonpassive
            if applied + adjusted > available:
                raise refuse('Form 3800', 'n/a', "Part IV applied and adjusted amounts exceed available carryover.", 'Reduce the applied or adjusted amount so it is within the available carryover.')
            if carryback and line.startswith("2") and line != "2zz":
                raise refuse('Form 3800', 'n/a', "Expired Part IV credits allow carryforwards only.", 'Remove the carryback for the expired credit and keep only carryforwards.')
            if carryback and line.startswith(("1", "2")):
                carryback_nonpassive += nonpassive
            elif line.startswith(("1", "2")):
                carryforward_nonpassive += nonpassive
            row = output.setdefault(line, {"a": None, "b": year, "c": set(), "d": ZERO, "e": ZERO,
                "f": ZERO, "g": ZERO, "h": ZERO, "i": ZERO, "part_vi_item_count": None})
            row["b"] = max(row["b"], year)
            ein_amounts = row.setdefault("_ein_amounts", {})
            if ein is not None:
                ein_amounts[ein] = ein_amounts.get(ein, ZERO) + available
            row["d"] += before
            row["e"] += after
            row["f"] += nonpassive
            row["g"] += applied
            row["h"] += adjusted
            row["i"] += available - applied - adjusted
            count = item.get("part_vi_item_count")
            if count is not None:
                if type(count) is not int or count < 0:
                    raise refuse('Form 3800', 'n/a', "Part IV Part VI item count must be a nonnegative integer.", 'Enter the item count as a whole number of 0 or more.')
                row["part_vi_item_count"] = (row["part_vi_item_count"] or 0) + count
            if ein is not None:
                row["c"].add(ein)
        rows = {}
        for line, row in output.items():
            row["c"] = sorted(row["c"])
            ein_amounts = row.pop("_ein_amounts", {})
            row["c"] = ([max(ein_amounts, key=ein_amounts.get)] if ein_amounts else [])
            row["a"] = row["part_vi_item_count"] if row["part_vi_item_count"] else None
            del row["part_vi_item_count"]
            rows[line] = row
        line5 = {key: sum((row[key] for line, row in rows.items() if line.startswith("4")), ZERO)
                 for key in ("d", "e", "f", "g", "h", "i")}
        line6 = {key: sum((row[key] for line, row in rows.items() if line.startswith(("1", "2"))), ZERO)
                 for key in ("d", "e", "f", "g", "h", "i")}
        line7 = {key: line6[key] + line5[key] + rows.get("3", {}).get(key, ZERO) for key in line6}
    return {"tax_year": tax_year, "lines": rows, "totals": {"5": line5, "6": line6, "7": line7},
            "part_vi_item_detail_present": any(row["a"] is not None for row in rows.values()),
            "part_i": {"line2_passive_carryovers": line6["d"],
                       "line4_carryforward_nonpassive": carryforward_nonpassive,
                       "line5_carryback_nonpassive": carryback_nonpassive},
            "sources": [FORM_SOURCE, INSTRUCTIONS_SOURCE]}


def column_g(d_allowed_after_passive, e_not_subject, f_transfer) -> Decimal:
    """Part III column (g) equals columns (d) allowed, (e), and (f) combined."""
    d = money(str(d_allowed_after_passive))
    e = money(str(e_not_subject))
    f = money(str(f_transfer))
    if d < ZERO or e < ZERO or d + e + f < ZERO:
        raise refuse('Form 3800', 'n/a', "Form 3800 Part III credit columns are inconsistent.", 'Check the Part III credit columns so each column agrees with the others.')
    return d + e + f


def column_j(h_epe, g, i_applied) -> Decimal:
    """Part III column (j): smaller of (h) or (g) less (i), floored at zero."""
    h = money(str(h_epe))
    gv = money(str(g))
    i = money(str(i_applied))
    if h < ZERO or gv < ZERO or i < ZERO:
        raise refuse('Form 3800', 'n/a', "Form 3800 EPE and credit amounts cannot be negative.", 'Enter Form 3800 EPE and credit amounts as zero or more.')
    return max(min(h, gv - i), ZERO)


def part_iv_row(*, before_passive, after_passive, nonpassive, applied, recaptured) -> dict:
    """Compute Part IV carryforward to next year (column i) from columns e-h."""
    d, e, f, g, h = (money(str(x)) for x in
                     (before_passive, after_passive, nonpassive, applied, recaptured))
    if min(d, e, f, g, h) < ZERO:
        raise refuse('Form 3800', 'n/a', "Form 3800 Part IV amounts cannot be negative.", 'Enter Form 3800 Part IV amounts as zero or more.')
    if e > d:
        raise refuse('Form 3800', 'n/a', "Part IV amount after passive limitations cannot exceed the amount before limitations.", 'Reduce Part IV amount after passive limitations so it is not more than the amount before limitations.')
    available = e + f
    if g + h > available:
        raise refuse('Form 3800', 'n/a', "Part IV applied and recaptured amounts cannot exceed columns (e) plus (f).", 'Reduce Part IV applied and recaptured amounts so it is not more than columns (e) plus (f).')
    return {"available": available, "applied": g, "recaptured": h,
            "carryforward": available - g - h}


def carryforward_roll(years, *, credit_type="general", opening_vintages=()) -> list:
    """Roll one credit class through consecutive tax years, oldest vintage first.

    Each year is ``{tax_year, current, limit}``; each opening vintage is
    ``{origin_year, amount}``. ``limit`` is the reviewed available GBC limitation
    for this credit pool after the other Form 3800 categories have been applied.
    """
    if type(credit_type) is not str or credit_type not in _CARRYBACK_YEARS:
        raise refuse('Form 3800', 'n/a', "credit_type must be general, marginal_oil_gas or section_6417_b.", 'Set credit_type to general, marginal_oil_gas or section_6417_b.')
    if type(years) is not list or not years:
        raise refuse('Form 3800', 'n/a', "At least one tax year is required.", 'Enter at least one tax year.')
    if type(opening_vintages) not in (list, tuple):
        raise refuse('Form 3800', 'n/a', "opening_vintages must be a list or tuple.", 'Give opening_vintages as a list of (origin year, amount) pairs.')

    vintages = []
    for item in opening_vintages:
        if type(item) is not dict or set(item) != {"origin_year", "amount"}:
            raise refuse('Form 3800', 'n/a', "Each opening vintage requires origin_year and amount.", 'Check the entry meets: origin_year and amount.')
        year = item["origin_year"]
        amount = money(str(item["amount"]))
        if type(year) is not int or year < 1900 or amount <= ZERO:
            raise refuse('Form 3800', 'n/a', "Opening vintage year and amount are invalid.", 'Enter an opening vintage with a valid origin year and a cent amount.')
        if amount.as_tuple().exponent < -2:
            raise refuse('Form 3800', 'n/a', "Opening vintage amount cannot have fractions of a cent.", 'Enter the amount in whole cents (for example 12.34).')
        vintages.append({"origin_year": year, "amount": amount})
    first_tax_year = years[0].get("tax_year") if type(years[0]) is dict else None
    if type(first_tax_year) is int and any(item["origin_year"] >= first_tax_year for item in vintages):
        raise refuse('Form 3800', 'n/a', "Opening carryforward vintages must originate before the first tax year.", 'Enter opening vintages whose origin year is before the first tax year.')
    vintages.sort(key=lambda item: item["origin_year"])

    if len({item["origin_year"] for item in vintages}) != len(vintages):
        raise refuse('Form 3800', 'n/a', "Opening vintages must have at most one balance per origin year.", 'Combine the opening balances so each origin year has one balance.')

    output = []
    previous_year = None
    for row in years:
        if type(row) is not dict or set(row) != {"tax_year", "current", "limit"}:
            raise refuse('Form 3800', 'n/a', "Each year requires tax_year, current and limit.", 'Check the entry meets: tax_year, current and limit.')
        tax_year = row["tax_year"]
        current = money(str(row["current"]))
        limit = money(str(row["limit"]))
        if type(tax_year) is not int or tax_year < 1900:
            raise refuse('Form 3800', 'n/a', "tax_year must be a valid integer year.", 'Enter the tax year as a four-digit whole number.')
        if previous_year is not None and tax_year != previous_year + 1:
            raise refuse('Form 3800', 'n/a', "Tax years must be consecutive to preserve credit-vintage history.", 'Enter each tax year in order with no gaps.')
        if current < ZERO or limit < ZERO:
            raise refuse('Form 3800', 'n/a', "Current credit and limitation cannot be negative.", 'Enter Current credit and limitation as zero or more.')
        if (money(str(row["current"])).as_tuple().exponent < -2
                or money(str(row["limit"])).as_tuple().exponent < -2):
            raise refuse('Form 3800', 'n/a', "Current credit and limitation cannot have fractions of a cent.", 'Enter the amount in whole cents (for example 12.34).')
        if any(item["origin_year"] > tax_year for item in vintages):
            raise refuse('Form 3800', 'n/a', "A carryforward cannot originate after the tax year being calculated.", 'Set the carryforward origin year to the tax year or earlier.')

        retained = []
        expired = ZERO
        for item in vintages:
            if tax_year > item["origin_year"] + 20:
                expired += item["amount"]
            else:
                retained.append(item)
        vintages = retained

        current_vintage = {"origin_year": tax_year, "amount": current}
        available = sum((x["amount"] for x in vintages), ZERO) + current
        allowed = min(available, limit)
        remaining_to_use = allowed
        used_by_origin = {}
        for item in vintages:
            used = min(item["amount"], remaining_to_use)
            if used:
                year_key = item["origin_year"]
                used_by_origin[year_key] = used_by_origin.get(year_key, ZERO) + used
            item["amount"] -= used
            remaining_to_use -= used
        vintages = [item for item in vintages if item["amount"] > ZERO]

        used_current = min(current, remaining_to_use)
        if used_current:
            used_by_origin[tax_year] = used_by_origin.get(tax_year, ZERO) + used_current
        current_vintage["amount"] -= used_current
        if current_vintage["amount"] > ZERO:
            vintages.append(current_vintage)
        carry_out = [{"origin_year": x["origin_year"], "amount": x["amount"]}
                     for x in sorted(vintages, key=lambda item: item["origin_year"])]
        carryforward_used = allowed - used_current
        output.append({"tax_year": tax_year, "credit_type": credit_type,
                       "carryback_period_years": _CARRYBACK_YEARS[credit_type],
                       "carryforward_period_years": 20, "carry_in": available - current,
                       "current": current, "available": available, "allowed": allowed,
                       "carryforward_used": carryforward_used, "current_used": used_current,
                       "used_by_origin": used_by_origin, "expired": expired,
                       "carryforward_out": carry_out})
        previous_year = tax_year
    return output
