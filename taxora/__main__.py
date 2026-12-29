"""Taxora native preparation client and inspectable foundation commands."""
import argparse
import getpass
import json
import os
from pathlib import Path
import sys

from taxora.__version__ import __version__
from taxora.diagnostics import refuse
from taxora.release_scope import require_state_package

def _json_file(path):
    def no_float(value):
        raise refuse("JSON input", "monetary values",
                     "JSON monetary values must be decimal strings, not floating-point numbers.",
                     'Write money amounts as decimal strings, such as "12.34".')
    def no_duplicate(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise refuse("JSON input", "keys", "Duplicate JSON key: " + key,
                             "Remove or rename the repeated JSON key.")
            result[key] = value
        return result
    with path.open("r", encoding="utf-8") as stream:
        return json.load(stream, parse_float=no_float, parse_constant=no_float,
                         object_pairs_hook=no_duplicate)

def _default_workspace():
    """Client folder when none is given. A frozen app's own folder is temporary, so it must not hold client files."""
    if os.environ.get("TAXORA_WORKSPACE"):
        return Path(os.environ["TAXORA_WORKSPACE"])   # any drive or folder the user chooses
    if sys.platform == "win32" or getattr(sys, "frozen", False):
        return Path.home() / "Taxora"
    return Path(__file__).resolve().parent.parent / ".artifacts" / "clients"


def _client_encryption(args):
    """Passwords are read from a prompt only, never from arguments or the environment."""
    from .encrypted_storage import EncryptedStorageError, decrypt_to_plaintext, migrate_to_encrypted
    from .storage import StorageError
    try:
        if args.encrypt_client:
            print("A lost password cannot be recovered; the encrypted data would be lost.")
            password = getpass.getpass("New password: ")
            if password != getpass.getpass("Repeat password: "):
                print("Passwords do not match; nothing written.", file=sys.stderr)
                return 1
            written = migrate_to_encrypted(*args.encrypt_client, password, remove_original=args.remove_original)
        else:
            written = decrypt_to_plaintext(*args.decrypt_client, getpass.getpass("Password: "))
    except (EncryptedStorageError, StorageError, ValueError, OSError, EOFError) as exc:
        print(f"Error: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    print(f"Wrote {written}")
    return 0


def _client_password(args):
    """Change or remove a client file's password; passwords come from a prompt only."""
    from .encrypted_storage import EncryptedStorageError, change_password_file, remove_password_file
    from .storage import StorageError
    actor = args.actor.strip() or "command line"
    try:
        if args.change_password:
            current = getpass.getpass("Current password: ")
            new = getpass.getpass("New password: ")
            if new != getpass.getpass("Repeat new password: "):
                print("Passwords do not match; nothing changed.", file=sys.stderr)
                return 1
            change_password_file(args.change_password, current, new, actor=actor)
            print("Password changed. Earlier backups still need the old password.")
        else:
            remove_password_file(args.remove_password, getpass.getpass("Password: "), actor=actor)
            print("Password removed. The client file is now unencrypted.")
    except (EncryptedStorageError, StorageError, ValueError, OSError, EOFError) as exc:
        print(f"Error: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    return 0


def _client_backup(args):
    """Encrypted backup and restore. Passwords come from a prompt only; the key file holds the key for plain clients."""
    from . import backup
    from . import encrypted_storage as enc
    from .storage import ClientStore, StorageError
    actor = (args.actor or "").strip() or "unknown"
    try:
        key = args.backup_key.read_bytes() if args.backup_key else None
        if args.backup_client:
            source, target = (path.expanduser().resolve() for path in args.backup_client)
            if target.exists():
                raise FileExistsError(f"{target} exists; choose a new archive name")
            if enc.is_password_encrypted(source):
                with enc.EncryptedClientStore.open_with_password(source, getpass.getpass("Password: ")) as store:
                    store.backup_encrypted_with_password(target)
                    store.record_audit(actor, "backup", target.name)
            else:
                if key is None:
                    raise refuse('  Main  ', 'n/a', "This client file is not encrypted: pass --backup-key KEYFILE "
                                     "(32 bytes), or encrypt it first with --encrypt-client.", "This client file is not encrypted: pass --backup-key KEYFILE "
                                     "(32 bytes), or encrypt it first with --encrypt-client.")
                with ClientStore(source) as store:
                    backup.backup_store(store, target, key)
                    store.record_audit(actor, "backup", target.name)
        else:
            source, target = (path.expanduser().resolve() for path in args.restore_client)
            if target.exists():
                raise FileExistsError(f"{target} exists; restore to a new file name")
            if enc.is_password_backup(source):
                enc.restore_password_backup(source, target, getpass.getpass("Password: "), actor=actor)
            else:
                if key is None:
                    raise refuse('  Main  ', 'n/a', "This backup was made with a key file: pass --backup-key KEYFILE.", "This backup was made with a key file: pass --backup-key KEYFILE.")
                if target.suffix.lower() != ".taxora":
                    raise refuse('  Main  ', 'n/a', "Client files must use the .taxora extension.", "Client files must use the .taxora extension.")
                target.parent.mkdir(parents=True, exist_ok=True)
                backup.restore_store(source, target, key, actor=actor)
    except (enc.EncryptedStorageError, backup.BackupError, StorageError, ValueError, OSError, EOFError) as exc:
        print(f"Error: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    print(f"Wrote {target}")
    return 0


def main(argv=None):
    argv = sys.argv[1:] if argv is None else list(argv)
    if argv[:1] == ["approvals"]:
        from .approvals import main as approvals_main
        return approvals_main(argv[1:])
    if argv[:1] == ["entry-2026"]:
        from .screens_2026 import run_window
        run_window()
        return 0
    if argv[:1] == ["entry-2024"]:
        from .screens_2024 import run_window
        run_window()
        return 0
    parser = argparse.ArgumentParser(description="Taxora professional preparation foundation")
    parser.add_argument("--version", action="version", version=f"Taxora {__version__} foundation")
    parser.add_argument("--workspace", type=Path, default=_default_workspace(),
        help="Folder that holds the client files (default: P:\\Taxora on Windows, ~/Taxora in an installed app).")
    parser.add_argument("--demo", action="store_true", help="Open a clearly synthetic development client.")
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--hoa-pdf", nargs=2, type=Path, metavar=("INPUT_JSON", "OUTPUT_PDF"),
                         help="Export a 2025 HOA review draft on the official form.")
    actions.add_argument("--form1065-pdf", nargs=2, type=Path, metavar=("INPUT_JSON", "OUTPUT_PDF"),
                         help="Fill a reviewed 2025 Form 1065 return on the official forms (draft, not for filing).")
    actions.add_argument("--preparer-window", action="store_true",
                         help="Open the preparer workspace: clients, every form's entry screen, problems, print, backup, audit.")
    actions.add_argument("--encrypt-client", nargs=2, type=Path, metavar=("CLIENT", "ENCRYPTED_COPY"),
                         help="Write a password-encrypted copy of a client file (a lost password means lost data).")
    actions.add_argument("--decrypt-client", nargs=2, type=Path, metavar=("ENCRYPTED", "PLAIN_COPY"),
                         help="Write an unencrypted copy of a password-encrypted client file.")
    actions.add_argument("--change-password", type=Path, metavar="ENCRYPTED",
                         help="Change the password of an encrypted client file.")
    actions.add_argument("--remove-password", type=Path, metavar="ENCRYPTED",
                         help="Make an encrypted client file unencrypted, in place.")
    actions.add_argument("--backup-client", nargs=2, type=Path, metavar=("CLIENT", "ARCHIVE"),
                         help="Write an encrypted backup (client password, or --backup-key for a plain client).")
    actions.add_argument("--restore-client", nargs=2, type=Path, metavar=("ARCHIVE", "NEW_CLIENT"),
                         help="Restore an encrypted backup to a new client file.")
    parser.add_argument("--backup-key", type=Path, metavar="KEYFILE",
                        help="32-byte key file for backups of unencrypted clients.")
    parser.add_argument("--actor", default="", help="Name recorded in the audit log for --backup-client/--restore-client.")
    parser.add_argument("--remove-original", action="store_true",
                        help="With --encrypt-client, delete the unencrypted original after the copy is verified.")
    actions.add_argument("--corporate-package", type=Path, metavar="REVIEWED_JSON",
                         help="Assemble a reviewed 2025 Form 1120-C/F/L/PC/REIT/RIC with Schedules L, M-1, M-2 "
                              "and print a review copy (not for filing).")
    actions.add_argument("--hoa", action="store_true", help="Open the 2025 Form 1120-H qualification worksheet.")
    actions.add_argument("--hoa-return", type=Path, metavar="INPUT_JSON",
                         help="Check a 2025 HOA return and print a text review copy with filing gates.")
    actions.add_argument("--calculate", type=Path, metavar="INPUT_JSON",
        help="Calculate {tax_year,form,jurisdiction,inputs,input_sources}; print evidence as JSON.")
    actions.add_argument("--coverage", action="store_true", help="Inspect exact registered calculation coverage.")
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
    actions.add_argument("--form1065", type=Path, metavar="INPUT_JSON",
        help="Calculate the 2025 Form 1065 page-1 ordinary income and deduction chain.")
    actions.add_argument("--form1065-schedules", type=Path, metavar="INPUT_JSON",
        help="Validate reviewed 2025 Form 1065 Schedule K-2/K-3 foreign items (mode k2k3).")
    actions.add_argument("--form1065-return", type=Path, metavar="REVIEWED_JSON",
        help="Assemble a reviewed 2025 Form 1065 return set from entered data and print it with its gates.")
    actions.add_argument("--form1065-print", type=Path, metavar="INPUT_JSON",
        help="Build a strict text preview for a 2025 Form 1065 page 1 or Schedule K-1.")
    actions.add_argument("--form1120s-print", type=Path, metavar="INPUT_JSON",
        help="Build a 2025 Form 1120-S Schedule K text preview from reviewed amount inputs.")
    actions.add_argument("--form8990", type=Path, metavar="REVIEWED_JSON",
        help="Calculate a digest-bound reviewed Form 8990 with pass-through schedules or carryforward years.")
    actions.add_argument("--form3800-detail", type=Path, metavar="REVIEWED_JSON",
        help="Reconcile digest-bound reviewed 2025 Form 3800 Parts III and IV detail.")
    actions.add_argument("--la-credits", type=Path, metavar="REVIEWED_JSON",
        help="Calculate reviewed 2025 Louisiana EIC or Schedule J child-care and school-readiness credits.")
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
    if args.remove_original and not args.encrypt_client:
        parser.error("--remove-original is only valid with --encrypt-client")
    if args.change_password or args.remove_password:
        return _client_password(args)
    if args.encrypt_client or args.decrypt_client:
        return _client_encryption(args)
    if args.backup_client or args.restore_client:
        return _client_backup(args)
    try:
        if args.hoa_pdf:
            from .hoa_pdf import FORM, review_pdf
            source, destination = args.hoa_pdf
            data = _json_file(source)
            try:
                pdf = review_pdf(**data, template=FORM)
            except (KeyError, TypeError) as exc:
                raise refuse("Form 1120-H", "review input", f"Invalid HOA review input: {exc}",
                             "Check that the JSON has the keys and value types the Form 1120-H review input needs.") from None
            with destination.open("xb") as output:
                output.write(pdf)
            return 0
        if args.form1065_pdf:
            from .form1065_pdf import return_pdf
            from .individual_payroll import digest
            source, destination = args.form1065_pdf
            data = _json_file(source)
            if not args.review_digest or digest(data) != args.review_digest:
                raise refuse("Form 1065", "--review-digest",
                             "--review-digest must be the digest of the reviewed return input.",
                             "Pass the SHA-256 digest of the exact JSON input with --review-digest.")
            result, pdf = return_pdf(data)
            with destination.open("xb") as output:
                output.write(pdf)
            print(f"Wrote a draft review copy, not for filing: {destination}")
            for item in result["open_parts"] + result["open_items"]:
                print(f"  open: {item}")
            return 0
        if args.corporate_package:
            from .corporate_books import assemble, review_text as package_text
            data = _json_file(args.corporate_package)
            allowed = {"form", "inputs", "schedule_l", "m1", "m2", "reviewed"}
            if type(data) is not dict or set(data) - allowed or not {"form", "inputs", "reviewed"} <= set(data):
                raise refuse("Taxora CLI", "--corporate-package",
                             "The file needs form, inputs and reviewed (and schedule_l, m1, m2 when required).",
                             "Correct the keys in the JSON file.")
            print(package_text(assemble(**data)), end="")
            return 0
        if args.hoa_return:
            from .hoa_pdf import review_text
            data = _json_file(args.hoa_return)
            try:
                result = review_text(**data)
            except (KeyError, TypeError) as exc:
                raise refuse("Form 1120-H", "review input", f"Invalid HOA review input: {exc}",
                             "Check that the JSON has the keys and value types the Form 1120-H review input needs.") from None
            print(result["text"], end="")
            print("Gates:")
            print(f"  complete: {'yes' if result['complete'] else 'no'}")
            print(f"  ready for review: {'yes' if result['ready_for_review'] else 'no'}")
            print("  can file: no (text preview; no fileable copy or e-file yet)")
            for item in result["open_items"]:
                print(f"  open: {item}")
            return 0
        if args.hoa:
            from .ui.hoa_screen import open_hoa
            open_hoa().mainloop()
            return 0
        if args.list_reviewed_returns:
            from .reviewed_return_binding import inspect_file
            if args.return_db is None or any(v is not None for v in (args.return_id,args.expected_revision,args.snapshot_digest,args.review_digest)):
                raise refuse("Taxora CLI", "--list-reviewed-returns",
                             "--list-reviewed-returns requires only --return-db.",
                             "Pass --return-db and no other return binding option.")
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
            raise refuse("Taxora CLI", "return binding options",
                         "Return binding options require an explicit preview, attach or replay action.",
                         "Add --bind-reviewed-workpaper, --attach-reviewed-workpaper or --replay-reviewed-workpaper.")
        if args.review_digest is not None and args.employment_tax is None and args.corporate_workpaper is None and args.corporate_return_chain is None and args.scorp_allocation is None and args.shareholder_basis is None and args.partnership_allocation is None and args.partnership_basis is None and args.loss_limitations is None and args.excess_business_loss is None and args.individual_nol is None and args.linked_k1 is None and args.linked_k1_basis is None and args.linked_k1_loss is None and args.linked_k1_nol is None and args.linked_k1_income is None and args.reviewed_package is None and args.linked_k1_tax is None and args.form8990 is None and args.form3800_detail is None and args.la_credits is None and args.form1065_return is None:
            raise refuse("Taxora CLI", "--review-digest",
                         "--review-digest requires a supported reviewed workpaper.",
                         "Use --review-digest only with a supported reviewed workpaper option.")
        if args.form3800_detail is not None:
            from taxora.individual_payroll import digest as canonical_digest
            from taxora.form3800_part3_carryforward import (
                FORM_SOURCE, INSTRUCTIONS_SOURCE, part_iii_detail, part_iv_detail,
            )
            request = _json_file(args.form3800_detail)
            expected = {"schema", "tax_year", "source_revision_id", "part_iii_items", "part_iv_items"}
            if type(request) is not dict or set(request) != expected:
                raise refuse("Form 3800", "detail workpaper",
                             "Form 3800 detail workpaper fields are incomplete or unknown.",
                             "Give exactly schema, tax_year, source_revision_id, part_iii_items and part_iv_items.")
            if request["schema"] != "taxora/reviewed-form3800-detail/1" or type(request["tax_year"]) is not int or request["tax_year"] != 2025:
                raise refuse("Form 3800", "schema",
                             "Form 3800 detail workpaper supports only the reviewed 2025 schema.",
                             "Use schema taxora/reviewed-form3800-detail/1 and tax year 2025.")
            if type(request["source_revision_id"]) is not str or not request["source_revision_id"].strip():
                raise refuse("Form 3800", "source_revision_id",
                             "A nonempty source_revision_id is required for Form 3800 detail.",
                             "Enter a nonempty source_revision_id.")
            if args.review_digest is None or canonical_digest(request) != args.review_digest:
                raise refuse("Form 3800", "--review-digest",
                             "A matching --review-digest is required for Form 3800 detail.",
                             "Pass the matching SHA-256 digest with --review-digest.")
            part_iii = part_iii_detail(request["part_iii_items"])
            part_iv = part_iv_detail(request["part_iv_items"], tax_year=request["tax_year"])
            from taxora.business_interest_8990_reviewed import _json_amounts
            print(json.dumps({"schema": "taxora/form3800-detail-workpaper/1",
                "tax_year": request["tax_year"], "source_revision_id": request["source_revision_id"],
                "input_digest": args.review_digest, "part_iii": _json_amounts(part_iii),
                "part_iv": _json_amounts(part_iv), "sources": [FORM_SOURCE, INSTRUCTIONS_SOURCE],
                "can_finalize": False, "can_file": False, "can_efile": False},
                indent=2, allow_nan=False))
            return 0
        if args.form8990 is not None:
            from taxora.individual_payroll import digest as canonical_digest
            from taxora.business_interest_8990_reviewed import compute_reviewed
            request = _json_file(args.form8990)
            if type(request) is not dict or set(request) != {"schema", "tax_year", "source_revision_id", "scope_reviewed", "inputs"}:
                raise refuse("Form 8990", "workpaper",
                             "Form 8990 workpaper fields are incomplete or unknown.",
                             "Give exactly schema, tax_year, source_revision_id, scope_reviewed and inputs.")
            if request["schema"] != "taxora/reviewed-form8990/1" or type(request["tax_year"]) is not int:
                raise refuse("Form 8990", "schema",
                             "Form 8990 workpaper requires the reviewed schema and an integer tax year.",
                             "Use schema taxora/reviewed-form8990/1 and an integer tax year.")
            inputs = request.get("inputs")
            carryforward_mode = type(inputs) is dict and "years" in inputs
            if not carryforward_mode and request["tax_year"] != 2025:
                raise refuse("Form 8990", "tax_year",
                             "Form 8990 single-year schedule calculation is supported only for 2025.",
                             "Use tax year 2025, or give inputs with carryforward years.")
            if args.review_digest is None or canonical_digest(request) != args.review_digest:
                raise refuse("Form 8990", "--review-digest",
                             "A matching --review-digest is required for Form 8990.",
                             "Pass the matching SHA-256 digest with --review-digest.")
            if request["scope_reviewed"] is not True:
                raise refuse("Form 8990", "scope_reviewed",
                             "Explicit reviewed Form 8990 scope is required.",
                             "Set scope_reviewed to true after review.")
            if type(request["source_revision_id"]) is not str or not request["source_revision_id"].strip():
                raise refuse("Form 8990", "source_revision_id",
                             "A nonempty source_revision_id is required for Form 8990.",
                             "Enter a nonempty source_revision_id.")
            if carryforward_mode:
                from taxora.business_interest_8990_reviewed import compute_carryforward_reviewed
                result = compute_carryforward_reviewed(inputs)
            else:
                result = compute_reviewed(inputs)
            print(json.dumps({"schema":"taxora/form8990-workpaper/1", "tax_year":request["tax_year"],
                "source_revision_id":request["source_revision_id"], "input_digest":args.review_digest,
                **result, "can_finalize":False, "can_file":False, "can_efile":False},
                indent=2, default=str, allow_nan=False))
            return 0
        if args.la_credits is not None:
            require_state_package("LA")
            from taxora.state_la_credits import (
                louisiana_earned_income_credit,
                louisiana_credit_for_taxes_paid_to_other_states,
                louisiana_schedule_c_additional_credits,
                louisiana_school_expense_deductions,
                louisiana_schedule_e,
                louisiana_stillborn_child_credit,
                nonrefundable_childcare_school_readiness,
                refundable_childcare_school_readiness,
            )
            from taxora.individual_payroll import digest as canonical_digest
            request = _json_file(args.la_credits)
            expected = {"tax_year", "mode", "source_revision_id", "inputs"}
            if type(request) is not dict or set(request) != expected or request.get("tax_year") != 2025:
                raise refuse("Louisiana credit workpaper", "fields",
                             "Louisiana credit workpaper must contain only the reviewed 2025 fields.",
                             "Give exactly tax_year 2025, mode, source_revision_id and inputs.")
            if type(request["source_revision_id"]) is not str or not request["source_revision_id"].strip():
                raise refuse("Louisiana credit workpaper", "source_revision_id",
                             "A nonempty source_revision_id is required for Louisiana credits.",
                             "Enter a nonempty source_revision_id.")
            if args.review_digest is None or canonical_digest(request) != args.review_digest:
                raise refuse("Louisiana credit workpaper", "--review-digest",
                             "A matching --review-digest is required for Louisiana credits.",
                             "Pass the matching SHA-256 digest with --review-digest.")
            mode = request.get("mode")
            if mode == "earned_income_credit":
                result = louisiana_earned_income_credit(**request["inputs"])
            elif mode == "childcare_school_readiness":
                result = nonrefundable_childcare_school_readiness(**request["inputs"])
            elif mode == "refundable_childcare_school_readiness":
                result = refundable_childcare_school_readiness(**request["inputs"])
            elif mode == "schedule_e":
                result = louisiana_schedule_e(**request["inputs"])
            elif mode == "school_expense_deductions":
                result = louisiana_school_expense_deductions(**request["inputs"])
            elif mode == "schedule_c_additional_credits":
                result = louisiana_schedule_c_additional_credits(**request["inputs"])
            elif mode == "stillborn_child_credit":
                result = louisiana_stillborn_child_credit(**request["inputs"])
            elif mode == "other_state_tax_credit":
                result = louisiana_credit_for_taxes_paid_to_other_states(**request["inputs"])
            else:
                raise refuse("Louisiana credit workpaper", "mode",
                             "Louisiana credit workpaper mode or fields are unsupported.",
                             "Use one of the supported Louisiana credit modes.")
            print(json.dumps({"schema": "taxora/la-credit-workpaper/1",
                "source_revision_id": request["source_revision_id"],
                "input_digest": args.review_digest, **result,
                "can_finalize": False, "can_file": False, "can_efile": False},
                indent=2, allow_nan=False))
            return 0
        if args.linked_k1_tax is not None:
            from .linked_k1_tax import calculate
            if not args.review_digest:
                raise refuse("Linked K-1 tax", "--review-digest",
                             "--review-digest is required for reviewed linked K-1 tax.",
                             "Pass --review-digest with the SHA-256 digest of the reviewed JSON file.")
            print(json.dumps(calculate(_json_file(args.linked_k1_tax),args.review_digest),indent=2,allow_nan=False))
            return 0
        if args.linked_k1_income is not None or args.reviewed_package is not None:
            if not args.review_digest:
                raise refuse("Taxora CLI", "--review-digest",
                             "--review-digest is required for a reviewed request.",
                             "Pass --review-digest with the SHA-256 digest of the reviewed JSON file.")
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
                raise refuse("Linked K-1 NOL", "--review-digest",
                             "--review-digest is required for reviewed linked K-1 NOL continuity.",
                             "Pass --review-digest with the SHA-256 digest of the reviewed JSON file.")
            print(json.dumps(calculate(_json_file(args.linked_k1_nol), args.review_digest), indent=2, allow_nan=False))
            return 0
        if args.linked_k1_loss is not None:
            from .linked_k1_loss import calculate
            if not args.review_digest:
                raise refuse("Linked K-1 loss", "--review-digest",
                             "--review-digest is required for reviewed linked K-1 activity limits.",
                             "Pass --review-digest with the SHA-256 digest of the reviewed JSON file.")
            print(json.dumps(calculate(_json_file(args.linked_k1_loss), args.review_digest), indent=2, allow_nan=False))
            return 0
        if args.linked_k1_basis is not None:
            from .linked_basis import calculate
            if not args.review_digest:
                raise refuse("Linked K-1 basis", "--review-digest",
                             "--review-digest is required for reviewed linked K-1 basis.",
                             "Pass --review-digest with the SHA-256 digest of the reviewed JSON file.")
            print(json.dumps(calculate(_json_file(args.linked_k1_basis), args.review_digest), indent=2, allow_nan=False))
            return 0
        if args.linked_k1 is not None:
            from .linked_k1 import calculate
            if not args.review_digest:
                raise refuse("Linked K-1", "--review-digest",
                             "--review-digest is required for reviewed linked K-1 sources.",
                             "Pass --review-digest with the SHA-256 digest of the reviewed JSON file.")
            print(json.dumps(calculate(_json_file(args.linked_k1), args.review_digest), indent=2, allow_nan=False))
            return 0
        if args.individual_nol is not None:
            from .individual_nol import calculate
            if not args.review_digest:
                raise refuse("Individual NOL", "--review-digest",
                             "--review-digest is required for reviewed individual NOL.",
                             "Pass --review-digest with the SHA-256 digest of the reviewed JSON file.")
            print(json.dumps(calculate(_json_file(args.individual_nol), args.review_digest), indent=2, allow_nan=False))
            return 0
        if args.excess_business_loss is not None:
            from .excess_business_loss import calculate
            if not args.review_digest:
                raise refuse("Form 461", "--review-digest",
                             "--review-digest is required for reviewed excess business losses.",
                             "Pass --review-digest with the SHA-256 digest of the reviewed JSON file.")
            print(json.dumps(calculate(_json_file(args.excess_business_loss), args.review_digest), indent=2, allow_nan=False))
            return 0
        if args.loss_limitations is not None:
            from .loss_limitations import calculate
            if not args.review_digest:
                raise refuse("Loss limitations", "--review-digest",
                             "--review-digest is required for reviewed loss limitations.",
                             "Pass --review-digest with the SHA-256 digest of the reviewed JSON file.")
            print(json.dumps(calculate(_json_file(args.loss_limitations), args.review_digest), indent=2, allow_nan=False))
            return 0
        if args.partnership_allocation is not None or args.partnership_basis is not None:
            from .partnership_workpapers import allocate, basis
            if not args.review_digest:
                raise refuse("Partnership workpaper", "--review-digest",
                             "--review-digest is required for reviewed partnership workpapers.",
                             "Pass --review-digest with the SHA-256 digest of the reviewed JSON file.")
            fn, path = (allocate, args.partnership_allocation) if args.partnership_allocation is not None else (basis, args.partnership_basis)
            print(json.dumps(fn(_json_file(path), args.review_digest), indent=2, allow_nan=False))
            return 0  # review calculation only
        if args.form1065 is not None:
            from .form1065_chain import compute as form1065
            data = _json_file(args.form1065)
            if type(data) is not dict:
                raise refuse("Form 1065", "input", "Form 1065 input must be a JSON object.",
                             "Give a JSON object of Form 1065 inputs.")
            result = form1065(**data)
            print(json.dumps({key: str(value) for key, value in result.items()}, indent=2,
                             allow_nan=False))
            return 0  # calculation only; not a filing authorization
        if args.form1065_return is not None:
            from .form1065_return import build as build_return
            from .individual_payroll import digest
            data = _json_file(args.form1065_return)
            if not args.review_digest or digest(data) != args.review_digest:
                raise refuse("Form 1065", "--review-digest",
                             "--review-digest must be the digest of the reviewed return input.",
                             "Pass the SHA-256 digest of the exact JSON input with --review-digest.")
            out = build_return(data)
            print(out["text"])
            print("Gates:")
            print(f"  complete: {'yes' if out['complete'] else 'no'}")
            print(f"  ready for review: {'yes' if out['ready_for_review'] else 'no'}")
            print("  can file: no (text preview; no fileable copy or e-file yet)")
            for item in out["open_parts"] + out["open_items"]:
                print(f"  open: {item}")
            return 0  # preview only; not a filing authorization
        if args.form1065_schedules is not None:
            from .k2k3 import caption, validate_items
            data = _json_file(args.form1065_schedules)
            if type(data) is not dict or set(data) != {"mode", "items"}:
                raise refuse("Form 1065", "schedules",
                             "Use a Form 1065 schedules object with mode and items only.",
                             "Give an object with mode and items only.")
            if data["mode"] != "k2k3":
                raise refuse("Form 1065", "mode",
                             "Unsupported Form 1065 schedules mode; supported mode is k2k3.",
                             "Set mode to k2k3.")
            if type(data["items"]) is not list:
                raise refuse("Form 1065", "items", "Form 1065 K-2/K-3 items must be a list.",
                             "Give items as a list.")
            items = validate_items(data["items"])
            for item in items:
                item["caption"] = caption(item["form"], item["part"], item["line"])
            print(json.dumps({"schema":"taxora/form1065-k2k3-validation/1","items":items},
                             indent=2,allow_nan=False))
            return 0  # validation only; no foreign tax credit is computed
        if args.form1065_print is not None:
            from .form1065_chain_print import build_k1_print, build_page1_print
            from .form1065_print import render_text
            data = _json_file(args.form1065_print)
            if type(data) is dict and data.get("mode") in ("schedule_l", "schedule_m1", "schedule_m2"):
                from . import form1065_schedule_print as sp
                mode = data["mode"]
                if set(data) != {"mode", "inputs"} or type(data["inputs"]) is not dict:
                    raise refuse("Form 1065", "schedule print input",
                                 "Form 1065 schedule print input needs exactly mode and inputs.",
                                 "Give exactly mode and an inputs object.")
                if mode == "schedule_l":
                    text = sp.render_schedule_l(sp.schedule_l_print(**data["inputs"]))
                elif mode == "schedule_m1":
                    text = sp.render_schedule_m1(sp.schedule_m1_print(**data["inputs"]))
                else:
                    text = sp.render_schedule_m2(sp.schedule_m2_print(**data["inputs"]))
                print(text, end="")
                return 0  # text preview only; not a fileable government copy
            if type(data) is not dict or data.get("mode") not in ("page1", "k1"):
                raise refuse("Form 1065", "mode",
                             "Form 1065 print mode must be page1, k1, schedule_l, schedule_m1 or schedule_m2.",
                             "Use page1, k1, schedule_l, schedule_m1 or schedule_m2.")
            mode = data["mode"]
            payload_key = "inputs" if mode == "page1" else "amounts"
            allowed = {"mode", payload_key, "attachments"}
            if mode == "k1":
                allowed.add("item_l")
            if set(data) - allowed or payload_key not in data:
                raise refuse("Form 1065", "print input",
                             "Form 1065 print input has missing or unknown fields.",
                             "Give the mode and its required payload, with optional attachments/item_l only.")
            model = (build_page1_print(data[payload_key], data.get("attachments"))
                     if mode == "page1" else build_k1_print(
                         data[payload_key], data.get("attachments"), item_l=data.get("item_l")))
            print(render_text(model), end="")
            return 0  # text preview only; not a fileable government copy
        if args.form1120s_print is not None:
            from .form1120s_print import (render_schedule_k_1120s,
                                          render_schedule_m1_1120s,
                                          render_schedule_m2_1120s,
                                          render_allocated_k1,
                                          render_chain_page1)
            data = _json_file(args.form1120s_print)
            if type(data) is not dict or data.get("mode") not in ("page1", "schedule-k", "schedule-m1", "schedule-m2", "allocated-k1"):
                raise refuse("Form 1120-S", "mode",
                             "Form 1120-S print mode must be page1, schedule-k, schedule-m1, schedule-m2 or allocated-k1.",
                             "Use page1, schedule-k, schedule-m1, schedule-m2 or allocated-k1.")
            mode = data["mode"]
            payload = ("allocation" if mode == "allocated-k1" else
                       "inputs" if mode == "page1" else
                       "accounts" if mode == "schedule-m2" else
                       "inputs" if mode == "schedule-m1" else "items")
            allowed = {"mode", payload, "tax_year", "entity_name", "ein"}
            if mode in ("page1", "schedule-k"):
                allowed.add("attachments")
            if mode == "schedule-m2":
                allowed.update({"aaa_pre_distribution_balance", "aaa_net_negative_adjustment"})
            if mode == "allocated-k1":
                allowed.update({"owner_id", "shareholder", "attachments", "checkboxes"})
            if set(data) - allowed or not {payload, "tax_year", "entity_name", "ein"} <= set(data):
                raise refuse("Form 1120-S", f"{mode} print input",
                             f"Form 1120-S {mode} print input has missing or unknown fields.",
                             "Give the payload, tax_year, entity_name and ein, with only the allowed optional keys.")
            if data["tax_year"] != 2025:
                raise refuse("Form 1120-S", "tax_year",
                             "Only tax year 2025 is supported for this Form 1120-S print action.",
                             "Use tax year 2025.")
            render = {"schedule-k": lambda: render_schedule_k_1120s(
                          data["items"], tax_year=data["tax_year"], entity_name=data["entity_name"],
                          ein=data["ein"], attachments=data.get("attachments")),
                      "schedule-m1": lambda: render_schedule_m1_1120s(
                          data["inputs"], tax_year=data["tax_year"], entity_name=data["entity_name"],
                          ein=data["ein"]),
                      "schedule-m2": lambda: render_schedule_m2_1120s(
                          data["accounts"], tax_year=data["tax_year"], entity_name=data["entity_name"],
                          ein=data["ein"], aaa_pre_distribution_balance=data.get("aaa_pre_distribution_balance"),
                          aaa_net_negative_adjustment=data.get("aaa_net_negative_adjustment", "0.00")),
                      "allocated-k1": lambda: render_allocated_k1(
                          data["allocation"], data["owner_id"], shareholder=data["shareholder"],
                          tax_year=data["tax_year"], entity_name=data["entity_name"], ein=data["ein"],
                          attachments=data.get("attachments"), checkboxes=data.get("checkboxes")),
                      "page1": lambda: render_chain_page1(
                          data["inputs"], entity_name=data["entity_name"], ein=data["ein"],
                          attachments=data.get("attachments"))}[mode]
            text = render()
            print(text, end="")
            return 0  # text preview only; not a fileable government copy
        if args.shareholder_basis is not None:
            from .shareholder_basis import calculate as shareholder_basis
            if not args.review_digest:
                raise refuse("Shareholder basis", "--review-digest",
                             "--review-digest is required for a reviewed shareholder basis workpaper.",
                             "Pass --review-digest with the SHA-256 digest of the reviewed JSON file.")
            result = shareholder_basis(_json_file(args.shareholder_basis), args.review_digest)
            print(json.dumps(result, indent=2, allow_nan=False))
            return 0  # review calculation only
        if args.scorp_allocation is not None:
            from .scorp_allocation import calculate as scorp_allocation
            if not args.review_digest:
                raise refuse("S-corporation allocation", "--review-digest",
                             "--review-digest is required for a reviewed S-corporation allocation.",
                             "Pass --review-digest with the SHA-256 digest of the reviewed JSON file.")
            result = scorp_allocation(_json_file(args.scorp_allocation), args.review_digest)
            print(json.dumps(result, indent=2, allow_nan=False))
            return 0  # review calculation only
        if args.corporate_return_chain is not None:
            from .corporate_chain import calculate as corporate_chain
            if not args.review_digest:
                raise refuse("Corporate return chain", "--review-digest",
                             "--review-digest is required for a reviewed corporate return chain.",
                             "Pass --review-digest with the SHA-256 digest of the reviewed JSON file.")
            result = corporate_chain(_json_file(args.corporate_return_chain), args.review_digest)
            print(json.dumps(result, indent=2, allow_nan=False))
            return 0  # review calculation only
        if args.corporate_workpaper is not None:
            from .corporate_workpapers import calculate as corporate_workpaper
            if not args.review_digest:
                raise refuse("Corporate workpaper", "--review-digest",
                             "--review-digest is required for a reviewed corporate workpaper.",
                             "Pass --review-digest with the SHA-256 digest of the reviewed JSON file.")
            result = corporate_workpaper(_json_file(args.corporate_workpaper), args.review_digest)
            print(json.dumps(result, indent=2, allow_nan=False))
            return 0  # review calculation only, including reconciliation diagnostics
        if args.employment_tax is not None:
            from .individual_payroll import calculate as calculate_employment_tax
            if not args.review_digest:
                raise refuse("Employment tax", "--review-digest",
                             "--review-digest is required for a reviewed employment-tax workpaper.",
                             "Pass --review-digest with the SHA-256 digest of the reviewed JSON file.")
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
                raise refuse("Taxora calculate", "input", "Calculation input must be a JSON object.",
                             "Give a JSON object.")
            allowed = {"tax_year", "form", "jurisdiction", "inputs", "input_sources"}
            if set(data) - allowed or not {"tax_year", "form", "inputs"} <= set(data):
                raise refuse("Taxora calculate", "fields",
                             "Use tax_year, form, inputs and optional jurisdiction/input_sources.",
                             "Use tax_year, form and inputs, with optional jurisdiction and input_sources.")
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
        if args.prepare_import is not None:
            from .integration import prepare_import
            if not args.company_id:
                raise refuse("Import proposal", "--company-id",
                             "--company-id must identify the selected entity.",
                             "Pass --company-id with the selected company's stable ID.")
            result = prepare_import(_json_file(args.prepare_import),
                expected_company_id=args.company_id, expected_tax_year=args.year)
            print(json.dumps(result, indent=2))
            return 0
        workspace = args.workspace.resolve()
        if args.preparer_window:
            from .ui.workspace import main as preparer_main
            preparer_main(str(workspace), os.environ.get("TAXORA_FORMS_DIR"))
            return 0
        if args.demo:
            from .ui import launch
            launch(workspace, demo=True)
            return 0
        from .ui.workspace import main as preparer_main     # no flags: the preparer workspace is the application
        preparer_main(str(workspace), os.environ.get("TAXORA_FORMS_DIR"))
        return 0
    except (ValueError, OSError) as exc:
        print("Taxora: " + str(exc), file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
