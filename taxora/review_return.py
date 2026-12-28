"""Read one local JSON workpaper. Never save, transmit or authorize a return."""
import argparse
import json
import sys
from dataclasses import asdict, is_dataclass
from decimal import Decimal
from pathlib import Path

from taxora.diagnostics import refuse
from taxora.entry_states import review_saved
from taxora.state_transfers import link
from taxora.form1040_from_data import form1040_from_data


def _object(pairs):
    result = {}
    for name, value in pairs:
        if name in result:
            raise refuse('Workpaper', 'JSON', "Duplicate JSON field. Keep one value per field.", 'Keep one value per field.')
        result[name] = value
    return result


def _invalid_number(value):
    raise refuse('Workpaper', 'Amounts', "Use quoted decimal amounts and finite values.", 'Quote each decimal amount.')


def _encode(value):
    if isinstance(value, Decimal):
        return format(value, "f")
    if is_dataclass(value):
        return asdict(value)
    raise TypeError("Unsupported workpaper result.")


def review(request, *, expected_digest=None):
    if type(request) is dict and request.get("form") in ("1065","1120S"):
        from .owner_review import review_issuer
        return review_issuer(request, expected_digest)
    if type(request) is dict and request.get("form") == "1120":
        from .review_corporation import review_corporation
        return review_corporation(request, expected_digest)
    if expected_digest is not None:
        raise refuse("Workpaper", "Digest", "Unexpected corporate digest.", "Use this option only for issuer or corporate review.")
    from .supplement_review import FORMS, review_supplement
    if type(request) is dict and request.get("form") in FORMS:
        return review_supplement(request)
    allowed = {"tax_year", "federal", "state_returns", "transfer_de_agi", "resident_links", "w2_only"}
    if type(request) is not dict or request.keys() - allowed:
        raise refuse('Workpaper', 'Request', "Expected one return with only documented fields.", 'Compare the request with docs/RESIDENT_LINKS.md.')
    year, federal = request.get("tax_year"), request.get("federal")
    states = request.get("state_returns", {})
    transfer = request.get("transfer_de_agi", False)
    if type(year) is not int or year not in (2025, 2026):
        raise refuse('Workpaper', 'Request', "Select tax year 2025 or 2026.", 'Compare the request with docs/RESIDENT_LINKS.md.')
    if type(federal) is not dict or "tax_year" in federal or type(states) is not dict:
        raise refuse('Workpaper', 'Request', "Supply federal and state objects with one top-level tax year.", 'Compare the request with docs/RESIDENT_LINKS.md.')
    if type(transfer) is not bool:
        raise refuse('Workpaper', 'Request', "transfer_de_agi must be true or false.", 'Compare the request with docs/RESIDENT_LINKS.md.')
    wage_trace = []
    if "w2_only" in request:
        from .wage_links import wages
        federal, states, wage_trace = wages(federal, states, request["w2_only"], year)
    result = form1040_from_data(tax_year=year, **federal)
    requests = request.get("resident_links", {})
    if transfer:
        if "resident_links" in request:
            raise refuse('Workpaper', 'Request', "Choose either transfer_de_agi or resident_links.", 'Compare the request with docs/RESIDENT_LINKS.md.')
        requests = {"DE PIT-RES": ["federal_agi"]}
    states, transfers = link(result, federal["filing_status"], states, requests)
    rows = review_saved(states, year)
    blocked = bool(result.get("calculation_blockers")) or any(row["status"] == "blocked" for row in rows.values())
    return {"status": "blocked" if blocked else "review", "can_finalize": False,
            "can_file": False, "can_efile": False, "federal": result, "states": rows,
            "transfers": wage_trace + transfers, "line_keys": "Internal data keys. In 2026, 13a prints on 13b and 13b prints on 13a."}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workpaper", type=Path)
    parser.add_argument("--review-digest", help="Digest of the issuer allocation or the complete Form 1120 request")
    parser.add_argument("--owner", help="One owner ID for a separate 2025 K-1 review PDF")
    parser.add_argument("--owner-pdf", type=Path, help="New output file for that owner only")
    parser.add_argument("--supplement-pdf", type=Path, help="New internal supplement workpaper PDF")
    parser.add_argument("--schedule-e-draft", type=Path, help="New single-property IRS Schedule E review draft")
    args = parser.parse_args(argv)
    if args.schedule_e_draft and (args.owner or args.owner_pdf or args.supplement_pdf):
        parser.error("Choose one PDF output.")
    try:
        request = json.loads(args.workpaper.read_text(encoding="utf-8-sig"), object_pairs_hook=_object,
                             parse_float=_invalid_number, parse_constant=_invalid_number)
        if args.owner is not None or args.owner_pdf is not None:
            if args.supplement_pdf is not None or not args.owner or args.owner_pdf is None:
                parser.error("Supply --owner and --owner-pdf together.")
            from .owner_review import statement
            pdf = statement(request, args.review_digest, args.owner)
            with args.owner_pdf.open("xb") as destination:
                destination.write(pdf)
            print("Saved an individual review statement. Not for filing.")
            return 1 if request["allocation"]["unhandled_items"] else 0
        output = review(request, expected_digest=args.review_digest)
        if args.schedule_e_draft:
            from .rental_draft import render
            pdf = render(output)
            with args.schedule_e_draft.open("xb") as destination:
                destination.write(pdf)
        if args.supplement_pdf is not None:
            from .supplement_review import review_pdf
            pdf = review_pdf(output)
            with args.supplement_pdf.open("xb") as destination:
                destination.write(pdf)
        payload = json.dumps(output, default=_encode, indent=2, allow_nan=False)
    except (ValueError, TypeError, ArithmeticError, KeyError, OSError, IndexError, AttributeError) as exc:
        print(f"Workpaper refused: {exc}", file=sys.stderr)
        return 2
    print(payload)
    return 1 if output["status"] == "blocked" else 0


if __name__ == "__main__":
    raise SystemExit(main())
