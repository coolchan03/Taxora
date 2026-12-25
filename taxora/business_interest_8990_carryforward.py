"""Form 8990 carryforward roll-forward and Section III lines 23-25 (2025).

Source: `references/federal/irs/2025/f8990--2025.pdf`, SHA-256
60eb4a9747a67b859d3b286b21dc678e5a53ef481db38abca7de65f1cef7eaf5:
  - Section I line 2: disallowed business interest carryforward from prior years (does not apply to a partnership).
  - Section III line 23: current year business interest income; line 24: excess business interest income
    from pass-through entities (Schedule A line 44 col (g) and Schedule B line 46 col (d)); line 25 = 23 + 24.
  - Section IV line 31: disallowed expense is line 5 less line 29, floored at zero; a nonpartnership
    taxpayer carries it to next-year line 2, while a partnership reports it on current-year Part II line 32.
Each year: line 5 = lines 1 through 4; the allowed amount (line 30) comes from the reviewed Section IV
limitation. Partnership carryforward routing is kept separate and never rolls back into partnership line 2.
This roll does not compute future-year line 30 limits; callers must provide each reviewed year’s deduction.
"""
from decimal import Decimal, localcontext

from taxora.money import money, arithmetic_context
from .diagnostics import refuse

FORM = "Form 8990 carryforward"
ZERO = Decimal("0.00")


def section3_lines_23_25(line23_current_bii, line24_passthrough_excess_bii) -> dict:
    l23 = money(str(line23_current_bii))
    l24 = money(str(line24_passthrough_excess_bii))
    if l23 < ZERO or l24 < ZERO:
        raise refuse(FORM, 'n/a', "Business interest income amounts cannot be negative.", "Business interest income amounts cannot be negative.")
    return {"23": l23, "24": l24, "25": l23 + l24}


def roll_partner_schedule_a(years, *, opening_carryforwards=None) -> list:
    """Roll partner-level excess business interest by stable partnership key.

    Each tax year contains reviewed current EBIE, excess taxable income (ETI), and
    excess business interest income (EBII) for each partnership. Prior column (i)
    becomes column (d) for that same partnership in the next year. Explicit column
    (h) additions and column (i) basis reductions remain reviewed inputs.
    """
    if type(years) is not list or not years:
        raise refuse(FORM, 'n/a', "Partner Schedule A carryforward requires at least one tax year.", "Partner Schedule A carryforward requires at least one tax year.")
    if opening_carryforwards is None:
        opening_carryforwards = {}
    if type(opening_carryforwards) is not dict:
        raise refuse(FORM, 'n/a', "Opening partner carryforwards must map partnership IDs to amounts.", "Opening partner carryforwards must map partnership IDs to amounts.")
    balances = {}
    for partnership_id, amount in opening_carryforwards.items():
        if type(partnership_id) is not str or not partnership_id.strip() or partnership_id != partnership_id.strip():
            raise refuse(FORM, 'n/a', "Opening partnership IDs must be nonempty trimmed text.", "Opening partnership IDs must be nonempty trimmed text.")
        value = money(str(amount))
        if value < ZERO or value.as_tuple().exponent < -2:
            raise refuse(FORM, 'n/a', "Opening partner carryforward must be nonnegative and cents-exact.", "Opening partner carryforward must be nonnegative and cents-exact.")
        balances[partnership_id] = value

    result = []
    previous_year = None
    with localcontext(arithmetic_context()):
        for year_record in years:
            if type(year_record) is not dict or set(year_record) != {"tax_year", "partnerships"}:
                raise refuse(FORM, 'n/a', "Each partner Schedule A year requires tax_year and partnerships.", "Each partner Schedule A year requires tax_year and partnerships.")
            tax_year = year_record["tax_year"]
            if type(tax_year) is not int or not 2010 <= tax_year <= 2100 \
                    or (previous_year is not None and tax_year != previous_year + 1):
                raise refuse(FORM, 'n/a', "Partner Schedule A tax years must be consecutive integers from 2010 through 2100.", "Partner Schedule A tax years must be consecutive integers from 2010 through 2100.")
            partnerships = year_record["partnerships"]
            if type(partnerships) is not list:
                raise refuse(FORM, 'n/a', "Partner Schedule A partnerships must be a list.", "Partner Schedule A partnerships must be a list.")
            current = {}
            for row in partnerships:
                required = {"partnership_id", "current_ebie", "eti", "ebii"}
                optional = {"h_additional", "basis_reduction"}
                if type(row) is not dict or not required <= set(row) or set(row) - (required | optional):
                    raise refuse(FORM, 'n/a', "Each partner row requires partnership_id, current_ebie, eti, ebii and optional reviewed adjustments.", "Each partner row requires partnership_id, current_ebie, eti, ebii and optional reviewed adjustments.")
                partnership_id = row["partnership_id"]
                if type(partnership_id) is not str or not partnership_id.strip() or partnership_id != partnership_id.strip():
                    raise refuse(FORM, 'n/a', "partnership_id must be nonempty trimmed text.", "partnership_id must be nonempty trimmed text.")
                if partnership_id in current:
                    raise refuse(FORM, 'n/a', "A partnership may appear only once per Schedule A tax year.", "A partnership may appear only once per Schedule A tax year.")
                amounts = {key: money(str(row[key])) for key in required - {"partnership_id"}}
                additions = money(str(row.get("h_additional", "0.00")))
                basis_reduction = money(str(row.get("basis_reduction", "0.00")))
                all_amounts = list(amounts.values()) + [additions, basis_reduction]
                if min(all_amounts) < ZERO or any(value.as_tuple().exponent < -2 for value in all_amounts):
                    raise refuse(FORM, 'n/a', "Partner Schedule A amounts must be nonnegative and cents-exact.", "Partner Schedule A amounts must be nonnegative and cents-exact.")
                current[partnership_id] = (amounts, additions, basis_reduction)

            rows = {}
            next_balances = {}
            for partnership_id in sorted(set(balances) | set(current)):
                d = balances.get(partnership_id, ZERO)
                if partnership_id in current:
                    amounts, additions, basis_reduction = current[partnership_id]
                    c, f, g = (amounts[key] for key in ("current_ebie", "eti", "ebii"))
                else:
                    c = f = g = additions = basis_reduction = ZERO
                e = c + d
                h = min(e, f + g) + additions
                if h > e:
                    raise refuse(FORM, 'n/a', "Schedule A column (h) cannot exceed current plus carryforward EBIE.", "Schedule A column (h) cannot exceed current plus carryforward EBIE.")
                remaining = e - h
                if basis_reduction > remaining:
                    raise refuse(FORM, 'n/a', "Schedule A basis reduction exceeds the remaining EBIE carryforward.", "Schedule A basis reduction exceeds the remaining EBIE carryforward.")
                i = remaining - basis_reduction
                rows[partnership_id] = {"c": c, "d": d, "e": e, "f": f, "g": g, "h": h, "i": i}
                if i > ZERO:
                    next_balances[partnership_id] = i
            line44 = {key: sum((row[key] for row in rows.values()), ZERO)
                      for key in ("c", "d", "e", "f", "g", "h", "i")}
            result.append({"tax_year": tax_year, "rows": rows, "line44": line44,
                           "carryforward_out": next_balances})
            balances = next_balances
            previous_year = tax_year
    return result


