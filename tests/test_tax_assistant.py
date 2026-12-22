"""Tax assistant tests on a synthetic corpus only (no real client data, no live model)."""

from __future__ import annotations

import hashlib
import json
import socket
import threading
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from taxora.tax_assistant.answer import NOT_IN_SOURCES, Assistant, validate_claims
from taxora.tax_assistant.api import LoopbackOnlyError, make_server, serve_in_thread
from taxora.tax_assistant.corpus import build_corpus
from taxora.tax_assistant.ollama_adapter import NonLocalHostError, OllamaAdapter
from taxora.tax_assistant.retrieval import Index

SYNTH_PAGES = [
    "Synthetic form cover page. Instructions for the test form.",
    "Rule S-1. The standard deduction for a single filer in the synthetic year is 1000 dollars. "
    "Taxpayers who are single use the single amount.",
    "Rule S-2. Dependent credit is 50 dollars per qualifying synthetic child.",
]


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


@pytest.fixture()
def corpus_dirs(tmp_path):
    refs = tmp_path / "references" / "federal" / "irs" / "2025"
    refs.mkdir(parents=True)
    body = "\f".join(SYNTH_PAGES).encode("utf-8")
    (refs / "synth-rules.txt").write_bytes(body)
    other = b"Unrelated text about gardening and flowers."
    (refs / "synth-other.txt").write_bytes(other)
    data = tmp_path / "data"
    data.mkdir()
    (data / "irs-synth-sha256.json").write_text(json.dumps({
        "archive": "federal/irs/2025",
        "files": [
            {"file": "synth-rules.txt", "bytes": len(body), "sha256": _sha(body)},
            {"file": "synth-other.txt", "bytes": len(other), "sha256": _sha(other)},
            {"file": "synth-mismatch.txt", "bytes": 3, "sha256": "0" * 64},
        ],
    }))
    (data / "state-synth-sha256.json").write_text(json.dumps({
        "note": "synthetic state manifest",
        "files": [
            {"file": "synth-gov.txt", "url": "https://tax.example.gov/x.pdf", "bytes": 1, "sha256": "1" * 64},
            {"file": "synth-blog.txt", "url": "https://blog.example.com/tax.pdf", "bytes": 1, "sha256": "2" * 64},
        ],
    }))
    (refs / "synth-blog.txt").write_bytes(b"secondary blog says 999 dollars")
    (refs / "synth-mismatch.txt").write_bytes(b"edited after pinning")
    return tmp_path / "references", data


@pytest.fixture()
def index(corpus_dirs):
    refs, data = corpus_dirs
    corpus = build_corpus(refs, data)
    return Index(corpus.chunks), corpus


class FakeAdapter:
    def __init__(self, reply="", available=True):
        self.reply = reply
        self._available = available
        self.calls = 0

    def available(self):
        return self._available

    def generate(self, prompt):
        self.calls += 1
        return self.reply


def test_corpus_indexes_only_verified_official_files(index):
    idx, corpus = index
    statuses = {r.file: r.status for r in corpus.report}
    assert statuses["synth-rules.txt"] == "indexed"
    assert statuses["synth-mismatch.txt"] == "hash_mismatch"
    assert statuses["synth-blog.txt"] == "secondary"
    assert statuses["synth-gov.txt"] == "missing"
    assert all(c.source_id.startswith("irs-synth-sha256/") for c in corpus.chunks)
    assert not any("blog" in c.source_id for c in corpus.chunks)


def test_retrieval_returns_right_source_and_page(index):
    idx, _ = index
    hits = idx.search("single filer standard deduction amount")
    assert hits, "expected a hit"
    top = hits[0].chunk
    assert top.source_id == "irs-synth-sha256/synth-rules.txt"
    assert top.page == 2
    assert "1000 dollars" in top.text


def test_no_hit_refuses_without_calling_model(index):
    idx, _ = index
    adapter = FakeAdapter(reply='{"claims":[{"text":"x","citations":["S1"]}]}')
    answer = Assistant(idx, adapter=adapter).answer("zebra quasar lattice")
    assert answer.status == "no_hit"
    assert answer.text == NOT_IN_SOURCES == "not in the indexed official sources"
    assert adapter.calls == 0


def test_uncited_and_unsupported_claims_are_dropped(index):
    idx, _ = index
    reply = json.dumps({"claims": [
        {"text": "The single standard deduction is 1000 dollars.", "citations": ["S1"]},
        {"text": "The single standard deduction is 1000 dollars.", "citations": []},
        {"text": "Dependent credit is 50 dollars.", "citations": ["S99"]},
        {"text": "Gardening flowers grow in spring soil wherever.", "citations": ["S1"]},
    ]})
    answer = Assistant(idx, adapter=FakeAdapter(reply)).answer("single filer standard deduction amount")
    assert answer.status == "answered"
    assert [c["text"] for c in answer.claims] == ["The single standard deduction is 1000 dollars."]
    reasons = [d["reason"] for d in answer.dropped_claims]
    assert "uncited claim" in reasons
    assert "citations do not match a retrieved passage" in reasons
    assert any("not supported" in r for r in reasons)


