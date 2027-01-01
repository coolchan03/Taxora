"""Review copy of a built Form 1065 return on the pinned official 2025 IRS PDFs.

Fills Form 1065 page 1, Schedule B with the Designation of Partnership Representative, Schedule K
and the Analysis of Net Income (Loss), Schedules L, M-1 and M-2 (every page of f1065--2025.pdf)
and one Schedule K-1 per partner
(f1065sk1--2025.pdf), from `form1065_return.build(...)["forms"]`. Every page is
flattened, so the K-1 copies cannot share field values. The name line is marked
"DRAFT - NOT FOR FILING": the return path does not authorize filing.
Only a reviewer's approval (taxora.filing_approval) prints a copy without that wording.

Statement pages follow: after each partner's K-1, that partner's box 20 code Z (Section 199A)
statement and each coded box that has more codes than printed slots (the box shows "* STMT");
after the K-1s, the page 1 line 21 other deductions statement and Schedule B question 3a/3b rows
past the fifth. The Paid Preparer Use Only names and numbers and the "May the IRS discuss" box
are filled from the preparer input; signatures and dates are left for the signers. Zero amounts
and zero counts are left blank.

With whole_dollars (the return input's "whole_dollars": true) every amount prints in whole
dollars and each K-1 line is spread so the partners still add up (whole_dollar_k1s).

Field names were matched to printed line numbers by their position on the 2025 forms;
tests/test_form1065_pdf.py reads the printed text back from the filled pages.  Page 1
item H box (3) prints the reviewed "Other (specify)" method text (map key p1:w17).
Optional reviewed page 1 header print inputs (``header_print`` on page1_fields, form_values,
review_pdf, return_pdf and build_1065_pdf; 2025 form only) fill the tax year space (beginning
MM-DD and fixed 2025, ending MM-DD and the two-digit year: map keys w1, w2, w3), the split
address boxes (street w8, room/suite w9, city w12, state w13, country w14, ZIP w15), item K
boxes 1 and 2 (aggregated section 465 / grouped section 469 activities: cb10, cb11) and the
lines 32b-32d direct deposit boxes (routing w21, account w22, checking cb12, savings cb13).
The general partner signature and date stay blank for the signer, and the preparer's
signature and date stay blank.  The 2024 map has none of these keys, so 2024 refuses
``header_print``.

``build_1065_pdf`` builds the mapped official PDF set through ``taxora.print_set`` and
``taxora.pdf_fill``: Form 1065 pages 1-6, one Schedule K-1 per partner, and the required
attachments (Form 4562, Form 4797, Form 8825, Schedule D (Form 1065)) in IRS attachment
sequence order. Statement pages and attachments without a mapped template (Schedules B-1
and B-2, Schedules K-2/K-3) are listed in the manifest instead of being silently dropped.
"""
from contextvars import ContextVar
from datetime import date
from decimal import ROUND_FLOOR, ROUND_HALF_UP, Decimal
import logging
import re
from types import SimpleNamespace
from hashlib import sha256
from io import BytesIO
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from pypdf.generic import ArrayObject, DecodedStreamObject, DictionaryObject, NameObject
from textwrap import wrap

from . import business_attachments, filing_approval, form4562_amortization
from .field_map_generated import field_for, mapped_lines
from .individual_payroll import WorkpaperError, guided
from .print_set import PrintSetError, build_return_set
from .reference_files import reference_path

FORM = reference_path("federal", "irs", "2025", "f1065--2025.pdf")
K1_FORM = reference_path("federal", "irs", "2025", "f1065sk1--2025.pdf")
PIN = "0f19f556e12ef53c41ba27e5930b4373103f3abcf64693c4ea686451b2a8f56f"
K1_PIN = "66098d4d48537ce2dac1f093d6351567957896e5843d8c524823b380068f6547"
DRAFT = "DRAFT - NOT FOR FILING"

PAGE1 = {"1a": 19, "1b": 20, "1c": 21, **{str(n): n + 20 for n in range(2, 16)},
         "16a": 36, "16b": 37, "16c": 38, **{str(n): n + 22 for n in range(17, 32)}, "32a": 54}
HEADER = {"A": "f1_11[0]", "B": "f1_12[0]", "C": "f1_13[0]", "D": "f1_14[0]", "E": "f1_15[0]",
          "F": "f1_16[0]", "I": "f1_18[0]"}
# Optional reviewed page 1 header print inputs (2025 form). Widget names checked against
# the printed boxes of f1065--2025.pdf page 1 (the "w" map keys in 1065-2025.json):
# w1/w2/w3 = tax year beginning MM-DD, ending MM-DD and the two ending-year digits (the
# form prints "tax year beginning ___, 2025, ending ___, 20___"); w8/w9/w12/w13/w14/w15 =
# street, room or suite, city, state, country, ZIP; cb10/cb11 = item K boxes (1)/(2);
# w21/w22/cb12/cb13 = lines 32b-32d routing, account, checking, savings.
HEADER_PRINT_KEYS = ("tax_year_begin", "tax_year_end", "tax_year_end_year", "address", "item_k",
                     "direct_deposit")
ADDRESS_FIELDS = {"street": "f1_05[0]", "suite": "f1_06[0]", "city": "f1_07[0]", "state": "f1_08[0]",
                  "country": "f1_09[0]", "zip": "f1_10[0]"}
ITEM_K_BOXES = {"1": "c1_8[0]", "2": "c1_9[0]"}
DEPOSIT_TEXT = {"routing_number": "f1_55[0]", "account_number": "f1_56[0]"}
DEPOSIT_BOXES = {"checking": "c1_10[0]", "savings": "c1_10[1]"}
# Keys are header()'s item G box numbers: initial, final, name change, address change, amended.
G_BOXES = {"1": "c1_1[0]", "2": "c1_2[0]", "3": "c1_3[0]", "4": "c1_4[0]", "5": "c1_5[0]"}
H_BOXES = {"1": ("c1_6[0]", "/1"), "2": ("c1_6[1]", "/2"), "3": ("c1_6[2]", "/3")}

K_LINES = ("1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5", "6a", "6b", "6c", "7", "8", "9a", "9b",
           "9c", "10", None, "11", "12", "13a", "13b", "13c", None, "13d", None, "13e", "14a", "14b",
           "14c", "15a", "15b", "15c", None, "15d", None, "15e", None, "15f", "17a", "17b", "17c",
           "17d", "17e", "17f", "18a", "18b", "18c", "19a", "19b", "20a", "20b", "20c", "21")
SCHEDULE_K = {line: f"f5_{i:02}[0]" for i, line in enumerate(K_LINES, 1) if line}
K_BOXES = {"16a": "c5_1[0]", "16b": "c5_2[0]"}
PARTNER_TYPES = ("corporate", "individual_active", "individual_passive", "partnership",
                 "exempt_organization", "nominee_other")
L_LINES = ("1", "2a", "2b", "3", "4", "5", "6", "7a", "7b", "8", "9a", "9b", "10a", "10b", "11", "12a",
           "12b", "13", "14", "15", "16", "17", "18", "19a", "19b", "20", "21", "22")
M1 = {"1": 126, "2": 128, "3": 129, "4a": 130, "4b": 131, "4": 132, "5": 133, "6a": 134, "6": 136,
      "7a": 137, "7": 139, "8": 140, "9": 141}
