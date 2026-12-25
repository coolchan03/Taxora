"""2025 Form 4562 Parts I–IV for reviewed GDS equipment."""
from datetime import date
from hashlib import sha256
from io import BytesIO

from pypdf import PdfReader, PdfWriter

from . import bonus_depreciation, macrs, section179
from .money import money
from .diagnostics import refuse


PIN = "c05f9d1f5e26b1b21e18b0a13adbbcd3d568bb9f3ca53bd7bba7c795c7799b4a"
PERIODS = (3, 5, 7, 10, 15, 20)
KEYS = ("id", "placed", "years", "basis", "treatment")


def _part_one(review, costs):
    """i4562--2025.pdf pp. 4–5. Include eligible costs even when not elected."""
    if (not isinstance(review, dict) or set(review) != {"eligible", "active_income", "carryover", "confirmed"}
            or review["confirmed"] is not True or not isinstance(review["eligible"], dict)):
        raise refuse('Corporate 4562', 'n/a', "Confirm the complete section 179 inventory and business income.", "Confirm the complete section 179 inventory and business income.")
    zero = money(0)
    cost = elected = zero
    fields = {}
    reductions = {}
    for key, raw in review["eligible"].items():
        if key not in costs:
            raise refuse('Corporate 4562', 'n/a', "Section 179 requires a matching 2025 asset ID.", "Section 179 requires a matching 2025 asset ID.")
        value = money(raw)
        if not zero <= value <= costs[key]:
            raise refuse('Corporate 4562', 'n/a', "Section 179 election must be between zero and eligible equipment cost.", "Section 179 election must be between zero and eligible equipment cost.")
        cost += costs[key]
        if value:
            if not key.isascii() or len(key) > 36:
                raise refuse('Corporate 4562', '6', "Use an equipment description of up to 36 ASCII characters for line 6.", "Use an equipment description of up to 36 ASCII characters for line 6.")
            reductions[key] = value
            elected += value
    carry = money(review["carryover"])
    if carry < zero or not (carry or elected):
        raise refuse('Corporate 4562', 'n/a', "Enter a nonnegative carryover and either an election or a prior carryover.", "Enter a nonnegative carryover and either an election or a prior carryover.")
    limit = section179.limit(2025, str(cost))
    if elected > limit:
        raise refuse('Corporate 4562', '5', f"Section 179 elections exceed the line 5 limit of {limit}.", f"Section 179 elections exceed the line 5 limit of {limit}.")
    income = min(limit, max(zero, money(review["active_income"])))
    allowed = min(income, elected + carry)
    fields.update({4: section179.MAXIMUM, 5: cost, 6: section179.PHASE_OUT_THRESHOLD,
                   7: max(zero, cost - section179.PHASE_OUT_THRESHOLD), 8: limit,
                   20: allowed, 21: elected + carry - allowed})
    if limit:
        fields.update({16: elected, 17: elected, 18: carry, 19: income})
    rows = [(key, costs[key], value) for key, value in reductions.items()]
    if len(rows) > 2:
        fields.update({9: "See attached statement", 10: sum(row[1] for row in rows), 11: elected})
    else:
        for i, row in enumerate(rows):
            fields.update({9 + 3 * i + col: value for col, value in enumerate(row)})
    return fields, reductions, rows


def compute(data):
    fields, total, _ = prepare(data)
    return fields, total


