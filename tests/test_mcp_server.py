"""MCP server: the assistant can read and draft, never approve; refusals and access controls. All data is synthetic."""
import http.client
import io
import json
import os
import tempfile
import threading
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from taxora import approvals, approved_inputs as ai, draft_entries as de
from taxora.mcp_server.__main__ import load_token, serve_stdio, unlock
from taxora.mcp_server.http import make_server
from taxora.mcp_server.protocol import LOG, Protocol, tool_list
from taxora.mcp_server.redact import redact_text
from taxora.mcp_server.tools import Tools
from taxora.workspace import Workspace

TOKEN = "t" * 43
SSN, EIN, PASSWORD = "900-00-0001", "98-7654321", "synthetic-password-1"


class Case(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.ws = Workspace(self.folder, template_dir=self.folder / "Form Library")
        self.addCleanup(self.ws.close)
        self.path = self.ws.create_client(number="1001", code="SYN", name="Synthetic Client", entity="1040")
        self.ws.open_client(self.path)
        self.tools = Tools(self.folder)
        self.protocol = Protocol(self.tools)

    def rpc(self, method, params=None, protocol=None):
        message = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}}
        return (protocol or self.protocol).handle_text(json.dumps(message))

    def call(self, name, protocol=None, **arguments):
        result = self.rpc("tools/call", {"name": name, "arguments": arguments}, protocol)["result"]
        text = result["content"][0]["text"]
        return (True, text) if result["isError"] else (False, json.loads(text))

    def ok(self, name, **arguments):
        failed, data = self.call(name, **arguments)
        self.assertFalse(failed, data)
        return data

    def refused(self, name, **arguments):
        failed, text = self.call(name, **arguments)
        self.assertTrue(failed, text)
        return text

    def propose(self, line="1040:1a", amount="100.00", reason="W-2 shows this", number="1001"):
        return self.ok("propose_line_values", client_number=number,
                       items=[{"line": line, "amount": amount, "reason": reason}])

    def set_saved(self, form, name, text):
        self.ws.set_value(form, name, text)
        self.ws.save()

    def saved(self, line):
        self.ws._load_year(2025)
        form, name = ai.field_for(line)
        return self.ws.values(form).get(name)


class Protocols(Case):
    def test_initialize_list_and_unknowns(self):
        result = self.rpc("initialize", {"protocolVersion": "2025-03-26"})["result"]
        self.assertEqual(result["protocolVersion"], "2025-03-26")
        self.assertEqual(result["capabilities"], {"tools": {}})
        self.assertEqual(self.rpc("initialize", {"protocolVersion": "1999-01-01"})["result"]["protocolVersion"], "2025-06-18")
        tools = self.rpc("tools/list")["result"]["tools"]
        self.assertEqual([t["name"] for t in tools], ["list_clients", "get_return", "list_drafts", "propose_line_values",
                                                      "propose_categorizations", "search_official_sources"])
        self.assertEqual(self.rpc("resources/list")["error"]["code"], -32601)
        self.assertIsNone(self.protocol.handle_text('{"jsonrpc":"2.0","method":"notifications/initialized"}'))
        self.assertEqual(self.protocol.handle_text("[]")["error"]["code"], -32600)
        self.assertEqual(self.protocol.handle_text("{")["error"]["code"], -32700)

    def test_no_tool_approves_applies_deletes_or_exports(self):
        for tool in tool_list():
            self.assertNotRegex(tool["name"], "approv|finaliz|apply|delete|remove|reject|revoke|export|print|save|password")
            writes = tool["name"].startswith("propose_")
            self.assertEqual(tool["annotations"]["readOnlyHint"], not writes, tool["name"])
        for name in ("approve", "apply", "finalize", "_stage", "__class__"):
            self.assertEqual(self.rpc("tools/call", {"name": name, "arguments": {}})["error"]["code"], -32602)
        bad = self.rpc("tools/call", {"name": "list_drafts", "arguments": {"client_number": "1001", "reviewer": "x"}})
        self.assertEqual(bad["error"]["code"], -32602)

    def test_stdio(self):
        lines = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
                 {"jsonrpc": "2.0", "method": "notifications/initialized"},
                 {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "list_clients"}}]
        out = io.BytesIO()
        serve_stdio(self.protocol, io.BytesIO("".join(json.dumps(m) + "\n" for m in lines).encode()), out)
        replies = [json.loads(line) for line in out.getvalue().splitlines()]
        self.assertEqual([r["id"] for r in replies], [1, 2])
        self.assertIn("Synthetic Client", replies[1]["result"]["content"][0]["text"])


