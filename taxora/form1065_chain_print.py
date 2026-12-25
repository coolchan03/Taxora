"""Strict draft print bridges for the 2025 Form 1065 calculation chain.

Page-1 captions and order are from the SHA-256-pinned IRS f1065--2025.pdf;
line 16c uses a short explanatory label for the printed line 16a-minus-16b result.
The K-1 bridge reuses the strict plain-amount model and captions in
form1065_schedules; coded boxes 11, 13, 14, 18 and 19 print by code with the
captions in form1065_k1_codes, and other coded boxes remain refused. These are text previews, not
fileable forms. Lines 24-32a print MISSING unless the tax and payment entries
are given; nonzero lines 24-27 and 29 are refused until their forms are joined.
Bank-routing fields (32b-32d) are omitted. Source hashes: f1065--2025.pdf
0f19f556e12ef53c41ba27e5930b4373103f3abcf64693c4ea686451b2a8f56f;
f1065sk1--2025.pdf 66098d4d48537ce2dac1f093d6351567957896e5843d8c524823b380068f6547."""
from taxora.form1065_chain import compute
from taxora.form1065_print import NONE, STMT, build_page_print, build_k1_print as build_k1_model
from taxora.form1065_schedules import (K1_BOX_CAPTIONS, K1_ITEM_L_CAPTIONS,
                                      build_k1_print as validate_k1)
from taxora.money import money, amount as format_amount, arithmetic_context
from decimal import Decimal, ROUND_HALF_UP, localcontext

PAGE1_LINE_ORDER = (
    "1a", "1b", "1c", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11",
    "12", "13", "14", "15", "16a", "16b", "16c", "17", "18", "19", "20", "21",
    "22", "23", "24", "25", "26", "27", "28", "29", "30", "31", "32a",
)

PAGE1_CAPTIONS = {
    "1a": "Gross receipts or sales",
    "1b": "Less returns and allowances",
    "1c": "Balance",
    "2": "Cost of goods sold (attach Form 1125-A)",
    "3": "Gross profit. Subtract line 2 from line 1c",
    "4": "Ordinary income (loss) from other partnerships, estates, and trusts (attach statement)",
    "5": "Net farm profit (loss) (attach Schedule F (Form 1040))",
    "6": "Net gain (loss) from Form 4797, Part II, line 17 (attach Form 4797)",
    "7": "Other income (loss) (attach statement)",
    "8": "Total income (loss). Combine lines 3 through 7",
    "9": "Salaries and wages (other than to partners) (less employment credits)",
    "10": "Guaranteed payments to partners",
    "11": "Repairs and maintenance",
    "12": "Bad debts",
    "13": "Rent",
    "14": "Taxes and licenses",
    "15": "Interest",
    "16a": "Depreciation (if required, attach Form 4562)",
    "16b": "Less depreciation reported on Form 1125-A and elsewhere on return",
    "16c": "Depreciation (line 16a less line 16b)",
    "17": "Depletion (Do not deduct oil and gas depletion.)",
    "18": "Retirement plans, etc.",
    "19": "Employee benefit programs",
    "20": "Energy efficient commercial buildings deduction (attach Form 7205)",
    "21": "Other deductions (attach statement)",
    "22": "Total deductions. Add the amounts shown in the far right column for lines 9 through 21",
    "23": "Ordinary business income (loss). Subtract line 22 from line 8",
    "24": "Interest due under the look-back method—completed long-term contracts (attach Form 8697)",
    "25": "Interest due under the look-back method—income forecast method (attach Form 8866)",
    "26": "BBA AAR imputed underpayment (see instructions)",
    "27": "Other taxes (see instructions)",
    "28": "Total balance due. Add lines 24 through 27",
    "29": "Elective payment election amount from Form 3800",
    "30": "Payment (see instructions)",
    "31": "Amount owed",
    "32a": "Overpayment",
}


# 2024 Form 1065 page 1 has a single line 32 "Overpayment" (no 32a-32d direct
# deposit lines); lines 1a-31 captions are the same as 2025.
PAGE1_LINE_ORDER_2024 = tuple("32" if line == "32a" else line for line in PAGE1_LINE_ORDER)
PAGE1_CAPTIONS_2024 = {("32" if key == "32a" else key): ("Overpayment" if key == "32a" else value)
                       for key, value in PAGE1_CAPTIONS.items()}

