"""Home energy credits on a 2025 Form 1040 filing copy: Form 5695, and Schedule 3 lines 5a and 5b.

`form5695_residential_energy` figures the lines; this module checks the entries, figures the two limits and fills the form.
Sources: f5695--2025.pdf (pinned) and i5695--2025.pdf, read as a stored web copy on 2027-01-01 (both Credit Limit Worksheets,
manufacturer numbers, labor, rebates, addresses). The child tax credit part of the line 14 limit is Credit Limit Worksheet B of
Schedule 8812, from `schedule8812_limits`.

Refused rather than guessed: a home other than the main home at the address on the return, costs shared with someone outside the
return, fuel cells, electrical panels and other enabling property, and more items than the form has lines for, which need a
statement.
"""
import re
from decimal import Decimal

from .form5695_residential_energy import carryforward_2026, clean_energy, home_improvement
from .individual_schedules import _no, _whole_amount, header
from .text_fit import too_wide

FACTS = ("main_home_at_the_address_on_this_return", "installed_in_2025_and_first_used_by_the_filers", "should_last_five_years",
         "rebates_subsidies_and_business_use_left_out", "no_one_outside_this_return_shared_the_cost", "not_part_of_building_the_home",
         "products_qualify_with_proof_kept", "installation_labor_left_out_of_insulation_doors_and_windows",
         "battery_holds_at_least_3_kilowatt_hours", "audit_had_an_inspection_and_report_by_a_certified_auditor")
CLEAN = {"solar_electric": "1", "solar_water": "2", "small_wind": "3", "geothermal": "4", "battery": "5b"}
AMOUNTS = (*CLEAN, "carryforward_2024", "insulation", "audit")
# How many of each product the form has a line for; any more need a statement.
PRODUCTS = {"door": 3, "window": 4, "air_conditioner": 1, "gas_water_heater": 2, "furnace": 1, "heat_pump": 1,
            "heat_pump_water_heater": 1, "biomass": 1}
ENERGY_PROPERTY = ("air_conditioner", "gas_water_heater", "furnace", "heat_pump", "heat_pump_water_heater", "biomass")
ADDRESS = ("street", "apt", "city", "state", "zip")
ADDRESS_WIDTHS = (173, 43, 86, 29, 50)  # the narrowest of the three places for it
ZERO = Decimal("0.00")


def entered(q):
    """{amounts, products by kind with the most expensive first}, or None without the entry."""
    if "home_energy" not in q:
        return None
    given = q["home_energy"]
    if type(given) is not dict or set(given) - {"products"} != {*AMOUNTS, "facts"}:
        raise _no("home_energy needs exactly: " + ", ".join([*AMOUNTS, "facts"]) + "; and products for the items bought.")
    facts = given["facts"]
    wrong = [fact for fact in FACTS if type(facts) is not dict or facts.get(fact) is not True]
    if wrong or set(facts) != set(FACTS):
        raise _no("home_energy needs these facts true: " + ", ".join(wrong or FACTS) + ".", "Otherwise prepare Form 5695 by hand.")
    amounts = {name: _whole_amount(given[name], f"home_energy {name}") for name in AMOUNTS}
    rows = given.get("products", [])
    if type(rows) is not list:
        raise _no("home_energy products must be a list.")
    products = {kind: [] for kind in PRODUCTS}
    for n, row in enumerate(rows, 1):
        where = f"home_energy product {n}"
        if type(row) is not dict or set(row) != {"kind", "qmid", "cost"}:
            raise _no(f"{where} needs exactly: cost, kind, qmid.")
        if row["kind"] not in PRODUCTS:
            raise _no(f"{where} kind must be one of: " + ", ".join(PRODUCTS) + ".")
        if type(row["qmid"]) is not str or not re.fullmatch("[A-Za-z0-9]{4}", row["qmid"]):
            raise _no(f"{where} qmid must be the manufacturer's four letters or digits.", "The maker or the installer gives this number.")
        cost = _whole_amount(row["cost"], f"{where} cost")
        if not cost:
            raise _no(f"{where} cost must be more than zero.")
        products[row["kind"]].append((cost, row["qmid"].upper()))
    for kind, bought in products.items():
        bought.sort(key=lambda row: -row[0])
        if len(bought) > PRODUCTS[kind]:
            raise _no(f"Form 5695 has room for {PRODUCTS[kind]} of: {kind}. Any more need a statement with each number and cost.",
                      "Prepare Form 5695 by hand.")
    if not any(amounts.values()) and not rows:
        raise _no("home_energy has no costs.", "Remove the home_energy entry.")
    address = q["address"]
    problems = too_wide([(f"Form 5695 address {part}", address.get(part, ""), box) for part, box in zip(ADDRESS, ADDRESS_WIDTHS)], 8)
    if problems:
        raise _no("; ".join(problems) + ".")
    return {"amounts": amounts, "products": products}


