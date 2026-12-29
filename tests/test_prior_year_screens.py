"""Entry screens for 2018-2023: every engine line has a printed caption, and typed text gives the engine's own figures."""
import pytest

from taxora.prior_years import engine, screens


@pytest.mark.parametrize("year", engine.YEARS)
def test_every_line_is_captioned_and_offered_once(year):
    for section in screens.sections(year):
        names = [f["name"] for f in section["fields"]]
        assert len(names) == len(set(names))
        assert all(len(f["label"]) >= 5 for f in section["fields"])
    lines = screens.entry_lines(year)
    for form in lines:
        assert set(screens.captions()[str(year)][form]) >= set(lines[form])
    carried = {t for _, _, t in engine.data_for(year)["carry"]}
    assert not carried & set(lines["1040"])


@pytest.mark.parametrize("year", engine.YEARS)
def test_typed_text_matches_the_engine(year):
    wages = "1a" if "1a" in screens.entry_lines(year)["1040"] else "1"
    got = screens.run(year, "single", {
        "facts": {"boxes": "1"}, "1040": {wages: " 50,000 ", "2a": ""},
        "interest": [{"payer": "Sample Bank", "amount": "100"}, {}],
        "sc": [{"1": "10000", "8": "500", "other_expenses": "500"}], "se": [{"line_2": "9000"}]})
    want = engine.form1040(year, "single", lines={wages: "50000"}, boxes=1,
                           schedule_b_result=engine.schedule_b(year, [("Sample Bank", "100")], []),
                           schedule_c_results=[engine.schedule_c(year, {"1": "10000", "8": "500"}, other_expenses=[("x", "500")])],
                           schedule_se_results=[engine.schedule_se(year, line_2="9000")])
    assert got["lines"] == want["lines"] and got["schedules"] == want["schedules"]


def test_refusals_are_the_engines():
    with pytest.raises(engine.PriorYearError, match="Schedule SE"):
        screens.run(2023, "single", {"sc": [{"1": "10000"}]})
    with pytest.raises(engine.PriorYearError, match="Schedule D Tax"):
        screens.run(2023, "single", {"facts": {"net_capital_gain": "10"}})
    with pytest.raises(engine.PriorYearError, match="unknown entry"):
        screens.run(2023, "single", {"1040": {"99": "1"}})


def test_2020_unemployment_exclusion_and_joint_split_from_the_screen():
    single = screens.run(2020, "single", {"s1": {"7": "5000"}})
    assert single["lines"]["8"] == 0 and single["unemployment_exclusion"]["excluded"] == 5000
    joint = screens.run(2020, "mfj", {"s1": {"7": "25000"},
                                     "facts": {"unemployment_spouse": "5000"}})
    assert joint["unemployment_exclusion"]["excluded"] == 15200


def test_2018_2021_schedule_d_tax_worksheet_lines_from_the_screen():
    facts = {"schedule_d_line_15": "100000", "schedule_d_line_16": "100000",
             "schedule_d_line_18": "1000", "schedule_d_line_19": "0"}
    got = screens.run(2019, "single", {"1040": {"1": "200000"}, "facts": facts})
    want = engine.form1040(2019, "single", lines={"1": "200000"}, schedule_d={
        "line_18_or_19_positive": True, "line_15": "100000", "line_16": "100000",
        "line_18": "1000", "line_19": "0"})
    assert "schedule_d_tax_worksheet" in got
    assert got["lines"] == want["lines"]


def test_2024_schedule_captions():
    lines = screens.entry_lines(2024)
    assert all(len(screens.captions()["2024"][f][line]) > 5 for f in lines for line in lines[f])
