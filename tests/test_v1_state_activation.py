"""State switch: states are on by default and refuse when TAXORA_STATES is off."""
import ast
import contextlib
import io
import json
from decimal import Decimal
from pathlib import Path

import pytest

pytestmark = pytest.mark.v1_states_off

ROOT = Path(__file__).resolve().parents[1]
# state_template.py is a non-operative stub, covered by test_state_template.py
SKIP = {"state_registry.py", "state_residency.py", "state_transfers.py", "state_al_tables_2025.py",
        "state_ca_tables_2025.py", "state_template.py", "state_coverage.py",
        # 2024 and 2026 are explicit blocked_source status layers; they do not compute a state package.
        "state_2024.py", "state_2026.py",
        # A fixed-asset helper, not one state's module; its PA switch is checked by its own test below.
        "state_fixed_assets.py"}
CODES = {"AK", "AL", "AR", "AZ", "CA", "CO", "CT", "DC", "DE", "FL", "GA", "HI", "IA", "ID", "IL", "IN", "KS", "KY", "LA", "MA", "MD", "ME", "MI", "MN", "MO", "MS", "MT", "NC", "ND", "NE", "NJ", "NM", "NY", "OH", "OK", "OR", "PA", "RI", "SC", "TN", "TX", "UT", "VA", "VT", "WA", "WI", "WV"}


def test_states_are_on_by_default(monkeypatch):
    monkeypatch.delenv("TAXORA_STATES", raising=False)
    from taxora import release_scope

    assert release_scope.states_active()
    assert release_scope.states_switch_state() == "on"
    assert release_scope.scope_label() == "Tax year 2025 · Federal and states"
    release_scope.require_state_package("LA")
    release_scope.require_states_active()


def test_switch_off_message_names_the_switch(monkeypatch):
    monkeypatch.setenv("TAXORA_STATES", "0")
    from taxora import release_scope

    assert not release_scope.states_active()
    with pytest.raises(ValueError) as caught:
        release_scope.require_state_package("LA")
    text = str(caught.value)
    assert text.startswith("[blocker] State returns line Release switch: LA state workpaper is not active.")
    assert "Remove TAXORA_STATES" in text and "TAXORA_STATES=1" in text


def test_representative_entry_points_refuse_when_off(monkeypatch):
    monkeypatch.setenv("TAXORA_STATES", "0")
    from taxora import (state_al_form40, state_ar_ar1000f, state_ga_net_worth_tax, state_la,
                        state_ms_corporate, state_nc_d400, state_sc_sc1040, state_tn_fae170,
                        state_tx_franchise, state_va_form760, state_wv_it140)

    calls = (
        ("AL", state_al_form40.standard_deduction, ("single", "25999")),
        ("AR", state_ar_ar1000f.regular_table_tax, (5000,)),
        ("GA", state_ga_net_worth_tax.tax_per_scale, ("1000000",)),
        ("LA", state_la.individual_income_tax, (2025, 1, 50000)),
        ("MS", state_ms_corporate.corporate_income_tax_2025, (Decimal("8000"),)),
        ("NC", state_nc_d400.child_deduction_per_child, ("single", "20000")),
        ("SC", state_sc_sc1040.tax_on_income, (6000,)),
        ("TN", state_tn_fae170.franchise_tax, ("1000049.99",)),
        ("TX", state_tx_franchise.total_revenue, ([Decimal("100"), Decimal("250")],)),
        ("VA", state_va_form760.tax_rate_schedule, ("3000",)),
        ("WV", state_wv_it140.rate_schedule_tax, ("117635",)),
    )
    for code, fn, args in calls:
        with pytest.raises(ValueError) as caught:
            fn(*args)
        text = str(caught.value)
        assert text.startswith(f"[blocker] State returns line Release switch: {code} state workpaper is not active."), (code, text)
        assert "TAXORA_STATES" in text


def test_bad_arguments_do_not_hide_the_switch_refusal(monkeypatch):
    monkeypatch.setenv("TAXORA_STATES", "0")
    from taxora import state_al_form40, state_tx_franchise

    for fn, args in ((state_al_form40.standard_deduction, ("bad-status", "not-a-number")),
                     (state_tx_franchise.total_revenue, ([Decimal("-1")],))):
        with pytest.raises(ValueError) as caught:
            fn(*args)
        assert "state workpaper is not active" in str(caught.value)