M2 = {"1": 142, "2a": 143, "2b": 144, "3": 145, "4": 147, "5": 148, "6a": 149, "6b": 150, "7": 153,
      "8": 154, "9": 155}

# Schedule K-1 Part III: single boxes, then (code field, amount field) slots per coded box.
K1_SINGLE = {"1": 34, "2": 35, "3": 36, "4a": 37, "4b": 38, "4c": 39, "5": 40, "6a": 41, "6b": 42,
             "6c": 43, "7": 44, "8": 45, "9a": 46, "9b": 47, "9c": 48, "10": 49, "12": 54, "21": 66}
_RIGHT = "topmostSubform[0].Page1[0].RightCol[0]"
K1_SLOTS = {
    "11": [("f1_50[0]", "f1_51[0]"), ("f1_52[0]", "f1_53[0]")],
    "13": [("Line13[0]", "f1_55[0]"), ("f1_56[0]", "f1_57[0]"), ("f1_58[0]", "f1_59[0]")],
    "14": [("Line14[0]", "f1_60[0]"), ("f1_61[0]", "f1_62[0]")],
    "15": [("Line15[0]", "f1_63[0]"), ("f1_64[0]", "f1_65[0]")],
    "17": [("Line17[0]", "f1_79[0]"), ("f1_80[0]", "f1_81[0]"), ("f1_82[0]", "f1_83[0]")],
    "18": [("Line18[0]", "f1_84[0]"), ("f1_85[0]", "f1_86[0]"), ("f1_87[0]", "f1_88[0]")],
    "19": [("Line19[0]", "f1_89[0]"), ("f1_90[0]", "f1_91[0]")],
    "20": [("Line20[0]", "f1_92[0]"), ("f1_93[0]", "f1_94[0]"), ("f1_95[0]", "f1_96[0]"),
           ("f1_97[0]", "f1_98[0]")],
}
K1_L = {"beginning": 26, "contributions": 27, "current_year_income_loss": 28,
        "other_increase_decrease": 29, "withdrawals_distributions": 30, "ending": 31}


_WHOLE = ContextVar("whole_dollars", default=False)


def _whole(value):
    """Round to whole dollars: under 50 cents down, 50 to 99 cents up (i1065, Rounding Off)."""
    return Decimal(value).quantize(Decimal(1), rounding=ROUND_HALF_UP)


def _text(value):
    value = Decimal(value)
    return f"{_whole(value):.0f}" if _WHOLE.get() else f"{value:.2f}"


def _amount(value):
    if value is None or isinstance(value, str):
        return ""
    value = Decimal(value)
    if _WHOLE.get():
        value = _whole(value)
    return "" if value == 0 else _text(value)


def whole_dollar_k1s(k1s):
    """Each partner's K-1 with whole-dollar amounts that still add up across partners.

    For every line, the partners' rounded amounts add up to the rounded total of their exact
    amounts (which is the Schedule K amount for an allocated line): each amount is first taken
    down to the dollar, and the dollars still missing go to the largest dropped fractions, ties
    to the partner listed first. Text entries (for example "STMT") are kept as they are.
    """
    out = {p: SimpleNamespace(rows=[SimpleNamespace(line=r.line, amount=r.amount) for r in k1.rows])
           for p, k1 in k1s.items()}
    lines = {}
    for p in sorted(out):
        for row in out[p].rows:
            if row.amount is not None and not isinstance(row.amount, str):
                lines.setdefault(row.line, []).append(row)
    for rows in lines.values():
        exact = [Decimal(r.amount) for r in rows]
        floors = [v.quantize(Decimal(1), rounding=ROUND_FLOOR) for v in exact]
        missing = int(_whole(sum(exact)) - sum(floors))
        order = sorted(range(len(rows)), key=lambda i: (-(exact[i] - floors[i]), i))
        for i, row in enumerate(rows):
            row.amount = floors[i]
        for i in order[:missing]:
            rows[i].amount = floors[i] + 1
    return out


def _template(path, pin):
    try:
        data = path.read_bytes()
    except OSError:
        raise guided("Form 1065", "printed form",
            f"The official form {path.name} is not in the reference folder.",
            f"Put {path.name} from the official IRS source in the reference folder.") from None
    if sha256(data).hexdigest() != pin:
        raise guided("Form 1065", "printed form",
            f"{path.name} does not match its pinned SHA-256.",
            f"Replace {path.name} with the revision whose SHA-256 Taxora pins.")
    return data


def _names(page):
    """Map short field names (f1_04[0], Line13[0]) to the widget's own /T on this page."""
    out = {}
    for ref in page.get("/Annots", []):
        widget = ref.get_object()
        if "/T" in widget:
            out.setdefault(str(widget["/T"]), str(widget["/T"]))
    return out


def _fill(writer, page, fields):
    known = _names(page)
    missing = sorted(set(fields) - set(known))
    if missing:
        raise guided("Form 1065", "printed form",
            f"Form field {missing[0]} is not on the page.",
            f"Check that the reference copy is the pinned revision; field {missing[0]} is mapped but not on this page.")
    writer.update_page_form_field_values(page, {k: v for k, v in fields.items() if v != ""},
                                         auto_regenerate=False, flatten=True)
    # Drop the now-printed widgets, filled or not, so the copy is static.
    page[NameObject("/Annots")] = ArrayObject(
        a for a in page.get("/Annots", []) if a.get_object().get("/Subtype") != "/Widget")


def _print_line(value, label, limit):
    if type(value) is not str or not value.strip():
        raise guided("Form 1065", "page 1 header",
            f"Form 1065 header print {label} must be one line of text.",
            f"Enter header print {label} as a non-blank line of text.")
    text = value.strip()
    if len(text) > limit or any(ord(c) < 32 for c in text):
        raise guided("Form 1065", "page 1 header",
            f"Form 1065 header print {label} must be one line of at most {limit} characters.",
            f"Shorten header print {label} to one line of at most {limit} characters.")
    return text


def _month_day(value, label):
    if type(value) is not str or not re.fullmatch(r"[0-9]{2}-[0-9]{2}", value):
        raise guided("Form 1065", "page 1 header",
            f"Form 1065 header print {label} must be MM-DD (for example 07-01).",
            f"Enter header print {label} as MM-DD.")
    try:
        date(2000, int(value[:2]), int(value[3:]))
    except ValueError:
        raise guided("Form 1065", "page 1 header",
            f"Form 1065 header print {label} is not a calendar day.",
            f"Correct header print {label} to a real month and day.") from None
    return value


