"""Mississippi 2025 Forms 83-105 (corporation) and 84-105 (S corporation, partnership) with their schedules, entered by line.

It ties together the reviewed line modules (state_ms_franchise_capital, state_ms_income_schedule, state_ms_apportionment, state_ms_loss_schedule,
state_ms_nonbusiness, state_ms_credit_summary, state_ms_pte_credit, state_ms_pte_income_schedule, state_ms_corporate_return, state_ms_pte_return); it adds no
rule of its own. Sources are pinned in data/ms-2025-sources-sha256.json. A blank box is zero. Results: the return's lines, plus one section a schedule.
Refused: whatever those modules refuse; typed credits together with credit rows. Form 84-125 follows the Form 83-125 computation, as Form 84-122 line 21 directs.
"""
from decimal import Decimal, ROUND_DOWN

from taxora.entry_state_tables import Box, grid, record, rows
from taxora.release_scope import require_state_package
from taxora.state_ms_apportionment import compute_83_125
from taxora.state_ms_corporate_return import compute_83_105
from taxora.state_ms_credit_summary import compute_84_401
from taxora.state_ms_franchise_capital import compute_83_110
from taxora.state_ms_income_schedule import _INPUTS, compute_83_122
from taxora.state_ms_nonbusiness import LINES as NONBUSINESS
from taxora.state_ms_nonbusiness import compute_83_150
from taxora.state_ms_pte_credit import compute_84_161
from taxora.state_ms_pte_income_schedule import compute_84_122
from taxora.state_ms_pte_return import compute_84_105
from taxora.whole_dollars import ZERO, amount, signed
from .diagnostics import refuse

METHODS = ("retail_wholesale", "retail_manufacturer", "financial_pipeline_wholesale_manufacturer", "major_pharmaceutical_supplier")
_caption = lambda text: "Line " + text.split(" ", 2)[1] + ": " + text.split(" ", 2)[2]
CAPITAL = (("capital_stock", "Line 1: capital stock"), ("paid_in_capital", "Line 2: paid-in capital"), ("surplus_retained_earnings", "Line 3: surplus and retained earnings"),
           ("shareholder_affiliate_loans", "Line 4: loans from shareholders or affiliates"), ("other_capital_elements", "Line 5: deferred taxes, reserves and other"),
           ("treasury_stock", "Line 6: treasury stock"), ("holding_company_exclusion", "Line 7: holding company exclusion"), ("mississippi_property", "Line 9A: Mississippi property"),
           ("everywhere_property", "Line 9B: property everywhere"), ("mississippi_gross_receipts", "Line 10A: Mississippi gross receipts"),
           ("everywhere_gross_receipts", "Line 10B: gross receipts everywhere"), ("capital_exemption", "Line 17: capital exemption"))
FACTORS = (("property_begin", "Line 1a: property at the start of the year"), ("property_end", "Line 1b: property at the end of the year"), ("annual_rent", "Line 1e: one year's rent"),
           ("payroll", "Line 2: payroll"), ("sales", "Line 3: sales"))
K_ADD = (("5", "income taxes"), ("6", "other states' interest"), ("7", "depletion over cost"), ("8", "federal special depreciation"), ("9", "other additions"))
K_LESS = (("11", "U.S. interest"), ("12", "wages reduced for federal credits"), ("14", "construction or mineral income"), ("15", "additional state depreciation"), ("16", "other deductions"))
_vintages = rows(Box("loss_year", "Loss year", "count", True), Box("remaining_balance", "Unused balance", "text", True), limit=20)
_SHARED = {
    "capital": record(*CAPITAL), "county_property": rows(Box("county_code", "County code (01-82)", "text", True), ("real_property", "Assessed real property"), ("personal_property", "Assessed personal property"), limit=4),
    "factors": grid(FACTORS, ("ms", "A: Mississippi"), ("everywhere", "B: everywhere")),
    "credit_rows": rows(Box("code", "Credit code", "count", True), ("earned", "B: earned"), ("received", "C: from pass-through entities"), ("carryover", "D: carryover in"), ("used", "E: used"),
                        ("expired", "F: expired or allocated"), limit=7),
    "entities": rows(Box("name", "A: entity", "text", True), Box("fein", "B: FEIN", "text", True), Box("ms_taxable_income", "C: Mississippi taxable income", "text", True),
                     Box("tax_paid", "D: tax paid", "text", True), limit=10)}
