"""Native, synthetic-data Taxora preparation workspace.

SQLite connections belong to the storage worker. Tk receives detached results and
keeps newer edits until the matching revision acknowledgement arrives.
"""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import queue
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from types import SimpleNamespace
import webbrowser

from ..client_list import ClientListModel
from ..rules import calculate, package_1120h
from ..return_entry_screen import verified_sections
from ..print_preview import PrintLine, PrintModel, print_model, render_preview
from ..package_assembly import assemble_package
from ..storage import ClientStore, VersionConflict
from ..ui_session import ConflictingFieldsError, ReturnSession, client_changes, worksheet_rows
from ..ui_theme import apply_theme
from .return_entry_screen import Form709DoneeScreen

_FORMS = ("1120-H", "1040", "LA-IT-540", "MS-80-105", "1040-NR", "1120", "1120-S", "1065", "706", "709", "990", "990-N", "990-EZ", "1041")
_APP_CALCULATION_FORMS = frozenset(("1040", "1040-NR", "1041", "706", "709", "990-N", "990-EZ", "1065", "1120", "1120-S", "1120-H", "LA-IT-540", "MS-80-105"))
_CLIENT_SORT_COLUMNS = {"Client number": "client_number", "Name": "display_name", "Code": "client_code"}
_GROUPS = (
    ("Association", ("association_type",)),
    ("Income", ("dividends", "interest", "rents", "royalties", "capital_gain",
                "gain_4797", "other_income")),
    ("Deductions", ("wages", "repairs", "rent_expense", "taxes", "interest_expense",
                    "depreciation", "other_deductions")),
    ("Tax adjustments", ("tax_credits", "credit_recapture")),
    ("Payments and credits", ("prior_overpayment", "estimated_payments", "extension_payment",
                              "capital_gain_credit", "fuel_credit", "elective_payment",
                              "backup_withholding")),
)


def _input_specs_for_context(form, tax_year, saved_names=()):
    """Return verified field specs/groups, or the safe saved-draft fallback."""
    if form == "LA-IT-540" and tax_year == 2025:
        specs = [SimpleNamespace(name="filing_status", label="Louisiana filing status (must match federal)",
                                 kind="choice", choices=("1", "2", "3", "4", "5"), allow_negative=False),
                 SimpleNamespace(name="federal_filing_required", label="Federal return required?",
                                 kind="choice", choices=("Yes", "No"), allow_negative=False)]
        specs.extend(SimpleNamespace(name=name, label=caption, kind="money",
                                     choices=(), allow_negative=False)
                     for name, caption in (
                         ("line7", "Federal AGI / Louisiana Schedule E adjusted income"),
                         ("line9d", "Excess federal itemized deductions"), ("line12", "Priority 1 nonrefundable credits"),
                         ("line14", "Refundable child care credit"), ("line15", "Refundable school readiness credit"),
                         ("line16", "Louisiana earned income credit"), ("line17", "Other Priority 2 refundable credits"),
                         ("line21", "Priority 3 nonrefundable credits"), ("line23a", "Consumer use tax"),
                         ("line23b", "Electric/hybrid road usage fee"), ("line26", "Priority 4 refundable credits"),
                         ("line27", "Louisiana income tax withheld"), ("line28", "Credit carried forward"),
                         ("line29", "Estimated payments"), ("line30", "Extension payment"),
                         ("line33", "Underpayment penalty"), ("line35", "Donation from overpayment"),
                         ("line37", "Overpayment credited forward"), ("line40", "Military family assistance donation"),
                         ("line41", "Coastal protection donation"), ("line42", "Food bank donation"),
                         ("line43", "Interest"), ("line44", "Delinquent filing penalty"),
                         ("line45", "Delinquent payment penalty"), ("line46", "Underpayment penalty due")))
        return specs, (("Return status", ("filing_status", "federal_filing_required")),
                       ("Income and credits", ("line7", "line9d", "line12", "line14", "line15",
                                                "line16", "line17", "line21")),
                       ("Payments and settlement", ("line23a", "line23b", "line26", "line27", "line28",
                         "line29", "line30", "line33", "line35", "line37", "line40", "line41",
                         "line42", "line43", "line44", "line45", "line46")))
    if form == "MS-80-105" and tax_year == 2025:
        specs = [SimpleNamespace(name="filing_status", label="Mississippi filing status",
                                 kind="choice", choices=("3", "4", "5"), allow_negative=False),
                 SimpleNamespace(name="deduction_kind", label="Deduction type",
                                 kind="choice", choices=("standard", "itemized"), allow_negative=False),
                 SimpleNamespace(name="amended", label="Amended return?", kind="choice",
                                 choices=("No", "Yes"), allow_negative=False),
                 SimpleNamespace(name="line7_dependents", label="Line 7 qualifying dependent count",
                                 kind="text", choices=(), allow_negative=False),
                 SimpleNamespace(name="line8_exemptions", label="Line 8 age/blindness exemption count",
                                 kind="text", choices=(), allow_negative=False)]
        specs.extend(SimpleNamespace(name=f"line{number}", label=caption, kind="money",
                                     choices=(), allow_negative=number in tuple(range(38, 49)))
                     for number, caption in (
                         *((n, caption) for n, caption in zip(range(38, 49), (
                             "Wages", "Business income or loss", "Capital gain or loss", "Rent/royalty/partnership income",
                             "Farm income or loss", "Interest", "Dividends", "Alimony received", "Taxable pensions",
                             "Unemployment compensation", "Other income or loss"))),
                         *((n, f"Reviewed Mississippi adjustment line {n}") for n in range(50, 65)),
                         (14, "Reviewed Mississippi itemized deductions (itemized only)"),
                         (18, "Credit for tax paid to another state"), (19, "Other reviewed nonrefundable credits"),
                         (21, "Consumer use tax"), (22, "Catastrophe savings tax"), (24, "Mississippi withholding"),
                         (25, "Estimated/extension/original-return payments"), (26, "Electing pass-through entity tax credit"),
                         (27, "Original refund/credit (amended returns only)"), (30, "Overpayment interest/penalty"),
                         (32, "Amount credited to next year"), (33, "Voluntary contribution"),
                         (36, "Balance-due interest/penalty")))
        return specs, (("Return status", ("filing_status", "deduction_kind", "amended",
                                           "line7_dependents", "line8_exemptions")),
                       ("Mississippi income", tuple(f"line{n}" for n in range(38, 49))),
                       ("Mississippi adjustments", tuple(f"line{n}" for n in range(50, 65))),
                       ("Tax, credits, and payments", tuple(f"line{n}" for n in
                         (14, 18, 19, 21, 22, 24, 25, 26, 27, 30, 32, 33, 36))))
    if form == "709" and tax_year == 2025:
        return [SimpleNamespace(name="donee_rows", label="Present-interest gifts by donee",
                                kind="repeatable", choices=(), allow_negative=False)], \
               (("Form 709 donee gifts", ("donee_rows",)),)
    if form == "1120-H" and tax_year in (2024, 2025):
        return list(package_1120h(tax_year).inputs), _GROUPS
    if form == "1040" and tax_year == 2025:
        from ..return_entry_screen import form1040_chain_sections
        sections = form1040_chain_sections()
        specs = [SimpleNamespace(name=field.name, label=field.caption,
                                 kind=field.kind, choices=field.choices,
                                 allow_negative=field.allow_negative)
                 for section in sections for field in section.fields]
        return specs, tuple((section.title, tuple(field.name for field in section.fields))
                            for section in sections)
    try:
        sections = verified_sections(form, tax_year)
    except ValueError:
        sections = ()
    if sections:
        specs = [SimpleNamespace(name=field.name, label=field.caption,
                                 kind=field.kind, choices=field.choices,
                                 allow_negative=field.allow_negative)
                 for section in sections for field in section.fields]
        groups = tuple((section.title, tuple(field.name for field in section.fields))
                       for section in sections)
        return specs, groups
    specs = [SimpleNamespace(name=name, label=name.replace("_", " ").capitalize(),
                             kind="text", choices=(), allow_negative=False)
             for name in saved_names]
    return specs, (("Saved draft inputs", tuple(spec.name for spec in specs)),)


def _preview_model(result, form):
    """Build a draft preview from a current calculation result."""
    if not isinstance(result, dict) or not isinstance(result.get("lines"), dict):
        raise ValueError("A current calculation is required before previewing.")
    trace = result.get("trace", {})
    rows = []
    for key, amount in result["lines"].items():
        details = trace.get(key, {}) if isinstance(trace, dict) else {}
        caption = details.get("label", key) if isinstance(details, dict) else key
        line = key[4:] if isinstance(key, str) and key.startswith("line") else str(key)
        rows.append(PrintLine(line=line, caption=caption, amount=amount))
    return PrintModel(title=f"Draft worksheet preview | Form {form}", lines=tuple(rows))


def _preview_is_current(rendered_token, current_token):
    return rendered_token is not None and rendered_token == current_token


def _next_field_name(names, current):
    ordered = tuple(names)
    if not ordered:
        return None
    try:
        return ordered[(ordered.index(current) + 1) % len(ordered)]
    except ValueError:
        return ordered[0]


def _draft_package_model(result):
    """Translate a current calculation result into the draft package envelope."""
    if not isinstance(result, dict) or not isinstance(result.get("lines"), dict):
        raise ValueError("A current calculation is required before assembling a draft package.")
    pages = [{"id": "return-page-1", "kind": "return", "page": 1,
              "title": "Reviewed worksheet", "body": result["lines"]}]
    diagnostics = result.get("diagnostics", ())
    if isinstance(diagnostics, list):
        pages.extend({"id": f"diagnostic-{index + 1}", "kind": "diagnostic",
                      "page": index + 2, "title": "Review diagnostic", "body": diagnostic}
                      for index, diagnostic in enumerate(diagnostics))
    return {"pages": pages, "attachments": []}


def _write_draft_package(package, scratch_dir, form, tax_year):
    if not isinstance(package, dict) or package.get("fileable") is not False:
        raise ValueError("Only a non-fileable draft package may be exported from the app.")
    if not isinstance(form, str) or not form.strip() or type(tax_year) is not int:
        raise ValueError("A form and integer tax year are required for package export.")
    scratch_dir = Path(scratch_dir)
    scratch_dir.mkdir(parents=True, exist_ok=True)
    safe_form = "".join(char if char.isalnum() else "-" for char in form.strip()).strip("-")
    path = scratch_dir / f"{tax_year}-{safe_form}-draft-package.json"
    path.write_text(json.dumps(package, indent=2, sort_keys=True, default=str) + "\n",
                    encoding="utf-8")
    return path


