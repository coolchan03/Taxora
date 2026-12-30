"""Calendar-year review copy on the pinned IRS Form 1120-H (2025)."""
import json
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re
import textwrap

from pypdf import PdfReader, PdfWriter
from pypdf.generic import ArrayObject, DecodedStreamObject, DictionaryObject, NameObject, NumberObject

from .hoa_income_classification import IncomeItem
from .corporate_filing import _stamped_page, mail_problems
from .diagnostics import refuse
from .filing_approval import signed
from . import (form1118, form1118_schedule_k_pdf, form2439, form4136, form8826,
               hoa_3800, hoa_passive_8810, hoa_form8611)
from .hoa_credit_support import CREDIT_FORMS, line21_credit_support, line22_recapture_support
from .hoa_screen import build_view
from .hoa_payments import settle
from .hoa_statements import append_statements, append_table, reconcile
from . import corporate_4562, corporate_4797, corporate_schedule_d
from .money import money
from .rules import calculate
from .reference_files import reference_path
from .source_registry import require_verified

_FORM_SOURCE = require_verified("f1120h", 2025)
FORM = reference_path("federal", "irs", "2025", "f1120h--2025.pdf")
PIN = _FORM_SOURCE.sha256
TYPES = ("condominium", "residential", "timeshare")
INCOME = ("dividends", "interest", "rents", "royalties", "capital_gain", "gain_4797", "other_income")
EXPENSES = ("wages", "repairs", "rent_expense", "taxes", "interest_expense", "depreciation", "other_deductions")
PAYMENTS = ("prior_overpayment", "estimated_payments", "extension_payment", "capital_gain_credit",
            "fuel_credit", "elective_payment")


def _draw_selected_boxes(page, prefixes=("c1_5[", "c1_11[")):
    """Avoid depending on a viewer's ZapfDingbats substitution for printed checks."""
    for ref in page["/Annots"]:
        widget = ref.get_object()
        if not widget.get("/T", "").startswith(prefixes):
            continue
        state = widget.get("/AS", "/Off")
        if state == "/Off":
            continue
        mark = DecodedStreamObject()
        mark[NameObject("/Type")] = NameObject("/XObject")
        mark[NameObject("/Subtype")] = NameObject("/Form")
        mark[NameObject("/BBox")] = ArrayObject(map(NumberObject, (0, 0, 8, 8)))
        mark.set_data(b"q 0 G 1.2 w 1 J 1 j 1.2 4 m 3.2 1.7 l 6.8 6.5 l S Q")
        widget["/AP"]["/N"][NameObject(state)] = mark


def _print_withholding(page, amount):
    """i1120h--2025.pdf p. 8, blank right-hand column above 23g."""
    if not amount:
        return
    if len(str(amount)) > 14:
        raise refuse("Form 1120-H", "23g", "Backup withholding exceeds printable space.",
                     "Check the backup withholding amount; the printed box holds up to 14 characters.")
    fonts = page["/Resources"]["/Font"]
    fonts[NameObject("/HoaNote")] = DictionaryObject({
        NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"),
        NameObject("/BaseFont"): NameObject("/Helvetica")})
    content = page.get_contents()
    note = f"q 0 g BT /HoaNote 7 Tf 506 280 Td (Backup Withholding) Tj 0 -11 Td ({amount}) Tj ET Q"
    content.set_data(content.get_data() + b"\n" + note.encode("ascii"))
    page.replace_contents(content)


def _print_recapture(page, notes):
    """i1120h--2025.pdf p. 7. Print vertically in the right margin beside line 22."""
    if not notes:
        return
    fonts = page["/Resources"]["/Font"]
    fonts[NameObject("/Recapture")] = DictionaryObject({
        NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"),
        NameObject("/BaseFont"): NameObject("/Courier")})
    content = page.get_contents()
    commands = ["q BT /Recapture 7 Tf 0 g"]
    for index, note in enumerate(notes):
        x = 584 + index * 7
        y = 318 - len(note) * 2.1
        commands.append(f"0 1 -1 0 {x} {y} Tm <{note.encode('ascii').hex()}> Tj")
    commands.append("ET Q")
    content.set_data(content.get_data() + b"\n" + "\n".join(commands).encode("ascii"))
    page.replace_contents(content)


def refund_fields(line25, direction):
    """2025 i1120h, lines 26a-e. A deposit is optional even with a refund."""
    balance = money(line25)
    if not balance:
        if direction is not None:
            raise refuse("Form 1120-H", "26", "Line 26 requires an overpayment on line 25.",
                         "Enter line 26 credit, refund or deposit only when line 25 shows an overpayment.")
        return {}
    if not isinstance(direction, dict) or set(direction) not in (
            {"credit", "refund"}, {"credit", "refund", "deposit"}):
        raise refuse("Form 1120-H", "26", "Specify line 26 credit and refund amounts.",
                     "Give an object with credit and refund amounts, plus optional deposit details.")
    credit, refund = money(direction["credit"]), money(direction["refund"])
    if min(credit, refund) < 0 or credit + refund != balance:
        raise refuse("Form 1120-H", "26", "Lines 26a and 26b must be nonnegative and total line 25.",
                     "Make line 26a and line 26b zero or positive and add them to line 25.")
    fields = {"f1_48[0]": str(credit), "f1_49[0]": str(refund)}
    if "deposit" not in direction:
        return fields
    bank = direction["deposit"]
    required = {"routing", "account", "kind", "domestic_institution", "ein_received"}
    if not refund or not isinstance(bank, dict) or set(bank) != required:
        raise refuse("Form 1120-H", "26", "Direct deposit requires a refund and complete bank details.",
                     "Give a refund and routing, account, kind, domestic_institution and ein_received.")
    if bank["domestic_institution"] is not True or bank["ein_received"] is not True:
        raise refuse("Form 1120-H", "26",
                     "Direct deposit requires a domestic financial institution and an issued EIN.",
                     "Use a domestic bank and an EIN already issued to the association.")
    routing, account = bank["routing"], bank["account"]
    if not isinstance(routing, str) or not re.fullmatch(r"(?:0[1-9]|1[0-2]|2[1-9]|3[0-2])[0-9]{7}", routing):
        raise refuse("Form 1120-H", "26c", "Invalid routing number on line 26c.",
                     "Enter the 9-digit bank routing number.")
    if bank["kind"] not in ("checking", "savings"):
        raise refuse("Form 1120-H", "26d", "Choose checking or savings on line 26d.",
                     "Set the account kind to checking or savings.")
    if not isinstance(account, str) or not re.fullmatch(r"[A-Za-z0-9-]{1,17}", account) or not account.strip("-"):
        raise refuse("Form 1120-H", "26e", "Invalid account number on line 26e.",
                     "Enter 1 to 17 letters, digits or dashes for the account number.")
    index = int(bank["kind"] == "savings")
    fields.update({"f1_51[0]": routing, f"c1_11[{index}]": f"/{index+1}", "f1_52[0]": account})
    return fields


