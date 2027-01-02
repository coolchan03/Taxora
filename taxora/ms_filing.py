"""Drafts and approved filing copies of a simple 2025 Mississippi resident return (80-105 and 80-107).

Built: single or married filing a joint/combined return, wages from up to four W-2s, standard
deduction, no dependents or age/blind exemptions, withholding and estimated payments. Every other
fact is confirmed absent or the return is refused. The printed forms say duplex and photocopies are
not acceptable: print on one side.
"""
import json
import re
from datetime import date as _date
from decimal import ROUND_HALF_UP, Decimal
from hashlib import sha256
from io import BytesIO

from pypdf import PdfReader, PdfWriter
from pypdf.generic import ArrayObject, DictionaryObject, NameObject

from . import print_states
from .corporate_filing import mail_problems
from .diagnostics import refuse
from .filing_approval import signed
from .reference_files import reference_path
from .release_scope import require_state_package
from .state_ms_form80_105 import compute_80_105
from .text_fit import ssn_problems, too_wide

STATUS_BOX = {"single": "Single", "married_joint": "Joint"}
CONFIRM_NOT = ("has_dependents", "age_65_or_blind", "itemizes", "other_income", "adjustments",
               "credits_or_other_state_tax", "use_or_catastrophe_tax", "amended", "farmer_or_fisherman",
               "deceased", "income_from_outside_mississippi")
DUE = _date(2026, 4, 15)
# Box widths in points, from the pinned 2025 forms.
WIDTHS = {"first": 154, "last": 151, "street": 328, "city": 154, "state": 28, "zip": 41}
W2_WIDTHS = {"employer": 190, "street": 193, "city": 128, "state": 22, "zip": 43, "name": 144}
PARTS = {"filing_status", "taxpayer", "spouse", "address", "confirm", "w2s", "estimated_payments"}
W2 = ("who", "employer", "employer_ein", "street", "city", "state", "zip", "ms_wages", "ms_withholding")


def _no(message, fix="Correct the return input."):
    return refuse("Form 80-105", "filing copy", message, fix)


def _money(value, name):
    if not re.fullmatch(r"\d{1,9}(\.\d{1,2})?", str(value)):
        raise _no(f"{name} must be an amount of zero or more, such as 1234.56.")
    return Decimal(str(value))


def _text_problems(who, values):
    """Printed identity text: plain ASCII, one line, short enough for its box."""
    out = [f"{who} {name} must be plain text" for name, value in values.items()
           if not isinstance(value, str) or not value.isascii()]
    return out or [f"{who} {p}" for p in mail_problems(None, values)]


def _checked(q):
    if type(q) is not dict or set(q) - PARTS:
        raise _no("The return has unknown parts.", "Use only: " + ", ".join(sorted(PARTS)) + ".")
    missing = sorted(PARTS - {"spouse", "estimated_payments"} - set(q))
    if missing:
        raise _no("The return is missing: " + ", ".join(missing) + ".")
    status = q["filing_status"]
    if not isinstance(status, str) or status not in STATUS_BOX:
        raise _no("filing_status must be single or married_joint.")
    if (status == "married_joint") != ("spouse" in q):
        raise _no("Give spouse exactly when the return is joint.")
    confirm = q["confirm"]
    bad = [n for n in CONFIRM_NOT if type(confirm) is not dict or confirm.get(n) is not False]
    if bad or set(confirm) - set(CONFIRM_NOT):
        raise _no("A filing copy needs these answered false: " + ", ".join(bad or sorted(confirm)) + ".",
                  "A return where one of these is true needs forms this printer does not produce.")
    problems = []
    for who in ("taxpayer", "spouse"):
        if who not in q:
            continue
        person = q[who]
        if type(person) is not dict or set(person) != {"first", "last", "ssn"}:
            raise _no(f"{who} needs first, last and ssn.")
        problems += [f"{who} {n} is missing" for n, v in person.items() if not isinstance(v, str) or not v.strip()]
        text = {k: v for k, v in person.items() if k != "ssn"}
        problems += _text_problems(who, text) + too_wide([(f"{who} {k}", v, WIDTHS[k]) for k, v in text.items()], 9)
        problems += too_wide([(f"{who} name on Form 80-107", f"{person['first']} {person['last']}", W2_WIDTHS["name"])], 7)
        if not re.fullmatch(r"[0-9]{3}-[0-9]{2}-[0-9]{4}", str(person["ssn"])):
            problems.append(f"{who} ssn must be written 000-00-0000")
    address = q["address"]
    wanted = ("street", "city", "state", "zip", "county_code")
    if type(address) is not dict or set(address) - set(wanted):
        raise _no("address takes only " + ", ".join(wanted) + ".")
    problems += [f"address {n} is missing" for n in wanted
                 if not isinstance(address.get(n), str) or not address[n].strip()]
    problems += _text_problems("address", address)
    problems += too_wide([(f"address {k}", v, WIDTHS[k]) for k, v in address.items() if k in WIDTHS], 9)
    problems += ssn_problems({who: q[who]["ssn"] for who in ("taxpayer", "spouse") if who in q})
    if address.get("county_code") not in [f"{n:02d}" for n in range(1, 83)]:
        problems.append("address county_code must be a resident county, 01 to 82")
    w2s = q["w2s"]
    if type(w2s) is not list or not 1 <= len(w2s) <= 4:
        raise _no("w2s must list one to four W-2 statements.")
    for number, row in enumerate(w2s, 1):
        if type(row) is not dict or set(row) != set(W2):
            raise _no(f"w2s row {number} needs exactly: " + ", ".join(W2) + ".")
        if not isinstance(row["who"], str) or row["who"] not in ("taxpayer", "spouse") or row["who"] not in q:
            problems.append(f"w2s row {number} who must name a filer")
        problems += [f"w2s row {number} {n} is missing" for n in W2 if not str(row[n]).strip()]
        problems += _text_problems(f"w2s row {number}",
                                   {"name": row["employer"], **{n: row[n] for n in ("street", "city", "state", "zip")}})
        problems += too_wide([(f"w2s row {number} {n}", row[n], W2_WIDTHS[n])
                              for n in ("employer", "street", "city", "state", "zip")], 8)
        if not re.fullmatch(r"[0-9]{2}-[0-9]{7}", str(row["employer_ein"])):
            problems.append(f"w2s row {number} employer_ein must be written 00-0000000")
        _money(row["ms_wages"], "ms_wages")
        _money(row["ms_withholding"], "ms_withholding")
    if problems:
        raise _no("; ".join(problems) + ".")


