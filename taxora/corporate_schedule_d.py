"""2025 Schedule D (Form 1120), direct sales and capital gain distributions."""
from hashlib import sha256
from io import BytesIO

from pypdf import PdfReader, PdfWriter

from . import business_8949
from .money import money
from .diagnostics import refuse


PIN = "e17c883580a6a5fb501744c3b2433a1b068bd882c2e1587dd633bf0947758fc1"
FIELDS = ("short_proceeds", "short_basis", "long_proceeds", "long_basis", "distributions")


def compute(data, *, equipment_gain=0, undistributed=0):
    """Direct transactions plus Form 8949 line 10 and Form 4797 line 11 transfers."""
    if data is None and (equipment_gain or undistributed):
        data = dict.fromkeys(FIELDS, 0)
        data["direct_only"] = True
    if type(data) is not dict or set(data) != set(FIELDS) | {"direct_only"} or data["direct_only"] is not True:
        raise refuse('Corporate Schedule D', 'n/a', "Schedule D requires direct sales and distributions only. Other Form 8949 sales, QOF disposals, "
                         "carryovers and other supporting forms are not supported here.", "Schedule D requires direct sales and distributions only. Other Form 8949 sales, QOF disposals, "
                         "carryovers and other supporting forms are not supported here.")
    sp, sb, lp, lb, dist = (money(data[key]) for key in FIELDS)
    if min(sp, sb, lp, lb, dist) < 0:
        raise refuse('Corporate Schedule D', 'n/a', "Schedule D proceeds, basis and distributions cannot be negative.", "Schedule D proceeds, basis and distributions cannot be negative.")
    zero = money("0")
    short = sp - sb
    long = lp - lb + dist + equipment_gain + undistributed
    line16 = max(zero, short + min(zero, long))
    line17 = max(zero, long + min(zero, short))
    return {"1ad": sp, "1ae": sb, "1ah": short, "7": short,
            "8ad": lp, "8ae": lb, "8ah": lp - lb, "11": equipment_gain, "14": dist, "15": long,
            "10": undistributed, "16": line16, "17": line17, "18": line16 + line17}


def figure(data, *, equipment_gain=0):
    """`compute` for a business return, whose entry may also list Form 8949 sales under form_8949.

    The result then has "form_8949": {Schedule D line: columns (d), (e), (g) and (h)}.
    """
    if type(data) is not dict or "form_8949" not in data:
        return compute(data, equipment_gain=equipment_gain)
    direct = {key: value for key, value in data.items() if key != "form_8949"}
    out = compute(direct or dict.fromkeys(FIELDS, 0) | {"direct_only": True}, equipment_gain=equipment_gain)
    out["form_8949"] = lines = business_8949.totals(data["form_8949"])
    zero = money("0")
    short = out["7"] + sum((lines[line]["h"] for line in ("1b", "2", "3") if line in lines), zero)
    long = out["15"] + sum((lines[line]["h"] for line in ("8b", "9", "10") if line in lines), zero)
    line16, line17 = max(zero, short + min(zero, long)), max(zero, long + min(zero, short))
    out.update({"7": short, "15": long, "16": line16, "17": line17, "18": line16 + line17})
    return out


def append_pdf(writer, root, identity, lines):
    source = (root / "f1120sd--2025.pdf").read_bytes()
    if sha256(source).hexdigest() != PIN:
        raise refuse('Corporate Schedule D', 'n/a', "Unexpected 2025 Schedule D (Form 1120) template.", "Unexpected 2025 Schedule D (Form 1120) template.")
    document = PdfWriter(clone_from=PdfReader(BytesIO(source)))
    fields = {"f1_1[0]": identity["name"], "f1_2[0]": identity["ein"], "c1_1[1]": "/No"}
    mapping = {3:"1ad", 4:"1ae", 5:"1ah", 21:"7", 22:"8ad", 23:"8ae",
               24:"8ah", 36:"10", 37:"11", 40:"14", 41:"15", 42:"16", 43:"17", 44:"18"}
    fields.update({f"f1_{i}[0]": str(lines[key]) for i, key in mapping.items()})
    document.update_page_form_field_values(document.pages[0], fields, auto_regenerate=False)
    buffer = BytesIO()
    document.write(buffer)
    reader = PdfReader(buffer)
    reader.add_form_topname("ScheduleD")
    writer.append(reader)