def _total(products, *kinds):
    return sum((cost for kind in kinds for cost, _ in products[kind]), ZERO)


def improvements(home, tax, earlier_credits):
    """Form 5695 Part II, or None without its costs. `tax` is Form 1040 line 18, `earlier_credits` Schedule 3 lines 2 to 4."""
    amounts, products = home["amounts"], home["products"]
    if not amounts["insulation"] and not amounts["audit"] and not any(products.values()):
        return None
    limit, doors = max(tax - earlier_credits, ZERO), [cost for cost, _ in products["door"]]
    text = lambda v: f"{v:.2f}"
    done = home_improvement(
        main_home=True, original_user=True, five_year_use=True, insulation=text(amounts["insulation"]),
        door_most_expensive=text(sum(doors[:1], ZERO)), doors_other=text(sum(doors[1:], ZERO)), windows=text(_total(products, "window")),
        central_ac=text(_total(products, "air_conditioner")), gas_water_heaters=text(_total(products, "gas_water_heater")),
        furnaces=text(_total(products, "furnace")), audit_cost=text(amounts["audit"]),
        heat_pumps_and_biomass=text(_total(products, "heat_pump", "heat_pump_water_heater", "biomass")), limit_line31=text(limit))
    if not done["line32"]:
        raise _no("No credit is left for the home improvements, and none carries to another year.",
                  "Remove the insulation, audit and products from home_energy.")
    return {**done, "line31": limit}


def has_clean(home):
    return any(home["amounts"][name] for name in (*CLEAN, "carryforward_2024"))


def clean(home, tax, earlier_credits, child_credit):
    """Form 5695 Part I. `earlier_credits` are Schedule 3 lines 2 to 4 and 5b; `child_credit` is Form 1040 line 19, or Schedule
    8812 Credit Limit Worksheet B line 14."""
    limit = max(tax - earlier_credits - child_credit, ZERO)
    given = {name: f"{value:.2f}" for name, value in home["amounts"].items()}
    done = clean_energy(**{name: given[name] for name in CLEAN if name != "battery"}, battery_costs=given["battery"],
                        battery_kwh_at_least_3=True, carryforward_2024=given["carryforward_2024"], limit_line14=f"{limit:.2f}")
    return {**done, "line14": limit}


def carried_2026(carried, room, child_credit, worksheet):
    """Form 5695 (2026) lines 1 to 4: the credit carried over from the 2025 Form 5695, line 16.

    `room` is the tax less Schedule 3 lines 1 to 4, and `worksheet` is whether the child tax credit is on the return. Code
    section 25D(c) limits the credit to the tax the other credits leave. The 2026 worksheet wasn't posted on 2027-01-02, so
    a return where the order of this credit and the child tax credit matters is refused.
    """
    if not carried:
        raise _no("energy_credit_from_2025 is zero.", "Enter line 16 of the 2025 Form 5695, or remove energy_credit_from_2025.")
    left = max(room - child_credit, ZERO)
    if worksheet and carried > left:
        raise _no("With the child tax credit, the 2025 home energy credit that is left needs a 2026 worksheet the IRS hasn't posted.",
                  "Wait for the 2026 Form 5695 instructions.")
    return carryforward_2026(carryforward_from_2025=f"{carried:.2f}", limit_line2=f"{left:.2f}", reviewed=True)


