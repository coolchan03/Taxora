"""Reviewed 2025 Form 1120 Schedule L, M-1 and M-2 workpaper.

The reconciliation arithmetic reuses the recovered, original Taxora candidate.
A trusted adapter must supply applicable calendar-year scope, source allocations,
and independent book/return totals. Never a filing or storage authorization.
"""
from .corporate_reconciliation import (
    Amount, Adjustment, BalanceSheet, Difference, InputError, L_FIELDS,
    M_FIELDS, M1Mode, ReconciliationInput, reconcile,
)
from .individual_payroll import WorkpaperError, shape, ident, reviewed, cents, usd, digest, rows, guided

VERSION = "2025.US.1120.book-reconciliation.1"
SCHEMA = "taxora/reviewed-corporate-reconciliation/1"
ROOT = ("schema", "tax_year", "jurisdiction", "form", "client_id", "return_id",
        "revision_id", "scope_reviewed", "book_snapshot_ref", "applicability_ref",
        "mode", "opening", "closing", "book_net_income", "adjustments",
        "return_line_28", "return_item_d", "schedule_k_item_9", "m3_part_i_line_11",
        "retained_earnings")
SOURCES = {
    "form": "https://www.irs.gov/pub/irs-prior/f1120--2025.pdf#page=6",
    "instructions": "https://www.irs.gov/instructions/i1120",
}


def _amount(value, signed=True):
    shape(value, ("amount", "source_ref"))
    return Amount(cents(value["amount"], signed=signed), ident(value["source_ref"]))


def _balance(value):
    shape(value, ("balances", "book_total_assets", "book_total_liabilities_equity"))
    shape(value["balances"], L_FIELDS)
    return BalanceSheet({k: _amount(v) for k, v in value["balances"].items()},
                        _amount(value["book_total_assets"]),
                        _amount(value["book_total_liabilities_equity"]))


def _adjustments(value):
    shape(value, M_FIELDS)
    output = {}
    for line in M_FIELDS:
        entries = []
        for entry in rows(value[line]):
            shape(entry, ("allocation_id", "amount", "difference"))
            if type(entry["difference"]) is not str or entry["difference"] not in {d.value for d in Difference}:
                raise guided("Schedule M-1", "Differences",
                    "Explicit M-1 difference classification required.",
                    "Give each difference one supported classification.")
            entries.append(Adjustment(ident(entry["allocation_id"]), _amount(entry["amount"]),
                                      Difference(entry["difference"])))
        output[line] = tuple(entries)
    return output


def _m2(value, data):
    shape(value, ("scope_reviewed", "other_increases", "distributions", "other_decreases"))
    reviewed(value["scope_reviewed"])
    shape(value["distributions"], ("cash", "stock", "property"))
    seen = set()
    evidence = {}

    def sum_group(key, items):
        total = 0
        evidence[key] = []
        for entry in rows(items):
            shape(entry, ("allocation_id", "amount"))
            allocation = ident(entry["allocation_id"])
            if allocation in seen:
                raise guided("Schedule M-2", "Allocations",
                    "Duplicate M-2 allocation.",
                    "List each M-2 allocation once.")
            seen.add(allocation)
            amount = _amount(entry["amount"], signed=False)
            total += amount.cents
            evidence[key].append({"allocation_id": allocation, "source_ref": amount.source_ref,
                                  "amount": usd(amount.cents)})
        return total

    m = {"1": data.opening.balances["25"].cents, "2": data.book_net_income.cents,
         "3": sum_group("3", value["other_increases"])}
    m["4"] = m["1"] + m["2"] + m["3"]
    for line, key in (("5a", "cash"), ("5b", "stock"), ("5c", "property")):
        m[line] = sum_group(line, value["distributions"][key])
    m["6"] = sum_group("6", value["other_decreases"])
    m["7"] = sum(m[k] for k in ("5a", "5b", "5c", "6"))
    m["8"] = m["4"] - m["7"]
    evidence["1"] = [data.opening.balances["25"].source_ref]
    evidence["2"] = [data.book_net_income.source_ref]
    evidence["closing_control"] = [data.closing.balances["25"].source_ref]
    return m, m["8"] - data.closing.balances["25"].cents, evidence


