"""2025 f4797--2025.pdf Part II, direct sales of short-held business equipment."""
from datetime import date
from hashlib import sha256
from io import BytesIO

from pypdf import PdfReader, PdfWriter

from .money import money


PIN = "e8ab787f2caab6a5f22894e4d13585afafaefcbc59428b70e590a84ea8cf9b54"
FIELDS = ("description", "acquired", "sold", "price", "depreciation", "cost", "selling_expense")


def compute(data):
    """Return printable fields, line 17 and the losses excluded from gross income."""
    if (not isinstance(data, dict) or set(data) != {"sales", "ordinary_only"}
            or data["ordinary_only"] is not True or not isinstance(data["sales"], list)
            or not 1 <= len(data["sales"]) <= 4):
        raise ValueError("Form 4797 requires one to four confirmed direct line 10 sales.")
    fields = {}
    proceeds = total = losses = money(0)
    for index, sale in enumerate(data["sales"]):
        if (not isinstance(sale, dict) or set(sale) != {*FIELDS, "reported"}
                or type(sale["reported"]) is not bool):
            raise ValueError("Complete all Form 4797 sale fields.")
        name = sale["description"]
        if not isinstance(name, str) or not name.strip() or not name.isascii() or not name.isprintable() or len(name) > 24:
            raise ValueError("Use a printable Form 4797 description of up to 24 ASCII characters.")
        try:
            acquired, sold = (date.fromisoformat(sale[key]) for key in ("acquired", "sold"))
        except (ValueError, TypeError):
            raise ValueError("Use YYYY-MM-DD dates on Form 4797.") from None
        if sold.year != 2025 or acquired > sold or acquired < sold.replace(year=2024):
            raise ValueError("Line 10 requires a 2025 sale held one year or less.")
        price, depreciation, cost, expense = (money(sale[key]) for key in FIELDS[3:])
        if min(price, depreciation, cost, expense) < 0 or depreciation > cost:
            raise ValueError("Check Form 4797 cost, depreciation, price and selling expenses.")
        gain = price + depreciation - cost - expense
        if sale["reported"]:
            proceeds += price
        total += gain
        if gain < 0:
            losses -= gain
        row = (name, acquired.strftime("%m/%d/%Y"), sold.strftime("%m/%d/%Y"),
               price, depreciation, cost + expense, gain)
        fields.update({41 + 7 * index + col: str(value) for col, value in enumerate(row)})
    fields.update({3: str(proceeds), 75: str(total)})
    return fields, total, losses


def append_pdf(writer, root, identity, fields):
    source = (root / "f4797--2025.pdf").read_bytes()
    if sha256(source).hexdigest() != PIN:
        raise ValueError("Unexpected 2025 Form 4797 template.")
    document = PdfWriter(clone_from=PdfReader(BytesIO(source)))
    values = {1: identity["name"], 2: identity["ein"], **fields}
    document.update_page_form_field_values(document.pages[0], {
        f"f1_{number}[0]": value for number, value in values.items()
    }, auto_regenerate=False)
    buffer = BytesIO()
    document.write(buffer)
    reader = PdfReader(buffer)
    reader.add_form_topname("Form4797")
    writer.append(reader)
