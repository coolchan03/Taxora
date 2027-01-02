from scripts.scoreboard import main, render


def test_scoreboard_counts_match_the_code():
    from taxora.form_capabilities import all_capabilities

    text = render()
    assert f"Entry screens: {len(all_capabilities())}" in text
    assert "Filing-ready: 0" in text


def test_scoreboard_lists_every_state_and_dc():
    from taxora.state_coverage import coverage

    rows = coverage(2025)["states"]
    text = render()
    assert len(rows) == 51
    for row in rows:
        assert f"| {row['code']} | {row['status']} |" in text


def test_checked_in_scoreboard_is_current():
    assert main(["--check"]) == 0
