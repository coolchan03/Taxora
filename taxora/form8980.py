"""Form 8980 (Rev. 12-2024): Partnership Request for Modification of Imputed Underpayments Under IRC Section 6225(c).

Official sources:
- f8980.pdf (Rev. 12-2024), XFA-only form (no AcroForm widgets), SHA-256
  2022113704c728bb0f02a478f2c2c1b56b5af819241276d173e38c3e5dab9b6e.  The page, item,
  part and column captions below were read from its XFA template.
- Publication 5346 (Rev. 12-2024), Instructions for Form 8980, SHA-256
  f7e93b052e03f5dcf42161371f4855c8f01d77132995d43bbf88f7449cb7c522.

This is a reviewed workpaper engine.  Form 8980 is a request and allocation form, not a
second imputed-underpayment computation: the IRS applies approved modifications.  The
engine therefore validates the identity, Item A submission type, timing rules, Item B
modification types, Item C partner structure and adjustment allocations, the Item E
parts and the Item F signature, and figures only the arithmetic printed on the form:

- Item C allocation check (Pub. 5346, Item C, column (9)): the direct partners'
  distributive shares after the source-partnership line add up to the source
  partnership adjustment on line 1.
- Item C column (13): a relevant partner's allocation equals that partner's direct
  column (9) share or indirect column (11) share.
- Item E Part I: column totals; column (8) is required for the alternative procedure
  and is zero for a partner modification amended return.
- Item E Part II: column totals; column (6) tax-exempt amount is a portion of column (3)
  and cannot exceed it.
- Item E Part III: column totals; column (4) rate-reduction amount cannot exceed the
  partner's column (3) share; a reduced rate must be lower than the reviewed-year
  highest rate supplied by the reviewer.  The engine does not derive reviewed-year
  rates or decide whether a partner qualifies for a rate.
- Item E Part IV (section 469(k) PTP passive losses): printed formulas:
  balance 5d = column (4) + columns (5a)-(5c); specified passive activity loss
  column (6) = the lesser of column (4) and column (5e); reduction in carryover
  column (7) = the lesser of column (3) and the magnitude of column (6), positive;
  adjusted balance column (8) = column (6) - column (7), as printed in Pub. 5346 page 23
  (column 6 is negative and column 7 positive, so the literal subtraction makes column 8
  more negative than column 6; reviewers must confirm the sign on Form 15028 column 8).
- Item E Parts V-IX: column totals where the form prints a total row.  Part V has no
  printed amount arithmetic beyond its total row; counts must match the listed rows.
- Item E Part VI: Form 976 figures are reviewed entries; the engine checks that a
  substantiating Form 976 or closing agreement is marked present and totals the columns.
- Item E Part VII: partner closing agreements; no arithmetic beyond the totals.
- Item E Part VIII: claimed treaty or statutory-exemption amounts cannot exceed the
  partner's corresponding total general or specific share; treaty and statutory
  columns are alternatives.
- Item E Part IX: reviewed entries; no arithmetic beyond the totals.

Timing (Pub. 5346, "When to Submit"): a NOPPA modification request is due within 270
calendar days after the NOPPA mailing date unless an extension is approved.  A Form 8980
attached to an AAR follows the AAR filing deadline; no NOPPA date or audit control
number applies.  AARs cannot use amended returns, alternative procedure or partner
closing agreements (Pub. 5346, General Instructions and Item E).  A corrected Form 8980
needs an accepted original; a supplemental or supporting-documents-only Form 8980 needs
a previously submitted original.

Not computed or decided here: the modified imputed underpayment, whether the IRS will
approve a modification, reviewed-year highest or capital-gain rates, partner ownership
or special-allocation percentages, underlying NOPPA facts, Form 872/8982/8983/15028
contents, the item D pre-approval merits, and signatures or PIN identity.  These stay
reviewed inputs or supporting attachments.  No filing-ready claim is made.
"""
from __future__ import annotations

import datetime
import re

from .individual_payroll import shape, ident, reviewed, cents, usd, digest, rows, guided

FORM = "Form 8980"
SOURCE = (
    "Form 8980 (Rev. 12-2024) XFA template; Publication 5346 (Rev. 12-2024), "
    "Instructions for Form 8980 (https://www.irs.gov/pub/irs-pdf/p5346.pdf)"
)
SOURCES = {
    "f8980.pdf": "2022113704c728bb0f02a478f2c2c1b56b5af819241276d173e38c3e5dab9b6e",
    "p5346.pdf": "f7e93b052e03f5dcf42161371f4855c8f01d77132995d43bbf88f7449cb7c522",
}
ROOT = (
    "reviewed_year_end", "partnership", "partnership_representative", "designated_individual",
    "highest_rate_percent", "audit_control_number", "submission_type", "modification_types",
    "submission_date", "noppa_mail_date", "extension_approved", "original_submitted",
    "original_accepted", "item_c", "part_iii_method", "part_iii_statement_attached",
    "part_v_explanation", "part_v_total_adjustments", "part_v_total_specific_ius",
    "item_d_preapproval_text", "parts", "electronic_signature", "signature", "source_id", "reviewed",
)
PARTNERSHIP = (
    "name", "tin", "address_type", "address_line1", "city", "state", "zip",
    "country", "province", "foreign_postal",
)
REPRESENTATIVE = (
    "type", "name", "tin", "first_name", "middle_name", "last_name",
    "address_line1", "city", "state", "zip",
)
ITEM_C = ("declared_partner_count", "partners", "adjustments")
PARTNER = (
    "partner_id", "name", "tin", "kind", "entity_type", "direct", "tier",
    "profit_pct", "loss_pct", "capital_pct",
)
ADJUSTMENT = (
    "adjustment_id", "description", "imputed_underpayment", "grouping", "subgrouping",
    "total_adjustment", "allocations",
)
ALLOCATION = ("partner_id", "direct_share", "indirect_share", "special_allocation", "relevant_share")
SIGNATURE = ("name", "title", "date", "phone", "pin", "manual_signature")
PARTS = ("part_i", "part_ii", "part_iii", "part_iv", "part_v", "part_vi", "part_vii", "part_viii", "part_ix")
PART_ROW = {
    "part_i": (
        "partner_id", "method", "form_8982_attached", "indirect_partner", "pass_through_treatment",
        "preapproved_modifications_applied", "general_reallocation_residual",
        "specific_reallocation_residual", "general_creditable_expenditure",
        "specific_creditable_expenditure", "general_credit", "specific_credit",
        "net_negative", "payment_amount",
    ),
    "part_ii": (
        "partner_id", "form_8983_attached", "general_reallocation_residual",
        "specific_reallocation_residual", "general_creditable_expenditure",
        "specific_creditable_expenditure", "general_credit", "specific_credit",
        "general_tax_exempt", "specific_tax_exempt",
    ),
    "part_iii": (
        "partner_id", "general_reallocation_residual", "specific_reallocation_residual",
        "general_rate_reduction", "specific_rate_reduction", "special_allocation",
        "general_income_code", "specific_income_code", "general_reduced_rate",
        "specific_reduced_rate",
    ),
    "part_iv": (
        "partner_id", "form_15028_attached", "general_reallocation_residual",
        "specific_reallocation_residual", "affected_year_loss", "utilization_year_1",
        "utilization_amount_1", "utilization_year_2", "utilization_amount_2",
        "utilization_year_3", "utilization_amount_3", "recent_year_balance",
    ),
    "part_v": (
        "adjustments_description", "general_amount", "specific_amount", "negative_amount",
        "reallocation_text", "residual_text", "creditable_expenditure_text", "credits_text",
        "requested_reallocation_text", "requested_residual_text",
        "requested_creditable_expenditure_text", "requested_credits_text",
    ),
    "part_vi": (
        "partner_id", "qie_type", "substantiating_form", "general_reallocation_residual",
        "specific_reallocation_residual", "general_creditable_expenditure",
        "specific_creditable_expenditure", "general_credit", "specific_credit",
        "tax_deficiency", "tax_deficiency_paid", "deficiency_dividend_cash",
        "deficiency_dividend_property_fmv", "deficiency_dividend_deduction",
    ),
    "part_vii": (
        "partner_id", "closing_agreement_attached", "general_reallocation_residual",
        "specific_reallocation_residual", "general_creditable_expenditure",
        "specific_creditable_expenditure", "general_credit", "specific_credit",
        "net_negative", "tax_paid", "penalty_paid", "date_paid", "other_years", "other_tax_paid",
    ),
    "part_viii": (
        "partner_id", "claim_type", "general_reallocation_residual",
        "specific_reallocation_residual", "general_creditable_expenditure",
        "specific_creditable_expenditure", "general_credit", "specific_credit",
        "country", "treaty_rate", "treaty_article", "income_type", "treaty_general_amount",
        "treaty_specific_amount", "irc_section", "statutory_general_amount",
        "statutory_specific_amount", "supporting_forms_retained",
    ),
    "part_ix": (
        "partner_id", "statement_attached", "general_reallocation_residual",
        "specific_reallocation_residual", "general_creditable_expenditure",
        "specific_creditable_expenditure", "general_credit", "specific_credit",
        "net_negative", "tax_paid", "penalty_paid", "date_paid",
    ),
}
MODIFICATION_TYPES = (
    "amended_returns", "tax_exempt_partners", "highest_tax_rate", "ptp_passive_losses",
    "number_composition", "qie_partners", "partner_closing_agreements",
    "foreign_partner_treaty_or_statutory", "other",
)
TYPE_TO_PART = dict(zip(MODIFICATION_TYPES, PARTS))
PART_TO_TYPE = {v: k for k, v in TYPE_TO_PART.items()}
SUBMISSION_TYPES = (
    "original", "supplemental", "corrected", "supporting_documents_only", "aar",
)
ENTITY_TYPES = (
    "Individual", "Corporation", "S Corporation", "Estate", "Trust", "Partnership",
    "Disregarded Entity", "Exempt Organization", "Individual Retirement Arrangement (IRA)",
    "Foreign Government",
)
GROUPINGS = ("Reallocation", "Residual", "Credit", "Creditable Expenditure")
INCOME_CODES = ("CG-GEN", "CG-1250", "CG-COLL", "QDIV", "ORDINC", "OTHER")
PASS_THROUGH = ("not_applicable", "not_subject_chapter_1", "subject_chapter_1")
MAX_DAYS = 270
_AMOUNT = re.compile(r"-?(?:0|[1-9][0-9]{0,11})(?:\.[0-9]{1,2})?")
_PCT = re.compile(r"(?:0|[1-9][0-9]{0,2})(?:\.[0-9]{1,4})?")
_TIN = re.compile(r"[0-9]{9}")


