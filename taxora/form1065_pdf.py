"""Review copy of a built Form 1065 return on the pinned official 2025 IRS PDFs.

Fills Form 1065 page 1, Schedule K and the Analysis of Net Income (Loss), Schedules L,
M-1 and M-2 (f1065--2025.pdf pages 1, 5 and 6) and one Schedule K-1 per partner
(f1065sk1--2025.pdf), from `form1065_return.build(...)["forms"]`. Every page is
flattened, so the K-1 copies cannot share field values. The name line is marked
"DRAFT - NOT FOR FILING": the return path does not authorize filing.

Not filled yet (listed in KNOWN_ISSUES.md): Schedule B (pages 2-4), the paid preparer and
signature block, and statements that the K-1 boxes point to. Zero amounts are left blank.

Field names were matched to printed line numbers by their position on the 2025 forms;
tests/test_form1065_pdf.py reads the printed text back from the filled pages.
"""
from decimal import Decimal
import logging
from hashlib import sha256
from io import BytesIO

from pypdf import PdfReader, PdfWriter
from pypdf.generic import ArrayObject, NameObject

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


def _amount(value):
    if value is None or isinstance(value, str):
        return ""
    value = Decimal(value)
    return "" if value == 0 else f"{value:.2f}"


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
    for box in head.get("G") or []:
        if box not in G_BOXES:
            raise WorkpaperError(f"Item G box {box!r} is not on the 2025 form.")
        fields[G_BOXES[box]] = "/1"
    if head.get("H") in H_BOXES:
        field, state = H_BOXES[head["H"]]
        fields[field] = state
    if head.get("J"):
        fields["c1_7[0]"] = "/1"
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
        for (code_field, amount_field), (code, amount) in zip(slots, coded):
            fields[code_field] = code
            fields[amount_field] = amount if amount == "STMT" else _amount(amount)
    fields.update({f"f1_{n}[0]": _amount(rows.get("L." + key)) or ("0.00" if "L." + key in rows else "")
                   for key, n in K1_L.items()})
    if parts is not None and partner is not None:
        fields.update(_parts_fields(parts, partner))
    else:
        fields["f1_7[0]"] = DRAFT
    return fields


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


def review_pdf(forms, *, name="", address="", template=FORM, k1_template=K1_FORM):
    """Return PDF bytes: Form 1065 pages 1, 5, 6, then one Schedule K-1 per partner."""
    log = logging.getLogger("pypdf")
    level = log.level
    log.setLevel(logging.ERROR)  # the IRS forms name a font pypdf substitutes with Helvetica
    try:
        return _review_pdf(forms, name, address, template, k1_template)
    finally:
        log.setLevel(level)


def _review_pdf(forms, name, address, template, k1_template):
    form = _template(template, PIN)
    k1_form = _template(k1_template, K1_PIN)
    writer = PdfWriter()
    writer.append(PdfReader(BytesIO(form)), pages=[0, 4, 5])
    _fill(writer, writer.pages[0], page1_fields(forms, name, address))
    _fill(writer, writer.pages[1], schedule_k_fields(forms))
    _fill(writer, writer.pages[2], page6_fields(forms))
    for partner in sorted(forms["k1s"]):
        writer.append(PdfReader(BytesIO(k1_form)))
        page = writer.pages[-1]
        _fill(writer, page, k1_fields(forms["k1s"][partner], forms.get("k1_parts"), partner))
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
    return result, review_pdf(result["forms"], name=name.strip(), address=address.strip())