class Drafting(Case):
    def test_proposal_is_a_draft_until_a_person_accepts_it(self):
        before = Path(self.path).read_bytes()
        data = self.propose()
        self.assertEqual(Path(self.path).read_bytes(), before)
        self.assertIsNone(self.saved("1040:1a"))
        entry_id = data["staged"][0]["entry_id"]
        with self.assertRaisesRegex(ai.ApplyError, "from_assistant"):
            approvals.approve(self.ws, [entry_id], reviewer="Pat Reviewer")
        self.assertIsNone(self.saved("1040:1a"))
        out = io.StringIO()
        with redirect_stdout(out):
            approvals.main(["--workspace", str(self.folder), "--client", "1001", "list"])
        self.assertIn("AI assistant proposal. Reason: W-2 shows this", out.getvalue())
        self.assertIn("from_assistant", out.getvalue())
        approvals.approve(self.ws, [entry_id], reviewer="Pat Reviewer", accept_flags=True)
        self.assertEqual(self.saved("1040:1a"), "100.00")

    def test_correction_shows_current_value_and_needs_overwrite(self):
        self.set_saved(*ai.field_for("1040:1a"), "90.00")
        data = self.propose()
        self.assertIn("correction (return holds 90.00 now)", data["staged"][0]["note"])
        entry_id = data["staged"][0]["entry_id"]
        with self.assertRaisesRegex(ai.ApplyError, "holds 90.00"):
            approvals.approve(self.ws, [entry_id], reviewer="Pat", accept_flags=True)
        self.assertEqual(self.saved("1040:1a"), "90.00")
        ai.apply(self.ws, overwrite=True)
        self.assertEqual(self.saved("1040:1a"), "100.00")

    def test_new_proposal_replaces_and_assistant_is_never_summed(self):
        self.propose()
        second = self.propose(amount="120.00")
        self.assertEqual(second["replaced_earlier_assistant_drafts"], 1)
        store = ai.store_for(self.ws)
        self.assertEqual([d.value for d in store.drafts()], ["120.00"])
        approvals.approve(self.ws, [second["staged"][0]["entry_id"]], reviewer="Pat", accept_flags=True)
        third = self.propose(amount="130.00")["staged"][0]["entry_id"]
        with self.assertRaisesRegex(de.DraftError, "cannot be added"):
            approvals.approve(self.ws, [third], reviewer="Pat", accept_flags=True, allow_possible_duplicates=True)
        self.assertEqual(self.saved("1040:1a"), "120.00")
        statuses = {e["value"]: e["status"] for e in self.ok("list_drafts", client_number="1001")["entries"]}
        self.assertEqual(statuses, {"120.00": "approved", "130.00": "draft"})

    def test_categorizations_total_by_line(self):
        items = [{"item": "Office Depot", "amount": "10.00", "line": "1040sc:18", "reason": "supplies"},
                 {"item": "Postage", "amount": "5.50", "line": "1040sc:18", "reason": "mail"}]
        data = self.ok("propose_categorizations", client_number="1001", items=items)
        self.assertEqual([(s["line"], s["value"]) for s in data["staged"]], [("1040sc:18", "15.50")])
        self.assertIn("Postage 5.50: mail", data["staged"][0]["note"])
        items[0]["line"] = "1040:1a"
        self.refused("propose_categorizations", client_number="1001", items=items)

    def test_refused_proposals_write_nothing(self):
        for line, amount, reason in (("1040:9", "1", "r"), ("1040sc:24b", "1", "r"), ("1040:1a", "-1", "r"),
                                     ("1040:1a", "1.005", "r"), ("1040:1a", "NaN", "r"), ("1040:1a", 1.5, "r"),
                                     ("1040:1a", "1", " "), ("1040:1a", "1", "x" * 301)):
            self.refused("propose_line_values", client_number="1001",
                         items=[{"line": line, "amount": amount, "reason": reason}])
        self.refused("propose_line_values", client_number="1001", items=[])
        self.refused("propose_line_values", client_number="9999", items=[{"line": "1040:1a", "amount": "1", "reason": "r"}])
        self.ws.create_client(number="2002", code="SYN", name="Synthetic Partners", entity="1065")
        self.assertIn("1065", self.refused("propose_line_values", client_number="2002",
                                           items=[{"line": "1040:1a", "amount": "1", "reason": "r"}]))
        self.assertFalse((self.folder / de.DRAFT_DIR_NAME).exists())

    def test_held_lock_refuses_and_stale_lock_is_cleared(self):
        self.propose()
        store = ai.store_for(self.ws)
        lock = store.directory / f"{store.return_id}.lock"
        lock.write_text("")
        old, de.LOCK_WAIT_SECONDS = de.LOCK_WAIT_SECONDS, 0.05
        self.addCleanup(setattr, de, "LOCK_WAIT_SECONDS", old)
        self.assertIn("in use", self.refused("propose_line_values", client_number="1001",
                                             items=[{"line": "1040:1a", "amount": "1", "reason": "r"}]))
        os.utime(lock, (1, 1))
        self.propose(amount="7")
        self.assertFalse(lock.exists())


