"""Taxora native preparation client and inspectable foundation commands."""
import argparse
import json
from pathlib import Path
import sys

from taxora.__version__ import __version__

def _json_file(path):
    def no_float(value):
        raise ValueError("JSON monetary values must be decimal strings, not floating-point numbers.")
    def no_duplicate(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("Duplicate JSON key: " + key)
            result[key] = value
        return result
    with path.open("r", encoding="utf-8") as stream:
        return json.load(stream, parse_float=no_float, parse_constant=no_float,
                         object_pairs_hook=no_duplicate)

def main(argv=None):
    parser = argparse.ArgumentParser(description="Taxora professional preparation foundation")
    parser.add_argument("--version", action="version", version=f"Taxora {__version__} foundation")
    parser.add_argument("--workspace", type=Path,
        default=Path(__file__).resolve().parent.parent / ".artifacts" / "clients")
    parser.add_argument("--demo", action="store_true", help="Open a clearly synthetic development client.")
    parser.add_argument("--encrypted", action="store_true",
        help="Open the workspace using a native password prompt and encrypted client files.")
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--calculate", type=Path, metavar="INPUT_JSON",
        help="Calculate {tax_year,form,jurisdiction,inputs,input_sources}; print evidence as JSON.")
    actions.add_argument("--coverage", action="store_true", help="Inspect exact registered calculation coverage.")
    actions.add_argument("--form1040nr", type=Path, metavar="INPUT_JSON",
        help="Calculate the reviewed 2025 Form 1040-NR income, taxable-income, or supported tax chain.")
    actions.add_argument("--form1040nr-print", type=Path, metavar="INPUT_JSON",
        help="Render a reviewed draft Form 1040-NR line summary.")
    actions.add_argument("--form1120s", type=Path, metavar="INPUT_JSON",
        help="Calculate the reviewed 2025 Form 1120-S page-one chain.")
    actions.add_argument("--form1041", type=Path, metavar="INPUT_JSON",
        help="Calculate the reviewed 2025 Form 1041 page-one chain.")
    actions.add_argument("--form990n", type=Path, metavar="INPUT_JSON",
        help="Determine reviewed Form 990-N eligibility.")
    actions.add_argument("--form990n-print", type=Path, metavar="INPUT_JSON",
        help="Render a non-fileable draft Form 990-N eligibility summary.")
    actions.add_argument("--form990ez", type=Path, metavar="INPUT_JSON",
        help="Calculate the reviewed 2025 Form 990-EZ core.")
    actions.add_argument("--form990ez-print", type=Path, metavar="INPUT_JSON",
        help="Render a reviewed draft Form 990-EZ summary.")
    actions.add_argument("--form709", type=Path, metavar="INPUT_JSON",
        help="Calculate the reviewed 2025 Form 709 gift, gift-tax, or direct-skip GST workpaper.")
    actions.add_argument("--form709-print", type=Path, metavar="INPUT_JSON",
        help="Render a reviewed draft Form 709 summary.")
    actions.add_argument("--form706", type=Path, metavar="INPUT_JSON",
        help="Calculate the reviewed 2025 Form 706 estate workpaper.")
    actions.add_argument("--form706-print", type=Path, metavar="INPUT_JSON",
        help="Render a reviewed draft Form 706 summary.")
    actions.add_argument("--assemble-package", type=Path, metavar="INPUT_JSON",
        help="Assemble a validated government/client/preparer return package envelope.")
    actions.add_argument("--form1065", type=Path, metavar="INPUT_JSON",
        help="Calculate the reviewed 2025 Form 1065 page-one chain.")
    actions.add_argument("--form1120", type=Path, metavar="INPUT_JSON",
        help="Calculate the reviewed 2025 Form 1120 page-one chain.")
    actions.add_argument("--schedule-j", type=Path, metavar="INPUT_JSON",
        help="Calculate reviewed Form 1120 Schedule J lines 1a-12.")
    actions.add_argument("--form2441", type=Path, metavar="INPUT_JSON",
        help="Calculate the reviewed 2025 Form 2441 Part II credit chain.")
    actions.add_argument("--form4797", type=Path, metavar="INPUT_JSON",
        help="Calculate the reviewed 2025 Form 4797 Parts I and II chain.")
    actions.add_argument("--bonus-depreciation", type=Path, metavar="INPUT_JSON",
        help="Calculate the reviewed 2025 bonus-depreciation allowance or rate.")
    actions.add_argument("--form4562", type=Path, metavar="INPUT_JSON",
        help="Calculate reviewed 2025 Form 4562 Part V listed-property totals or Part VI amortization.")
    actions.add_argument("--form4562-depreciation", type=Path, metavar="INPUT_JSON",
        help="Calculate the reviewed 2025 Form 4562 Part III depreciation workpaper.")
    actions.add_argument("--form8949", type=Path, metavar="INPUT_JSON",
        help="Calculate reviewed Form 8949 box totals and Schedule D routing.")
    actions.add_argument("--form1040", type=Path, metavar="INPUT_JSON",
        help="Calculate the reviewed 2025 Form 1040 tax chain.")
    actions.add_argument("--form3800", type=Path, metavar="INPUT_JSON",
        help="Calculate the reviewed 2025 Form 3800 general-business-credit limit.")
    actions.add_argument("--form5329", type=Path, metavar="INPUT_JSON",
        help="Calculate reviewed Form 5329 supported parts and Schedule 2 routing.")
    actions.add_argument("--form6251", type=Path, metavar="INPUT_JSON",
        help="Calculate the reviewed 2025 Form 6251 no-capital-gain AMT path.")
    actions.add_argument("--form8960", type=Path, metavar="INPUT_JSON",
        help="Calculate the reviewed 2025 Form 8960 net-investment-income tax.")
    actions.add_argument("--schedules23", type=Path, metavar="INPUT_JSON",
        help="Calculate reviewed Schedule 2 and Schedule 3 line totals.")
    actions.add_argument("--form8995a", type=Path, metavar="INPUT_JSON",
        help="Calculate the reviewed 2025 Form 8995-A QBI deduction.")
    actions.add_argument("--form8582", type=Path, metavar="INPUT_JSON",
        help="Calculate the reviewed 2025 Form 8582 rental-loss limitation or allocation.")
    actions.add_argument("--form8990", type=Path, metavar="INPUT_JSON",
        help="Calculate the reviewed 2025 Form 8990 business-interest limitation.")
    actions.add_argument("--corporate-charitable", type=Path, metavar="INPUT_JSON",
        help="Calculate the reviewed Form 1120 charitable-contribution limit.")
    actions.add_argument("--corporate-nol", type=Path, metavar="INPUT_JSON",
        help="Roll a reviewed corporate NOL balance through consecutive years.")
    actions.add_argument("--schedule-b", type=Path, metavar="INPUT_JSON",
        help="Calculate the reviewed 2025 Schedule B interest and dividend totals.")
    actions.add_argument("--schedule-c", type=Path, metavar="INPUT_JSON",
        help="Calculate the reviewed 2025 Schedule C business profit or loss.")
    actions.add_argument("--schedule-e", type=Path, metavar="INPUT_JSON",
        help="Calculate the reviewed 2025 Schedule E rental and pass-through totals.")
    actions.add_argument("--schedule-se", type=Path, metavar="INPUT_JSON",
        help="Calculate the reviewed 2025 Schedule SE self-employment tax.")
    actions.add_argument("--social-security", type=Path, metavar="INPUT_JSON",
        help="Calculate taxable Social Security benefits under 2025 Publication 915 Worksheet 1.")
    actions.add_argument("--form1065-schedules", type=Path, metavar="INPUT_JSON",
        help="Calculate reviewed Form 1065 Schedule L/M-1/M-2 or supported K-1 workpapers.")
    actions.add_argument("--individual-credits", type=Path, metavar="INPUT_JSON",
        help="Calculate the reviewed 2025 Form 8812 child and other dependent credits.")
    actions.add_argument("--form8863", type=Path, metavar="INPUT_JSON",
        help="Calculate the reviewed 2025 Form 8863 education credits.")
    actions.add_argument("--form1120s-schedules", type=Path, metavar="INPUT_JSON",
        help="Calculate reviewed Form 1120-S Schedule K/L/M-1/M-2 workpapers.")
    actions.add_argument("--schedule-a", type=Path, metavar="INPUT_JSON",
        help="Calculate the reviewed 2025 Schedule A workpaper.")
    actions.add_argument("--individual-deductions", type=Path, metavar="INPUT_JSON",
        help="Calculate the reviewed 2025 standard-deduction and Schedule 1-A workpaper.")
    actions.add_argument("--form4835", type=Path, metavar="INPUT_JSON",
        help="Calculate the reviewed 2025 Form 4835 farm-rental workpaper.")
    actions.add_argument("--tx-franchise", type=Path, metavar="INPUT_JSON",
        help="Calculate the reviewed 2025 Texas franchise-tax workpaper.")
    actions.add_argument("--ms-corporate", type=Path, metavar="INPUT_JSON",
        help="Calculate the reviewed 2025 Mississippi corporate income and franchise taxes.")
    actions.add_argument("--ms-individual", type=Path, metavar="INPUT_JSON",
        help="Calculate reviewed 2025 Mississippi resident Form 80-105 line arithmetic.")
    actions.add_argument("--la-tax", type=Path, metavar="INPUT_JSON",
        help="Calculate the reviewed 2025 Louisiana individual or corporate tax workpaper.")
    actions.add_argument("--la-tax-2026", type=Path, metavar="INPUT_JSON",
        help="Calculate bounded reviewed 2026 Louisiana tax slices (not a complete return).")
    actions.add_argument("--tax-rates-2026", type=Path, metavar="INPUT_JSON",
        help="Calculate bounded 2026 federal regular tax from the published computation worksheet.")
    actions.add_argument("--corporate-schedules", type=Path, metavar="INPUT_JSON",
        help="Calculate reviewed Form 1120 Schedule L/M-1/M-2/M-3 tie-outs.")
    actions.add_argument("--form1040-print", type=Path, metavar="INPUT_JSON",
        help="Render a reviewed draft Form 1040 line summary and attachment list.")
    actions.add_argument("--form1041-print", type=Path, metavar="INPUT_JSON",
        help="Render a reviewed draft Form 1041 line summary.")
    actions.add_argument("--form1120-print", type=Path, metavar="INPUT_JSON",
        help="Render a reviewed draft Form 1120 page-1 line summary.")
    actions.add_argument("--form1120s-print", type=Path, metavar="INPUT_JSON",
        help="Render a reviewed draft Form 1120-S page-1 line summary.")
    actions.add_argument("--form1065-print", type=Path, metavar="INPUT_JSON",
        help="Render a reviewed draft Form 1065 page-1 line summary.")
    actions.add_argument("--prepare-import", type=Path, metavar="EXPORT_JSON",
        help="Validate a draft Aera export and print a review proposal without posting.")
    actions.add_argument("--employment-tax", type=Path, metavar="REVIEWED_JSON",
        help="Calculate the reviewed 2025 employment-tax workpaper without posting.")
    actions.add_argument("--individual-workpaper", type=Path, metavar="REVIEWED_JSON",
        help="Calculate a reviewed 2025 individual workpaper without posting.")
    actions.add_argument("--corporate-workpaper", type=Path, metavar="REVIEWED_JSON",
        help="Calculate reviewed 2025 Form 1120 book reconciliation without posting.")
    actions.add_argument("--corporate-return-chain", type=Path, metavar="REVIEWED_JSON",
        help="Recompute reviewed ordinary 2025 Form 1120 income, reconciliation and settlement.")
    actions.add_argument("--scorp-allocation", type=Path, metavar="REVIEWED_JSON",
        help="Calculate reviewed 2025 S-corporation Schedule K-1 allocations without posting.")
    actions.add_argument("--shareholder-basis", type=Path, metavar="REVIEWED_JSON",
        help="Calculate reviewed 2025 single-block shareholder stock and debt basis.")
    actions.add_argument("--partnership-allocation", type=Path, metavar="REVIEWED_JSON",
        help="Calculate reviewed fixed-rights 2025 partnership K-1 allocations.")
    actions.add_argument("--partnership-basis", type=Path, metavar="REVIEWED_JSON",
        help="Calculate reviewed partner outside basis from linked K-1 allocations.")
    actions.add_argument("--loss-limitations", type=Path, metavar="REVIEWED_JSON", help="Calculate reviewed 2025 ordinary loss limitations.")
    actions.add_argument("--excess-business-loss", type=Path, metavar="REVIEWED_JSON", help="Calculate reviewed 2025 Form 461 after earlier loss limitations.")
    actions.add_argument("--individual-nol", type=Path, metavar="REVIEWED_JSON", help="Calculate reviewed 2025 individual Form 172 and NOL continuity.")
    actions.add_argument("--linked-k1", type=Path, metavar="REVIEWED_JSON", help="Recompute reviewed 2025 K-1 issuer sources for an individual return.")
    actions.add_argument("--linked-k1-basis", type=Path, metavar="REVIEWED_JSON", help="Reconcile reviewed K-1 issuer sources with recipient basis.")
    actions.add_argument("--linked-k1-loss", type=Path, metavar="REVIEWED_JSON", help="Reconcile linked K-1 basis and ordinary activity loss limitations.")
    actions.add_argument("--linked-k1-nol", type=Path, metavar="REVIEWED_JSON", help="Reconcile reviewed linked K-1 loss limitations through Form 461 and Form 172.")
    actions.add_argument("--linked-k1-income", type=Path, metavar="REVIEWED_JSON", help="Reconcile reviewed linked K-1 sources with individual income and AGI.")
    actions.add_argument("--reviewed-package", type=Path, metavar="REVIEWED_JSON", help="Recompute a supported reviewed request with a separately supplied canonical SHA-256.")
    actions.add_argument("--linked-k1-tax", type=Path, metavar="REVIEWED_JSON", help="Reconcile linked K-1 income through reviewed individual tax, credits and settlement.")
    actions.add_argument("--list-reviewed-returns", action="store_true", help="List eligible synthetic return revision anchors and retained review receipts.")
    actions.add_argument("--bind-reviewed-workpaper", type=Path, metavar="REVIEWED_JSON", help="Preview a request bound to a synthetic immutable return revision; do not save.")
    actions.add_argument("--attach-reviewed-workpaper", type=Path, metavar="REVIEWED_JSON", help="Explicitly append review evidence to a synthetic return without posting values.")
    actions.add_argument("--replay-reviewed-workpaper", metavar="RECORD_ID", help="Recompute retained review evidence from its historical source revision.")
    parser.add_argument("--return-db", type=Path, help="Existing synthetic schema-v2 return database for workpaper binding.")
    parser.add_argument("--return-id", help="Permanent return ID for workpaper binding.")
    parser.add_argument("--expected-revision", type=int, help="Exact current immutable return revision.")
    parser.add_argument("--snapshot-digest", help="Expected SHA-256 of the source return snapshot.")
    parser.add_argument("--review-digest", help="Expected digest from reviewed workpaper storage.")
    parser.add_argument("--item-type", choices=("form","schedule","worksheet","jurisdiction-family"), default="form")
    parser.add_argument("--year", type=int, default=2024)
    parser.add_argument("--form", default="1120-H")
    parser.add_argument("--jurisdiction", default="US")
    parser.add_argument("--company-id", help="Expected stable Aera company ID for a review proposal.")
    args = parser.parse_args(argv)
    try:
        if args.encrypted:
            non_launch_options = {"encrypted", "workspace", "demo", "year", "form",
                                  "jurisdiction", "item_type"}
            if any(value not in (None, False) for name, value in vars(args).items()
                   if name not in non_launch_options):
                raise ValueError("--encrypted is only valid when launching the desktop workspace.")
        if args.list_reviewed_returns:
            from .reviewed_return_binding import inspect_file
            if args.return_db is None or any(v is not None for v in (args.return_id,args.expected_revision,args.snapshot_digest,args.review_digest)):
                raise ValueError("--list-reviewed-returns requires only --return-db.")
            print(json.dumps(inspect_file(args.return_db),indent=2,allow_nan=False))
            return 0
        if any(v is not None for v in (args.bind_reviewed_workpaper,args.attach_reviewed_workpaper,args.replay_reviewed_workpaper)):
            from .reviewed_return_binding import operate_file
            operation="preview" if args.bind_reviewed_workpaper is not None else "attach" if args.attach_reviewed_workpaper is not None else "replay"
            request_path=args.bind_reviewed_workpaper if operation=="preview" else args.attach_reviewed_workpaper if operation=="attach" else None
            result=operate_file(operation,args.return_db,args.return_id,request_path=request_path,
                expected_revision=args.expected_revision,snapshot_digest=args.snapshot_digest,
                review_digest=args.review_digest,record_id=args.replay_reviewed_workpaper)
            print(json.dumps(result,indent=2,allow_nan=False))
            return 0
        if any(v is not None for v in (args.return_db,args.return_id,args.expected_revision,args.snapshot_digest)):
            raise ValueError("Return binding options require an explicit preview, attach or replay action.")
        if args.review_digest is not None and args.employment_tax is None and args.corporate_workpaper is None and args.corporate_return_chain is None and args.scorp_allocation is None and args.shareholder_basis is None and args.partnership_allocation is None and args.partnership_basis is None and args.loss_limitations is None and args.excess_business_loss is None and args.individual_nol is None and args.linked_k1 is None and args.linked_k1_basis is None and args.linked_k1_loss is None and args.linked_k1_nol is None and args.linked_k1_income is None and args.reviewed_package is None and args.linked_k1_tax is None:
            raise ValueError("--review-digest requires a supported reviewed workpaper.")
        if args.linked_k1_tax is not None:
            from .linked_k1_tax import calculate
            if not args.review_digest:
                raise ValueError("--review-digest is required for reviewed linked K-1 tax.")
            print(json.dumps(calculate(_json_file(args.linked_k1_tax),args.review_digest),indent=2,allow_nan=False))
            return 0
        if args.linked_k1_income is not None or args.reviewed_package is not None:
            if not args.review_digest:
                raise ValueError("--review-digest is required for a reviewed request.")
            from .reviewed_package import calculate_file
            if args.linked_k1_income is not None:
                from .linked_k1_income import calculate
                print(json.dumps(calculate(_json_file(args.linked_k1_income), args.review_digest), indent=2, allow_nan=False))
            else:
                print(json.dumps(calculate_file(args.reviewed_package, args.review_digest), indent=2, allow_nan=False))
            return 0
        if args.linked_k1_nol is not None:
            from .linked_k1_nol import calculate
            if not args.review_digest:
                raise ValueError("--review-digest is required for reviewed linked K-1 NOL continuity.")
            print(json.dumps(calculate(_json_file(args.linked_k1_nol), args.review_digest), indent=2, allow_nan=False))
            return 0
        if args.linked_k1_loss is not None:
            from .linked_k1_loss import calculate
            if not args.review_digest:
                raise ValueError("--review-digest is required for reviewed linked K-1 activity limits.")
            print(json.dumps(calculate(_json_file(args.linked_k1_loss), args.review_digest), indent=2, allow_nan=False))
            return 0
        if args.linked_k1_basis is not None:
            from .linked_basis import calculate
            if not args.review_digest:
                raise ValueError("--review-digest is required for reviewed linked K-1 basis.")
            print(json.dumps(calculate(_json_file(args.linked_k1_basis), args.review_digest), indent=2, allow_nan=False))
            return 0
        if args.linked_k1 is not None:
            from .linked_k1 import calculate
            if not args.review_digest:
                raise ValueError("--review-digest is required for reviewed linked K-1 sources.")
            print(json.dumps(calculate(_json_file(args.linked_k1), args.review_digest), indent=2, allow_nan=False))
            return 0
        if args.individual_nol is not None:
            from .individual_nol import calculate
            if not args.review_digest:
                raise ValueError("--review-digest is required for reviewed individual NOL.")
            print(json.dumps(calculate(_json_file(args.individual_nol), args.review_digest), indent=2, allow_nan=False))
            return 0
        if args.excess_business_loss is not None:
            from .excess_business_loss import calculate
            if not args.review_digest:
                raise ValueError("--review-digest is required for reviewed excess business losses.")
            print(json.dumps(calculate(_json_file(args.excess_business_loss), args.review_digest), indent=2, allow_nan=False))
            return 0
        if args.loss_limitations is not None:
            from .loss_limitations import calculate
            if not args.review_digest:
                raise ValueError("--review-digest is required for reviewed loss limitations.")
            print(json.dumps(calculate(_json_file(args.loss_limitations), args.review_digest), indent=2, allow_nan=False))
            return 0
        if args.partnership_allocation is not None or args.partnership_basis is not None:
            from .partnership_workpapers import allocate, basis
            if not args.review_digest:
                raise ValueError("--review-digest is required for reviewed partnership workpapers.")
            fn, path = (allocate, args.partnership_allocation) if args.partnership_allocation is not None else (basis, args.partnership_basis)
            print(json.dumps(fn(_json_file(path), args.review_digest), indent=2, allow_nan=False))
            return 0  # review calculation only
        if args.shareholder_basis is not None:
            from .shareholder_basis import calculate as shareholder_basis
            if not args.review_digest:
                raise ValueError("--review-digest is required for a reviewed shareholder basis workpaper.")
            result = shareholder_basis(_json_file(args.shareholder_basis), args.review_digest)
            print(json.dumps(result, indent=2, allow_nan=False))
            return 0  # review calculation only
        if args.scorp_allocation is not None:
            from .scorp_allocation import calculate as scorp_allocation
            if not args.review_digest:
                raise ValueError("--review-digest is required for a reviewed S-corporation allocation.")
            result = scorp_allocation(_json_file(args.scorp_allocation), args.review_digest)
            print(json.dumps(result, indent=2, allow_nan=False))
            return 0  # review calculation only
        if args.corporate_return_chain is not None:
            from .corporate_chain import calculate as corporate_chain
            if not args.review_digest:
                raise ValueError("--review-digest is required for a reviewed corporate return chain.")
            result = corporate_chain(_json_file(args.corporate_return_chain), args.review_digest)
            print(json.dumps(result, indent=2, allow_nan=False))
            return 0  # review calculation only
        if args.corporate_workpaper is not None:
            from .corporate_workpapers import calculate as corporate_workpaper
            if not args.review_digest:
                raise ValueError("--review-digest is required for a reviewed corporate workpaper.")
            result = corporate_workpaper(_json_file(args.corporate_workpaper), args.review_digest)
            print(json.dumps(result, indent=2, allow_nan=False))
            return 0  # review calculation only, including reconciliation diagnostics
        if args.employment_tax is not None:
            from .individual_payroll import calculate as calculate_employment_tax
            if not args.review_digest:
                raise ValueError("--review-digest is required for a reviewed employment-tax workpaper.")
            result = calculate_employment_tax(_json_file(args.employment_tax), args.review_digest)
            print(json.dumps(result, indent=2))
            return 0  # workpaper succeeded, never filing authorization
        if args.individual_workpaper is not None:
            from .individual_workpapers import run
            result = run(_json_file(args.individual_workpaper))
            print(json.dumps(result, indent=2, allow_nan=False))
            return 0  # review calculation only
        if args.calculate is not None:
            from .rules import calculate
            data = _json_file(args.calculate)
            if not isinstance(data, dict):
                raise ValueError("Calculation input must be a JSON object.")
            allowed = {"tax_year", "form", "jurisdiction", "inputs", "input_sources"}
            if set(data) - allowed or not {"tax_year", "form", "inputs"} <= set(data):
                raise ValueError("Use tax_year, form, inputs and optional jurisdiction/input_sources.")
            result = calculate(data["tax_year"], data["form"], data["inputs"],
                jurisdiction=data.get("jurisdiction", "US"),
                input_sources=data.get("input_sources"))
            print(json.dumps(result.to_dict(), indent=2))
            return 0 if result.can_file else 2
        if args.coverage:
            from .coverage import coverage
            result = coverage(args.year, args.jurisdiction, args.form, item_type=args.item_type)
            print(json.dumps(result, indent=2))
            return 0
        if args.form1040nr is not None:
            from .form1040nr_chain import compute_income, compute_return
            data = _json_file(args.form1040nr)
            if not isinstance(data, dict):
                raise ValueError("Form 1040-NR input must be a JSON object.")
            mode = data.pop("mode", "income")
            if mode == "income":
                result = compute_income(**data)
            elif mode == "taxable_income":
                if set(data) != {"income", "deductions"}:
                    raise ValueError("Form 1040-NR taxable-income mode requires reviewed income and deductions objects.")
                result = compute_return(data["income"], data["deductions"])
            elif mode == "return":
                if set(data) not in ({"income", "deductions", "tax"},
                                     {"income", "deductions", "tax", "settlement"}):
                    raise ValueError("Form 1040-NR return mode requires reviewed income, deductions, and tax objects, with optional settlement.")
                result = compute_return(data["income"], data["deductions"], tax=data["tax"],
                                        settlement=data.get("settlement"))
            else:
                raise ValueError("Form 1040-NR mode must be income, taxable_income, or return.")
            print(json.dumps(result, indent=2, default=str))
            return 0
        if args.form1040nr_print is not None:
            from .form1040nr_print import render
            data = _json_file(args.form1040nr_print)
            if not isinstance(data, dict) or set(data) - {"result", "fileable"} or "result" not in data:
                raise ValueError("Form 1040-NR print input must contain result and optional fileable.")
            print(render(data["result"], fileable=data.get("fileable", False)), end="")
            return 0
        if args.form1120s is not None:
            from .form1120s_chain import compute
            data = _json_file(args.form1120s)
            if not isinstance(data, dict):
                raise ValueError("Form 1120-S input must be a JSON object.")
            print(json.dumps(compute(**data), indent=2, default=str))
            return 0
        if args.form1041 is not None:
            from .form1041_chain import compute_page1
            data = _json_file(args.form1041)
            if not isinstance(data, dict):
                raise ValueError("Form 1041 input must be a JSON object.")
            print(json.dumps(compute_page1(**data), indent=2, default=str))
            return 0
        if args.form990n is not None:
            from .form990 import form_990n_eligibility
            data = _json_file(args.form990n)
            if not isinstance(data, dict):
                raise ValueError("Form 990-N input must be a JSON object.")
            print(json.dumps(form_990n_eligibility(**data), indent=2, default=str))
            return 0
        if args.form990n_print is not None:
            from .form990 import form_990n_eligibility
            from .form990n_print import render
            data = _json_file(args.form990n_print)
            if not isinstance(data, dict) or set(data) - {"result", "fileable"} or "result" not in data:
                raise ValueError("Form 990-N print input must contain result and optional fileable.")
            print(render(data["result"], fileable=data.get("fileable", False)), end="")
            return 0
        if args.form990ez is not None:
            from .form990ez import compute
            data = _json_file(args.form990ez)
            if not isinstance(data, dict):
                raise ValueError("Form 990-EZ input must be a JSON object.")
            print(json.dumps(compute(**data), indent=2, default=str))
            return 0
        if args.form990ez_print is not None:
            from .form990ez_print import render
            data = _json_file(args.form990ez_print)
            if not isinstance(data, dict) or set(data) - {"result", "fileable"} or "result" not in data:
                raise ValueError("Form 990-EZ print input must contain result and optional fileable.")
            print(render(data["result"], fileable=data.get("fileable", False)), end="")
            return 0
        if args.form709 is not None:
            from .form709 import compute
            from .form709_entry import build_donee_entry
            data = _json_file(args.form709)
            if not isinstance(data, dict):
                raise ValueError("Form 709 input must be a JSON object.")
            if "donee_rows" in data:
                data = dict(data)
                normalized = build_donee_entry(data.pop("donee_rows"))["gifts"]
                data["gifts"] = {donee: f"{amount:.2f}"
                                  for donee, amount in normalized.items()}
            print(json.dumps(compute(**data), indent=2, default=str))
            return 0
        if args.form709_print is not None:
            from .form709_print import render
            data = _json_file(args.form709_print)
            if not isinstance(data, dict) or set(data) - {"result", "fileable"} or "result" not in data:
                raise ValueError("Form 709 print input must contain result and optional fileable.")
            print(render(data["result"], fileable=data.get("fileable", False)), end="")
            return 0
        if args.form706 is not None:
            from .form706 import compute
            data = _json_file(args.form706)
            if not isinstance(data, dict):
                raise ValueError("Form 706 input must be a JSON object.")
            print(json.dumps(compute(**data), indent=2, default=str))
            return 0
        if args.form706_print is not None:
            from .form706_print import render
            data = _json_file(args.form706_print)
            if not isinstance(data, dict) or set(data) - {"result", "fileable"} or "result" not in data:
                raise ValueError("Form 706 print input must contain result and optional fileable.")
            print(render(data["result"], fileable=data.get("fileable", False)), end="")
            return 0
        if args.assemble_package is not None:
            from .package_assembly import assemble_package
            data = _json_file(args.assemble_package)
            if not isinstance(data, dict):
                raise ValueError("Package input must be a JSON object.")
            allowed = {"form", "tax_year", "model", "fileable"}
            if set(data) - allowed or not {"form", "tax_year", "model"} <= set(data):
                raise ValueError("Package input must contain form, tax_year, model and optional fileable.")
            print(json.dumps(assemble_package(**data), indent=2, default=str))
            return 0
        if args.form1065 is not None:
            from .form1065_chain import compute
            data = _json_file(args.form1065)
            if not isinstance(data, dict):
                raise ValueError("Form 1065 input must be a JSON object.")
            print(json.dumps(compute(**data), indent=2, default=str))
            return 0
        if args.form1120 is not None:
            from .form1120_chain import compute
            data = _json_file(args.form1120)
            if not isinstance(data, dict):
                raise ValueError("Form 1120 input must be a JSON object.")
            print(json.dumps(compute(**data), indent=2, default=str))
            return 0
        if args.schedule_j is not None:
            from .form1120_chain import schedule_j
            data = _json_file(args.schedule_j)
            if not isinstance(data, dict):
                raise ValueError("Schedule J input must be a JSON object.")
            print(json.dumps(schedule_j(**data), indent=2, default=str))
            return 0
        if args.form2441 is not None:
            from .form2441 import credit
            from .form2441_part3 import part3
            data = _json_file(args.form2441)
            if not isinstance(data, dict):
                raise ValueError("Form 2441 input must be a JSON object.")
            if "part3" in data:
                if set(data) != {"part3"} or not isinstance(data["part3"], dict):
                    raise ValueError("Form 2441 Part III input must contain only part3.")
                print(json.dumps(part3(**data["part3"]), indent=2))
            else:
                print(json.dumps(credit(**data), indent=2))
            return 0
        if args.form4797 is not None:
            from .form4797 import form4797, form4797_part3, form4797_part4
            data = _json_file(args.form4797)
            if not isinstance(data, dict):
                raise ValueError("Form 4797 input must be a JSON object.")
            mode = data.pop("mode", "part1-2")
            if mode == "part1-2":
                result = form4797(**data)
            elif mode == "part3":
                result = form4797_part3(data["properties"])
            elif mode == "part4":
                result = form4797_part4(**data)
            else:
                raise ValueError("Form 4797 mode must be part1-2, part3 or part4.")
            print(json.dumps(result, indent=2))
            return 0
        if args.bonus_depreciation is not None:
            from datetime import date
            from .bonus_depreciation import allowance, election_out_statement, rate, rate_for_date
            data = _json_file(args.bonus_depreciation)
            if not isinstance(data, dict):
                raise ValueError("Bonus depreciation input must be a JSON object.")
            mode = data.pop("mode", "allowance")
            if mode == "allowance":
                basis = data.pop("depreciable_basis")
                result = {"allowance": allowance(data.pop("tax_year"), basis, **data)}
            elif mode == "rate":
                result = {"rate": rate(**data)}
            elif mode == "rate-for-date":
                data["acquisition_date"] = date.fromisoformat(data["acquisition_date"])
                result = {"rate": rate_for_date(**data)}
            elif mode == "election-out":
                result = {"statement": election_out_statement(**data)}
            else:
                raise ValueError("Bonus depreciation mode is unsupported.")
            print(json.dumps(result, indent=2, default=str))
            return 0
        if args.form4562 is not None:
            from .form4562_listed_property import part_v_totals, vehicle_mileage
            data = _json_file(args.form4562)
            if not isinstance(data, dict):
                raise ValueError("Form 4562 input must be a JSON object.")
            result = {"part_v_totals": part_v_totals(data["rows"])} if "rows" in data else {}
            if "vehicle" in data:
                result["vehicle_mileage"] = vehicle_mileage(**data["vehicle"])
            if "amortizations" in data:
                from .form4562_amortization import compute as compute_amortization
                result["part_vi"] = compute_amortization(
                    tax_year=data.get("tax_year"), amortizations=data["amortizations"])
            if not result:
                raise ValueError("Form 4562 input must contain rows, vehicle, or amortizations.")
            print(json.dumps(result, indent=2))
            return 0
        if args.form4562_depreciation is not None:
            from .form4562_depreciation import calculate
            data = _json_file(args.form4562_depreciation)
            if not isinstance(data, dict):
                raise ValueError("Form 4562 depreciation input must be a JSON object.")
            print(json.dumps(calculate(data), indent=2))
            return 0
        if args.form8949 is not None:
            from .form8949 import schedule_d_totals
            data = _json_file(args.form8949)
            if not isinstance(data, dict):
                raise ValueError("Form 8949 input must be a JSON object.")
            rows = data.pop("rows", None)
            if rows is None:
                raise ValueError("Form 8949 input must contain rows.")
            print(json.dumps(schedule_d_totals(rows, **data), indent=2))
            return 0
        if args.form1040 is not None:
            from .form1040_chain import chain
            data = _json_file(args.form1040)
            if not isinstance(data, dict) or set(data) - {"lines", "schedule2"} or "lines" not in data:
                raise ValueError("Form 1040 input must contain lines and optional schedule2.")
            print(json.dumps(chain(data["lines"], data.get("schedule2")), indent=2, default=str))
            return 0
        if args.form3800 is not None:
            from .form3800 import form3800_limit
            data = _json_file(args.form3800)
            if not isinstance(data, dict):
                raise ValueError("Form 3800 input must be a JSON object.")
            print(json.dumps(form3800_limit(**data), indent=2))
            return 0
        if args.form5329 is not None:
            from . import form5329
            data = _json_file(args.form5329)
            if not isinstance(data, dict) or set(data) != {"parts"} or not isinstance(data["parts"], dict):
                raise ValueError("Form 5329 input must contain a parts mapping.")
            functions = {"part1": form5329.part1, "part2": form5329.part2,
                         "part3": form5329.part3, "part4": form5329.part4,
                         "part5": form5329.part5, "part6": form5329.part6,
                         "part7": form5329.part7, "part8": form5329.part8,
                         "part9": form5329.part9}
            computed = {}
            for name, values in data["parts"].items():
                if name not in functions or not isinstance(values, dict):
                    raise ValueError(f"Unsupported Form 5329 part: {name}.")
                computed.update(functions[name](values))
            print(json.dumps({"lines": computed,
                              "schedule2_line8": form5329.schedule2_line8(computed)}, indent=2))
            return 0
        if args.form6251 is not None:
            from .amt_6251 import amt_2025
            data = _json_file(args.form6251)
            if not isinstance(data, dict):
                raise ValueError("Form 6251 input must be a JSON object.")
            print(json.dumps(amt_2025(**data), indent=2))
            return 0
        if args.form8960 is not None:
            from .niit_8960 import review_record
            data = _json_file(args.form8960)
            if not isinstance(data, dict):
                raise ValueError("Form 8960 input must be a JSON object.")
            print(json.dumps(review_record(data), indent=2))
            return 0
        if args.schedules23 is not None:
            from .individual_schedules_2_3 import schedule2, schedule3
            data = _json_file(args.schedules23)
            if not isinstance(data, dict) or set(data) - {"schedule2", "schedule3", "form5329"}:
                raise ValueError("Schedules 2/3 input must contain schedule2, schedule3 and optional form5329.")
            if "schedule2" not in data or "schedule3" not in data:
                raise ValueError("Schedules 2/3 input requires both schedule2 and schedule3.")
            print(json.dumps({"schedule2": schedule2(data["schedule2"], data.get("form5329")),
                              "schedule3": schedule3(data["schedule3"])}, indent=2))
            return 0
        if args.form8995a is not None:
            from .form8995a import form8995a
            data = _json_file(args.form8995a)
            if not isinstance(data, dict):
                raise ValueError("Form 8995-A input must be a JSON object.")
            print(json.dumps(form8995a(**data), indent=2))
            return 0
        if args.form8582 is not None:
            from .form8582 import form8582
            from .form8582_allocation import allocate_8582
            data = _json_file(args.form8582)
            if not isinstance(data, dict):
                raise ValueError("Form 8582 input must be a JSON object.")
            mode = data.pop("mode", "form")
            if mode == "form":
                print(json.dumps(form8582(**data), indent=2))
            elif mode == "allocation":
                print(json.dumps(allocate_8582(**data), indent=2))
            else:
                raise ValueError("Form 8582 mode must be form or allocation.")
            return 0
        if args.form8990 is not None:
            from .business_interest_8990 import form8990, form8990_rollforward
            data = _json_file(args.form8990)
            if not isinstance(data, dict):
                raise ValueError("Form 8990 input must be a JSON object.")
            mode = data.pop("mode", "form")
            if mode == "form":
                print(json.dumps(form8990(**data), indent=2))
            elif mode == "rollforward":
                print(json.dumps(form8990_rollforward(data.get("years")), indent=2))
            else:
                raise ValueError("Form 8990 mode must be form or rollforward.")
            return 0
        if args.corporate_charitable is not None:
            from .corporate_charitable import charitable_limit, charitable_rollforward
            data = _json_file(args.corporate_charitable)
            if not isinstance(data, dict):
                raise ValueError("Corporate charitable input must be a JSON object.")
            mode = data.pop("mode", "form")
            if mode == "form":
                print(json.dumps(charitable_limit(**data), indent=2, default=str))
            elif mode == "rollforward":
                print(json.dumps(charitable_rollforward(data.get("years")), indent=2, default=str))
            else:
                raise ValueError("Corporate charitable mode must be form or rollforward.")
            return 0
        if args.corporate_nol is not None:
            from .corporate_nol_roll import roll_forward_years
            data = _json_file(args.corporate_nol)
            if not isinstance(data, dict):
                raise ValueError("Corporate NOL input must be a JSON object.")
            print(json.dumps(roll_forward_years(**data), indent=2, default=str))
            return 0
        if args.schedule_b is not None:
            from .schedule_b import schedule_b
            data = _json_file(args.schedule_b)
            if not isinstance(data, dict):
                raise ValueError("Schedule B input must be a JSON object.")
            print(json.dumps(schedule_b(**data), indent=2))
            return 0
        if args.schedule_c is not None:
            from .schedule_c import schedule_c
            data = _json_file(args.schedule_c)
            if not isinstance(data, dict):
                raise ValueError("Schedule C input must be a JSON object.")
            print(json.dumps(schedule_c(**data), indent=2))
            return 0
        if args.schedule_e is not None:
            from .schedule_e import schedule_e_part1, schedule_e_total
            data = _json_file(args.schedule_e)
            if not isinstance(data, dict):
                raise ValueError("Schedule E input must be a JSON object.")
            mode = data.pop("mode", "total")
            if mode == "part1":
                result = schedule_e_part1(data.get("properties"))
            elif mode == "total":
                result = schedule_e_total(**data)
            else:
                raise ValueError("Schedule E mode must be part1 or total.")
            print(json.dumps(result, indent=2))
            return 0
        if args.schedule_se is not None:
            from .schedule_se import schedule_se
            data = _json_file(args.schedule_se)
            if not isinstance(data, dict):
                raise ValueError("Schedule SE input must be a JSON object.")
            print(json.dumps(schedule_se(**data), indent=2))
            return 0
        if args.social_security is not None:
            from .social_security_taxable import taxable_benefits
            data = _json_file(args.social_security)
            if not isinstance(data, dict):
                raise ValueError("Social Security input must be a JSON object.")
            print(json.dumps({"taxable_benefits": taxable_benefits(**data)}, indent=2))
            return 0
        if args.form1065_schedules is not None:
            from .form1065_schedules import (
                aggregate_k1_amounts, build_k1_print, m1_1065, m2_1065,
                schedule_k_from_k1, tie_schedule_l_1065,
            )
            from .k2k3 import validate_items
            data = _json_file(args.form1065_schedules)
            if not isinstance(data, dict):
                raise ValueError("Form 1065 schedules input must be a JSON object.")
            mode = data.pop("mode", "schedule-k")
            if mode == "schedule-k":
                result = schedule_k_from_k1(data["partners"])
            elif mode == "aggregate-k1":
                result = aggregate_k1_amounts(data["partners"])
            elif mode == "k1-print":
                result = {"rows": [row.__dict__ for row in build_k1_print(data["amounts"]).rows]}
            elif mode == "m1":
                result = m1_1065(**data)
            elif mode == "m2":
                result = m2_1065(**data)
            elif mode == "schedule-l":
                balanced, diagnostics = tie_schedule_l_1065(data["assets"], data["liabilities"], data["capital"])
                result = {"balanced": balanced, "diagnostics": [d.as_dict() for d in diagnostics]}
            elif mode == "k2k3":
                result = {"items": validate_items(data["items"])}
            else:
                raise ValueError("Form 1065 schedules mode is unsupported.")
            print(json.dumps(result, indent=2, default=str))
            return 0
        if args.individual_credits is not None:
            from .individual_credits import calculate
            data = _json_file(args.individual_credits)
            if not isinstance(data, dict):
                raise ValueError("Individual credits input must be a JSON object.")
            pin = data.pop("pin", None)
            if not isinstance(pin, str):
                raise ValueError("Individual credits input requires a reviewed pin.")
            print(json.dumps(calculate(data, pin), indent=2, default=str))
            return 0
        if args.form8863 is not None:
            from .form8863 import review_record
            data = _json_file(args.form8863)
            print(json.dumps(review_record(data), indent=2, default=str))
            return 0
        if args.form1120s_schedules is not None:
            from .form1120s_schedules import (
                k_line18, m1_reconcile, m2_roll_forward, m2_roll_forward_columns,
                tie_schedule_l_1120s,
            )
            data = _json_file(args.form1120s_schedules)
            if not isinstance(data, dict):
                raise ValueError("Form 1120-S schedules input must be a JSON object.")
            mode = data.pop("mode", "k")
            if mode == "k":
                result = {"line18": k_line18(data["items"])}
            elif mode == "m1":
                result = m1_reconcile(**data)
            elif mode == "m2":
                result = {"line8": m2_roll_forward(**data)}
            elif mode == "m2-columns":
                result = m2_roll_forward_columns(data["columns"])
            elif mode == "schedule-l":
                balanced, diagnostics = tie_schedule_l_1120s(data["assets"], data["liabilities"], data["equity"])
                result = {"balanced": balanced, "diagnostics": [d.as_dict() for d in diagnostics]}
            else:
                raise ValueError("Form 1120-S schedules mode is unsupported.")
            print(json.dumps(result, indent=2, default=str))
            return 0
        if args.schedule_a is not None:
            from .individual_schedule_a import calculate
            data = _json_file(args.schedule_a)
            if not isinstance(data, dict):
                raise ValueError("Schedule A input must be a JSON object.")
            mode = data.pop("mode", "calculate")
            if mode != "calculate":
                raise ValueError("Schedule A mode must be calculate.")
            required = ("current", "prior", "trusted")
            if set(data) != set(required):
                raise ValueError("Schedule A input must contain current, prior and trusted.")
            print(json.dumps(calculate(data["current"], data["prior"], data["trusted"]), indent=2, default=str))
            return 0
        if args.individual_deductions is not None:
            from .individual_deductions import calculate
            data = _json_file(args.individual_deductions)
            if not isinstance(data, dict) or set(data) != {"request", "pin"} or not isinstance(data["pin"], str):
                raise ValueError("Individual deductions input must contain request and reviewed pin.")
            print(json.dumps(calculate(data["request"], data["pin"]), indent=2, default=str))
            return 0
        if args.form4835 is not None:
            from .farm_rental_4835 import farm_rental_4835
            data = _json_file(args.form4835)
            if not isinstance(data, dict):
                raise ValueError("Form 4835 input must be a JSON object.")
            print(json.dumps(farm_rental_4835(**data), indent=2))
            return 0
        if args.tx_franchise is not None:
            from decimal import Decimal
            from .state_tx_franchise import compute_tx_franchise_tax
            data = _json_file(args.tx_franchise)
            if not isinstance(data, dict):
                raise ValueError("Texas franchise input must be a JSON object.")
            for key in ("total_revenue", "tx_gross_receipts", "everywhere_gross_receipts", "cogs", "benefits"):
                if key in data and data[key] is not None:
                    data[key] = Decimal(str(data[key]))
            if "compensation_by_person" in data and data["compensation_by_person"] is not None:
                data["compensation_by_person"] = {
                    name: Decimal(str(amount)) for name, amount in data["compensation_by_person"].items()
                }
            print(json.dumps(compute_tx_franchise_tax(**data), indent=2, default=str))
            return 0
        if args.ms_corporate is not None:
            from decimal import Decimal
            from .state_ms_corporate import (corporate_income_tax_2025, franchise_tax_2025,
                                             corporate_return_2025, net_taxable_income_2025)
            data = _json_file(args.ms_corporate)
            if not isinstance(data, dict):
                raise ValueError("Mississippi corporate input must be a JSON object.")
            mode = data.pop("mode", "tax")
            tax_fields = {"taxable_income", "capital", "assessed_property_value"}
            optional = {"months", "initial_return", "capital_exemption"}
            if mode == "tax":
                if not tax_fields <= set(data) or set(data) - tax_fields - optional:
                    raise ValueError("Mississippi corporate tax input must contain taxable_income, capital, and assessed_property_value; months, initial_return, and capital_exemption are optional.")
                result = {
                    "income_tax": corporate_income_tax_2025(Decimal(str(data["taxable_income"]))),
                    "franchise_tax": franchise_tax_2025(
                        Decimal(str(data["capital"])),
                        Decimal(str(data["assessed_property_value"])),
                        months=data.get("months", 12),
                        initial_return=data.get("initial_return", False),
                        capital_exemption=Decimal(str(data.get("capital_exemption", "0"))),
                    ),
                }
            elif mode == "return":
                settlement_fields = {
                    "franchise_credit", "income_credit", "prior_overpayment",
                    "estimated_payments", "pte_credit", "estimated_tax_penalty",
                    "interest", "late_payment_penalty", "late_filing_penalty",
                    "overpayment_to_next_year",
                }
                required = tax_fields | settlement_fields
                if not required <= set(data) or set(data) - required - optional:
                    raise ValueError("Mississippi corporate return input must include all reviewed 83-105 credit, payment, penalty, and overpayment amounts; enter zero explicitly when none apply.")
                for key in required - {"months", "initial_return"}:
                    data[key] = Decimal(str(data[key]))
                if "capital_exemption" in data:
                    data["capital_exemption"] = Decimal(str(data["capital_exemption"]))
                result = corporate_return_2025(**data)
            elif mode == "income":
                for key, value in data.items():
                    if key not in {"all_income_mississippi", "apportionment_ratio"} and not isinstance(value, bool):
                        data[key] = Decimal(str(value))
                    elif key == "apportionment_ratio" and value is not None:
                        data[key] = Decimal(str(value))
                result = net_taxable_income_2025(data)
            else:
                raise ValueError("Mississippi corporate mode must be tax, income, or return.")
            print(json.dumps(result, indent=2, default=str))
            return 0
        if args.ms_individual is not None:
            from .state_ms_individual import individual_return_2025
            data = _json_file(args.ms_individual)
            print(json.dumps(individual_return_2025(data), indent=2, default=str))
            return 0
        if args.la_tax is not None:
            from .state_la import corporate_income_tax, individual_income_tax
            data = _json_file(args.la_tax)
            if not isinstance(data, dict):
                raise ValueError("Louisiana tax input must be a JSON object.")
            mode = data.pop("mode", "individual")
            if mode == "individual":
                result = individual_income_tax(**data)
            elif mode == "corporate":
                result = corporate_income_tax(**data)
            else:
                raise ValueError("Louisiana tax mode must be individual or corporate.")
            print(json.dumps(result, indent=2))
            return 0
        if args.la_tax_2026 is not None:
            from .state_la_2026 import (corporate_tax_2026, franchise_tax_2026,
                                        individual_tax_2026, s_corporation_treatment_2026)
            data = _json_file(args.la_tax_2026)
            if not isinstance(data, dict):
                raise ValueError("Louisiana 2026 input must be a JSON object.")
            mode = data.pop("mode", "individual")
            if mode == "individual":
                result = individual_tax_2026(**data)
            elif mode == "corporate":
                result = corporate_tax_2026(**data)
            elif mode == "franchise":
                result = franchise_tax_2026(**data)
            elif mode == "s_corporation":
                result = s_corporation_treatment_2026(**data)
            else:
                raise ValueError("Louisiana 2026 mode must be individual, corporate, franchise, or s_corporation.")
            print(json.dumps(result, indent=2, default=str))
            return 0
        if args.tax_rates_2026 is not None:
            from .tax_rates_2026 import regular_tax_details
            data = _json_file(args.tax_rates_2026)
            if not isinstance(data, dict) or set(data) != {"taxable_income_cents", "filing_status"}:
                raise ValueError("2026 tax input must contain taxable_income_cents and filing_status.")
            evidence = regular_tax_details(data["taxable_income_cents"], data["filing_status"])
            result = {"tax_year": 2026, "filing_status": data["filing_status"],
                      "taxable_income_cents": data["taxable_income_cents"],
                      "regular_tax_cents": evidence["tax_cents"],
                      "tax_method": evidence["method"], "tax_evidence": evidence,
                      "can_file": False}
            print(json.dumps(result, indent=2))
            return 0
        if args.corporate_schedules is not None:
            from .schedule_l import tie_out
            from .schedule_m1 import reconcile
            from .schedule_m2 import roll_forward
            from .schedule_m3 import (part1_line11, calculate_part2_income_total,
                                     calculate_part3_expense_total,
                                     calculate_part2_summary)
            data = _json_file(args.corporate_schedules)
            if not isinstance(data, dict):
                raise ValueError("Corporate schedules input must be a JSON object.")
            mode = data.pop("mode", "m1")
            if mode == "m1":
                result = reconcile(**data)
            elif mode == "m2":
                result = roll_forward(**data)
            elif mode == "schedule-l":
                balanced, diagnostics = tie_out(data["assets"], data["liabilities"], data["equity"])
                result = {"balanced": balanced, "diagnostics": [d.as_dict() for d in diagnostics]}
            elif mode == "m3-part1":
                result = {"line11": part1_line11(data["lines"])}
            elif mode == "m3-summary":
                result = calculate_part2_summary(
                    line26=data.get("line26"), line27=data.get("line27"),
                    line28=data.get("line28"),
                    part1_line11=data.get("part1_line11"),
                    page1_line28=data.get("page1_line28"))
            elif mode == "m3-income-total":
                result = calculate_part2_income_total(data.get("lines"))
            elif mode == "m3-expense-total":
                line39 = calculate_part3_expense_total(data.get("lines"))
                result = {"line39": line39,
                          "part2_line27": {column: -amount
                                           for column, amount in line39.items()}}
            else:
                raise ValueError("Corporate schedules mode is unsupported.")
            print(json.dumps(result, indent=2, default=str))
            return 0
        if args.form1040_print is not None:
            from .form1040_print import render
            data = _json_file(args.form1040_print)
            if not isinstance(data, dict) or set(data) - {"values", "extra", "fileable"} or "values" not in data:
                raise ValueError("Form 1040 print input must contain values and optional extra/fileable.")
            print(render(data["values"], data.get("extra", ()), data.get("fileable", False)), end="")
            return 0
        if args.form1041_print is not None:
            from .form1041_print import render
            data = _json_file(args.form1041_print)
            if not isinstance(data, dict) or set(data) - {"result", "entity_type", "fileable"} or "result" not in data or "entity_type" not in data:
                raise ValueError("Form 1041 print input must contain result and entity_type.")
            print(render(data["result"], entity_type=data["entity_type"], fileable=data.get("fileable", False)), end="")
            return 0
        if args.form1120_print is not None:
            from decimal import Decimal
            from .form1120_chain_print import render_page1, render_schedule_j
            data = _json_file(args.form1120_print)
            if not isinstance(data, dict) or set(data) - {"lines", "schedule_j", "entity_name", "ein", "fileable"} or not all(k in data for k in ("lines", "entity_name", "ein")):
                raise ValueError("Form 1120 print input must contain lines, entity_name and ein.")
            lines = {key: Decimal(str(value)) if value is not None else None for key, value in data["lines"].items()}
            text = render_page1(lines, entity_name=data["entity_name"], ein=data["ein"], fileable=data.get("fileable", False))
            if "schedule_j" in data:
                schedule_j = {key: Decimal(str(value)) if value is not None else None
                              for key, value in data["schedule_j"].items()}
                text += render_schedule_j(schedule_j, entity_name=data["entity_name"],
                                          ein=data["ein"], fileable=data.get("fileable", False))
            print(text, end="")
            return 0
        if args.form1120s_print is not None:
            from decimal import Decimal
            from .form1120s_print_page1 import render
            from .form1120s_print import render_k1
            data = _json_file(args.form1120s_print)
            if not isinstance(data, dict) or set(data) - {"lines", "k1", "entity_name", "ein", "fileable"} or not all(k in data for k in ("lines", "entity_name", "ein")):
                raise ValueError("Form 1120-S print input must contain lines, entity_name and ein.")
            lines = {key: Decimal(str(value)) if value is not None else None for key, value in data["lines"].items()}
            text = render(lines, entity_name=data["entity_name"], ein=data["ein"], fileable=data.get("fileable", False))
            if "k1" in data:
                k1 = data["k1"]
                if not isinstance(k1, dict) or set(k1) - {"shareholder", "lines", "attachments", "checkboxes"} or not all(k in k1 for k in ("shareholder", "lines")):
                    raise ValueError("Form 1120-S K-1 print input must contain shareholder and lines.")
                k1_lines = dict(k1["lines"])
                text += render_k1(k1_lines, shareholder=k1["shareholder"], tax_year=2025,
                                  entity_name=data["entity_name"], ein=data["ein"],
                                  attachments=k1.get("attachments"), checkboxes=k1.get("checkboxes"))
            print(text, end="")
            return 0
        if args.form1065_print is not None:
            from decimal import Decimal
            from .form1065_chain_print import render_page1, render_k1
            data = _json_file(args.form1065_print)
            if not isinstance(data, dict) or set(data) - {"lines", "k1", "fileable"} or "lines" not in data:
                raise ValueError("Form 1065 print input must contain lines.")
            lines = {key: Decimal(str(value)) if value is not None else None for key, value in data["lines"].items()}
            text = render_page1(lines, fileable=data.get("fileable", False))
            if "k1" in data:
                k1 = data["k1"]
                if not isinstance(k1, dict) or set(k1) != {"partner_name", "amounts"}:
                    raise ValueError("Form 1065 K-1 print input must contain partner_name and amounts.")
                text += render_k1(k1["amounts"], partner_name=k1["partner_name"],
                                  fileable=data.get("fileable", False))
            print(text, end="")
            return 0
        if args.prepare_import is not None:
            from .integration import prepare_import
            if not args.company_id:
                raise ValueError("--company-id must identify the selected entity.")
            result = prepare_import(_json_file(args.prepare_import),
                expected_company_id=args.company_id, expected_tax_year=args.year)
            print(json.dumps(result, indent=2))
            return 0
        workspace = args.workspace.resolve()
        if sys.platform == "win32" and workspace.drive.upper() != "D:":
            raise ValueError("Taxora client workspaces must remain on D: for this project.")
        from .ui import launch, launch_encrypted_prompt
        if args.encrypted:
            launch_encrypted_prompt(workspace, demo=args.demo)
        else:
            launch(workspace, demo=args.demo)
        return 0
    except (ValueError, OSError) as exc:
        print("Taxora: " + str(exc), file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
