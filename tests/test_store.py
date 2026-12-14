import os
import sqlite3
from decimal import Decimal

import pytest

from taxora.clients import new_client_id
from taxora.money import Money
from taxora.store import StaticKeyProvider, StoreError, TaxoraFile, record_key
from taxora.store.codec import CodecError

KEY = StaticKeyProvider(b"k" * 32, key_id="test")
# Synthetic payload only.
PAYLOAD = {"gross_receipts": Money("125000.00"), "ratio": Decimal("0.5"), "lines": [Money(1), Money(2)], "note": "synthetic"}


def make(tmp_path, **kw):
    kw.setdefault("key_provider", KEY)
    return TaxoraFile.create(tmp_path / "SAMPLE.taxora", client_id=new_client_id(), client_code="sample01",
                             entity_type="partnership", **kw)


def test_roundtrip_and_history(tmp_path):
    with make(tmp_path) as f:
        k = record_key(2023, "1065")
        assert f.save("return", k, PAYLOAD, author="prep") == 1
        assert f.save("return", k, {**PAYLOAD, "note": "v2"}, author="prep", note="edit") == 2
        assert f.load("return", k)["note"] == "v2"
        assert f.load("return", k, 1) == PAYLOAD
        assert [v.version for v in f.history("return", k)] == [1, 2]
        assert f.keys("return") == ["2023/1065"]
        assert f.verify() == []
    with TaxoraFile.open(tmp_path / "SAMPLE.taxora", key_provider=KEY) as f:
        assert f.load("return", "2023/1065")["gross_receipts"] == Money("125000.00")
        assert f.meta("client_code") == "SAMPLE01"


def test_years_before_2010_rejected():
    with pytest.raises(Exception):
        record_key(2009, "1040")


def test_encrypted_on_disk(tmp_path):
    with make(tmp_path) as f:
        f.save("return", "2023/1065", {"marker": "SYNTHETIC-MARKER-XYZ"}, author="prep")
    raw = (tmp_path / "SAMPLE.taxora").read_bytes()
    assert b"SYNTHETIC-MARKER-XYZ" not in raw


def test_encryption_required_by_default(tmp_path):
    with pytest.raises(StoreError):
        TaxoraFile.create(tmp_path / "x.taxora", client_id=new_client_id(), client_code="x", entity_type="individual")
    f = TaxoraFile.create(tmp_path / "x.taxora", client_id=new_client_id(), client_code="x",
                          entity_type="individual", encrypt=False)
    assert not f.encrypted
    f.close()


def test_wrong_key_and_password(tmp_path):
    make(tmp_path).close()
    with pytest.raises(StoreError):
        TaxoraFile.open(tmp_path / "SAMPLE.taxora", key_provider=StaticKeyProvider(b"z" * 32))
    with pytest.raises(StoreError):
        TaxoraFile.open(tmp_path / "SAMPLE.taxora")


def test_password_protection_and_change(tmp_path):
    f = make(tmp_path, key_provider=None, password="synthetic-pass-1")
    f.save("return", "2023/1065", PAYLOAD, author="prep")
    f.close()
    with pytest.raises(StoreError):
        TaxoraFile.open(tmp_path / "SAMPLE.taxora", password="wrong")
    f = TaxoraFile.open(tmp_path / "SAMPLE.taxora", password="synthetic-pass-1")
    f.change_password("synthetic-pass-2")
    f.close()
    with pytest.raises(StoreError):
        TaxoraFile.open(tmp_path / "SAMPLE.taxora", password="synthetic-pass-1")
    f = TaxoraFile.open(tmp_path / "SAMPLE.taxora", password="synthetic-pass-2")
    assert f.load("return", "2023/1065") == PAYLOAD
    f.change_password(None, key_provider=KEY)
    f.close()
    with TaxoraFile.open(tmp_path / "SAMPLE.taxora", key_provider=KEY) as f:
        assert f.load("return", "2023/1065") == PAYLOAD


def test_optimistic_concurrency(tmp_path):
    with make(tmp_path) as f:
        f.save("return", "2023/1065", PAYLOAD, author="a")
        f.save("return", "2023/1065", PAYLOAD, author="b", expected_version=1)
        with pytest.raises(StoreError):
            f.save("return", "2023/1065", PAYLOAD, author="a", expected_version=1)