def _header_print_fields(header_print, address_line=""):
    """Validated page 1 widget values for the optional reviewed header print inputs (2025)."""
    if header_print is None:
        return {}
    if type(header_print) is not dict:
        raise guided("Form 1065", "page 1 header",
            "Form 1065 header print inputs must be a mapping.",
            "Give header_print as a mapping of names to values, or leave it out.")
    unknown = sorted(set(header_print) - set(HEADER_PRINT_KEYS))
    if unknown:
        raise guided("Form 1065", "page 1 header",
            "Form 1065 header print input has unknown key(s): " + ", ".join(unknown) + ".",
            f"Remove the unknown keys; header_print takes only {', '.join(HEADER_PRINT_KEYS)}.")
    out = {}
    year_keys = ("tax_year_begin", "tax_year_end", "tax_year_end_year")
    given = [k for k in year_keys if k in header_print]
    if given and len(given) != 3:
        raise guided("Form 1065", "tax year dates",
            "Form 1065 tax year print needs tax_year_begin, tax_year_end and "
            "tax_year_end_year together.",
            "Give all three of tax_year_begin, tax_year_end and tax_year_end_year, or none of them.")
    if given:
        begin = _month_day(header_print["tax_year_begin"], "tax_year_begin")
        end = _month_day(header_print["tax_year_end"], "tax_year_end")
        yy = header_print["tax_year_end_year"]
        if type(yy) is not str or not re.fullmatch(r"[0-9]{2}", yy):
            raise guided("Form 1065", "tax year dates",
                "Form 1065 header print tax_year_end_year must be the two-digit year "
                "(for example 26).",
                "Enter tax_year_end_year as two digits.")
        try:
            start = date(2025, int(begin[:2]), int(begin[3:]))
            finish = date(2000 + int(yy), int(end[:2]), int(end[3:]))
        except ValueError:
            raise guided("Form 1065", "tax year dates",
                "Form 1065 tax year dates are not calendar days.",
                "Correct tax_year_begin and tax_year_end to real dates in their years.") from None
        if finish < start or finish > date(2026, 12, 31):
            raise guided("Form 1065", "tax year dates",
                "Form 1065 tax year must begin in 2025 and end in 2025 or 2026; "
                "check the beginning and ending dates.",
                "Set a beginning date in 2025 and an ending date on or after it, no later than December 31, 2026.")
        out.update({"f1_01[0]": begin, "f1_02[0]": end, "f1_03[0]": yy})
    if "address" in header_print:
        address = header_print["address"]
        if type(address) is not dict:
            raise guided("Form 1065", "address",
                "Form 1065 header print address must be a mapping.",
                "Give header_print address as a mapping of address parts, or leave it out.")
        bad = sorted(set(address) - set(ADDRESS_FIELDS))
        if bad:
            raise guided("Form 1065", "address",
                "Form 1065 header print address has unknown key(s): " + ", ".join(bad) + ".",
                f"Remove the unknown keys; address takes only {', '.join(ADDRESS_FIELDS)}.")
        if address_line and "street" in address:
            raise guided("Form 1065", "address",
                "Form 1065 address: give the single-line address or the address street "
                "part, not both.",
                "Remove address street from header_print, or remove the single-line address.")
        for key, field in ADDRESS_FIELDS.items():
            if key in address:
                out[field] = _print_line(address[key], f"address {key}", 60)
    if "item_k" in header_print:
        boxes = header_print["item_k"]
        if (type(boxes) is not list or any(type(b) is not str or b not in ITEM_K_BOXES for b in boxes)
                or len(set(boxes)) != len(boxes)):
            raise guided("Form 1065", "item K",
                "Form 1065 item K takes a list of boxes 1 (aggregated activities for section "
                "465 at-risk purposes) and/or 2 (grouped activities for section 469 passive "
                "activity purposes).",
                "Give item_k as a list containing \"1\" and/or \"2\", each once.")
        for box in boxes:
            out[ITEM_K_BOXES[box]] = "/1"
    if "direct_deposit" in header_print:
        dd = header_print["direct_deposit"]
        if type(dd) is not dict or set(dd) != {"routing_number", "account_number", "account_type"}:
            raise guided("Form 1065", "direct deposit",
                "Form 1065 direct deposit needs routing_number, account_number and "
                "account_type.",
                "Give direct_deposit with exactly routing_number, account_number and account_type.")
        routing, account, kind = dd["routing_number"], dd["account_number"], dd["account_type"]
        if type(routing) is not str or not re.fullmatch(r"[0-9]{9}", routing):
            raise guided("Form 1065", "direct deposit",
                "Form 1065 direct deposit routing_number must be 9 digits.",
                "Enter the routing number as exactly 9 digits.")
        if type(account) is not str or not re.fullmatch(r"[0-9]{1,17}", account):
            raise guided("Form 1065", "direct deposit",
                "Form 1065 direct deposit account_number must be 1 to 17 digits.",
                "Enter the account number as 1 to 17 digits, with no spaces or hyphens.")
        if kind not in DEPOSIT_BOXES:
            raise guided("Form 1065", "direct deposit",
                "Form 1065 direct deposit account_type must be checking or savings.",
                "Set account_type to \"checking\" or \"savings\".")
        out[DEPOSIT_TEXT["routing_number"]] = routing
        out[DEPOSIT_TEXT["account_number"]] = account
        out[DEPOSIT_BOXES[kind]] = "/1"
    return out


def page1_fields(forms, name, address="", header_print=None):
    head = forms["header"]["items"]
    extra = _header_print_fields(header_print, address)
    fields = {"f1_04[0]": f"{DRAFT} - {name}" if name else DRAFT, "f1_05[0]": address}
    fields.update(extra)
    fields.update({field: str(head[item]) for item, field in HEADER.items()
                   if head.get(item) not in (None, "")})
    if head.get("F") not in (None, ""):
        fields[HEADER["F"]] = _text(head["F"])  # item F total assets is an amount
    for box in head.get("G") or []:
        if box not in G_BOXES:
            raise guided("Form 1065", "item G",
                f"Item G box {box!r} is not on the 2025 form.",
                "Give item G box numbers \"1\" through \"5\" only.")
        fields[G_BOXES[box]] = "/1"
    if head.get("H") in H_BOXES:
        field, state = H_BOXES[head["H"]]
        fields[field] = state
    if head.get("H_other"):
        # Printed page 1 item H line "(3) Other (specify):"; map key p1:w17 (f1_17[0]).
        fields["f1_17[0]"] = head["H_other"]
    if head.get("J"):
        fields["c1_7[0]"] = "/1"
    prep = forms.get("preparer")
    if prep and prep["paid_preparer"]:
        p = prep["paid_preparer"]
        fields.update({"f1_57[0]": p["name"], "f1_58[0]": p["ptin"], "f1_59[0]": p["firm_name"],
                       "f1_60[0]": p["firm_ein"] or "", "f1_61[0]": p["firm_address"], "f1_62[0]": p["phone"]})
        if p["self_employed"]:
            fields["c1_12[0]"] = "/1"
        fields["c1_11[0]" if prep["irs_may_discuss"] else "c1_11[1]"] = "/1" if prep["irs_may_discuss"] else "/2"
    for row in forms["page1"].rows:
        if row.line in PAGE1:
            fields[f"f1_{PAGE1[row.line]:02}[0]"] = _amount(row.amount)
    return fields


def schedule_k_fields(forms):
    k = forms["schedule_k"]
    fields = {field: _amount(k["values"].get(line)) for line, field in SCHEDULE_K.items()}
    fields.update({field: "/1" for line, field in K_BOXES.items() if k["checkboxes"].get(line)})
    return fields


def page6_fields(forms):
    analysis = forms["analysis"]
    fields = {"f6_01[0]": _amount(analysis["line1"])}
    for row, start in (("general", 2), ("limited", 8)):
        for i, kind in enumerate(PARTNER_TYPES):
            fields[f"f6_{start + i:02}[0]"] = _amount(analysis["line2"][row][kind])
    if forms.get("schedule_l") is not None:
        rows = {r["line"]: r for r in forms["schedule_l"]["rows"]}
        for i, line in enumerate(L_LINES):
            for j, col in enumerate("abcd"):
                fields[f"f6_{14 + 4 * i + j:02}[0]"] = _amount(rows[line][col]) if line in rows else ""
    for key, table in (("schedule_m1", M1), ("schedule_m2", M2)):
        if forms.get(key) is not None:
            lines = forms[key]["lines"]
            fields.update({f"f6_{n}[0]": _amount(lines.get(line)) for line, n in table.items()})
    return fields


