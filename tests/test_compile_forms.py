"""Hand-worked page 1 examples from references/federal/irs/2025/f1120[h]--2025.pdf."""
from decimal import Decimal

import pytest

from scripts.compile_forms import OUTPUT, build, parse_row, scan_page
from taxora.engine import evaluate
from taxora.generated_2025 import FORM_1120H
from taxora.form1120_chain import PAGE_ROWS, compute
from taxora.reference_files import reference_path


def test_pinned_sources():
    if not reference_path("federal", "irs", "2025", "f1120--2025.pdf").is_file():
        pytest.skip("2025 IRS source archive unavailable")
    assert build() == OUTPUT.read_text(encoding="utf8")


def test_extraction_boundaries():
    assert parse_row("z Add lines 1a through 1c . . 1z") == ("1z", "sum", ("1a", "1b", "1c"))
    assert parse_row("9 Add lines 1z, 2b, and 8. This is your total income . . 9") == (
        "9", "sum", ("1z", "2b", "8"))
    assert parse_row("3 Gross profit. Subtract line 2 from line 1c . . . 3") == (
        "3", "difference", ("1c", "2"))
    assert parse_row("c Add lines 29a and 29b . . . 29c") == ("29c", "sum", ("29a", "29b"))
    assert parse_row("11 Total income. Add lines 3 through 10 . . 11")[2] == tuple("3456789") + ("10",)
    assert parse_row("11 Add lines 3 through 10 . . 12") is None
    assert parse_row("11 If eligible. Add lines 3 through 10 . . 11") is None
    assert parse_row("22 Subtract line 21 from line 20. See instructions for recapture . . 22") is None


def test_cross_section_collision():
    class Page:
        def extract_text(self, **kwargs):
            return "3 Add lines 1 and 2 . . 3\n3 Subtract line 2 from line 1 . . 3\n4 Multiply by 30%"

    assert scan_page(Page()) == {"candidates": {}, "ambiguous": ["3"], "review": ["4 Multiply by 30%"]}


def test_hoa_2025():
    data = {item.name: 0 for item in FORM_1120H.inputs}
    data.update({"1": 500, "7": 50, "9": 20, "15": 30, "18": 100, "22": 120, "23g": 130})
    assert evaluate(FORM_1120H, data).lines == {
        "8": "550.00", "16": "50.00", "17": "500.00", "19": "400.00",
        "24": "0.00", "25": "10.00"}
    data["23g"] = 90
    assert evaluate(FORM_1120H, data).lines["24"] == "30.00"


def test_corporate_2025():
    # 4..10 total 49 less 18 for the signed 4797 loss. 12..26 total 285.
    data = {name: n for n, name in PAGE_ROWS.items()}
    data.update(gross_receipts=1000, returns_allowances=10, cost_of_goods_sold=90,
                gain_4797=-9, nol_deduction=0, special_deductions=46, payments=100)
    result = compute(**data)
    expected = {"1c": 990, "3": 900, "11": 931, "27": 285, "28": 646,
                "29c": 46, "30": 600, "31": 126, "35": 26, "36": 0}
    for line, value in expected.items():
        assert result[line] == Decimal(value)
    del data["bad_debts"]
    with pytest.raises(ValueError, match="bad_debts"):
        compute(**data)
