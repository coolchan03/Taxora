"""Reviewed, ordinary 2025 Form 8863 education-credit workpaper.

Expenses, student eligibility, claimant eligibility, and the refundable-credit
facts are supplied as reviewed evidence. This module refuses unsupported
filing paths and never marks a return fileable.
"""
from decimal import Decimal, ROUND_HALF_UP

from .individual_payroll import WorkpaperError, cents, usd, digest, ident, reviewed, shape, rows, rate
from .diagnostics import DiagnosticError, make
from .source_registry import get_source

VERSION = "2025.US.8863.reviewed.1"
SOURCE_RECORDS = {"form": get_source("f8863", 2025), "instructions": get_source("i8863", 2025)}
SOURCES = {key: source.url for key, source in SOURCE_RECORDS.items()}
SOURCE_HASHES = {key: source.sha256 for key, source in SOURCE_RECORDS.items()}
ROOT = ("schema", "tax_year", "client_id", "revision_id", "source_document_id", "filing_status",
        "claimant_eligibility_reviewed", "claimant_tin_issued_by_due_date_reviewed",
        "magi", "line18_tax", "schedule3_lines", "students",
        "taxpayer_refundability_facts", "reviewed")
STUDENT = ("student_id", "source_document_id", "credit_type", "qualified_expenses_paid",
           "tax_free_assistance_2025", "tax_free_assistance_2026_before_filing", "refunds_before_filing",
           "eligible_institution_reviewed", "eligible_expenses_reviewed", "form1098t_compliance_reviewed",
           "tin_issued_by_due_date_reviewed", "aotc_facts", "reviewed")
AOTC = ("prior_claim_years", "half_time_credential_program", "completed_first_four_years",
        "controlled_substance_felony", "institution_ein_reviewed")
REFUND = ("age", "full_time_student", "earned_income", "support", "parent_alive", "reviewed")
SCHEDULE3_OTHER = ("1", "2", "4", "5a", "5b", "6a", "6b", "6c", "6d", "6e", "6f",
                   "6g", "6h", "6i", "6j", "6k", "6l", "6m", "6z")
PRIORITY = ("1", "2", "6d", "6l")
STATUSES = {"single", "mfj", "mfs", "hoh", "qss"}


class Form8863Error(WorkpaperError, DiagnosticError):
    """Backward-compatible validation refusal with a targeted diagnostic."""
    def __init__(self, message, line="input", fix=None):
        d = make("blocker", "Form 8863", line, message,
                 fix or "Correct and review the cited Form 8863 input before calculating.")
        WorkpaperError.__init__(self, message, line=line, fix=fix)
        ValueError.__init__(self, d.text())
        self.diagnostic = d


def need(ok, message, line="input", fix=None):
    if not ok:
        raise Form8863Error(message, line, fix)


def boolean(value):
    need(type(value) is bool, "An explicit reviewed yes/no fact is required.")
    return value


