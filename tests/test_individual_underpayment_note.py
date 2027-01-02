"""The warning that the IRS may bill an underpayment penalty, on 2025 and 2026 Form 1040 copies. Tax is 5,075 and 5,023 on 60,000 of wages."""
import json

import pytest

from taxora import filing_copy, individual_filing
from taxora.individual_extra_payments import underpaid
from test_individual_2026 import wage
from test_individual_farm import ENGINE, YEARS
from test_individual_filing import single


def paying(year, withheld, estimated="0"):
    q = wage("60000", withheld=withheld) if year == 2026 else {**single(), "income": {"wages": "60000", "medicare_wages": "60000"}}
    q["payments"] = {"w2_withholding": withheld, "estimated_payments": estimated}
    return q


def note(year, *paid, **more):
    q = {**paying(year, *paid), **more}
    return underpaid(q, ENGINE[year].compute(q))


@YEARS
def test_it_warns_when_1000_or_more_and_over_a_tenth_was_not_paid_in_time(year):
    assert "penalty" in note(year, "2000") and "line 38" in note(year, "2000")
    assert "penalty" in note(year, "2000", "1000")


@YEARS
def test_it_is_quiet_when_enough_was_paid(year):
    assert note(year, "4600") == note(year, "4100") == note(year, "2000", "2600") == ""


@YEARS
def test_money_sent_with_an_extension_is_too_late_to_count(year):
    assert "penalty" in note(year, "2000", extension_payment="3000")


@YEARS
def test_both_apps_show_it_with_the_draft_and_with_the_copy(year, tmp_path):
    if not ENGINE[year].template_dir(year).is_dir() if year == 2026 else individual_filing.default_template_dir() is None:
        pytest.skip("official PDFs not downloaded")
    source = tmp_path / "return.json"
    source.write_text(json.dumps(paying(year, "2000")), encoding="utf-8")
    draft = filing_copy.make("1040", source, tmp_path / "draft.pdf")
    final = filing_copy.make("1040", source, tmp_path / "copy.pdf", reviewer="R. Reviewer", digest=draft["digest"])
    assert "penalty" in draft["message"] and "penalty" in final["message"] and "Forms W-2" in final["message"]