ENTRY_TABLES = {**_SHARED, "income": record(*((k, _caption(v)) for k, v in _INPUTS.items())),
                "nonbusiness": grid(tuple((k, f"Line {k}") for k in NONBUSINESS), ("everywhere_income_loss", "A: income everywhere"), ("mississippi_income_loss", "B: Mississippi income"),
                                    ("everywhere_related_expenses", "C: expense everywhere"), ("mississippi_related_expenses", "D: Mississippi expense")),
                "net_operating_losses": _vintages, "capital_losses": _vintages,
                "income_84_122": record(("1", "Line 1: ordinary business income"), ("2", "Line 2: Schedule K income"), ("3", "Line 3: Schedule K deductions"),
                                        *((k, f"Line {k}: {v}") for k, v in K_ADD), *((k, f"Line {k}: {v}") for k, v in K_LESS[:2]), ("13", "Line 13: partnership, S corporation or trust income"),
                                        *((k, f"Line {k}: {v}") for k, v in K_LESS[2:]), ("19", "Line 19: nonbusiness income"), ("23", "Line 23: Mississippi nonbusiness income"),
                                        ("24", "Line 24: Mississippi partnership or trust income"), ("25", "Line 25: Mississippi construction or mineral income"), ("26", "Line 26: other adjustments"),
                                        ("27", "Line 27: income exemption"), ("29", "Line 29: composite net income"), ("30", "Line 30: composite adjustment"),
                                        ("31", "Line 31: composite operating loss"), ("34", "Line 34: electing entity operating loss"))}
ENTRY_CHOICES = {"apportionment_method": METHODS, "entity": ("s_corporation", "partnership"), "filing": ("none", "composite", "electing")}
ENTRY_CAPTIONS = {"capital": "Franchise capital (Form 83-110 or 84-110)", "county_property": "Line 14: assessed Mississippi property by county", "factors": "Apportionment factors (Form 83-125 or 84-125)",
                  "apportionment_method": "Kind of business (Form 83-125 Part II)", "income": "Net taxable income (Form 83-122)", "income_84_122": "Net taxable income (Form 84-122)",
                  "nonbusiness": "Nonbusiness income (Form 83-150)", "net_operating_losses": "Net operating losses from other years (Form 83-155)",
                  "capital_losses": "Capital losses from other years (Form 83-155)", "capital_gains": "Mississippi capital gains this year", "credit_rows": "Credits (Form 83-401 or 84-401)",
                  "entities": "Line 12: tax paid by electing pass-through entities (Form 84-161)", "multistate": "Multistate (apportioning)", "initial_return": "Initial return",
                  "months": "Months in the tax period", "prior_overpayment": "Line 10: prior-year overpayment", "estimated_payments": "Line 11: estimated and extension payments",
                  "underestimate_charge": "Line 15: interest and penalty on underestimated tax", "late_interest": "Line 16: late payment interest", "late_payment_penalty": "Line 17: late payment penalty",
                  "late_filing_penalty": "Line 18: late filing penalty", "overpayment_credited": "Line 21: overpayment credited to next year", "filing": "Composite or electing return",
                  "taxable_income_83_310": "Line 5 from Form 83-310 (combined return)"}


def percent(ratio, places=4):
    """A percent split for the two boxes of the form: whole part and decimals."""
    require_state_package("MS")
    value = (ratio * 100).quantize(Decimal(10) ** -places, ROUND_DOWN)
    whole_part, decimals = f"{value:.{places}f}".split(".")
    return Decimal(whole_part), "code:" + decimals