def k1_fields(k1, parts=None, partner=None):
    rows = {r.line: r.amount for r in k1.rows}
    fields = {f"f1_{n}[0]": _amount(rows.get(box)) for box, n in K1_SINGLE.items()}
    for box, slots in K1_SLOTS.items():
        coded = [(line[len(box):], amount) for line, amount in rows.items()
                 if line.startswith(box) and line[len(box):].isalpha() and line[len(box):].isupper()
                 and (amount == "STMT" or _amount(amount))]
        if len(coded) > len(slots):
            coded = coded[:len(slots) - 1] + [("*", "STMT")]
            # Codes not printed in the box: on the partner's statement (see k1_statements).
        for (code_field, amount_field), (code, amount) in zip(slots, coded):
            # i1065 line 17f: other AMT items go in box 17 as code F with an asterisk and a statement.
            starred = (box, code) == ("17", "F") or (amount == "STMT" and code != "*")
            fields[code_field] = f"{code}*" if starred else code
            fields[amount_field] = amount if amount == "STMT" else _amount(amount)
    fields.update({f"f1_{n}[0]": _amount(rows.get("L." + key)) or (_text(0) if "L." + key in rows else "")
                   for key, n in K1_L.items()})
    if parts is not None and partner is not None:
        fields.update(_parts_fields(parts, partner))
    else:
        fields["f1_7[0]"] = DRAFT
    return fields


def k1_statements(k1):
    """[(box, [(code, amount), ...])] for each coded box with more codes than printed slots."""
    rows = {r.line: r.amount for r in k1.rows}
    out = []
    for box, slots in K1_SLOTS.items():
        coded = [(line[len(box):], amount) for line, amount in rows.items()
                 if line.startswith(box) and line[len(box):].isalpha() and line[len(box):].isupper()
                 and (amount == "STMT" or _amount(amount))]
        if len(coded) > len(slots):
            out.append((box, coded[len(slots) - 1:]))
    return out


STATEMENT_WIDTH = 84
STATEMENT_ROWS = 44
COURIER = {"/Type": "/Font", "/Subtype": "/Type1", "/BaseFont": "/Courier", "/Encoding": "/WinAnsiEncoding"}


def _statement_lines(rows):
    """[(label, amount)] as fixed-width lines with a right-aligned amount column."""
    body = []
    for label, amount in rows:
        value = amount if isinstance(amount, str) else _text(amount)
        parts = wrap(str(label), STATEMENT_WIDTH - 22) or [""]
        body.extend(parts[:-1])
        body.append(f"{parts[-1]:{STATEMENT_WIDTH - 22}} {value:>21}")
    return body


def statements(forms):
    """[(title, body lines)] for every statement the filled forms point to."""
    out = []
    line21 = forms.get("line21_statement")
    if line21:
        body = _statement_lines([(r["description"], r["amount"]) for r in line21])
        total = sum((r["amount"] for r in line21), Decimal(0))
        body.append(f"{'Total (Form 1065, page 1, line 21)':{STATEMENT_WIDTH - 22}} {_text(total):>21}")
        out.append(("Form 1065, page 1, line 21 - Other deductions", body))
    kind = forms.get("amt_other_type")
    if kind and Decimal(forms["schedule_k"]["values"].get("17f") or 0) != 0:
        out.append(("Form 1065, Schedule K, line 17f - Other AMT items",
                    _statement_lines([(kind, forms["schedule_k"]["values"]["17f"])])))
    answers = forms["schedule_b"]["answers"]
    for k, (_, _, cols) in B_ROWS.items():
        rows = answers[f"{k}_rows"]
        if len(rows) > TABLE_ROWS:
            body = []
            for row in rows[TABLE_ROWS - 1:]:
                body.extend(wrap(" | ".join("" if row[c] is None else str(row[c]) for c in cols), STATEMENT_WIDTH))
            out.append((f"Schedule B (Form 1065), question {k}, continued ({' | '.join(cols)})", body))
    return out


def partner_statements(forms, partner):
    """[(title, body lines)] that go with one partner's Schedule K-1."""
    out = []
    for box, coded in k1_statements(forms["k1s"][partner]):
        out.append((f"Schedule K-1 for partner {partner}, box {box} - codes not printed in the box",
                    _statement_lines([(f"Code {code}", amount) for code, amount in coded])))
    kind = forms.get("amt_other_type")
    other_amt = {r.line: r.amount for r in forms["k1s"][partner].rows}.get("17F")
    if kind and other_amt not in (None, "") and Decimal(other_amt) != 0:
        out.append((f"Schedule K-1 for partner {partner}, box 17 code F* - other AMT items",
                    _statement_lines([(kind, other_amt)])))
    qbi = (forms.get("qbi_statements") or {}).get(partner)
    if qbi:
        first, *rest = qbi.splitlines()
        body = []
        for line in rest:
            body.extend(wrap(line.strip(), STATEMENT_WIDTH, subsequent_indent="    ") or [""])
        out.append((first, body))
    return out


def _append_statements(writer, identity, items, *, filing=False, heading="2025 Form 1065 statement"):
    font = DictionaryObject({NameObject(k): NameObject(v) for k, v in COURIER.items()})
    header = wrap(identity, STATEMENT_WIDTH)
    for title, body in items:
        capacity = STATEMENT_ROWS - len(header) - 3
        chunks = [body[i:i + capacity] for i in range(0, len(body), capacity)] or [[]]
        for n, chunk in enumerate(chunks, 1):
            page = writer.add_blank_page(width=612, height=792)
            page[NameObject("/Resources")] = DictionaryObject({
                NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})})
            title_line = heading if filing else f"{DRAFT}    {heading}"
            lines = [title_line, *header,
                     f"{title}    page {n} of {len(chunks)}", "-" * STATEMENT_WIDTH, *chunk]
            # Hex strings keep entered text apart from PDF operators.
            commands = ["BT /F1 10 Tf 14 TL 50 742 Td"]
            commands.extend(f"<{text.encode('cp1252', 'replace').hex()}> Tj T*" for text in lines)
            stream = DecodedStreamObject()
            stream.set_data(("\n".join(commands) + "\nET").encode("ascii"))
            page.replace_contents(stream)


