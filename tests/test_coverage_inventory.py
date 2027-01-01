import csv

from scripts import coverage_inventory as inventory


def test_every_screen_and_jurisdiction_has_a_row():
    from taxora import entry_states, form_screens

    data = inventory.rows()
    keys = [(r["tax_year"], r["jurisdiction"], r["form"]) for r in data]
    assert len(keys) == len(set(keys))
    assert {f for y, j, f in keys if (y, j) == (2025, "US")} == set(form_screens.available_forms())
    assert {f for y, j, f in keys if y == 2025 and j != "US"} == set(entry_states.FORMS)
    assert len({j for y, j, _ in keys if y == 2026 and j != "US"}) == 51


def test_rows_state_the_gap_honestly():
    data = {(r["tax_year"], r["form"]): r for r in inventory.rows() if r["jurisdiction"] == "US"}
    assert data[2026, "8995"]["source"].endswith("not downloaded or pinned")
    assert data[2026, "1040sa"]["calculation"].startswith("provisional")
    assert data[2026, "1041"]["calculation"] == "refused for 2026"
    assert data[2026, "8889"]["entry_screen"] == "yes"


def test_every_missing_source_has_three_searches():
    with inventory.SEARCHES.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    attempts = {}
    for row in rows:
        assert all(row.values()), row
        if row["outcome"] == "missing":
            attempts.setdefault(row["file"], []).append(row["attempt"])
    assert attempts and all(tries == ["1", "2", "3"] for tries in attempts.values())


def test_checked_in_inventory_is_current():
    assert inventory.main(["--check"]) == 0