def _calculation_record(year, form, data):
    try:
        if form == "LA-IT-540":
            if year != 2025:
                raise ValueError("Louisiana IT-540 calculation is supported only for 2025.")
            from ..state_la import individual_return
            inputs = dict(data.get("inputs", {}))
            status = inputs.pop("filing_status", None)
            required = inputs.pop("federal_filing_required", None)
            if required not in ("Yes", "No", True, False):
                raise ValueError("Confirm whether a federal return is required.")
            for name, value in inputs.items():
                if type(value) is str and (value.isdigit() or
                        value.startswith("-") and value[1:].isdigit()):
                    inputs[name] = int(value)
            result = individual_return(year, int(status) if type(status) is str and status.isdigit() else status,
                                      {**inputs, "federal_filing_required": required in ("Yes", True)})
            return {"tax_year": year, "jurisdiction": "US-LA", "form": "IT-540",
                    "package_version": "2025.US-LA.IT-540.0.1.0", "package_digest": None,
                    "input_digest": None,
                    "lines": {key: str(value) for key, value in result["lines"].items()},
                    "trace": {}, "source_catalog": {item["title"]: item for item in result["source_evidence"]},
                    "can_file": False, "required_attachments": [],
                    "diagnostics": [{"code": "CALCULATION_PARTIAL", "severity": "error",
                        "message": "Reviewed 2025 Louisiana resident IT-540 arithmetic is available; credit eligibility/workpapers, official print and filing remain blocked.",
                        "fields": []}]}
        if form == "MS-80-105":
            if year != 2025:
                raise ValueError("Mississippi Form 80-105 calculation is supported only for 2025.")
            from ..state_ms_individual import individual_return_2025
            inputs = dict(data.get("inputs", {}))
            for name, value in tuple(inputs.items()):
                if type(value) is str and (value.isdigit() or
                        value.startswith("-") and value[1:].isdigit()):
                    inputs[name] = int(value)
            status = inputs.get("filing_status")
            if type(status) is str and status.isdigit():
                inputs["filing_status"] = int(status)
            amended = inputs.get("amended")
            if amended in ("Yes", "No"):
                inputs["amended"] = amended == "Yes"
            result = individual_return_2025(inputs)
            return {"tax_year": year, "jurisdiction": "US-MS", "form": "80-105",
                    "package_version": "2025.US-MS.80-105.0.1.0", "package_digest": None,
                    "input_digest": None,
                    "lines": {key: str(value) for key, value in result["lines"].items()},
                    "trace": {}, "source_catalog": {item["title"]: item for item in result["source_evidence"]},
                    "can_file": False, "required_attachments": [],
                    "diagnostics": [{"code": "CALCULATION_PARTIAL", "severity": "error",
                        "message": "Reviewed 2025 resident Form 80-105 single-column arithmetic only; joint/combined returns, nonresident returns, detailed credit eligibility, official printing, and filing remain blocked.",
                        "fields": []}]}
        if year == 2025 and form == "1040":
            from ..form1040_chain import chain as compute_form1040
            line_inputs = data.get("inputs", {})
            result = compute_form1040(line_inputs)
            output = {
                "tax_year": year, "jurisdiction": "US", "form": form,
                "package_version": "2025.US.1040.0.1.0", "package_digest": None,
                "input_digest": None,
                "lines": {**{key: str(value) for key, value in line_inputs.items()},
                          **{key: str(value) for key, value in result.items()}},
                "trace": {}, "source_catalog": {}, "can_file": False,
                "required_attachments": [],
                "diagnostics": [{"code": "CALCULATION_PARTIAL", "severity": "error",
                                 "message": "Reviewed Form 1040 line arithmetic, with separately reconciled Schedule 8812 lines 19/28 when supplied; other credits, withholding detail, official package assembly, and filing are not available.",
                                 "fields": []}],
            }
            reviewed = data.get("reviews", {}).get("individual_schedules_2_3")
            if reviewed is not None:
                from ..individual_schedules_2_3 import review_schedule_record
                output["reviewed_schedules"] = review_schedule_record(reviewed)
                output["diagnostics"].append({"code": "SCHEDULE_REVIEW_PARTIAL", "severity": "error",
                                               "message": "Reviewed Schedule 2 and Schedule 3 totals are recorded; supplemental schedule printing, official package assembly, and filing are not available.",
                                               "fields": []})
            reviewed_2441 = data.get("reviews", {}).get("form2441")
            if reviewed_2441 is not None:
                from ..form2441 import review_record
                output["reviewed_form2441"] = review_record(reviewed_2441)
                output["diagnostics"].append({"code": "FORM2441_REVIEW_PARTIAL", "severity": "error",
                                               "message": "Reviewed Form 2441 line 11 is routed to Schedule 3 line 2 and Form 1040 line 20 when Schedule 3 reconciles; official printing, package assembly, and filing are not available.",
                                               "fields": []})
            reviewed_8995a = data.get("reviews", {}).get("form8995a")
            if reviewed_8995a is not None:
                from ..form8995a import review_record
                output["reviewed_form8995a"] = review_record(reviewed_8995a)
                output["diagnostics"].append({"code": "FORM8995A_REVIEW_PARTIAL", "severity": "error",
                                               "message": "Reviewed Form 8995-A results are recorded; Form 1040 QBI wiring, official printing, and filing are not available.",
                                               "fields": []})
            reviewed_5329 = data.get("reviews", {}).get("form5329")
            if reviewed_5329 is not None:
                from ..form5329 import review_record
                output["reviewed_form5329"] = review_record(reviewed_5329)
                output["diagnostics"].append({"code": "FORM5329_REVIEW_PARTIAL", "severity": "error",
                                               "message": "Reviewed Form 5329 results are recorded, including Schedule 2 line 8; official printing, package assembly, and filing are not available.",
                                               "fields": []})
            reviewed_8960 = data.get("reviews", {}).get("form8960")
            if reviewed_8960 is not None:
                from ..niit_8960 import review_record
                output["reviewed_form8960"] = review_record(reviewed_8960)
                output["diagnostics"].append({"code": "FORM8960_REVIEW_PARTIAL", "severity": "error",
                                               "message": "Reviewed Form 8960 tax is routed to Schedule 2 line 12 and Form 1040 lines 23-24 when MAGI reconciles; special MAGI cases, official printing, package assembly, and filing remain unavailable.",
                                               "fields": []})
            reviewed_6251 = data.get("reviews", {}).get("form6251")
            if reviewed_6251 is not None:
                from ..amt_6251 import review_record
                output["reviewed_form6251"] = review_record(reviewed_6251)
                output["diagnostics"].append({"code": "FORM6251_REVIEW_PARTIAL", "severity": "error",
                                               "message": "Reviewed Form 6251 AMT is routed to Schedule 2 lines 2-3 and Form 1040 lines 17-18 when AGI, line 14 deductions, and regular tax reconcile; official printing, package assembly, and filing are not available.",
                                               "fields": []})
            reviewed_8949 = data.get("reviews", {}).get("form8949")
            if reviewed_8949 is not None:
                from ..form8949 import review_record
                output["reviewed_form8949"] = review_record(reviewed_8949)
                output["diagnostics"].append({"code": "FORM8949_REVIEW_PARTIAL", "severity": "error",
                                               "message": "Reviewed Schedule D line 16 gain or line 21 limited loss is routed to Form 1040 line 7a; capital-gain tax worksheets, official printing, package assembly, and filing are not available.",
                                               "fields": []})
            reviewed_ss = data.get("reviews", {}).get("social_security")
            if reviewed_ss is not None:
                from ..social_security_taxable import review_record
                output["reviewed_social_security"] = review_record(reviewed_ss)
                output["diagnostics"].append({"code": "SOCIAL_SECURITY_REVIEW_PARTIAL", "severity": "error",
                                               "message": "Reviewed taxable Social Security benefits are routed to Form 1040 line 6b; official printing, package assembly, and filing are not available.",
                                               "fields": []})
            reviewed_4797 = data.get("reviews", {}).get("form4797")
            if reviewed_4797 is not None:
                from ..form4797 import review_record
                output["reviewed_form4797"] = review_record(reviewed_4797)
                output["diagnostics"].append({"code": "FORM4797_REVIEW_PARTIAL", "severity": "error",
                                               "message": "Reviewed Form 4797 ordinary gain routes through Schedule 1 when its long-term gain is separately reconciled to Schedule D; official printing, package assembly, and filing are not available.",
                                               "fields": []})
            reviewed_4562 = data.get("reviews", {}).get("form4562_depreciation")
            if reviewed_4562 is not None:
                from ..form4562_depreciation import review_record
                output["reviewed_form4562_depreciation"] = review_record(reviewed_4562)
                output["diagnostics"].append({"code": "FORM4562_REVIEW_PARTIAL", "severity": "error",
                                               "message": "Reviewed Form 4562 Part III depreciation is recorded; Form 1040 depreciation wiring, official printing, package assembly, and filing are not available.",
                                               "fields": []})
            reviewed_3800 = data.get("reviews", {}).get("form3800")
            if reviewed_3800 is not None:
                from ..form3800 import review_record
                output["reviewed_form3800"] = review_record(reviewed_3800)
                output["diagnostics"].append({"code": "FORM3800_REVIEW_PARTIAL", "severity": "error",
                                               "message": "Reviewed Form 3800 general business credit results are recorded; Form 1040 credit wiring, official printing, package assembly, and filing are not available.",
                                               "fields": []})
            reviewed_8582 = data.get("reviews", {}).get("form8582")
            if reviewed_8582 is not None:
                from ..form8582 import review_record
                output["reviewed_form8582"] = review_record(reviewed_8582)
                output["diagnostics"].append({"code": "FORM8582_REVIEW_PARTIAL", "severity": "error",
                                               "message": "Reviewed Form 8582 passive-loss results are recorded; Form 1040 Schedule E wiring, official printing, package assembly, and filing are not available.",
                                               "fields": []})
            reviewed_retirement = data.get("reviews", {}).get("retirement")
            if reviewed_retirement is not None:
                from ..individual_retirement import review_record
                output["reviewed_retirement"] = review_record(reviewed_retirement)
                output["diagnostics"].append({"code": "RETIREMENT_REVIEW_PARTIAL", "severity": "error",
                                               "message": "Reviewed retirement/Form 8606 results are recorded; Form 1040 line wiring, official printing, package assembly, and filing are not available.",
                                               "fields": []})
            reviewed_schedule_b = data.get("reviews", {}).get("schedule_b")
            if reviewed_schedule_b is not None:
                from ..schedule_b import review_record
                output["reviewed_schedule_b"] = review_record(reviewed_schedule_b)
                output["diagnostics"].append({"code": "SCHEDULE_B_REVIEW_PARTIAL", "severity": "error",
                                               "message": "Reviewed Schedule B interest and ordinary dividends are reconciled and applied to Form 1040 lines 2b/3b; official printing, package assembly, and filing are not available.",
                                               "fields": []})
            reviewed_schedule_c = data.get("reviews", {}).get("schedule_c")
            if reviewed_schedule_c is not None:
                from ..schedule_c import review_record
                output["reviewed_schedule_c"] = review_record(reviewed_schedule_c)
                output["diagnostics"].append({"code": "SCHEDULE_C_REVIEW_PARTIAL", "severity": "error",
                                               "message": "Positive reviewed Schedule C profit can be routed to Form 1040 line 8 when its Schedule 1 total reconciles; loss limitations, self-employment tax, official printing, package assembly, and filing remain separate.",
                                               "fields": []})
            reviewed_schedule_e = data.get("reviews", {}).get("schedule_e")
            if reviewed_schedule_e is not None:
                from ..schedule_e import review_record
                output["reviewed_schedule_e"] = review_record(reviewed_schedule_e)
                output["diagnostics"].append({"code": "SCHEDULE_E_REVIEW_PARTIAL", "severity": "error",
                                               "message": "Positive reviewed Schedule E income can be routed to Form 1040 line 8 when its Schedule 1 total reconciles; loss limitations, official printing, package assembly, and filing remain separate.",
                                               "fields": []})
            reviewed_schedule_se = data.get("reviews", {}).get("schedule_se")
            if reviewed_schedule_se is not None:
                from ..schedule_se import review_record
                output["reviewed_schedule_se"] = review_record(reviewed_schedule_se)
                output["diagnostics"].append({"code": "SCHEDULE_SE_REVIEW_PARTIAL", "severity": "error",
                                               "message": "Reviewed Schedule SE tax is reconciled to employment-tax records and Schedule 2; its half-tax deduction must also match reviewed income before Form 1040 AGI recalculates. Official printing, package assembly, and filing remain unavailable.",
                                               "fields": []})
            reviewed_income = data.get("reviews", {}).get("individual_income")
            if reviewed_income is not None:
                from ..individual_income import review_record
                output["reviewed_individual_income"] = review_record(reviewed_income)
                output["diagnostics"].append({"code": "INDIVIDUAL_INCOME_REVIEW_PARTIAL", "severity": "error",
                                               "message": "Digest-bound reviewed income candidates are reconciled and applied to Form 1040 income lines; eligibility, withholding detail, official package assembly, and filing remain unavailable.",
                                               "fields": []})
            reviewed_deductions = data.get("reviews", {}).get("individual_deductions")
            if reviewed_deductions is not None:
                from ..individual_deductions import review_record
                output["reviewed_individual_deductions"] = review_record(reviewed_deductions)
                output["diagnostics"].append({"code": "INDIVIDUAL_DEDUCTIONS_REVIEW_PARTIAL", "severity": "error",
                                               "message": "Reviewed selected deduction and Schedule 1-A line 38 are reconciled and applied to Form 1040 lines 12e and 13b; official printing, package assembly, and filing remain unavailable.",
                                               "fields": []})
            reviewed_credits = data.get("reviews", {}).get("form8812")
            if reviewed_credits is not None:
                from ..individual_credits import review_record
                credit_result = review_record(reviewed_credits)
                questionnaire = reviewed_credits["questionnaire"]
                from ..individual_payroll import cents
                if (cents(questionnaire["agi"]) != cents(result["11a"])
                        or cents(questionnaire["line18_tax"]) != cents(result["18"])
                        or cents(questionnaire["schedule3_line8"]) != cents(line_inputs["20"])):
                    raise ValueError("Reviewed Schedule 8812 AGI, tax, or Schedule 3 line 8 does not reconcile to Form 1040.")
                line_inputs = dict(line_inputs)
                line_inputs["19"] = credit_result["return_line_candidates"]["1040.19"]
                line_inputs["28"] = credit_result["return_line_candidates"]["1040.28"]
                result = compute_form1040(line_inputs)
                output["lines"] = {**{key: str(value) for key, value in line_inputs.items()},
                                    **{key: str(value) for key, value in result.items()}}
                output["reviewed_form8812"] = credit_result
                output["diagnostics"].append({"code": "FORM8812_WIRED", "severity": "info",
                    "message": "Reviewed Schedule 8812 credit amounts were reconciled and applied to Form 1040 lines 19 and 28.",
                    "fields": ["19", "28"]})
                output["diagnostics"].append({"code": "FORM8812_REVIEW_PARTIAL", "severity": "error",
                                               "message": "Reviewed Form 8812 lines 19/28 are wired; Worksheet B cases, other credit interactions, official printing, package assembly, and filing are not available.",
                                               "fields": []})
            reviewed_education = data.get("reviews", {}).get("form8863")
            if reviewed_education is not None:
                from ..form8863 import review_record
                from ..individual_payroll import cents
                education_result = review_record(reviewed_education)
                questionnaire = reviewed_education["questionnaire"]
                child_credit_result = output.get("reviewed_form8812")
                if (child_credit_result is not None and
                        cents(child_credit_result["credit_limit_worksheet_a"]["schedule3_lines"]["3"])
                        != cents(education_result["line_candidates"]["19"])):
                    raise ValueError("Reviewed Form 8863 line 19 does not reconcile to Schedule 8812 Worksheet A Schedule 3 line 3.")
                if (cents(questionnaire["magi"]) != cents(result["11a"])
                        or cents(questionnaire["line18_tax"]) != cents(result["18"])):
                    raise ValueError("Reviewed Form 8863 MAGI or line 18 tax does not reconcile to Form 1040.")
                if data.get("filing_status") != questionnaire["filing_status"]:
                    raise ValueError("Reviewed Form 8863 filing status does not reconcile to Form 1040.")
                if cents(education_result["schedule3_line8"]) != cents(line_inputs["20"]):
                    raise ValueError("Reviewed Form 8863 and other Schedule 3 lines do not reconcile to Form 1040 line 20.")
                line_inputs = dict(line_inputs)
                line_inputs["29"] = education_result["return_line_candidates"]["1040.29"]
                result = compute_form1040(line_inputs)
                output["lines"] = {**{key: str(value) for key, value in line_inputs.items()},
                                    **{key: str(value) for key, value in result.items()}}
                output["reviewed_form8863"] = education_result
                output["diagnostics"].append({"code": "FORM8863_WIRED", "severity": "info",
                    "message": "Reviewed Form 8863 refundable credit and Schedule 3 total were reconciled to Form 1040.",
                    "fields": ["20", "29"]})
                output["diagnostics"].append({"code": "FORM8863_REVIEW_PARTIAL", "severity": "error",
                    "message": "Reviewed Form 8863 line 29 and Schedule 3 line 8 are reconciled; complete education-credit eligibility, other credit interactions, official printing, package assembly, and filing remain separate review steps.",
                    "fields": []})
            reviewed_ebl = data.get("reviews", {}).get("form461")
            if reviewed_ebl is not None:
                from ..excess_business_loss import review_record
                output["reviewed_form461"] = review_record(reviewed_ebl)
                output["diagnostics"].append({"code": "FORM461_REVIEW_PARTIAL", "severity": "error",
                                               "message": "Reviewed Form 461 line 8p is applied to Form 1040 line 8 only when its Schedule C/E lines reconcile; official printing, package assembly, and filing are not available.",
                                               "fields": []})
            reviewed_schedule_a = data.get("reviews", {}).get("schedule_a")
            if reviewed_schedule_a is not None:
                from ..individual_schedule_a import review_record
                output["reviewed_schedule_a"] = review_record(reviewed_schedule_a)
                output["diagnostics"].append({"code": "SCHEDULE_A_REVIEW_PARTIAL", "severity": "error",
                                               "message": "Reviewed Schedule A results are recorded; Form 1040 deduction selection, official printing, package assembly, and filing are not available.",
                                               "fields": []})
            reviewed_nol = data.get("reviews", {}).get("form172")
            if reviewed_nol is not None:
                from ..individual_nol import review_record
                output["reviewed_form172"] = review_record(reviewed_nol)
                output["diagnostics"].append({"code": "FORM172_REVIEW_PARTIAL", "severity": "error",
                                               "message": "Reviewed Form 172 continuity results are recorded; Form 1040 Schedule 1 wiring, carryover posting, official printing, package assembly, and filing are not available.",
                                               "fields": []})
            reviewed_regular_tax = data.get("reviews", {}).get("regular_tax")
            if reviewed_regular_tax is not None:
                from ..individual_regular_tax import review_record
                output["reviewed_regular_tax"] = review_record(reviewed_regular_tax)
                output["diagnostics"].append({"code": "REGULAR_TAX_REVIEW_PARTIAL", "severity": "error",
                                               "message": "Reviewed regular tax and QBI results are reconciled and applied to Form 1040 lines 12e-16; special taxes, credits, official printing, package assembly, and filing remain unavailable.",
                                               "fields": []})
            reviewed_settlement = data.get("reviews", {}).get("settlement")
            if reviewed_settlement is not None:
                from ..individual_settlement import review_record
                output["reviewed_settlement"] = review_record(reviewed_settlement)
                output["diagnostics"].append({"code": "SETTLEMENT_REVIEW_PARTIAL", "severity": "error",
                                               "message": "Reviewed Form 1040 payment, balance, refund, and penalty results are reconciled and applied; official printing, package assembly, and filing are not available.",
                                               "fields": []})
            reviewed_payroll = data.get("reviews", {}).get("payroll")
            if reviewed_payroll is not None:
                from ..individual_payroll import review_record
                output["reviewed_payroll"] = review_record(reviewed_payroll)
                output["diagnostics"].append({"code": "PAYROLL_REVIEW_PARTIAL", "severity": "error",
                                               "message": "Reviewed employment-tax results route self-employment tax and Additional Medicare tax to Schedule 2 and excess Social Security withholding through Schedule 3; other withholding detail, printing, package assembly, and filing remain unavailable.",
                                               "fields": []})
            reviewed_workpaper = data.get("reviews", {}).get("workpaper")
            if reviewed_workpaper is not None:
                from ..individual_workpapers import review_record
                output["reviewed_workpaper"] = review_record(reviewed_workpaper)
                output["diagnostics"].append({"code": "WORKPAPER_REVIEW_PARTIAL", "severity": "error",
                                               "message": "Reviewed individual workpaper results are recorded; automatic filing, official printing, package assembly, and filing remain unavailable.",
                                               "fields": []})
            reviewed_wiring = data.get("reviews", {}).get("form1040_wiring")
            if reviewed_wiring is not None:
                from ..form1040_wiring import review_record
                output["reviewed_form1040_wiring"] = review_record(reviewed_wiring)
                output["diagnostics"].append({"code": "FORM1040_WIRING_REVIEW_PARTIAL", "severity": "error",
                                               "message": "Reviewed Form 1040 line wiring is recorded; official printing, package assembly, and filing are not available.",
                                               "fields": []})
            reviewed_sales_tax = data.get("reviews", {}).get("optional_sales_tax")
            if reviewed_sales_tax is not None:
                from ..optional_sales_tax import review_record
                output["reviewed_optional_sales_tax"] = review_record(reviewed_sales_tax)
                output["diagnostics"].append({"code": "OPTIONAL_SALES_TAX_REVIEW_PARTIAL", "severity": "error",
                                               "message": "Reviewed optional sales-tax worksheet results are recorded; Schedule A/Form 1040 deduction posting, official printing, package assembly, and filing are not available.",
                                               "fields": []})
            reviewed_chain = data.get("reviews", {}).get("form1040_chain")
            if reviewed_chain is not None:
                from ..form1040_chain import review_record
                output["reviewed_form1040_chain"] = review_record(reviewed_chain)
                output["diagnostics"].append({"code": "FORM1040_CHAIN_REVIEW_PARTIAL", "severity": "error",
                                               "message": "Reviewed Form 1040 line arithmetic is recorded; official printing, package assembly, and filing are not available.",
                                               "fields": []})
            reviewed_carryover = data.get("reviews", {}).get("capital_loss_carryover")
            if reviewed_carryover is not None:
                from ..capital_loss_carryover import review_record
                output["reviewed_capital_loss_carryover"] = review_record(reviewed_carryover)
                output["diagnostics"].append({"code": "CAPITAL_LOSS_CARRYOVER_REVIEW_PARTIAL", "severity": "error",
                                               "message": "Reviewed Schedule D capital-loss carryover results are recorded; Form 1040 posting, official printing, package assembly, and filing are not available.",
                                               "fields": []})
            reviewed_4835 = data.get("reviews", {}).get("form4835")
            if reviewed_4835 is not None:
                from ..farm_rental_4835 import review_record
                output["reviewed_form4835"] = review_record(reviewed_4835)
                output["diagnostics"].append({"code": "FORM4835_REVIEW_PARTIAL", "severity": "error",
                                               "message": "Reviewed Form 4835 line 32 must reconcile to Schedule E line 40 before farm-rental income flows to Form 1040; official printing, package assembly, and filing remain unavailable.",
                                               "fields": []})
            if "reviewed_form4835" in output and "reviewed_schedule_e" in output:
                from ..schedule_e import reconcile_form4835
                reconcile_form4835(output["reviewed_schedule_e"],output["reviewed_form4835"])
            reviewed_listed = data.get("reviews", {}).get("form4562_listed_property")
            if reviewed_listed is not None:
                from ..form4562_listed_property import review_record
                output["reviewed_form4562_listed_property"] = review_record(reviewed_listed)
                output["diagnostics"].append({"code": "FORM4562_LISTED_PROPERTY_REVIEW_PARTIAL", "severity": "error",
                                               "message": "Reviewed Form 4562 listed-property results are recorded; depreciation posting, official printing, package assembly, and filing are not available.",
                                               "fields": []})
            reviewed_amortization = data.get("reviews", {}).get("form4562_amortization")
            if reviewed_amortization is not None:
                from ..form4562_amortization import review_record
                output["reviewed_form4562_amortization"] = review_record(reviewed_amortization)
                output["diagnostics"].append({"code": "FORM4562_AMORTIZATION_REVIEW_PARTIAL", "severity": "error",
                                               "message": "Reviewed Form 4562 Part VI amortization lines 42-44 are calculated; category-specific election statements, transition adjustments, official printing, package assembly, and filing remain unavailable.",
                                               "fields": []})
            reviewed_bonus = data.get("reviews", {}).get("bonus_depreciation")
            if reviewed_bonus is not None:
                from ..bonus_depreciation import review_record
                output["reviewed_bonus_depreciation"] = review_record(reviewed_bonus)
                output["diagnostics"].append({"code": "BONUS_DEPRECIATION_REVIEW_PARTIAL", "severity": "error",
                                               "message": "Reviewed Form 4562 bonus-depreciation results are recorded; full asset classification, posting, official printing, package assembly, and filing are not available.",
                                               "fields": []})
            reviewed_179 = data.get("reviews", {}).get("section179")
            if reviewed_179 is not None:
                from ..section179 import review_record
                output["reviewed_section179"] = review_record(reviewed_179)
                output["diagnostics"].append({"code": "SECTION179_REVIEW_PARTIAL", "severity": "error",
                                               "message": "Reviewed Section 179 limits are recorded; asset eligibility, deduction posting, official printing, package assembly, and filing are not available.",
                                               "fields": []})
            reviewed_8990 = data.get("reviews", {}).get("form8990")
            if reviewed_8990 is not None:
                from ..business_interest_8990 import review_record
                output["reviewed_form8990"] = review_record(reviewed_8990)
                output["diagnostics"].append({"code": "FORM8990_REVIEW_PARTIAL", "severity": "error",
                                               "message": "Reviewed Form 8990 interest limitation results are recorded; pass-through detail, return posting, official printing, package assembly, and filing are not available.",
                                               "fields": []})
            schedule_record = data.get("reviews", {}).get("individual_schedules_2_3")
            has_schedule2 = isinstance(schedule_record,dict) and "schedule2" in schedule_record
            deductions_for_wiring=output.get("reviewed_individual_deductions")
            income_for_wiring=output.get("reviewed_individual_income")
            regular_for_wiring=output.get("reviewed_regular_tax")
            settlement_for_wiring=output.get("reviewed_settlement")
            reviewed_tax_workpaper=output.get("reviewed_workpaper")
            deduction_schemas={"taxora/itemized-and-standard-workpaper/1",
                "taxora/sales-itemized-and-standard-workpaper/1",
                "taxora/income-itemized-and-standard-workpaper/1",
                "taxora/income-sales-itemized-and-standard-workpaper/1"}
            tax_chain_schemas={"taxora/individual-tax-chain-workpaper/1",
                "taxora/individual-tax-and-settlement-workpaper/1"}
            if (isinstance(reviewed_tax_workpaper,dict)
                    and reviewed_tax_workpaper.get("schema") in tax_chain_schemas):
                try:
                    composed_income=reviewed_tax_workpaper["income_chain"]["income"]
                    composed_regular=reviewed_tax_workpaper["regular_tax"]
                    if income_for_wiring is not None and (
                            income_for_wiring["1040_line_candidates"]!=composed_income["1040_line_candidates"]):
                        raise ValueError("Composed and standalone income workpapers disagree.")
                    if regular_for_wiring is not None:
                        for key in ("11a","12e","13a","13b","15","16"):
                            if regular_for_wiring["1040_line_candidates"][key]!=composed_regular["1040_line_candidates"][key]:
                                raise ValueError("Composed and standalone regular-tax workpapers disagree.")
                    if income_for_wiring is None:
                        income_for_wiring=composed_income
                    if regular_for_wiring is None:
                        regular_for_wiring=composed_regular
                    if "settlement" in reviewed_tax_workpaper:
                        composed_settlement=reviewed_tax_workpaper["settlement"]
                        if (settlement_for_wiring is not None
                                and settlement_for_wiring["line_candidates"]!=composed_settlement["line_candidates"]):
                            raise ValueError("Composed and standalone settlement workpapers disagree.")
                        settlement_for_wiring=composed_settlement
                except (KeyError,TypeError,ValueError) as exc:
                    raise ValueError("Reviewed income/tax/settlement workpapers do not reconcile: "+str(exc)) from exc
            if (isinstance(reviewed_tax_workpaper,dict)
                    and reviewed_tax_workpaper.get("schema") in deduction_schemas):
                try:
                    schedule_a=reviewed_tax_workpaper["schedule_a"]
                    candidates=reviewed_tax_workpaper["return_line_candidates"]
                    schedule_a_lines=schedule_a["line_candidates"]
                    bridge={"schedule1a":{"line_candidates":{"1":schedule_a["agi"]}},
                        "return_line_candidates":candidates}
                    if deductions_for_wiring is not None:
                        from ..individual_payroll import cents
                        for key in ("1040.12e","1040.13b"):
                            if cents(deductions_for_wiring["return_line_candidates"][key])!=cents(candidates[key]):
                                raise ValueError("Combined and standalone deduction workpapers disagree.")
                        if cents(deductions_for_wiring["schedule1a"]["line_candidates"]["1"])!=cents(schedule_a["agi"]):
                            raise ValueError("Combined and standalone deduction AGI values disagree.")
                    else:
                        deductions_for_wiring=bridge
                    standalone_schedule_a=output.get("reviewed_schedule_a")
                    if (standalone_schedule_a is not None
                            and standalone_schedule_a["line_candidates"]!=schedule_a_lines):
                        raise ValueError("Combined and standalone Schedule A workpapers disagree.")
                    if income_for_wiring is None and isinstance(reviewed_tax_workpaper.get("income"),dict):
                        income_for_wiring=reviewed_tax_workpaper["income"]
                except (KeyError,TypeError,ValueError) as exc:
                    raise ValueError("Reviewed Schedule A and deduction workpapers do not reconcile: "+str(exc)) from exc
            schedule1_income_bridge=None
            schedule_se_for_wiring=output.get("reviewed_schedule_se") if income_for_wiring is not None else None
            form4797_schedule1_safe=("reviewed_form4797" in output and
                (output["reviewed_form4797"]["part1_2"]["lines"]["9"]=="0.00" or
                 ("reviewed_form8949" in output and
                  output["reviewed_form8949"].get("carry_in_lines",{}).get("11")==
                  output["reviewed_form4797"]["part1_2"]["lines"]["9"])))
            if ("reviewed_schedule_c" in output or "reviewed_schedule_e" in output
                    or "reviewed_form461" in output
                    or form4797_schedule1_safe):
                from ..form1040_schedule1_wiring import bind_schedule_c_e
                schedule1_income_bridge=bind_schedule_c_e(line_inputs,
                    output.get("reviewed_schedule_c"),output.get("reviewed_schedule_e"),income_for_wiring,
                    output.get("reviewed_form4797") if form4797_schedule1_safe else None,
                    output.get("reviewed_form8949"),output.get("reviewed_form461"),
                    output.get("reviewed_form172"),
                    data.get("reviews",{}).get("form461"),data.get("reviews",{}).get("form172"))
            if ("reviewed_form8960" in output or "reviewed_form5329" in output
                    or "reviewed_form6251" in output or "reviewed_form2441" in output
                    or "reviewed_social_security" in output or "reviewed_form8949" in output
                    or "reviewed_individual_deductions" in output or "reviewed_individual_income" in output
                    or "reviewed_payroll" in output or "reviewed_regular_tax" in output
                    or "reviewed_form8863" in output or "reviewed_settlement" in output
                    or "reviewed_schedule_b" in output
                    or (isinstance(reviewed_tax_workpaper,dict)
                        and reviewed_tax_workpaper.get("schema") in tax_chain_schemas)
                    or (isinstance(reviewed_tax_workpaper,dict)
                        and reviewed_tax_workpaper.get("schema") in deduction_schemas)
                    or schedule1_income_bridge is not None
                    or schedule_record):
                from ..form1040_niit_wiring import bind_form1040_niit
                income_for_return_wiring=income_for_wiring
                if schedule1_income_bridge is not None and income_for_wiring is not None:
                    from ..money import money
                    income_for_return_wiring=dict(income_for_wiring)
                    income_candidates=dict(income_for_wiring["1040_line_candidates"])
                    delta=money(schedule1_income_bridge["line8"])-money(income_candidates["8"])
                    income_candidates["8"]=schedule1_income_bridge["line8"]
                    for key in ("9","11a","11b"):
                        income_candidates[key]=f"{money(income_candidates[key])+delta:.2f}"
                    income_for_return_wiring["1040_line_candidates"]=income_candidates
                wiring=bind_form1040_niit(line_inputs, output.get("reviewed_form8960"), schedule_record,
                    output.get("reviewed_form5329"), output.get("reviewed_form6251"),
                    output.get("reviewed_form2441"), output.get("reviewed_social_security"),
                    output.get("reviewed_form8949"), deductions_for_wiring,
                    income_for_return_wiring, output.get("reviewed_payroll"),
                    regular_for_wiring, output.get("reviewed_form8863"),
                    settlement_for_wiring, output.get("reviewed_schedule_b"),schedule1_income_bridge,
                    schedule_se_for_wiring,output.get("reviewed_schedule_c"))
                output["lines"].update(wiring["form1040"])
                if wiring["schedules"] is not None:
                    output["reviewed_schedules"]=wiring["schedules"]
                if settlement_for_wiring is not None:
                    output["diagnostics"].append({"code":"SETTLEMENT_WIRED","severity":"info",
                        "message":"Reviewed settlement payment, refund, amount-due, and penalty lines were reconciled to the Form 1040 calculation.",
                        "fields":["25d","26","27a","28","29","30","31","32","33","34","35a","36","37","38"]})
                if (isinstance(reviewed_tax_workpaper,dict)
                        and reviewed_tax_workpaper.get("schema") in deduction_schemas):
                    output["diagnostics"].append({"code":"ITEMIZED_DEDUCTION_WIRED","severity":"info",
                        "message":"The reviewed Schedule A amount and explicit standard-or-itemized election were reconciled and applied to Form 1040 lines 12e/13b.",
                        "fields":["12e","13b","14","15"]})
                if (isinstance(reviewed_tax_workpaper,dict)
                        and reviewed_tax_workpaper.get("schema") in tax_chain_schemas):
                    output["diagnostics"].append({"code":"TAX_CHAIN_WIRED","severity":"info",
                        "message":"The digest-bound income, regular-tax and optional settlement workpapers were reconciled and applied to Form 1040.",
                        "fields":["1z","11a","12e","13a","13b","15","16","25d","33","35a","37"]})
                if "reviewed_schedule_b" in output:
                    output["diagnostics"].append({"code":"SCHEDULE_B_WIRED","severity":"info",
                        "message":"Reviewed Schedule B taxable interest and ordinary dividends were applied to Form 1040 lines 2b and 3b.",
                        "fields":["2b","3b"]})
                if schedule1_income_bridge is not None:
                    output["diagnostics"].append({"code":"SCHEDULE1_INCOME_WIRED","severity":"info",
                        "message":"Reviewed Schedule C/E totals and any reconciled Form 461 line 8p adjustment were applied to Form 1040 line 8.",
                        "fields":["8","9","11a"]})
            return output
        if form == "1120-H" and year in (2024, 2025):
            result = calculate(year, form, data.get("inputs", {}),
                               input_sources=data.get("input_sources"))
            return result.to_dict()
        if year == 2025 and form == "990-N":
            from ..form990 import form_990n_eligibility, review_record
            reviewed_990n = data.get("reviews", {}).get("form990n")
            if reviewed_990n is not None:
                result = review_record(reviewed_990n)
                return {"tax_year": year, "jurisdiction": "US", "form": form,
                        "package_version": "2025.US.990-N.0.1.0", "package_digest": None,
                        "input_digest": None, "lines": {"gross_receipts": f"{result['gross_receipts']:.2f}",
                            "threshold": f"{result['threshold']:.2f}"}, "trace": {"eligible": result["eligible"]},
                        "source_catalog": {}, "can_file": False, "required_attachments": [],
                        "diagnostics": [{"code":"CALCULATION_PARTIAL","severity":"error",
                        "message":"Reviewed Form 990-N eligibility only; e-Postcard preparation and filing are not available.","fields":[]}]}
            inputs = data.get("inputs", {})
            result = form_990n_eligibility(
                tax_year=year,
                organization_type=inputs.get("organization_type"),
                gross_receipts=inputs.get("gross_receipts"),
                terminated=inputs.get("terminated") == "yes",
            )
            return {
                "tax_year": year, "jurisdiction": "US", "form": form,
                "package_version": "2025.US.990-N.0.1.0", "package_digest": None,
                "input_digest": None,
                "lines": {key: f"{value:.2f}" for key, value in result.items()
                          if hasattr(value, "quantize")},
                "trace": {}, "source_catalog": {}, "can_file": False,
                "required_attachments": [],
                "diagnostics": [{"code": "CALCULATION_PARTIAL", "severity": "error",
                                 "message": "Reviewed Form 990-N eligibility only; e-Postcard preparation and filing are not available.",
                                 "fields": []}],
            }
        if year == 2025 and form == "709":
            from ..form709 import compute as compute_form709, review_record as review_form709
            from ..form709_entry import build_donee_entry
            reviewed_709 = data.get("reviews", {}).get("form709")
            if reviewed_709 is not None:
                result = review_form709(reviewed_709)
                lines = {"total_gifts": f"{result['total_gifts']:.2f}",
                         "taxable_gifts_after_exclusion":
                             f"{result['total_taxable_gifts_after_exclusion']:.2f}",
                         "annual_exclusion": f"{result['annual_exclusion']:.2f}",
                         "future_interest": str(result["future_interest"]).lower()}
                if "gift_tax" in result:
                    lines.update({f"part_ii_{line}": f"{amount:.2f}"
                                  for line, amount in result["gift_tax"].items()})
                if "gst" in result:
                    lines.update({f"schedule_d_part2_{line}": f"{amount:.2f}"
                                  for line, amount in result["gst"]["part2"].items()})
                    lines["schedule_d_gst_tax"] = f"{result['gst']['total_gst_tax']:.2f}"
                    lines["taxable_gifts_including_gst_tax"] = (
                        f"{result['taxable_gifts_including_gst_tax']:.2f}")
                for name in ("spouse_gifts_total", "combined_gifts_total", "split_gifts_total"):
                    if name in result:
                        lines[name] = f"{result[name]:.2f}"
                reviewed_result = json.loads(json.dumps(result, default=str))
                return {"tax_year": year, "jurisdiction": "US", "form": form,
                        "package_version": "2025.US.709.0.1.0", "package_digest": None,
                        "input_digest": None, "lines": lines,
                        "reviewed_form709": reviewed_result,
                        "trace": {}, "source_catalog": {}, "can_file": False,
                        "required_attachments": [], "diagnostics": [{"code":"CALCULATION_PARTIAL","severity":"error",
                        "message":"Reviewed Form 709 gift totals, present/future-interest annual-exclusion treatment, gift tax, gift splitting, and inter vivos direct-skip GST calculations are available; indirect-skip calculations, full Schedule A/Part III records, and official package assembly remain unavailable.","fields":[]}]}
            normalized = build_donee_entry(data.get("inputs", {}).get("donee_rows", []))
            result = compute_form709(
                tax_year=year,
                gifts={donee: f"{amount:.2f}"
                       for donee, amount in normalized["gifts"].items()},
            )
            return {
                "tax_year": year, "jurisdiction": "US", "form": form,
                "package_version": "2025.US.709.0.1.0", "package_digest": None,
                "input_digest": None,
                "lines": {key: f"{value:.2f}" for key, value in result.items()
                          if hasattr(value, "quantize")},
                "trace": {}, "source_catalog": {}, "can_file": False,
                "required_attachments": [],
                "diagnostics": [{"code": "CALCULATION_PARTIAL", "severity": "error",
                                 "message": "Reviewed Form 709 present-interest gifts and annual exclusion only; gift tax, GST, and official package assembly are not available.",
                                 "fields": []}],
            }
        if year == 2025 and form == "706":
            from ..form706 import compute as compute_form706, review_record as review_form706
            reviewed_706 = data.get("reviews", {}).get("form706")
            if reviewed_706 is not None:
                result = review_form706(reviewed_706)
                estate_tax = result.get("estate_tax", {})
                portability = result.get("portability", {})
                portability_lines = portability.get("section_c", {})
                prior_dsue = result.get("prior_dsue", {})
                prior_section_d = prior_dsue.get("section_d", {})
                line7_workpaper = result.get("line7_workpaper")
                line7_output = None
                if line7_workpaper is not None:
                    line7_output = {
                        "part_a": [
                            {key: (f"{value:.2f}" if hasattr(value, "quantize") else value)
                             for key, value in row.items()}
                            for row in line7_workpaper["part_a"]
                        ],
                        "line7": f"{line7_workpaper['line7']:.2f}",
                        "cumulative_taxable_gifts_taxed":
                            f"{line7_workpaper['cumulative_taxable_gifts_taxed']:.2f}",
                        "pre1977_specific_exemption":
                            f"{line7_workpaper['pre1977_specific_exemption']:.2f}",
                        "pre1977_taxable_gifts":
                            f"{line7_workpaper['pre1977_taxable_gifts']:.2f}",
                        "special_gift_tax_adjustments_confirmed_zero":
                            line7_workpaper["special_gift_tax_adjustments_confirmed_zero"],
                    }
                prior_dsue_output = None
                prior_dsue_lines = {}
                if prior_section_d:
                    def format_dsue_row(row):
                        return {column: (f"{amount:.2f}" if column in ("D", "E", "G")
                                         else amount)
                                for column, amount in row.items()}
                    prior_dsue_output = {
                        "section_d": {
                            "1": format_dsue_row(prior_section_d["1"]),
                            "2": [format_dsue_row(row) for row in prior_section_d["2"]],
                            "3": f"{prior_section_d['3']:.2f}",
                            "4": f"{prior_section_d['4']:.2f}",
                        },
                    }
                    prior_dsue_lines = {
                        "part_vi_d_3": f"{prior_section_d['3']:.2f}",
                        "part_vi_d_4": f"{prior_section_d['4']:.2f}",
                    }
                return {"tax_year": year, "jurisdiction": "US", "form": form,
                        "package_version": "2025.US.706.0.1.0", "package_digest": None,
                        "input_digest": None, "lines": {"gross_estate_total": f"{result['gross_estate_total']:.2f}",
                            "deductions_total": f"{result['deductions_total']:.2f}",
                            "taxable_estate": f"{result['taxable_estate']:.2f}",
                            "taxable_base_before_credits": f"{result['taxable_base_before_credits']:.2f}",
                            **{f"part_ii_{line}": f"{amount:.2f}" for line, amount in estate_tax.items()},
                            **{f"part_vi_{line}": f"{amount:.2f}" for line, amount in portability_lines.items()},
                            **({"part_vi_dsue_amount": f"{portability['dsue_amount']:.2f}"}
                               if portability else {}),
                            **prior_dsue_lines},
                        **({"reviewed_form706_prior_dsue": prior_dsue_output}
                           if prior_dsue_output is not None else {}),
                        **({"reviewed_form706_line7": line7_output}
                           if line7_output is not None else {}),
                        "trace": {}, "source_catalog": {}, "can_file": False,
                        "required_attachments": [], "diagnostics": [{"code":"CALCULATION_PARTIAL","severity":"error",
                        "message":"Reviewed Form 706 Part II, the supported Line 7 gift history, and, when elected, Part VI Sections C-D are calculated from reviewed inputs; GST tax, advanced gift-history adjustments, prior-spouse source-document validation, and official package assembly remain unavailable.","fields":[]}]}
            inputs = data.get("inputs", {})
            gross_categories = ("real_estate", "stocks_and_bonds", "cash", "insurance",
                                "joint_property", "business_interests", "transfers",
                                "annuities", "trusts", "other_property")
            deduction_categories = ("debts", "mortgages", "funeral_expenses",
                                    "administration_expenses", "charitable_deduction",
                                    "marital_deduction", "other_deductions")
            gross_estate = {key.removeprefix("gross_estate_"): value
                            for key, value in inputs.items()
                            if key.startswith("gross_estate_")
                            and key.removeprefix("gross_estate_") in gross_categories}
            deductions = {key.removeprefix("deductions_"): value
                          for key, value in inputs.items()
                          if key.startswith("deductions_")
                          and key.removeprefix("deductions_") in deduction_categories}
            result = compute_form706(
                tax_year=year,
                gross_estate=gross_estate,
                deductions=deductions,
                adjusted_taxable_gifts=inputs.get("adjusted_taxable_gifts"),
            )
            return {
                "tax_year": year, "jurisdiction": "US", "form": form,
                "package_version": "2025.US.706.0.1.0", "package_digest": None,
                "input_digest": None,
                "lines": {key: f"{value:.2f}" for key, value in result.items()
                          if hasattr(value, "quantize")},
                "trace": {}, "source_catalog": {}, "can_file": False,
                "required_attachments": [],
                "diagnostics": [{"code": "CALCULATION_PARTIAL", "severity": "error",
                                 "message": "Reviewed Form 706 gross-estate and taxable-estate arithmetic only; provide the complete reviewed Part II tax record to calculate liability. Official package assembly remains unavailable.",
                                 "fields": []}],
            }
        if year == 2025 and form == "990-EZ":
            from ..form990ez import compute as compute_form990ez, review_record as review_form990ez
            reviewed_990ez = data.get("reviews", {}).get("form990ez")
            if reviewed_990ez is not None:
                result = review_form990ez(reviewed_990ez)
                lines={"total_revenue":f"{result['total_revenue']:.2f}","total_expenses":f"{result['total_expenses']:.2f}",
                       "ending_net_assets":f"{result['ending_net_assets']:.2f}"}
                return {"tax_year":year,"jurisdiction":"US","form":form,"package_version":"2025.US.990-EZ.0.1.0",
                        "package_digest":None,"input_digest":None,"lines":lines,"trace":{},"source_catalog":{},
                        "can_file":False,"required_attachments":[],"diagnostics":[{"code":"CALCULATION_PARTIAL","severity":"error",
                        "message":"Reviewed Form 990-EZ Parts I-II arithmetic only; official package assembly and remaining filing checks are not available.","fields":[]}]}
            inputs = data.get("inputs", {})
            result = compute_form990ez(
                tax_year=year,
                revenue={key: inputs.get(key) for key in
                         ("contributions", "program_service", "membership", "investment", "other_revenue")},
                expenses={key: inputs.get(key) for key in
                          ("grants", "salaries", "professional_fees", "occupancy", "other_expenses")},
                beginning_net_assets=inputs.get("beginning_net_assets"),
                other_changes=inputs.get("other_changes"),
                balance_sheet={key: inputs.get(key) for key in
                               ("cash", "land_buildings_equipment", "other_assets", "liabilities", "net_assets")},
            )
            lines = {key: f"{value:.2f}" for key, value in result.items()
                     if hasattr(value, "quantize")}
            return {
                "tax_year": year, "jurisdiction": "US", "form": form,
                "package_version": "2025.US.990-EZ.0.1.0", "package_digest": None,
                "input_digest": None, "lines": lines, "trace": {},
                "source_catalog": {}, "can_file": False, "required_attachments": [],
                "diagnostics": [{"code": "CALCULATION_PARTIAL", "severity": "error",
                                 "message": "Reviewed Form 990-EZ Parts I-II arithmetic only; official package assembly and remaining filing checks are not available.",
                                 "fields": []}],
            }
        if year == 2025 and form == "1040-NR":
            from ..form1040nr_chain import ECI_FIELDS, compute_income, review_record
            reviewed_nr = data.get("reviews", {}).get("form1040nr")
            if reviewed_nr is not None:
                result = review_record(reviewed_nr)
                lines = {key: f"{value:.2f}" for key, value in result.items()
                         if hasattr(value, "quantize") and not key.endswith("_total") and not key.endswith("_eci")}
                return {"tax_year": year, "jurisdiction": "US", "form": form,
                        "package_version": "2025.US.1040-NR.0.1.0", "package_digest": None,
                        "input_digest": None, "lines": lines, "trace": {}, "source_catalog": {},
                        "can_file": False, "required_attachments": [],
                        "diagnostics": [{"code": "CALCULATION_PARTIAL", "severity": "error",
                                         "message": "Reviewed Form 1040-NR income and ECI split only; withholding, tax, credits, and official package assembly are not available.", "fields": []}]}
            inputs = dict(data.get("inputs", {}))
            eci_split = {name: inputs.pop(f"{name}_eci", None) for name in ECI_FIELDS}
            for derived in ("line_9", "line_11a", "line_11b"):
                inputs.pop(derived, None)
            result = compute_income(eci_split=eci_split, **inputs)
            lines = {key: f"{value:.2f}" for key, value in result.items()
                     if hasattr(value, "quantize") and not key.endswith("_total")
                     and not key.endswith("_eci")}
            return {
                "tax_year": year, "jurisdiction": "US", "form": form,
                "package_version": "2025.US.1040-NR.0.1.0", "package_digest": None,
                "input_digest": None, "lines": lines, "trace": {},
                "source_catalog": {}, "can_file": False, "required_attachments": [],
                "diagnostics": [{"code": "CALCULATION_PARTIAL", "severity": "error",
                                 "message": "Reviewed Form 1040-NR income and ECI split only; withholding, tax, credits, and official package assembly are not available.",
                                 "fields": []}],
            }
        if year == 2025 and form == "1041":
            from ..form1041_chain import SCHEDULE_B_FIELDS, compute_page1, review_record
            reviewed_1041 = data.get("reviews", {}).get("form1041")
            if reviewed_1041 is not None:
                result = review_record(reviewed_1041)
                return {"tax_year": year, "jurisdiction": "US", "form": form,
                        "package_version": "2025.US.1041.0.1.0", "package_digest": None,
                        "input_digest": None, "lines": {k: f"{v:.2f}" for k,v in result.items()
                            if hasattr(v, "quantize")}, "trace": {}, "source_catalog": {},
                        "can_file": False, "required_attachments": [],
                        "diagnostics": [{"code": "CALCULATION_PARTIAL", "severity": "error",
                                         "message": "Reviewed Form 1041 page-one calculation only; beneficiary allocation and official package assembly are not available.", "fields": []}]}
            inputs = dict(data.get("inputs", {}))
            distribution_mode = inputs.pop("distribution_mode", None)
            schedule_d_status = inputs.pop("schedule_d_status", None)
            schedule_d_not_required = (True if schedule_d_status == "not_required" else
                                       False if schedule_d_status == "required" else None)
            investment_interest_deduction = inputs.pop("investment_interest_deduction", None)
            schedule_b = None
            if distribution_mode == "schedule_b_required":
                schedule_b = {name: inputs.pop(f"schedule_b_{name}", None)
                              for name in SCHEDULE_B_FIELDS}
            result = compute_page1(entity_type=inputs.pop("entity_type", None),
                                   no_distributions=distribution_mode == "no_distributions",
                                   schedule_b=schedule_b,
                                   schedule_d_not_required=schedule_d_not_required,
                                   investment_interest_deduction=investment_interest_deduction,
                                   **inputs)
            lines = {key: f"{value:.2f}" for key, value in result.items()
                     if hasattr(value, "quantize")}
            return {
                "tax_year": year, "jurisdiction": "US", "form": form,
                "package_version": "2025.US.1041.0.1.0", "package_digest": None,
                "input_digest": None, "lines": lines, "trace": {},
                "source_catalog": {}, "can_file": False, "required_attachments": [],
                "diagnostics": [{"code": "CALCULATION_PARTIAL", "severity": "error",
                                 "message": "Reviewed Form 1041 page-1 calculation only; beneficiary allocation and official package assembly are not available.",
                                 "fields": []}],
            }
        if year == 2025 and form == "1065":
            from ..form1065_chain import compute as compute_form1065, review_record as review_form1065
            from ..form1065_schedules import review_schedule_record
            reviews = data.get("reviews", {})
            reviewed_1065 = reviews.get("form1065")
            if reviewed_1065 is not None:
                result = review_form1065(reviewed_1065)
                return {"tax_year":year,"jurisdiction":"US","form":form,
                        "package_version":"2025.US.1065.0.1.0","package_digest":None,
                        "input_digest":None,"lines":{key:f"{value:.2f}" for key,value in result.items()},
                        "trace":{},"source_catalog":{},"can_file":False,"required_attachments":[],
                        "diagnostics":[{"code":"CALCULATION_PARTIAL","severity":"error",
                        "message":"Reviewed Form 1065 page-1 arithmetic only; partner allocations, schedules, and official package assembly are not available.","fields":[]}]}
            result = compute_form1065(**data.get("inputs", {}))
            output = {
                "tax_year": year, "jurisdiction": "US", "form": form,
                "package_version": "2025.US.1065.0.1.0", "package_digest": None,
                "input_digest": None,
                "lines": {key: f"{value:.2f}" for key, value in result.items()},
                "trace": {}, "source_catalog": {}, "can_file": False,
                "required_attachments": [],
                "diagnostics": [{"code": "CALCULATION_PARTIAL", "severity": "error",
                                 "message": "Reviewed Form 1065 page-1 calculation only; partner allocations, schedules, and official package assembly are not available.",
                                 "fields": []}],
            }
            if "form1065_schedules" in reviews:
                output["reviewed_schedules"] = review_schedule_record(reviews["form1065_schedules"])
                output["diagnostics"].append({
                    "code": "SCHEDULE_REVIEW_PARTIAL", "severity": "error",
                    "message": "Reviewed Form 1065 schedules are attached to the worksheet; official schedule package assembly and filing are not available.",
                    "fields": [],
                })
            return output
        if year == 2025 and form == "1120-S":
            from ..form1120s_chain import compute as compute_form1120s, review_record as review_form1120s
            from ..form1120s_schedules import review_schedule_record
            reviews = data.get("reviews", {})
            reviewed_1120s = reviews.get("form1120s")
            if reviewed_1120s is not None:
                result = review_form1120s(reviewed_1120s)
                return {"tax_year":year,"jurisdiction":"US","form":form,
                        "package_version":"2025.US.1120-S.0.1.0","package_digest":None,
                        "input_digest":None,"lines":{key:f"{value:.2f}" for key,value in result.items()},
                        "trace":{},"source_catalog":{},"can_file":False,"required_attachments":[],
                        "diagnostics":[{"code":"CALCULATION_PARTIAL","severity":"error",
                        "message":"Reviewed Form 1120-S page-one arithmetic only; schedules and official package assembly are not available.","fields":[]}]}
            result = compute_form1120s(**data.get("inputs", {}))
            output = {
                "tax_year": year, "jurisdiction": "US", "form": form,
                "package_version": "2025.US.1120-S.0.1.0", "package_digest": None,
                "input_digest": None,
                "lines": {key: f"{value:.2f}" for key, value in result.items()},
                "trace": {}, "source_catalog": {}, "can_file": False,
                "required_attachments": [],
                "diagnostics": [{"code": "CALCULATION_PARTIAL", "severity": "error",
                                 "message": "Reviewed Form 1120-S page-1 calculation only; schedules and official package assembly are not available.",
                                 "fields": []}],
            }
            if "form1120s_schedules" in reviews:
                output["reviewed_schedules"] = review_schedule_record(reviews["form1120s_schedules"])
                output["diagnostics"].append({
                    "code": "SCHEDULE_REVIEW_PARTIAL", "severity": "error",
                    "message": "Reviewed Form 1120-S schedules are attached to the worksheet; official schedule package assembly and filing are not available.",
                    "fields": [],
                })
            return output
        if year == 2025 and form == "1120":
            from ..form1120_chain import compute as compute_form1120, review_record as review_form1120
            from ..form1120_schedules_review import review_schedule_record
            reviews = data.get("reviews", {})
            reviewed_1120 = reviews.get("form1120")
            if reviewed_1120 is not None:
                result = review_form1120(reviewed_1120)
                return {"tax_year":year,"jurisdiction":"US","form":form,
                        "package_version":"2025.US.1120.0.1.0","package_digest":None,
                        "input_digest":None,"lines":{key:f"{value:.2f}" for key,value in result.items()},
                        "trace":{},"source_catalog":{},"can_file":False,"required_attachments":[],
                        "diagnostics":[{"code":"CALCULATION_PARTIAL","severity":"error",
                        "message":"Reviewed Form 1120 page-one and Schedule J arithmetic only; official package assembly is not available.","fields":[]}]}
            result = compute_form1120(**data.get("inputs", {}))
            lines = {key: f"{value:.2f}" for key, value in result.items()}
            output = {
                "tax_year": year, "jurisdiction": "US", "form": form,
                "package_version": "2025.US.1120.0.1.0", "package_digest": None,
                "input_digest": None, "lines": lines, "trace": {},
                "source_catalog": {}, "can_file": False,
                "required_attachments": [],
                "diagnostics": [{"code": "CALCULATION_PARTIAL", "severity": "error",
                                 "message": "Reviewed Form 1120 page-1 and Schedule J calculation only; official package assembly is not available.",
                                 "fields": []}],
            }
            if "form1120_schedules" in reviews:
                output["reviewed_schedules"] = review_schedule_record(reviews["form1120_schedules"])
                output["diagnostics"].append({
                    "code": "SCHEDULE_REVIEW_PARTIAL", "severity": "error",
                    "message": "Reviewed Form 1120 schedules are attached to the worksheet; official package assembly and filing are not available.",
                    "fields": [],
                })
            return output
        return calculate(year, form, data.get("inputs", {}),
                         input_sources=data.get("input_sources")).to_dict()
    except (ValueError, TypeError) as exc:
        return {
            "tax_year": year, "jurisdiction": "US", "form": form,
            "package_version": None, "package_digest": None, "input_digest": None,
            "lines": {}, "trace": {}, "source_catalog": {}, "can_file": False,
            "required_attachments": [],
            "diagnostics": [{"code": "CALCULATION_UNAVAILABLE", "severity": "error",
                             "message": str(exc), "fields": []}],
        }