def prepare(*, inputs, items, expenditures, qualifying_expenditures, tax_exempt_interest,
            identity, overpayment=None, statements=None, schedule_d=None,
            eligibility=None, form_4797=None, form_4562=None, credit_rows=None, recapture_rows=None,
            form_3800=None, carryovers_3800=None, form_8810=None, form_8826=None,
            form_4136=None, form_2439=None, form_8611=None, form_1118=None):
    """Run every check behind the review copy and return what it prints.

    Eligibility, qualification, the line calculation, attachments and payments are
    checked here; nothing here needs the official PDF template.
    """
    kind = inputs["association_type"]
    # i1120h--2025.pdf p. 2, Definitions. Filing itself makes the election.
    if (not isinstance(eligibility, dict) or eligibility.get("type_confirmed") != kind
            or kind not in TYPES or eligibility.get("no_private_profit") is not True
            or eligibility.get("elect_528") is not True):
        raise refuse("Form 1120-H", "eligibility",
                     "Confirm association eligibility, earnings restrictions and election intent.",
                     "Confirm the association type, that no private profit applies and the section 528 election.")
    classified = [IncomeItem(**row) for row in items]
    view = build_view(kind, classified, expenditures, qualifying_expenditures)
    if view.status != "qualifies":
        raise refuse("Form 1120-H", "Qualification",
                     "HOA qualification failed. Review income and expenditure tests.",
                     "Review the Qualification worksheet and correct the income or expenditure classification.")
    result = calculate(2025, "1120-H", inputs)
    lines = result.lines
    checked = reconcile(inputs, statements)
    supported = set(checked)
    fuel = None
    attachments = {}
    if form_4136 is not None or money(inputs["fuel_credit"]):
        fuel = form4136.compute(form_4136)
        if fuel[0]["total"] != money(inputs["fuel_credit"]):
            raise refuse("Form 4136", "17", f"Form 4136 line 17 ({fuel[0]['total']}) must match line 23e.",
                         "Match Form 4136 line 17 to Form 1120-H line 23e, or correct the fuel credit.")
        supported.add("fuel_credit")
        attachments["Form 4136"] = True
    foreign_credit = form1118.compute(form_1118) if form_1118 is not None else None
    if foreign_credit is not None:
        if credit_rows is None:
            credit_rows = []
        elif type(credit_rows) is not list:
            raise refuse("Form 1120-H", "21", "Form 1120-H line 21 credit rows must be a list.",
                         "Give credit_rows as a list of reviewed credit rows.")
        else:
            credit_rows = list(credit_rows)
        if any(type(row) is dict and row.get("form") == "1118" for row in credit_rows):
            raise refuse("Form 1120-H", "21",
                         "Use the computed Form 1118 summary once; do not duplicate it in credit_rows.",
                         "Remove the Form 1118 row from credit_rows; the computed summary is added once.")
        credit_rows.append(dict(form="1118", amount=str(foreign_credit["part_iii_line10"]),
                                source_id="form1118-2025-summary", reviewed=True))
    access = form8826.compute(form_8826) if form_8826 is not None else None
    if access and form_3800 is None and carryovers_3800 is None:
        # For a single direct credit, Part II determines the entire applied amount.
        from .form3800 import form3800_limit
        foreign = 0
        if credit_rows is not None and credit_rows != []:
            reviewed = line21_credit_support(entered_line21=inputs["tax_credits"], rows=credit_rows)
            foreign = reviewed["by_form"].get(CREDIT_FORMS["1118"], 0)
        limit = form3800_limit(regular_tax=lines["line20"], amt=0, tmt=0, other_10b=0,
                               ftc=str(foreign),
                               credits=str(access[8]))
        form_3800 = [dict(line="1e", amount=str(access[8]), applied=limit["allowed"], reviewed=True)]
        if (credit_rows is None or credit_rows == []) and money(limit["allowed"]):
            credit_rows = [dict(form="3800", amount=limit["allowed"], source_id="Form 8826", reviewed=True)]
    credits = line21_credit_support(entered_line21=inputs["tax_credits"],
                                    rows=[] if credit_rows is None else credit_rows)
    recapture_rows = [] if recapture_rows is None else list(recapture_rows)
    lihtc_8611 = []
    if form_8611 is not None:
        if type(form_8611) is not list or not form_8611:
            raise refuse("Form 8611", "workpapers",
                         "Form 8611 requires a nonempty list of reviewed building workpapers.",
                         "Give form_8611 as a list with at least one reviewed building workpaper.")
        seen_buildings = set()
        for workpaper in form_8611:
            computed = hoa_form8611.compute(workpaper)
            if computed["building_id"] in seen_buildings:
                raise refuse("Form 8611", "building_id",
                             "Each Form 8611 workpaper must identify a different building.",
                             "Give each Form 8611 workpaper its own building_id.")
            seen_buildings.add(computed["building_id"])
            if any(row.get("kind") == "LIHTC" and row.get("support_form") == "8611"
                   for row in recapture_rows if type(row) is dict):
                raise refuse("Form 1120-H", "22",
                             "Do not duplicate computed Form 8611 recapture in manual line 22 rows.",
                             "Remove the manual Form 8611 recapture row; it is added from the workpaper.")
            amount = computed["lines"][14]
            if amount:
                recapture_rows.append(dict(kind="LIHTC", support_form="8611", amount=str(amount),
                                           source_id=computed["building_id"], reviewed=True))
            lihtc_8611.append(computed)
    recapture = line22_recapture_support(entered_recapture=inputs["credit_recapture"], rows=recapture_rows)
    if lihtc_8611:
        attachments["Form 8611"] = True
    if credits["line21"] > money(lines["line20"]):
        raise refuse("Form 1120-H", "21",
                     "Line 21 credits exceed line 20 tax. Review the allowable credits.",
                     "Reduce line 21 credits to line 20 tax or correct the credit support.")
    supported.update(("tax_credits", "credit_recapture"))
    support = [f"{label} {amount:.2f}" for label, amount in credits["by_form"].items()]
    support.extend(recapture["notations"])
    missing = sorted(set(credits["attachments"] + recapture["attachments"]))
    business = None
    passive_8810 = None
    histories = []
    if form_8810 is not None:
        required_8810 = {"corporation_type", "activities", "net_active_income",
                         "nonpassive_credits", "disposition_loss", "credits", "reviewed"}
        optional_8810 = {"basis_election", "loss_carryforward_bundle",
                         "credit_carryforward_bundle"}
        if (type(form_8810) is not dict
                or not required_8810 <= set(form_8810)
                or set(form_8810) - required_8810 - optional_8810
                or form_8810["reviewed"] is not True):
            raise refuse("Form 8810", "workpaper",
                         "Provide reviewed Form 8810 income, credit and activity detail.",
                         "Give the required reviewed Form 8810 income, credit and activity fields.")
        passive_rows = form_8810["credits"]
        if type(passive_rows) is not list:
            raise refuse("Form 8810", "credits", "Form 8810 credits must be reviewed activity rows.",
                         "Give Form 8810 credits as a list of reviewed activity rows.")
        activity_inputs = form_8810["activities"]
        if "loss_carryforward_bundle" in form_8810:
            activity_inputs = hoa_passive_8810.apply_loss_carryforward_bundle(
                form_8810["loss_carryforward_bundle"], activity_inputs, 2025)
        if "credit_carryforward_bundle" in form_8810:
            passive_rows = hoa_passive_8810.apply_credit_carryforward_bundle(
                form_8810["credit_carryforward_bundle"], activity_inputs, passive_rows, 2025)
        worksheets_8810 = hoa_passive_8810.compute_worksheets(activity_inputs)
        current_passive = sum((money(str(row.get("amount", 0))) for row in passive_rows
                               if type(row) is dict and row.get("origin_year") == 2025), money(0))
        prior_passive = sum((money(str(row.get("amount", 0))) for row in passive_rows
                             if type(row) is dict and type(row.get("origin_year")) is int
                             and row["origin_year"] < 2025), money(0))
        passive_8810 = hoa_passive_8810.compute(
            association_type=kind, corporation_type=form_8810["corporation_type"],
            taxable_income=lines["line19"], tax_before_credits=lines["line20"],
            net_passive_income=worksheets_8810["totals"]["line1d"],
            net_active_income=form_8810["net_active_income"],
            nonpassive_credits=form_8810["nonpassive_credits"],
            current_passive_credits=current_passive, prior_unallowed_credits=prior_passive,
            disposition_loss=form_8810["disposition_loss"],
            current_passive_income=worksheets_8810["totals"]["line1a"],
            current_passive_deductions=worksheets_8810["totals"]["line1b"],
            prior_unallowed_losses=worksheets_8810["totals"]["line1c"])
        passive_8810["worksheets"] = worksheets_8810
        passive_8810["loss_worksheets"] = hoa_passive_8810.allocate_loss_worksheets(
            worksheets_8810, passive_8810["line3"])
        passive_8810["loss_carryforward_bundle"] = hoa_passive_8810.build_loss_carryforward_bundle(
            passive_8810["loss_worksheets"], source_year=2025)
        passive_8810["allocation"] = hoa_passive_8810.allocate_credits(passive_8810, passive_rows)
        derived_passive_history_rows = hoa_3800.passive_carryovers_from_8810(passive_8810["allocation"])
        derived_passive_carryovers = hoa_3800.combine_passive_carryovers(derived_passive_history_rows)
        election = None
        if "basis_election" in form_8810:
            passive_8810["basis_election"] = hoa_passive_8810.validate_basis_election(
                form_8810["basis_election"], passive_8810["allocation"])
            election = passive_8810["basis_election"]
            support.append(
                f"Form 8810 basis election {election['activity_id'][:16]}: "
                f"basis +{election['amount']:.2f}; activity credit carryforward "
                f"{election['remaining_activity_credit_carryforward']:.2f}")
        passive_8810["credit_carryforward_bundle"] = (
            hoa_passive_8810.build_credit_carryforward_bundle(
                passive_8810["allocation"], source_year=2025, basis_election=election))
        if form_3800 is None:
            raise refuse("Form 8810", "Worksheet 6",
                         "Form 8810 passive credits require reviewed Form 3800 Part III detail.",
                         "Add the reviewed Form 3800 Part III credit rows.")
        if type(form_3800) is not list or any(type(row) is not dict for row in form_3800):
            raise refuse("Form 8810", "Worksheet 6",
                         "Form 8810 requires reviewed Form 3800 Part III detail rows.",
                         "Give Form 3800 Part III detail as a list of reviewed rows.")
        allowed_by_report = {"3": money(0), "24": money(0), "33": money(0)}
        for vintage in passive_8810["allocation"]["vintages"]:
            if vintage["origin_year"] == 2025:
                allowed_by_report[vintage["report_line"]] += vintage["allowed"]
        supplied_by_report = {"3": money(0), "24": money(0), "33": money(0)}
        for row in form_3800:
            passive_fields = {"passive", "passive_allowed", "passive_report_line"}
            if set(row) & passive_fields and not passive_fields.issubset(row):
                raise refuse("Form 3800", "Part III",
                             "Form 3800 passive credit needs its before-limit, allowed and destination amounts.",
                             "Give passive, passive_allowed and passive_report_line together.")
            if passive_fields.issubset(row):
                if row["passive_report_line"] not in supplied_by_report:
                    raise refuse("Form 3800", "Part III",
                                 "Form 3800 passive credit has an unsupported destination line.",
                                 "Use destination line 3, 24 or 33.")
                supplied_by_report[row["passive_report_line"]] += money(row["passive_allowed"])
        if allowed_by_report != supplied_by_report:
            raise refuse("Form 8810", "Worksheet 6",
                         "Form 8810 Worksheet 6 allowed amounts must match Form 3800 passive destination lines.",
                         "Match the Form 3800 passive destination amounts to Worksheet 6.")
        for vintage in passive_8810["allocation"]["vintages"]:
            support.append(
                f"Form 8810 Worksheet 6 {vintage['activity_id']} / Form 3800 line "
                f"{vintage['report_line']} / origin {vintage['origin_year']}: "
                f"allowed {vintage['allowed']:.2f}, unallowed carryforward {vintage['unallowed']:.2f}")
        attachments["Form 8810"] = True
    if form_3800 is not None or carryovers_3800 is not None or (passive_8810 and derived_passive_carryovers):
        combined_carryovers = list(carryovers_3800 or []) + (derived_passive_carryovers if passive_8810 else [])
        business, sources, unused = hoa_3800.compute(
            [] if form_3800 is None else form_3800, lines["line20"],
            credits["by_form"].get(CREDIT_FORMS["1118"], 0),
            credits["by_form"].get(CREDIT_FORMS["3800"], 0), elective_payment=inputs["elective_payment"],
            carryovers=combined_carryovers)
        if combined_carryovers:
            history_rows = list(carryovers_3800 or []) + (
                derived_passive_history_rows if passive_8810 else [])
            carryover_histories, absent = hoa_3800.history_statements(history_rows)
            histories.extend(carryover_histories)
            missing.extend(absent)
            support.append(f"Form 3800 Part IV previous credits applied {business[6][160]:.2f}, "
                           f"remaining for 2026 {business[6][162]:.2f}")
            support.append("Form 3800 Part IV and VI carryover detail attached; review source years, EINs, "
                           "passive limitation amounts and prior-year history.")
        supported.add("elective_payment")
        attachments["Form 3800"] = True
        if 168 in business[3]:
            support.append(f"Form 3800 gross election {business[3][168]:.2f}, net line 23f {business[3][170]:.2f}")
        missing = sorted((set(missing) - {"Form 3800"}) | set(sources))
        support.append(f"Form 3800 attached. Line 38 allowed credit {business[1][21]}")
        if unused:
            support.append(f"Review unused business credit for carryback or carryforward: {unused:.2f}")
    if access:
        if not access[8] or not business or business[2].get(45) != access[8]:
            raise refuse("Form 8826", "8",
                         f"Form 8826 line 8 ({access[8]:.2f}) must match a positive Form 3800 line 1e.",
                         "Match Form 8826 line 8 to Form 3800 line 1e, or correct the access credit.")
        missing.remove("Form 8826")
        support.append(f"Form 8826 attached. Exclude {access[6]:.2f} from deductions, basis and other credits.")
    depreciation = None
    if form_4562 is not None:
        depreciation = corporate_4562.prepare(form_4562)
        if depreciation[1] != money(inputs["depreciation"]):
            raise refuse("Form 4562", "22",
                         f"Form 4562 line 22 ({depreciation[1]}) must match Form 1120-H line 14.",
                         "Match Form 4562 line 22 to Form 1120-H line 14, or correct depreciation.")
        supported.add("depreciation")
    sales = None
    ordinary = transfer = losses = money(0)
    if form_4797 is not None or money(inputs["gain_4797"]):
        sales = corporate_4797.compute(form_4797)
        ordinary, transfer, losses = sales.ordinary, sales.capital, sales.losses
        if ordinary != money(inputs["gain_4797"]):
            raise refuse("Form 4797", "17",
                         "Form 4797 line 17 must match Form 1120-H line 6.",
                         "Match Form 4797 line 17 to Form 1120-H line 6, or correct the gain.")
        supported.add("gain_4797")
    gains = sum(money(item.amount) for item in classified if item.category == "equipment_gain")
    if gains != ordinary + transfer + losses:
        raise refuse("Form 4797", "Qualification",
                     "Classify Form 4797 equipment gains before losses in Qualification.",
                     "Classify each Form 4797 equipment gain and loss in the Qualification worksheet.")
    capital = None
    fund_gain = money(0)
    if form_2439 is not None or money(inputs["capital_gain_credit"]):
        fund_gain, paid = form2439.compute(form_2439, identity.get("ein"))
        if paid != money(inputs["capital_gain_credit"]):
            raise refuse("Form 2439", "box 2",
                         f"Form 2439 box 2 total ({paid}) must match line 23d.",
                         "Match the Form 2439 box 2 total to Form 1120-H line 23d.")
        attachments["Form 2439"] = True
        supported.add("capital_gain_credit")
    if sum(money(item.amount) for item in classified if item.category == "fund_gain") != fund_gain:
        raise refuse("Form 2439", "box 1a",
                     "Classify the full Form 2439 box 1a total in Qualification.",
                     "Classify the entire Form 2439 box 1a gain as fund_gain in Qualification.")
    if schedule_d is not None or money(inputs["capital_gain"]) or transfer or fund_gain:
        capital = corporate_schedule_d.compute(schedule_d, equipment_gain=transfer, undistributed=fund_gain)
        if capital["18"] != money(inputs["capital_gain"]):
            raise refuse("Schedule D", "18",
                         "Schedule D line 18 must match Form 1120-H line 5.",
                         "Match Schedule D line 18 to Form 1120-H line 5, or correct the capital gain.")
        supported.add("capital_gain")
        # Schedule D losses can absorb some or all of the line 11 transfer.
        losses += max(money(0), transfer + fund_gain - capital["18"])
    if any(d.code not in {"QUALIFICATION_NOT_VALIDATED", "COVERAGE_PARTIAL", "FILING_UNAVAILABLE"}
           for d in result.diagnostics
           if not (d.code == "UNSUPPORTED_ATTACHMENT" and len(d.fields) == 1 and d.fields[0] in supported)):
        raise refuse("Form 1120-H", "export", "Resolve HOA calculation diagnostics before export.",
                     "Open Problems and clear each blocker before exporting the review copy.")
    if money(view.nonexempt_income) != money(lines["line8"]) + losses:
        raise refuse("Form 1120-H", "8",
                     "Classified nonexempt income must match line 8 before Form 4797 losses.",
                     "Classify every nonexempt income item so the total matches line 8 before Form 4797 losses.")
    settlement, findings = settle(
        line22=lines["line22"], line23a=inputs["prior_overpayment"], estimated=inputs["estimated_payments"],
        line23c=inputs["extension_payment"], form2439=inputs["capital_gain_credit"],
        fuel4136=inputs["fuel_credit"], elective3800=inputs["elective_payment"],
        backup=inputs["backup_withholding"], attachments=attachments)
    if findings or any(money(lines[k]) != money(v) for k, v in settlement.items()):
        raise refuse("Form 1120-H", "23g-25",
                     "Review HOA payment support and reconcile lines 23g through 25.",
                     "Reconcile lines 23g through 25 with the payment support workpaper.")
    if money(tax_exempt_interest) < 0:
        raise refuse("Form 1120-H", "Item E", "Item E cannot be negative.",
                     "Enter the tax-exempt interest as zero or a positive amount.")
    def amounts(keys):
        return [inputs[key] for key in keys]

    values = [view.exempt_function_income, qualifying_expenditures, expenditures, tax_exempt_interest,
              *amounts(INCOME), lines["line8"], *amounts(EXPENSES),
              *(lines[f"line{i}"] for i in range(16, 21)), inputs["tax_credits"], lines["line22"],
              *amounts(PAYMENTS), lines["line23g"], lines["line24"], lines["line25"]]
    keys = ("name", "street", "suite", "city", "state", "country", "zip", "ein", "formed")
    if set(identity) != set(keys) or any(type(identity[k]) is not str or
            (k != "suite" and not identity[k].strip()) for k in keys):
        raise refuse("Form 1120-H", "Items A and B",
                     "Provide the association identity and address, including an optional blank suite.",
                     "Give name, street, optional suite, city, state, country, ZIP, EIN and date formed as text.")
    return {"kind": kind, "view": view, "lines": lines, "checked": checked, "capital": capital,
            "trace": result.trace, "sources": result.source_catalog,
            "credit_detail": support, "notations": recapture["notations"], "missing_forms": missing,
            "attachments": attachments,
            "business": business, "passive_8810": passive_8810, "histories": histories,
            "lihtc_8611": lihtc_8611,
            "access": access, "fuel": fuel, "funds": form_2439,
            "foreign_credit": foreign_credit,
            "sales": sales, "depreciation": depreciation, "values": values,
            "identity": {k: identity[k].strip() for k in keys}, "overpayment": overpayment,
            "backup_withholding": inputs["backup_withholding"]}