def _whole(value):
    """Cents of 50 or more round up, as the instructions say."""
    return Decimal(str(value)).quantize(Decimal(1), ROUND_HALF_UP)


def compute(q):
    """The Form 80-105 result for a simple resident return."""
    require_state_package("MS")
    _checked(q)
    joint = q["filing_status"] == "married_joint"
    # Each 80-107 row is rounded first, so the schedule adds up to the return.
    wages = {who: sum((_whole(r["ms_wages"]) for r in q["w2s"] if r["who"] == who), Decimal(0))
             for who in ("taxpayer", "spouse")}
    withheld = sum((_whole(r["ms_withholding"]) for r in q["w2s"]), Decimal(0))
    estimates = _money(q.get("estimated_payments", "0"), "estimated_payments")
    return compute_80_105(filing_status=q["filing_status"], reviewed=True,
                          income={"38": {k: str(v) for k, v in wages.items() if k == "taxpayer" or joint}},
                          withholding=str(withheld), estimated_payments=str(estimates))


def digest(q):
    content = {"input": q, "result": compute(q)}
    raw = json.dumps(content, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)
    return sha256(raw.encode("utf-8")).hexdigest()


def _on_time(q, date):
    """Interest and penalties are not figured, so refuse whenever they would apply."""
    lines = print_states.line_values(compute(q))
    number = lambda n: Decimal(str(lines.get(n) or 0))
    tax, paid = number("23"), number("28")
    if number("35") > 0 and _date.fromisoformat(date) > DUE:
        raise _no("A balance due after April 15, 2026 owes interest and penalty, which are not figured.",
                  "Figure Form 80-320 and complete this return by hand.")
    if tax > 200 and paid < tax * Decimal("0.8"):
        raise _no("Less than 80% of the tax was prepaid, so underestimate interest is owed and is not figured.",
                  "Figure Form 80-320 and complete this return by hand.")


def approve(q, *, reviewer, date, digest):
    signed(reviewer, date)
    if digest != globals()["digest"](q):
        raise _no("The return has changed since it was reviewed.", "Review the current draft and approve its digest.")
    _on_time(q, date)
    return {"form": "ms-80-105", "tax_year": 2025, "reviewer": reviewer.strip(), "date": date, "digest": digest}


def check(approval, q):
    if type(approval) is not dict or approval.get("form") != "ms-80-105" or approval.get("tax_year") != 2025:
        raise _no("This is not an approval of this return.", "Approve this return and pass that approval.")
    signed(approval.get("reviewer"), approval.get("date"))
    if approval.get("digest") != digest(q):
        raise _no("The return has changed since it was approved.", "Review it again and record a new approval.")
    _on_time(q, approval["date"])


def templates():
    """{map name: (map, blank PDF bytes)} for the two pinned forms, or None when one is missing."""
    out = {}
    for name in ("MS-2025", "MS-107-2025"):
        data = json.loads((print_states._MAPS / f"{name}.json").read_text(encoding="utf-8"))
        path = reference_path("state-local", "US-MS", "2025", data["file"])
        if not path.is_file() or sha256(path.read_bytes()).hexdigest() != data["sha256"]:
            return None
        out[name] = (data, path.read_bytes())
    return out