TAX_PAYMENT_INPUTS = ("24", "25", "26", "27", "29", "30")
# Lines whose nonzero amounts need a form Taxora does not join to page 1 yet.
TAX_PAYMENT_NOT_BUILT = {"24": "Form 8697", "25": "Form 8866", "26": "the BBA administrative adjustment request",
                         "27": "the other-taxes statement", "29": "Form 3800"}


def tax_and_payment(entries):
    """Page 1 lines 24-32a.

    Line 28 adds lines 24 through 27. Line 31 is the amount owed when lines 29 plus 30 are
    smaller than line 28; line 32a is the overpayment when they are larger (printed line
    text, f1065 Tax and Payment section). Lines 24-27 and 29 must be zero here because the
    forms behind them are not joined to page 1 yet; line 30 is the payment made.
    """
    if type(entries) is not dict or set(entries) != set(TAX_PAYMENT_INPUTS):
        raise refuse('Form 1065', '24', "Form 1065 lines 24-32a need lines " + ", ".join(TAX_PAYMENT_INPUTS) + ".", "Form 1065 lines 24-32a need lines " + ", ".join(TAX_PAYMENT_INPUTS) + ".")
    v = {k: money(entries[k]) for k in TAX_PAYMENT_INPUTS}
    zero = Decimal("0.00")
    for line, form in TAX_PAYMENT_NOT_BUILT.items():
        if v[line] != zero:
            raise refuse('Form 1065', 'see message', f"Form 1065 line {line} needs {form}, which is not joined to page 1 yet.", f"Form 1065 line {line} needs {form}, which is not joined to page 1 yet.")
    if v["30"] < zero:
        raise refuse('Form 1065', '30', "Form 1065 line 30 payment cannot be negative.", "Form 1065 line 30 payment cannot be negative.")
    v["28"] = v["24"] + v["25"] + v["26"] + v["27"]
    paid = v["29"] + v["30"]
    v["31"] = v["28"] - paid if paid < v["28"] else zero
    v["32a"] = paid - v["28"] if paid > v["28"] else zero
    return v


def build_page1_print(inputs, attachments=None, tax_payment=None, tax_year=2025):
    """Recompute the page-1 chain and build its income/deduction preview.

    Lines 24-32 (2024) or 24-32a (2025) print MISSING unless `tax_payment` (see
    tax_and_payment) is given.
    """
    if type(tax_year) is not int or tax_year not in (2024, 2025):
        raise refuse('Form 1065', 'n/a', "Form 1065 page 1 printing supports tax years 2024 and 2025.", "Form 1065 page 1 printing supports tax years 2024 and 2025.")
    if type(inputs) is not dict:
        raise refuse('Form 1065', 'n/a', "Form 1065 page-1 inputs must be an object.", "Form 1065 page-1 inputs must be an object.")
    result = compute(tax_year=tax_year, **inputs)
    values = {
        "1a": inputs["gross_receipts"], "1b": inputs["returns_allowances"],
        "1c": result["1c"], "2": result["2"], "3": result["3"],
        "4": result["4"], "5": result["5"], "6": result["6"], "7": result["7"],
        "8": result["8"], "9": result["9"], "10": result["10"], "11": result["11"],
        "12": result["12"], "13": result["13"], "14": result["14"], "15": result["15"],
        "16a": inputs["depreciation_16a"], "16b": inputs["depreciation_1125a_16b"],
        "16c": result["16c"], "17": result["17"], "18": result["18"],
        "19": result["19"], "20": result["20"], "21": result["21"],
        "22": result["22"], "23": result["23"],
    }
    if tax_payment is not None:
        paid = tax_and_payment(tax_payment)
        if tax_year == 2024:
            paid["32"] = paid.pop("32a")
        values.update(paid)
    order, captions = ((PAGE1_LINE_ORDER, PAGE1_CAPTIONS) if tax_year == 2025
                       else (PAGE1_LINE_ORDER_2024, PAGE1_CAPTIONS_2024))
    values.update({line: None for line in order if line not in values})
    return build_page_print("Form 1065 page 1", order,
                            {key: None if value is None else _print_amount(value)
                             for key, value in values.items()},
                            captions, attachments=attachments)