def _filled(entered, names, kind=str):
    return {k: kind((entered or {}).get(k) or "0") for k in names}


def _capital(entered, counties, multistate, initial, months):
    names = [k for k, _ in CAPITAL if multistate or "gross_receipts" not in k and k not in ("mississippi_property", "everywhere_property")]
    if not multistate and any((entered or {}).get(k) for k in dict(CAPITAL) if k not in names):
        raise refuse('State MS Entity Returns', '9', "Mississippi franchise lines 9 and 10 are for a multistate corporation.", "Mississippi franchise lines 9 and 10 are for a multistate corporation.")
    rows_ = [{"county_code": str(r["county_code"]).zfill(2), **_filled(r, ("real_property", "personal_property"))} for r in counties or ()]
    inputs = dict(_filled(entered, names), is_100_percent_mississippi=not multistate, assessed_property_by_county=rows_, is_initial_return=initial, tax_period_months=months)
    lines = dict(compute_83_110(**inputs)["lines"])
    if "12" in lines:
        lines["12w"], lines["12f"] = percent(lines.pop("12"))
    for i, r in enumerate(rows_, 1):
        lines[f"county{i}"] = "code:" + r["county_code"]
        lines[f"real{i}"], lines[f"personal{i}"] = (amount("Mississippi", "assessed property", r[k]) for k in ("real_property", "personal_property"))
    return inputs, lines


def _factors(entered, method):
    if not method:
        raise refuse('State MS Entity Returns', 'n/a', "Mississippi: choose the kind of business for the apportionment formula.", "Mississippi: choose the kind of business for the apportionment formula.")
    inputs = {f"{k}_{c}": str((entered or {}).get(k, {}).get(c) or "0") for k, _ in FACTORS for c in ("ms", "everywhere")}
    inputs.update(method=method, pharma_supplier_eligible=method == METHODS[3])
    result = compute_83_125(**inputs)
    lines = {}
    for k, v in result["lines"].items():
        if k in ("1g", "2", "3", "5a", "5b", "5c", "5d", "5e", "5f", "5g", "6a", "6b", "6c", "6d", "6e", "7"):
            lines[k + "w"], lines[k + "f"] = percent(Decimal(v) / 100)
        else:
            lines[k] = v
    if method == METHODS[0]:
        lines["4w"], lines["4f"] = lines["3w"], lines["3f"]
    for k, name in (("2", "payroll"), ("3", "sales")):
        lines[k + "a"], lines[k + "b"] = (amount("Mississippi", name, inputs[f"{name}_{c}"]) for c in ("ms", "everywhere"))
    return inputs, lines, result["line19_ratio_fraction"]


def _credits(rows_, franchise, income):
    if not rows_:
        return franchise, income, {}
    if Decimal(franchise) or Decimal(income):
        raise refuse('State MS Entity Returns', 'n/a', "Mississippi: enter the credit rows or the credit totals, not both.", "Mississippi: enter the credit rows or the credit totals, not both.")
    done = compute_84_401([{**r, **_filled(r, ("earned", "received", "carryover", "used", "expired"))} for r in rows_], reviewed=True)
    return str(done["line1"]), str(done["line3"]), {"tax_credits": {k: v for k, v in done.items() if k != "rows"}}


def _entities(rows_, typed, tax):
    if not rows_:
        return typed, {}
    if Decimal(typed):
        raise refuse('State MS Entity Returns', '12', "Mississippi line 12: enter the entities or the total, not both.", "Mississippi line 12: enter the entities or the total, not both.")
    out = compute_84_161(rows_, net_income_tax_due=str(tax), reviewed=True)
    return str(out["line3D"]), {"form_84_161": out}