def phase_fraction(remaining, span):
    if remaining <= 0:
        return 0
    # Form 8863 requires at least three decimals; use exactly three and
    # apply that displayed fraction to the credit, matching the form.
    mils = int((Decimal(remaining * 1000) / Decimal(span)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    return min(1000, mils)


def _calculate(q, expected_digest):
    shape(q, ROOT)
    need(q["schema"] == "taxora/reviewed-form8863/1" and type(q["tax_year"]) is int and q["tax_year"] == 2025,
         "Unsupported Form 8863 schema or tax year.")
    need(type(expected_digest) is str and digest(q) == expected_digest, "Reviewed Form 8863 source digest mismatch.")
    for key in ("client_id", "revision_id", "source_document_id"):
        ident(q[key])
    reviewed(q["reviewed"])
    reviewed(q["claimant_eligibility_reviewed"])
    need(boolean(q["claimant_tin_issued_by_due_date_reviewed"]),
         "The claimant must have a TIN issued by the return due date.", "TIN",
         "Confirm that the taxpayer TIN was issued by the due date, including extensions.")
    status = q["filing_status"]
    need(type(status) is str and status in STATUSES, "Unsupported filing status.")
    need(status != "mfs", "Married filing separately taxpayers cannot claim Form 8863 education credits.", "filing status",
         "Confirm the filing status; Form 8863 education credits are unavailable for married filing separately.")
    magi = cents(q["magi"])
    tax = cents(q["line18_tax"])
    schedule3_record = q["schedule3_lines"]
    shape(schedule3_record, SCHEDULE3_OTHER)
    schedule3_other = {key: cents(value) for key, value in schedule3_record.items()}
    priority = {key: schedule3_other[key] for key in PRIORITY}
    other_credits = sum(priority.values())
    need(other_credits <= tax, "Form 8863 credit-limit priority lines exceed Form 1040 line 18 tax.", "credit limit worksheet",
         "Reconcile Schedule 3 priority lines to Form 1040 line 18 before calculating the education credit.")

    facts = q["taxpayer_refundability_facts"]
    shape(facts, REFUND)
    reviewed(facts["reviewed"])
    age = facts["age"]
    need(type(age) is int and 0 <= age <= 120, "Invalid reviewed taxpayer age.")
    full_time = boolean(facts["full_time_student"])
    parent_alive = boolean(facts["parent_alive"])
    earned, support = cents(facts["earned_income"]), cents(facts["support"])
    under_support_test = earned * 2 < support
    restricted_refund = (age < 18 or (age == 18 and under_support_test) or
                         (18 < age < 24 and full_time and under_support_test)) and parent_alive and status != "mfj"

    students = rows(q["students"], 50)
    need(len(students) > 0, "At least one reviewed education-credit student is required.")
    identities, docs = set(), {q["source_document_id"]}
    student_lines = {}
    aotc_total = llc_expenses = 0
    for row in students:
        shape(row, STUDENT)
        reviewed(row["reviewed"])
        sid, doc = ident(row["student_id"]), ident(row["source_document_id"])
        need(sid not in identities and doc not in docs, "Duplicate student or source-document identity.")
        identities.add(sid); docs.add(doc)
        kind = row["credit_type"]
        need(kind in ("aotc", "llc"), "Education credit must be explicitly AOTC or LLC.")
        for key in ("eligible_institution_reviewed", "eligible_expenses_reviewed", "form1098t_compliance_reviewed",
                    "tin_issued_by_due_date_reviewed"):
            need(boolean(row[key]), "Student eligibility or education-expense review failed.")
        paid = cents(row["qualified_expenses_paid"])
        assistance = cents(row["tax_free_assistance_2025"]) + cents(row["tax_free_assistance_2026_before_filing"])
        refunds = cents(row["refunds_before_filing"])
        adjusted = max(0, paid - assistance - refunds)
        lines = {"adjusted_expenses": usd(adjusted)}
        if kind == "aotc":
            a = row["aotc_facts"]
            shape(a, AOTC)
            prior_years = a["prior_claim_years"]
            need(type(prior_years) is int and 0 <= prior_years <= 4, "Invalid prior AOTC claim-year count.")
            need(prior_years < 4 and boolean(a["half_time_credential_program"]) and
                 not boolean(a["completed_first_four_years"]) and not boolean(a["controlled_substance_felony"]) and
                 boolean(a["institution_ein_reviewed"]), "Student does not meet reviewed AOTC eligibility requirements.")
            l27 = min(adjusted, 400000)
            l28 = max(0, l27 - 200000)
            l29 = rate(l28, 25, 100)
            l30 = min(250000, l27) if l28 == 0 else 200000 + l29
            lines.update({"27": usd(l27), "28": usd(l28), "29": usd(l29), "30": usd(l30)})
            aotc_total += l30
        else:
            need(row["aotc_facts"] is None, "LLC records must not include AOTC-specific student facts.")
            llc_expenses += adjusted
        student_lines[sid] = lines

    income_limit = 18000000 if status == "mfj" else 9000000
    phase_span = 2000000 if status == "mfj" else 1000000
    a_remaining = max(0, income_limit - magi)
    a_fraction = 1000 if a_remaining >= phase_span else phase_fraction(a_remaining, phase_span)
    aotc_allowed = rate(aotc_total, a_fraction, 1000)
    a_refundable = 0 if restricted_refund else rate(aotc_allowed, 40, 100)
    a_nonrefundable = aotc_allowed - a_refundable

    llc_base = min(llc_expenses, 1000000)
    llc_credit = rate(llc_base, 20, 100)
    l_remaining = max(0, income_limit - magi)
    l_fraction = 1000 if l_remaining >= phase_span else phase_fraction(l_remaining, phase_span)
    llc_allowed = rate(llc_credit, l_fraction, 1000)

    worksheet = {"1": llc_allowed, "2": a_nonrefundable, "3": llc_allowed + a_nonrefundable,
                 "4": tax, "5": other_credits, "6": tax - other_credits}
    worksheet["7"] = min(worksheet["3"], worksheet["6"])
    schedule3_line8 = sum(schedule3_other.values()) + worksheet["7"]
    lines = {"1": aotc_total, "2": income_limit, "3": magi, "4": a_remaining,
             "5": phase_span, "6": a_fraction, "7": aotc_allowed, "8": a_refundable,
             "9": a_nonrefundable, "10": llc_expenses, "11": llc_base, "12": llc_credit,
             "13": income_limit, "14": magi, "15": l_remaining, "16": phase_span,
             "17": l_fraction, "18": llc_allowed, "19": worksheet["7"]}
    money_lines = {str(k): (f"{v // 1000}.{v % 1000:03d}" if k in ("6", "17") else usd(v)) for k, v in lines.items()}
    return {"schema": "taxora/form8863-workpaper/1", "tax_year": 2025, "version": VERSION,
            "client_id": q["client_id"], "revision_id": q["revision_id"], "filing_status": status,
            "input_digest": expected_digest, "sources": dict(SOURCES), "source_hashes": dict(SOURCE_HASHES),
            "line_candidates": money_lines, "student_lines": student_lines,
            "schedule3_other_lines": {key: usd(value) for key, value in schedule3_other.items()},
            "credit_limit_worksheet": {str(k): usd(v) for k, v in worksheet.items()},
            "schedule3_line8": usd(schedule3_line8),
            "return_line_candidates": {"1040.29": usd(a_refundable), "Schedule3.3": usd(worksheet["7"])},
            "refundable_aotc_blocked": restricted_refund,
            "diagnostics": [{"code": "FORM8863.PARTIAL", "severity": "error",
                             "message": "Reviewed ordinary 2025 education-credit workpaper; eligibility, credit interactions, and filing require separate review."}],
            "can_finalize": False, "can_file": False, "can_efile": False}


def calculate(q, expected_digest):
    try:
        return _calculate(q, expected_digest)
    except Form8863Error:
        raise
    except WorkpaperError as exc:
        diagnostic = exc.diagnostic
        raise Form8863Error(diagnostic.message, diagnostic.line, diagnostic.fix) from None


def review_record(record):
    if type(record) is not dict or set(record) != {"questionnaire", "source_digest"}:
        raise Form8863Error("Reviewed Form 8863 record requires questionnaire and source_digest fields.")
    q, pin = record["questionnaire"], record["source_digest"]
    if type(q) is not dict or type(pin) is not str:
        raise Form8863Error("Form 8863 review record contains invalid field types.")
    return calculate(q, pin)