from taxora.k1_print import STATEMENT_CODES
from .diagnostics import refuse


def build_k1_print(amounts, attachments=None, *, item_l=None, none_reported=(), statements=()):
    """Build a K-1 preview, refusing coded boxes and showing unsupported rows missing.

    none_reported lists bare K-1 boxes reviewed as having nothing to report; they print
    "none". A box with an amount or a code row cannot also be none_reported.
    statements lists coded entries reported only on an attached statement (box 20 code Z,
    Section 199A information); they print "STMT".
    """
    from taxora import form1065_k1_codes as codes
    for key in STATEMENT_CODES:
        if key in amounts:
            raise refuse('Form 1065', 'n/a', f"Schedule K-1 {key} is statement-only; use statements=({key!r},) and attach the statement.", f"Schedule K-1 {key} is statement-only; use statements=({key!r},) and attach the statement.")
    statements = tuple(statements)
    if len(set(statements)) != len(statements):
        raise refuse('Form 1065', 'n/a', "Schedule K-1 statement codes must not repeat.", "Schedule K-1 statement codes must not repeat.")
    for key in statements:
        if key not in STATEMENT_CODES:
            raise refuse('Form 1065', 'n/a', f"Schedule K-1 {key} is not a statement-only entry here.", f"Schedule K-1 {key} is not a statement-only entry here.")
    validated = validate_k1(amounts, item_l=item_l)
    values = {row.box: str(row.amount) for row in validated.rows}
    none_reported = tuple(none_reported)
    for box in none_reported:
        if box not in K1_BOX_CAPTIONS:
            raise refuse('Form 1065', 'n/a', f"Schedule K-1 box {box} is not on the printed 2025 form.", f"Schedule K-1 box {box} is not on the printed 2025 form.")
        if any(key == box or (key.startswith(box) and key[len(box):].isalpha())
               for key in [row.box for row in validated.rows] + list(statements)):
            raise refuse('Form 1065', 'n/a', f"Schedule K-1 box {box} has entries and cannot be marked none.", f"Schedule K-1 box {box} has entries and cannot be marked none.")
        values[box] = NONE
    coded = {row.box: row.caption for row in validated.rows if row.box not in K1_BOX_CAPTIONS
             and not row.box.startswith("L.")}
    for key in statements:
        coded[key] = codes.caption(key)
        values[key] = STMT
    captions = {**K1_BOX_CAPTIONS, **{
        f"L.{key}": caption for key, caption in K1_ITEM_L_CAPTIONS.items()
    }, **coded}
    order = []
    for box in K1_BOX_CAPTIONS:
        codes_here = sorted((key for key in coded if key[:len(box)] == box and key[len(box):].isalpha()),
                            key=codes.order_key)
        # A coded box prints its code rows in place of the bare box line.
        order.extend(codes_here if codes_here else [box])
    order = tuple(order) + tuple(f"L.{key}" for key in K1_ITEM_L_CAPTIONS)
    return build_k1_model(order, values, captions, attachments=attachments)


def build_k1_print_from_allocation(result, partner, attachments=None, *, item_l=None, statements=()):
    """Preview one partner's K-1 from a reviewed partnership allocation workpaper.

    The allocation's normalized box candidates (including coded keys such as
    13A, 18C, 19A and 19D) are printed as-is; nothing is inferred or added.
    """
    if not isinstance(result, dict) or not str(result.get("schema", "")).startswith("taxora/partnership-allocation"):
        raise refuse('Form 1065', 'n/a', "K-1 preview needs a partnership allocation workpaper result.", "K-1 preview needs a partnership allocation workpaper result.")
    owners = result.get("owners")
    if not isinstance(owners, dict) or partner not in owners:
        raise refuse('Form 1065', 'n/a', "Partner is not in this allocation workpaper.", "Partner is not in this allocation workpaper.")
    return build_k1_print(dict(owners[partner]["box_candidates"]), attachments, item_l=item_l, statements=statements)


def _print_amount(value):
    """Round calculated Decimal values to cents using Taxora's money context."""
    if isinstance(value, Decimal):
        with localcontext(arithmetic_context()):
            return format(value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP), ".2f")
    return format_amount(money(value))
