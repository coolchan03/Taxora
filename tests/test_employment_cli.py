import contextlib,io,json,unittest
from unittest.mock import patch
from taxora.__main__ import main
from taxora.individual_payroll import digest,VERSION
from taxora.coverage import coverage,registry
from test_individual_payroll import req,a,w

class EmploymentCLI(unittest.TestCase):
    def run_cli(self,args,data=None):
        out,err=io.StringIO(),io.StringIO()
        with patch("taxora.__main__._json_file",return_value=data),contextlib.redirect_stdout(out),contextlib.redirect_stderr(err):
            code=main(args)
        return code,out.getvalue(),err.getvalue()
    def test_main_workpaper_route(self):
        d=req(aa=[a("c","p1","100000")])
        code,out,err=self.run_cli(["--employment-tax","synthetic.json","--review-digest",digest(d)],d)
        self.assertEqual(code,0);self.assertFalse(err)
        r=json.loads(out)
        self.assertEqual(r["return_line_candidates"]["schedule2.4"],"14129.55")
        self.assertFalse(r["can_file"])
    def test_missing_digest(self):
        self.assertEqual(self.run_cli(["--employment-tax","synthetic.json"],req())[0],1)
    def test_stale_digest(self):
        d=req();h=digest(d);d["revision_id"]="changed"
        self.assertEqual(self.run_cli(["--employment-tax","synthetic.json","--review-digest",h],d)[0],1)
    def test_digest_without_workpaper(self):
        self.assertEqual(self.run_cli(["--coverage","--review-digest","0"*64])[0],1)
    def test_no_full_1040_claim(self):
        self.assertEqual(coverage(2025,"US","1040")["calculation"],"unsupported")
    def test_exact_schedule_coverage(self):
        for name in ("Schedule-SE","8959"):
            code,out,_=self.run_cli(["--coverage","--year","2025","--form",name,"--item-type","schedule"])
            r=json.loads(out);self.assertEqual(code,0);self.assertEqual(r["package"],VERSION)
            self.assertFalse(r["return_complete"])
    def test_worksheet_coverage(self):
        for name in ("employment-tax","excess-social-security"):
            r=coverage(2025,"US",name,item_type="worksheet")
            self.assertEqual(r["calculation"],"partial");self.assertEqual(r["package"],VERSION)
    def test_no_wrong_year_or_jurisdiction(self):
        for y,j,f,t in ((2024,"US","Schedule-SE","schedule"),(2026,"US","8959","schedule"),
                        (2025,"US-TX","employment-tax","worksheet"),(2025,"US","Schedule-SE","form")):
            self.assertEqual(coverage(y,j,f,item_type=t)["calculation"],"unsupported")
    def test_registry_unique_and_nonfilable(self):
        rs=registry()["entries"]; keys={(r["tax_year"],r["jurisdiction"],r["form"],r["item_type"]) for r in rs}
        self.assertEqual(len(keys),len(rs));self.assertTrue(all(not r["return_complete"] for r in rs))
        self.assertEqual(sum(r["package"]==VERSION for r in rs),4)
    def test_no_review_digest_on_legacy_route(self):
        code,out,_=self.run_cli(["--coverage","--year","2024","--form","1120-H"])
        self.assertEqual(code,0);self.assertEqual(json.loads(out)["calculation"],"partial")