def calculate(request, expected_digest):
    shape(request, ROOT)
    if (request["schema"] != SCHEMA or type(request["tax_year"]) is not int
            or request["tax_year"] != 2025 or request["jurisdiction"] != "US"
            or request["form"] != "1120"):
        raise guided("Form 1120", "Schedules L, M-1 and M-2",
            "Unsupported corporate workpaper scope.",
            "Use the corporate workpaper schema and its supported tax year.")
    if type(expected_digest) is not str or digest(request) != expected_digest:
        raise guided("Form 1120", "Source digest",
            "Reviewed source digest mismatch.",
            "Recompute the digest from the reviewed request, or restore the request that matches it.")
    for key in ("client_id", "return_id", "revision_id"):
        ident(request[key])
    reviewed(request["scope_reviewed"])
    if type(request["mode"]) is not str or request["mode"] not in (
            M1Mode.STANDALONE.value, M1Mode.WITH_M3_PART_I.value):
        raise guided("Schedule M-1", "Applicability",
            "Reviewed Schedule M-1 applicability required.",
            "Record the reviewed Schedule M-1 applicability decision.")
    try:
        data = ReconciliationInput(
            2025, "1120", ident(request["book_snapshot_ref"]), ident(request["applicability_ref"]),
            M1Mode(request["mode"]), _balance(request["opening"]), _balance(request["closing"]),
            _amount(request["book_net_income"]), _adjustments(request["adjustments"]),
            _amount(request["return_line_28"]), _amount(request["return_item_d"]),
            _amount(request["schedule_k_item_9"]),
            None if request["m3_part_i_line_11"] is None else _amount(request["m3_part_i_line_11"]))
        result = reconcile(data)
    except InputError as exc:
        raise guided("Form 1120", "Schedules L, M-1 and M-2",
            str(exc),
            "Correct the schedule item this message names.") from None
    m2, m2_difference, m2_evidence = _m2(request["retained_earnings"], data)
    issues = [{"code": x.code, "field": x.field, "severity": "critical",
               "message": "Reconcile the reviewed source amounts before finalization.",
               "difference": None if x.difference_cents is None else usd(x.difference_cents)}
              for x in result.issues]
    if m2_difference:
        issues.append({"code": "M2_RETAINED_EARNINGS_MISMATCH", "field": "M2.8/L.closing.25",
                       "severity": "critical", "message": "Reconcile closing retained earnings to Schedule L.",
                       "difference": usd(m2_difference)})
    reconciled = not issues
    issues.append({"code": "1120.RETURN_INCOMPLETE", "field": "1120", "severity": "critical",
                   "message": "Partial reconciliation only; full return, attachment and review gates unavailable."})
    def amounts(mapping):
        return {str(k): usd(v) for k, v in mapping.items()}
    return {
        "schema": "taxora/corporate-reconciliation-workpaper/1", "version": VERSION,
        "tax_year": 2025, "jurisdiction": "US", "form": "1120",
        "input_digest": expected_digest, "client_id": request["client_id"],
        "return_id": request["return_id"], "revision_id": request["revision_id"],
        "schedule_l": {"opening": amounts(result.opening_lines), "closing": amounts(result.closing_lines)},
        "schedule_m1": amounts(result.m1_lines), "schedule_m2": amounts(m2),
        "difference_totals": {k.value: usd(v) for k, v in result.difference_totals.items()},
        "required_l_statements": list(result.required_l_statements),
        "m2_itemization_required": [k for k in ("3", "6") if m2_evidence[k]],
        "m2_source_evidence": m2_evidence, "sources": dict(SOURCES),
        "component_reconciled": reconciled, "diagnostics": issues,
        "can_finalize": False, "can_file": False, "can_efile": False,
    }