_MAILING = ("name", "street", "city", "state", "zip", "ein")


def digest_1120h(**kwargs):
    """SHA-256 of the entered return and the figures that print on it."""
    p = prepare(**kwargs)
    content = {"input": kwargs, "lines": p["lines"], "values": p["values"], "identity": p["identity"]}
    raw = json.dumps(content, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)
    return sha256(raw.encode("utf-8")).hexdigest()


def _check_mailable(p):
    """A filing copy holds page 1 only; anything that needs another page is refused."""
    missing = [name for name in _MAILING if not str(p["identity"].get(name, "")).strip()]
    if missing:
        raise refuse("Form 1120-H", "filing copy", "The return is missing: " + ", ".join(missing) + ".",
                     "Enter them under identity.")
    extra = sorted(set(p["attachments"]) | set(p["missing_forms"]))
    extra += [name for name, present in (("Schedule D", p["capital"] is not None), ("Form 2439", bool(p["funds"])),
                                         ("Form 1118", p["foreign_credit"] is not None)) if present]
    if extra:
        raise refuse("Form 1120-H", "filing copy",
                     "A filing copy is not available: the return needs " + ", ".join(extra) + ".",
                     "Attach and check those pages by hand, or wait until Taxora prints them.")


def approve_1120h(*, reviewer, date, digest, **kwargs):
    signed(reviewer, date)
    identity = kwargs.get("identity") if type(kwargs.get("identity")) is dict else {}
    bad = mail_problems(identity.get("name"), identity)
    if bad:
        raise refuse("Form 1120-H", "filing copy", "; ".join(bad) + ".", "Correct these entries under identity.")
    _check_mailable(prepare(**kwargs))
    if len(PdfReader(BytesIO(review_pdf(**kwargs))).pages) != 1:
        raise refuse("Form 1120-H", "filing copy",
                     "A filing copy is not available: the return needs supporting pages Taxora cannot yet print clean.",
                     "Attach and check those pages by hand.")
    if digest != digest_1120h(**kwargs):
        raise refuse("Form 1120-H", "filing copy", "The return has changed since it was reviewed.",
                     "Review the current draft and approve its digest.")
    return {"form": "1120h", "tax_year": 2025, "reviewer": reviewer.strip(), "date": date, "digest": digest}