def _fail(line, message, fix):
    raise guided(FORM, line, message, fix)


def _text(value, line, label, *, limit=200, optional=False):
    if value is None or value == "":
        if optional:
            return None
        _fail(line, f"{label} is required.", f"Enter {label.lower()}.")
    if type(value) is not str:
        _fail(line, f"{label} must be text.", f"Enter {label.lower()} as text.")
    value = value.strip()
    if not value and not optional:
        _fail(line, f"{label} is required.", f"Enter {label.lower()}.")
    if len(value) > limit:
        _fail(line, f"{label} is longer than {limit} characters.", f"Shorten {label.lower()}.")
    return value or None


def _bool(value, line, label):
    if type(value) is not bool:
        _fail(line, f"{label} must be true or false.", f"Set {label.lower()} to true or false.")
    return value


def _date(value, line, label, *, optional=False):
    if value is None or value == "":
        if optional:
            return None
        _fail(line, f"{label} is required.", f"Enter {label.lower()} as YYYY-MM-DD.")
    if type(value) is not str or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        _fail(line, f"{label} must be a YYYY-MM-DD date.", f"Enter {label.lower()} as YYYY-MM-DD.")
    try:
        return datetime.date.fromisoformat(value)
    except ValueError:
        _fail(line, f"{label} is not a calendar date.", f"Enter {label.lower()} as a real YYYY-MM-DD date.")


def _amount(value, line, label, *, signed=False, required=True):
    if value is None or value == "":
        if not required:
            return 0
        _fail(line, f"{label} is required.", f"Enter {label.lower()} as a dollar amount, or 0 if none.")
    if type(value) is not str or not _AMOUNT.fullmatch(value):
        _fail(line, f"{label} must be a dollar amount with at most two decimals.", f"Enter {label.lower()} as text such as \"1200.50\".")
    if value.startswith("-") and not signed:
        _fail(line, f"{label} cannot be negative.", f"Enter {label.lower()} as zero or a positive amount.")
    return cents(value, signed=signed)


def _pct(value, line, label):
    if type(value) is not str or not _PCT.fullmatch(value) or float(value) > 100:
        _fail(line, f"{label} must be a percent from 0 to 100.", f"Enter {label.lower()} as text such as \"10\" or \"12.5\".")
    return value


def _tin(value, line, label, *, dashes=False, unknown=False, individual=False):
    if unknown and value == "UNKNOWN":
        return "UNKNOWN"
    text = _text(value, line, label, limit=20)
    compact = text.replace("-", "")
    if not _TIN.fullmatch(compact):
        _fail(line, f"{label} must have nine digits.", f"Enter {label.lower()} with nine digits.")
    if not dashes and compact != text:
        _fail(line, f"{label} must be entered without dashes.", f"Remove the dashes from {label.lower()}.")
    if not dashes:
        return compact
    if individual:
        return f"{compact[:3]}-{compact[3:5]}-{compact[5:]}"
    return f"{compact[:2]}-{compact[2:]}"


def _check_14(value, line, label, *, optional=True):
    return None if (optional and value in (None, "")) else _amount(value, line, label, signed=True)


def _sum(records, fields):
    out = {k: 0 for k in fields}
    for r in records:
        for k in fields:
            out[k] += r[k]
    return {k: usd(v) for k, v in out.items()}


def _validate_identity(q):
    p = q["partnership"]
    shape(p, PARTNERSHIP)
    name = _text(p["name"], "Line 1", "Partnership name", limit=120)
    tin = _tin(p["tin"], "Line 2", "Partnership TIN", dashes=False)
    atype = _text(p["address_type"], "Line 4", "Partnership address type", limit=10)
    if atype not in ("domestic", "foreign"):
        _fail("Line 4", "Partnership address type must be domestic or foreign.", "Set address_type to domestic or foreign.")
    line1 = _text(p["address_line1"], "Line 5a", "Partnership street address")
    city = _text(p["city"], "Line 5b", "Partnership city")
    if atype == "domestic":
        state = _text(p["state"], "Line 5c", "Partnership state", limit=2)
        if not re.fullmatch(r"[A-Z]{2}", state):
            _fail("Line 5c", "Partnership state must be a two-letter code.", "Use a two-letter state code such as PA.")
        zip_code = _text(p["zip"], "Line 5d", "Partnership ZIP code", limit=9)
        if not re.fullmatch(r"[0-9]{5}|[0-9]{9}", zip_code):
            _fail("Line 5d", "Partnership ZIP code must have 5 or 9 digits.", "Enter the ZIP code as 5 or 9 digits without a dash.")
        if p["country"] not in (None, "") or p["province"] not in (None, "") or p["foreign_postal"] not in (None, ""):
            _fail("Line 5", "A domestic address does not take foreign address fields.", "Clear country, province and foreign_postal, or change address_type to foreign.")
        out_p = {"name": name, "tin": tin, "address_type": atype, "address_line1": line1, "city": city,
                 "state": state, "zip": zip_code, "country": None, "province": None, "foreign_postal": None}
    else:
        country = _text(p["country"], "Line 5d", "Partnership foreign country code", limit=3)
        if not re.fullmatch(r"[A-Z]{2}", country):
            _fail("Line 5d", "Partnership foreign country code must be two capital letters.", "Use the two-letter IRS country code from the form list.")
        province = _text(p["province"], "Line 5c", "Partnership foreign province or state")
        postal = _text(p["foreign_postal"], "Line 5e", "Partnership foreign postal code", limit=20)
        if p["state"] not in (None, "") or p["zip"] not in (None, ""):
            _fail("Line 5", "A foreign address does not take state or ZIP fields.", "Clear state and zip, or change address_type to domestic.")
        out_p = {"name": name, "tin": tin, "address_type": atype, "address_line1": line1, "city": city,
                 "state": None, "zip": None, "country": country, "province": province, "foreign_postal": postal}

    pr = q["partnership_representative"]
    shape(pr, REPRESENTATIVE)
    ptype = _text(pr["type"], "PR line 1", "Partnership representative type", limit=10)
    if ptype not in ("entity", "individual"):
        _fail("PR line 1", "Partnership representative type must be entity or individual.", "Set the type to entity or individual.")
    pr_tin = _tin(pr["tin"], "PR line 3", "Partnership representative TIN", dashes=True, individual=(ptype == "individual"))
    pr_addr = (
        _text(pr["address_line1"], "PR line 4a", "Partnership representative street address"),
        _text(pr["city"], "PR line 4b", "Partnership representative city"),
    )
    state = _text(pr["state"], "PR line 4c", "Partnership representative state", limit=2)
    if not re.fullmatch(r"[A-Z]{2}", state):
        _fail("PR line 4c", "Partnership representative state must be a two-letter code.", "Use a two-letter state code.")
    zip_code = _text(pr["zip"], "PR line 4d", "Partnership representative ZIP code", limit=9)
    if not re.fullmatch(r"[0-9]{5}|[0-9]{9}", zip_code):
        _fail("PR line 4d", "Partnership representative ZIP code must have 5 or 9 digits.", "Enter the ZIP code as 5 or 9 digits without a dash.")
    di = q["designated_individual"]
    if ptype == "entity":
        pr_name = _text(pr["name"], "PR line 2", "Partnership representative entity name", limit=120)
        if any(pr[k] not in (None, "") for k in ("first_name", "middle_name", "last_name")):
            _fail("PR line 2", "An entity partnership representative does not take individual name fields.", "Clear first_name, middle_name and last_name.")
        out_pr = {"type": ptype, "name": pr_name, "tin": pr_tin, "first_name": None, "middle_name": None,
                  "last_name": None, "address_line1": pr_addr[0], "city": pr_addr[1], "state": state, "zip": zip_code}
        if type(di) is not dict:
            _fail("DI line 1", "A designated individual is required when the partnership representative is an entity.", "Supply the designated individual's name, TIN and address.")
        shape(di, ("first_name", "middle_name", "last_name", "tin", "address_line1", "city", "state", "zip"))
        first = _text(di["first_name"], "DI line 1a", "Designated individual first name", limit=60)
        middle = _text(di["middle_name"], "DI line 1b", "Designated individual middle name", limit=60, optional=True)
        last = _text(di["last_name"], "DI line 1c", "Designated individual last name", limit=60)
        di_tin = _tin(di["tin"], "DI line 2", "Designated individual TIN", dashes=True, individual=True)
        di_addr = (_text(di["address_line1"], "DI line 3a", "Designated individual street address"),
                   _text(di["city"], "DI line 3b", "Designated individual city"))
        di_state = _text(di["state"], "DI line 3c", "Designated individual state", limit=2)
        if not re.fullmatch(r"[A-Z]{2}", di_state):
            _fail("DI line 3c", "Designated individual state must be a two-letter code.", "Use a two-letter state code.")
        di_zip = _text(di["zip"], "DI line 3d", "Designated individual ZIP code", limit=9)
        if not re.fullmatch(r"[0-9]{5}|[0-9]{9}", di_zip):
            _fail("DI line 3d", "Designated individual ZIP code must have 5 or 9 digits.", "Enter the ZIP code as 5 or 9 digits without a dash.")
        out_di = {"first_name": first, "middle_name": middle, "last_name": last, "tin": di_tin,
                  "address_line1": di_addr[0], "city": di_addr[1], "state": di_state, "zip": di_zip}
    else:
        first = _text(pr["first_name"], "PR line 2a", "Partnership representative first name", limit=60)
        middle = _text(pr["middle_name"], "PR line 2b", "Partnership representative middle name", limit=60, optional=True)
        last = _text(pr["last_name"], "PR line 2c", "Partnership representative last name", limit=60)
        if pr["name"] not in (None, ""):
            _fail("PR line 2", "An individual partnership representative does not take an entity name.", "Clear name, or set the type to entity.")
        if di not in (None, {}):
            _fail("DI line 1", "Designated individual fields are only for an entity partnership representative.", "Set designated_individual to null.")
        out_pr = {"type": ptype, "name": None, "tin": pr_tin, "first_name": first, "middle_name": middle,
                  "last_name": last, "address_line1": pr_addr[0], "city": pr_addr[1], "state": state, "zip": zip_code}
        out_di = None
    return out_p, out_pr, out_di


