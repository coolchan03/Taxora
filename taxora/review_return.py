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


def review(request):
    allowed = {"tax_year", "federal", "state_returns", "transfer_de_agi", "resident_links"}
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
            "transfers": transfers, "line_keys": "Internal data keys. In 2026, 13a prints on 13b and 13b prints on 13a."}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workpaper", type=Path)
    args = parser.parse_args(argv)
    try:
        request = json.loads(args.workpaper.read_text(encoding="utf-8-sig"), object_pairs_hook=_object,
                             parse_float=_invalid_number, parse_constant=_invalid_number)
        output = review(request)
        payload = json.dumps(output, default=_encode, indent=2, allow_nan=False)
    except (ValueError, TypeError, ArithmeticError, KeyError, OSError, IndexError, AttributeError) as exc:
        print(f"Workpaper refused: {exc}", file=sys.stderr)
        return 2
    print(payload)
    return 1 if output["status"] == "blocked" else 0


if __name__ == "__main__":
    raise SystemExit(main())