def review_pdf(*, template=FORM, approval=None, **kwargs):
    """Fill items A-E and lines 1-26. Leave signatures blank.

    Without ``approval`` (from ``approve_1120h``) every page is stamped as a draft.
    """
    source = Path(template).read_bytes()
    if sha256(source).hexdigest() != PIN:
        raise refuse("Form 1120-H", "template", "Unexpected 2025 Form 1120-H template.",
                     "Use the pinned 2025 Form 1120-H PDF (f1120h--2025.pdf).")
    p = prepare(**kwargs)
    kind, lines, checked, values = p["kind"], p["lines"], p["checked"], p["values"]
    capital, sales, depreciation, identity = p["capital"], p["sales"], p["depreciation"], p["identity"]
    overpayment = p["overpayment"]
    keys = tuple(identity)
    fields = {f"f1_{i:02}[0]": identity[k] for i, k in enumerate(keys, 4)}
    if approval is None:
        fields["f1_04[0]"] = "DRAFT - NOT FOR FILING - " + fields["f1_04[0]"]
    else:
        if type(approval) is not dict or approval.get("form") != "1120h" or approval.get("tax_year") != 2025:
            raise refuse("Form 1120-H", "filing copy", "This is not an approval of this return.",
                         "Approve this return and pass that approval.")
        signed(approval.get("reviewer"), approval.get("date"))
        _check_mailable(p)
        if approval.get("digest") != digest_1120h(**kwargs):
            raise refuse("Form 1120-H", "filing copy", "The return has changed since it was approved.",
                         "Review it again and record a new approval.")
    fields.update({f"f1_{i:02}[0]": str(money(v)) for i, v in enumerate(values, 13)})
    index = TYPES.index(kind)
    fields.update(refund_fields(lines["line25"], overpayment))
    fields[f"c1_5[{index}]"] = f"/{index + 1}"
    writer = PdfWriter(clone_from=PdfReader(BytesIO(source)))
    writer.update_page_form_field_values(writer.pages[0], fields, auto_regenerate=False)
    _draw_selected_boxes(writer.pages[0])
    _print_withholding(writer.pages[0], money(p["backup_withholding"]))
    _print_recapture(writer.pages[0], p["notations"])
    if capital is not None:
        corporate_schedule_d.append_pdf(writer, FORM.parent, identity, capital)
        _draw_selected_boxes(writer.pages[-1], ("c1_1[",))
    if p["funds"]:
        form2439.append_pdf(writer, FORM.parent, identity, p["funds"], _draw_selected_boxes)
    if p["foreign_credit"] is not None:
        schedule_a = p["foreign_credit"].get("schedule_a")
        schedule_h = p["foreign_credit"].get("schedule_h_assets")
        schedule_h_part_iii = p["foreign_credit"].get("schedule_h_part_iii")
        schedule_h_schedule_a = p["foreign_credit"].get("schedule_h_schedule_a")
        if schedule_a is not None:
            from . import form1118_schedule_a_pdf
            form1118_schedule_a_pdf.append_pdf(writer, identity, schedule_a, schedule_h_schedule_a)
        if schedule_h is not None:
            from . import form1118_schedule_h_assets_pdf
            form1118_schedule_h_assets_pdf.append_pdf(writer, identity, schedule_h)
            h_rows = []
            for row in schedule_h["groups"]:
                allocation_label = ("foreign Schedule A" if row["code"] != "US"
                                    else "U.S. source residual")
                direct_interest_label = ("direct interest to Schedule A column 13(j)"
                                         if row["code"] != "US"
                                         else "U.S. source direct interest allocation")
                h_rows.append(
                    f"{row['code']}: nonfinancial assets {row['assets_nonfinancial']:.2f}; "
                    f"financial assets {row['assets_financial']:.2f}; "
                    f"nonfinancial interest {row['interest_nonfinancial']:.2f}; "
                    f"financial interest {row['interest_financial']:.2f}; "
                    f"stewardship {row['stewardship']:.2f}; "
                    f"industrial/investor damages {row['industrial_investor_damages']:.2f}; "
                    f"other asset-based {row['other_asset_based']:.2f}; "
                    f"section 245A deductions {row['section_245a_deductions']:.2f}; "
                    f"{allocation_label} non-245A allocation {row['other_non245a_deductions']:.2f}; "
                    f"{direct_interest_label} "
                    f"{row['direct_interest_non245a']:.2f}; "
                    f"source {row['source_id']}")
            h_rows.extend((f"Section 245A deductions, Schedule B line 8b adjustment: "
                           f"{schedule_h['schedule_b_line8b_adjustment']:.2f}",
                           ("Specific line 1c interest, Schedule H Part I, and unsupported Part III classes are not included."
                            if schedule_h_part_iii is not None else
                            "Specific line 1c interest and Schedule H Parts I and III are not included.")))
            append_table(writer, identity, "Form 1118 Schedule H Part II - asset apportionment",
                         "Reviewed asset and deduction allocation | USD", h_rows)
        if schedule_h_part_iii is not None:
            from . import form1118_schedule_h_part_iii_pdf
            form1118_schedule_h_part_iii_pdf.append_pdf(writer, schedule_h_part_iii)
            damages_rows = []
            for claim in schedule_h_part_iii["claims"]:
                allocations = ", ".join(f"{code}={amount:.2f}"
                                          for code, amount in sorted(claim["allocations_by_group"].items()))
                section_245a = ", ".join(
                    f"{code}={amount:.2f}" for code, amount in
                    sorted(claim["section_245a_allocations_by_group"].items()) if amount)
                label = ("officer compensation" if claim["claim_type"] == "officers_compensation"
                         else "product/service damages")
                damages_rows.append(
                    f"{claim['claim_id']}: {label}; {claim['income_class']}; "
                    f"deduction {claim['expense']:.2f}; "
                    f"group allocations {allocations}; class source {claim['gross_income_source_id']}; "
                    f"claim source {claim['source_id']}"
                    + (f"; section 245A allocations {section_245a}" if section_245a else ""))
            damages_rows.append(
                "Schedule A column 14 by category: " + ", ".join(
                    f"{code}={amount:.2f}" for code, amount in
                    sorted(schedule_h_part_iii["foreign_deductions_by_category"].items())))
            damages_rows.append(
                f"Section 245A deduction total: {schedule_h_part_iii['section_245a_deductions']:.2f}; "
                f"Schedule B line 8b adjustment: {schedule_h_part_iii['schedule_b_line8b_adjustment']:.2f}")
            append_table(writer, identity, "Form 1118 Schedule H Part III - reviewed deductions",
                         "Reviewed allocation by deduction class and gross-income grouping", damages_rows)
        body = []
        for row in p["foreign_credit"]["categories"]:
            body.extend([
                f"Category {row['code']} | Source {row['source_id']}",
                f"Schedule B Part II lines 1a-5 taxes: {row['line1a'] + row['line1b'] + row['line2'] - row['line3'] + row['line4'] + row['line5']:.2f}",
                f"Line 6 total taxes {row['line6']:.2f}; line 7 foreign taxable income {row['line7']:.2f}",
                f"Line 8b adjustment {row['line8b']:.2f}; line 8c worldwide taxable income "
                f"{row['line8c']:.2f}; line 9 fraction {row['line9']}",
                f"Line 10 U.S. tax {row['line10']:.2f}; line 11 limit {row['line11']:.2f}",
                f"Line 12 increase {row['line12']:.2f}; line 13 limit {row['line13']:.2f}; line 14 credit {row['line14']:.2f}",
            ])
        body.extend([f"Part III line 7 separate credits {p['foreign_credit']['part_iii_line7']:.2f}",
                     f"Part III line 8 allowed before boycott {p['foreign_credit']['part_iii_line8']:.2f}",
                     f"Part III line 9 boycott reduction {p['foreign_credit']['part_iii_line9']:.2f}",
                     f"Part III line 10 foreign tax credit {p['foreign_credit']['part_iii_line10']:.2f}",
                     "Workpaper only: attach the completed Form 1118 and applicable schedules."])
        append_table(writer, identity, "Form 1118 - Schedule B FTC limitation workpaper",
                     "Reviewed amounts | USD", body)
        schedule_k_rows = []
        for category in p["foreign_credit"]["categories"]:
            ledger = category["schedule_k"]
            schedule_k_rows.append(f"Category {category['code']} - Schedule K carryover reconciliation")
            for year in range(2015, 2026):
                opening = ledger["line1"].get(year, money(0))
                adjustment = ledger["line2"].get(year, money(0))
                adjusted = ledger["line3"].get(year, money(0))
                used = ledger["line4"].get(year, money(0))
                ending = ledger["line8"].get(year, money(0))
                schedule_k_rows.append(
                    f"{year}: line 1 {opening:.2f}; line 2 {adjustment:.2f}; "
                    f"line 3 {adjusted:.2f}; line 4 {used:.2f}; line 8 {ending:.2f}")
            schedule_k_rows.extend((f"Line 5 expired (tenth preceding year): {ledger['line5_total']:.2f}",
                                    f"Line 6 current-year excess taxes: {ledger['line6_total']:.2f}",
                                    f"Line 7 carried back: {ledger['line7_total']:.2f}",
                                    f"Line 8 carryforward total: {ledger['line8_total']:.2f}",
                                    f"Schedule B Part II line 5 carryover used: {ledger['schedule_b_line5']:.2f}"))
        append_table(writer, identity, "Form 1118 Schedule K - Foreign tax carryover workpaper",
                     "Reviewed carryover vintages | USD", schedule_k_rows)
        for category in p["foreign_credit"]["categories"]:
            ledger = category["schedule_k"]
            if any((ledger["line1_total"], ledger["line2_total"], ledger["line4_total"],
                    ledger["line5_total"], ledger["line6_total"], ledger["line7_total"],
                    ledger["line8_total"])):
                form1118_schedule_k_pdf.append_pdf(writer, identity, ledger)
    if p["business"] is not None:
        start = len(writer.pages)
        hoa_3800.append_pdf(writer, FORM.parent, identity, p["business"])
        _draw_selected_boxes(writer.pages[start], ("c1_1[", "c1_2["))
    if sales is not None:
        corporate_4797.append_pdf(writer, FORM.parent, identity, sales)
    if depreciation is not None:
        corporate_4562.append_pdf(writer, FORM.parent, identity, depreciation)
    if p["fuel"] is not None:
        start = len(writer.pages)
        form4136.append_pdf(writer, FORM.parent, identity, p["fuel"])
        _draw_selected_boxes(writer.pages[start], ("c1_1[",))
        blender = p["fuel"][0]
        if blender["diesel_water_blender_gallons"]:
            append_table(writer, identity, "Form 4136 line 15 certification",
                         "Claimant certification - 2025", [
                             f"Form 637 M registration: {blender['diesel_water_blender_registration']}",
                             f"Undyed diesel gallons taxed at $.244: {blender['diesel_water_blender_gallons']}",
                             "Emulsion contains at least 14% water.",
                             "Additive registered by U.S. manufacturer with EPA under Clean Air Act section 211.",
                             "Undyed diesel taxed at $.244 produced the emulsion.",
                             "Emulsion was used or sold for use in blender's trade or business.",
                         ])
        vendor = p["fuel"][0]
        if vendor["vendor_statement"]:
            append_table(writer, identity, "Form 4136 lines 6-8 ultimate-vendor sale statement",
                         "Buyer and sale details - 2025", vendor["vendor_statement"])
        if vendor.get("alternative_fuel_statement"):
            append_table(writer, identity, "Form 4136 line 11 alternative-fuel use statement",
                         "Activity, type of use, equivalents, rate, cost and credit - 2025",
                         vendor["alternative_fuel_statement"])
    if p["access"] is not None:
        form8826.append_pdf(writer, FORM.parent, identity, p["access"])
    if p["passive_8810"] is not None:
        start = len(writer.pages)
        hoa_passive_8810.append_pdf(writer, identity, p["passive_8810"])
        _draw_selected_boxes(writer.pages[start], ("c1_1[",))
        # i8810--2025.pdf pp. 7-9, 11 and 13: supporting Worksheets 1, 2, 5 and 6.
        activity_rows = p["passive_8810"]["worksheets"]["activities"]
        worksheet1 = []
        for activity in activity_rows:
            for section, values in (("Income", activity["income"]),
                                    ("Deductions", activity["deductions"])):
                worksheet1.extend(f"{activity['activity_id'][:24]:24} {section:11} "
                                  f"{line.replace('_', ' ')[:25]:25} {value:>10.2f}"
                                  for line, value in values.items())
            worksheet1.append(f"{activity['activity_id'][:24]:24} {'Worksheet 2':11} "
                              f"{'Overall gain':25} {activity['overall_gain']:>10.2f}")
            worksheet1.append(f"{'':24} {'Worksheet 2':11} {'Overall loss':25} "
                              f"{activity['overall_loss']:>10.2f}")
        append_table(writer, identity, "Form 8810 Worksheet 1 - Income and deductions",
                     f"{'Activity':24} {'Schedule':11} {'Line':25} {'Amount':>10}", worksheet1)
        worksheet2 = [f"{row['activity_id'][:30]:30} {row['line1a']:>10.2f} "
                      f"{row['line1b']:>10.2f} {row['line1c']:>10.2f} "
                      f"{row['overall_gain']:>10.2f} {row['overall_loss']:>10.2f}"
                      for row in activity_rows]
        totals = p["passive_8810"]["worksheets"]["totals"]
        worksheet2.append(f"{'Totals':30} {totals['line1a']:>10.2f} {totals['line1b']:>10.2f} "
                          f"{totals['line1c']:>10.2f} {'':>10} {'':>10}")
        append_table(writer, identity, "Form 8810 Worksheet 2 - Activity totals",
                     f"{'Activity':30} {'Income':>10} {'Deductions':>10} {'Prior loss':>10} "
                     f"{'Gain':>10} {'Loss':>10}", worksheet2)
        loss_worksheets = p["passive_8810"]["loss_worksheets"]
        if loss_worksheets["worksheet3"]:
            worksheet3_rows = [f"{row['activity_id'][:30]:30} {row['loss']:>12.2f} "
                               f"{row['ratio']:>10.6f} {row['unallowed']:>12.2f}"
                               for row in loss_worksheets["worksheet3"]]
            worksheet3_rows.append(f"{'Totals':30} "
                                   f"{sum((r['loss'] for r in loss_worksheets['worksheet3']), money(0)):>12.2f} "
                                   f"{money(1 if loss_worksheets['worksheet3_unallowed_total'] else 0):>10.2f} "
                                   f"{loss_worksheets['worksheet3_unallowed_total']:>12.2f}")
            append_table(writer, identity, "Form 8810 Worksheet 3 - Allocation of unallowed losses",
                         f"{'Activity':30} {'Activity loss':>12} {'Ratio':>10} {'Unallowed':>12}",
                         worksheet3_rows)
        worksheet4_rows = []
        for activity in loss_worksheets["worksheet4"]:
            if not activity["unallowed_total"]:
                continue
            for deduction in activity["form1120_deductions"]:
                worksheet4_rows.append(
                    f"{activity['activity_id'][:16]:16} {'1120':8} {deduction['line']:>4} "
                    f"{deduction['amount']:>11.2f} {deduction['ratio']:>8.5f} "
                    f"{deduction['unallowed']:>11.2f} {deduction['allowed']:>11.2f}")
            for form_name, line, values in (("Sch D", "2", activity["schedule_d"]),
                                            ("4797", "3", activity["form4797"])):
                if values["amount"]:
                    worksheet4_rows.append(
                        f"{activity['activity_id'][:16]:16} {form_name:8} {line:>4} "
                        f"{values['amount']:>11.2f} {'-':>8} {values['unallowed']:>11.2f} "
                        f"{values['allowed']:>11.2f}")
        if worksheet4_rows:
            append_table(writer, identity, "Form 8810 Worksheet 4 - Allowed and unallowed losses",
                         f"{'Activity':16} {'Form':8} {'Line':>4} {'Amount':>11} {'Ratio':>8} "
                         f"{'Unallowed':>11} {'Allowed':>11}", worksheet4_rows)
        carryforward = p["passive_8810"]["loss_carryforward_bundle"]
        carryforward_rows = []
        for activity in carryforward["activities"]:
            for source, amount in activity["prior_unallowed_loss_lines"].items():
                if money(amount):
                    carryforward_rows.append(
                        f"{activity['activity_id'][:24]:24} {source[:28]:28} {money(amount):>12.2f}")
        if carryforward_rows:
            append_table(writer, identity,
                         f"Form 8810 reviewed loss carryforward to {carryforward['target_year']}",
                         f"{'Activity':24} {'Worksheet 1 source line':28} {'Balance':>12}",
                         carryforward_rows)
        source_rows = kwargs["form_8810"]["credits"]
        append_table(writer, identity, "Form 8810 Worksheet 5 - Passive credit inputs",
                     f"{'Activity':26} {'Source':9} {'Destination':12} {'Year':4} {'Credit':>10}",
                     [f"{row['activity_id'][:26]:26} {row['source_line']:>9} "
                      f"{row['report_line']:>12} {row['origin_year']:>4} {money(row['amount']):>10.2f}"
                      for row in source_rows])
        vintage_rows = p["passive_8810"]["allocation"]["vintages"]
        append_table(writer, identity, "Form 8810 Worksheet 6 - Allowed and unallowed by vintage",
                     f"{'Activity':24} {'Destination':10} {'Year':4} {'Credit':>10} "
                     f"{'Unallowed':>10} {'Allowed':>10}",
                     [f"{row['activity_id'][:24]:24} {row['report_line']:>10} "
                      f"{row['origin_year']:>4} {row['credits']:>10.2f} "
                      f"{row['unallowed']:>10.2f} {row['allowed']:>10.2f}"
                      for row in vintage_rows] or ["No passive activity credits."])
        credit_carryforward = p["passive_8810"]["credit_carryforward_bundle"]
        if credit_carryforward["credits"]:
            rows = [f"{row['activity_id'][:24]:24} {row['source_line']:>9} "
                    f"{row['report_line']:>12} {row['origin_year']:>4} {money(row['amount']):>12.2f}"
                    for row in credit_carryforward["credits"]]
            append_table(writer, identity,
                         f"Form 8810 reviewed credit carryforward to {credit_carryforward['target_year']}",
                         f"{'Activity':24} {'Form 3800':9} {'Destination':12} {'Year':4} {'Balance':>12}",
                         rows)
        election = p["passive_8810"].get("basis_election")
        if election is not None:
            source_destination = f"{election['source_line']}>{election['report_line']}"
            election_row = (f"{election['activity_id'][:12]:12} {source_destination:>8} "
                            f"{election['origin_year']:>4} {election['basis_reduction']:>10.2f} "
                            f"{election['amount']:>10.2f} "
                            f"{election['remaining_vintage_credit_carryforward']:>11.2f} "
                            f"{election['remaining_activity_credit_carryforward']:>12.2f}")
            append_table(writer, identity, "Form 8810 Part III - Basis election carryforward adjustment",
                         f"{'Activity':12} {'Form 3800':8} {'Year':4} {'Basis red.':>10} "
                         f"{'Elected':>10} {'Vintage left':>11} {'Activity left':>12}",
                         [election_row])
    for recapture_form in p["lihtc_8611"]:
        hoa_form8611.append_pdf(writer, identity, recapture_form)
        if recapture_form["interest_vintages"]:
            rows = [f"{v['prior_year']:4} {v['start_date']} {v['end_date']} "
                    f"{v['recapture_amount']:>12} {v['interest']:>12}"
                    for v in recapture_form["interest_vintages"]]
            append_table(writer, identity, "Form 8611 line 11 - Daily compounded interest",
                         f"{'Tax year':4} {'From':10} {'Through':10} {'Recapture':>12} {'Interest':>12}", rows)
    append_statements(writer, identity, checked)
    for title, body in p["histories"]:
        append_table(writer, identity, title, "Year and credit allowed", body)
    if p["credit_detail"]:
        append_table(writer, identity, "Lines 21 and 22 - Credits and recapture",
                     "Reviewed amounts", p["credit_detail"] + (["", "Required support not included:"]
                     + p["missing_forms"] if p["missing_forms"] else []))
    if depreciation is not None and len(depreciation[2]) > 2:
        fields, _, elections = depreciation
        body = [f"{name:40} {cost:>21.2f} {amount:>21.2f}" for name, cost, amount in elections]
        body.append(f"{'Total':40} {fields[10]:>21.2f} {fields[11]:>21.2f}")
        append_table(writer, identity, "Form 4562 line 6 - Section 179",
                     f"{'Description':40} {'Business cost':>21} {'Elected cost':>21}", body)
    if approval is None:
        for page in writer.pages:
            page.merge_page(_stamped_page(page.mediabox.width, page.mediabox.height))
    output = BytesIO()
    writer.write(output)
    return output.getvalue()


