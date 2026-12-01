"""Taxora native preparation client and inspectable foundation commands."""
import argparse
import json
from pathlib import Path
import sys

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
    parser.add_argument("--version", action="version", version="Taxora 0.1.0 foundation")
    parser.add_argument("--workspace", type=Path,
        default=Path(__file__).resolve().parent.parent / ".artifacts" / "clients")
    parser.add_argument("--demo", action="store_true", help="Open a clearly synthetic development client.")
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--calculate", type=Path, metavar="INPUT_JSON",
        help="Calculate {tax_year,form,jurisdiction,inputs,input_sources}; print evidence as JSON.")
    actions.add_argument("--coverage", action="store_true", help="Inspect exact registered calculation coverage.")
    actions.add_argument("--prepare-import", type=Path, metavar="EXPORT_JSON",
        help="Validate a draft Aera export and print a review proposal without posting.")
    parser.add_argument("--year", type=int, default=2024)
    parser.add_argument("--form", default="1120-H")
    parser.add_argument("--jurisdiction", default="US")
    parser.add_argument("--company-id", help="Expected stable Aera company ID for a review proposal.")
    args = parser.parse_args(argv)
    try:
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
            result = coverage(args.year, args.jurisdiction, args.form)
            print(json.dumps(result, indent=2))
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
        if sys.platform == "win32" and workspace.drive.upper() != "P:":
            raise ValueError("Taxora client workspaces must remain on P: for this project.")
        from .ui import launch
        launch(workspace, demo=args.demo)
        return 0
    except (ValueError, OSError) as exc:
        print("Taxora: " + str(exc), file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
