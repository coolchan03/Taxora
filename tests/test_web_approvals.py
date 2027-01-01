"""Document reading and approvals in the web and Android app, on an encrypted client."""
import base64
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "web" / "api"))
sys.path.insert(0, str(Path(__file__).parent))

import web_approvals  # noqa: E402
import web_clients  # noqa: E402
from taxora_web import METHODS  # noqa: E402
from taxora.document_intake import text_source  # noqa: E402
from test_document_intake import FIX, make_blank_scan_pdf, make_pdf  # noqa: E402

PASSWORD = "correct horse battery"


@pytest.fixture
def client(tmp_path, monkeypatch):
    for name, sub in (("ROOT", "clients"), ("INBOX", "inbox"), ("OUTBOX", "outbox"), ("FORMS", "forms")):
        monkeypatch.setattr(web_clients, name, tmp_path / sub)
        (tmp_path / sub).mkdir()
    monkeypatch.setattr(web_clients, "_ws", None)
    monkeypatch.setattr(text_source, "pdfium", None)      # the browser has no PDF renderer
    web_clients.create_client("1001", "SYN", "Synthetic Client", "1040", PASSWORD, False)
    yield tmp_path
    web_clients.ws().close()


def upload(tmp_path, text="w2_clean.txt"):
    return str(make_pdf(tmp_path / "doc.pdf", [(FIX / text).read_text()]))


def test_the_page_can_reach_every_call():
    assert {"approvals_list", "approvals_import", "approvals_approve", "approvals_remove"} <= set(METHODS)


def test_read_approve_apply_and_withdraw(client):
    staged = web_approvals.approvals_import(upload(client), "900-00-0001")
    assert staged["message"].endswith("waiting for approval.")
    rows = web_approvals.approvals_list()["entries"]
    wages = next(r for r in rows if r["line"] == "1040:1a")
    assert wages["status"] == "Draft" and wages["value"]
    done = web_approvals.approvals_approve([wages["id"]], "R. Reviewer", accept_flags=True)
    assert any(line.startswith("1040:1a = ") for line in done["written"])

    # Closing and reopening keeps the approval, so nothing is cleared behind the preparer's back.
    name = web_clients._summary()["file"]
    web_clients.ws().close()
    web_clients.open_client(name, PASSWORD)
    rows = web_approvals.approvals_list()["entries"]
    assert [r["status"] for r in rows if r["line"] == "1040:1a"] == ["Approved"]
    gone = web_approvals.approvals_remove([wages["id"]], "R. Reviewer")
    assert "1040:1a" in gone["cleared"]


def test_a_warning_needs_to_be_accepted_and_a_name_is_required(client):
    web_approvals.approvals_import(upload(client, "w2_wrong_year_other_taxpayer.txt"), "900-00-0001")
    flagged = next(r for r in web_approvals.approvals_list()["entries"] if r["flags"])
    with pytest.raises(ValueError, match="warning"):
        web_approvals.approvals_approve([flagged["id"]], "R", accept_flags=False)
    with pytest.raises(ValueError, match="name"):
        web_approvals.approvals_approve([flagged["id"]], " ", accept_flags=True)


def test_a_scan_without_text_says_why(client):
    got = web_approvals.approvals_import(str(make_blank_scan_pdf(client / "scan.pdf")), "")
    assert "no text layer" in " ".join(got["problems"])
    assert web_approvals.approvals_list()["entries"] == []


def test_the_hoa_qualification_tests_run_in_the_browser():
    import web_parity
    got = web_parity.hoa_qualify("1000", "600", "1000", "900")
    assert got["qualifies"] and got["gross_income_ratio"] == "0.6000"
    assert not web_parity.hoa_qualify("1000", "599.99", "1000", "900")["qualifies"]
    with pytest.raises(ValueError, match="cannot exceed"):
        web_parity.hoa_qualify("1000", "1001", "1000", "900")


def test_a_key_file_backup_from_the_desktop_restores(client):
    from taxora import backup
    key = bytes(range(32))
    plain = client / "plain.taxora"
    from taxora.storage import ClientStore
    ClientStore.create(plain, client_number="2002", client_code="KEY", display_name="Key Client",
                       entity_type="1040", synthetic=True).close()
    (client / "inbox" / "import.taxora").write_bytes(b"")
    backup.create_backup(plain, client / "inbox" / "import.taxora", key)
    (client / "inbox" / "old.key").write_bytes(key)
    with pytest.raises(ValueError, match="key file"):
        web_clients.import_client(str(client / "inbox" / "import.taxora"), PASSWORD)
    backup.create_backup(plain, client / "inbox" / "import.taxora", key)
    name = web_clients.import_client(str(client / "inbox" / "import.taxora"), PASSWORD, str(client / "inbox" / "old.key"))
    assert web_clients.open_client(name, PASSWORD)["number"] == "2002"
