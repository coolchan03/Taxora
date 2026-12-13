"""2025 Form 4562 lines 14, 17, 19a-f and 22 for reviewed GDS equipment."""
from datetime import date
from hashlib import sha256
from io import BytesIO

from pypdf import PdfReader, PdfWriter

from . import bonus_depreciation, macrs
from .money import money


PIN = "c05f9d1f5e26b1b21e18b0a13adbbcd3d568bb9f3ca53bd7bba7c795c7799b4a"
PERIODS = (3, 5, 7, 10, 15, 20)
KEYS = ("id", "placed", "years", "basis", "treatment")


def compute(data):
    """Prior basis is original MACRS basis after prior bonus and expensing."""
    if (not isinstance(data, dict) or set(data) != {"reviewed", "assets"}
            or data["reviewed"] is not True or not isinstance(data["assets"], list)
            or not data["assets"]):
        raise ValueError("Form 4562 needs a complete reviewed equipment inventory.")
    zero = money(0)
    total = fourth = prior = bonus = zero
    current = []
    seen = set()
    for asset in data["assets"]:
        if not isinstance(asset, dict) or set(asset) != set(KEYS):
            raise ValueError("Complete each Form 4562 asset.")
        key, placed, years, basis, treatment = (asset[k] for k in KEYS)
        if (not isinstance(key, str) or not key.isprintable() or key.strip() != key
                or len(key.split()) != 1 or key.casefold() in seen):
            raise ValueError("Enter a unique single-word asset ID.")
        seen.add(key.casefold())
        try:
            placed = date.fromisoformat(placed)
        except (ValueError, TypeError):
            raise ValueError("Enter the service date as YYYY-MM-DD.") from None
        if type(years) is not int or years not in PERIODS or placed.year > 2025:
            raise ValueError("Check the GDS recovery period and service date.")
        basis = money(basis)
        if basis <= zero:
            raise ValueError("Enter positive depreciable basis for each asset.")
        quarter = (placed.month - 1) // 3 + 1
        mq = f"mid_quarter_q{quarter}"
        if placed.year < 2025:
            if treatment not in ("HY", "MQ"):
                raise ValueError("Prior assets require their original HY or MQ convention.")
            age = 2025 - placed.year
            if age <= years:
                amount = macrs.schedule(basis, years, mq if treatment == "MQ" else "half_year")[age]["amount"]
                if amount < zero:
                    raise ValueError("Review prior depreciation rounding against the asset's remaining basis.")
                prior += amount
            continue
        total += basis
        if quarter == 4:
            fourth += basis
        if treatment != "ineligible":
            try:
                acquired = date.fromisoformat(treatment)
            except (TypeError, ValueError):
                raise ValueError("Enter the qualified acquisition date or ineligible.") from None
            if not date(2017, 9, 27) < acquired <= placed:
                raise ValueError("Check qualified acquisition date against the service date.")
            allowance = bonus_depreciation.allowance(
                2025, str(basis), acquired_after_jan19_2025=acquired > date(2025, 1, 19),
                long_production_or_aircraft=False)
            bonus += allowance
            basis -= allowance
        if basis:
            current.append((years, basis, mq))

    # i4562--2025.pdf p. 11. Apply the strict test before special allowances.
    mid_quarter = fourth * 100 > total * 40
    groups = {}
    for years, basis, mq in current:
        amount = macrs.schedule(basis, years, mq if mid_quarter else "half_year")[0]["amount"]
        base, deduction = groups.get(years, (zero, zero))
        groups[years] = base + basis, deduction + amount
    fields = {22: bonus, 25: prior}
    line22 = bonus + prior
    for years, (basis, deduction) in groups.items():
        start = 27 + 6 * PERIODS.index(years)
        row = (basis, years, "MQ" if mid_quarter else "HY",
               "200 DB" if years <= 10 else "150 DB", deduction)
        fields.update({start + i: value for i, value in enumerate(row)})
        line22 += deduction
    return fields, line22


def append_pdf(writer, root, identity, result):
    source = (root / "f4562--2025.pdf").read_bytes()
    if sha256(source).hexdigest() != PIN:
        raise ValueError("Unexpected 2025 Form 4562 template.")
    fields, total = result
    first = {1: identity["name"], 2: "Form 1120-H nonexempt activity", 3: identity["ein"], **fields}
    document = PdfWriter(clone_from=PdfReader(BytesIO(source)))
    for page, values in enumerate((first, {2: total}), 1):
        document.update_page_form_field_values(document.pages[page - 1], {
            f"f{page}_{number}[0]": str(value) for number, value in values.items()
        }, auto_regenerate=False)
    buffer = BytesIO()
    document.write(buffer)
    reader = PdfReader(buffer)
    reader.add_form_topname("Form4562")
    writer.append(reader)