def compute_corporation(*, multistate=False, initial_return=False, months=12, capital=None, county_property=None, income=None, taxable_income_83_310=None, factors=None,
                        apportionment_method=None, nonbusiness=None, net_operating_losses=None, capital_losses=None, capital_gains="0", franchise_credit="0", income_tax_credits="0",
                        credit_rows=None, prior_overpayment="0", estimated_payments="0", pte_credit="0", entities=None, underestimate_charge="0", late_interest="0",
                        late_payment_penalty="0", late_filing_penalty="0", overpayment_credited="0", reviewed=False):
    require_state_package("MS")
    if reviewed is not True:
        raise refuse('State MS Entity Returns', 'n/a', "Mississippi Form 83-105 input must be reviewed.", "Mississippi Form 83-105 input must be reviewed.")
    capital_inputs, out = _capital(capital, county_property, multistate, initial_return, months), {}
    out["form_83_110"] = capital_inputs[1]
    if taxable_income_83_310 not in (None, ""):
        if income:
            raise refuse('State MS Entity Returns', '5', "Mississippi line 5 comes from Form 83-122 or Form 83-310, not both.", "Mississippi line 5 comes from Form 83-122 or Form 83-310, not both.")
        net = amount("Mississippi", "line 5", taxable_income_83_310)
    else:
        extra = {}
        if multistate:
            factor_inputs, out["form_83_125"], ratio = _factors(factors, apportionment_method)
            extra = {"apportionment_schedule_inputs": factor_inputs,
                     "nonbusiness_schedule_inputs": {"rows": [{"line": k, **_filled((nonbusiness or {}).get(k), ("everywhere_income_loss", "mississippi_income_loss",
                                                               "everywhere_related_expenses", "mississippi_related_expenses"))} for k in NONBUSINESS]}}
        elif factors or nonbusiness:
            raise refuse('State MS Entity Returns', 'n/a', "Mississippi apportionment and nonbusiness schedules are for a multistate corporation.", "Mississippi apportionment and nonbusiness schedules are for a multistate corporation.")
        losses = [[{"loss_year": r["loss_year"], "remaining_balance": str(r["remaining_balance"])} for r in t or ()] for t in (net_operating_losses, capital_losses)]
        schedule = compute_83_122(is_100_percent_mississippi=not multistate, loss_schedule_inputs={"nol_vintages": losses[0], "capital_loss_vintages": losses[1],
                                                                                                "mississippi_capital_gains_available": str(capital_gains or "0")}, **extra, **_filled(income, _INPUTS))
        lines = dict(schedule["lines"])
        if multistate:
            lines["19w"], lines["19f"] = percent(ratio)
            lines.pop("19")
        out["form_83_122"], net = lines, lines["30"]
        if losses[0] or losses[1]:
            done = schedule["supporting_schedules"]["83-155"]
            out["form_83_155"] = {f"{part}_{i}": v for part, key in (("nol", "part_i"), ("capital", "part_ii"))
                                  for i, v in enumerate((v for k, v in done[key].items() if k.startswith("line")), 1)}
    franchise_credit, income_tax_credits, credit_lines = _credits(credit_rows, franchise_credit, income_tax_credits)
    build = lambda paid: compute_83_105(franchise_capital_inputs=capital_inputs[0], franchise_credit=franchise_credit, ms_net_taxable_income=str(net), income_tax_credit=income_tax_credits,
                                        prior_year_overpayment=prior_overpayment, estimated_and_extension_payments=estimated_payments, electing_pte_tax_credit=paid,
                                        underpayment_interest_penalty=underestimate_charge, late_payment_interest=late_interest, late_payment_penalty=late_payment_penalty,
                                        late_filing_penalty=late_filing_penalty, overpayment_to_next_year=overpayment_credited)["lines"]
    if entities:
        first = compute_83_105(franchise_capital_inputs=capital_inputs[0], franchise_credit=franchise_credit, ms_net_taxable_income=str(net), income_tax_credit=income_tax_credits,
                               **{k: "0" for k in ("prior_year_overpayment", "estimated_and_extension_payments", "electing_pte_tax_credit", "underpayment_interest_penalty",
                                                   "late_payment_interest", "late_payment_penalty", "late_filing_penalty", "overpayment_to_next_year")})["lines"]
        pte_credit, entity_lines = _entities(entities, pte_credit, first["8"])
        out.update(entity_lines)
    return {**build(pte_credit), **out, **credit_lines}