def _parts_fields(parts, partner):
    """Schedule K-1 Parts I and II from the k1_parts_1_2 model and items M and N."""
    firm = parts["model"]["part_i"]
    p = next(x for x in parts["model"]["part_ii"] if x["partner_id"] == partner)
    fields = {"f1_6[0]": firm["A"], "f1_7[0]": f"{DRAFT}\n{firm['B']}", "f1_8[0]": firm["C"] or "",
              "f1_9[0]": p["E"], "f1_10[0]": p["F"], "f1_13[0]": p["I1"] or ""}
    checks = {"c1_3[0]": firm["D"], "c1_7[0]": p["I2"], "c1_9[0]": p["K2"], "c1_10[0]": p["K3"]}
    fields.update({k: "/1" for k, on in checks.items() if on})
    general = p["G"].startswith("General")
    fields["c1_4[0]" if general else "c1_4[1]"] = "/1" if general else "/2"
    foreign = p["H1"].startswith("Foreign")
    fields["c1_5[1]" if foreign else "c1_5[0]"] = "/2" if foreign else "/1"
    if p["H2"]:
        fields["c1_6[0]"] = "/1"
        if isinstance(p["H2"], dict):
            fields.update({"f1_11[0]": p["H2"].get("tin", ""), "f1_12[0]": p["H2"].get("name", "")})
    for row, (begin, end) in zip(("profit", "loss", "capital"), ((14, 15), (16, 17), (18, 19))):
        fields[f"f1_{begin}[0]"] = p["J"]["beginning"][row]
        fields[f"f1_{end}[0]"] = p["J"]["ending"][row]
    for kind, (begin, end) in zip(("nonrecourse", "qualified_nonrecourse_financing", "recourse"),
                                  ((20, 21), (22, 23), (24, 25))):
        fields[f"f1_{begin}[0]"] = _amount(p["K1"]["beginning"][kind])
        fields[f"f1_{end}[0]"] = _amount(p["K1"]["ending"][kind])
    m_n = parts["items_m_n"][partner]
    fields["c1_11[0]" if m_n["M"] else "c1_11[1]"] = "/1" if m_n["M"] else "/2"
    fields["f1_32[0]"] = _amount(m_n["N"]["beginning"])
    fields["f1_33[0]"] = _amount(m_n["N"]["ending"])
    return fields


# Schedule B (pages 2-4). Yes/No pairs: widget [0] is Yes (/1), [1] is No (/2).
B_YES_NO = {"2a": "c2_2", "2b": "c2_3", "3a": "c2_4", "3b": "c2_5", "4": "c2_6", "5": "c2_7", "6": "c2_8",
            "7": "c2_9", "8": "c2_10", "9": "c2_11", "12": "c3_5", "14": "c3_6", "16a": "c3_7", "16b": "c3_8",
            "19": "c3_9", "20": "c3_10", "21": "c3_11", "22": "c3_12", "23": "c3_13", "25": "c3_15",
            "27": "c3_16", "28": "c4_1", "29a": "c4_2", "29b": "c4_3", "30": "c4_4", "33": "c4_6"}
B_Q10 = {"10a": "c2_12", "10b": "c2_13", "10c": "c3_1", "10d": "c3_2"}
B_COUNTS = {"13a": "f3_4", "15": "f3_6", "17": "f3_7", "18": "f3_8", "26": "f3_11"}
B_BOXES = {"11": "c3_4", "32": "c4_5"}
B_ROWS = {"3a": (2, 4, ("name", "ein", "country", "percent_voting_stock")),
          "3b": (22, 5, ("name", "ein", "entity_type", "country", "max_percent_profit_loss_capital"))}
B_PAGE = {"2": 1, "3": 2, "4": 3}
PR_FIELDS = ("first_name", "last_name", "street", "city", "state", "zip", "phone")
TABLE_ROWS = 5


def _yes_no(field, answer):
    if answer is None:
        return {}
    return {f"{field}[0]": "/1"} if answer else {f"{field}[1]": "/2"}


def _count(value):
    return "" if not value else str(value)


def schedule_b_fields(forms):
    """Return {page index in f1065--2025.pdf: fields} for Schedule B and the PR designation."""
    b = forms["schedule_b"]
    a = b["answers"]
    fields = {}
    fields[f"c2_1[{'abcdef'.index(a['1'])}]"] = f"/{'abcdef'.index(a['1']) + 1}"
    if a.get("1_other"):
        fields["f2_01[0]"] = a["1_other"]
    for k, field in B_YES_NO.items():
        fields.update(_yes_no(field, a[k]))
    fields.update(_yes_no("c3_14", a["24a"] or a["24b"] or a["24c"]))
    for k, field in B_BOXES.items():
        if a[k]:
            fields[f"{field}[0]"] = "/1"
    for k, field in B_COUNTS.items():
        fields[f"{field}[0]"] = _count(a[k])
    for k, (start, width, cols) in B_ROWS.items():
        rows = a[f"{k}_rows"]
        shown = rows if len(rows) <= TABLE_ROWS else rows[:TABLE_ROWS - 1]
        for i, row in enumerate(shown):
            for j, col in enumerate(cols):
                fields[f"f2_{start + i * width + j:02}[0]"] = row[col] or ""
        if len(rows) > TABLE_ROWS:
            fields[f"f2_{start + (TABLE_ROWS - 1) * width:02}[0]"] = "See attached statement"
    fields["f2_47[0]"] = a["8_country"] or ""
    fields["f3_5[0]"] = _count(a["14_forms_8805"])
    fields["f3_9[0]"] = _amount(a["22_amount"] and Decimal(a["22_amount"]))
    fields["f3_10[0]"] = _amount(a["25_amount"] and Decimal(a["25_amount"]))
    if a["28_percent"]:
        fields["f4_01[0]"] = a["28_percent"]["by_vote"]
        fields["f4_02[0]"] = a["28_percent"]["by_value"]
    fields["f4_03[0]"] = _count(a["33_schedule_b2_total"])
    q10 = a["10"]
    for k, field in B_Q10.items():
        fields.update(_yes_no(field, q10[k]["answer"]))
    if q10["10a"]["answer"]:
        fields["f2_48[0]"] = str(q10["10a"]["effective_date"])
    for k, (pos, neg) in (("10b", ("f2_49", "f2_50")), ("10c", ("f3_1", "f3_2"))):
        if q10[k]["answer"]:
            fields[f"{pos}[0]"] = _amount(Decimal(q10[k]["net_positive"]))
            fields[f"{neg}[0]"] = _amount(Decimal(q10[k]["net_negative"]))
    if q10["10d"]["answer"]:
        fields["f3_3[0]"] = _amount(Decimal(q10["10d"]["total"]))
    pr = b.get("partnership_representative")
    if pr:
        for start, person in ((4, pr["representative"]), (11, pr["designated_individual"])):
            for i, key in enumerate(PR_FIELDS):
                if person is not None and person[key] is not None:
                    fields[f"f4_{start + i:02}[0]"] = person[key]
    pages = {1: {}, 2: {}, 3: {}}
    for name, value in fields.items():
        pages[B_PAGE[name[1]]][name] = value
    return pages


def review_pdf(forms, *, name="", address="", template=FORM, k1_template=K1_FORM, whole_dollars=False,
               header_print=None):
    """Return PDF bytes: Form 1065 pages 1-6, then one Schedule K-1 per partner.

    whole_dollars prints every amount rounded to whole dollars, as the instructions allow when
    it is done for all amounts; totals were added with cents and only the result is rounded, and
    the K-1s are rounded by whole_dollar_k1s so each line still adds up across partners.
    """
    if whole_dollars:
        forms = {**forms, "k1s": whole_dollar_k1s(forms["k1s"])}
    log = logging.getLogger("pypdf")
    level = log.level
    log.setLevel(logging.ERROR)  # the IRS forms name a font pypdf substitutes with Helvetica
    token = _WHOLE.set(bool(whole_dollars))
    try:
        return _review_pdf(forms, name, address, template, k1_template, header_print)
    finally:
        _WHOLE.reset(token)
        log.setLevel(level)