def _validate_item_c(q, relevant_ids):
    ic = q["item_c"]
    shape(ic, ITEM_C)
    declared = ic["declared_partner_count"]
    if type(declared) is not int or not 1 <= declared <= 999:
        _fail("Item C A", "Total number of partners must be a whole number from 1 to 999.", "Enter the number of direct and indirect partners listed in Item C.")
    partners_raw = rows(ic["partners"], 999)
    if len(partners_raw) != declared:
        _fail("Item C A", f"Item C lists {len(partners_raw)} partners but the total number entered is {declared}.", "Make the partner count match the listed partners.")
    partners, index = [], {}
    direct_ids = set()
    for p in partners_raw:
        shape(p, PARTNER)
        pid = ident(p["partner_id"])
        if pid in index:
            _fail("Item C", "Duplicate partner identifier.", "Give each partner a unique partner_id.")
        name = _text(p["name"], "Item C column 3", "Partner name", limit=120)
        kind = _text(p["kind"], "Item C column 3", "Partner type", limit=10)
        if kind not in ("entity", "individual"):
            _fail("Item C column 3", "Partner kind must be entity or individual.", "Set kind to entity or individual.")
        tin = _tin(p["tin"], "Item C column 4", "Partner TIN", dashes=True, unknown=True, individual=(kind == "individual"))
        etype = _text(p["entity_type"], "Item C column 5", "Partner entity type", limit=50)
        if etype not in ENTITY_TYPES:
            _fail("Item C column 5", "Entity type is not one printed on Form 8980.", "Use one of: " + ", ".join(ENTITY_TYPES) + ".")
        if kind == "individual" and etype != "Individual":
            _fail("Item C column 5", "An individual partner must use entity type Individual.", "Set entity_type to Individual, or change kind to entity.")
        direct = _bool(p["direct"], "Item C column 1", "Direct partner flag")
        tier = p["tier"]
        if type(tier) is not int or tier < 1:
            _fail("Item C column 2", "Partner tier must be a whole number of 1 or more.", "Enter 1 for a direct partner and the tier number for an indirect partner.")
        if direct and tier != 1:
            _fail("Item C column 1", "A direct partner is in tier 1.", "Set tier to 1 for a direct partner, or clear direct for an indirect partner.")
        if not direct and tier == 1:
            _fail("Item C column 2", "An indirect partner needs its tier number above 1.", "Enter the partner's tier number, or set direct to true for a direct partner.")
        pcts = {k: _pct(p[k], "Item C columns 6-8", f"Partner {k.replace('_', ' ')}") for k in ("profit_pct", "loss_pct", "capital_pct")}
        row = {"partner_id": pid, "name": name, "tin": tin, "kind": kind, "entity_type": etype,
               "direct": direct, "tier": tier, **pcts}
        partners.append(row)
        index[pid] = row
        if direct:
            direct_ids.add(pid)
    if not partners:
        _fail("Item C", "Item C needs at least one partner.", "Add the source partnership's direct and relevant partners.")
    if not direct_ids:
        _fail("Item C", "Item C needs at least one direct partner.", "Mark the tier 1 partners as direct.")
    for pid in relevant_ids:
        if pid not in index:
            _fail("Item C", "An Item E partner is missing from the Item C structure table.", "Add the partner to Item C, or correct the partner_id in Item E.")

    adjustments_raw = rows(ic["adjustments"], 200)
    if not adjustments_raw:
        _fail("Item C", "Item C needs at least one adjustment allocation table.", "Add the NOPPA adjustment allocations relevant to the modification request.")
    adjustments, seen = [], set()
    for a in adjustments_raw:
        shape(a, ADJUSTMENT)
        aid = ident(a["adjustment_id"])
        if aid in seen:
            _fail("Item C", "Duplicate adjustment identifier.", "Give each adjustment allocation table a unique adjustment_id.")
        seen.add(aid)
        desc = _text(a["description"], "Item C adjustment", "Adjustment description", limit=120)
        iu = _text(a["imputed_underpayment"], "Item C adjustment", "Imputed underpayment label", limit=60)
        grouping = _text(a["grouping"], "Item C adjustment", "Grouping", limit=30)
        if grouping not in GROUPINGS:
            _fail("Item C adjustment", "Grouping must be Reallocation, Residual, Credit or Creditable Expenditure.", "Use the grouping printed on the NOPPA.")
        subgroup = _text(a["subgrouping"], "Item C adjustment", "Subgrouping", limit=80)
        total = _amount(a["total_adjustment"], "Item C adjustment line 1", "Source partnership adjustment", signed=True)
        allocs_raw = rows(a["allocations"], 999)
        if not allocs_raw:
            _fail("Item C allocation", "An adjustment needs partner allocation rows.", "Add the direct and indirect partner allocations.")
        allocs, seenp = [], set()
        direct_total = 0
        for al in allocs_raw:
            shape(al, ALLOCATION)
            pid = ident(al["partner_id"])
            if pid not in index:
                _fail("Item C allocation", "An allocation names a partner not listed in Item C.", "Add the partner to Item C, or correct partner_id.")
            if pid in seenp:
                _fail("Item C allocation", "A partner appears more than once in one adjustment allocation table.", "List each partner once in each adjustment table.")
            seenp.add(pid)
            partner = index[pid]
            direct_share = _check_14(al["direct_share"], "Item C column 9", "Direct partner share")
            indirect_share = _check_14(al["indirect_share"], "Item C column 11", "Indirect partner share")
            relevant_share = _check_14(al["relevant_share"], "Item C column 13", "Relevant partner share")
            special = _bool(al["special_allocation"], "Item C columns 10/12", "Special allocation flag")
            if partner["direct"]:
                if direct_share is None or indirect_share is not None:
                    _fail("Item C column 9", "A direct partner needs a direct share and no indirect share.", "Enter column 9 for a direct partner and leave column 11 empty.")
                direct_total += direct_share
                source_share = direct_share
            else:
                if indirect_share is None or direct_share is not None:
                    _fail("Item C column 11", "An indirect partner needs an indirect share and no direct share.", "Enter column 11 for an indirect partner and leave column 9 empty.")
                source_share = indirect_share
            if pid in relevant_ids:
                if relevant_share is None:
                    _fail("Item C column 13", f"Relevant partner {partner['name']} needs its column 13 allocation.", "Repeat the partner's column 9 or column 11 share in column 13.")
                if relevant_share != source_share:
                    _fail("Item C column 13", f"Relevant partner {partner['name']} has a column 13 allocation that does not match its share.", "Set column 13 equal to the partner's column 9 or column 11 share.")
            elif relevant_share is not None:
                _fail("Item C column 13", f"Partner {partner['name']} is not listed as a relevant partner in Item E but has a column 13 allocation.", "Leave column 13 blank for partners not in Item E, or add them to Item E.")
            allocs.append({"partner_id": pid, "direct_share": usd(direct_share) if direct_share is not None else None,
                           "indirect_share": usd(indirect_share) if indirect_share is not None else None,
                           "special_allocation": special, "relevant_share": usd(relevant_share) if relevant_share is not None else None})
        missing_direct = direct_ids - seenp
        if missing_direct:
            _fail("Item C allocation", "Every direct partner must appear in each adjustment allocation table.", "Add the missing direct partner rows to the adjustment table.")
        if direct_total != total:
            _fail("Item C column 9", f"Direct partner shares add up to {usd(direct_total)}, not the {usd(total)} source partnership adjustment.", "Correct column 9 so the direct partners' shares add up to line 1.")
        adjustments.append({"adjustment_id": aid, "description": desc, "imputed_underpayment": iu,
                            "grouping": grouping, "subgrouping": subgroup, "total_adjustment": usd(total),
                            "allocations": allocs})
    return {"declared_partner_count": declared, "partners": partners, "adjustments": adjustments}