def roll_years(years, *, entity_type="nonpartnership", opening_carryforward="0.00") -> list:
    """Compute line 2 and lines 5, 29-32 for consecutive reviewed years.

    Each year supplies current lines 1, 3, 4 and 29, plus an optional explicit
    small-business-exception boolean. For nonpartnership taxpayers, line 31 becomes
    next year's line 2. Partnerships instead report line 31 on same-year Part II line 32.
    """
    if type(years) is not list or not years:
        raise refuse(FORM, 'n/a', "At least one tax year is required.", "At least one tax year is required.")
    if entity_type not in ("nonpartnership", "partnership"):
        raise refuse(FORM, 'n/a', "entity_type must be 'nonpartnership' or 'partnership'.", "entity_type must be 'nonpartnership' or 'partnership'.")
    carry = money(str(opening_carryforward))
    if carry < ZERO:
        raise refuse(FORM, 'n/a', "Opening carryforward cannot be negative.", "Opening carryforward cannot be negative.")
    if entity_type == "partnership" and carry != ZERO:
        raise refuse(FORM, '31', "Partnerships do not carry a prior-year line 31 amount to line 2.", "Partnerships do not carry a prior-year line 31 amount to line 2.")
    out = []
    for y in years:
        if type(y) is not dict or not {"line1", "line3", "line4", "line29"}.issubset(y) or set(y) - {
            "line1", "line3", "line4", "line29", "small_business_exception"
        }:
            raise refuse(FORM, '1', "Each Form 8990 year requires lines 1, 3, 4, 29 and optional small-business status.", "Each Form 8990 year requires lines 1, 3, 4, 29 and optional small-business status.")
        l1 = money(str(y["line1"]))
        l3 = money(str(y["line3"]))
        l4 = money(str(y["line4"]))
        l29 = money(str(y["line29"]))
        small_business = y.get("small_business_exception", False)
        if type(small_business) is not bool:
            raise refuse(FORM, 'n/a', "small_business_exception must be an explicit boolean when supplied.", "small_business_exception must be an explicit boolean when supplied.")
        if min(l1, l3, l4, l29) < ZERO:
            raise refuse(FORM, 'n/a', "Form 8990 interest amounts cannot be negative.", "Form 8990 interest amounts cannot be negative.")
        line2 = ZERO if entity_type == "partnership" else carry
        l5 = line2 + l1 + l3 + l4
        l30 = l5 if small_business else min(l5, l29)
        l31 = ZERO if small_business else max(l5 - l29, ZERO)
        line32 = l31 if entity_type == "partnership" else None
        carry_out = ZERO if entity_type == "partnership" else l31
        out.append({"line2": line2, "line5": l5, "line29": l29, "line30": l30, "line31": l31,
                    "line32": line32, "carry_out": carry_out})
        carry = carry_out
    return out
