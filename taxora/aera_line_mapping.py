"""Map a validated Aera trial balance to proposed book inputs for one selected tax type.

Proposal only: nothing here writes books, posts amounts, or changes a return.
Validation is delegated to taxora.integration.prepare_import, which keeps the
single existing proposal contract (mapping shape, balance check, source splits,
duplicate detection). This module adds the account-group to tax-line table.

Contract:
- Each trial-balance row must carry exactly one ``account_group`` string.
  A list, a split, or a per-row ``tax_mapping`` is refused.
- Each group is either one target line of the selected tax type or one reviewed
  non-tax bucket. An account with no group, or an unknown group, is an error.
- Balances are debit positive when signed (debit minus credit). A group declares
  its normal side; an account on the opposite side is a sign flip and is refused.
- Target amounts are the existing prepare_import net by normal balance.
- Field names follow the 2025 printed-line keys already used by the repository
  chains (form1065_chain, form1120s_chain, schedule_c). Form 1120 page-1 field
  names for lines 1a-2 are assumed to match Form 1120-S and are unverified.
"""
from taxora.diagnostics import DiagnosticError
from decimal import localcontext

from .integration import prepare_import
from .model import fingerprint
from .money import amount, arithmetic_context, money

PROPOSAL_SCHEMA = "aera-taxora/line-mapping-proposal/1"

# group -> (target field, normal balance). Target fields are printed-line keys.
_GROUPS_1065 = {
    "gross_receipts": ("gross_receipts", "credit"),
    "sales_returns": ("returns_allowances", "debit"),
    "cost_of_goods_sold": ("cost_of_goods_sold", "debit"),
    "partnership_ordinary_income": ("ordinary_income_other_partnerships", "credit"),
    "other_income": ("other_income", "credit"),
    "guaranteed_payments": ("guaranteed_payments", "debit"),
    "wages": ("salaries", "debit"),
    "repairs": ("repairs", "debit"),
    "bad_debts": ("bad_debts", "debit"),
    "rent": ("rent", "debit"),
    "taxes_licenses": ("taxes_licenses", "debit"),
    "interest_expense": ("interest", "debit"),
    "retirement_plans": ("retirement", "debit"),
    "employee_benefits": ("employee_benefits", "debit"),
    "other_deductions": ("other_deductions", "debit"),
}

_GROUPS_1120 = {
    "gross_receipts": ("gross_receipts", "credit"),
    "sales_returns": ("returns_allowances", "debit"),
    "cost_of_goods_sold": ("cost_of_goods_sold", "debit"),
    "dividends": ("dividends", "credit"),
    "interest_income": ("interest", "credit"),
    "gross_rents": ("gross_rents", "credit"),
    "gross_royalties": ("gross_royalties", "credit"),
    "other_income": ("other_income", "credit"),
    "officer_compensation": ("officer_compensation", "debit"),
    "wages": ("salaries", "debit"),
    "repairs": ("repairs", "debit"),
    "bad_debts": ("bad_debts", "debit"),
    "rent": ("rents", "debit"),
    "taxes_licenses": ("taxes_licenses", "debit"),
    "interest_expense": ("interest_expense", "debit"),
    "charitable_contributions": ("charitable_contributions", "debit"),
    "advertising": ("advertising", "debit"),
    "pension_plans": ("pension_plans", "debit"),
    "employee_benefits": ("employee_benefits", "debit"),
    "other_deductions": ("other_deductions", "debit"),
}

_GROUPS_1120S = {
    "gross_receipts": ("gross_receipts", "credit"),
    "sales_returns": ("returns_allowances", "debit"),
    "cost_of_goods_sold": ("cost_of_goods_sold", "debit"),
    "other_income": ("other_income", "credit"),
    "officer_compensation": ("compensation_officers", "debit"),
    "wages": ("salaries", "debit"),
    "repairs": ("repairs", "debit"),
    "bad_debts": ("bad_debts", "debit"),
    "rent": ("rents", "debit"),
    "taxes_licenses": ("taxes_licenses", "debit"),
    "interest_expense": ("interest", "debit"),
    "advertising": ("advertising", "debit"),
    "pension_plans": ("pension", "debit"),
    "employee_benefits": ("employee_benefits", "debit"),
    "other_deductions": ("other_deductions", "debit"),
}

