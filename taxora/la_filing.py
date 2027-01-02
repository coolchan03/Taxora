"""Drafts and approved filing copies of a simple 2025 Louisiana resident return (Form IT-540).

Built: single or married filing jointly, wages, standard deduction, no dependents, age boxes,
credits, use tax or road usage fee; refund by paper check. The blank has no fillable boxes, so the
identity positions below were measured on the pinned PDF (points, from the bottom left).
W-2s must be paperclipped to the printed return.
"""
import json
import re
from datetime import date as _date, datetime
from decimal import Decimal
from hashlib import sha256
from io import BytesIO

from pypdf import PdfReader, PdfWriter
from pypdf.generic import DictionaryObject, NameObject

from . import print_states
from .diagnostics import refuse
from .filing_approval import signed
from .ms_filing import _text_problems
from .reference_files import reference_path
from .release_scope import require_state_package
from .state_la_it540 import compute_it540
from .text_fit import ssn_problems, too_wide

STATUS = {"single": 1, "married_joint": 2}
CONFIRM_NOT = ("has_dependents", "age_65_or_older", "itemizes", "other_income", "adjustments", "credits",
               "use_tax_or_road_usage_fee", "donations_or_penalties", "amended", "decedent", "name_or_address_change",
               "itin")
DUE = _date(2026, 5, 15)
# Box widths in points, measured on the pinned 2025 IT-540.
WIDTHS = {"first": 150, "last": 118, "street": 226, "city": 226, "state": 28, "zip": 80}
PARTS = {"filing_status", "taxpayer", "spouse", "address", "confirm", "w2s", "estimated_payments", "phone"}
PERSON = ("first", "last", "ssn", "birth_date")
# The booklet's first page is an advertisement; the return is pages 2-5.
PAGES = [2, 3, 4, 5]


def _no(message, fix="Correct the return input."):
    return refuse("Form IT-540", "filing copy", message, fix)


def _money(value, name):
    if not re.fullmatch(r"\d{1,9}(\.\d{1,2})?", str(value)):
        raise _no(f"{name} must be an amount of zero or more, such as 1234.56.")
    return Decimal(str(value))


