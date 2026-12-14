import pytest

from taxora.deliverables import DeliverableError, ItemKind, PackageItem, assemble

ITEMS = [
    PackageItem("st-tx", ItemKind.FORM, "TX report", "US-TX", "05-158", sequence=1),
    PackageItem("f1065", ItemKind.FORM, "Form 1065", "US", "1065", sequence=None),
    PackageItem("sch-b1", ItemKind.FORM, "Schedule B-1", "US", "1065-B-1", sequence=5),
    PackageItem("stmt1", ItemKind.STATEMENT, "Other deductions statement", "US", "1065", attaches_to="f1065", sequence=1),
    PackageItem("elect", ItemKind.ELECTION, "Synthetic election", "US", "1065", attaches_to="f1065", sequence=2),
    PackageItem("k1-a", ItemKind.K1, "K-1 Owner A", "US", "1065-K-1", owner_id="A", sequence=3),
    PackageItem("k1-b", ItemKind.K1, "K-1 Owner B", "US", "1065-K-1", owner_id="B", sequence=3),
    PackageItem("ws", ItemKind.WORKSHEET, "Depreciation worksheet", "US", "1065", client_visible=False),
    PackageItem("diag", ItemKind.DIAGNOSTICS, "Diagnostics", "US"),
    PackageItem("note", ItemKind.NOTE, "Review note", "US"),
    PackageItem("letter", ItemKind.LETTER, "Transmittal letter", "US"),
    PackageItem("inv", ItemKind.INVOICE, "Invoice", "US"),
]


def ids(manifest):
    return [m["item_id"] for m in manifest]


def test_filing_package_contents_and_order():
    m, r = assemble(ITEMS, "filing")
    assert r.diagnostics == []
    assert ids(m) == ["f1065", "stmt1", "elect", "k1-a", "k1-b", "sch-b1", "st-tx"]


def test_client_and_preparer_packages():
    m, _ = assemble(ITEMS, "client")
    assert "ws" not in ids(m) and "diag" not in ids(m) and "note" not in ids(m)
    assert {"letter", "inv", "f1065"} <= set(ids(m))
    m, _ = assemble(ITEMS, "preparer")
    assert len(m) == len(ITEMS)


def test_recipient_gets_only_their_k1():
    m, r = assemble(ITEMS, "recipient", owner_id="B")
    assert ids(m) == ["k1-b"] and r.diagnostics == []
    _, r = assemble(ITEMS, "recipient", owner_id="Z")
    assert r.blockers()[0].code == "PKG_NO_K1"
    with pytest.raises(DeliverableError):
        assemble(ITEMS, "recipient")


def test_orphans_and_validation():
    items = [PackageItem("stmt", ItemKind.STATEMENT, "s", "US", attaches_to="missing")]
    _, r = assemble(items, "filing")
    assert {d.code for d in r.blockers()} == {"PKG_ORPHAN", "PKG_EMPTY"}
    items = [PackageItem("ws", ItemKind.WORKSHEET, "w", "US"), PackageItem("st", ItemKind.STATEMENT, "s", "US", attaches_to="ws")]
    _, r = assemble(items, "preparer")
    assert r.blockers()[0].code == "PKG_BAD_PARENT"
    with pytest.raises(DeliverableError):
        PackageItem("s", ItemKind.STATEMENT, "s", "US")
    with pytest.raises(DeliverableError):
        PackageItem("k", ItemKind.K1, "k", "US")
    with pytest.raises(DeliverableError):
        assemble([ITEMS[0], ITEMS[0]], "filing")


def test_manifest_hashes():
    m, _ = assemble([PackageItem("f", ItemKind.FORM, "f", "US", content=b"synthetic")], "filing")
    import hashlib

    assert m[0]["sha256"] == hashlib.sha256(b"synthetic").hexdigest()
