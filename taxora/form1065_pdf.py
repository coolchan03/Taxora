"""Review copy of a built Form 1065 return on the pinned official 2025 IRS PDFs.

Fills Form 1065 page 1, Schedule B with the Designation of Partnership Representative, Schedule K
and the Analysis of Net Income (Loss), Schedules L, M-1 and M-2 (every page of f1065--2025.pdf)
and one Schedule K-1 per partner
(f1065sk1--2025.pdf), from `form1065_return.build(...)["forms"]`. Every page is
flattened, so the K-1 copies cannot share field values. The name line is marked
"DRAFT - NOT FOR FILING": the return path does not authorize filing.

Statement pages follow: after each partner's K-1, that partner's box 20 code Z (Section 199A)
statement and each coded box that has more codes than printed slots (the box shows "* STMT");
after the K-1s, the page 1 line 21 other deductions statement and Schedule B question 3a/3b rows
past the fifth. The Paid Preparer Use Only names and numbers and the "May the IRS discuss" box
are filled from the preparer input; signatures and dates are left for the signers. Zero amounts
and zero counts are left blank.

With whole_dollars (the return input's "whole_dollars": true) every amount prints in whole
dollars and each K-1 line is spread so the partners still add up (whole_dollar_k1s).

Field names were matched to printed line numbers by their position on the 2025 forms;
tests/test_form1065_pdf.py reads the printed text back from the filled pages.
"""
from contextvars import ContextVar
from decimal import ROUND_FLOOR, ROUND_HALF_UP, Decimal
import logging
from types import SimpleNamespace
from hashlib import sha256
from io import BytesIO

from pypdf import PdfReader, PdfWriter
from pypdf.generic import ArrayObject, DecodedStreamObject, DictionaryObject, NameObject
from textwrap import wrap

from .individual_payroll import WorkpaperError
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
G_BOXES = {"initial": "c1_1[0]", "final": "c1_2[0]", "name_change": "c1_3[0]",
           "address_change": "c1_4[0]", "amended": "c1_5[0]"}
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
        raise WorkpaperError(f"The official form {path.name} is not in the reference folder.") from None
    if sha256(data).hexdigest() != pin:
        raise WorkpaperError(f"{path.name} does not match its pinned SHA-256.")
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
        raise WorkpaperError(f"Form field {missing[0]} is not on the page.")
    writer.update_page_form_field_values(page, {k: v for k, v in fields.items() if v != ""},
                                         auto_regenerate=False, flatten=True)
    # Drop the now-printed widgets, filled or not, so the copy is static.
    page[NameObject("/Annots")] = ArrayObject(
        a for a in page.get("/Annots", []) if a.get_object().get("/Subtype") != "/Widget")


def page1_fields(forms, name, address=""):
    head = forms["header"]["items"]
    fields = {"f1_04[0]": f"{DRAFT} - {name}" if name else DRAFT, "f1_05[0]": address}
    fields.update({field: str(head[item]) for item, field in HEADER.items()
                   if head.get(item) not in (None, "")})
    if head.get("F") not in (None, ""):
        fields[HEADER["F"]] = _text(head["F"])  # item F total assets is an amount
    for box in head.get("G") or []:
        if box not in G_BOXES:
            raise WorkpaperError(f"Item G box {box!r} is not on the 2025 form.")
        fields[G_BOXES[box]] = "/1"
    if head.get("H") in H_BOXES:
        field, state = H_BOXES[head["H"]]
        fields[field] = state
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
                 and _amount(amount)]
        if len(coded) > len(slots):
            coded = coded[:len(slots) - 1] + [("*", "STMT")]
            # Codes not printed in the box: on the partner's statement (see k1_statements).
        for (code_field, amount_field), (code, amount) in zip(slots, coded):
            # i1065 line 17f: other AMT items go in box 17 as code F with an asterisk and a statement.
            fields[code_field] = "F*" if (box, code) == ("17", "F") else code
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
                 and _amount(amount)]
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


def _append_statements(writer, identity, items):
    font = DictionaryObject({NameObject(k): NameObject(v) for k, v in COURIER.items()})
    header = wrap(identity, STATEMENT_WIDTH)
    for title, body in items:
        capacity = STATEMENT_ROWS - len(header) - 3
        chunks = [body[i:i + capacity] for i in range(0, len(body), capacity)] or [[]]
        for n, chunk in enumerate(chunks, 1):
            page = writer.add_blank_page(width=612, height=792)
            page[NameObject("/Resources")] = DictionaryObject({
                NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})})
            lines = [f"{DRAFT}    2025 Form 1065 statement", *header,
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


def review_pdf(forms, *, name="", address="", template=FORM, k1_template=K1_FORM, whole_dollars=False):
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
        return _review_pdf(forms, name, address, template, k1_template)
    finally:
        _WHOLE.reset(token)
        log.setLevel(level)


def _review_pdf(forms, name, address, template, k1_template):
    form = _template(template, PIN)
    k1_form = _template(k1_template, K1_PIN)
    writer = PdfWriter()
    writer.append(PdfReader(BytesIO(form)))
    _fill(writer, writer.pages[0], page1_fields(forms, name, address))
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


def return_pdf(q):
    """Build the return from its reviewed input and fill the official forms."""
    from .form1065_return import build
    result = build(q)
    parts = q.get("k1_parts")
    name, _, address = (parts["partnership"]["name_address"] if parts else "").partition(",")
    return result, review_pdf(result["forms"], name=name.strip(), address=address.strip(),
                              whole_dollars=result["forms"].get("whole_dollars", False))