class Privacy(Case):
    def test_redaction(self):
        for text in (SSN, "900000001", "900 00 0001", EIN, f"SSN {SSN}."):
            self.assertNotRegex(redact_text(text), r"\d{4}")
        for text in ("100000000.00", "1,234,567,890", "a123456789b"):
            self.assertEqual(redact_text(text), text)

    def test_private_boxes_and_identifiers_never_leave(self):
        self.set_saved("1040", "1040:p1:w16", SSN)
        self.set_saved("1040", "1040:p2:w4", "5550001112223")
        self.set_saved("1040", "1040:p1:1a", "500.00")
        self.set_saved("1040", "1040:p1:2b", EIN)  # typed into an amount box by mistake
        data = self.ok("get_return", client_number="1001")
        text = json.dumps(data)
        for secret in (SSN, EIN, "5550001112223"):
            self.assertNotIn(secret, text)
        self.assertEqual(data["withheld_private_boxes"], 2)
        self.assertIn("500.00", text)
        self.assertTrue(data["diagnostics"])
        note = self.propose(line="1040:25a", reason=f"payer {EIN}, employee {SSN}")["staged"][0]["note"]
        self.assertNotIn(SSN, note)
        self.assertNotIn(EIN, (self.folder / de.DRAFT_DIR_NAME).glob("*.json").__next__().read_text())

    def test_document_text_is_not_returned(self):
        store = ai.store_for(self.ws)
        store._save({**store._empty(), "drafts": [de.DraftEntry(
            "d:1:W-2:1", "1040:1a", "1.00", "a" * 64, 1, "Employee Jane Synthetic", "high", (), "W-2", "1").to_dict()]})
        self.assertNotIn("Jane", json.dumps(self.ok("list_drafts", client_number="1001")))

    def test_log_has_no_values(self):
        with self.assertLogs(LOG, "INFO") as logs:
            self.propose(amount="4321.99", reason="secretreason")
            self.refused("propose_line_values", client_number="1001",
                         items=[{"line": "1040:1a", "amount": "-8765", "reason": "secretreason"}])
        text = "\n".join(logs.output)
        self.assertIn("tool=propose_line_values", text)
        for value in ("4321", "8765", "secretreason"):
            self.assertNotIn(value, text)

    def test_encrypted_client_stays_locked_unless_the_person_unlocks(self):
        self.ws.close()
        self.ws.encrypt_client(self.path, PASSWORD)
        listed = self.ok("list_clients")
        self.assertEqual((listed["clients"], listed["locked_encrypted_files"]), ([], 1))
        self.assertIn("locked", self.refused("get_return", client_number="1001"))
        self.assertEqual(unlock(self.folder, prompt=lambda _p: "wrong", out=io.StringIO()), {})
        self.assertEqual(unlock(self.folder, prompt=lambda _p: ""), {})
        passwords = unlock(self.folder, prompt=lambda _p: PASSWORD)
        protocol = Protocol(Tools(self.folder, passwords=passwords))
        before = Path(self.path).read_bytes()
        outputs = [self.call("list_clients", protocol), self.call("get_return", protocol, client_number="1001")]
        self.assertFalse(any(failed for failed, _ in outputs), outputs)
        self.assertNotIn(PASSWORD, json.dumps(outputs))
        self.assertEqual(Path(self.path).read_bytes(), before)

    def test_search_with_no_corpus_is_a_no_hit(self):
        protocol = Protocol(Tools(self.folder, references_dir=self.folder / "none", data_dir=self.folder / "none"))
        failed, data = self.call("search_official_sources", protocol, question="standard deduction")
        self.assertEqual((failed, data["status"], data["indexed_passages"]), (False, "no_hit", 0))