def _validate_part(part, raw, index, relevant_ids, q):
    recs = []
    for r in rows(raw, 500):
        shape(r, PART_ROW[part])
        if part == "part_v":
            rec = {}
            rec["adjustments_description"] = _text(r["adjustments_description"], "Part V column 1", "Adjustment description", limit=200)
            rec["general_amount"] = _amount(r["general_amount"], "Part V column 2", "General adjustment amount", signed=True)
            rec["specific_amount"] = _amount(r["specific_amount"], "Part V column 3", "Specific adjustment amount", signed=True)
            rec["negative_amount"] = _amount(r["negative_amount"], "Part V column 4", "Negative adjustment amount", signed=True)
            if rec["negative_amount"] > 0:
                _fail("Part V column 4", "Negative adjustments must be zero or less.", "Enter column 4 as a negative amount or zero.")
            for key in ("reallocation_text", "residual_text", "creditable_expenditure_text", "credits_text",
                        "requested_reallocation_text", "requested_residual_text",
                        "requested_creditable_expenditure_text", "requested_credits_text"):
                rec[key] = _text(r[key], "Part V", key.replace("_", " "), limit=200)
            recs.append(rec)
            continue
        pid = ident(r["partner_id"])
        if pid not in index:
            _fail(part.upper(), "A partner is missing from the Item C structure table.", "Add the partner to Item C, or correct partner_id.")
        rec = {"partner_id": pid}
        if part == "part_i":
            method = _text(r["method"], "Part I", "Method", limit=30)
            if method not in ("amended_return", "alternative_procedure"):
                _fail("Part I columns 3a/3b", "Choose amended_return or alternative_procedure for each partner.", "Set method to amended_return or alternative_procedure.")
            if _bool(r["form_8982_attached"], "Part I", "Form 8982 attached flag") is not True:
                _fail("Part I", "A completed and signed Form 8982 is required for each partner listed in Part I.", "Attach Form 8982 for this partner, then mark form_8982_attached true.")
            pt = _text(r["pass_through_treatment"], "Part I columns 3d/3f", "Pass-through treatment", limit=30)
            if pt not in PASS_THROUGH:
                _fail("Part I columns 3d/3f", "Pass-through treatment must be not_applicable, not_subject_chapter_1 or subject_chapter_1.", "Choose one of the printed pass-through treatments.")
            pre = _bool(r["preapproved_modifications_applied"], "Part I column 3e", "Pre-approved modifications flag")
            if pre and pt != "not_subject_chapter_1":
                _fail("Part I column 3e", "Column 3e applies only when column 3d (not subject to chapter 1 tax) is checked.", "Set pass_through_treatment to not_subject_chapter_1, or clear preapproved_modifications_applied.")
            indirect = _bool(r["indirect_partner"], "Part I column 3c", "Indirect partner flag")
            if indirect == index[pid]["direct"]:
                _fail("Part I column 3c", f"Partner {index[pid]['name']} has an indirect-partner flag that does not match the Item C structure table.", "Check column 3c for an indirect partner and leave it blank for a direct partner.")
            rec.update({"method": method, "form_8982_attached": True,
                        "indirect_partner": indirect,
                        "pass_through_treatment": pt, "preapproved_modifications_applied": pre,
                        "general_reallocation_residual": _amount(r["general_reallocation_residual"], "Part I column 4", "General reallocation and residual share"),
                        "specific_reallocation_residual": _amount(r["specific_reallocation_residual"], "Part I column 4", "Specific reallocation and residual share"),
                        "general_creditable_expenditure": _amount(r["general_creditable_expenditure"], "Part I column 5", "General creditable expenditure share"),
                        "specific_creditable_expenditure": _amount(r["specific_creditable_expenditure"], "Part I column 5", "Specific creditable expenditure share"),
                        "general_credit": _amount(r["general_credit"], "Part I column 6", "General credit share", signed=True),
                        "specific_credit": _amount(r["specific_credit"], "Part I column 6", "Specific credit share", signed=True),
                        "net_negative": _amount(r["net_negative"], "Part I column 7", "Net negative adjustments", signed=True),
                        "payment_amount": _amount(r["payment_amount"], "Part I column 8", "Amount paid")})
            if rec["net_negative"] > 0:
                _fail("Part I column 7", "Net negative adjustments must be zero or less.", "Enter column 7 as a negative amount or zero.")
            if method == "amended_return" and rec["payment_amount"] != 0:
                _fail("Part I column 8", "Column 8 is entered only when the alternative procedure is checked.", "Set payment_amount to 0 for an amended return.")
            if method == "alternative_procedure" and r["payment_amount"] in (None, ""):
                _fail("Part I column 8", "The alternative procedure needs the amount paid in column 8.", "Enter the total amount paid in column 8.")
            if not any(rec[k] for k in ("general_reallocation_residual", "specific_reallocation_residual",
                                         "general_creditable_expenditure", "specific_creditable_expenditure",
                                         "general_credit", "specific_credit")):
                _fail("Part I columns 4-7", "Each partner listed in Part I needs at least one share amount in columns 4-7.", "Enter at least one positive or negative share amount.")
        elif part == "part_ii":
            if _bool(r["form_8983_attached"], "Part II", "Form 8983 attached flag") is not True:
                _fail("Part II", "A completed and signed Form 8983 is required for each partner listed in Part II.", "Attach Form 8983 for this partner, then mark form_8983_attached true.")
            rec.update({
                "form_8983_attached": True,
                "general_reallocation_residual": _amount(r["general_reallocation_residual"], "Part II column 3", "General reallocation and residual share"),
                "specific_reallocation_residual": _amount(r["specific_reallocation_residual"], "Part II column 3", "Specific reallocation and residual share"),
                "general_creditable_expenditure": _amount(r["general_creditable_expenditure"], "Part II column 4", "General creditable expenditure share"),
                "specific_creditable_expenditure": _amount(r["specific_creditable_expenditure"], "Part II column 4", "Specific creditable expenditure share"),
                "general_credit": _amount(r["general_credit"], "Part II column 5", "General credit share", signed=True),
                "specific_credit": _amount(r["specific_credit"], "Part II column 5", "Specific credit share", signed=True),
                "general_tax_exempt": _amount(r["general_tax_exempt"], "Part II column 6", "General tax-exempt amount"),
                "specific_tax_exempt": _amount(r["specific_tax_exempt"], "Part II column 6", "Specific tax-exempt amount"),
            })
            if not any(rec[k] for k in ("general_reallocation_residual", "specific_reallocation_residual",
                                         "general_creditable_expenditure", "specific_creditable_expenditure",
                                         "general_credit", "specific_credit")):
                _fail("Part II columns 3-6", "Each partner listed in Part II needs at least one entry in columns 3-6.", "Enter the partner's adjustment shares.")
            if rec["general_tax_exempt"] > rec["general_reallocation_residual"] or rec["specific_tax_exempt"] > rec["specific_reallocation_residual"]:
                _fail("Part II column 6", "Tax-exempt income cannot exceed the partner's column 3 share.", "Reduce column 6 to the portion of column 3 that is tax-exempt income.")
        elif part == "part_iii":
            rec.update({
                "general_reallocation_residual": _amount(r["general_reallocation_residual"], "Part III column 3", "General reallocation and residual share"),
                "specific_reallocation_residual": _amount(r["specific_reallocation_residual"], "Part III column 3", "Specific reallocation and residual share"),
                "general_rate_reduction": _amount(r["general_rate_reduction"], "Part III column 4", "General rate-reduction amount"),
                "specific_rate_reduction": _amount(r["specific_rate_reduction"], "Part III column 4", "Specific rate-reduction amount"),
                "special_allocation": _bool(r["special_allocation"], "Part III column 4", "Special allocation flag"),
                "general_income_code": _text(r["general_income_code"], "Part III column 5", "General income code", limit=10, optional=True),
                "specific_income_code": _text(r["specific_income_code"], "Part III column 5", "Specific income code", limit=10, optional=True),
                "general_reduced_rate": _text(r["general_reduced_rate"], "Part III column 6", "General reduced rate", limit=12, optional=True),
                "specific_reduced_rate": _text(r["specific_reduced_rate"], "Part III column 6", "Specific reduced rate", limit=12, optional=True),
            })
            if rec["general_rate_reduction"] > rec["general_reallocation_residual"] or rec["specific_rate_reduction"] > rec["specific_reallocation_residual"]:
                _fail("Part III column 4", "The rate-reduction amount cannot exceed the partner's column 3 share.", "Reduce column 4 to the portion of column 3 subject to the lower rate.")
            highest = q["highest_rate_percent"]
            if type(highest) is not str or not _PCT.fullmatch(highest) or not 0 < float(highest) <= 100:
                _fail("Part III", "Enter the reviewed-year highest rate as a percent from 0 to 100.", "Set highest_rate_percent to the highest reviewed-year rate supplied by the reviewer.")
            for code_key, amt_key, rate_key in (
                ("general_income_code", "general_rate_reduction", "general_reduced_rate"),
                ("specific_income_code", "specific_rate_reduction", "specific_reduced_rate"),
            ):
                if rec[amt_key] > 0:
                    if rec[code_key] not in INCOME_CODES:
                        _fail("Part III column 5", "A rate modification needs an income code printed on the form.", "Use one of: " + ", ".join(INCOME_CODES) + ".")
                    rate = rec[rate_key]
                    if rate is None or not _PCT.fullmatch(rate) or float(rate) > 100 or not 0 < float(rate) < float(highest):
                        _fail("Part III column 6", "The reduced rate must be lower than the reviewed-year highest rate.", "Enter a rate below highest_rate_percent.")
                elif rec[code_key] is not None or rec[rate_key] is not None:
                    _fail("Part III columns 5-6", "Income code and reduced rate belong only to an amount in column 4.", "Clear them when column 4 is zero.")
            if rec["special_allocation"] and not q["part_iii_statement_attached"]:
                _fail("Part III Line B", "A special allocation rate modification needs the required statement attached.", "Attach the required statement and set part_iii_statement_attached to true.")
        elif part == "part_iv":
            if _bool(r["form_15028_attached"], "Part IV", "Form 15028 attached flag") is not True:
                _fail("Part IV", "A signed Form 15028 is required with a PTP passive activity loss modification.", "Attach Form 15028 and set form_15028_attached to true.")
            rec.update({
                "form_15028_attached": True,
                "general_reallocation_residual": _amount(r["general_reallocation_residual"], "Part IV column 3", "General reallocation and residual share"),
                "specific_reallocation_residual": _amount(r["specific_reallocation_residual"], "Part IV column 3", "Specific reallocation and residual share"),
                "affected_year_loss": _amount(r["affected_year_loss"], "Part IV column 4", "Affected year loss", signed=True),
                "utilization_amount_1": _amount(r["utilization_amount_1"], "Part IV column 5a", "First utilization amount"),
                "utilization_amount_2": _amount(r["utilization_amount_2"], "Part IV column 5b", "Second utilization amount"),
                "utilization_amount_3": _amount(r["utilization_amount_3"], "Part IV column 5c", "Third utilization amount"),
                "recent_year_balance": _amount(r["recent_year_balance"], "Part IV column 5e", "Recent-year PTP passive activity loss", signed=True),
            })
            if rec["affected_year_loss"] > 0 or rec["recent_year_balance"] > 0:
                _fail("Part IV columns 4 and 5e", "Affected year loss and recent-year PTP balance must be zero or less.", "Enter these amounts as negative numbers.")
            for i, (yk, ak) in enumerate((("utilization_year_1", "utilization_amount_1"), ("utilization_year_2", "utilization_amount_2"), ("utilization_year_3", "utilization_amount_3")), 1):
                year = _text(r[yk], "Part IV column 5", f"Utilization year {i}", limit=20, optional=True)
                if rec[ak] > 0 and year is None:
                    _fail("Part IV column 5a-5c", "A utilization amount needs its year.", "Enter the taxable year for the utilization amount.")
                if rec[ak] == 0 and year is not None:
                    _fail("Part IV column 5a-5c", "A utilization year needs a positive amount.", "Enter the utilized amount, or clear the year.")
                rec[yk] = year
            balance = rec["affected_year_loss"] + rec["utilization_amount_1"] + rec["utilization_amount_2"] + rec["utilization_amount_3"]
            if balance > 0:
                _fail("Part IV column 5d", "Utilization of the affected year loss cannot exceed the affected year loss.", "Reduce columns 5a-5c so the balance is zero or less.")
            specified = min(rec["affected_year_loss"], rec["recent_year_balance"])
            share = rec["general_reallocation_residual"] + rec["specific_reallocation_residual"]
            reduction = min(share, -specified) if specified < 0 else 0
            adjusted = specified - reduction
            rec.update({"utilization_year_1": rec["utilization_year_1"], "utilization_year_2": rec["utilization_year_2"],
                        "utilization_year_3": rec["utilization_year_3"], "balance_5d": balance,
                        "specified_pal": specified, "reduction_carryover": reduction, "adjusted_balance": adjusted})
        elif part == "part_vi":
            qtype = _text(r["qie_type"], "Part VI column 3", "QIE type", limit=10)
            if qtype not in ("RIC", "REIT"):
                _fail("Part VI column 3", "QIE type must be RIC or REIT.", "Set qie_type to RIC or REIT.")
            subst = _text(r["substantiating_form"], "Part VI", "Substantiating form", limit=30)
            if subst not in ("form_976", "closing_agreement"):
                _fail("Part VI", "A QIE modification needs a substantiating Form 976 or closing agreement.", "Set substantiating_form to form_976 or closing_agreement.")
            rec.update({
                "qie_type": qtype, "substantiating_form": subst,
                "general_reallocation_residual": _amount(r["general_reallocation_residual"], "Part VI column 4", "General reallocation and residual share"),
                "specific_reallocation_residual": _amount(r["specific_reallocation_residual"], "Part VI column 4", "Specific reallocation and residual share"),
                "general_creditable_expenditure": _amount(r["general_creditable_expenditure"], "Part VI column 5", "General creditable expenditure share"),
                "specific_creditable_expenditure": _amount(r["specific_creditable_expenditure"], "Part VI column 5", "Specific creditable expenditure share"),
                "general_credit": _amount(r["general_credit"], "Part VI column 6", "General credit share", signed=True),
                "specific_credit": _amount(r["specific_credit"], "Part VI column 6", "Specific credit share", signed=True),
                "tax_deficiency": _amount(r["tax_deficiency"], "Part VI column 7", "Tax deficiency"),
                "tax_deficiency_paid": _amount(r["tax_deficiency_paid"], "Part VI column 8", "Tax deficiency paid"),
                "deficiency_dividend_cash": _amount(r["deficiency_dividend_cash"], "Part VI column 9", "Deficiency dividend cash"),
                "deficiency_dividend_property_fmv": _amount(r["deficiency_dividend_property_fmv"], "Part VI column 10", "Deficiency dividend property FMV"),
                "deficiency_dividend_deduction": _amount(r["deficiency_dividend_deduction"], "Part VI column 11", "Deficiency dividend deduction"),
            })
        elif part == "part_vii":
            if _bool(r["closing_agreement_attached"], "Part VII", "Closing agreement attached flag") is not True:
                _fail("Part VII", "A partner closing agreement is required for each partner listed in Part VII.", "Attach the closing agreement and set closing_agreement_attached to true.")
            rec.update({
                "closing_agreement_attached": True,
                "general_reallocation_residual": _amount(r["general_reallocation_residual"], "Part VII column 3", "General reallocation and residual share"),
                "specific_reallocation_residual": _amount(r["specific_reallocation_residual"], "Part VII column 3", "Specific reallocation and residual share"),
                "general_creditable_expenditure": _amount(r["general_creditable_expenditure"], "Part VII column 4", "General creditable expenditure share"),
                "specific_creditable_expenditure": _amount(r["specific_creditable_expenditure"], "Part VII column 4", "Specific creditable expenditure share"),
                "general_credit": _amount(r["general_credit"], "Part VII column 5", "General credit share", signed=True),
                "specific_credit": _amount(r["specific_credit"], "Part VII column 5", "Specific credit share", signed=True),
                "net_negative": _amount(r["net_negative"], "Part VII column 6", "Net negative adjustments", signed=True),
                "tax_paid": _amount(r["tax_paid"], "Part VII column 7", "Tax paid"),
                "penalty_paid": _amount(r["penalty_paid"], "Part VII column 8", "Penalty paid"),
                "other_years": _text(r["other_years"], "Part VII column 10", "Other modification years", limit=120, optional=True),
                "other_tax_paid": _amount(r["other_tax_paid"], "Part VII column 11", "Other-year tax paid"),
            })
            if rec["net_negative"] > 0:
                _fail("Part VII column 6", "Net negative adjustments must be zero or less.", "Enter column 6 as a negative amount or zero.")
            paid_date = _date(r["date_paid"], "Part VII column 9", "Date paid", optional=True)
            if (rec["tax_paid"] or rec["penalty_paid"]) and paid_date is None:
                _fail("Part VII column 9", "A payment needs its payment date.", "Enter date_paid as YYYY-MM-DD.")
            rec["date_paid"] = paid_date.isoformat() if paid_date else None
            if rec["other_tax_paid"] and not rec["other_years"]:
                _fail("Part VII columns 10-11", "Other-year tax paid needs the other modification year.", "Enter the year(s), or clear other_tax_paid.")
        elif part == "part_viii":
            claim = _text(r["claim_type"], "Part VIII", "Claim type", limit=12)
            if claim not in ("treaty", "statutory"):
                _fail("Part VIII", "Claim type must be treaty or statutory.", "Set claim_type to treaty or statutory.")
            if _bool(r["supporting_forms_retained"], "Part VIII", "Supporting forms retained flag") is not True:
                _fail("Part VIII", "Retain the Form W-8 series form or other supporting documentation for each Part VIII partner.", "Mark supporting_forms_retained true after the documentation is obtained.")
            rec.update({
                "claim_type": claim, "supporting_forms_retained": True,
                "general_reallocation_residual": _amount(r["general_reallocation_residual"], "Part VIII column 3a", "General reallocation and residual share"),
                "specific_reallocation_residual": _amount(r["specific_reallocation_residual"], "Part VIII column 3a", "Specific reallocation and residual share"),
                "general_creditable_expenditure": _amount(r["general_creditable_expenditure"], "Part VIII column 3b", "General creditable expenditure share"),
                "specific_creditable_expenditure": _amount(r["specific_creditable_expenditure"], "Part VIII column 3b", "Specific creditable expenditure share"),
                "general_credit": _amount(r["general_credit"], "Part VIII column 3c", "General credit share", signed=True),
                "specific_credit": _amount(r["specific_credit"], "Part VIII column 3c", "Specific credit share", signed=True),
            })
            general_cap = max(0, rec["general_reallocation_residual"]) + rec["general_creditable_expenditure"] + max(0, rec["general_credit"])
            specific_cap = max(0, rec["specific_reallocation_residual"]) + rec["specific_creditable_expenditure"] + max(0, rec["specific_credit"])
            if claim == "treaty":
                rec.update({
                    "country": _text(r["country"], "Part VIII column 4a", "Treaty country", limit=3),
                    "treaty_rate": _text(r["treaty_rate"], "Part VIII column 4b", "Treaty rate", limit=12),
                    "treaty_article": _text(r["treaty_article"], "Part VIII column 4c", "Treaty article and paragraph", limit=40),
                    "income_type": _text(r["income_type"], "Part VIII column 4d", "Treaty income type", limit=120),
                    "irc_section": None, "statutory_general_amount": 0, "statutory_specific_amount": 0,
                })
                if not re.fullmatch(r"[A-Z]{2}", rec["country"]):
                    _fail("Part VIII column 4a", "Treaty country must be a two-letter country code.", "Use the country code from the form list.")
                if not _PCT.fullmatch(rec["treaty_rate"]) or float(rec["treaty_rate"]) > 100:
                    _fail("Part VIII column 4b", "Treaty rate must be a percent from 0 to 100.", "Enter the treaty withholding rate as a percent.")
                tg = _amount(r["treaty_general_amount"], "Part VIII column 4e", "Treaty general amount")
                ts = _amount(r["treaty_specific_amount"], "Part VIII column 4e", "Treaty specific amount")
                if r["irc_section"] not in (None, "") or _amount(r["statutory_general_amount"], "Part VIII column 5b", "Statutory general amount", required=False) or _amount(r["statutory_specific_amount"], "Part VIII column 5b", "Statutory specific amount", required=False):
                    _fail("Part VIII columns 4-5", "Use either treaty columns 4a-4e or statutory columns 5a-5b, not both.", "Clear the statutory fields for a treaty claim.")
                if tg > general_cap or ts > specific_cap:
                    _fail("Part VIII column 4e", "The treaty amount cannot exceed the partner's corresponding general or specific share.", "Reduce the treaty amount to the portion of columns 3a-3c covered by the treaty.")
                rec.update({"treaty_general_amount": tg, "treaty_specific_amount": ts})
            else:
                rec.update({
                    "country": None, "treaty_rate": None, "treaty_article": None, "income_type": None,
                    "irc_section": _text(r["irc_section"], "Part VIII column 5a", "IRC section authority", limit=40),
                    "treaty_general_amount": 0, "treaty_specific_amount": 0,
                })
                sg = _amount(r["statutory_general_amount"], "Part VIII column 5b", "Statutory general amount")
                ss = _amount(r["statutory_specific_amount"], "Part VIII column 5b", "Statutory specific amount")
                if any(r[k] not in (None, "") for k in ("country", "treaty_rate", "treaty_article", "income_type")) or _amount(r["treaty_general_amount"], "Part VIII column 4e", "Treaty general amount", required=False) or _amount(r["treaty_specific_amount"], "Part VIII column 4e", "Treaty specific amount", required=False):
                    _fail("Part VIII columns 4-5", "Use either treaty columns 4a-4e or statutory columns 5a-5b, not both.", "Clear the treaty fields for a statutory exemption.")
                if sg > general_cap or ss > specific_cap:
                    _fail("Part VIII column 5b", "The statutory-exempt amount cannot exceed the partner's corresponding general or specific share.", "Reduce the exempt amount to the portion of columns 3a-3c exempt by statute.")
                rec.update({"statutory_general_amount": sg, "statutory_specific_amount": ss})
        elif part == "part_ix":
            if _bool(r["statement_attached"], "Part IX", "Statement attached flag") is not True:
                _fail("Part IX", "A statement describing each other modification is required.", "Attach the statement and set statement_attached to true.")
            rec.update({
                "statement_attached": True,
                "general_reallocation_residual": _amount(r["general_reallocation_residual"], "Part IX column 3", "General reallocation and residual share"),
                "specific_reallocation_residual": _amount(r["specific_reallocation_residual"], "Part IX column 3", "Specific reallocation and residual share"),
                "general_creditable_expenditure": _amount(r["general_creditable_expenditure"], "Part IX column 4", "General creditable expenditure share"),
                "specific_creditable_expenditure": _amount(r["specific_creditable_expenditure"], "Part IX column 4", "Specific creditable expenditure share"),
                "general_credit": _amount(r["general_credit"], "Part IX column 5", "General credit share", signed=True),
                "specific_credit": _amount(r["specific_credit"], "Part IX column 5", "Specific credit share", signed=True),
                "net_negative": _amount(r["net_negative"], "Part IX column 6", "Net negative adjustments", signed=True),
                "tax_paid": _amount(r["tax_paid"], "Part IX column 7", "Tax paid"),
                "penalty_paid": _amount(r["penalty_paid"], "Part IX column 8", "Penalty paid"),
            })
            if rec["net_negative"] > 0:
                _fail("Part IX column 6", "Net negative adjustments must be zero or less.", "Enter column 6 as a negative amount or zero.")
            paid_date = _date(r["date_paid"], "Part IX column 9", "Date paid", optional=True)
            if (rec["tax_paid"] or rec["penalty_paid"]) and paid_date is None:
                _fail("Part IX column 9", "A payment needs its payment date.", "Enter date_paid as YYYY-MM-DD.")
            rec["date_paid"] = paid_date.isoformat() if paid_date else None
        recs.append(rec)
    return recs


