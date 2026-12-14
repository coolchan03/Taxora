import copy
import json
from pathlib import Path

import pytest

from taxora.clients import new_client_id
from taxora.diagnostics import Severity
from taxora.integrations.aera import (
    AeraError,
    TaxAdjustment,
    book_balances,
    import_export,
    parse_export,
    tax_balances,
    validate_export,
)
from taxora.money import Money
from taxora.store import StaticKeyProvider, TaxoraFile

FIXTURE = Path(__file__).parent / "fixtures" / "aera_sample.json"


def sample():
    return parse_export(FIXTURE.read_bytes())


def codes(report, sev=None):
    return {d.code for d in report.diagnostics if sev is None or d.severity is sev}


def test_sample_is_valid():
    r = validate_export(sample())
    assert r.is_fileable(), r.to_json()
    assert "AERA_AJE_PENDING" in codes(r, Severity.INFO)
    assert "AERA_TRIP_EVIDENCE" not in codes(r)


def test_floats_rejected_at_parse():
    with pytest.raises(AeraError):
        parse_export('{"amount": 1.5}')


def test_out_of_balance_blocks():
    e = sample()
    e["trial_balance"][0]["debit"] = "50000.01"
    e["trial_balance"][0]["splits"][0]["amount"] = "30000.01"
    r = validate_export(e)
    assert "AERA_OUT_OF_BALANCE" in codes(r) and not r.is_fileable()


def test_splits_must_reconcile():
    e = sample()
    e["trial_balance"][0]["splits"][1]["amount"] = "1.00"
    assert "AERA_SPLITS" in codes(validate_export(e))


def test_secrets_rejected():
    e = sample()
    e["company"]["api_key"] = "nope"
    assert "AERA_SECRET" in codes(validate_export(e))


def test_unmapped_ownership_assets_trips():
    e = sample()
    del e["trial_balance"][2]["tax_mapping"]
    e["ownership"][1]["percent"] = "30"
    e["assets"][0]["placed_in_service"] = "2023-02-01"
    e["vehicles"][0]["trips"][1]["purpose"] = "vacation"
    e["vehicles"][0]["trips"][0].pop("evidence")
    c = codes(validate_export(e))
    assert {"AERA_UNMAPPED", "AERA_OWNERSHIP_TOTAL", "AERA_ASSET_DATES", "AERA_TRIP", "AERA_TRIP_EVIDENCE"} <= c


def test_year_and_aje_rules():
    e = sample()
    e["tax_year"] = 2009
    assert "AERA_YEAR" in codes(validate_export(e))
    e = sample()
    e["adjusting_entries"][0]["lines"][1]["credit"] = "400.00"
    del e["adjusting_entries"][0]["approved_by"]
    c = codes(validate_export(e))
    assert {"AERA_AJE_BALANCE", "AERA_AJE_APPROVER"} <= c


def test_only_approved_ajes_post_and_tax_adjustments_leave_books():
    e = sample()
    books = book_balances(e)
    assert books["6000"] == Money("90500.00")  # AJE-1 approved, AJE-2 not
    assert books["4000"] == Money("-100000.00")
    snapshot = dict(books)
    adj = TaxAdjustment("T1", "6000", Money("-500.00"), "temporary", "synthetic book-tax difference")
    tax = tax_balances(books, [adj])
    assert tax["6000"] == Money("90000.00")
    assert books == snapshot
    with pytest.raises(AeraError):
        TaxAdjustment("T2", "6000", Money(1), "other", "synthetic reason here")


def test_short_year_warning():
    e = sample()
    e["period"]["start"] = "2023-07-01"
    assert "AERA_SHORT_YEAR" in codes(validate_export(e), Severity.WARNING)


def test_idempotent_import_and_supersede(tmp_path):
    store = TaxoraFile.create(tmp_path / "S.taxora", client_id=new_client_id(), client_code="S",
                              entity_type="partnership", key_provider=StaticKeyProvider(b"k" * 32))
    e = sample()
    key, created = import_export(store, e, author="prep")
    assert created
    assert import_export(store, copy.deepcopy(e), author="prep") == (key, False)
    changed = copy.deepcopy(e)
    changed["exported_at"] = "2024-02-02T12:00:00Z"
    with pytest.raises(AeraError):
        import_export(store, changed, author="prep")
    key2, created2 = import_export(store, changed, author="prep", supersedes=e["export_id"])
    assert created2 and key2 != key
    assert store.load("aera_import", key2)["supersedes"] == e["export_id"]
    bad = copy.deepcopy(e)
    bad["trial_balance"][0]["debit"] = "1.00"
    with pytest.raises(AeraError):
        import_export(store, bad, author="prep")
    store.close()