def compute_pass_through(*, entity, filing="none", multistate=False, initial_return=False, months=12, capital=None, county_property=None, income_84_122=None, factors=None,
                         apportionment_method=None, franchise_credit="0", income_tax_credits="0", credit_rows=None, prior_overpayment="0", estimated_payments="0", pte_credit="0", entities=None,
                         underestimate_charge="0", late_interest="0", late_payment_penalty="0", late_filing_penalty="0", overpayment_credited="0", reviewed=False):
    require_state_package("MS")
    if reviewed is not True:
        raise refuse('State MS Entity Returns', 'n/a', "Mississippi Form 84-105 input must be reviewed.", "Mississippi Form 84-105 input must be reviewed.")
    out, taxable_capital, ratio = {}, ZERO, None
    if entity == "s_corporation":
        out["form_84_110"] = _capital(capital, county_property, multistate, initial_return, months)[1]
        taxable_capital = out["form_84_110"]["18"]
    elif capital or county_property:
        raise refuse('State MS Entity Returns', 'n/a', "Mississippi franchise capital applies to S corporations only.", "Mississippi franchise capital applies to S corporations only.")
    if multistate:
        _, out["form_84_125"], ratio = _factors(factors, apportionment_method)
    elif factors:
        raise refuse('State MS Entity Returns', 'n/a', "Mississippi apportionment is for a multistate entity.", "Mississippi apportionment is for a multistate entity.")
    e = _filled(income_84_122, [str(k) for k in range(1, 35)])
    s = compute_84_122(ordinary_income=e["1"], schedule_k_income=e["2"], schedule_k_deductions=e["3"], additions={k: e[k] for k, _ in K_ADD}, deductions={k: e[k] for k, _ in K_LESS},
                       flow_through_income_deduction=e["13"], is_100_percent_mississippi=not multistate, nonbusiness_adjustment=e["19"], apportionment_ratio=ratio, nonbusiness_allocated=e["23"],
                       mississippi_flow_through_income=e["24"], construction_mineral_income=e["25"], other_adjustments=e["26"], income_exemption=e["27"], filing=filing,
                       composite_net_income=e["29"], composite_filing_adjustment=e["30"], composite_nol=e["31"], electing_nol=e["34"], reviewed=True)
    lines = {k: signed(e[k]) for k in ("1", "2", "3", "13", *(k for k, _ in K_ADD + K_LESS))}
    lines.update({k.removeprefix("line"): v for k, v in s.items() if k.startswith("line") and k != "line21"})
    if ratio is not None:
        lines["21w"], lines["21f"] = percent(ratio)
    net = s.get("form_84_105_line_5", ZERO)
    franchise_credit, income_tax_credits, credit_lines = _credits(credit_rows, franchise_credit, income_tax_credits)
    build = lambda **more: compute_84_105(entity=entity, taxable_capital=str(taxable_capital), franchise_credit=franchise_credit, net_taxable_income=str(net), income_tax_credits=income_tax_credits,
                                          reviewed=True, **more)
    entity_lines = {}
    if entities:
        pte_credit, entity_lines = _entities(entities, pte_credit, build()["line8"])
    page = build(prior_overpayment=prior_overpayment, estimated_payments=estimated_payments, pte_credit=pte_credit, underestimate_charge=underestimate_charge, late_interest=late_interest,
                 late_payment_penalty=late_payment_penalty, late_filing_penalty=late_filing_penalty, overpayment_credited=overpayment_credited)
    return {**{k.removeprefix("line"): v for k, v in page.items()}, "form_84_122": lines, **out, **entity_lines, **credit_lines}