def _part_totals(part, recs):
    if part == "part_i":
        fields = ("general_reallocation_residual", "specific_reallocation_residual", "general_creditable_expenditure",
                  "specific_creditable_expenditure", "general_credit", "specific_credit", "net_negative", "payment_amount")
        return _sum(recs, fields)
    if part == "part_ii":
        fields = ("general_reallocation_residual", "specific_reallocation_residual", "general_creditable_expenditure",
                  "specific_creditable_expenditure", "general_credit", "specific_credit", "general_tax_exempt", "specific_tax_exempt")
        return _sum(recs, fields)
    if part == "part_iii":
        fields = ("general_reallocation_residual", "specific_reallocation_residual",
                  "general_rate_reduction", "specific_rate_reduction")
        out = _sum(recs, fields)
        out["partner_count"] = len(recs)
        return out
    if part == "part_iv":
        fields = ("general_reallocation_residual", "specific_reallocation_residual", "affected_year_loss",
                  "utilization_amount_1", "utilization_amount_2", "utilization_amount_3", "balance_5d",
                  "recent_year_balance", "specified_pal", "reduction_carryover", "adjusted_balance")
        return _sum(recs, fields)
    if part == "part_v":
        return _sum(recs, ("general_amount", "specific_amount", "negative_amount"))
    if part == "part_vi":
        fields = ("general_reallocation_residual", "specific_reallocation_residual", "general_creditable_expenditure",
                  "specific_creditable_expenditure", "general_credit", "specific_credit", "tax_deficiency",
                  "tax_deficiency_paid", "deficiency_dividend_cash", "deficiency_dividend_property_fmv",
                  "deficiency_dividend_deduction")
        return _sum(recs, fields)
    if part == "part_vii":
        fields = ("general_reallocation_residual", "specific_reallocation_residual", "general_creditable_expenditure",
                  "specific_creditable_expenditure", "general_credit", "specific_credit", "net_negative",
                  "tax_paid", "penalty_paid", "other_tax_paid")
        return _sum(recs, fields)
    if part == "part_viii":
        fields = ("general_reallocation_residual", "specific_reallocation_residual", "general_creditable_expenditure",
                  "specific_creditable_expenditure", "general_credit", "specific_credit", "treaty_general_amount",
                  "treaty_specific_amount", "statutory_general_amount", "statutory_specific_amount")
        return _sum(recs, fields)
    if part == "part_ix":
        fields = ("general_reallocation_residual", "specific_reallocation_residual", "general_creditable_expenditure",
                  "specific_creditable_expenditure", "general_credit", "specific_credit", "net_negative",
                  "tax_paid", "penalty_paid")
        return _sum(recs, fields)
    raise AssertionError(part)


