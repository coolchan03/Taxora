"""2025 f4797--2025.pdf Parts I–III, direct sales of section 1245 equipment."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from hashlib import sha256
from io import BytesIO

from pypdf import PdfReader, PdfWriter

from .money import money
from .diagnostics import refuse


PIN = "e8ab787f2caab6a5f22894e4d13585afafaefcbc59428b70e590a84ea8cf9b54"
FIELDS = ("description", "acquired", "sold", "price", "depreciation", "cost", "selling_expense")


@dataclass(frozen=True)
class EquipmentResult:
    first: dict
    second: dict
    ordinary: Decimal
    capital: Decimal
    losses: Decimal
    line7: Decimal = Decimal("0.00")


def compute(data, *, pass_through=False):
    """Separate section 1245 recapture before applying the section 1231 lookback.

    pass_through is the partnership or S corporation return: line 7 goes to Schedule K and lines
    8, 9, 11 and 12 are skipped (f4797--2025.pdf line 7), so there is no lookback. Property whose
    section 179 deduction was passed through is reported to each owner instead, so it is refused.
    """
    if pass_through:
        if not isinstance(data, dict) or data.get("no_section_179") is not True:
            raise refuse('Corporate 4797', 'n/a', "Confirm that no section 179 deduction was passed through for the property sold; such sales are reported on each Schedule K-1.", "Set no_section_179 to true, or report that sale on the Schedules K-1 by hand.")
        if "prior_1231_losses" in data:
            raise refuse('Corporate 4797', '8', "Partnerships and S corporations skip Form 4797 line 8.", "Remove prior_1231_losses; each owner applies it on their own return.")
        data = {key: value for key, value in data.items() if key != "no_section_179"}
    if (not isinstance(data, dict) or set(data) - {"sales", "ordinary_only", "prior_1231_losses"}
            or not {"sales", "ordinary_only"} <= set(data)
            or data["ordinary_only"] is not True or not isinstance(data["sales"], list)
            or not 1 <= len(data["sales"]) <= 4):
        raise refuse('Corporate 4797', 'n/a', "Form 4797 requires one to four confirmed direct equipment sales.", "Form 4797 requires one to four confirmed direct equipment sales.")
    fields = {}
    second = {}
    zero = money(0)
    prior = money(data.get("prior_1231_losses", 0))
    if prior < 0:
        raise refuse('Corporate 4797', 'n/a', "Enter nonrecaptured section 1231 losses as a positive amount or zero.", "Enter nonrecaptured section 1231 losses as a positive amount or zero.")
    proceeds = short = losses = long_losses = total_gain = recapture = zero
    short_rows = loss_rows = gain_rows = 0
    for sale in data["sales"]:
        if (not isinstance(sale, dict) or set(sale) != {*FIELDS, "reported"}
                or type(sale["reported"]) is not bool):
            raise refuse('Corporate 4797', 'n/a', "Complete all Form 4797 sale fields.", "Complete all Form 4797 sale fields.")
        name = sale["description"]
        if not isinstance(name, str) or not name.strip() or not name.isascii() or not name.isprintable() or len(name) > 24:
            raise refuse('Corporate 4797', 'n/a', "Use a printable Form 4797 description of up to 24 ASCII characters.", "Use a printable Form 4797 description of up to 24 ASCII characters.")
        try:
            acquired, sold = (date.fromisoformat(sale[key]) for key in ("acquired", "sold"))
        except (ValueError, TypeError):
            raise refuse('Corporate 4797', 'n/a', "Use YYYY-MM-DD dates on Form 4797.", "Use YYYY-MM-DD dates on Form 4797.") from None
        if sold.year != 2025 or acquired > sold:
            raise refuse('Corporate 4797', 'n/a', "Enter a 2025 sale date on or after acquisition.", "Enter a 2025 sale date on or after acquisition.")
        long_term = acquired < sold.replace(year=2024)
        if long_term and not pass_through and "prior_1231_losses" not in data:
            raise refuse('Corporate 4797', 'n/a', "Confirm prior nonrecaptured section 1231 losses for long-held equipment.", "Confirm prior nonrecaptured section 1231 losses for long-held equipment.")
        price, depreciation, cost, expense = (money(sale[key]) for key in FIELDS[3:])
        if min(price, depreciation, cost, expense) < 0 or depreciation > cost:
            raise refuse('Corporate 4797', 'n/a', "Check Form 4797 cost, depreciation, price and selling expenses.", "Check Form 4797 cost, depreciation, price and selling expenses.")
        gain = price + depreciation - cost - expense
        if sale["reported"]:
            proceeds += price
        if gain < 0:
            losses -= gain
        row = (name, acquired.strftime("%m/%d/%Y"), sold.strftime("%m/%d/%Y"),
               price, depreciation, cost + expense, gain)
        if not long_term:
            start = 41 + 7 * short_rows
            short_rows += 1
            short += gain
        elif gain <= zero:
            start = 6 + 7 * loss_rows
            loss_rows += 1
            long_losses += gain
        else:
            # Part III lines 19–25b. Property descriptions run down, amounts across.
            recovered = min(depreciation, gain)
            total_gain += gain
            recapture += recovered
            for col, value in enumerate(row[:3]):
                second[1 + 3 * gain_rows + col] = value
            amounts = (price, cost + expense, depreciation, cost + expense - depreciation,
                       gain, depreciation, recovered)
            for i, value in enumerate(amounts):
                second[13 + 4 * i + gain_rows] = value
            gain_rows += 1
            continue
        fields.update({start + col: value for col, value in enumerate(row)})

    residual = total_gain - recapture
    if gain_rows:
        second.update({97: total_gain, 98: recapture, 99: residual})
        fields.update({37: residual, 71: recapture})
    net = residual + long_losses
    capital = max(zero, net - prior)
    if gain_rows or loss_rows:
        fields[38] = net
        if pass_through:
            pass
        elif net < zero:
            fields[69] = -net  # Line 11 already has printed parentheses.
        elif net > zero and prior:
            fields.update({39: prior, 40: capital, 70: net - capital})
    ordinary = short + recapture + (zero if pass_through else net - capital)
    fields.update({3: proceeds, 75: ordinary})
    return EquipmentResult(fields, second, ordinary, capital, losses, net)


def append_pdf(writer, root, identity, result):
    source = (root / "f4797--2025.pdf").read_bytes()
    if sha256(source).hexdigest() != PIN:
        raise refuse('Corporate 4797', 'n/a', "Unexpected 2025 Form 4797 template.", "Unexpected 2025 Form 4797 template.")
    document = PdfWriter(clone_from=PdfReader(BytesIO(source)))
    first = {1: identity["name"], 2: identity["ein"], **result.first}
    for page, values in enumerate((first, result.second), 1):
        if values:
            document.update_page_form_field_values(document.pages[page - 1], {
                f"f{page}_{number}[0]": str(value) for number, value in values.items()
            }, auto_regenerate=False)
    buffer = BytesIO()
    document.write(buffer)
    reader = PdfReader(buffer)
    reader.add_form_topname("Form4797")
    writer.append(reader)