class Http(Case):
    def setUp(self):
        super().setUp()
        self.server = make_server(self.protocol, TOKEN, 0, ["app://atlas"])
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.port = self.server.server_address[1]

    def request(self, method="POST", path="/mcp", body=None, **headers):
        base = {"Host": f"127.0.0.1:{self.port}", "Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"}
        base.update({k.replace("_", "-"): v for k, v in headers.items()})
        if body is None:
            body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        try:
            connection.putrequest(method, path, skip_host=True)
            for name, value in base.items():
                if value is not None:
                    connection.putheader(name, value)
            data = body.encode() if method == "POST" else b""
            connection.putheader("Content-Length", str(len(data)))
            connection.endheaders(data)
            response = connection.getresponse()
            return response.status, dict(response.getheaders()), response.read()
        finally:
            connection.close()

    def test_loopback_and_accepted_requests(self):
        self.assertEqual(self.server.server_address[0], "127.0.0.1")
        status, _h, body = self.request()
        self.assertEqual(status, 200)
        self.assertEqual(len(json.loads(body)["result"]["tools"]), 6)
        self.assertEqual(self.request(Host=f"localhost:{self.port}")[0], 200)
        status, headers, _b = self.request(Origin="app://atlas")
        self.assertEqual((status, headers["Access-Control-Allow-Origin"]), (200, "app://atlas"))
        self.assertEqual(self.request("OPTIONS", Origin="app://atlas", Authorization=None)[0], 204)
        note = json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"})
        self.assertEqual(self.request(body=note)[0], 202)

    def test_refusals(self):
        for expected, kwargs in (
                (401, {"Authorization": None}), (401, {"Authorization": "Bearer " + "x" * 43}),
                (401, {"Authorization": TOKEN}), (403, {"Host": "evil.example"}),
                (403, {"Host": f"evil.example:{self.port}"}), (403, {"Host": None}),
                (403, {"Origin": "http://evil.example"}), (403, {"Origin": "null"}),
                (403, {"Origin": f"http://127.0.0.1:{self.port}"}), (415, {"Content_Type": "text/plain"}),
                (400, {"MCP_Protocol_Version": "1999-01-01"}), (404, {"path": "/other"}),
                (405, {"method": "GET"}), (405, {"method": "DELETE"}), (413, {"body": "x" * (256 * 1024 + 1)})):
            with self.subTest(expected=expected, kwargs={k: str(v)[:40] for k, v in kwargs.items()}):
                try:
                    status, headers, _b = self.request(**kwargs)
                except (BrokenPipeError, ConnectionResetError):
                    self.assertEqual(expected, 413)  # refused before the body was read
                    continue
                self.assertEqual(status, expected)
                self.assertNotIn("Access-Control-Allow-Origin", headers)
        self.assertEqual(self.request("OPTIONS", Origin="http://evil.example")[0], 403)

    def test_tokens_and_origins(self):
        for token, origins in (("", ()), ("short", ()), (TOKEN, ["*"]), (TOKEN, ["null"])):
            with self.assertRaises(ValueError):
                make_server(self.protocol, token, 0, origins)
        self.assertNotEqual(load_token(), load_token())
        path = self.folder / "token"
        self.assertEqual(load_token(path), load_token(path))
        if os.name == "posix":
            os.chmod(path, 0o644)
            with self.assertRaises(ValueError):
                load_token(path)


if __name__ == "__main__":
    unittest.main()