def _rects(blank):
    """{(page number, field name): [rects]} for the fillable boxes of the blank form."""
    out = {}
    for number, page in enumerate(PdfReader(BytesIO(blank)).pages, 1):
        for ref in page.get("/Annots", []):
            widget = ref.get_object()
            name = widget.get("/T") or widget["/Parent"].get_object().get("/T")
            out.setdefault((number, str(name)), []).append([float(v) for v in widget["/Rect"]])
    return out


def _identity(q):
    """[(page, field name, which box of that name, text)] for each form."""
    person, address = q["taxpayer"], q["address"]
    main = [(1, "Taxpayer First Name", 0, person["first"]), (1, "Taxpayer Last Name", 0, person["last"]),
            (1, "SSN", 0, person["ssn"]), (2, "Page2SSN", 0, person["ssn"]), (3, "Page3SSN", 0, person["ssn"]),
            (1, "Address", 0, address["street"]), (1, "City", 0, address["city"]), (1, "State", 0, address["state"]),
            (1, "Zip", 0, address["zip"]), (1, "County Code", 0, address["county_code"]),
            # The five filing status boxes share one name; the first is joint, the fifth single.
            (1, "Filing St", 0 if q["filing_status"] == "married_joint" else 4, "X")]
    if "spouse" in q:
        spouse = q["spouse"]
        main += [(1, "Spouse First Name", 0, spouse["first"]), (1, "Spouse Last Name", 0, spouse["last"]),
                 (1, "Spouse SSN", 0, spouse["ssn"])]
    w2 = [(1, "Taxpayer Name", 0, f"{person['first']} {person['last']}")]
    for n, row in enumerate(q["w2s"], 1):
        who = q[row["who"]]
        w2 += [(1, f"Check Box{n}", 0, "X"), (1, f"{n}PayerID", 0, row["employer_ein"]),
               (1, f"{n}Taxpayer Name", 0, f"{who['first']} {who['last']}"),
               # The form's own field names misspell "Taxpayer" after the first block.
               (1, f"{n}{'Taxpayer' if n == 1 else 'Txpayer'} Social Security Number", 0, who["ssn"]),
               (1, f"{n}{'Mississippi' if n == 1 else 'Mssissippi'} Taxable Income", 0,
                str(_whole(row["ms_wages"]))),
               (1, f"{n}{'Mississippi' if n == 1 else 'Mssissippi'} Withholding Only", 0,
                str(_whole(row["ms_withholding"]))),
               (1, f"{n}Employer or payer name", 0, row["employer"]), (1, f"{n}Address", 0, row["street"]),
               (1, f"{n}City", 0, row["city"]), (1, f"{n}State", 0, row["state"]), (1, f"{n}Zip", 0, row["zip"])]
    return {"MS-2025": main, "MS-107-2025": w2}


def _write(pdf, rects, entries):
    """Left-aligned identity text drawn into the boxes of an already flattened page."""
    writer = PdfWriter(clone_from=PdfReader(BytesIO(pdf)))
    font = writer._add_object(DictionaryObject({
        NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"),
        NameObject("/BaseFont"): NameObject("/Helvetica")}))
    for number, page in enumerate(writer.pages, 1):
        commands = []
        for entry_page, name, index, text in entries:
            if entry_page != number:
                continue
            x0, y0, x1, y1 = rects[(number, name)][index]
            size = max(6.0, min(9.0, (y1 - y0) * 0.7, (x1 - x0 - 3) / (0.55 * max(1, len(text)))))
            escaped = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
            commands.append(print_states._text(x0 + 2, y0 + 3, size, escaped))
        if commands:
            print_states._overlay(writer, page, font, "q 0 g " + " ".join(commands) + " Q")
    out = BytesIO()
    writer.write(out)
    return out.getvalue()


def build_pdf(q, *, approval=None):
    """80-105 then 80-107. Every page is stamped unless ``approval`` matches this exact return."""
    result = compute(q)
    if approval is not None:
        check(approval, q)
    found = templates()
    if found is None:
        raise _no("The pinned 2025 Mississippi PDFs are not downloaded.",
                  "Run scripts/fetch_pinned_references.py for data/ms-2025-sources-sha256.json.")
    identity = _identity(q)
    stamp = None if approval is not None else "DRAFT - NOT FOR FILING"
    writer = PdfWriter()
    for name, (data, blank) in found.items():
        values = print_states._amounts(data, result) if name == "MS-2025" else {}
        pdf = print_states.render(blank, data["lines"], values, data.get("grouped", False), data.get("keep"),
                                  key=data["form"], stamp=stamp)
        writer.append(PdfReader(BytesIO(_write(pdf, _rects(blank), identity[name]))))
    out = BytesIO()
    writer.write(out)
    return out.getvalue()