def prepare(data):
    """Prior basis is original MACRS basis after prior bonus and expensing."""
    if (not isinstance(data, dict) or set(data) not in ({"reviewed", "assets"},
                                                        {"reviewed", "assets", "section179"})
            or data["reviewed"] is not True or not isinstance(data["assets"], list)
            or (not data["assets"] and "section179" not in data)):
        raise refuse('Corporate 4562', 'n/a', "Form 4562 needs a complete reviewed equipment inventory.", "Form 4562 needs a complete reviewed equipment inventory.")
    zero = money(0)
    total = fourth = prior = bonus = zero
    current = []
    seen = set()
    for asset in data["assets"]:
        if not isinstance(asset, dict) or set(asset) != set(KEYS):
            raise refuse('Corporate 4562', 'n/a', "Complete each Form 4562 asset.", "Complete each Form 4562 asset.")
        key, placed, years, basis, treatment = (asset[k] for k in KEYS)
        if (not isinstance(key, str) or not key.isprintable() or key.strip() != key
                or len(key.split()) != 1 or key.casefold() in seen):
            raise refuse('Corporate 4562', 'n/a', "Enter a unique single-word asset ID.", "Enter a unique single-word asset ID.")
        seen.add(key.casefold())
        try:
            placed = date.fromisoformat(placed)
        except (ValueError, TypeError):
            raise refuse('Corporate 4562', 'n/a', "Enter the service date as YYYY-MM-DD.", "Enter the service date as YYYY-MM-DD.") from None
        if type(years) is not int or years not in PERIODS or placed.year > 2025:
            raise refuse('Corporate 4562', 'n/a', "Check the GDS recovery period and service date.", "Check the GDS recovery period and service date.")
        basis = money(basis)
        if basis <= zero:
            raise refuse('Corporate 4562', 'n/a', "Enter positive depreciable basis for each asset.", "Enter positive depreciable basis for each asset.")
        quarter = (placed.month - 1) // 3 + 1
        mq = f"mid_quarter_q{quarter}"
        if placed.year < 2025:
            if treatment not in ("HY", "MQ"):
                raise refuse('Corporate 4562', 'n/a', "Prior assets require their original HY or MQ convention.", "Prior assets require their original HY or MQ convention.")
            age = 2025 - placed.year
            if age <= years:
                amount = macrs.schedule(basis, years, mq if treatment == "MQ" else "half_year")[age]["amount"]
                if amount < zero:
                    raise refuse('Corporate 4562', 'n/a', "Review prior depreciation rounding against the asset's remaining basis.", "Review prior depreciation rounding against the asset's remaining basis.")
                prior += amount
            continue
        current.append((key, placed, years, basis, treatment, quarter, mq))

    fields, reductions, rows = {}, {}, []
    if "section179" in data:
        fields, reductions, rows = _part_one(data["section179"], {row[0]: row[3] for row in current})
    regular = []
    for key, placed, years, basis, treatment, quarter, mq in current:
        # Reduce by the full election, including any income-limited carryforward.
        basis -= reductions.get(key, zero)
        total += basis
        if quarter == 4:
            fourth += basis
        if treatment != "ineligible":
            try:
                acquired = date.fromisoformat(treatment)
            except (TypeError, ValueError):
                raise refuse('Corporate 4562', 'n/a', "Enter the qualified acquisition date or ineligible.", "Enter the qualified acquisition date or ineligible.") from None
            if not date(2017, 9, 27) < acquired <= placed:
                raise refuse('Corporate 4562', 'n/a', "Check qualified acquisition date against the service date.", "Check qualified acquisition date against the service date.")
            allowance = bonus_depreciation.allowance(
                2025, str(basis), acquired_after_jan19_2025=acquired > date(2025, 1, 19),
                long_production_or_aircraft=False)
            bonus += allowance
            basis -= allowance
        if basis:
            regular.append((years, basis, mq))

    # i4562--2025.pdf p. 11. Apply the strict test before special allowances.
    mid_quarter = fourth * 100 > total * 40
    groups = {}
    for years, basis, mq in regular:
        amount = macrs.schedule(basis, years, mq if mid_quarter else "half_year")[0]["amount"]
        base, deduction = groups.get(years, (zero, zero))
        groups[years] = base + basis, deduction + amount
    fields.update({22: bonus, 25: prior})
    line22 = fields.get(20, zero) + bonus + prior
    for years, (basis, deduction) in groups.items():
        start = 27 + 6 * PERIODS.index(years)
        row = (basis, years, "MQ" if mid_quarter else "HY",
               "200 DB" if years <= 10 else "150 DB", deduction)
        fields.update({start + i: value for i, value in enumerate(row)})
        line22 += deduction
    return fields, line22, rows


def append_pdf(writer, root, identity, result):
    source = (root / "f4562--2025.pdf").read_bytes()
    if sha256(source).hexdigest() != PIN:
        raise refuse('Corporate 4562', 'n/a', "Unexpected 2025 Form 4562 template.", "Unexpected 2025 Form 4562 template.")
    fields, total, _ = result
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