def print_values(q, home, better, green):
    """Form 5695 print values. `better` is Part II and `green` Part I, each None when unused."""
    name, ssn = header(q)
    amounts, products, out = home["amounts"], home["products"], {}
    for page in (1, 2):
        out[page, "w1"], out[page, "w2"] = name, ssn.replace("-", "")

    def put(page, **lines):
        out.update({(page, line.lstrip("_")): f"{value:.2f}" for line, value in lines.items()})

    def address(page, first):
        out.update({(page, f"w{first + n}"): q["address"][part].strip() for n, part in enumerate(ADDRESS) if q["address"].get(part, "").strip()})

    if green:
        if any(amounts[item] for item in CLEAN):
            address(1, 3)
            put(1, **{f"_{line}": amounts[item] for item, line in CLEAN.items() if amounts[item]}, _6a=green["line6a"], _6b=green["line6b"])
            out[1, "cb1" if amounts["battery"] else "cb2"] = out[1, "cb4"] = "X"  # 5a; no fuel cell on 7a
        if amounts["carryforward_2024"]:
            put(1, _12=amounts["carryforward_2024"])
        put(1, _13=green["line13"], _14=green["line14"], _15=green["line15"], _16=green["line16"])
    if not better:
        return out
    doors, windows = products["door"], products["window"]
    if amounts["insulation"] or doors or windows:
        out.update({(2, box): "X" for box in ("cb1", "cb3", "cb5", "cb8")})  # 17a to 17c Yes, 17e No
        address(2, 3)
    if amounts["insulation"]:
        put(2, _18a=amounts["insulation"], _18b=better["line18b"])
    if doors:
        first, others = doors[0][0], sum((cost for cost, _ in doors[1:]), ZERO)
        put(2, _19a=first, _19c=min(first * Decimal("0.3"), Decimal(250)), _19d=others, _19e=ZERO, _19f=others,
            _19g=others * Decimal("0.3"), _19h=better["line19h"])
        out[2, "w8"] = doors[0][1]
        for (cost, number), number_box, cost_box in zip(doors[1:], ("w11", "w14"), ("w10", "w13")):
            out[2, number_box], out[2, cost_box] = number, f"{cost:.2f}"
    if windows:
        total = _total(products, "window")
        put(2, _20a=total, _20b=ZERO, _20c=total, _20d=better["line20d"])
        for n, (cost, number) in enumerate(windows):
            out[2, f"w{17 + 3 * n}"], out[2, f"w{16 + 3 * n}"] = number, f"{cost:.2f}"
    if any(products[kind] for kind in ENERGY_PROPERTY):
        out.update({(3, box): "X" for box in ("cb1", "cb3", "cb6")})  # 21a and 21b Yes, 25a No
        address(3, 1)
    else:
        out[3, "cb2"] = "X"
    for kind, line, number_boxes in (("air_conditioner", "22", ("w21",)), ("gas_water_heater", "23", ("w24", "w27")), ("furnace", "24", ("w29",))):
        if products[kind]:
            total = _total(products, kind)
            put(3, **{f"_{line}a": total, f"_{line}b": ZERO, f"_{line}c": total, f"_{line}d": better[f"line{line}d"]})
            out.update({(3, box): number for box, (_, number) in zip(number_boxes, products[kind])})
            if kind == "gas_water_heater":
                out.update({(3, box): f"{cost:.2f}" for box, (cost, _) in zip(("w23", "w26"), products[kind])})
    out[4, "cb1" if amounts["audit"] else "cb2"] = "X"
    if amounts["audit"]:
        put(4, _26b=amounts["audit"], _26c=better["line26c"])
    hot = ("heat_pump", "a", "b", "w1"), ("heat_pump_water_heater", "c", "d", "w3"), ("biomass", "e", "f", "w5")
    for kind, line, others, box in hot:
        if products[kind]:
            put(4, **{f"_29{line}": products[kind][0][0], f"_29{others}": ZERO})
            out[4, box] = products[kind][0][1]
    if better["line29h"]:
        put(4, _29g=_total(products, *(kind for kind, *_ in hot)), _29h=better["line29h"])
    put(4, _27=better["line27"], _28=better["line28"], _30=better["line30"], _31=better["line31"], _32=better["line32"])
    return out