_GROUPS_SCHEDULE_C = {
    "gross_receipts": ("gross_receipts", "credit"),
    "sales_returns": ("returns", "debit"),
    "other_income": ("other_income", "credit"),
    "cost_of_goods_sold": ("cogs", "debit"),
    "advertising": ("line_8", "debit"),
    "vehicle_expense": ("line_9", "debit"),
    "commissions_fees": ("line_10", "debit"),
    "contract_labor": ("line_11", "debit"),
    "employee_benefits": ("line_14", "debit"),
    "insurance": ("line_15", "debit"),
    "interest_mortgage": ("line_16a", "debit"),
    "interest_other": ("line_16b", "debit"),
    "legal_professional": ("line_17", "debit"),
    "office_expense": ("line_18", "debit"),
    "pension_plans": ("line_19", "debit"),
    "rent_vehicles": ("line_20a", "debit"),
    "rent_other": ("line_20b", "debit"),
    "repairs": ("line_21", "debit"),
    "supplies": ("line_22", "debit"),
    "taxes_licenses": ("line_23", "debit"),
    "travel": ("line_24a", "debit"),
    "meals": ("line_24b", "debit"),
    "utilities": ("line_25", "debit"),
    "wages": ("line_26", "debit"),
}

# Reviewed non-tax buckets, shared by every tax type. No tax target; still balanced.
_NON_TAX = {
    "balance_sheet_asset": "debit",
    "balance_sheet_liability": "credit",
    "balance_sheet_equity": "credit",
    "owner_distributions": "debit",
    "intercompany_eliminated": "debit",
}

TAX_TYPES = {
    "1065": {"form": "1065", "groups": _GROUPS_1065},
    "1120": {"form": "1120", "groups": _GROUPS_1120},
    "1120-S": {"form": "1120-S", "groups": _GROUPS_1120S},
    "schedule-c": {"form": "Schedule C", "groups": _GROUPS_SCHEDULE_C},
}


class MappingError(DiagnosticError):
    """The export cannot be mapped to the selected tax type without guessing."""
    default_form = 'Aera trial balance mapping'
    default_fix = 'Choose a supported tax type or a reviewed mapping account named in the message, then retry.'


def _group_table(tax_type):
    if tax_type not in TAX_TYPES:
        raise MappingError("Unsupported selected tax type: " + repr(tax_type) + ".")
    return TAX_TYPES[tax_type]


def _resolve(row, tax_type, table):
    """Return (target_or_None, normal_balance) for one row; refuse anything ambiguous."""
    if not isinstance(row, dict):
        raise MappingError("Each trial-balance row must be an object.")
    account_id = row.get("account_id", "<missing>")
    if row.get("tax_mapping") is not None:
        raise MappingError("Account " + str(account_id) + " carries a per-row tax_mapping; "
                           "line mapping accepts only the reviewed account_group table.")
    group = row.get("account_group")
    if group is None:
        raise MappingError("Account " + str(account_id) + " is unmapped: no account_group.")
    if not isinstance(group, str):
        raise MappingError("Account " + str(account_id) + " must map to exactly one group; "
                           "split or list mappings are refused.")
    if group in _NON_TAX:
        return None, _NON_TAX[group]
    if group in table["groups"]:
        field, side = table["groups"][group]
        return {"form": table["form"].replace(" ", "-"), "field": field, "jurisdiction": "US",
                "normal_balance": side}, side
    raise MappingError("Account " + str(account_id) + " group " + repr(group)
                       + " is not in the reviewed " + tax_type + " table.")