def review_text(**kwargs):
    """Run the same checks as the review PDF and return a text copy with filing gates.

    Needs no PDF template. The text is a review copy only: it is never a fileable return.
    """
    from taxora import hoa_print

    p = prepare(**kwargs)
    entered = dict(zip(("1", "2", "3", "4", "5", "6", "7"), INCOME))
    entered.update(zip(("9", "10", "11", "12", "13", "14", "15"), EXPENSES))
    entered["21"] = "tax_credits"
    inputs = kwargs["inputs"]
    lines = {}
    for key, _ in hoa_print.LINES:
        raw = inputs.get(entered[key]) if key in entered else p["lines"].get(f"line{key}")
        if raw is not None:
            lines[key] = str(money(raw))
    identity = p["identity"]
    text = hoa_print.render(lines, tax_year=2025, entity_name=identity["name"],
                            ein=identity["ein"], fileable=False)
    complete = all(key in lines for key, _ in hoa_print.LINES)
    # Lines 23a-23f: the captions printed on the 2025 Form 1120-H (f1120h--2025.pdf); backup
    # withholding is the instructions' label for the amount added to line 23g.
    payments = [("23a", "Preceding year's overpayment credited to the current year", "prior_overpayment"),
                ("23b", "Current year's estimated tax payments", "estimated_payments"),
                ("23c", "Tax deposited with Form 7004", "extension_payment"),
                ("23d", "Credit for tax paid on undistributed capital gains (attach Form 2439)",
                 "capital_gain_credit"),
                ("23e", "Credit for federal tax paid on fuels (attach Form 4136)", "fuel_credit"),
                ("23f", "Elective payment election amount from Form 3800", "elective_payment"),
                ("", "Backup Withholding (included in line 23g)", "backup_withholding")]
    out = ["Payments and credits (lines 23a-23f):"]
    for key, label, field in payments:
        out.append(f"{key:>4}  {label:<70} {money(inputs[field]):>12}")
    out.extend(p["credit_detail"])
    if p["foreign_credit"] is not None:
        out.append(f"Computed Form 1118 Part III line 10: {p['foreign_credit']['part_iii_line10']:.2f}.")
        schedule_a = p["foreign_credit"].get("schedule_a")
        if schedule_a is not None:
            for row in schedule_a["rows"]:
                out.append(f"Form 1118 Schedule A {row['category']} {row['foreign_taxpayer_id']} "
                           f"{row['country_code']}: line 12 {row['line12']:.2f}, "
                           f"line 16 {row['line16']:.2f}, line 17 {row['line17']:.2f}.")
        schedule_h_part_iii = p["foreign_credit"].get("schedule_h_part_iii")
        if schedule_h_part_iii is not None:
            for claim in schedule_h_part_iii["claims"]:
                out.append(f"Form 1118 Schedule H Part III {claim['claim_id']} "
                           f"({claim['claim_type']}, {claim['income_class']}): {claim['expense']:.2f}; "
                           f"gross grouping allocations before the section 245A split "
                           f"{claim['allocations_by_group']}; "
                           f"section 245A allocations {claim['section_245a_allocations_by_group']}; "
                           f"gross-income source {claim['gross_income_source_id']}.")
        for category in p["foreign_credit"]["categories"]:
            ledger = category["schedule_k"]
            out.append(f"Form 1118 Schedule K {category['code']}: line 4 used "
                       f"{ledger['line4_total']:.2f}, line 5 expired {ledger['line5_total']:.2f}, "
                       f"line 6 generated {ledger['line6_total']:.2f}, "
                       f"line 7 carryback {ledger['line7_total']:.2f}, "
                       f"line 8 carryforward {ledger['line8_total']:.2f}.")
    for form in p["lihtc_8611"]:
        for vintage in form["interest_vintages"]:
            out.append(f"Form 8611 line 11 interest for {vintage['prior_year']}: "
                       f"{vintage['interest']} from {vintage['start_date']} through {vintage['end_date']}.")
    for number, fund in enumerate(p["funds"] or [], 1):
        gain, paid = money(fund["gain"]), money(fund["tax"])
        out.append(f"Form 2439 Copy B {number} attached. Form 8949 box {fund['box']} gain {gain}, "
                   f"tax {paid}, basis increase {gain - paid}.")
    if p["fuel"] is not None:
        main, activities = p["fuel"]
        out.append(f"Form 4136 attached. Line 17 {main['total']:.2f}. Qualifying activities: {len(activities)}.")
    for title, body in p["histories"]:
        out.extend([title, *body])
    open_items = [f"Attach {name} for credit or recapture support." for name in p["missing_forms"]]
    split = refund_fields(p["lines"]["line25"], p["overpayment"]) if p["overpayment"] is not None \
        or not money(p["lines"]["line25"]) else None
    if split is None:
        open_items.append("Line 26: say how much of the line 25 overpayment is credited to 2026 and how much "
                          "is refunded.")
    elif split:
        out.append(f" 26a  {'Credited to 2026 estimated tax':<70} {money(split['f1_48[0]']):>12}")
        out.append(f" 26b  {'Refunded':<70} {money(split['f1_49[0]']):>12}")
        out.append(f"      Direct deposit requested: {'yes' if 'f1_52[0]' in split else 'no'}")
    from .hoa_statements import LINES as STATEMENT_LINES
    for line, (key, title) in STATEMENT_LINES.items():
        if key in p["checked"]:
            out.append(f"Statement for line {line} - {title}")
            for label, value in p["checked"][key]:
                out.append(f"      {label:<70} {value:>12.2f}")
            out.append(f"      {'Total':<70} {sum(v for _, v in p['checked'][key]):>12.2f}")
    if p["depreciation"] is not None:
        out.append(f"Form 4562 attached: line 22 {p['depreciation'][1]:.2f} (line 14)")
    if p["sales"] is not None:
        out.append(f"Form 4797 attached: Part II line 17 {p['sales'].ordinary:.2f} (line 6)")
    if p["capital"] is not None:
        out.append(f"Schedule D (Form 1120) attached: line 18 {p['capital']['18']:.2f} (line 5)")
    text += "\n".join(out) + "\n"
    if open_items:
        text += "Not finished:\n" + "\n".join("- " + item for item in open_items) + "\n"
    return {"schema": "taxora/form1120h-return-preview/1", "text": text, "lines": lines,
            "trace": p["trace"], "sources": p["sources"],
            "complete": complete, "open_items": open_items,
            "ready_for_review": complete and not open_items, "can_file": False,
            "association_type": p["kind"],
            "form_8810_loss_carryforward": (
                p["passive_8810"]["loss_carryforward_bundle"]
                if p["passive_8810"] is not None else None),
            "form_8810_credit_carryforward": (
                p["passive_8810"]["credit_carryforward_bundle"]
                if p["passive_8810"] is not None else None),
            "form_1118_schedule_k_carryforward": (
                {row["code"]: row["schedule_k"]["carryforward_bundle"]
                 for row in p["foreign_credit"]["categories"]}
                if p["foreign_credit"] is not None else None)}