def _review_pdf(forms, name, address, template, k1_template, header_print=None):
    form = _template(template, PIN)
    k1_form = _template(k1_template, K1_PIN)
    writer = PdfWriter()
    writer.append(PdfReader(BytesIO(form)))
    _fill(writer, writer.pages[0], page1_fields(forms, name, address, header_print=header_print))
    for index, fields in schedule_b_fields(forms).items():
        _fill(writer, writer.pages[index], fields)
    _fill(writer, writer.pages[4], schedule_k_fields(forms))
    _fill(writer, writer.pages[5], page6_fields(forms))
    for partner in sorted(forms["k1s"]):
        writer.append(PdfReader(BytesIO(k1_form)))
        page = writer.pages[-1]
        _fill(writer, page, k1_fields(forms["k1s"][partner], forms.get("k1_parts"), partner))
        _append_statements(writer, f"{name or 'Partnership'}   EIN {forms['header']['items'].get('D', '')}",
                           partner_statements(forms, partner))
    ein = forms["header"]["items"].get("D", "")
    _append_statements(writer, f"{name or 'Partnership'}   EIN {ein}", statements(forms))
    if "/AcroForm" in writer._root_object:
        del writer._root_object["/AcroForm"]
    out = BytesIO()
    writer.write(out)
    return out.getvalue()


def return_pdf(q, *, header_print=None):
    """Build the return from its reviewed input and fill the official forms."""
    from .form1065_return import build
    result = build(q)
    parts = q.get("k1_parts")
    name, _, address = (parts["partnership"]["name_address"] if parts else "").partition(",")
    return result, review_pdf(result["forms"], name=name.strip(), address=address.strip(),
                              whole_dollars=result["forms"].get("whole_dollars", False),
                              header_print=header_print)


# Official PDF forms the mapped print set can hold besides the primary Form 1065.
SET_FORMS = ("1065sk1", "1065sd", "4562", "4797", "8825", "8949")
# Return attachments whose official 2025 form has no mapped print template in this build.
UNMAPPED_ATTACHMENTS = {"schedule_b1": "Schedule B-1",
                        "schedule_b2": "Schedule B-2"}


def _leaf(name):
    """Short widget name from a fully qualified field name (c1_11[0] from ...Page1[0].c1_11[0])."""
    return name.split(".")[-1].split("#")[0]


def _field_index(form_key, year=2025):
    """Map (page, short widget name) to the verified map line, or None when more than one fits."""
    index = {}
    for key in mapped_lines(form_key, year):
        page_text, _, line = key.partition(":")
        page = int(page_text[1:])
        leaf = _leaf(field_for(form_key, year, page, line))
        slot = index.setdefault((page, leaf), line)
        if slot != line:
            index[(page, leaf)] = None   # a repeated leaf name is ambiguous by role
    return index


def _to_map(form_key, pages, year=2025):
    """Convert {page: {short field: value}} from the hand-verified filler to {(page, line): text}.

    Only fields whose short name has one mapped line on that page are kept.  Radio states
    (/1, /2) become the mapped check box value "X".  Nothing is guessed.
    """
    index = _field_index(form_key, year)
    out = {}
    for page, fields in sorted(pages.items()):
        for field, value in fields.items():
            leaf = _leaf(field)
            if (page, leaf) not in index:
                raise PrintSetError(f"Form {form_key} page {page} field {field} is not in the {year} field map.")
            line = index[(page, leaf)]
            if line is None:
                raise PrintSetError(f"Form {form_key} page {page} field {field} matches more than one map line.")
            if value in (None, ""):
                continue
            text = str(value)
            if text.startswith("/"):
                # The hand-verified filler names one button widget per choice and gives its export
                # state (/1, /2, /3 ...); the generated map draws the button as a check mark.
                if not text[1:].isdigit():
                    raise PrintSetError(f"Form {form_key} page {page} line {line} has an unsupported field state {text!r}.")
                text = "X"
            if (page, line) in out:
                raise PrintSetError(f"Form {form_key} page {page} line {line} was given twice.")
            out[(page, line)] = text
    return out


PREPARER_REFUSAL = ("Form 1065 print needs the Paid Preparer Use Only answer: give preparer with "
                    "paid_preparer (name, PTIN, self_employed, firm_name, firm_ein, firm_address, phone) and "
                    "irs_may_discuss, or paid_preparer null when no one is paid to prepare the return.")


def _require_preparer(forms):
    """Refuse the print set when the return input has no preparer answer (null paid_preparer is an answer)."""
    if forms.get("preparer") is None:
        raise PrintSetError(PREPARER_REFUSAL)


def form_values(result, q, header_print=None):
    """Map of form key -> print values for the mapped Form 1065 set (one K-1 instance per partner).

    With whole_dollars the amounts print in whole dollars and the K-1s are rounded by
    whole_dollar_k1s so each line still adds up across partners, as in review_pdf.
    ``header_print`` (optional, reviewed 2025 inputs) fills the page 1 tax year, split
    address, item K and direct deposit boxes through ``page1_fields``.
    """
    forms = result["forms"]
    if header_print is None:
        # The return input's header_print (validated by form1065_return.build) is the default.
        header_print = forms.get("header_print")
    parts = q.get("k1_parts")
    name, _, address = (parts["partnership"]["name_address"] if parts else "").partition(",")
    _require_preparer(forms)
    token = _WHOLE.set(bool(forms.get("whole_dollars", False)))
    try:
        if _WHOLE.get():
            forms = {**forms, "k1s": whole_dollar_k1s(forms["k1s"])}
        sched_b = schedule_b_fields(forms)   # keyed by 0-based page index: 1 -> printed page 2
        pages = {1: page1_fields(forms, name.strip(), address.strip(), header_print=header_print),
                 2: sched_b[1], 3: sched_b[2], 4: sched_b[3],
                 5: schedule_k_fields(forms), 6: page6_fields(forms)}
        values = {"1065": _to_map("1065", pages), "1065sk1": []}
        for partner in sorted(forms["k1s"]):
            overflow = k1_statements(forms["k1s"][partner])
            if overflow:
                raise PrintSetError(
                    f"Schedule K-1 for partner {partner} box {overflow[0][0]} has more codes than printed slots; "
                    "the mapped PDF set does not print statement pages (use the review PDF for those statements)."
                )
            values["1065sk1"].append(_to_map("1065sk1", {
                1: k1_fields(forms["k1s"][partner], forms.get("k1_parts"), partner)}))
        return values
    finally:
        _WHOLE.reset(token)


# Form 1065 (2024) analysis grid and M-1/M-2 reading-order keys.
# The 2024 page 6 printed layout and widget positions equal the 2025 page 6; the
# verified map keys are translated by rectangle in scripts/build_2024_business_maps.py.
_PARTNER_COLS = ("corporate", "individual_active", "individual_passive", "partnership",
                 "exempt_organization", "nominee_other")
_AN2_KEYS = tuple(f"an2_{i}" for i in range(1, 13))
_M1_LINE_KEY_2024 = {"1": "m1_1", "2": "m1_4", "3": "m1_7", "4a": "m1_11", "4b": "m1_13",
                     "4": "m1_14", "5": "m1_15", "6a": "m1_2", "6": "m1_6", "7a": "m1_8",
                     "7": "m1_10", "8": "m1_12", "9": "m1_16"}
_M2_LINE_KEY_2024 = {"1": "m2_1", "2a": "m2_3", "2b": "m2_5", "3": "m2_7", "4": "m2_11",
                     "5": "m2_13", "6a": "m2_2", "6b": "m2_4", "7": "m2_9", "8": "m2_12",
                     "9": "m2_14"}


