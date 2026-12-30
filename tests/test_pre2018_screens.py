"""2010-2017 entry screen wiring for Schedule D and Form 8615."""
from taxora.prior_years import screens
from taxora.prior_years.pre2018 import engine, schedule_d


def test_pre2018_schedule_d_screen_matches_engine():
    got = screens.run(2017, "single", {
        "facts": {"exemptions": "1"},
        "sd_short": [{"proceeds": "6000", "basis": "4000"}],
    })
    want = schedule_d.schedule_d(tax_year=2017, filing_status="single",
                                 short_term_rows=[{"proceeds": "6000", "basis": "4000"}])
    assert got["schedule_d"]["lines"]["7"] == want["lines"]["7"]
    assert got["lines"]["13"] == got["schedule_d"]["form1040_line13"]


def test_pre2018_form8615_screen_matches_engine():
    facts = {"parent_status": "mfj", "unearned_income": "5000",
             "parent_taxable_income": "100000", "parent_tax": "15000"}
    got = screens.run(2017, "single", {
        "facts": {"dependent": "1", "exemptions": "0"},
        "1040": {"8a": "5000"},
        "form8615": dict(facts),
    })
    want = engine.form1040(2017, "single", lines={"8a": "5000"}, dependent=True,
                           exemptions=0, earned_income="0", form8615=facts)
    assert got["lines"] == want["lines"]
    assert got["form8615"]["tax"] == want["form8615"]["tax"]


def test_pre2018_screen_has_no_unwired_shortcut_facts():
    keys = {f["name"] for section in screens.sections(2017) if section["key"] == "facts"
            for f in section["fields"]}
    assert "net_capital_gain" not in keys and "no_line_18_19" not in keys
