import unittest,io,json
from contextlib import redirect_stdout,redirect_stderr
from unittest.mock import patch
from taxora.individual_workpapers import run,review_record,SCHEMA
from taxora.individual_payroll import digest,WorkpaperError
from taxora import __main__ as cli
from test_individual_deductions import req
from test_individual_settlement import fixture,pins

def envelope(name,records,trusted=None):
    return {"schema":SCHEMA,"tax_year":2025,"workpaper":name,"records":records,
            "trusted":trusted if trusted is not None else {k:digest(v) for k,v in records.items()}}
class DispatchTests(unittest.TestCase):
    def test_review_record(self):
        request=envelope("deductions",{"deductions":req()})
        result=review_record({"request":request,"source_digest":digest(request)})
        self.assertFalse(result["can_file"])
    def test_review_record_rejects_stale_digest(self):
        request=envelope("deductions",{"deductions":req()})
        with self.assertRaises(WorkpaperError):
            review_record({"request":request,"source_digest":"bad"})
    def test_deductions(self):
        out=run(envelope("deductions",{"deductions":req()}))
        self.assertEqual(out["return_line_candidates"]["1040.12e"],"15750.00")
        self.assertFalse(out["can_file"])
    def test_settlement(self):
        d=fixture()
        out=run(envelope("settlement",dict(zip(("current","inventory","payroll"),d)),pins(d)))
        self.assertFalse(out["can_file"])
        self.assertEqual(out["schema"],"taxora/1040-settlement-workpaper/1")
    def test_payroll(self):
        d=fixture();out=run(envelope("employment-tax",{"payroll":d[2]}))
        self.assertIn("schedule2.4",out["return_line_candidates"])
    def test_tamper(self):
        q=envelope("deductions",{"deductions":req()});q["records"]["deductions"]["agi"]="1000"
        with self.assertRaises(WorkpaperError):run(q)
    def test_extra_source(self):
        q=envelope("deductions",{"deductions":req()});q["trusted"]["extra"]="0"
        with self.assertRaises(WorkpaperError):run(q)
    def test_missing_source(self):
        q=envelope("settlement",{})
        with self.assertRaises(WorkpaperError):run(q)
    def test_wrong_year(self):
        q=envelope("deductions",{"deductions":req()});q["tax_year"]=2026
        with self.assertRaises(WorkpaperError):run(q)
    def test_unknown_target(self):
        with self.assertRaises(WorkpaperError):run(envelope("1040",{}))
    def test_invalid_envelope(self):
        with self.assertRaises(WorkpaperError):run({"schema":SCHEMA})
    def test_cli_deductions(self):
        out=io.StringIO()
        with patch.object(cli,"_json_file",return_value=envelope("deductions",{"deductions":req()})),redirect_stdout(out):
            rc=cli.main(["--individual-workpaper","fixture.json"])
        self.assertEqual(rc,0);self.assertEqual(json.loads(out.getvalue())["return_line_candidates"]["1040.12e"],"15750.00")
    def test_cli_settlement(self):
        d=fixture();q=envelope("settlement",dict(zip(("current","inventory","payroll"),d)),pins(d))
        with patch.object(cli,"_json_file",return_value=q),redirect_stdout(io.StringIO()):
            self.assertEqual(cli.main(["--individual-workpaper","fixture.json"]),0)
    def test_cli_reject_no_partial_output(self):
        out=io.StringIO();err=io.StringIO()
        with patch.object(cli,"_json_file",return_value={"bad":True}),redirect_stdout(out),redirect_stderr(err):
            rc=cli.main(["--individual-workpaper","fixture.json"])
        self.assertNotEqual(rc,0);self.assertEqual(out.getvalue(),"")
    def test_cli_reject_unrelated_digest(self):
        with redirect_stderr(io.StringIO()):
            self.assertNotEqual(cli.main(["--individual-workpaper","fixture.json","--review-digest","bad"]),0)
