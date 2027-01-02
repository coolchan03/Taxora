"""Drafts and approved filing copies of a simple tax year 2026 Form 1120-H.

The return file is the 2025 one (`hoa_pdf`) with ``"tax_year": 2026``. Lines come from `business_2026`, which follows the
final 2026 form (f1120h--2026.pdf, pinned); the copy is the official page with a statement page for lines 7 and 15.

UNVERIFIED: the 2026 instructions are not posted. Which income is exempt function income, and how the 60% and 90% tests
count it, follow the 2025 instructions and section 528. Every draft and copy says so.

Refused, because the 2026 form behind the line is not printed here: capital gains, Form 4797 gains, depreciation, credits,
recapture, elective payments and backup withholding.
"""
import json
from hashlib import sha256
from io import BytesIO
from textwrap import wrap

from pypdf import PdfReader, PdfWriter

from .business_2026_pages import form1120h_return
from .corporate_filing import _stamped_page, mail_problems
from .diagnostics import refuse
from .filing_approval import signed
from .form1065_pdf import _append_statements
from .hoa_income_classification import IncomeItem
from .hoa_pdf import EXPENSES, INCOME, TYPES, refund_fields
from .hoa_screen import build_view
from .hoa_statements import LINES as STATEMENTS, reconcile
from .money import money
from .pdf_fill import fill_form
from .reference_files import reference_path

NOTE = ("UNVERIFIED: the 2026 Form 1120-H instructions are not posted. The income types and the 60% and 90% tests follow the "
        "2025 instructions. Check the copy against the 2026 instructions before mailing.")
PARTS = {"tax_year", "inputs", "items", "expenditures", "qualifying_expenditures", "tax_exempt_interest", "identity", "eligibility"}
OPTIONAL = {"overpayment", "statements"}
ENTRIES = {**dict(zip(("1", "2", "3", "4", "5", "6", "7"), INCOME)), **dict(zip(("9", "10", "11", "12", "13", "14", "15"), EXPENSES)),
           "21": "tax_credits", "23a": "prior_overpayment", "23b": "estimated_payments", "23c": "extension_payment",
           "23d": "capital_gain_credit", "23e": "fuel_credit", "23f": "elective_payment"}
NOT_ON_A_LINE = {"association_type", "credit_recapture", "backup_withholding"}
# A 2026 form or statement this module doesn't print stands behind each of these.
NEEDS = {"capital_gain": "Schedule D (Form 1120)", "gain_4797": "Form 4797", "depreciation": "Form 4562", "tax_credits": "the credit form",
         "credit_recapture": "the recapture form", "capital_gain_credit": "Form 2439", "fuel_credit": "Form 4136",
         "elective_payment": "Form 3800", "backup_withholding": "the withholding statement"}
IDENTITY = ("name", "street", "suite", "city", "state", "country", "zip", "ein", "formed")
# refund_fields names the 2025 boxes.
REFUND = {"f1_48[0]": "26a", "f1_49[0]": "26b", "f1_51[0]": "26c", "f1_52[0]": "26e", "c1_11[0]": "cb_checking", "c1_11[1]": "cb_savings"}


def _no(message, fix="Correct the return file.", line="filing copy"):
    return refuse("Form 1120-H (2026)", line, message, fix)


def template():
    return reference_path("federal", "irs", "2026", "f1120h--2026.pdf")


def _amount(value, name):
    try:
        return money(value)
    except (ValueError, TypeError, ArithmeticError):
        raise _no(f"{name} must be an amount such as 1234.56.") from None


def _checked(q):
    """(inputs as Decimals, association type, qualification view) after every refusal."""
    if type(q) is not dict or q.get("tax_year") != 2026:
        raise _no("This return file is not for tax year 2026.")
    unknown, absent = sorted(set(q) - PARTS - OPTIONAL), sorted(PARTS - set(q))
    if unknown:
        raise _no("A 2026 copy can't take: " + ", ".join(unknown) + ".", "Those 2026 forms are not printed yet. Prepare the return by hand.")
    if absent:
        raise _no("The return is missing: " + ", ".join(absent) + ".")
    given, wanted = q["inputs"], set(ENTRIES.values()) | NOT_ON_A_LINE
    if type(given) is not dict or set(given) != wanted:
        odd = sorted(set(given) ^ wanted) if type(given) is dict else sorted(wanted)
        raise _no("inputs must hold each amount once, with 0 for none. Check: " + ", ".join(odd) + ".")
    kind, facts = given["association_type"], q["eligibility"]
    if kind not in TYPES or type(facts) is not dict or facts.get("type_confirmed") != kind \
            or facts.get("no_private_profit") is not True or facts.get("elect_528") is not True:
        raise _no("Confirm the association type, that no private person profits, and the section 528 election.",
                  "Set type_confirmed, no_private_profit and elect_528 under eligibility.")
    amounts = {name: _amount(given[name], name) for name in wanted - {"association_type"}}
    for name, form in NEEDS.items():
        if amounts[name]:
            raise _no(f"{name} needs {form}, which isn't printed for 2026 yet.", "Prepare this return by hand.")
    try:
        items = [IncomeItem(**row) for row in q["items"]]
    except TypeError:
        raise _no("items takes a list of income rows with label, category and amount.") from None
    view = build_view(kind, items, q["expenditures"], q["qualifying_expenditures"])
    if view.status != "qualifies":
        raise _no("The association does not qualify: " + ("; ".join(d.message for d in view.diagnostics) or "a 60% or 90% test is not met."),
                  "Check the income types and expenditures. Without both tests the association files Form 1120.")
    _identity(q["identity"])
    return amounts, kind, view


