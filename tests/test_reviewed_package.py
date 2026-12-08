"""External reviewed request import: integrity and no-posting regression."""
import copy,json,unittest
from pathlib import Path
from unittest.mock import patch,Mock
from taxora.individual_payroll import digest
from taxora.reviewed_package import decode,calculate_bytes,calculate_file,normalize_digest,ReviewedPackageError,LIMIT_BYTES
from taxora.workpaper_viewer import EXAMPLES
from test_linked_k1_income import portfolio,ordinary
BASE=Path(__file__).resolve().parents[1]/"examples"
def encode(q):return json.dumps(q,indent=2).encode("utf-8")
def run(q):return calculate_bytes(encode(q),digest(q))
class ReviewedPackageTests(unittest.TestCase):
    def test_all_bundled_requests_supported_by_external_dispatch(self):
        for key,e in EXAMPLES.items():
            with self.subTest(example=key):
                raw=(BASE/e["file"]).read_bytes();q=json.loads(raw)
                r=calculate_bytes(raw,digest(q))
                self.assertFalse(any(r[k] for k in ("can_finalize","can_file","can_efile")))
    def test_both_income_modes(self):
        for f,mode in ((portfolio,"portfolio"),(ordinary,"ordinary_loss_nol")):
            q=f();old=copy.deepcopy(q);r=run(q)
            self.assertEqual(r["mode"],mode);self.assertTrue(r["component_reconciled"]);self.assertEqual(q,old)
    def test_independent_digest_and_whitespace(self):
        q=portfolio();h=digest(q)
        self.assertEqual(decode(encode(q),h.upper()),q)
        self.assertEqual(decode(json.dumps(q,separators=(",",":")).encode(),h),q)
        q["client_id"]="different"
        with self.assertRaises(ReviewedPackageError):decode(encode(q),h)
    def test_missing_or_invalid_digest(self):
        for h in (None,"","f"*63,"g"*64,True,64):
            with self.subTest(h=h),self.assertRaises(ReviewedPackageError):normalize_digest(h)

    def test_import_refusal_carries_structured_diagnostic(self):
        with self.assertRaises(ReviewedPackageError) as ctx:
            normalize_digest("bad")
        self.assertEqual(ctx.exception.diagnostic.form, "Reviewed package")
        self.assertEqual(ctx.exception.diagnostic.line, "reviewed request")
    def test_malformed_or_ambiguous_json(self):
        for raw in (b"",b"{",b"[]",b"\xff",b'{"tax_year":2025,"tax_year":2025,"schema":"x"}',
                    b'{"tax_year":2025,"schema":"x","amount":1.5}',b'{"tax_year":2025,"schema":"x","amount":NaN}',
                    b'{"tax_year":2025,"schema":"x","amount":Infinity}',b"["*1500+b"]"*1500):
            with self.subTest(raw=raw[:30]),self.assertRaises(ReviewedPackageError):decode(raw,"0"*64)
    def test_wrong_year_and_schema(self):
        for year in (2024,2026,True,"2025"):
            q={"tax_year":year,"schema":"taxora/reviewed-linked-k1-income/1"}
            with self.subTest(year=year),self.assertRaises(ReviewedPackageError):run(q)
        for schema in ("taxora/linked-k1-income-workpaper/1","os.system","",None):
            q={"tax_year":2025,"schema":schema}
            with self.subTest(schema=schema),self.assertRaises(ReviewedPackageError):run(q)
    def test_limits_and_no_dispatch_on_mismatch(self):
        with patch("taxora.reviewed_package._dispatch") as f:
            with self.assertRaises(ReviewedPackageError):calculate_bytes(b"x"*(LIMIT_BYTES+1),"0"*64)
            with self.assertRaises(ReviewedPackageError):calculate_bytes(encode(portfolio()),"0"*64)
            f.assert_not_called()
    def test_calculation_recomputed_not_result_admission(self):
        q=portfolio();r=run(q)
        with self.assertRaises(ReviewedPackageError):run(r)
        q["income_workpaper"]["records"]["income"]["controls"]["totals"]["11a"]="0.00"
        with self.assertRaises(ReviewedPackageError):run(q)
    def test_mismatch_diagnostics_preserved(self):
        q=portfolio();q["non_k1_portfolio"]["2b"]["amount"]="19999.99"
        r=run(q);self.assertFalse(r["component_reconciled"]);self.assertIsNone(r["income_result"])
        self.assertEqual(r["controls"]["1040.2b"]["difference"],"-0.01")
    def test_unexpected_filing_status_rejected(self):
        q=portfolio()
        for k in ("can_finalize","can_file","can_efile"):
            r={"tax_year":2025,"can_finalize":False,"can_file":False,"can_efile":False,k:True}
            with patch("taxora.reviewed_package._dispatch",return_value=r),self.assertRaises(ReviewedPackageError):run(q)
        with patch("taxora.reviewed_package._dispatch",return_value={}),self.assertRaises(ReviewedPackageError):run(q)
    def test_nested_filing_status_rejected_even_if_outer_review_only(self):
        base={"tax_year":2025,"can_finalize":False,"can_file":False,"can_efile":False}
        for k in ("form172_result","income_result","basis_result","loss_nol_result"):
            r={**base,k:{**base,"can_efile":True}}
            with self.subTest(key=k),patch("taxora.reviewed_package._dispatch",return_value=r),self.assertRaises(ReviewedPackageError):
                run(portfolio())
        with patch("taxora.reviewed_package._dispatch",return_value={**base,"loss_result":"invalid"}),self.assertRaises(ReviewedPackageError):
            run(portfolio())
    def test_file_input_read_only(self):
        e=EXAMPLES["linked-k1"];p=BASE/e["file"];raw=p.read_bytes();h=digest(json.loads(raw))
        r=calculate_file(p,h);self.assertTrue(r["component_reconciled"])
        self.assertEqual(p.read_bytes(),raw)
    def test_file_guard_and_bounded_read(self):
        for p in (BASE,BASE/"does-not-exist-reviewed.json"):
            with self.subTest(p=p),self.assertRaises(ReviewedPackageError):calculate_file(p,"0"*64)
        f=Mock();f.__enter__=Mock(return_value=f);f.__exit__=Mock(return_value=False)
        f.read.return_value=b"x"*(LIMIT_BYTES+1)
        with patch("taxora.reviewed_package.Path.is_symlink",return_value=False),patch("taxora.reviewed_package.Path.is_file",return_value=True),patch("taxora.reviewed_package.Path.open",return_value=f):
            with self.assertRaises(ReviewedPackageError):calculate_file("synthetic.json","0"*64)
            f.read.assert_called_once_with(LIMIT_BYTES+1)
    def test_errors_do_not_expose_source_details(self):
        with patch("taxora.reviewed_package._dispatch",side_effect=ValueError("private-source-identifier")):
            with self.assertRaises(ReviewedPackageError) as e:run(portfolio())
        self.assertNotIn("private-source-identifier",str(e.exception))
