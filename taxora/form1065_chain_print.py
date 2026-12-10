"""Strict draft print bridges for the 2025 Form 1065 calculation chain.

Page-1 captions and order are from the SHA-256-pinned IRS f1065--2025.pdf;
line 16c uses a short explanatory label for the printed line 16a-minus-16b result.
The K-1 bridge reuses the strict plain-amount model and captions in
form1065_schedules; coded boxes remain refused. These are text previews, not
fileable forms. Source hashes: f1065--2025.pdf
0f19f556e12ef53c41ba27e5930b4373103f3abcf64693c4ea686451b2a8f56f;
f1065sk1--2025.pdf 66098d4d48537ce2dac1f093d6351567957896e5843d8c524823b380068f6547.
"""
from taxora.form1065_chain import compute
from taxora.form1065_print import build_page_print, build_k1_print as build_k1_model
from taxora.form1065_schedules import K1_BOX_CAPTIONS, build_k1_print as validate_k1

PAGE1_LINE_ORDER = (
    "1a", "1b", "1c", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11",
    "12", "13", "14", "15", "16a", "16b", "16c", "17", "18", "19", "20", "21",
    "22", "23",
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
}


def build_page1_print(inputs, attachments=None):
    """Recompute the page-1 chain and build its complete income/deduction preview."""
    if type(inputs) is not dict:
        raise ValueError("Form 1065 page-1 inputs must be an object.")
    result = compute(**inputs)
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
    return build_page_print("Form 1065 page 1", PAGE1_LINE_ORDER,
                            {key: str(value) for key, value in values.items()},
                            PAGE1_CAPTIONS, attachments=attachments)


def build_k1_print(amounts, attachments=None):
    """Build a K-1 preview, refusing coded boxes and showing unsupported rows missing."""
    validated = validate_k1(amounts)
    values = {row.box: str(row.amount) for row in validated.rows}
    return build_k1_model(tuple(K1_BOX_CAPTIONS), values, K1_BOX_CAPTIONS,
                          attachments=attachments)