def _number_key(value):
    if type(value) is not str or not value.strip():
        raise ValueError("Enter a permanent client number.")
    return value.strip().casefold()


def _client_filename(number):
    digest = hashlib.sha256(_number_key(number).encode("utf-8")).hexdigest()[:24]
    return "client-" + digest + ".taxora"


class StorageWorker(threading.Thread):
    """One thread owns every connection used for this window."""

    def __init__(self, workspace, *, store_opener=ClientStore,
                 store_creator=ClientStore.create):
        super().__init__(name="Taxora storage", daemon=True)
        self.workspace = Path(workspace)
        if not callable(store_opener) or not callable(store_creator):
            raise TypeError("storage opener and creator must be callable")
        self.store_opener = store_opener
        self.store_creator = store_creator
        self.jobs = queue.Queue()
        self.results = queue.Queue()
        self._current_path = None
        self._current_store = None

    def _store(self, path):
        path = Path(path).absolute()
        if path != self._current_path:
            if self._current_store is not None:
                self._current_store.close()
            self._current_path = None
            self._current_store = self.store_opener(path)
            self._current_path = path
        return self._current_store

    def run(self):
        while True:
            request, operation, payload = self.jobs.get()
            if operation == "close":
                try:
                    if self._current_store is not None:
                        self._current_store.close()
                    self.results.put((request, True, None))
                except Exception as exc:
                    self.results.put((request, False, exc))
                return
            try:
                result = getattr(self, "_op_" + operation)(**payload)
            except Exception as exc:
                self.results.put((request, False, exc))
            else:
                self.results.put((request, True, result))

    @staticmethod
    def _summary(path, store):
        return {"path": str(Path(path).absolute()), "client": store.client,
                "years": store.list_years()}

    def _op_scan(self, demo=False):
        self.workspace.mkdir(parents=True, exist_ok=True)
        if demo:
            self._ensure_demo()
        clients, issues = [], []
        for path in sorted(self.workspace.glob("*.taxora"), key=lambda item: item.name.casefold()):
            try:
                if path.absolute() == self._current_path:
                    clients.append(self._summary(path, self._current_store))
                else:
                    with self.store_opener(path) as store:
                        clients.append(self._summary(path, store))
            except Exception as exc:
                issues.append({"path": str(path), "message": str(exc)})
        return {"clients": clients, "issues": issues}

    def _ensure_demo(self):
        path = self.workspace / "synthetic-demonstration.taxora"
        if path.exists():
            return
        inputs = {spec.name: "0.00" for spec in package_1120h(2024).inputs
                  if spec.kind == "money"}
        inputs.update(association_type="residential", interest="1000.10",
                      repairs="90.25", estimated_payments="200.00")
        with self.store_creator(path, client_number="SYN-DEMO-001", client_code="DEMO",
                                display_name="Meadow Court HOA (synthetic)",
                                entity_type="Homeowners association") as store:
            data = {
                "form": "1120-H",
                "identity": {"legal_name": "Meadow Court HOA (synthetic)",
                             "address": {"line1": "100 Example Lane", "city": "Example",
                                         "state": "CA", "postal_code": "00000"}},
                "inputs": inputs,
                "input_sources": {"interest": "synthetic:interest-workpaper:line1",
                                  "repairs": "synthetic:repairs-workpaper:line2",
                                  "estimated_payments": "synthetic:payment-record:line1"},
                "_fixture": "Taxora synthetic demonstration v1",
            }
            data["_calculation"] = _calculation_record(2024, "1120-H", data)
            store.save_draft(2024, data, expected_revision=0)

    def _op_read(self, path, year=None):
        store = self._store(path)
        result = self._summary(path, store)
        if year is None and result["years"]:
            year = result["years"][-1]
        result["tax_year"] = year
        result["snapshot"] = store.get_draft(year) if year is not None else None
        return result

    def _op_save(self, ticket):
        store = self._store(ticket.context.client_path)
        data = deepcopy(ticket.data)
        data["_calculation"] = _calculation_record(ticket.context.tax_year,
                                                   ticket.context.form, data)
        return store.save_draft(ticket.context.tax_year, data,
                                expected_revision=ticket.expected_revision)

    def _op_new_client(self, values):
        number = values["client_number"].strip()
        number_key = _number_key(number)
        self.workspace.mkdir(parents=True, exist_ok=True)
        for path in self.workspace.glob("*.taxora"):
            try:
                if path.absolute() == self._current_path:
                    existing = self._current_store.client
                else:
                    with self.store_opener(path) as store:
                        existing = store.client
            except Exception as exc:
                raise ValueError("Client numbers could not be checked because "
                                 + path.name + " could not be opened: " + str(exc)) from exc
            if _number_key(existing["client_number"]) == number_key:
                raise ValueError("Client number " + number + " already exists in this workspace.")
        path = self.workspace / _client_filename(number)
        with self.store_creator(path, client_number=number,
                                client_code=values["client_code"].strip(),
                                display_name=values["display_name"].strip(),
                                entity_type=values["entity_type"].strip()) as store:
            return self._summary(path, store)

    def _op_update_client(self, path, changes):
        store = self._store(path)
        store.update_client(**changes)
        return self._summary(path, store)

    def _op_new_year(self, path, year, form):
        store = self._store(path)
        if store.get_draft(year) is not None:
            raise ValueError("This tax year already exists. Select it in the client tree.")
        store.save_draft(year, {"form": form, "inputs": {}, "input_sources": {}},
                         expected_revision=0)
        return self._op_read(path, year)

    def _op_transfer(self, path, source_year, target_year, expected_revision):
        return self._store(path).transfer_identity(
            source_year, target_year, expected_revision=expected_revision)

    def _op_confirm_transfer(self, path, year, index, expected_revision):
        store = self._store(path)
        current = store.get_draft(year)
        if current is None:
            raise ValueError("The selected year no longer has a saved draft.")
        if current["revision"] != expected_revision:
            raise VersionConflict(year, expected_revision, current["revision"])
        data = current["data"]
        history = data.get("_transfer_history", [])
        if (type(history) is not list or type(index) is not int or index < 0
                or index >= len(history) or type(history[index]) is not dict
                or history[index].get("requires_confirmation") is not True):
            raise ValueError("This transfer is not awaiting identification review.")
        history[index]["requires_confirmation"] = False
        history[index]["reviewed_at"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        return store.save_draft(year, data, expected_revision=expected_revision)

    def _op_backup(self, path, destination):
        return self._store(path).backup(destination)

    def _op_history(self, path, year):
        return self._store(path).history(year)


class CalculationWorker(threading.Thread):
    """Coalesce pending calculations independently of slow filesystem work."""

    def __init__(self):
        super().__init__(name="Taxora calculation", daemon=True)
        self.jobs = queue.Queue()
        self.results = queue.Queue()

    def submit(self, token, context, data):
        while True:
            try:
                self.jobs.get_nowait()
            except queue.Empty:
                break
        self.jobs.put((token, context, data))

    def close(self):
        self.jobs.put(None)

    def run(self):
        while True:
            item = self.jobs.get()
            if item is None:
                return
            token, context, data = item
            try:
                result = _calculation_record(context.tax_year, context.form, data)
                self.results.put((token, True, result))
            except Exception as exc:
                self.results.put((token, False, exc))


class TaxoraApp:
    def __init__(self, root, workspace, *, demo=False,
                 store_opener=ClientStore, store_creator=ClientStore.create):
        self.root = root
        self.workspace = Path(workspace)
        self.session = ReturnSession()
        self.current_path = None
        self.current_client = None
        self.clients = {}
        self.scan_issues = []
        self.field_widgets = {}
        self.field_vars = {}
        self.field_source_labels = {}
        self._field_rows = {}
        self._field_specs = {}
        self._pane_layout_scheduled = False
        self._outer_pane_initialized = False
        self._inner_pane_initialized = False
        self._node_context = {}
        self._job_callbacks = {}
        self._job_sequence = 0
        self._loading_fields = False
        self._selection_guard = False
        self._busy_context = False
        self._pending_action = None
        self._closing = False
        self._result = {}
        self._rendered_token = None
        self._detail_selection = None
        self._line_fields = {}
        self._review_records = {}
        self._detail_fields = []
        self._detail_urls = []
        self.theme_name = tk.StringVar(root, value="Light")
        self.accent_name = tk.StringVar(root, value="Green")
        self.status = tk.StringVar(root, value="Opening workspace...")
        self.revision_text = tk.StringVar(root, value="")
        self.client_title = tk.StringVar(root, value="Select a client")
        self.client_subtitle = tk.StringVar(root, value="Open a client file or create a synthetic client.")
        self.coverage_text = tk.StringVar(root, value="1120-H: reviewed 2024/2025 calculation; filing is blocked")
        self.review_summary = tk.StringVar(root, value="")
        self.search_text = tk.StringVar(root, value="")
        self.client_sort_text = tk.StringVar(root, value="Client number")
        self.client_sort_descending = False
        self.root.title("Taxora | Tax preparation")
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        window_width = min(1280, max(1000, screen_width - 40))
        window_height = min(820, max(680, screen_height - 100))
        self.root.minsize(1000, 680)
        self.root.geometry(f"{window_width}x{window_height}")
        self.palette = apply_theme(root)
        self._build()
        self.set_theme()
        self.storage = StorageWorker(self.workspace, store_opener=store_opener,
                                     store_creator=store_creator)
        self.calculator = CalculationWorker()
        self.storage.start()
        self.calculator.start()
        self.root.protocol("WM_DELETE_WINDOW", self.request_close)
        self.root.bind("<Control-n>", lambda event: self.new_client() or "break")
        self.root.bind("<Control-o>", lambda event: self.open_client() or "break")
        self.root.bind("<Control-s>", lambda event: self.save() or "break")
        self.root.bind("<Control-p>", lambda event: self.print_current() or "break")
        self.root.bind("<Control-Shift-P>", lambda event: self.preview_current() or "break")
        self.root.bind("<Control-Shift-W>", lambda event: self._open_workpaper_viewer() or "break")
        self.root.bind("<Control-f>", lambda event: self._focus_client_search() or "break")
        self.root.bind("<Escape>", lambda event: self._clear_client_search() or "break")
        self.root.bind("<Control-Alt-Key-n>", lambda event: self._set_client_sort("Client number") or "break")
        self.root.bind("<Control-Alt-Key-d>", lambda event: self._set_client_sort("Name") or "break")
        self.root.bind("<Control-Alt-Key-c>", lambda event: self._set_client_sort("Code") or "break")
        self.root.bind("<Control-Alt-Key-r>", lambda event: self._reverse_client_sort() or "break")
        self.root.bind("<F6>", self._next_panel)
        self.root.after(65, self._poll)
        self._job("scan", {"demo": demo}, self._scanned)

    def _open_workpaper_viewer(self):
        from ..workpaper_viewer import WorkpaperViewer
        existing = getattr(self, "_workpaper_viewer", None)
        if existing is not None and existing.raise_window():
            return
        self._workpaper_viewer = WorkpaperViewer(self.root)

    def _open_hoa_screen(self):
        """Open the reviewed Form 1120-H income-classification screen."""
        context = self.session.context
        if context is None or context.form != "1120-H":
            self._show_detail("HOA review unavailable", "Open a Form 1120-H return first.")
            return
        from .hoa_screen import HoaScreen
        existing = getattr(self, "_hoa_screen_window", None)
        if existing is not None and existing.winfo_exists():
            existing.deiconify()
            existing.lift()
            return
        window = tk.Toplevel(self.root)
        window.title(f"Form 1120-H review — {context.tax_year}")
        window.geometry("920x720")
        window.minsize(760, 560)
        def save_review(record):
            try:
                if self.session.edit_review("hoa_income_classification", record):
                    self._set_status("HOA review changed; saving...")
                    token = self.session.calculation_token
                    self.root.after(650, lambda: self._save_if_current(token))
            except ValueError as exc:
                self._show_detail("HOA review unavailable", str(exc))

        def apply_inputs(mapped):
            try:
                changed = False
                for field, value in mapped.items():
                    changed = self.session.edit_input(field, value) or changed
                if changed:
                    self._set_status("Mapped HOA inputs changed; saving...")
                    token = self.session.calculation_token
                    self.root.after(650, lambda: self._save_if_current(token))
            except ValueError as exc:
                self._show_detail("HOA inputs unavailable", str(exc))

        HoaScreen(window, mode=self.theme_name.get(), accent=self.accent_name.get(),
                  on_save=save_review, on_apply=apply_inputs,
                  initial_record=self.session.data.get("reviews", {}).get(
                      "hoa_income_classification")).pack(
            fill="both", expand=True)
        self._hoa_screen_window = window

    def preview_current(self):
        """Show the current worksheet as a validated draft text preview."""
        try:
            model = self._current_preview_model()
            pages = render_preview(model)
        except (ValueError, TypeError) as exc:
            self._show_detail("Preview unavailable", str(exc))
            return
        self._text_dialog("Draft preview (not an official IRS PDF)", "\n\f\n".join(pages))

    def _current_preview_model(self):
        context = self.session.context
        if context is None:
            raise ValueError("Open a return before previewing.")
        if not _preview_is_current(self._rendered_token, self.session.calculation_token):
            raise ValueError("The worksheet changed; wait for recalculation before previewing.")
        return _preview_model(self._result, context.form)

    def print_current(self):
        """Write the current validated worksheet preview to workspace scratch."""
        try:
            model = self._current_preview_model()
            target = print_model(model, scratch_dir=self.workspace / "scratch" / "print")
        except (ValueError, TypeError, OSError) as exc:
            self._show_detail("Print unavailable", str(exc))
            return
        self._show_detail("Draft print created", f"Preview written to:\n{target}")

    def assemble_draft_package(self):
        """Assemble and display the non-fileable draft package envelope."""
        context = self.session.context
        try:
            if context is None:
                raise ValueError("Open a return before assembling a draft package.")
            if not _preview_is_current(self._rendered_token, self.session.calculation_token):
                raise ValueError("The worksheet changed; wait for recalculation before assembling.")
            package = assemble_package(form=context.form, tax_year=context.tax_year,
                                       model=_draft_package_model(self._result), fileable=False)
        except (ValueError, TypeError) as exc:
            self._show_detail("Package unavailable", str(exc))
            return
        try:
            path = _write_draft_package(package, self.workspace / "scratch" / "packages",
                                        context.form, context.tax_year)
        except (ValueError, OSError) as exc:
            self._show_detail("Package export unavailable", str(exc))
            return
        self._show_detail("Draft package assembled",
                          f"Non-fileable package written to:\n{path}")

    def _build(self):
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(2, weight=1)
        self.toolbar = ttk.Frame(self.root, padding=(12, 8))
        self.toolbar.grid(row=0, column=0, sticky="ew")
        self.toolbar.columnconfigure(4, weight=1)
        ttk.Label(self.toolbar, text="Taxora", style="Heading.TLabel").grid(
            row=0, column=0, padx=(0, 18))
        ttk.Button(self.toolbar, text="New client", command=self.new_client,
                   style="Primary.TButton").grid(row=0, column=1, padx=(0, 6))
        ttk.Button(self.toolbar, text="Open", command=self.open_client).grid(
            row=0, column=2, padx=(0, 6))
        self.save_button = ttk.Button(self.toolbar, text="Save", command=self.save)
        self.save_button.grid(row=0, column=3)
        self.save_button.state(["disabled"])
        ttk.Button(self.toolbar, text="Workpapers", command=self._open_workpaper_viewer).grid(
            row=0, column=4, sticky="w", padx=(10, 0))
        ttk.Button(self.toolbar, text="Preview", command=self.preview_current).grid(
            row=0, column=5, sticky="w", padx=(8, 0))
        ttk.Button(self.toolbar, text="Print", command=self.print_current).grid(
            row=0, column=6, sticky="w", padx=(6, 0))
        ttk.Button(self.toolbar, text="Draft package", command=self.assemble_draft_package).grid(
            row=0, column=7, sticky="w", padx=(6, 0))
        ttk.Label(self.toolbar, text="Theme", style="Muted.TLabel").grid(
            row=0, column=8, padx=(8, 5))
        theme = ttk.Combobox(self.toolbar, textvariable=self.theme_name, width=7,
                             values=("Light", "Dark"), state="readonly")
        theme.grid(row=0, column=9)
        theme.bind("<<ComboboxSelected>>", lambda event: self.set_theme())
        ttk.Label(self.toolbar, text="Accent", style="Muted.TLabel").grid(
            row=0, column=10, padx=(12, 5))
        accent = ttk.Combobox(self.toolbar, textvariable=self.accent_name, width=7,
                              values=("Green", "Blue"), state="readonly")
        accent.grid(row=0, column=11)
        accent.bind("<<ComboboxSelected>>", lambda event: self.set_theme())
        ttk.Separator(self.root).grid(row=1, column=0, sticky="ew")
        self.workspace_panes = ttk.Panedwindow(self.root, orient="horizontal")
        self.workspace_panes.grid(row=2, column=0, sticky="nsew", padx=12, pady=(10, 0))
        self.navigation = ttk.Frame(self.workspace_panes, width=228)
        self.navigation.columnconfigure(0, weight=1)
        self.navigation.rowconfigure(3, weight=1)
        self.workspace_panes.add(self.navigation, weight=0)
        nav_heading = ttk.Frame(self.navigation)
        nav_heading.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 8))
        nav_heading.columnconfigure(0, weight=1)
        ttk.Label(nav_heading, text="Clients & tax years", style="Heading.TLabel").grid(
            row=0, column=0, sticky="w")
        ttk.Button(nav_heading, text="Refresh", command=self.refresh_clients).grid(
            row=0, column=1, padx=(4, 0))
        sort_choice = ttk.Combobox(nav_heading, textvariable=self.client_sort_text,
                                   values=tuple(_CLIENT_SORT_COLUMNS), width=13,
                                   state="readonly")
        sort_choice.grid(row=1, column=0, sticky="ew", padx=(0, 4))
        sort_choice.bind("<<ComboboxSelected>>", lambda _event: self._render_clients())
        ttk.Button(nav_heading, text="Reverse", command=self._reverse_client_sort).grid(
            row=1, column=1, sticky="ew")
        self.search_entry = ttk.Entry(self.navigation, textvariable=self.search_text)
        self.search_entry.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 8))
        self.search_text.trace_add("write", lambda *_: self._render_clients())
        self.client_tree = ttk.Treeview(self.navigation, show="tree", selectmode="browse")
        self.client_tree.grid(row=2, column=0, sticky="nsew")
        self.client_tree.column("#0", minwidth=150, width=220)
        nav_scroll = ttk.Scrollbar(self.navigation, orient="vertical",
                                   command=self.client_tree.yview)
        nav_scroll.grid(row=2, column=1, sticky="ns")
        self.client_tree.configure(yscrollcommand=nav_scroll.set)
        self.client_tree.bind("<<TreeviewSelect>>", self._tree_selected)
        self.nav_summary = ttk.Label(self.navigation, text="Loading clients...",
                                     style="Muted.TLabel", wraplength=215)
        self.nav_summary.grid(row=3, column=0, columnspan=2, sticky="w", pady=(8, 2))
        self.issue_button = ttk.Button(self.navigation, text="Review unreadable files",
                                       command=self._show_scan_issues)
        self.issue_button.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(4, 8))
        self.issue_button.grid_remove()
        self.main = ttk.Frame(self.workspace_panes, padding=(14, 0, 0, 0))
        self.main.columnconfigure(0, weight=1)
        self.main.rowconfigure(5, weight=1)
        self.workspace_panes.add(self.main, weight=1)
        title_row = ttk.Frame(self.main)
        title_row.grid(row=0, column=0, sticky="ew")
        title_row.columnconfigure(0, weight=1)
        ttk.Label(title_row, textvariable=self.client_title, style="Title.TLabel").grid(
            row=0, column=0, sticky="w")
        ttk.Label(title_row, text="Development | Synthetic data only",
                  style="Muted.TLabel", font=("Segoe UI", 9)).grid(
            row=1, column=0, sticky="w", pady=(4, 0))
        self.subtitle_label = ttk.Label(self.main, textvariable=self.client_subtitle,
                                        style="Muted.TLabel", wraplength=850)
        self.subtitle_label.grid(row=1, column=0, sticky="ew", pady=(7, 9))
        self.context_actions = ttk.Frame(self.main)
        self.context_actions.grid(row=2, column=0, sticky="ew", pady=(0, 8))
        commands = (("Client details", self.edit_client), ("Add year", self.add_year),
                    ("Transfer identity", self.transfer_identity), ("Backup", self.backup),
                    ("History", self.history))
        self.context_buttons = {}
        for column, (label, command) in enumerate(commands):
            button = ttk.Button(self.context_actions, text=label, command=command)
            button.grid(row=0, column=column, padx=(0, 5))
            button.state(["disabled"])
            self.context_buttons[label] = button
        self.hoa_review_button = ttk.Button(self.context_actions, text="HOA review",
                                            command=self._open_hoa_screen)
        self.hoa_review_button.grid(row=0, column=len(commands), padx=(0, 5))
        self.hoa_review_button.state(["disabled"])
        self.identity_review_button = ttk.Button(self.context_actions,
                                                 text="Review copied identity",
                                                 command=self.review_identity)
        self.identity_review_button.grid(row=1, column=0, columnspan=3, sticky="w",
                                         pady=(6, 0))
        self.identity_review_button.grid_remove()
        self.coverage_label = ttk.Label(self.main, textvariable=self.coverage_text,
                                        style="Muted.TLabel", wraplength=850)
        self.coverage_label.grid(row=3, column=0, sticky="ew", pady=(0, 8))
        self.accent_rule = tk.Frame(self.main, height=2, background=self.palette.accent)
        self.accent_rule.grid(row=4, column=0, sticky="ew", pady=(0, 8))
        self.content_panes = ttk.Panedwindow(self.main, orient="horizontal")
        self.content_panes.grid(row=5, column=0, sticky="nsew")
        self.input_panel = ttk.Frame(self.content_panes, style="Surface.TFrame")
        self.input_panel.columnconfigure(0, weight=1)
        self.input_panel.rowconfigure(2, weight=1)
        self.content_panes.add(self.input_panel, weight=1)
        ttk.Label(self.input_panel, text="Return inputs", style="Surface.TLabel",
                  font=("Segoe UI Semibold", 11), padding=(10, 9, 10, 0)).grid(
            row=0, column=0, columnspan=2, sticky="w")
        self.input_note = ttk.Label(
            self.input_panel, text="Blank means not entered. Enter zero explicitly. Review-only, non-fileable workspace. Ctrl+Shift+W opens workpapers.",
            style="SurfaceMuted.TLabel", font=("Segoe UI", 9), wraplength=320,
            padding=(10, 4, 10, 8))
        self.input_note.grid(row=1, column=0, columnspan=2, sticky="w")
        self.input_canvas = tk.Canvas(self.input_panel, highlightthickness=0,
                                      background=self.palette.surface, width=390)
        self.input_canvas.grid(row=2, column=0, sticky="nsew")
        input_scroll = ttk.Scrollbar(self.input_panel, orient="vertical",
                                     command=self.input_canvas.yview)
        input_scroll.grid(row=2, column=1, sticky="ns")
        self.input_canvas.configure(yscrollcommand=input_scroll.set)
        self.input_inner = ttk.Frame(self.input_canvas, style="Surface.TFrame", padding=(10, 0, 10, 12))
        self.input_inner.columnconfigure(0, weight=1)
        self._input_window = self.input_canvas.create_window((0, 0), anchor="nw",
                                                            window=self.input_inner)
        self.input_inner.bind("<Configure>",
                              lambda event: self.input_canvas.configure(
                                  scrollregion=self.input_canvas.bbox("all")))
        self.input_canvas.bind("<Configure>", self._resize_inputs)
        self.input_canvas.bind("<MouseWheel>", self._scroll_inputs)
        self.input_inner.bind("<MouseWheel>", self._scroll_inputs)
        self.result_panel = ttk.Frame(self.content_panes, padding=(10, 0, 0, 0))
        self.result_panel.columnconfigure(0, weight=1)
        self.result_panel.rowconfigure(1, weight=1)
        self.content_panes.add(self.result_panel, weight=1)
        ttk.Label(self.result_panel, textvariable=self.review_summary, style="Muted.TLabel",
                  wraplength=460).grid(row=0, column=0, sticky="ew", pady=(0, 7))
        self.notebook = ttk.Notebook(self.result_panel)
        self.notebook.grid(row=1, column=0, sticky="nsew")
        worksheet_tab = ttk.Frame(self.notebook, style="Surface.TFrame")
        worksheet_tab.columnconfigure(0, weight=1)
        worksheet_tab.rowconfigure(0, weight=1)
        self.notebook.add(worksheet_tab, text="Worksheet")
        self.worksheet = ttk.Treeview(worksheet_tab, columns=("line", "label", "amount"),
                                      show="headings", selectmode="browse")
        self.worksheet.heading("line", text="Line")
        self.worksheet.heading("label", text="Description")
        self.worksheet.heading("amount", text="Amount")
        self.worksheet.column("line", width=55, minwidth=45, stretch=False)
        self.worksheet.column("label", width=240, minwidth=160, stretch=True)
        self.worksheet.column("amount", width=105, minwidth=85, anchor="e", stretch=False)
        self.worksheet.grid(row=0, column=0, sticky="nsew")
        worksheet_scroll = ttk.Scrollbar(worksheet_tab, orient="vertical",
                                         command=self.worksheet.yview)
        worksheet_scroll.grid(row=0, column=1, sticky="ns")
        self.worksheet.configure(yscrollcommand=worksheet_scroll.set)
        self.worksheet.bind("<<TreeviewSelect>>", self._line_selected)
        self.worksheet.bind("<Double-1>", lambda event: self._jump_detail() or "break")
        self.worksheet.bind("<Return>", lambda event: self._jump_detail() or "break")
        ttk.Label(worksheet_tab, text="Select a line for its sources. Enter jumps to an input.",
                  style="SurfaceMuted.TLabel", font=("Segoe UI", 9), padding=8).grid(
            row=1, column=0, columnspan=2, sticky="w")
        review_tab = ttk.Frame(self.notebook, style="Surface.TFrame")
        review_tab.columnconfigure(0, weight=1)
        review_tab.rowconfigure(0, weight=1)
        self.notebook.add(review_tab, text="Diagnostics")
        self.review_tree = ttk.Treeview(review_tab, columns=("severity", "message"),
                                        show="headings", selectmode="browse")
        self.review_tree.heading("severity", text="Review")
        self.review_tree.heading("message", text="Diagnostic / attachment")
        self.review_tree.column("severity", width=86, minwidth=75, stretch=False)
        self.review_tree.column("message", width=300, minwidth=180)
        self.review_tree.grid(row=0, column=0, sticky="nsew")
        review_scroll = ttk.Scrollbar(review_tab, orient="vertical",
                                      command=self.review_tree.yview)
        review_scroll.grid(row=0, column=1, sticky="ns")
        self.review_tree.configure(yscrollcommand=review_scroll.set)
        self.review_tree.bind("<<TreeviewSelect>>", self._review_selected)
        self.review_tree.bind("<Double-1>", lambda event: self._jump_detail() or "break")
        self.review_tree.bind("<Return>", lambda event: self._jump_detail() or "break")
        ttk.Label(review_tab, text="Select a row for the full message and source fields.",
                  style="SurfaceMuted.TLabel", font=("Segoe UI", 9), padding=8).grid(
            row=1, column=0, columnspan=2, sticky="w")
        self.detail_tab = ttk.Frame(self.notebook, style="Surface.TFrame")
        self.detail_tab.columnconfigure(0, weight=1)
        self.detail_tab.rowconfigure(1, weight=1)
        self.notebook.add(self.detail_tab, text="Source detail")
        jump_row = ttk.Frame(self.detail_tab, padding=8, style="Surface.TFrame")
        jump_row.grid(row=0, column=0, columnspan=2, sticky="ew")
        jump_row.columnconfigure(0, weight=1)
        self.jump_choice = ttk.Combobox(jump_row, values=(), state="readonly")
        self.jump_choice.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.jump_button = ttk.Button(jump_row, text="Go to input", command=self._jump_detail)
        self.jump_button.grid(row=0, column=1)
        self.jump_button.state(["disabled"])
        self.detail_text = tk.Text(self.detail_tab, wrap="word", borderwidth=0,
                                  highlightthickness=0, padx=10, pady=10,
                                  font=("Segoe UI", 10), state="disabled",
                                  background=self.palette.surface, foreground=self.palette.text)
        self.detail_text.grid(row=1, column=0, sticky="nsew")
        detail_scroll = ttk.Scrollbar(self.detail_tab, orient="vertical",
                                      command=self.detail_text.yview)
        detail_scroll.grid(row=1, column=1, sticky="ns")
        self.detail_text.configure(yscrollcommand=detail_scroll.set)
        status_row = ttk.Frame(self.root, padding=(12, 9))
        status_row.grid(row=3, column=0, sticky="ew")
        status_row.columnconfigure(0, weight=1)
        self.status_label = ttk.Label(status_row, textvariable=self.status,
                                      style="Muted.TLabel")
        self.status_label.grid(row=0, column=0, sticky="w")
        self.retry_button = ttk.Button(status_row, text="Retry save", command=self._retry_or_review)
        self.retry_button.grid(row=0, column=1, padx=8)
        self.retry_button.grid_remove()
        ttk.Label(status_row, textvariable=self.revision_text, style="Muted.TLabel").grid(
            row=0, column=2, sticky="e")
        self._build_inputs()
        self._show_detail("Return sources",
                          "Select a worksheet line, diagnostic, or input to inspect its source references.")
        for panes in (self.workspace_panes, self.content_panes):
            panes.bind("<Map>", self._queue_pane_layout, add="+")
            panes.bind("<Configure>", self._queue_pane_layout, add="+")
            panes.bind("<ButtonRelease-1>", self._queue_pane_layout, add="+")
        self._queue_pane_layout()

    def _queue_pane_layout(self, event=None):
        if self._pane_layout_scheduled or getattr(self, "_closed", False):
            return
        self._pane_layout_scheduled = True
        self.root.after_idle(self._initial_sashes)

    def _initial_sashes(self):
        """Allocate panes after mapping, and retain usable widths on resize."""
        self._pane_layout_scheduled = False
        if not self.root.winfo_exists():
            return
        outer = self.workspace_panes
        width, height = outer.winfo_width(), outer.winfo_height()
        if not outer.winfo_ismapped() or width < 800 or height < 200:
            return
        outer_min, outer_max = 210, min(320, width - 690)
        desired = (max(228, min(280, self.navigation.winfo_reqwidth()))
                   if not self._outer_pane_initialized else outer.sashpos(0))
        desired = max(outer_min, min(outer_max, desired))
        if outer.sashpos(0) != desired or not self._outer_pane_initialized:
            outer.sashpos(0, desired)
            self._outer_pane_initialized = True
            # The inner pane must be measured after the outer change is allocated.
            self._queue_pane_layout()
            return
        inner = self.content_panes
        width, height = inner.winfo_width(), inner.winfo_height()
        if not inner.winfo_ismapped() or width < 640 or height < 160:
            return
        input_min, input_max = 315, max(315, width - 360)
        desired = (round(width * 0.46) if not self._inner_pane_initialized
                   else inner.sashpos(0))
        desired = max(input_min, min(input_max, desired))
        if inner.sashpos(0) != desired or not self._inner_pane_initialized:
            inner.sashpos(0, desired)
        self._inner_pane_initialized = True

    def set_theme(self, name=None):
        if name is not None:
            self.theme_name.set(name)
        self.palette = apply_theme(self.root, self.theme_name.get(), self.accent_name.get())
        self.input_canvas.configure(background=self.palette.surface)
        self.detail_text.configure(background=self.palette.surface, foreground=self.palette.text,
                                   insertbackground=self.palette.text,
                                   selectbackground=self.palette.selection,
                                   selectforeground=self.palette.selection_text)
        self.accent_rule.configure(background=self.palette.accent)
        self.review_tree.tag_configure("error", foreground=self.palette.danger)
        self.review_tree.tag_configure("warning", foreground=self.palette.warning)
        self.detail_text.tag_configure("url", foreground=self.palette.focus, underline=True)

    def _resize_inputs(self, event=None):
        width = event.width if event is not None else self.input_canvas.winfo_width()
        if width < 100:
            return
        self.input_canvas.itemconfigure(self._input_window, width=width)
        self.input_note.configure(wraplength=max(200, width - 10))
        for name, row in self._field_rows.items():
            label = getattr(row, "_field_label", None)
            widget = self.field_widgets.get(name)
            if label is not None and widget is not None:
                label.configure(wraplength=max(90, width - widget.winfo_reqwidth() - 30))
            source = self.field_source_labels.get(name)
            if source is not None:
                source.configure(wraplength=max(180, width - 24))
        self.subtitle_label.configure(wraplength=max(300, self.main.winfo_width() - 25))
        self.coverage_label.configure(wraplength=max(300, self.main.winfo_width() - 25))

    def _scroll_inputs(self, event):
        self.input_canvas.yview_scroll(-int(event.delta / 120) if event.delta else 0, "units")
        return "break"

    def _next_panel(self, event=None):
        panels = [self.client_tree]
        if self.field_widgets:
            panels.append(next(iter(self.field_widgets.values())))
        selected_tab = self.notebook.select()
        result_target = (self.detail_text if selected_tab == str(self.detail_tab)
                         else self.review_tree if selected_tab == str(self.review_tree.master)
                         else self.worksheet)
        panels.append(result_target)
        current = self.root.focus_get()
        current_index = -1
        if current is not None:
            path = str(current)
            if path == str(self.navigation) or path.startswith(str(self.navigation) + "."):
                current_index = 0
            elif self.field_widgets and path.startswith(str(self.input_panel) + "."):
                current_index = 1
            elif path == str(self.result_panel) or path.startswith(str(self.result_panel) + "."):
                current_index = len(panels) - 1
        panels[(current_index + 1) % len(panels)].focus_set()
        return "break"

    def _job(self, operation, payload, on_success, on_error=None):
        self._job_sequence += 1
        request = self._job_sequence
        self._job_callbacks[request] = (on_success, on_error or self._operation_failed)
        self.storage.jobs.put((request, operation, payload))
        return request

    def _poll(self):
        if getattr(self, "_closed", False):
            return
        while True:
            try:
                request, ok, value = self.storage.results.get_nowait()
            except queue.Empty:
                break
            callbacks = self._job_callbacks.pop(request, None)
            if callbacks is None:
                continue
            try:
                callbacks[0 if ok else 1](value)
            except Exception as exc:
                self._operation_failed(exc)
            if getattr(self, "_closed", False):
                return
        while True:
            try:
                token, ok, value = self.calculator.results.get_nowait()
            except queue.Empty:
                break
            if token != self.session.calculation_token or self._closing:
                continue
            if ok:
                self._render_result(value)
            else:
                self.review_summary.set("Calculation unavailable; your inputs remain in the draft.")
                self._show_detail("Calculation error", str(value))
        self.root.after(65, self._poll)

    def _set_status(self, text, *, error=False):
        self.status.set(text)
        self.status_label.configure(style="Error.TLabel" if error else "Muted.TLabel")

    def _operation_failed(self, error):
        self._set_status(str(error), error=True)
        messagebox.showerror("Taxora", str(error), parent=self.root)

    def _remember(self, record):
        self.clients[str(Path(record["path"]).absolute()).casefold()] = {
            key: record[key] for key in ("path", "client", "years")
        }

    def _scanned(self, result):
        remembered = dict(self.clients)
        self.clients = {}
        for record in result["clients"]:
            self._remember(record)
        for key, record in remembered.items():
            if Path(record["path"]).parent != self.workspace or record["path"] == self.current_path:
                self.clients.setdefault(key, record)
        self.scan_issues = result["issues"]
        self._render_clients()
        if self.current_path is None and self.clients:
            first = next(iter(self.clients.values()))
            self._open_context(first["path"])
        elif self.current_path is None:
            self._set_status("Workspace ready. Create a client or open an existing .taxora file.")
        elif not self.session.dirty and self.session.pending is None:
            self._set_status("Client list refreshed.")
        if self.scan_issues:
            self.issue_button.grid()
        else:
            self.issue_button.grid_remove()

    def refresh_clients(self):
        if not self._closing:
            self._job("scan", {}, self._scanned)

    def _reverse_client_sort(self):
        self.client_sort_descending = not self.client_sort_descending
        self._render_clients()

    def _set_client_sort(self, label):
        """Select a client-tree sort key from a keyboard shortcut."""
        if label in _CLIENT_SORT_COLUMNS:
            self.client_sort_text.set(label)
            self._render_clients()

    def _focus_client_search(self):
        """Focus the client filter without changing the active return draft."""
        entry = getattr(self, "search_entry", None)
        if entry is not None:
            entry.focus_set()
            entry.selection_range(0, "end")

    def _clear_client_search(self):
        """Clear the client filter when Escape is pressed outside a modal dialog."""
        if self.search_text.get():
            self.search_text.set("")
        entry = getattr(self, "search_entry", None)
        if entry is not None:
            entry.selection_clear()

    def _render_clients(self):
        query = self.search_text.get().strip().casefold()
        self._selection_guard = True
        self.client_tree.delete(*self.client_tree.get_children())
        self._node_context.clear()
        shown = 0
        sortable_records = [{**record["client"], "_app_record": record}
                            for record in self.clients.values()]
        sort_column = _CLIENT_SORT_COLUMNS.get(self.client_sort_text.get(), "client_number")
        client_model = ClientListModel(sortable_records)
        if sort_column != client_model.sort_column:
            client_model.set_sort(sort_column)
        if self.client_sort_descending:
            client_model.set_sort(sort_column)
        client_model.set_filter(query)
        for sortable in client_model.rows():
            record = sortable["_app_record"]
            client = record["client"]
            path = record["path"]
            node = "c:" + hashlib.sha256(path.casefold().encode("utf-8")).hexdigest()[:20]
            label = client["client_number"] + "  " + (client["client_code"] or client["display_name"])
            self.client_tree.insert("", "end", iid=node, text=label, open=True)
            self._node_context[node] = (path, None)
            for year in record["years"]:
                year_node = node + ":" + str(year)
                self.client_tree.insert(node, "end", iid=year_node, text=str(year))
                self._node_context[year_node] = (path, year)
            shown += 1
        self._selection_guard = False
        self.nav_summary.configure(text=f"{shown} client{'s' if shown != 1 else ''} | {self.workspace.name}")
        self._select_current_node()

    def _select_current_node(self):
        if self.current_path is None:
            return
        target_year = self.session.context.tax_year if self.session.context else None
        for node, (path, year) in self._node_context.items():
            if path == self.current_path and year == target_year:
                self._selection_guard = True
                self.client_tree.selection_set(node)
                self.client_tree.see(node)
                self._selection_guard = False
                return

    def _tree_selected(self, event=None):
        if self._selection_guard or self._closing:
            return
        selected = self.client_tree.selection()
        if not selected or selected[0] not in self._node_context:
            return
        path, year = self._node_context[selected[0]]
        current_year = self.session.context.tax_year if self.session.context else None
        if path == self.current_path and (year is None or year == current_year):
            return
        self._select_current_node()
        self._open_context(path, year)

    def _flush_then(self, action):
        if self._closing or self._busy_context:
            return
        if self.session.can_navigate:
            action()
            return
        self._pending_action = action
        if self.session.save_error is not None:
            self._pending_action = None
            self._show_save_error()
            return
        self._set_status("Saving your latest changes before continuing...")
        self._save_now()

    def _drain_pending_action(self):
        if self.session.can_navigate and self._pending_action is not None:
            action, self._pending_action = self._pending_action, None
            action()

    def _open_context(self, path, year=None):
        self._flush_then(lambda: self._read_context(path, year))

    def _read_context(self, path, year=None):
        self._busy_context = True
        self._set_inputs_enabled(False)
        self._set_status("Opening client and tax year...")
        self._job("read", {"path": path, "year": year}, self._context_loaded,
                  self._context_failed)

    def _context_failed(self, error):
        self._busy_context = False
        self._set_inputs_enabled(self.session.context is not None)
        self._select_current_node()
        self._operation_failed(error)
        self._drain_pending_action()

    def _context_loaded(self, record):
        year, snapshot = record["tax_year"], record["snapshot"]
        if year is None:
            self.session.clear()
        else:
            form = snapshot["data"].get("form", "1120-H") if snapshot else "1120-H"
            try:
                self.session.load(record["path"], year, form, snapshot)
            except Exception as exc:
                self._context_failed(exc)
                return
        self._busy_context = False
        self.current_path = record["path"]
        self.current_client = record["client"]
        self._remember(record)
        self._render_clients()
        self._update_header()
        self._build_inputs()
        self._result = {}
        self._rendered_token = None
        self._detail_selection = None
        self._show_detail("Return sources",
                          "Select a worksheet line, diagnostic, or input to inspect its source references.")
        self.worksheet.delete(*self.worksheet.get_children())
        self.review_tree.delete(*self.review_tree.get_children())
        self._set_inputs_enabled(year is not None)
        self.retry_button.grid_remove()
        if year is None:
            self._set_status("Client opened. Add a tax year to begin.")
            self.review_summary.set("No tax year selected.")
            self.revision_text.set("")
            self._show_detail("Client file", "Add a year to enter a draft and review source references.")
        else:
            self._set_status("Draft opened. Changes save automatically.")
            self.revision_text.set(f"Revision {self.session.revision}")
            self._queue_calculation()
        self._drain_pending_action()

    def _update_header(self):
        client = self.current_client
        if client is None:
            return
        self.client_title.set(client["display_name"])
        parts = ["Client " + client["client_number"], client["client_code"], client["entity_type"]]
        if self.session.context:
            parts.extend([str(self.session.context.tax_year), self.session.context.form])
        self.client_subtitle.set(" | ".join(part for part in parts if part))
        has_return = self.session.context is not None
        for label, button in self.context_buttons.items():
            allowed = has_return if label in ("Transfer identity", "History") else True
            button.state(["!disabled"] if allowed else ["disabled"])
        self.hoa_review_button.state(["!disabled"] if has_return and self.session.context.form == "1120-H"
                                     else ["disabled"])
        self.save_button.state(["!disabled"] if has_return else ["disabled"])
        if (has_return and self.session.context.tax_year in (2024, 2025)
                and self.session.context.form == "1120-H"):
            self.coverage_text.set(f"{self.session.context.tax_year} Form 1120-H | "
                                   "Reviewed calculation available; filing and official package assembly are blocked.")
        elif (has_return and self.session.context.tax_year == 2025
              and self.session.context.form in _APP_CALCULATION_FORMS):
            self.coverage_text.set(f"{self.session.context.tax_year} Form {self.session.context.form} | "
                                   "Reviewed calculation available; filing and official package assembly are blocked.")
        elif has_return:
            self.coverage_text.set(f"{self.session.context.tax_year} {self.session.context.form} | "
                                   "Calculation package unavailable. Saved draft inputs are retained.")
        else:
            self.coverage_text.set("Choose a tax year from 2010 onward. 2024/2025 Form 1120-H has reviewed calculation coverage.")
        if self._pending_transfers():
            self.identity_review_button.grid()
        else:
            self.identity_review_button.grid_remove()

    def _set_inputs_enabled(self, enabled):
        for name, widget in self.field_widgets.items():
            if hasattr(widget, "set_enabled"):
                widget.set_enabled(enabled)
                continue
            if getattr(widget, "_structured_value", False):
                widget.state(["disabled"])
            elif isinstance(widget, ttk.Combobox):
                widget.state(["!disabled", "readonly"] if enabled else ["disabled"])
            else:
                widget.state(["!disabled"] if enabled else ["disabled"])

    def open_client(self):
        def choose():
            path = filedialog.askopenfilename(parent=self.root, title="Open Taxora client",
                                              initialdir=self.workspace,
                                              filetypes=(("Taxora client", "*.taxora"),))
            if path:
                self._read_context(path)
        self._flush_then(choose)

    def _show_scan_issues(self):
        text = "\n\n".join(item["path"] + "\n" + item["message"] for item in self.scan_issues)
        self._text_dialog("Files requiring review", text or "Every scanned client file opened successfully.")

    def _input_source(self, name):
        source = self.session.input_sources.get(name)
        if source is None:
            return "Source not recorded" if name in self.session.inputs else "Not entered"
        return source if isinstance(source, str) else json.dumps(source, ensure_ascii=False, sort_keys=True)

    def _build_inputs(self):
        self._loading_fields = True
        for widget in self.input_inner.winfo_children():
            widget.destroy()
        self.field_widgets.clear()
        self.field_vars.clear()
        self.field_source_labels.clear()
        self._field_rows.clear()
        self._field_specs.clear()
        context = self.session.context
        if context is None:
            ttk.Label(self.input_inner, text="Select a client and add or open a tax year.",
                      style="SurfaceMuted.TLabel", wraplength=290, padding=(0, 15)).grid(
                row=0, column=0, sticky="w")
            self._loading_fields = False
            return
        specs, groups = _input_specs_for_context(context.form, context.tax_year,
                                                 self.session.inputs)
        self._field_specs = {spec.name: spec for spec in specs}
        row_number = 0
        raw_inputs = self.session.inputs
        for title, names in groups:
            present = [name for name in names if name in self._field_specs]
            if not present:
                continue
            ttk.Label(self.input_inner, text=title, style="Surface.TLabel",
                      font=("Segoe UI Semibold", 10), padding=(0, 11, 0, 7)).grid(
                row=row_number, column=0, sticky="w")
            row_number += 1
            for name in present:
                spec = self._field_specs[name]
                row = ttk.Frame(self.input_inner, style="Surface.TFrame", padding=(0, 0, 0, 7))
                row.grid(row=row_number, column=0, sticky="ew")
                row.columnconfigure(0, weight=1)
                label = ttk.Label(row, text=spec.label, style="Surface.TLabel",
                                  wraplength=205)
                label.grid(row=0, column=0, sticky="w", padx=(0, 8))
                row._field_label = label
                value = raw_inputs.get(name, "")
                if spec.kind == "repeatable":
                    widget = Form709DoneeScreen(row, rows=value or ())
                    widget.grid(row=0, column=1, sticky="e")
                    widget._structured_value = False
                    widget._on_change = lambda field=name, editor=widget: self._structured_input_edited(field, editor)
                    source = self._input_source(name)
                    source_label = ttk.Label(row, text="Source: " + self._shorten(source, 58),
                                             style="SurfaceMuted.TLabel", font=("Segoe UI", 9), wraplength=350)
                    source_label.grid(row=1, column=0, columnspan=2, sticky="w", pady=(3, 0))
                    self.field_widgets[name] = widget
                    self.field_vars[name] = tk.StringVar(self.root, value=json.dumps(widget.values()))
                    self.field_source_labels[name] = source_label
                    self._field_rows[name] = row
                    for child in (row, label, widget, source_label):
                        child.bind("<MouseWheel>", self._scroll_inputs)
                    row_number += 1
                    continue
                structured = type(value) not in (str, bool, int, type(None))
                text_value = (json.dumps(value, ensure_ascii=False) if structured
                              else "" if value is None else str(value))
                variable = tk.StringVar(self.root, value=text_value)
                if spec.kind == "choice":
                    widget = ttk.Combobox(row, textvariable=variable, width=15,
                                          values=("",) + tuple(spec.choices), state="readonly")
                else:
                    widget = ttk.Entry(row, textvariable=variable, width=16,
                                       justify="right" if spec.kind == "money" else "left",
                                       font=("Consolas", 10))
                widget.grid(row=0, column=1, sticky="e")
                widget._structured_value = structured
                if structured:
                    widget.state(["disabled"])
                source = self._input_source(name)
                source_label = ttk.Label(row, text="Source: " + self._shorten(source, 58),
                                         style="SurfaceMuted.TLabel", font=("Segoe UI", 9), wraplength=350)
                source_label.grid(row=1, column=0, columnspan=2, sticky="w", pady=(3, 0))
                self.field_widgets[name] = widget
                self.field_vars[name] = variable
                self.field_source_labels[name] = source_label
                self._field_rows[name] = row
                variable.trace_add("write", lambda *_, field=name: self._input_edited(field))
                widget.bind("<Return>", lambda _event, field=name: self._advance_input(field))
                widget.bind("<FocusIn>", lambda event, field=name: self._input_selected(field))
                for child in (row, label, widget, source_label):
                    child.bind("<MouseWheel>", self._scroll_inputs)
                row_number += 1
        if not specs:
            ttk.Label(self.input_inner,
                      text="No input specification is available for this return. "
                           "The client and year remain available for saved drafts.",
                      style="SurfaceMuted.TLabel", wraplength=290, padding=(0, 14)).grid(
                row=0, column=0, sticky="w")
        self.input_canvas.yview_moveto(0)
        self._loading_fields = False
        self._resize_inputs()

    def _advance_input(self, name):
        target = _next_field_name(self.field_widgets, name)
        if target is not None:
            self.field_widgets[target].focus_set()
        return "break"

    @staticmethod
    def _shorten(text, limit=70):
        text = str(text).replace("\n", " ")
        return text if len(text) <= limit else text[:limit - 3] + "..."

    def _input_edited(self, name):
        if self._loading_fields or self._busy_context or self._closing:
            return
        if not self.session.edit_input(name, self.field_vars[name].get()):
            return
        self.field_source_labels[name].configure(text="Source: " + self._input_source(name))
        self._input_selected(name)
        self._set_status("Unsaved changes" if self.session.pending is None else
                         "Saving; newer edits are queued.")
        self.revision_text.set(f"Revision {self.session.revision} | edited")
        token = self.session.calculation_token
        self.root.after(170, lambda: self._calculate_if_current(token))
        self.root.after(650, lambda: self._save_if_current(token))
        if self.session.save_error is not None:
            self._show_save_error()

    def _structured_input_edited(self, name, editor):
        if self._loading_fields or self._busy_context or self._closing:
            return
        value = editor.values()
        self.field_vars[name].set(json.dumps(value))
        if not self.session.edit_input(name, value):
            return
        self.field_source_labels[name].configure(text="Source: " + self._input_source(name))
        self._input_selected(name)
        self._set_status("Unsaved changes" if self.session.pending is None else
                         "Saving; newer edits are queued.")
        self.revision_text.set(f"Revision {self.session.revision} | edited")
        token = self.session.calculation_token
        self.root.after(170, lambda: self._calculate_if_current(token))
        self.root.after(650, lambda: self._save_if_current(token))

    def _calculate_if_current(self, token):
        if token == self.session.calculation_token and not self._closing:
            self._queue_calculation()

    def _queue_calculation(self):
        if self.session.context is not None:
            self.review_summary.set("Calculating worksheet...")
            self.calculator.submit(self.session.calculation_token, self.session.context,
                                   self.session.data)

    def _save_if_current(self, token):
        if token == self.session.calculation_token and not self._closing:
            self._save_now()

    def save(self):
        if self.session.save_error is not None:
            self._retry_or_review()
        else:
            self._save_now()

    def _save_now(self):
        if self._closing or self._busy_context:
            return
        ticket = self.session.begin_save()
        if ticket is None:
            self._drain_pending_action()
            return
        self._set_status("Saving changes...")
        self._job("save", {"ticket": ticket},
                  lambda snapshot: self._saved(ticket, snapshot),
                  lambda error: self._save_failed(ticket, error))

    def _saved(self, ticket, snapshot):
        try:
            if not self.session.acknowledge(ticket, snapshot):
                return
        except Exception as exc:
            self._save_failed(ticket, exc)
            return
        self.retry_button.grid_remove()
        self.revision_text.set(f"Revision {self.session.revision}")
        if self.session.dirty:
            self._save_now()
        else:
            self._set_status("All changes saved.")
            self._drain_pending_action()

    def _save_failed(self, ticket, error):
        self.session.reject(ticket, error)
        self._pending_action = None
        self._show_save_error()

    def _show_save_error(self):
        error = self.session.save_error
        if error is None:
            return
        conflict = isinstance(error, VersionConflict)
        self.retry_button.configure(text="Review conflict" if conflict else "Retry save")
        self.retry_button.grid()
        self._set_status(("Another revision was saved. Your edits are retained."
                          if conflict else "Save failed; your edits are retained. " + str(error)),
                         error=True)

    def _retry_or_review(self):
        if isinstance(self.session.save_error, VersionConflict):
            context = self.session.context
            self._job("read", {"path": context.client_path, "year": context.tax_year},
                      self._review_conflict)
            return
        self.session.retry_save()
        self.retry_button.grid_remove()
        self._save_now()

    def _review_conflict(self, record):
        snapshot = record["snapshot"]
        try:
            self.session.rebase(snapshot)
        except ConflictingFieldsError as conflict:
            labels = "\n".join("- " + self._field_label(field) for field in conflict.fields)
            confirm = messagebox.askyesno(
                "Review conflicting inputs",
                f"Revision {snapshot['revision']} changed these inputs:\n\n{labels}\n\n"
                "Apply your current entries to these fields? Other saved inputs, source "
                "references, and additional data will be retained.",
                parent=self.root, default="no")
            if not confirm:
                return
            self.session.rebase(snapshot, overwrite_conflicts=True)
        except Exception as exc:
            self._operation_failed(exc)
            return
        self._build_inputs()
        self.retry_button.grid_remove()
        self._queue_calculation()
        self._save_now()

    def _field_label(self, name):
        spec = self._field_specs.get(name)
        return spec.label if spec is not None else name.replace("_", " ").capitalize()

    def _render_result(self, result):
        self._result = result
        self._rendered_token = self.session.calculation_token
        prior = self.worksheet.selection()
        self.worksheet.delete(*self.worksheet.get_children())
        self._line_fields.clear()
        for line, label, amount in worksheet_rows(result):
            trace = result.get("trace", {}).get(line, {})
            node = "line:" + str(line)
            self.worksheet.insert("", "end", iid=node,
                                  values=(line.removeprefix("line") if line.startswith("line") else "Calc",
                                          label, amount))
            self._line_fields[node] = [field for field in trace.get("inputs", [])
                                       if field in self.field_widgets]
        if prior and self.worksheet.exists(prior[0]):
            self.worksheet.selection_set(prior[0])
        self.review_tree.delete(*self.review_tree.get_children())
        self._review_records.clear()
        diagnostics = result.get("diagnostics", [])
        for index, diagnostic in enumerate(diagnostics):
            node = "diagnostic:" + str(index)
            severity = diagnostic.get("severity", "review")
            self.review_tree.insert("", "end", iid=node,
                                    values=(severity.capitalize(), diagnostic.get("message", "")),
                                    tags=(severity,))
            self._review_records[node] = diagnostic
        for index, attachment in enumerate(result.get("required_attachments", [])):
            node = "attachment:" + str(index)
            self.review_tree.insert("", "end", iid=node,
                                    values=("Attachment", attachment.get("form", "") + " | "
                                            + attachment.get("title", "")))
            self._review_records[node] = {
                "code": attachment.get("form", "Attachment"), "severity": "attachment",
                "message": attachment.get("purpose", "") + "\nStatus: " + attachment.get("status", ""),
                "fields": [attachment["trigger_input"]] if attachment.get("trigger_input") else [],
            }
        self.review_tree.tag_configure("error", foreground=self.palette.danger)
        self.review_tree.tag_configure("warning", foreground=self.palette.warning)
        errors = sum(item.get("severity") == "error" for item in diagnostics)
        warnings = sum(item.get("severity") == "warning" for item in diagnostics)
        if result.get("package_version") is None:
            self.review_summary.set("Calculation unavailable | Review diagnostics")
        else:
            self.review_summary.set(f"Partial worksheet | {errors} errors, {warnings} warnings | Filing blocked")
        self.notebook.tab(1, text=f"Diagnostics ({len(diagnostics)})")
        if self._detail_selection:
            kind, selected = self._detail_selection
            if kind == "input" and selected in self.field_widgets:
                self._input_selected(selected)
            elif kind == "line":
                node = "line:" + selected
                if self.worksheet.exists(node):
                    self.worksheet.selection_set(node)
                    self._line_selected()
                else:
                    self._detail_selection = None
                    self._show_detail("Worksheet updated",
                                      "This line is no longer available for the current inputs.")
            elif kind == "review":
                node = next((key for key, item in self._review_records.items()
                             if (item.get("code"), tuple(item.get("fields", []))) == selected), None)
                if node is not None:
                    self.review_tree.selection_set(node)
                    self._review_selected()
                else:
                    self._detail_selection = None
                    self._show_detail("Review updated",
                                      "The previously selected diagnostic is no longer reported.")

    def _line_selected(self, event=None):
        selected = self.worksheet.selection()
        if not selected:
            return
        node = selected[0]
        line = node.removeprefix("line:")
        self._detail_selection = ("line", line)
        trace = self._result.get("trace", {}).get(line, {})
        fields = self._line_fields.get(node, [])
        body = "Amount: " + str(self._result.get("lines", {}).get(line, "")) + "\n"
        body += "Rule: " + str(trace.get("rule", "")) + "\n"
        body += "Operation: " + str(trace.get("operation", "")) + "\n"
        if trace.get("dependencies"):
            body += "Dependencies: " + ", ".join(trace["dependencies"]) + "\n"
        if fields:
            body += "\nInput evidence\n"
            inputs = self.session.inputs
            for field in fields:
                body += (self._field_label(field) + ": " + str(inputs.get(field, "(not entered)"))
                         + "\nSource: " + self._input_source(field) + "\n\n")
        self._show_detail(("Line " + line.removeprefix("line") if line.startswith("line")
                           else "Calculated subtotal") + " | " + trace.get("label", ""),
                          body, fields=fields, source_ids=trace.get("sources", []))

    def _review_selected(self, event=None):
        selected = self.review_tree.selection()
        if not selected:
            return
        record = self._review_records.get(selected[0], {})
        fields = record.get("fields", [])
        self._detail_selection = ("review", (record.get("code"), tuple(fields)))
        self._show_detail(str(record.get("code", "Review item")), record.get("message", ""),
                          fields=fields, source_ids=self._sources_for_fields(fields))

    def _sources_for_fields(self, fields):
        found = []
        for trace in self._result.get("trace", {}).values():
            if set(fields) & set(trace.get("inputs", [])):
                for source in trace.get("sources", []):
                    if source not in found:
                        found.append(source)
        return found

    def _ensure_field_visible(self, field):
        row = self._field_rows.get(field)
        if row is None:
            return
        self.root.update_idletasks()
        top = row.winfo_y()
        bottom = top + row.winfo_height()
        visible_top = self.input_canvas.canvasy(0)
        visible_height = self.input_canvas.winfo_height()
        total = max(1, self.input_inner.winfo_height())
        if top < visible_top:
            self.input_canvas.yview_moveto(max(0, top - 8) / total)
        elif bottom > visible_top + visible_height:
            self.input_canvas.yview_moveto(max(0, bottom - visible_height + 8) / total)

    def _input_selected(self, field):
        self._ensure_field_visible(field)
        self._detail_selection = ("input", field)
        value = self.session.inputs.get(field, "(not entered)")
        body = ("Input: " + field + "\nValue: " + str(value)
                + "\nSource: " + self._input_source(field) + "\n")
        overrides = [item for item in self.session.data.get("_source_overrides", [])
                     if type(item) is dict and item.get("field") == field]
        if overrides:
            body += "\nPrior source references retained after overrides\n"
            for item in overrides:
                body += (str(item.get("previous_value", "")) + "\n"
                         + str(item.get("previous_source", "")) + "\n"
                         + str(item.get("changed_at", "")) + "\n\n")
        self._show_detail(self._field_label(field), body, fields=[field],
                          source_ids=self._sources_for_fields([field]))

    def _show_detail(self, title, body, *, fields=(), source_ids=()):
        self._detail_fields = [field for field in fields if field in self.field_widgets]
        labels = [self._field_label(field) for field in self._detail_fields]
        self.jump_choice.configure(values=labels)
        if labels:
            self.jump_choice.current(0)
            self.jump_button.state(["!disabled"])
        else:
            self.jump_choice.set("")
            self.jump_button.state(["disabled"])
        self.detail_text.configure(state="normal")
        self.detail_text.delete("1.0", "end")
        for tag in self.detail_text.tag_names():
            if tag.startswith("source_url_"):
                self.detail_text.tag_delete(tag)
        self.detail_text.insert("end", title + "\n\n", ("heading",))
        self.detail_text.tag_configure("heading", font=("Segoe UI Semibold", 11))
        self.detail_text.insert("end", str(body).strip() + "\n")
        catalog = self._result.get("source_catalog", {})
        if source_ids:
            self.detail_text.insert("end", "\nLegal references\n", ("heading",))
        for index, source_id in enumerate(dict.fromkeys(source_ids)):
            source = catalog.get(source_id, {})
            self.detail_text.insert("end", "\n" + source.get("title", source_id) + "\n")
            if source.get("locator"):
                self.detail_text.insert("end", source["locator"] + "\n")
            url = source.get("url", "")
            if url.startswith(("https://", "http://")):
                tag = "source_url_" + str(index)
                self.detail_text.insert("end", url + "\n", (tag,))
                self.detail_text.tag_configure(tag, foreground=self.palette.focus, underline=True)
                self.detail_text.tag_bind(tag, "<Button-1>",
                                          lambda event, target=url: webbrowser.open(target))
                self.detail_text.tag_bind(tag, "<Enter>",
                                          lambda event: self.detail_text.configure(cursor="hand2"))
                self.detail_text.tag_bind(tag, "<Leave>",
                                          lambda event: self.detail_text.configure(cursor=""))
            if source.get("sha256"):
                self.detail_text.insert("end", "Source SHA-256: " + source["sha256"] + "\n")
        if (self._result.get("package_version")
                and self._rendered_token == self.session.calculation_token):
            self.detail_text.insert("end", "\nCalculation evidence\n", ("heading",))
            self.detail_text.insert("end", "Package: " + self._result["package_version"] + "\n")
            self.detail_text.insert("end", "Package SHA-256: "
                                    + str(self._result.get("package_digest", "")) + "\n")
            self.detail_text.insert("end", "Inputs SHA-256: "
                                    + str(self._result.get("input_digest", "")) + "\n")
        self.detail_text.configure(state="disabled")
        self.detail_text.yview_moveto(0)

    def _jump_detail(self):
        if not self._detail_fields:
            return
        index = self.jump_choice.current()
        field = self._detail_fields[max(0, index)]
        row = self._field_rows[field]
        self.root.update_idletasks()
        total = max(1, self.input_inner.winfo_height())
        visible = self.input_canvas.winfo_height()
        target = max(0, row.winfo_y() - 30)
        self.input_canvas.yview_moveto(min(1, target / total))
        widget = self.field_widgets[field]
        widget.focus_set()
        if isinstance(widget, ttk.Entry):
            widget.selection_range(0, "end")

    def _modal(self, title):
        dialog = tk.Toplevel(self.root)
        dialog.title(title)
        dialog.transient(self.root)
        dialog.configure(background=self.palette.background)
        dialog.resizable(False, False)
        body = ttk.Frame(dialog, padding=18)
        body.pack(fill="both", expand=True)
        body.columnconfigure(1, weight=1)
        dialog.grab_set()
        return dialog, body

    def _form_dialog(self, title, fields, submit_text, submit, *, readonly=()):
        dialog, body = self._modal(title)
        row = 0
        for label, value in readonly:
            ttk.Label(body, text=label, style="Muted.TLabel").grid(
                row=row, column=0, sticky="w", padx=(0, 16), pady=5)
            ttk.Label(body, text=str(value), wraplength=420).grid(
                row=row, column=1, sticky="w", pady=5)
            row += 1
        variables, controls = {}, []
        for name, label, value, choices in fields:
            ttk.Label(body, text=label).grid(row=row, column=0, sticky="w",
                                            padx=(0, 16), pady=5)
            variable = tk.StringVar(dialog, value=value)
            if choices:
                control = ttk.Combobox(body, textvariable=variable, values=choices,
                                       state="readonly", width=42)
            else:
                control = ttk.Entry(body, textvariable=variable, width=45)
            control.grid(row=row, column=1, sticky="ew", pady=5)
            variables[name] = variable
            controls.append(control)
            row += 1
        error_text = tk.StringVar(dialog, value="")
        ttk.Label(body, textvariable=error_text, style="Error.TLabel", wraplength=480).grid(
            row=row, column=0, columnspan=2, sticky="w", pady=(8, 0))
        buttons = ttk.Frame(body)
        buttons.grid(row=row + 1, column=0, columnspan=2, sticky="e", pady=(14, 0))
        cancel = ttk.Button(buttons, text="Cancel", command=dialog.destroy)
        cancel.pack(side="right", padx=(6, 0))
        submit_button = ttk.Button(buttons, text=submit_text, style="Primary.TButton")
        submit_button.pack(side="right")

        def finish_success(callback, result):
            dialog.destroy()
            callback(result)

        def finish_error(error):
            error_text.set(str(error))
            submit_button.state(["!disabled"])
            cancel.state(["!disabled"])
            for control in controls:
                control.state(["!disabled", "readonly"] if isinstance(control, ttk.Combobox)
                              else ["!disabled"])
            dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)

        def dispatch():
            values = {name: variable.get() for name, variable in variables.items()}
            error_text.set("")
            submit_button.state(["disabled"])
            cancel.state(["disabled"])
            for control in controls:
                control.state(["disabled"])
            dialog.protocol("WM_DELETE_WINDOW", lambda: None)
            try:
                submit(values,
                       lambda callback, result: finish_success(callback, result),
                       finish_error)
            except Exception as exc:
                finish_error(exc)

        submit_button.configure(command=dispatch)
        dialog.bind("<Return>", lambda event: dispatch()
                    if not submit_button.instate(["disabled"]) else None)
        dialog.bind("<Escape>", lambda event: dialog.destroy()
                    if not cancel.instate(["disabled"]) else None)
        if controls:
            controls[0].focus_set()
        return dialog

    def new_client(self):
        def show():
            fields = (
                ("client_number", "Permanent client number", "", ()),
                ("client_code", "Client code", "", ()),
                ("display_name", "Client name", "", ()),
                ("entity_type", "Entity type", "Homeowners association",
                 ("Homeowners association", "Individual", "Corporation",
                  "S corporation", "Partnership", "Tax-exempt organization", "Trust / estate")),
            )

            def submit(values, done, failed):
                self._job("new_client", {"values": values},
                          lambda result: done(self._client_created, result), failed)

            self._form_dialog("New synthetic client", fields, "Create client", submit,
                              readonly=(("Workspace", str(self.workspace)),))
        self._flush_then(show)

    def _client_created(self, record):
        self._remember(record)
        self._render_clients()
        self._read_context(record["path"])

    def edit_client(self):
        if self.current_client is None:
            return

        def show():
            client = self.current_client
            fields = tuple((name, label, client.get(name, ""), ())
                           for name, label in (("client_code", "Client code"),
                                               ("display_name", "Client name"),
                                               ("preparer", "Preparer"), ("reviewer", "Reviewer")))

            def submitted(record):
                self.current_client = record["client"]
                self._remember(record)
                self._render_clients()
                self._update_header()
                self._set_status("Client details saved.")

            def submit(values, done, failed):
                self._job("update_client", {"path": self.current_path,
                                            "changes": client_changes(client, values)},
                          lambda result: done(submitted, result), failed)

            self._form_dialog("Client details", fields, "Save details", submit,
                              readonly=(("Permanent number", client["client_number"]),
                                        ("Permanent identity", client["client_id"]),
                                        ("Entity type", client["entity_type"])))
        self._flush_then(show)

    def add_year(self):
        if self.current_path is None:
            return

        def show():
            default_form = self.session.context.form if self.session.context else "1120-H"
            fields = (("year", "Tax year", "2024", ()),
                      ("form", "Return type", default_form, _FORMS))

            def submit(values, done, failed):
                try:
                    year = int(values["year"].strip())
                except ValueError:
                    raise ValueError("Enter a whole tax year from 2010 through 9999.") from None
                if year < 2010 or year > 9999 or not values["year"].strip().isdigit():
                    raise ValueError("Enter a whole tax year from 2010 through 9999.")
                self._job("new_year", {"path": self.current_path, "year": year,
                                      "form": values["form"]},
                          lambda result: done(self._context_loaded, result), failed)

            self._form_dialog("Add tax year", fields, "Create blank draft", submit,
                              readonly=(("Coverage", "2024 and 2025 Form 1120-H have reviewed calculation packages; filing is blocked."),))
        self._flush_then(show)

    def _pending_transfers(self):
        history = self.session.data.get("_transfer_history", [])
        if type(history) is not list:
            return []
        return [(index, item) for index, item in enumerate(history)
                if type(item) is dict and item.get("requires_confirmation") is True]

    def transfer_identity(self):
        if self.session.context is None:
            return

        def show():
            target = self.session.context.tax_year
            record = self.clients.get(str(Path(self.current_path).absolute()).casefold(), {})
            years = [str(year) for year in record.get("years", []) if year != target]
            if not years:
                messagebox.showinfo("Transfer identification",
                                    "Add another tax year before transferring identification.",
                                    parent=self.root)
                return
            fields = (("source_year", "Source tax year", years[-1], tuple(years)),)

            def transferred(snapshot):
                self._replace_current_snapshot(snapshot)
                self._set_status("Identification copied. Review the copied fields before confirming.")
                self.review_identity()

            def submit(values, done, failed):
                self._job("transfer",
                          {"path": self.current_path, "source_year": int(values["source_year"]),
                           "target_year": target, "expected_revision": self.session.revision},
                          lambda result: done(transferred, result), failed)

            self._form_dialog(
                "Transfer stable identification", fields, "Transfer identification", submit,
                readonly=(("Target year", target),
                          ("Scope", "Only missing name, entity, address, and contact fields are copied. "
                           "Existing target values and financial inputs are preserved.")))
        self._flush_then(show)

    def _replace_current_snapshot(self, snapshot):
        context = self.session.context
        self.session.load(context.client_path, context.tax_year, context.form, snapshot)
        self._update_header()
        self._build_inputs()
        self.revision_text.set(f"Revision {self.session.revision}")
        self._queue_calculation()

    def review_identity(self):
        if self.session.context is None:
            return

        def show():
            pending = self._pending_transfers()
            if not pending:
                return
            index, record = pending[-1]
            data = self.session.data
            lines = [f"Source year: {record.get('source_year')}",
                     f"Target year: {self.session.context.tax_year}",
                     f"Source revision: {record.get('source_revision')}", "",
                     "Copied identification fields"]
            for field in record.get("copied_fields", []):
                value = data
                for key in field.split("."):
                    value = value.get(key, "") if type(value) is dict else ""
                lines.append(field + ": " + str(value))
            if not record.get("copied_fields"):
                lines.append("(No missing identification fields were available to copy.)")
            conflicts = record.get("conflicting_fields", [])
            if conflicts:
                lines.extend(["", "Existing target values retained"] + list(conflicts))
            lines.extend(["", "Income, expenses, carryforwards, basis, elections, dependents, "
                          "assets, identifiers, and dates were not transferred.",
                          "", "Confirm only after reviewing these copied values for the target year."])

            def confirm(done, failed):
                self._job("confirm_transfer",
                          {"path": self.current_path, "year": self.session.context.tax_year,
                           "index": index, "expected_revision": self.session.revision},
                          lambda result: (self._replace_current_snapshot(result),
                                          self._set_status("Copied identification reviewed."), done()),
                          failed)

            self._text_dialog("Review copied identification", "\n".join(lines),
                              primary=("Confirm reviewed", confirm))
        self._flush_then(show)

    def backup(self):
        if self.current_path is None:
            return

        def choose():
            stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            initial = Path(self.current_path).stem + "-backup-" + stamp + ".taxora"
            destination = filedialog.asksaveasfilename(
                parent=self.root, title="Create consistent client backup",
                initialdir=self.workspace, initialfile=initial, defaultextension=".taxora",
                filetypes=(("Taxora client", "*.taxora"),), confirmoverwrite=False)
            if destination:
                self._set_status("Creating client backup...")
                self._job("backup", {"path": self.current_path, "destination": destination},
                          lambda result: self._backup_created(result))
        self._flush_then(choose)

    def _backup_created(self, destination):
        self._set_status("Backup created: " + str(destination))
        messagebox.showinfo("Client backup created", str(destination), parent=self.root)

    def history(self):
        if self.session.context is None:
            return
        self._flush_then(lambda: self._job(
            "history", {"path": self.current_path, "year": self.session.context.tax_year},
            self._show_history))

    def _show_history(self, snapshots):
        dialog = tk.Toplevel(self.root)
        dialog.title("Revision history")
        dialog.transient(self.root)
        dialog.geometry("840x620")
        dialog.minsize(680, 440)
        dialog.configure(background=self.palette.background)
        dialog.columnconfigure(0, weight=1)
        dialog.rowconfigure(1, weight=1)
        dialog.rowconfigure(2, weight=2)
        ttk.Label(dialog, text=f"{self.current_client['display_name']} | "
                  f"{self.session.context.tax_year}", style="Heading.TLabel",
                  padding=(14, 12)).grid(row=0, column=0, columnspan=2, sticky="w")
        tree = ttk.Treeview(dialog, columns=("revision", "saved", "digest"),
                            show="headings", selectmode="browse", height=7)
        for column, title, width in (("revision", "Revision", 85), ("saved", "Saved (UTC)", 220),
                                     ("digest", "Snapshot SHA-256", 450)):
            tree.heading(column, text=title)
            tree.column(column, width=width, minwidth=70, stretch=column == "digest")
        tree.grid(row=1, column=0, sticky="nsew", padx=(14, 0))
        scroll = ttk.Scrollbar(dialog, orient="vertical", command=tree.yview)
        scroll.grid(row=1, column=1, sticky="ns", padx=(0, 14))
        tree.configure(yscrollcommand=scroll.set)
        text = tk.Text(dialog, wrap="word", font=("Segoe UI", 10), padx=12, pady=12,
                       background=self.palette.surface, foreground=self.palette.text,
                       borderwidth=0, highlightthickness=0, state="disabled")
        text.grid(row=2, column=0, sticky="nsew", padx=(14, 0), pady=12)
        text_scroll = ttk.Scrollbar(dialog, orient="vertical", command=text.yview)
        text_scroll.grid(row=2, column=1, sticky="ns", padx=(0, 14), pady=12)
        text.configure(yscrollcommand=text_scroll.set)
        by_id = {}
        for index, snapshot in enumerate(snapshots):
            node = str(index)
            tree.insert("", "end", iid=node,
                        values=(snapshot["revision"], snapshot["saved_at"], snapshot["digest"]))
            by_id[node] = snapshot

        def selected(event=None):
            selection = tree.selection()
            if not selection:
                return
            node = selection[0]
            snapshot = by_id[node]
            data = snapshot["data"]
            inputs = data.get("inputs", {})
            sources = data.get("input_sources", {})
            prior = snapshots[int(node) - 1]["data"].get("inputs", {}) if int(node) else {}
            lines = [f"Revision {snapshot['revision']} | {snapshot['saved_at']}", "",
                     "Inputs and source references"]
            for field, value in inputs.items():
                marker = " (changed)" if field not in prior or prior[field] != value else ""
                lines.append(self._field_label(field) + ": " + str(value) + marker)
                if field in sources:
                    lines.append("  Source: " + str(sources[field]))
            for field in prior.keys() - inputs.keys():
                lines.append(self._field_label(field) + ": cleared")
            if not inputs:
                lines.append("(No entered inputs.)")
            if data.get("identity"):
                lines.extend(["", "Identification",
                              json.dumps(data["identity"], indent=2, ensure_ascii=False)])
            calculation = data.get("_calculation", {})
            if type(calculation) is dict and calculation.get("package_version"):
                lines.extend(["", "Calculation package: " + str(calculation["package_version"]),
                              "Inputs SHA-256: " + str(calculation.get("input_digest", ""))])
            other = [key for key in data if key not in ("form", "inputs", "input_sources",
                                                        "identity", "_calculation")]
            if other:
                lines.extend(["", "Additional saved sections: " + ", ".join(other)])
            lines.extend(["", "Snapshot SHA-256: " + snapshot["digest"]])
            text.configure(state="normal")
            text.delete("1.0", "end")
            text.insert("end", "\n".join(lines))
            text.configure(state="disabled")

        tree.bind("<<TreeviewSelect>>", selected)
        ttk.Button(dialog, text="Close", command=dialog.destroy).grid(
            row=3, column=0, columnspan=2, sticky="e", padx=14, pady=(0, 12))
        if snapshots:
            tree.selection_set(str(len(snapshots) - 1))
            tree.see(str(len(snapshots) - 1))
        dialog.bind("<Escape>", lambda event: dialog.destroy())
        dialog.grab_set()

    def _text_dialog(self, title, content, *, primary=None):
        dialog = tk.Toplevel(self.root)
        dialog.title(title)
        dialog.transient(self.root)
        dialog.geometry("780x560")
        dialog.minsize(580, 400)
        dialog.configure(background=self.palette.background)
        dialog.columnconfigure(0, weight=1)
        dialog.rowconfigure(0, weight=1)
        text = tk.Text(dialog, wrap="word", font=("Segoe UI", 10), padx=14, pady=14,
                       background=self.palette.surface, foreground=self.palette.text,
                       borderwidth=0, highlightthickness=0)
        text.grid(row=0, column=0, sticky="nsew", padx=(12, 0), pady=(12, 0))
        scroll = ttk.Scrollbar(dialog, orient="vertical", command=text.yview)
        scroll.grid(row=0, column=1, sticky="ns", padx=(0, 12), pady=(12, 0))
        text.configure(yscrollcommand=scroll.set)
        text.insert("1.0", content)
        text.configure(state="disabled")
        error_text = tk.StringVar(dialog, value="")
        ttk.Label(dialog, textvariable=error_text, style="Error.TLabel", wraplength=700).grid(
            row=1, column=0, columnspan=2, sticky="w", padx=12)
        buttons = ttk.Frame(dialog, padding=12)
        buttons.grid(row=2, column=0, columnspan=2, sticky="e")
        close = ttk.Button(buttons, text="Close", command=dialog.destroy)
        close.pack(side="right", padx=(6, 0))
        if primary is not None:
            label, action = primary
            button = ttk.Button(buttons, text=label, style="Primary.TButton")
            button.pack(side="right")

            def failed(error):
                error_text.set(str(error))
                button.state(["!disabled"])
                close.state(["!disabled"])
                dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)

            def confirm():
                button.state(["disabled"])
                close.state(["disabled"])
                dialog.protocol("WM_DELETE_WINDOW", lambda: None)
                try:
                    action(dialog.destroy, failed)
                except Exception as exc:
                    failed(exc)

            button.configure(command=confirm)
        dialog.bind("<Escape>", lambda event: dialog.destroy()
                    if not close.instate(["disabled"]) else None)
        dialog.grab_set()
        return dialog

    def request_close(self):
        if self._closing:
            return
        if self._busy_context:
            self._pending_action = self._shutdown
            self._set_status("Waiting for the client file before closing...")
            return
        self._flush_then(self._shutdown)

    def _shutdown(self):
        if not self.session.can_navigate:
            raise RuntimeError("Pending edits must be saved before closing the window.")
        self._closing = True
        self._set_status("Closing client file...")
        self.calculator.close()
        self._job("close", {}, lambda _: self._finish_close(),
                  lambda error: self._finish_close(error))

    def _finish_close(self, error=None):
        if error is not None:
            messagebox.showerror("Client file close", str(error), parent=self.root)
        self._closed = True
        self.root.destroy()


def launch(workspace: Path, demo: bool = False, *, store_opener=ClientStore,
           store_creator=ClientStore.create):
    """Open the native workspace with an explicit storage provider.

    The default remains the synthetic plaintext store for development. Callers
    handling protected data must supply an opener and creator such as those
    returned by ``taxora.encrypted_storage.password_store_provider``.
    """
    root = tk.Tk()
    TaxoraApp(root, Path(workspace), demo=demo, store_opener=store_opener,
              store_creator=store_creator)
    root.mainloop()


def launch_encrypted(workspace: Path, password: str, demo: bool = False):
    """Launch the desktop app with password-encrypted client files."""
    from ..encrypted_storage import password_store_provider
    opener, creator = password_store_provider(password)
    return launch(workspace, demo=demo, store_opener=opener, store_creator=creator)


def launch_encrypted_prompt(workspace: Path, demo: bool = False):
    """Prompt for an encryption password, then launch an encrypted session."""
    from tkinter import simpledialog
    password = simpledialog.askstring("Taxora encrypted workspace",
                                      "Enter the client-file password:", show="*")
    if password is None:
        raise ValueError("Encrypted workspace launch was cancelled.")
    return launch_encrypted(workspace, password, demo=demo)