def _checked(q):
    if type(q) is not dict or set(q) - PARTS:
        raise _no("The return has unknown parts.", "Use only: " + ", ".join(sorted(PARTS)) + ".")
    missing = sorted(PARTS - {"spouse", "estimated_payments"} - set(q))
    if missing:
        raise _no("The return is missing: " + ", ".join(missing) + ".")
    if not isinstance(q["filing_status"], str) or q["filing_status"] not in STATUS:
        raise _no("filing_status must be single or married_joint.")
    if (q["filing_status"] == "married_joint") != ("spouse" in q):
        raise _no("Give spouse exactly when the return is joint.")
    confirm = q["confirm"]
    bad = [n for n in CONFIRM_NOT if type(confirm) is not dict or confirm.get(n) is not False]
    if bad or set(confirm) - set(CONFIRM_NOT):
        raise _no("A filing copy needs these answered false: " + ", ".join(bad or sorted(confirm)) + ".",
                  "A return where one of these is true needs pages this printer does not produce.")
    problems = []
    for who in ("taxpayer", "spouse"):
        if who not in q:
            continue
        person = q[who]
        if type(person) is not dict or set(person) != set(PERSON):
            raise _no(f"{who} needs " + ", ".join(PERSON) + ".")
        problems += [f"{who} {n} is missing" for n, v in person.items() if not isinstance(v, str) or not v.strip()]
        text = {n: person[n] for n in ("first", "last")}
        problems += _text_problems(who, text) + too_wide([(f"{who} {k}", v, WIDTHS[k]) for k, v in text.items()], 9)
        if str(person["ssn"]).startswith("9"):
            problems.append(f"{who} has an ITIN, whose box this printer does not mark")
        if not re.fullmatch(r"[0-9]{3}-[0-9]{2}-[0-9]{4}", str(person["ssn"])):
            problems.append(f"{who} ssn must be written 000-00-0000")
        born = None
        if re.fullmatch(r"[0-9]{2}/[0-9]{2}/[0-9]{4}", str(person["birth_date"])):
            try:
                born = datetime.strptime(person["birth_date"], "%m/%d/%Y").date()
            except ValueError:
                pass
        if born is None or not _date(1900, 1, 1) <= born <= _date(2025, 12, 31):
            problems.append(f"{who} birth_date must be a real date written MM/DD/YYYY")
        elif born <= _date(1961, 1, 1):
            problems.append(f"{who} was 65 or older in 2025, which the age box and deductions do not cover here")
    address = q["address"]
    wanted = ("street", "city", "state", "zip")
    if type(address) is not dict or set(address) - set(wanted):
        raise _no("address takes only " + ", ".join(wanted) + ".")
    problems += [f"address {n} is missing" for n in wanted
                 if not isinstance(address.get(n), str) or not address[n].strip()]
    problems += _text_problems("address", address)
    problems += too_wide([(f"address {k}", v, WIDTHS[k]) for k, v in address.items() if k in WIDTHS], 9)
    problems += ssn_problems({who: q[who]["ssn"] for who in ("taxpayer", "spouse") if who in q})
    if not re.fullmatch(r"[0-9]{3}-?[0-9]{3}-?[0-9]{4}", str(q["phone"])):
        problems.append("phone must be a ten digit daytime number")
    w2s = q["w2s"]
    if type(w2s) is not list or not 1 <= len(w2s) <= 20:
        raise _no("w2s must list the W-2 statements.")
    for number, row in enumerate(w2s, 1):
        if (type(row) is not dict or set(row) != {"who", "wages", "la_withholding"}
                or not isinstance(row["who"], str) or row["who"] not in ("taxpayer", "spouse") or row["who"] not in q):
            raise _no(f"w2s row {number} needs who (a filer), wages and la_withholding.")
        _money(row["wages"], "wages")
        _money(row["la_withholding"], "la_withholding")
    if problems:
        raise _no("; ".join(problems) + ".")


def compute(q):
    """The IT-540 result for a simple resident return."""
    require_state_package("LA")
    _checked(q)
    total = lambda key: str(sum((Decimal(str(r[key])) for r in q["w2s"]), Decimal(0)))
    return compute_it540(filing_status=STATUS[q["filing_status"]], federal_agi=total("wages"), reviewed=True,
                         payments={"withholding": total("la_withholding"),
                                   "estimated": str(_money(q.get("estimated_payments", "0"), "estimated_payments"))})


def digest(q):
    content = {"input": q, "result": compute(q)}
    raw = json.dumps(content, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)
    return sha256(raw.encode("utf-8")).hexdigest()


def _on_time(q, date):
    """Interest and penalties are not figured, so refuse whenever they would apply."""
    if Decimal(str(compute(q).get("39") or 0)) > 0 and _date.fromisoformat(date) > DUE:
        raise _no("A balance due after May 15, 2026 owes interest and penalty, which are not figured.",
                  "Figure lines 43 to 45 and complete this return by hand.")


def approve(q, *, reviewer, date, digest):
    signed(reviewer, date)
    if digest != globals()["digest"](q):
        raise _no("The return has changed since it was reviewed.", "Review the current draft and approve its digest.")
    _on_time(q, date)
    return {"form": "la-it540", "tax_year": 2025, "reviewer": reviewer.strip(), "date": date, "digest": digest}


def check(approval, q):
    if type(approval) is not dict or approval.get("form") != "la-it540" or approval.get("tax_year") != 2025:
        raise _no("This is not an approval of this return.", "Approve this return and pass that approval.")
    signed(approval.get("reviewer"), approval.get("date"))
    if approval.get("digest") != digest(q):
        raise _no("The return has changed since it was approved.", "Review it again and record a new approval.")
    _on_time(q, approval["date"])