def test_non_json_model_output_is_dropped_to_passages(index):
    idx, _ = index
    answer = Assistant(idx, adapter=FakeAdapter("I think it is 1000")).answer("single filer standard deduction")
    assert answer.status == "no_validated_claims"
    assert answer.claims == []
    assert answer.citations and answer.citations[0].source_id.endswith("synth-rules.txt")


def test_validate_claims_handles_bad_structures(index):
    idx, _ = index
    chunks = {c.chunk_id: c for c in idx.chunks}
    by_label = {"S1": next(c for c in idx.chunks if c.page == 2)}
    kept, dropped = validate_claims('{"claims": "nope"}', by_label)
    assert kept == [] and dropped == []
    kept, dropped = validate_claims('{"claims": [42, {"text": "", "citations": ["S1"]}]}', by_label)
    assert kept == [] and len(dropped) == 2
    assert chunks


def test_ollama_default_off_makes_no_request(index, monkeypatch):
    idx, _ = index
    adapter = OllamaAdapter()  # enabled defaults to False

    def boom(*a, **k):
        raise AssertionError("network touched while disabled")

    monkeypatch.setattr(adapter, "_request", boom)
    assert adapter.available() is False
    answer = Assistant(idx, adapter=adapter).answer("single filer standard deduction")
    assert answer.status == "retrieval_only"
    assert "Local model unavailable" in answer.notice
    assert answer.citations[0].render().startswith("[S1] irs-synth-sha256/synth-rules.txt p.2")


def _closed_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def test_ollama_absent_falls_back_cleanly(index):
    idx, _ = index
    adapter = OllamaAdapter(base_url=f"http://127.0.0.1:{_closed_port()}", enabled=True, probe_timeout=0.5)
    assert adapter.available() is False
    answer = Assistant(idx, adapter=adapter).answer("single filer standard deduction")
    assert answer.status == "retrieval_only"
    assert answer.citations
    assert "Local model unavailable" in answer.notice


@pytest.mark.parametrize("url", [
    "http://example.com:11434",
    "https://localhost:11434",
    "http://10.0.0.5:11434",
    "http://localhost.evil.example:11434",
    "http://0.0.0.0:11434",
])
def test_adapter_refuses_non_localhost_hosts(url):
    with pytest.raises(NonLocalHostError):
        OllamaAdapter(base_url=url)


class _FakeOllama(BaseHTTPRequestHandler):
    redirect = False

    def do_GET(self):  # noqa: N802
        if self.redirect:
            self.send_response(302)
            self.send_header("Location", "http://example.com/api/tags")
            self.end_headers()
            return
        self._json({"models": []})

    def do_POST(self):  # noqa: N802
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length) or b"{}")
        assert body["stream"] is False and body["options"]["temperature"] == 0
        reply = json.dumps({"claims": [{"text": "The single standard deduction is 1000 dollars.",
                                        "citations": ["S1"]}]})
        self._json({"response": reply})

    def _json(self, obj):
        data = json.dumps(obj).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *a):
        return


def _local_server(handler):
    srv = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


def test_local_model_answer_is_validated_end_to_end(index):
    idx, _ = index
    srv, url = _local_server(_FakeOllama)
    try:
        adapter = OllamaAdapter(base_url=url, enabled=True, model="synthetic-test")
        answer = Assistant(idx, adapter=adapter).answer("single filer standard deduction amount")
    finally:
        srv.shutdown()
    assert answer.status == "answered"
    assert answer.claims[0]["citations"] == ["S1"]


def test_redirect_off_localhost_is_not_followed(index):
    idx, _ = index

    class Redirecting(_FakeOllama):
        redirect = True

    srv, url = _local_server(Redirecting)
    try:
        adapter = OllamaAdapter(base_url=url, enabled=True, probe_timeout=2)
        assert adapter.available() is False
    finally:
        srv.shutdown()


def test_read_only_api_get_ask_and_refuses_writes(index):
    idx, _ = index
    server = make_server(Assistant(idx), "127.0.0.1", 0)
    serve_in_thread(server)
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        with urllib.request.urlopen(base + "/ask?q=single+filer+standard+deduction", timeout=5) as r:
            body = json.loads(r.read())
        assert body["status"] == "retrieval_only" and body["citations"]
        req = urllib.request.Request(base + "/ask?q=x", data=b"{}", method="POST")
        with pytest.raises(urllib.error.HTTPError) as err:
            urllib.request.urlopen(req, timeout=5)
        assert err.value.code == 405
    finally:
        server.shutdown()
        server.server_close()


def test_api_refuses_non_loopback_bind(index):
    idx, _ = index
    with pytest.raises(LoopbackOnlyError):
        make_server(Assistant(idx), "0.0.0.0", 0)


def test_cli_runs_without_model(corpus_dirs, capsys):
    from taxora.tax_assistant.__main__ import main

    refs, data = corpus_dirs
    rc = main(["single filer standard deduction", "--references-dir", str(refs), "--data-dir", str(data)])
    out = capsys.readouterr().out
    assert rc == 0
    assert "synth-rules.txt p.2" in out
    assert "Local model unavailable" in out
    rc = main(["zebra quasar lattice", "--references-dir", str(refs), "--data-dir", str(data)])
    assert NOT_IN_SOURCES in capsys.readouterr().out
