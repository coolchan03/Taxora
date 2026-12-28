"""Direct disabled access credit. IRS Form 8826 (Rev. 9-2017), 2025 Form 3800 line 1e."""
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from hashlib import sha256
from io import BytesIO

from pypdf import PdfReader, PdfWriter

from .money import money
from .source_registry import require_verified
from .diagnostics import refuse


def compute(data):
    """Stand-alone eligible small business, no common control or pass-through amounts."""
    require_verified("f8826", 2025)
    if (type(data) is not dict or set(data) != {"receipts", "employees", "expenses", "reviewed"}
            or data["reviewed"] is not True or type(data["expenses"]) is not list):
        raise refuse('Form 8826', 'n/a', "Review Form 8826 eligibility, eligible costs and denial of double benefit.", "Review Form 8826 eligibility, eligible costs and denial of double benefit.")
    employees = data["employees"]
    receipts = money(data["receipts"])
    if type(employees) is not int or employees < 0 or receipts < 0:
        raise refuse('Form 8826', 'n/a', "Check prior-year receipts and full-time employee count.", "Check prior-year receipts and full-time employee count.")
    if receipts > 1_000_000 and employees > 30:
        raise refuse('Form 8826', 'n/a', "Neither Form 8826 small business test is met.", "Neither Form 8826 small business test is met.")
    total = money(0)
    for entry in data["expenses"]:
        if type(entry) is not dict or entry.get("kind") not in ("barrier", "audio", "visual", "equipment"):
            raise refuse('Form 8826', 'n/a', "Choose a supported Form 8826 expenditure type.", "Choose a supported Form 8826 expenditure type.")
        barrier = entry["kind"] == "barrier"
        if set(entry) != ({"kind", "amount", "facility_date"} if barrier else {"kind", "amount"}):
            raise refuse('Form 8826', 'n/a', "Only barrier removal requires a facility service date.", "Only barrier removal requires a facility service date.")
        if barrier:
            try:
                placed = date.fromisoformat(entry["facility_date"])
            except (ValueError, TypeError):
                raise refuse('Form 8826', 'n/a', "Enter the facility service date as YYYY-MM-DD.", "Enter the facility service date as YYYY-MM-DD.") from None
            if placed > date(1990, 11, 5):
                raise refuse('Form 8826', 'n/a', "Barrier removal requires a facility first in service by November 5, 1990.", "Barrier removal requires a facility first in service by November 5, 1990.")
        value = money(entry["amount"])
        if value <= 0:
            raise refuse('Form 8826', 'n/a', "Enter positive eligible access expenditures.", "Enter positive eligible access expenditures.")
        total += value
    excess = max(money(0), total - 250)
    eligible = min(excess, money(10000))
    credit = (eligible / 2).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return {1: total, 3: excess, 5: eligible, 6: credit, 7: money(0), 8: credit}


def append_pdf(writer, root, identity, amounts):
    source = (root / "f8826--2017-09.pdf").read_bytes()
    if sha256(source).hexdigest() != require_verified("f8826", 2025).sha256:
        raise refuse('Form 8826', 'n/a', "Unexpected Form 8826 revision.", "Unexpected Form 8826 revision.")
    document = PdfWriter()
    document.append(PdfReader(BytesIO(source)), pages=[0])
    fields = {"f1_1[0]": identity["name"], "f1_2[0]": identity["ein"]}
    for index, line in enumerate((1, 3, 5, 6, 7, 8)):
        dollars, cents = f"{amounts[line]:.2f}".split(".")
        fields[f"f1_{3 + 2 * index}[0]"] = dollars
        fields[f"f1_{4 + 2 * index}[0]"] = cents
    document.update_page_form_field_values(document.pages[0], fields, auto_regenerate=False)
    buffer = BytesIO()
    document.write(buffer)
    reader = PdfReader(buffer)
    reader.add_form_topname("Form8826")
    writer.append(reader)