def map_trial_balance(payload, *, selected_tax_type, expected_company_id, expected_tax_year,
                      previous_imports=None):
    """Return a no-write proposal mapping accounts to the selected tax type's lines.

    Raises ValueError (including MappingError) for any wrong company, year, tax type,
    unmapped or split account, or sign-flipped balance on a tax line. An opposite-side balance in a
    non-tax bucket is kept with its sign and listed as an OPPOSITE_SIDE_BALANCE diagnostic.
    """
    table = _group_table(selected_tax_type)
    if not isinstance(payload, dict) or not isinstance(payload.get("trial_balance"), list):
        raise MappingError("Export must be an object with a trial_balance list.")
    declared = payload.get("tax_type")
    if declared is not None and declared != selected_tax_type:
        raise MappingError("Export declares tax type " + repr(declared)
                           + " but the selected tax type is " + repr(selected_tax_type) + ".")

    # Resolve mappings on copies so the caller's export is never altered.
    rows = []
    resolved = []
    for row in payload["trial_balance"]:
        target, side = _resolve(row, selected_tax_type, table)
        normalized = dict(row)
        normalized["tax_mapping"] = target
        rows.append(normalized)
        resolved.append((row, target, side))
    scoped = dict(payload)
    scoped["trial_balance"] = rows
    scoped.pop("tax_type", None)

    # Shared validation: company, year, schema, balance, duplicate sources, identity.
    result = prepare_import(scoped, expected_company_id=expected_company_id,
                            expected_tax_year=expected_tax_year, previous_imports=previous_imports)

    mappings, contra = [], []
    with localcontext(arithmetic_context()):
        for row, target, side in resolved:
            debit, credit = money(row.get("debit")), money(row.get("credit"))
            signed = debit - credit  # debit positive
            if (side == "debit" and signed < 0) or (side == "credit" and signed > 0):
                if target is None:
                    # Accumulated depreciation, an overdraft or a deficit is ordinary and reaches no tax line.
                    contra.append({"code": "OPPOSITE_SIDE_BALANCE", "account_id": row["account_id"], "message":
                                   f"Account {row['account_id']} ({row['account_group']}) has a {'credit' if signed < 0 else 'debit'} "
                                   "balance. Confirm it is a contra account, an overdraft or a deficit, not a misfiled one."})
                else:
                    raise MappingError("Sign flip: account " + str(row["account_id"])
                                       + " is on the opposite side of its group's normal balance; reclassify explicitly.")
            mappings.append({
                "account_id": row["account_id"],
                "account_group": row["account_group"],
                "target": None if target is None else {"form": target["form"], "field": target["field"]},
                "non_tax_bucket": target is None,
                "normal_balance": side,
                "signed_balance": amount(signed),
                "source_split_ids": sorted(row["source_split_ids"]),
            })
    mappings.sort(key=lambda item: item["account_id"])
    targets = [{"form": item["form"], "field": item["field"], "amount": item["amount"],
                "account_ids": item["account_ids"], "source_split_ids": item["source_split_ids"]}
               for item in result["proposed_inputs"]]

    body = {"tax_type": selected_tax_type, "form": table["form"], "company_id": result["company_id"],
            "tax_year": result["tax_year"], "export_id": result["export_id"],
            "source_revision": result["source_revision"], "content_digest": result["content_digest"],
            "account_mappings": mappings, "target_totals": targets}
    return {
        "schema": PROPOSAL_SCHEMA,
        "status": result["status"],
        "posted": False,
        "selected_tax_type": selected_tax_type,
        "form": table["form"],
        "company_id": result["company_id"],
        "tax_year": result["tax_year"],
        "export_id": result["export_id"],
        "source_revision": result["source_revision"],
        "debits": result["debits"],
        "credits": result["credits"],
        "account_mappings": mappings,
        "target_totals": targets,
        "diagnostics": result["diagnostics"] + sorted(contra, key=lambda item: item["account_id"]),
        "fingerprint": fingerprint(body),
    }