def _put_2024(out, form_key, page, line, value):
    """Record a 2024 print value only when the 2024 map has that line."""
    if value in (None, ""):
        return
    key = f"p{page}:{line}"
    if key not in set(mapped_lines(form_key, 2024)):
        text = str(value)
        try:
            if Decimal(text) == 0:
                return
        except Exception:
            pass
        raise PrintSetError(f"Form {form_key} line {line!r} on page {page} is not printed on the 2024 "
                            f"form with this box; refusing to drop {text!r}.")
    out[(page, line)] = value


def form_values_2024(result, q, header_print=None):
    """Map of form key -> 2024 print values for the mapped Form 1065 set.

    Every page except Schedule B (printed pages 2-4) comes from the built return:
    page 1 lines/header/preparer, Schedule K (page 5), analysis, Schedule L,
    Schedules M-1 and M-2 (page 6), and one Schedule K-1 per partner.  Schedule B
    answers are not mapped on the 2024 form and are reported in the manifest.
    The 2024 map has no page 1 tax year, split address, item K or direct deposit
    keys, so ``header_print`` is refused for 2024.
    """
    if header_print is not None:
        raise PrintSetError("The 2024 Form 1065 field map has no page 1 tax year, split address, "
                            "item K or direct deposit keys; leave header_print out for 2024.")
    forms = result["forms"]
    parts = q.get("k1_parts")
    name, _, address = (parts["partnership"]["name_address"] if parts else "").partition(",")
    name, address = name.strip(), address.strip()
    token = _WHOLE.set(bool(forms.get("whole_dollars", False)))
    try:
        if _WHOLE.get():
            forms = {**forms, "k1s": whole_dollar_k1s(forms["k1s"])}
        p1 = {}
        p1["name"] = f"{DRAFT} - {name}" if name else DRAFT
        if address:
            p1["name.street"] = address
        head = forms["header"]["items"]
        for item in ("A", "B", "C", "D", "E"):
            if head.get(item) not in (None, ""):
                p1[item] = str(head[item])
        if head.get("F") not in (None, ""):
            p1["F"] = _text(head["F"])
        for box in head.get("G") or []:
            p1[f"G{box}"] = "X"
        if head.get("H"):
            p1[f"H{head['H']}"] = "X"
        if head.get("H_other"):
            p1["w7"] = head["H_other"]
        if head.get("I") is not None:
            p1["I"] = str(head["I"])
        if head.get("J"):
            p1["J"] = "X"
        prep = forms.get("preparer")
        if prep and prep.get("paid_preparer"):
            p = prep["paid_preparer"]
            for key, value in (("w1", p["name"]), ("w2", p["ptin"]), ("w3", p["firm_name"]),
                               ("w4", p["firm_address"]), ("w5", p["firm_ein"] or ""), ("w6", p["phone"])):
                if value:
                    p1[key] = value
            if p["self_employed"]:
                p1["cb1"] = "X"
            p1["cb2" if prep["irs_may_discuss"] else "cb3"] = "X"
        for row in forms["page1"].rows:
            amount = _amount(row.amount)
            if amount:
                _put_2024(p1, "1065", 1, row.line, amount)
        p5 = {}
        k = forms["schedule_k"]
        for line, value in k["values"].items():
            if value is None:
                continue
            _put_2024(p5, "1065", 5, line, _amount(value))
        checkboxes = k.get("checkboxes") or {}
        if checkboxes.get("16b"):
            raise PrintSetError("Schedule K line 16b (domestic filing exception box) does not exist on the "
                                "2024 Form 1065; the 2024 form has one line 16 Schedule K-2 checkbox.")
        if checkboxes.get("16a"):
            p5["16"] = "X"
        p6 = {}
        analysis = forms["analysis"]
        _put_2024(p6, "1065", 6, "1", _amount(analysis["line1"]))
        row_keys = {"general": _AN2_KEYS[:6], "limited": _AN2_KEYS[6:]}
        for row, keys in row_keys.items():
            for col, key in zip(_PARTNER_COLS, keys):
                _put_2024(p6, "1065", 6, key, _amount(analysis["line2"][row][col]))
        if forms.get("schedule_l") is not None:
            for row in forms["schedule_l"]["rows"]:
                for col in "abcd":
                    _put_2024(p6, "1065", 6, f"L{row['line']}.{col}", _amount(row[col]))
        for form_key, table in (("schedule_m1", _M1_LINE_KEY_2024), ("schedule_m2", _M2_LINE_KEY_2024)):
            if forms.get(form_key) is not None:
                lines = forms[form_key]["lines"]
                for line, key in table.items():
                    if line in lines:
                        _put_2024(p6, "1065", 6, key, _amount(lines[line]))
        form_map = {}
        for block, page in ((p1, 1), (p5, 5), (p6, 6)):
            for key, value in block.items():
                form_map[key if isinstance(key, tuple) else (page, key)] = value
        values = {"1065": form_map, "1065sk1": []}
        for partner in sorted(forms["k1s"]):
            overflow = k1_statements(forms["k1s"][partner])
            if overflow:
                raise PrintSetError(
                    f"Schedule K-1 for partner {partner} box {overflow[0][0]} has more codes than printed slots; "
                    "the mapped PDF set does not print statement pages (use the review PDF for those statements)."
                )
            values["1065sk1"].append(_to_map("1065sk1", {
                1: k1_fields(forms["k1s"][partner], forms.get("k1_parts"), partner)}, 2024))
        return values
    finally:
        _WHOLE.reset(token)


def required_from_inputs(q, result, tax_year=2025):
    """Attachments the entered return calls for among forms with a mapped PDF template."""
    required = {"1065sk1"}   # one Schedule K-1 per partner listed on the return
    if "form8825" in q:
        if tax_year == 2024:
            raise PrintSetError("2024 Form 8825 official PDF printing is not verified: no 2024 field map is installed.")
        required.add("8825")
    if "schedule_d" in q:
        if tax_year == 2024:
            raise PrintSetError("2024 Schedule D (Form 1065) official PDF printing is not verified: no 2024 field map.")
        required.add("1065sd")
    if "form_8949" in q:
        required.add("8949")
    depreciation = q.get("depreciation")
    if "form4562_amortization" in q or \
            isinstance(depreciation, dict) and depreciation.get("form4562_required") is True:
        required.add("4562")
    page1 = q.get("page1")
    if "form_4797" in q or isinstance(page1, dict) and page1.get("form4797_inputs") is not None:
        required.add("4797")
    return required


def attached_values(result, q):
    """{form key: print values} for the 2025 supporting forms filled from the return's own entries."""
    forms = result["forms"]
    parts = q.get("k1_parts")
    header = {"name": (parts["partnership"]["name_address"] if parts else "").partition(",")[0].strip(),
              "ein": forms["header"]["items"].get("D", "")}
    depreciation = q.get("depreciation")
    source = depreciation.get("form4562") if isinstance(depreciation, dict) else None
    out = {"4562": business_attachments.form4562(source, q.get("form4562_amortization") and
                                                 form4562_amortization.return_wiring(q["form4562_amortization"]),
                                                 header, "Form 1065 trade or business", pass_through=True),
           "4797": business_attachments.form4797(q.get("form_4797"), header, pass_through=True)}
    if forms.get("form8825"):
        out["8825"] = business_attachments.form8825(forms["form8825"], header)
    if forms.get("schedule_d"):
        out["1065sd"] = business_attachments.schedule_d_1065(forms["schedule_d"], header)
    out["8949"] = business_attachments.form8949(q.get("form_8949"), header)
    return {form: values for form, values in out.items() if values}