def _json_row(part, rec, index):
    out = {}
    for k, v in rec.items():
        if k == "partner_id":
            out[k] = v
            out["partner_name"] = index[v]["name"]
            out["partner_tin"] = index[v]["tin"]
        elif isinstance(v, bool):
            out[k] = v
        elif isinstance(v, int):
            out[k] = usd(v)
        elif v is None or isinstance(v, str):
            out[k] = v
        else:
            out[k] = str(v)
    return out


def calculate(q, expected_digest):
    """Validate one Form 8980 modification request and return the reviewed workpaper."""
    if type(expected_digest) is not str or digest(q) != expected_digest:
        raise guided(FORM, "Review digest",
                     "Form 8980 input changed after review.",
                     "Review the changed input again and compute its digest.")
    shape(q, ROOT)
    reviewed(q["reviewed"])
    ident(q["source_id"])
    review = []
    r_end = _date(q["reviewed_year_end"], "Line 3", "Reviewed tax year end")
    if r_end < datetime.date(2018, 12, 31):
        _fail("Line 3", "Form 8980 applies to a reviewed year governed by the centralized partnership audit regime.", "Use a reviewed year ending on or after December 31, 2018.")
    partnership, representative, designated = _validate_identity(q)

    submission = _text(q["submission_type"], "Item A", "Submission type", limit=30)
    if submission not in SUBMISSION_TYPES:
        _fail("Item A", "Choose one of the printed Form 8980 submission types.", "Use original, supplemental, corrected, supporting_documents_only or aar.")
    submission_date = _date(q["submission_date"], "Item A", "Submission date")
    mail_date = _date(q["noppa_mail_date"], "Item A", "NOPPA mailing date", optional=True)
    extension = _bool(q["extension_approved"], "Item A", "Extension approved flag")
    prior_submitted = _bool(q["original_submitted"], "Item A", "Prior original submitted flag")
    prior_accepted = _bool(q["original_accepted"], "Item A", "Prior original accepted flag")
    audit = q["audit_control_number"]
    if submission == "aar":
        if audit not in (None, ""):
            _fail("Line 2", "Leave the audit control number blank when Form 8980 is attached to an AAR.", "Set audit_control_number to null for an AAR.")
        if mail_date is not None:
            _fail("Item A", "A Form 8980 attached to an AAR has no NOPPA mailing date or 270-day period.", "Set noppa_mail_date to null for an AAR.")
        if extension:
            _fail("Item A", "An extension of the NOPPA modification period does not apply to an AAR.", "Set extension_approved to false for an AAR.")
        deadline = None
        timing_note = "The AAR filing deadline applies; attach Form 8980 to the AAR when filed."
    else:
        if type(audit) is not str or not re.fullmatch(r"[0-9]{10}", audit):
            _fail("Line 2", "Enter the 10-digit audit control number from the NOPPA.", "Enter the audit control number as 10 digits, or choose the AAR submission type.")
        if mail_date is None:
            _fail("Item A", "A NOPPA modification request needs the NOPPA mailing date.", "Enter noppa_mail_date as YYYY-MM-DD from the NOPPA.")
        deadline = mail_date + datetime.timedelta(days=MAX_DAYS)
        if submission_date > deadline and not extension:
            _fail("Item A", f"The 270-day modification period ended on {deadline.isoformat()}.", "File by the deadline, or record an approved extension before submitting.")
        if extension:
            timing_note = f"An approved extension is recorded; otherwise the 270-day period ended {deadline.isoformat()}."
            review.append("Verify that the Form 8984 extension request was submitted and approved before the 270-day period ended.")
        else:
            timing_note = f"Filed within 270 calendar days after the NOPPA mailing date (deadline {deadline.isoformat()})."
        audit = audit.strip()

    if submission == "original":
        if prior_submitted or prior_accepted:
            _fail("Item A", "An original Form 8980 is the first request for this reviewed year.", "Set original_submitted and original_accepted to false, or choose the correct submission type.")
    elif submission == "supplemental":
        if not prior_submitted:
            _fail("Item A", "A supplemental Form 8980 is in addition to a previously submitted original request.", "Set original_submitted to true, or choose another submission type.")
    elif submission == "corrected":
        if not (prior_submitted and prior_accepted):
            _fail("Item A", "A corrected Form 8980 replaces a previously submitted and electronically accepted Form 8980.", "Confirm the original was submitted and accepted, or choose another submission type.")
    elif submission == "supporting_documents_only":
        if not prior_submitted:
            _fail("Item A", "Supporting documents only must substantiate a previously submitted Form 8980.", "Set original_submitted to true, or choose another submission type.")

    types = q["modification_types"]
    if type(types) is not list or not types or len(set(types)) != len(types):
        _fail("Item B", "Check at least one modification type, with no duplicates.", "Select one or more of the Item B modification types.")
    for t in types:
        if t not in MODIFICATION_TYPES:
            _fail("Item B", "Unknown modification type.", "Use one of: " + ", ".join(MODIFICATION_TYPES) + ".")
    if submission == "aar":
        forbidden = {"amended_returns", "partner_closing_agreements"}
        bad = sorted(forbidden & set(types))
        if bad:
            _fail("Item B", "Amended returns, the alternative procedure and partner closing agreements are not permitted in an AAR.", "Remove " + ", ".join(bad) + " from Item B, or file outside an AAR.")

    parts_raw = q["parts"]
    shape(parts_raw, PARTS)
    for part in PARTS:
        if type(parts_raw[part]) is not list:
            _fail(part.upper(), "Each Item E part must be a list of rows.", "Supply a list, using an empty list for an unused part.")
    # First pass: partner ids referenced in Item E, so Item C can validate column 13.
    relevant_ids = set()
    for part in PARTS:
        for r in parts_raw[part]:
            if type(r) is not dict:
                _fail(part.upper(), "Each Item E row must be a mapping.", "Pass each partner row as a dictionary.")
            if part != "part_v":
                pid = r.get("partner_id")
                if pid is not None:
                    relevant_ids.add(ident(pid))
    item_c = _validate_item_c(q, relevant_ids)

    index = {p["partner_id"]: p for p in item_c["partners"]}
    for part in PARTS:
        selected = PART_TO_TYPE[part] in types
        if selected and not parts_raw[part]:
            _fail("Item B / " + part.upper(), f"Item B selects {PART_TO_TYPE[part]} but {part.upper()} has no partner rows.", f"Add the {part.upper()} rows, or clear the Item B box.")
        if not selected and parts_raw[part]:
            _fail("Item B / " + part.upper(), f"{part.upper()} has rows but {PART_TO_TYPE[part]} is not checked in Item B.", f"Check {PART_TO_TYPE[part]} in Item B, or remove the {part.upper()} rows.")
    part_iii_method = q["part_iii_method"]
    if "highest_tax_rate" in types:
        if part_iii_method not in ("alternative_option", "liquidation_rule"):
            _fail("Part III Line B", "Choose the alternative-option method or the reviewed-year liquidation-rule method.", "Set part_iii_method to alternative_option or liquidation_rule.")
    elif part_iii_method is not None:
        _fail("Part III Line B", "Only a highest-tax-rate modification takes a Line B method.", "Set part_iii_method to null when Part III is not requested.")
    _bool(q["part_iii_statement_attached"], "Part III", "Part III statement attached flag")

    part_v = parts_raw["part_v"]
    v_expl = q["part_v_explanation"]
    v_adj = q["part_v_total_adjustments"]
    v_iu = q["part_v_total_specific_ius"]
    if "number_composition" in types:
        _text(v_expl, "Part V A", "Part V explanation", limit=400)
        if type(v_adj) is not int or not 1 <= v_adj <= 1000:
            _fail("Part V B", "Enter the total number of adjustments affected as a whole number of 1 or more.", "Set part_v_total_adjustments to the number of affected adjustments.")
        if type(v_iu) is not int or not 1 <= v_iu <= 1000:
            _fail("Part V C", "Enter the total number of specific imputed underpayments (or affected partners) as a whole number of 1 or more.", "Set part_v_total_specific_ius to the number requested.")
        if len(part_v) != v_iu:
            _fail("Part V C", f"Part V has {len(part_v)} rows but column C requests {v_iu}.", "Use one row for each specific imputed underpayment or affected partner listed in Part V.")
    elif any(x not in (None, "") for x in (v_expl, v_adj, v_iu)):
        _fail("Part V", "Part V fields are only completed when the number and composition modification is checked.", "Clear the Part V fields, or select number_composition in Item B.")
    if q["item_d_preapproval_text"] not in (None, ""):
        _text(q["item_d_preapproval_text"], "Item D", "Item D pre-approval description", limit=500)

    parts = {}
    counts = {}
    for part in PARTS:
        recs = _validate_part(part, parts_raw[part], index, relevant_ids, q) if parts_raw[part] else []
        parts[part] = {"rows": [_json_row(part, r, index) for r in recs], "totals": _part_totals(part, recs)}
        if part != "part_v":
            for r in recs:
                counts[r["partner_id"]] = counts.get(r["partner_id"], 0) + 1
    if submission == "aar" and parts["part_i"]["rows"]:
        _fail("Part I", "Amended returns and the alternative procedure are not permitted in an AAR.", "Remove Part I rows, or file outside an AAR.")
    if submission == "aar" and parts["part_vii"]["rows"]:
        _fail("Part VII", "Partner closing agreements are not permitted in an AAR.", "Remove Part VII rows, or file outside an AAR.")
    for pid, count in counts.items():
        if count > 1:
            review.append(f"{index[pid]['name']} appears in more than one Item E modification row; Pub. 5346 says a partner should generally be listed only once. Confirm the requested modification type.")
    if parts["part_iv"]["rows"]:
        review.append("Part IV column 8 follows the printed subtraction: column (6) minus positive column (7). "
                      "This makes the adjusted balance more negative than column (6); confirm the sign on "
                      "Form 15028 Part II column 8 before filing.")
    for t in types:
        part = TYPE_TO_PART[t]
        if part == "part_iii" and any(r["special_allocation"] for r in parts[part]["rows"]):
            review.append("Special-allocation rate modification: confirm the Line B method and attached schedule match the allocation method selected.")

    sig = q["signature"]
    shape(sig, SIGNATURE)
    sig_name = _text(sig["name"], "Item F", "Signer name", limit=120)
    sig_title = _text(sig["title"], "Item F", "Signer title", limit=80)
    sig_phone = _text(sig["phone"], "Item F", "Signer telephone number", limit=40)
    sig_date = _date(sig["date"], "Item F", "Signature date")
    pin = _text(sig["pin"], "Item F", "Electronic signature PIN", limit=5, optional=True)
    manual = _bool(sig["manual_signature"], "Item F", "Manual signature flag")
    electronic = _bool(q["electronic_signature"], "Item F", "Electronic signature flag")
    if electronic:
        if pin is None or not re.fullmatch(r"[0-9]{5}", pin):
            _fail("Item F", "An electronic signature needs the five-digit PIN.", "Enter the 5-digit PIN in signature.pin.")
        if manual:
            _fail("Item F", "Choose the electronic PIN signature or the manual AAR signature.", "Set manual_signature to false for an electronic signature.")
    else:
        if submission != "aar":
            _fail("Item F", "A Form 8980 submitted under the NOPPA procedure must be e-signed with the five-digit PIN.", "Set electronic_signature to true and enter the PIN. A manual signature is allowed only on an AAR filing.")
        if not manual:
            _fail("Item F", "A manually signed form needs manual_signature true.", "Mark manual_signature true, or use the electronic PIN signature.")
        if pin is not None:
            _fail("Item F", "A manual signature has no PIN.", "Clear signature.pin or use the electronic PIN signature.")
    if sig_date < submission_date:
        review.append("The signature date is before the submission date; confirm the dates on the signed form.")

    out = {
        "form": FORM,
        "reviewed_year_end": r_end.isoformat(),
        "partnership": partnership,
        "partnership_representative": representative,
        "designated_individual": designated,
        "submission_type": submission,
        "audit_control_number": audit,
        "submission_date": submission_date.isoformat(),
        "noppa_mail_date": mail_date.isoformat() if mail_date else None,
        "modification_period_deadline": deadline.isoformat() if deadline else None,
        "extension_approved": extension,
        "modification_types": list(types),
        "highest_rate_percent": q["highest_rate_percent"],
        "part_iii_method": part_iii_method,
        "part_v": {"explanation": v_expl, "total_adjustments": v_adj, "total_specific_ius": v_iu},
        "item_d_preapproval_text": q["item_d_preapproval_text"],
        "item_c": item_c,
        "item_e": {part: parts[part] for part in PARTS},
        "signature": {"name": sig_name, "title": sig_title, "phone": sig_phone,
                      "date": sig_date.isoformat(), "electronic": electronic,
                      "pin_supplied": pin is not None, "manual": manual},
        "timing_note": timing_note,
        "review": review + [
            "Form 8980 is a modification request and allocation schedule. The IRS determines the modified imputed underpayment after review; this workpaper does not recompute it.",
            "Related forms (Forms 8982, 8983, 15028 and Form 976 or a closing agreement), statements and supporting documents must be attached as required by Pub. 5346. This workpaper checks the reviewed attachment flags only.",
        ],
        "limits": [
            "No official-form print: the Rev. 12-2024 f8980.pdf is XFA-only with no AcroForm fields. taxora.review_copy_pdf.form8980_review_pdf prints a labeled text review copy only.",
            "Partner ownership percentages, special allocations, reviewed-year highest and capital-gain rates, NOPPA facts and IRS approval are reviewed inputs, not derived here.",
            "Signature PIN identity, actual attachment contents and the merits of Item D pre-approval are not verified.",
        ],
        "sources": dict(SOURCES),
        "source": SOURCE,
    }
    return out


__all__ = ["FORM", "SOURCE", "SOURCES", "MODIFICATION_TYPES", "SUBMISSION_TYPES", "calculate"]