def test_registry_reports_no_active_states_when_off(monkeypatch):
    monkeypatch.setenv("TAXORA_STATES", "0")
    from taxora.state_registry import available_states

    assert available_states(2025) == ()
    assert available_states(2024) == ()


def test_unknown_switch_value_stays_off_and_says_so(monkeypatch):
    monkeypatch.setenv("TAXORA_STATES", "maybe")
    from taxora import state_la

    with pytest.raises(ValueError) as caught:
        state_la.individual_income_tax(2025, 1, 50000)
    text = str(caught.value)
    assert "state workpaper is not active" in text and "not recognised" in text


def test_entry_points_compute_when_switch_is_on(monkeypatch):
    monkeypatch.setenv("TAXORA_STATES", "1")
    from taxora import (state_al_form40, state_ar_ar1000f, state_ga_net_worth_tax, state_la,
                        state_ms_corporate, state_nc_d400, state_sc_sc1040, state_tn_fae170,
                        state_tx_franchise, state_va_form760, state_wv_it140)

    assert state_al_form40.standard_deduction("single", "25999") == Decimal(3000)
    assert state_ar_ar1000f.regular_table_tax(5000) == Decimal(0)
    assert state_ga_net_worth_tax.tax_per_scale("1000000") == Decimal("500.00")
    assert state_la.individual_income_tax(2025, 1, 50000)["line11"] == 1125
    assert state_ms_corporate.corporate_income_tax_2025(Decimal("8000")) == Decimal("120.00")
    assert state_nc_d400.child_deduction_per_child("single", "20000") == Decimal("3000")
    assert state_sc_sc1040.tax_on_income(6000) == Decimal(74)
    assert state_tn_fae170.franchise_tax("1000049.99") == Decimal("2500.25")
    assert state_tx_franchise.total_revenue([Decimal("100000"), Decimal("250000.50")]) == Decimal("350000.50")
    assert state_va_form760.tax_rate_schedule("3000") == Decimal(60)
    assert state_wv_it140.rate_schedule_tax("117635") == Decimal(4832)


def test_entry_points_compute_with_default_environment(monkeypatch):
    monkeypatch.delenv("TAXORA_STATES", raising=False)
    from taxora import state_al_form40, state_la

    assert state_al_form40.standard_deduction("single", "25999") == Decimal(3000)
    assert state_la.individual_income_tax(2025, 1, 50000)["line11"] == 1125


def test_la_credits_cli_refuses_when_switch_is_off(monkeypatch, tmp_path):
    monkeypatch.setenv("TAXORA_STATES", "0")
    from taxora.__main__ import main

    path = tmp_path / "request.json"
    path.write_text(json.dumps({"tax_year": 2025, "mode": "earned_income_credit",
                                "source_revision_id": "synthetic-r1", "inputs": {}}), encoding="utf-8")
    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        code = main(["--la-credits", str(path)])
    assert code == 1
    assert "state workpaper is not active" in err.getvalue()
    assert "TAXORA_STATES" in err.getvalue()


def test_every_public_state_function_checks_the_switch():
    checked = {}
    for path in sorted((ROOT / "taxora").glob("state_*.py")):
        if path.name in SKIP:
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        code = path.stem.split("_")[1].upper()
        public = [n for n in tree.body if isinstance(n, ast.FunctionDef) and not n.name.startswith("_")]
        assert public, path.name
        for node in public:
            body = node.body
            if (isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant)
                    and isinstance(body[0].value.value, str)):
                body = body[1:]
            first = body[0]
            assert isinstance(first, ast.Expr) and isinstance(first.value, ast.Call), (path.name, node.name)
            call = first.value
            assert isinstance(call.func, ast.Name) and call.func.id == "require_state_package", (path.name, node.name)
            assert [a.value for a in call.args] == [code], (path.name, node.name)
            checked.setdefault(code, []).append(node.name)
    assert set(checked) == CODES, sorted(checked)
    assert sum(len(v) for v in checked.values()) >= 60


def test_pennsylvania_fixed_asset_schedule_checks_the_switch(monkeypatch):
    from taxora import state_fixed_assets
    from taxora.diagnostics import DiagnosticError

    monkeypatch.setenv("TAXORA_STATES", "0")
    with pytest.raises(DiagnosticError, match="(?i)state"):
        state_fixed_assets.pennsylvania_schedule({"tax_year": 2025, "assets": []})