def attached_statements(q):
    """Statement pages that the filled supporting forms point to, as (title, body lines)."""
    depreciation = q.get("depreciation")
    source = depreciation.get("form4562") if isinstance(depreciation, dict) else None
    return [(title, _statement_lines(rows)) for title, rows in
            business_attachments.statement_rows({"form_4562": source} if source else None)]


def _unprinted(result):
    """Return attachments and statements the return calls for that the mapped set does not print."""
    entries = [str(entry) for entry in (result.get("attachments") or [])]
    unattached = sorted(key for key, marker in UNMAPPED_ATTACHMENTS.items()
                        if any(marker in entry for entry in entries))
    if (result["forms"].get("k2_k3")) is not None:
        unattached.append("k2_k3")
    statement_titles = [title for title, _ in statements(result["forms"])]
    return unattached, statement_titles


# Forms whose verified 2024 PDF maps are installed for the 2024 Form 1065 print set.
SET_FORMS_2024 = ("1065sk1", "4562", "4797")


def build_1065_pdf(q, template_dir, *, attachments=None, required_attachments=(), copy="client",
                   tax_year=2025, result=None, header_print=None, unverified=(), approval=None):
    """Return (result, pdf_bytes, manifest) for the mapped Form 1065 official PDF set.

    Tax years 2024 and 2025 are supported.  For 2024 the verified 2024 maps
    (``1065-2024.json``, ``1065sk1-2024.json``) and the 2024 attachment sequence
    table are used: Form 1065 pages 1, 5 and 6 and the K-1s are printed; Schedule B
    (printed pages 2-4) is not mapped for 2024 and is reported in
    ``manifest["unprinted_pages"]``.  The 2024 attachment set is limited to the maps
    installed for 2024 (Form 4562 and Form 4797); Form 8825 and Schedule D (Form
    1065) attachments are refused.  A verified 2024 result dictionary may be passed
    as ``result=``; otherwise ``form1065_return.build(q, tax_year=tax_year)`` is
    called and its own refusal (if the assembled 2024 return set is not verified
    yet) is propagated unchanged.

    Form 1065 pages 1-6 and one Schedule K-1 per partner come from the built return.
    Attachments derived from the entered inputs (Form 4562 when the depreciation workpaper
    requires it, Form 4797 when page 1 line 6 uses it, Form 8825, Schedule D (Form 1065))
    are required and refused when absent or empty.      ``attachments`` supplies their print
    values keyed by form key; every form is filled through the pinned field maps by
    ``build_return_set`` in IRS attachment-sequence order.  For 2025 the statement pages the
    filled forms point to follow the mapped pages; they are listed in
    ``manifest["statement_titles"]``.  Attachments that have no mapped official template
    here are listed in ``manifest["unprinted_attachments"]``.
    """
    if tax_year not in (2024, 2025):
        raise PrintSetError(f"Form 1065 PDF set supports tax years 2024 and 2025, not {tax_year!r}.")
    base = Path(template_dir) if isinstance(template_dir, (str, Path)) else None
    if base is None or not (base / f"f1065--{tax_year}.pdf").is_file() or \
            not (base / f"f1065sk1--{tax_year}.pdf").is_file():
        raise PrintSetError(f"{tax_year} Form 1065 official PDF set needs a template folder with "
                            f"f1065--{tax_year}.pdf and f1065sk1--{tax_year}.pdf.")
    if result is None:
        from .form1065_return import build
        result = build(q, tax_year=tax_year)
    values = (form_values_2024(result, q, header_print=header_print) if tax_year == 2024
              else form_values(result, q, header_print=header_print))
    if approval is not None:
        if attachments or unverified:
            raise PrintSetError("A filing copy holds only what was approved: leave out attachments and unverified forms.")
        # A caller-supplied result is never trusted for a filing copy.
        from .form1065_return import build
        result = build(q, tax_year=tax_year)
        filing_approval.check_1065(approval, q, result, tax_year=tax_year, header_print=header_print)
        values = filing_approval.unstamped(form_values(result, q, header_print=header_print))
    if attachments is not None and not isinstance(attachments, dict):
        raise PrintSetError("attachments must be a mapping of form keys to print values.")
    if not isinstance(required_attachments, (tuple, list, set, frozenset)):
        raise PrintSetError("required_attachments must be a collection of form keys.")
    if any(type(key) is not str for key in required_attachments):
        raise PrintSetError("required_attachments entries must be form keys.")
    allowed = SET_FORMS_2024 if tax_year == 2024 else SET_FORMS
    for form, form_map in (attachments or {}).items():
        if form in values:
            raise PrintSetError(f"Attachment {form!r} is already part of the 1065 set.")
        if form not in allowed:
            raise PrintSetError(f"Form {form!r} has no mapped part in the {tax_year} 1065 print set.")
        values[form] = form_map
    filled = attached_values(result, q) if tax_year == 2025 else {}
    for form, form_map in filled.items():
        values.setdefault(form, form_map)
    required = set(required_attachments) | required_from_inputs(q, result, tax_year=tax_year)
    pdf, manifest = build_return_set("1065", values, template_dir, required=sorted(required), copy=copy, unverified=unverified,
                                     year=tax_year)
    unattached, statement_titles = _unprinted(result)
    if unattached:
        manifest["unprinted_attachments"] = unattached
    if tax_year == 2025:
        forms = result["forms"]
        items = list(statements(forms))
        if "4562" in filled and "4562" not in (attachments or {}):
            items.extend(attached_statements(q))
        for partner in sorted(forms["k1s"]):
            items.extend(partner_statements(forms, partner))
        if approval is not None:
            items = filing_approval.unstamped(items)
        if items:
            parts = q.get("k1_parts")
            name = (parts["partnership"]["name_address"] if parts else "").partition(",")[0].strip()
            ein = forms["header"]["items"].get("D", "")
            writer = PdfWriter()
            writer.append(PdfReader(BytesIO(pdf)))
            _append_statements(writer, f"{name or 'Partnership'}   EIN {ein}", items,
                               filing=approval is not None)
            out = BytesIO()
            writer.write(out)
            pdf = out.getvalue()
            manifest["pages"] = len(writer.pages)
            manifest["statement_titles"] = [title for title, _ in items]
    elif statement_titles:
        manifest["unprinted_statements"] = statement_titles
    if tax_year == 2024:
        manifest["unprinted_pages"] = ["Form 1065 Schedule B (printed pages 2-4) is not mapped for 2024"]
    if approval is not None:
        unprinted = [key for key in ("unprinted_attachments", "unprinted_statements", "unprinted_pages")
                     if manifest.get(key)]
        if unprinted:
            raise PrintSetError("A filing copy must hold the whole return; not printed: "
                                + "; ".join(str(manifest[key]) for key in unprinted))
        manifest["filing_copy"] = {"reviewer": approval["reviewer"], "date": approval["date"]}
    return result, pdf, manifest


def default_template_dir(root=None, year=2025):
    """Return the first pinned template folder that holds the Form 1065 and K-1 PDFs for the year."""
    base = Path(root) if root is not None else Path(__file__).resolve().parent.parent
    for folder in (base / "data" / "form_library", base / "references" / "federal" / "irs" / str(year)):
        if (folder / f"f1065--{year}.pdf").is_file() and (folder / f"f1065sk1--{year}.pdf").is_file():
            return folder
    return None