def _identity(given):
    if type(given) is not dict or set(given) != set(IDENTITY) or any(type(v) is not str for v in given.values()):
        raise _no("identity takes exactly: " + ", ".join(IDENTITY) + ".")
    problems = [f"{key} is missing" for key in IDENTITY if key != "suite" and not given[key].strip()]
    problems += mail_problems(given["name"], {k: v for k, v in given.items() if k != "name"})
    if problems:
        raise _no("; ".join(problems) + ".", "Correct these entries under identity.")


def figure(q):
    """{(page, map key): text} for the official form."""
    amounts, kind, view = _checked(q)
    lines = {line: amounts[name] for line, name in ENTRIES.items()}
    balance = max(sum(lines[n] for n in ("23a", "23b", "23c")) - _tax(lines, kind), money("0"))
    split = refund_fields(str(balance), q.get("overpayment"))
    done = form1120h_return({k: str(v) for k, v in lines.items()}, timeshare=kind == "timeshare", association_type=kind,
                            qualifies=True, reviewed=True, exempt_function_income=view.exempt_function_income,
                            test_expenditures=q["qualifying_expenditures"], total_expenditures=q["expenditures"],
                            tax_exempt_interest=q["tax_exempt_interest"], credited_to_2027=split.get("f1_48[0]", "0"),
                            refunded=split.get("f1_49[0]", "0"))["lines"]
    if money(view.nonexempt_income) != done["8"]:
        raise _no(f"The income rows that aren't exempt add up to {view.nonexempt_income}, but line 8 is {done['8']}.",
                  "List every item of income once under items.", "8")
    _statements(q, amounts)
    out = {(1, line): f"{done[line]:.2f}" for line in
           ("B", "C", "D", "E", *ENTRIES, "8", "16", "17", "19", "20", "22", "23g", "24", "25")}
    out.update({(1, REFUND[box]): "X" if box.startswith("c1") else text for box, text in split.items()})
    out.update({(1, "w_" + key): q["identity"][key].strip() for key in IDENTITY if q["identity"][key].strip()})
    out[1, "cb_" + kind] = "X"
    return out


def _tax(lines, kind):
    from .business_2026 import form1120h
    return form1120h({k: str(v) for k, v in lines.items()}, timeshare=kind == "timeshare", qualifies=True, reviewed=True)["lines"]["22"]


def _statements(q, amounts):
    """[(title, lines)] for lines 7 and 15."""
    checked = reconcile({name: str(amounts[name]) for name in ("other_income", "other_deductions")}, q.get("statements"))
    return [(f"Form 1120-H, line {line}, {title}",
             [*(row for label, value in checked[key] for row in _rows(label, value)),
              f"{'Total':60} {sum(v for _, v in checked[key]):>16,.2f}"])
            for line, (key, title) in STATEMENTS.items() if key in checked]


def _rows(label, value):
    *first, last = wrap(label, 60)
    return [*first, f"{last:60} {value:>16,.2f}"]


def digest(q):
    content = {"input": q, "printed": sorted((f"p{page}:{key}", text) for (page, key), text in figure(q).items())}
    return sha256(json.dumps(content, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest()


def approve(q, *, reviewer, date, digest):
    signed(reviewer, date)
    record = {"form": "1120h", "tax_year": 2026, "reviewer": reviewer.strip(), "date": date, "digest": digest}
    check(record, q)
    return record


def check(record, q):
    if type(record) is not dict or record.get("form") != "1120h" or record.get("tax_year") != 2026:
        raise _no("This is not an approval of a 2026 Form 1120-H.", "Approve this return.")
    signed(record.get("reviewer"), record.get("date"))
    if record.get("digest") != digest(q):
        raise _no("The return has changed since it was reviewed.", "Review the current draft and approve its digest.")


def build_pdf(q, *, approval=None):
    """The official form and its statements: stamped unless ``approval`` matches this exact return."""
    values = figure(q)
    if approval is not None:
        check(approval, q)
    writer = PdfWriter(clone_from=PdfReader(BytesIO(fill_form("1120h", 2026, template(), values))))
    statements = _statements(q, {name: _amount(q["inputs"][name], name) for name in ("other_income", "other_deductions")})
    if statements:
        _append_statements(writer, f"{q['identity']['name'].strip()}   EIN {q['identity']['ein'].strip()}", statements, filing=True,
                           heading="2026 Form 1120-H statement")
    if approval is None:
        for page in writer.pages:
            page.merge_page(_stamped_page(page.mediabox.width, page.mediabox.height))
    out = BytesIO()
    writer.write(out)
    return out.getvalue()