def test_autosave_and_recovery_after_crash(tmp_path):
    f = make(tmp_path)
    f.save("return", "2023/1065", PAYLOAD, author="prep")
    f.autosave("return", "2023/1065", {**PAYLOAD, "note": "unsaved"})
    f._conn.close()  # simulate a crash: no clean close
    with TaxoraFile.open(tmp_path / "SAMPLE.taxora", key_provider=KEY) as g:
        [d] = g.drafts()
        assert (d.key, d.base_version) == ("2023/1065", 1)
        assert g.load_draft("return", "2023/1065")["note"] == "unsaved"
        assert g.load("return", "2023/1065")["note"] == "synthetic"
        assert g.commit_draft("return", "2023/1065", author="prep") == 2
        assert g.drafts() == []


def test_failed_transaction_rolls_back(tmp_path):
    with make(tmp_path) as f:
        with pytest.raises(CodecError):
            f.save("return", "2023/1065", {"bad": 1.5}, author="prep")
        assert f.latest_version("return", "2023/1065") == 0
        assert f.verify() == []


def test_append_only_and_tamper_detection(tmp_path):
    with make(tmp_path) as f:
        f.save("return", "2023/1065", PAYLOAD, author="prep")
        f.save("return", "2023/1065", PAYLOAD, author="prep")
        with pytest.raises(sqlite3.DatabaseError):
            f._conn.execute("UPDATE records SET author='x'")
        f._conn.execute("DROP TRIGGER records_no_update")
        f._conn.execute("UPDATE records SET author='mallory' WHERE version=1")
        assert any("altered" in p for p in f.verify())


def test_rows_cannot_be_swapped(tmp_path):
    with make(tmp_path) as f:
        f.save("return", "2023/1065", {"a": 1}, author="p")
        f.save("return", "2022/1065", {"a": 2}, author="p")
        f._conn.execute("DROP TRIGGER records_no_update")
        blob = f._conn.execute("SELECT payload FROM records WHERE key='2022/1065'").fetchone()[0]
        f._conn.execute("UPDATE records SET payload=? WHERE key='2023/1065'", (blob,))
        with pytest.raises(StoreError):
            f.load("return", "2023/1065")


def test_backup_external_and_verified(tmp_path):
    with make(tmp_path) as f:
        f.save("return", "2023/1065", PAYLOAD, author="prep")
        with pytest.raises(StoreError):
            f.backup(tmp_path)
        dest = f.backup(tmp_path / "backups")
    assert dest.suffix == ".taxora" and dest.name.startswith("SAMPLE01-")
    with TaxoraFile.open(dest, key_provider=KEY) as b:
        assert b.load("return", "2023/1065") == PAYLOAD
    assert not list((tmp_path / "backups").glob("*.partial"))


def test_create_is_atomic_and_no_overwrite(tmp_path):
    make(tmp_path).close()
    with pytest.raises(StoreError):
        make(tmp_path)
    with pytest.raises(StoreError):
        TaxoraFile.create(tmp_path / "bad.db", client_id=new_client_id(), client_code="x",
                          entity_type="individual", key_provider=KEY)
    assert not list(tmp_path.glob("*.creating"))
    assert sorted(os.listdir(tmp_path)) == ["SAMPLE.taxora"]  # single file when closed


def test_invalid_keys(tmp_path):
    with make(tmp_path) as f:
        for kind, key in [("Return", "2023/1065"), ("return", "../x"), ("return", "")]:
            with pytest.raises(StoreError):
                f.save(kind, key, {}, author="p")
        with pytest.raises(CodecError):
            f.save("return", "k", {"$money": 1}, author="p")


def test_blobs_encrypted_dedup_and_verified(tmp_path):
    with make(tmp_path) as f:
        digest, created = f.put_blob(b"SYNTHETIC-DOC-BYTES")
        assert created and f.put_blob(b"SYNTHETIC-DOC-BYTES") == (digest, False)
        assert f.get_blob(digest) == b"SYNTHETIC-DOC-BYTES"
        with pytest.raises(KeyError):
            f.get_blob("0" * 64)
    assert b"SYNTHETIC-DOC-BYTES" not in (tmp_path / "SAMPLE.taxora").read_bytes()
