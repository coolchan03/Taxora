"""Local vision-model adapter: loopback only, off by default, drafts only. Synthetic data, fake local server."""
import json
import tempfile
import threading
import unittest
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

from PIL import Image, ImageDraw

from taxora import draft_entries as de
from taxora.document_intake import ReturnContext, run_intake
from taxora.document_intake.vision import (
    VISION_FLAG, VisionClient, VisionConfigError, client_from_settings,
)

CTX = ReturnContext(tax_year=2025, taxpayer_tins=frozenset({"900000001"}))


def reading(**changes):
    base = {"form": "W-2", "tax_year": 2025, "recipient_tin": "900-00-0001", "payer_tin": "98-7654321",
            "fields": [field("1", "52310.45", "Box 1 Wages 52,310.45"),
                       field("2", "6120.00", "Box 2 Federal income tax withheld 6,120.00")]}
    return {**base, **changes}


def field(box, value, source, confidence=0.97):
    return {"box": box, "value": value, "source_text": source, "confidence": confidence}


@contextmanager
def fake_server(*contents, status=200, headers=()):
    """Serve one chat reply per request (the last one repeats); record the requests."""
    seen = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            seen.append((self.path, json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
            content = contents[min(len(seen), len(contents)) - 1]
            if not isinstance(content, str):
                content = json.dumps(content)
            body = json.dumps({"choices": [{"message": {"content": content}}]}).encode()
            self.send_response(status)
            for name, value in headers:
                self.send_header(name, value)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{server.server_port}/v1", seen
    finally:
        server.shutdown()
        server.server_close()


def scan(folder, name="scan.pdf", pages=1):
    images = []
    for n in range(pages):
        image = Image.new("RGB", (850, 1100), "white")
        ImageDraw.Draw(image).text((60, 60), f"synthetic scan page {n + 1}", fill="black")
        images.append(image)
    path = Path(folder) / name
    images[0].save(path, save_all=pages > 1, append_images=images[1:])
    return path


def run(*contents, name="scan.pdf", pages=1, **server):
    with tempfile.TemporaryDirectory() as tmp, fake_server(*contents, **server) as (url, seen):
        report = run_intake(scan(tmp, name, pages), ctx=CTX, backends=(), vision=VisionClient(url, "test-model"))
    return report, seen


class LoopbackTests(unittest.TestCase):
    def test_only_http_127_0_0_1_with_a_port_is_accepted(self):
        for url in ("http://localhost:11434/v1", "http://192.168.1.5:11434/v1", "http://example.com:80/v1",
                    "https://127.0.0.1:11434/v1", "http://127.0.0.1.example.com:80/v1", "http://127.0.0.1/v1",
                    "http://user@127.0.0.1:80/v1", "http://127.0.0.1:80@example.com:80/v1",
                    "http://[::1]:80/v1", "http://127.1:80/v1", "http://127.0.0.1:99999/v1",
                    "http://127.0.0.1:80/v1?x=1", "127.0.0.1:80", ""):
            with self.subTest(url=url), self.assertRaises(VisionConfigError):
                VisionClient(url, "m")
        self.assertEqual(VisionClient("http://127.0.0.1:11434/v1/", "m").path, "/v1/chat/completions")

    def test_off_by_default_and_needs_a_model(self):
        with mock.patch.dict("os.environ", {}, clear=True):
            self.assertIsNone(client_from_settings())
            with self.assertRaises(VisionConfigError):
                client_from_settings("http://127.0.0.1:1/v1")

    def test_environment_cannot_point_off_the_computer(self):
        env = {"TAXORA_VISION_URL": "http://10.0.0.1:80/v1", "TAXORA_VISION_MODEL": "m"}
        with mock.patch.dict("os.environ", env, clear=True), self.assertRaises(VisionConfigError):
            client_from_settings()

    def test_proxy_settings_are_ignored_and_redirects_are_not_followed(self):
        with mock.patch.dict("os.environ", {"http_proxy": "http://10.0.0.1:9", "HTTP_PROXY": "http://10.0.0.1:9"}):
            report, seen = run(reading())
        self.assertEqual(len(seen), 1)
        self.assertEqual(len(report.proposals), 2)
        report, seen = run(reading(), status=302, headers=[("Location", "http://example.com/")])
        self.assertEqual((len(seen), report.proposals), (1, []))


class ReadingTests(unittest.TestCase):
    def test_values_carry_page_source_confidence_and_warning(self):
        report, seen = run(reading())
        self.assertEqual([(p.box, p.value, p.page, p.confidence) for p in report.proposals],
                         [("1", "52310.45", 1, "vision 0.97"), ("2", "6120.00", 1, "vision 0.97")])
        for p in report.proposals:
            self.assertEqual(p.status, "needs_review")
            self.assertEqual(p.flags, (VISION_FLAG,))
            self.assertTrue(p.source_line.startswith("vision model test-model: Box "))
        self.assertFalse(report.written)
        path, body = seen[0]
        self.assertEqual(path, "/v1/chat/completions")
        self.assertTrue(body["messages"][0]["content"][1]["image_url"]["url"].startswith("data:image/png;base64,"))

    def test_image_file_and_page_numbers(self):
        report, seen = run(reading(), name="scan.png")
        self.assertEqual(len(report.proposals), 2)
        second = reading(fields=[field("1", "10.00", "Box 1 10.00")])
        report, seen = run(reading(), second, name="scan.tif", pages=2)
        self.assertEqual(len(seen), 2)
        self.assertEqual([(p.page, p.box) for p in report.proposals], [(1, "1"), (1, "2"), (2, "1")])

    def test_drafts_only_and_approval_needs_the_warning_accepted(self):
        report, _ = run(reading())
        with tempfile.TemporaryDirectory() as tmp:
            store = de.DraftStore(tmp, "r1")
            de.stage_report(store, report)
            self.assertEqual(store.finalized(), [])
            self.assertTrue(all(d.status == "draft" and VISION_FLAG in d.flags for d in store.drafts()))

    def test_unusable_values_are_not_proposed(self):
        bad = {
            "low confidence": field("1", "52310.45", "52,310.45", 0.5),
            "no confidence": field("1", "52310.45", "52,310.45", None),
            "percent confidence": field("1", "52310.45", "52,310.45", 97),
            "number not text": field("1", 52310.45, "52,310.45"),
            "no decimals": field("1", "52310", "52,310"),
            "not in source": field("1", "52310.45", "52,810.45"),
            "part of a longer number": field("1", "310.45", "52,310.45"),
            "two amounts": field("1", "52310.45", "52,310.45 6,120.00"),
        }
        for name, row in bad.items():
            with self.subTest(name):
                report, _ = run(reading(fields=[row]))
                self.assertEqual(report.proposals, [])

    def test_conflicting_values_for_one_box(self):
        report, _ = run(reading(fields=[field("1", "1.00", "1.00"), field("1", "2.00", "2.00")]))
        self.assertEqual(report.proposals, [])
        self.assertIn("field_ambiguous", {i.code for i in report.issues})

    def test_identity_and_year_are_flagged(self):
        report, _ = run(reading(tax_year=2024, recipient_tin="900-00-0009"))
        for p in report.proposals:
            self.assertTrue({"tax_year_mismatch", "identity_mismatch", VISION_FLAG} <= set(p.flags))
        report, _ = run(reading(tax_year="2025", recipient_tin="XXX-XX-0001"))
        self.assertTrue({"tax_year_missing", "recipient_id_missing"} <= set(report.proposals[0].flags))

    def test_bad_replies_refuse_the_page_without_repeating_them(self):
        for reply, kwargs in (("secret-marker not json", {}), ({"form": "W-2"}, {}), ([1], {}),
                              (reading(fields=[{"box": "1"}]), {}), (reading(), {"status": 500})):
            with self.subTest(reply=reply):
                report, _ = run(reply, **kwargs)
                self.assertEqual(report.proposals, [])
                self.assertEqual(report.page_status[0]["source"], "refused")
                self.assertIn("vision_failed", {i.code for i in report.issues})
                self.assertNotIn("secret-marker", json.dumps(report.to_dict()))

    def test_unsupported_form(self):
        report, _ = run(reading(form="1098"))
        self.assertEqual(report.proposals, [])
        self.assertIn("form_not_recognized", {i.code for i in report.issues})

    def test_no_server_refuses(self):
        with fake_server(reading()) as (url, _):
            pass
        with tempfile.TemporaryDirectory() as tmp:
            report = run_intake(scan(tmp), ctx=CTX, backends=(), vision=VisionClient(url, "m", timeout=2))
        self.assertEqual(report.page_status[0]["source"], "refused")

    def test_text_layer_pages_are_never_sent(self):
        import pymupdf
        with tempfile.TemporaryDirectory() as tmp, fake_server(reading()) as (url, seen):
            path = Path(tmp) / "text.pdf"
            doc = pymupdf.open()
            doc.new_page().insert_text((50, 72), "Form W-2")
            doc.save(str(path))
            doc.close()
            run_intake(path, ctx=CTX, backends=(), vision=VisionClient(url, "m"))
        self.assertEqual(seen, [])

    def test_command_line_stages_drafts_and_refuses_another_host(self):
        import contextlib, io
        from taxora import approvals
        from taxora.workspace import Workspace
        with tempfile.TemporaryDirectory() as tmp, fake_server(reading()) as (url, seen):
            folder = Path(tmp) / "clients"
            folder.mkdir()
            ws = Workspace(folder, template_dir=folder / "Form Library")
            ws.create_client(number="1001", code="SYN", name="Synthetic Client", entity="1040")
            args = ["--workspace", str(folder), "--client", "1001", "import", str(scan(tmp)), "--vision-model", "m"]
            out = io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
                self.assertNotEqual(approvals.main(args + ["--vision-url", "http://10.0.0.1:80/v1"]), 0)
                self.assertEqual(seen, [])
                self.assertEqual(approvals.main(args + ["--vision-url", url]), 0)
        self.assertIn("2 draft(s) staged; nothing is on the return until approved.", out.getvalue())
        self.assertIn(VISION_FLAG, out.getvalue())


if __name__ == "__main__":
    unittest.main()