def template():
    """(map, blank PDF bytes) of the pinned IT-540, or None when it is missing."""
    data = json.loads((print_states._MAPS / "LA-540-2025.json").read_text(encoding="utf-8"))
    path = reference_path("state-local", "US-LA", "2025", data["file"])
    if not path.is_file() or sha256(path.read_bytes()).hexdigest() != data["sha256"]:
        return None
    return data, path.read_bytes()


def _cells(text, left, width, y, size=9):
    """One character centred in each box of a row."""
    return [(left + width * i + width / 2 - 0.28 * size, y, size, c) for i, c in enumerate(text) if c != " "]


def _identity(q, lines):
    """{return page: [(x, y, size, text)]}."""
    out = {page: [] for page in PAGES}
    first = out[2]
    for who, name_y, ssn_y, dob_x in (("taxpayer", 699, 697, 54), ("spouse", 675, 662, 183.5)):
        if who not in q:
            continue
        person = q[who]
        first += [(97, name_y, 9, person["first"]), (263, name_y, 9, person["last"])]
        first += _cells(person["ssn"].replace("-", ""), 445, 14.45, ssn_y)
        first += _cells(person["birth_date"].replace("/", ""), dob_x, 14.5, 577)
    address = q["address"]
    first += [(97, 651, 9, address["street"]), (97, 627, 9, address["city"]), (328, 627, 9, address["state"]),
              (357, 627, 9, address["zip"]), (65, 484, 12, str(STATUS[q["filing_status"]]))]
    first += _cells(q["phone"].replace("-", ""), 430, 14.45, 626)
    last4 = re.sub(r"[^A-Za-z]", "", q["taxpayer"]["last"]).upper()[:4]
    ssn = q["taxpayer"]["ssn"].replace("-", "")
    for page in (3, 4, 5):
        out[page] += _cells(ssn, 445, 14.45, 734)
    out[3] += _cells(last4, 313.5, 14.6, 50)
    out[4] += _cells(last4, 313.5, 14.6, 50)
    out[5] += _cells(last4, 75, 14.6, 112)
    out[4] += [(289, 702, 10, "X"), (289, 650, 10, "X")]        # no use tax due; no road usage fee due
    if Decimal(str(lines["38"])):
        out[4].append((396, 196, 11, "2"))                      # refund by paper check
    return out


def _write(pdf, entries):
    writer = PdfWriter(clone_from=PdfReader(BytesIO(pdf)))
    font = writer._add_object(DictionaryObject({
        NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"),
        NameObject("/BaseFont"): NameObject("/Helvetica")}))
    for number, page in zip(PAGES, writer.pages):
        commands = [print_states._text(x, y, size, text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)"))
                    for x, y, size, text in entries[number]]
        if commands:
            print_states._overlay(writer, page, font, "q 0 g " + " ".join(commands) + " Q")
    out = BytesIO()
    writer.write(out)
    return out.getvalue()


def build_pdf(q, *, approval=None):
    """The four return pages. Every page is stamped unless ``approval`` matches this exact return."""
    result = compute(q)
    if approval is not None:
        check(approval, q)
    found = template()
    if found is None:
        raise _no("The pinned 2025 IT-540 is not downloaded.",
                  "Run scripts/fetch_pinned_references.py for data/la-2025-sources-sha256.json.")
    data, blank = found
    values = print_states._amounts(data, result)
    for line in ("9a", "9b", "9c", "9d"):       # the form says to leave these blank without itemizing
        values.pop(line, None)
    stamp = None if approval is not None else "DRAFT - NOT FOR FILING"
    pdf = print_states.render(blank, data["lines"], values, data.get("grouped", False), PAGES, key=data["form"],
                              stamp=stamp)
    return _write(pdf, _identity(q, result))
