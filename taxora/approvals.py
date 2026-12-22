"""Command line for approvals: import a document or Aera export, list, approve or reject, apply.

    python -m taxora approvals --client 1001 import w2.pdf --taxpayer-tin 900-00-0001
    python -m taxora approvals --client 1001 list
    python -m taxora approvals --client 1001 approve ID [ID ...] --reviewer "Name"

approve records the named reviewer's approval and then writes the approved values to the return
(taxora.approved_inputs). Nothing else moves a value into a return.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from taxora import approved_inputs as ai
from taxora import draft_entries as de
from taxora.document_intake import ReturnContext, run_intake
from taxora.document_intake.checks import digits
from taxora.document_intake.vision import client_from_settings
from taxora.workspace import Workspace


def open_client(folder, number) -> Workspace:
    folder = Path(folder)
    if not folder.is_dir():
        raise ai.ApplyError(f"No client folder at {folder}.")
    ws = Workspace(folder, template_dir=folder / "Form Library")
    rows, _problems = ws.clients()
    found = [r for r in rows if r["number"].casefold() == number.strip().casefold()]
    if len(found) != 1:
        raise ai.ApplyError(f"No client numbered {number} in {folder}.")
    ws.open_client(found[0]["path"])
    return ws


def import_document(ws, path, *, taxpayer_tins=(), payer_tins=None, vision_url=None, vision_model=None):
    """Read one document and stage its values as drafts. Returns (report, stage result)."""
    ai.require_supported_client(ws)
    store = ai.store_for(ws)
    ctx = ReturnContext(tax_year=ws.year, taxpayer_tins=frozenset(digits(t) for t in taxpayer_tins),
                        payer_tins=None if payer_tins is None else frozenset(digits(t) for t in payer_tins))
    report = run_intake(path, ctx=ctx, known_sha256={d.source_document_id for d in store.finalized()},
                        vision=client_from_settings(vision_url, vision_model))
    return report, de.stage_report(store, report)


def import_aera(ws, path, *, company_id):
    """Map an Aera export to Schedule C and stage the totals as drafts."""
    from taxora.aera_line_mapping import map_trial_balance
    ai.require_supported_client(ws)
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    proposal = map_trial_balance(payload, selected_tax_type="schedule-c", expected_company_id=company_id,
                                 expected_tax_year=ws.year)
    return de.stage_aera(ai.store_for(ws), proposal, ai.AERA_SCHEDULE_C_LINES)


def approve(ws, entry_ids, *, reviewer, accept_flags=False, overwrite=False, allow_possible_duplicates=False):
    """Finalize the named drafts, then apply. A flagged draft needs accept_flags.

    If applying is refused the approvals stay recorded and ``apply`` can be repeated.
    """
    ai.require_supported_client(ws)
    store = ai.store_for(ws)
    flagged = [f"{d.entry_id} ({', '.join(d.flags)})" for d in store.drafts() if d.entry_id in entry_ids and d.flags]
    if flagged and not accept_flags:
        raise ai.ApplyError("These drafts carry warnings; check the document, then accept the flags: " + "; ".join(flagged))
    de.finalize(store, reviewer=reviewer, approvals={i: True for i in entry_ids})
    return ai.apply(ws, overwrite=overwrite, allow_possible_duplicates=allow_possible_duplicates)


def _line(e):
    flags = f"  WARNING: {', '.join(e.flags)}" if e.flags else ""
    return (f"{e.status:5}  {e.entry_id}  {e.line_key}  {e.value}  [{e.form} box {e.box}, page {e.page}, "
            f"{e.confidence}] {e.matched_text}{flags}")


def _print_result(result):
    for label, items in (("written", result.written), ("cleared", result.cleared),
                         ("unchanged", result.unchanged), ("not applied", result.skipped)):
        for item in items:
            print(f"{label}: {item}")


def main(argv=None) -> int:
    from taxora.__main__ import _default_workspace
    parser = argparse.ArgumentParser(prog="taxora approvals", description="Review imported values before they reach a return.")
    parser.add_argument("--workspace", type=Path, default=_default_workspace())
    parser.add_argument("--client", required=True, help="Client number.")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("import", help="Read a tax document into drafts.")
    p.add_argument("document", type=Path)
    p.add_argument("--taxpayer-tin", action="append", default=[], help="Repeat for a spouse.")
    p.add_argument("--payer-tin", action="append")
    p.add_argument("--vision-url", help="Local vision model for scanned pages, e.g. http://127.0.0.1:11434/v1. "
                                        "Off unless given here or in TAXORA_VISION_URL.")
    p.add_argument("--vision-model", help="Model name (or TAXORA_VISION_MODEL).")
    p = sub.add_parser("import-aera", help="Map an Aera trial-balance export to Schedule C drafts.")
    p.add_argument("export", type=Path)
    p.add_argument("--company-id", required=True)
    sub.add_parser("list", help="Show drafts and approved entries.")
    for name, text in (("reject", "Reject drafts."), ("revoke", "Withdraw approvals.")):
        p = sub.add_parser(name, help=text)
        p.add_argument("ids", nargs="+")
        p.add_argument("--reviewer", required=True)
    p = sub.add_parser("approve", help="Approve drafts and write them to the return.")
    p.add_argument("ids", nargs="+")
    p.add_argument("--reviewer", required=True)
    p.add_argument("--accept-flags", action="store_true")
    applies = [p, sub.choices["revoke"], sub.add_parser("apply", help="Write approved values to the return.")]
    for p in applies:
        p.add_argument("--overwrite", action="store_true", help="Replace a different value already on the return.")
        p.add_argument("--allow-possible-duplicates", action="store_true")
    args = parser.parse_args(argv)

    ws = None
    try:
        ws = open_client(args.workspace, args.client)
        flags = {k: getattr(args, k, False) for k in ("overwrite", "allow_possible_duplicates")}
        if args.command == "import":
            report, staged = import_document(ws, args.document, taxpayer_tins=args.taxpayer_tin,
                                             payer_tins=args.payer_tin,
                                             vision_url=args.vision_url, vision_model=args.vision_model)
            for issue in report.issues:
                print(f"issue: {issue.code}: {issue.message}")
            for page in report.page_status:
                if page["refusal"]:
                    print(f"page {page['page']}: {page['refusal']}")
        elif args.command == "import-aera":
            staged = import_aera(ws, args.export, company_id=args.company_id)
        if args.command.startswith("import"):
            for entry in staged.written:
                print(_line(entry))
            for item in staged.skipped_unmapped:
                print(f"skipped: {item}")
            print(f"{len(staged.written)} draft(s) staged; nothing is on the return until approved.")
        elif args.command == "list":
            store = ai.store_for(ws)
            entries = store.drafts() + store.finalized()
            for entry in entries:
                print(_line(entry))
            if not entries:
                print("No drafts or approved entries.")
        elif args.command == "approve":
            _print_result(approve(ws, args.ids, reviewer=args.reviewer, accept_flags=args.accept_flags, **flags))
        elif args.command == "reject":
            de.reject(ai.store_for(ws), reviewer=args.reviewer, entry_ids=args.ids)
            print(f"Rejected {len(args.ids)} draft(s).")
        elif args.command == "revoke":
            ai.require_supported_client(ws)
            de.revoke(ai.store_for(ws), reviewer=args.reviewer, entry_ids=args.ids)
            _print_result(ai.apply(ws, **flags))
        else:
            _print_result(ai.apply(ws, **flags))
        return 0
    except (ValueError, OSError) as exc:
        print("Taxora: " + str(exc), file=sys.stderr)
        return 1
    finally:
        if ws is not None:
            ws.close()


if __name__ == "__main__":
    raise SystemExit(main())
