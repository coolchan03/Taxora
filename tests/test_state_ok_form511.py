"""Oklahoma 2025 Form 511 lines 9-14a; numbers hand-read from the pinned packet."""
import json
from decimal import Decimal
from pathlib import Path

import pytest

from taxora import release_scope
from taxora import state_ok_form511 as ok

on = pytest.mark.skipif(not release_scope.states_active(), reason="TAXORA_STATES is off")


@pytest.mark.v1_states_off
def test_refuses_when_switch_off(monkeypatch):
    monkeypatch.delenv("TAXORA_STATES", raising=False)
    for call in (lambda: ok.tax_2025("single", 5000),
                 lambda: ok.compute_511_tax(filing_status="bad", line9_income="x", exemptions=-1)):
        with pytest.raises(ValueError, match="OK state workpaper is not active"):
            call()


def test_table_is_complete():
    rows = json.loads(Path("data/ok-2025-tax-table.json").read_text())["rows"]
    assert [r[0] for r in rows] == list(range(0, 100000, 50))


@on
def test_packet_table_example_and_edges():
    # Page 27 example: taxable income $14,793, married filing joint, tax $325.
    assert ok.tax_2025("mfj", 14793) == 325
    assert ok.tax_2025("single", 14750) == 513
    assert ok.tax_2025("single", 49) == 0
    assert ok.tax_2025("single", 99999) == 4560
    assert ok.tax_2025("hoh", 99999) == 4372


@on
def test_over_100000_worksheets():
    assert ok.tax_2025("mfs", 100000) == 4562
    assert ok.tax_2025("qss", 100000) == 4373
    assert ok.tax_2025("single", 110000) == 5037  # 4,562 + 475
    assert ok.tax_2025("mfj", 100010) == 4373  # 4,373.475 rounds down


@on
def test_lines_9_to_14a():
    out = ok.compute_511_tax(filing_status="mfj", line9_income="29493", exemptions=2, reviewed=True)
    assert (out["10"], out["11"], out["12"], out["13"], out["14a"]) == (12700, 2000, 14700, 14793, 325)
    low = ok.compute_511_tax(filing_status="single", line9_income="5000", exemptions=1, reviewed=True)
    assert low["13"] == Decimal(-2350) and low["14a"] == 0


@on
def test_refusals():
    base = dict(filing_status="single", line9_income="20000", exemptions=1, reviewed=True)
    for change, text in (
        ({"reviewed": False}, "reviewed"), ({"itemized": True}, "511-D"),
        ({"line4_out_of_state_income": "1"}, "511-E"), ({"farm_income_averaging": True}, "573"),
        ({"exemptions": -1}, "line 11"), ({"line9_income": "20000.50"}, "whole dollars"),
        ({"filing_status": "x"}, "filing status"),
    ):
        with pytest.raises(ValueError, match=text):
            ok.compute_511_tax(**{**base, **change})
