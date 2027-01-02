"""Headless controller behind the Taxora workspace window: clients, forms, entry values, diagnostics, printing, backup and audit.

Every action the window offers is a method here, so the whole workflow is testable without Tk. The Tk view (taxora/ui/workspace.py)
only renders these results and calls these methods.

Data: a client is one .taxora file in the workspace folder. Entry-screen values for a tax year are kept in the draft under "screens":
{form_key: {field_name: text}}; other keys in the draft are left as they are. Saving uses the draft revision, so a stale window
gets a VersionConflict instead of overwriting newer work.
Print: build_print_set from the checked forms' values and the official PDFs in the template folder; each print is recorded in the
client's audit log (who, which forms, which copy, template hashes).
Refused (ValueError): a client number already in use, a form with no entry screen, a year before 2025 (v1.0 covers 2025 only), printing
with no values, a template folder that is not set.
"""
import copy
import hashlib
from pathlib import Path

from taxora import backup as backup_mod
from taxora import entry_grids, entry_states, form6765_section_g, form_library, form_screens, print_from_calc
from taxora.diagnostics import Target, make, refuse
from taxora import encrypted_storage as enc
from taxora.print_set import build_print_set
from taxora.return_entry_screen import build_entry_screen
from taxora.return_store_client import ReturnStoreClient, is_v2_file, open_v2_client, v2_summary
from taxora.storage import ClientStore, InvalidStoreError

SUPPORTED_YEAR = 2025
PRIMARY_FOR_ENTITY = {"1040": "1040", "1065": "1065", "1120": "1120", "1120-S": "1120s", "1120S": "1120s"}
# Niche forms that can head a print set without a client return in it.
STANDALONE_RETURNS = frozenset("""1041 1041es 1041n 1041qft 1041t 706 706a 706gsd 706gsd1 706gst 706na 706qdt 709 709na 4768 8892 990
990ez 990pf 990t 8868 8282 1040nr 8840 8854 8804 8082 8978 1120nd 1120pol 1120sf 172 1040ss 1042 1120c 8843 1040s 1040x 1120x 1120f 1120l 1120pc 1120rei 1120ric 1120fsc 1120icd 4720 5227""".split())
ENTITY_TYPES = ("1040", "1065", "1120", "1120-S")


def _filename(number):
    return "client-" + hashlib.sha256(number.strip().casefold().encode("utf-8")).hexdigest()[:24] + ".taxora"


def _same_amount(a, b):
    try:
        return entry_grids.number(a) == entry_grids.number(b)
    except ValueError:
        return False


def _grid_page(form, line):
    """Check boxes and text boxes restart their numbers on each page; Schedule D's questions are on page 2."""
    return "-p2" if form == "1040sd" and line.startswith("cb") else "-p1"


class Workspace:
    def __init__(self, folder, *, template_dir=None, preparer="", backup_key=None):
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)
        self.template_dir = Path(template_dir) if template_dir else None   # None: the workspace's own Form Library folder
        self.preparer = preparer.strip()
        self.backup_key = backup_key
        self.store = None
        self.year = SUPPORTED_YEAR
        self._draft = None
        self._revision = 0
        self.dirty = False
        if self.template_dir is None and not (self.folder / "Form Library").exists():
            form_library.ensure_from_bundle(self.folder / "Form Library", form_library.BUNDLED)   # first run: the installer's PDFs

    # ---- clients ----
    def clients(self):
        rows, problems = [], []
        for path in sorted(self.folder.glob("*.taxora")):
            try:
                if enc.is_password_encrypted(path):      # nothing inside can be read without the password
                    rows.append({"path": str(path), "number": "", "code": "", "name": path.name, "entity": "",
                                 "years": [], "real_data": None, "encrypted": True})
                    continue
                if is_v2_file(path):
                    client, returns = v2_summary(path)
                    years = sorted({item["tax_year"] for item in returns})
                    rows.append({"path": str(path), "number": client["client_number"], "code": client["client_code"],
                                 "name": client["display_name"], "entity": client["entity_type"], "years": years,
                                 "real_data": not client["synthetic"], "encrypted": False, "storage": "v2",
                                 "returns": returns})
                    continue
                with ClientStore(path) as s:
                    c = s.client
                    rows.append({"path": str(path), "number": c["client_number"], "code": c["client_code"], "name": c["display_name"],
                                 "entity": c["entity_type"], "years": s.list_years(), "real_data": not c["synthetic"], "encrypted": False})
            except (InvalidStoreError, OSError) as exc:
                problems.append({"path": str(path), "problem": str(exc)})
        rows.sort(key=lambda r: r["number"].casefold())
        return rows, problems

    def create_client(self, *, number, code, name, entity, real_data=False):
        if entity not in ENTITY_TYPES:
            raise refuse("Client file", "Return type", f"Entity must be one of {ENTITY_TYPES}.",
                         "Choose a return type from the list.")
        path = self.folder / _filename(number)
        if path.exists():
            raise refuse("Client file", "Client number", f"Client number {number!r} is already in use.",
                         "Open the existing client or enter a different client number.")
        ClientStore.create(path, client_number=number, client_code=code, display_name=name, entity_type=entity,
                           synthetic=not real_data, acknowledge_unencrypted=bool(real_data)).close()
        if self.preparer:
            with ClientStore(path) as s:
                s.update_client(preparer=self.preparer)
        return str(path)

    def open_client(self, path, password=None, *, return_id=None):
        """Open a client file; an encrypted one needs its password. Nothing is closed if the open fails.

        A schema-v2 file opens one synthetic return for the workspace tax year; when the file has
        more than one return for that year, pass return_id. The password is not kept by the
        workspace; the open encrypted store holds it in memory until it is closed.
        """
        if enc.is_password_encrypted(path):
            if not password:
                raise refuse("Client file", "Password", "This client file is encrypted; enter its password to open it.",
                             "Type the client file password and open it again.")
            store = enc.EncryptedClientStore.open_with_password(path, password)
        elif is_v2_file(path):
            if password:
                raise refuse("Client file", "Password", "Version 2 files are not encrypted; do not enter a password.",
                             "Open the version 2 file without a password.")
            store = open_v2_client(path, year=self.year, return_id=return_id)
        else:
            store = ClientStore(path)
        try:
            self.close()
        except BaseException:
            if store is not None and hasattr(store, "close"):
                store.close()
            raise
        self.store = store
        self._load_year(self.year)
        return self.store.client

    @property
    def encrypted(self):
        return isinstance(self.store, enc.EncryptedClientStore)

    @property
    def v2(self):
        """True when the open client is one return instance in a schema-v2 file."""
        return isinstance(self.store, ReturnStoreClient)

    # ---- schema v2 (synthetic development data only) ----
    def migrate_to_v2(self, destination):
        """Make a separate verified schema-v2 copy of the open synthetic v1 client; the source stays unchanged.

        Refused for encrypted clients, real-data clients, a client already in schema v2, unsaved
        changes and an existing destination. No automatic cutover: open the candidate from Clients.
        """
        store = self._need_store()
        if isinstance(store, ReturnStoreClient):
            raise refuse("Client file", "Version 2", "This client is already a version 2 file.",
                         "Make a version 2 copy from an open version 1 client.")
        if self.encrypted:
            raise refuse("Client file", "Version 2",
                         "Schema version 2 is for synthetic development data only and is not encrypted; "
                         "close this encrypted client and use an unencrypted synthetic client.",
                         "Open an unencrypted synthetic client, then make the version 2 copy.")
        if not store.client.get("synthetic"):
            raise refuse("Client file", "Version 2",
                         "Schema version 2 is for synthetic development data only; this client holds real data.",
                         "Use a synthetic client for version 2; keep real clients in version 1.")
        if self.dirty:
            raise refuse("Client file", "Version 2",
                         "Save or discard the unsaved changes before making a version 2 copy.",
                         "Save the client, then make the version 2 copy again.")
        if not store.list_years():
            raise refuse("Client file", "Version 2",
                         "This client has no saved draft yet; a version 2 copy would have no return to open.",
                         "Save the client once, then make the version 2 copy.")
        source = Path(store.path).resolve()
        target = Path(destination).expanduser().resolve()
        if target.suffix.lower() != ".taxora":
            raise refuse("Client file", "Version 2", "Client files must use the .taxora extension.",
                         "Choose a destination that ends in .taxora.")
        if target == source:
            raise refuse("Client file", "Version 2", "The version 2 copy must be a new file, not the open client.",
                         "Choose a different file name.")
        if target.exists():
            raise refuse("Client file", "Version 2", f"{target.name} already exists; existing files are never replaced.",
                         "Choose a new file name for the version 2 copy.")
        from taxora.return_migration import assert_source_unchanged, migrate_v1
        candidate = None
        try:
            candidate = migrate_v1(source, target)
            check = assert_source_unchanged(candidate, source)
            returns = candidate.list_returns()
            summary = {
                "destination": str(target),
                "source": str(source),
                "returns": [{"return_id": item["return_id"],
                             "tax_year": item["identity"]["tax_year"],
                             "revision": item["revision"]} for item in returns],
                "source_unchanged": check["unchanged"],
                "source_fingerprint": check["source_fingerprint"],
                "checked_at": check["checked_at"],
                "cutover": False,
            }
        except BaseException as exc:
            if candidate is not None:
                candidate.close()
            target.unlink(missing_ok=True)
            if isinstance(exc, ValueError):
                raise refuse("Client file", "Version 2", f"Could not make the version 2 copy: {exc}",
                             "Check that the client is a valid synthetic version 1 file and try again.") from None
            raise
        finally:
            if candidate is not None:
                candidate.close()
        return summary

    def persist(self):
        """Write an open encrypted client to disk now (a plain client is already on disk)."""
        if self.encrypted:
            self.store.persist()

    def encrypt_client(self, path, password):
        """Replace an unencrypted client file with a password-encrypted one under the same name.

        The copy is verified before the original is deleted (ordinary delete, not a secure wipe).
        """
        path = Path(path).resolve()
        if self.store is not None and Path(self.store.path) == path:
            raise refuse("Client file", "Encryption", "Close this client before encrypting it.",
                         "Open another client or close this one, then encrypt the file.")
        staged = path.with_name(path.stem + "-encrypted.taxora")
        if staged.exists():
            raise refuse("Client file", "Encryption", f"{staged.name} already exists; open or remove it first.",
                         "Open or remove the staged encrypted file, then encrypt the client again.")
        try:
            enc.migrate_to_encrypted(path, staged, password, remove_original=True)
        except BaseException:
            if path.exists():
                staged.unlink(missing_ok=True)
            raise
        staged.replace(path)
        return str(path)

    def _closed_path(self, path):
        path = Path(path).resolve()
        if self.store is not None and Path(self.store.path) == path:
            raise refuse("Client file", "Password", "Close this client before changing its password.",
                         "Open another client or close this one, then change the password.")
        return path

    def change_password(self, path, current_password, new_password):
        return str(enc.change_password_file(self._closed_path(path), current_password, new_password,
                                            actor=self.preparer or "unknown"))

    def remove_password(self, path, password):
        """Turn an encrypted client back into an unencrypted file."""
        return str(enc.remove_password_file(self._closed_path(path), password, actor=self.preparer or "unknown"))

    def close(self):
        if self.store is not None:
            self.store.close()
        self.store, self._draft, self._revision, self.dirty = None, None, 0, False

    def _need_store(self):
        if self.store is None:
            raise refuse("Clients", "Open client", "Open a client first.",
                         "Open or create a client under Clients.")
        return self.store

    # ---- year and draft ----
    def set_year(self, year):
        if year != SUPPORTED_YEAR:
            raise refuse("Return", "Tax year", f"Version 1.0 covers tax year {SUPPORTED_YEAR} only.",
                         f"Use tax year {SUPPORTED_YEAR}.")
        self.year = year
        if self.store is not None:
            self._load_year(year)

    def _load_year(self, year):
        snap = self._need_store().get_draft(year)
        if snap is None:
            self._draft, self._revision = {}, 0
        else:
            self._draft, self._revision = dict(snap["data"]), snap["revision"]
        self._draft.setdefault("screens", {})
        self.dirty = False

    def values(self, form):
        self._need_store()
        return dict(self._draft["screens"].get(form, {}))

    def set_value(self, form, name, text):
        self._need_store()
        if form not in form_screens.available_forms():
            raise refuse(str(form), "Form", f"{form} has no entry screen.",
                         "Choose a form listed on the Forms screen.")
        if not name.startswith(f"{form}:p"):
            raise refuse(str(form), str(name), f"{name!r} is not a field of {form}.",
                         "Use a field name of this form, such as 1040:p1:1a.")
        screens = self._draft["screens"].setdefault(form, {})
        text = (text or "").strip()
        if text:
            screens[name] = text
        else:
            screens.pop(name, None)
        self.dirty = True

    def state_entries(self, key):
        """The saved boxes of one state form ({box: text}) for the open client and year."""
        self._need_store()
        return dict(self._draft.get("state_returns", {}).get(key, {}))

    def set_state_entries(self, key, entries):
        """Keep the boxes typed on a state form in the client file (written on the next save or autosave)."""
        self._need_store()
        if self.year != 2025:
            raise refuse(str(key), "Tax year", "State workpapers require tax year 2025.",
                         "Select the matching 2025 client return.")
        kept = entry_states.entered(key, entries)
        if kept == self.state_entries(key):
            return
        returns = dict(self._draft.get("state_returns", {}))
        returns.pop(key, None)
        if kept:
            returns[key] = kept
        self._draft["state_returns"] = returns
        self.dirty = True

    def apply_calculation(self, form, result, *, page=None, nested=None):
        """Put a calculation module's result on the form's entry screen (taxora.print_from_calc); returns the result keys that were not printed.

        Existing values on the lines the result covers are replaced; lines it does not cover keep what the preparer typed.
        """
        self._need_store()
        values, unmapped = print_from_calc.entry_values(form, result, page=page, nested=nested)
        for name, text in values.items():
            self.set_value(form, name, text)
        return unmapped

    def calculate(self, form, answers, *, reviewed):
        """Run the form's connected calculation (taxora.form_calcs) on the screen values; returns the unprinted result keys.

        A refusal (ValueError) from the calculation leaves the screen unchanged. A blank entry line is left blank rather
        than filled with 0.00.
        """
        from taxora import form_calcs
        entered = self.values(form)
        result, page = form_calcs.run(form, entered, answers, reviewed=reviewed)
        values, unmapped = print_from_calc.entry_values(form, result, page=page)
        for name, text in values.items():
            if not (text == "0.00" and name.rsplit(":", 1)[1] in form_calcs.CALCS[form].entry and name not in entered):
                self.set_value(form, name, text)
        return unmapped

    def import_8949_csv(self, text, name, ssn, *, reviewed):
        """Form 8949 transactions from CSV text (columns: box, description, acquired, sold, proceeds, cost, adjustment, code).

        The preparer must confirm review (reviewed=True); rows are never marked reviewed on their own.
        Returns the number of sheet pages created.
        """
        import csv
        import io
        from .form8949_print import sheets
        if reviewed is not True:
            raise refuse("Form 8949", "Review",
                         "Confirm that every Form 8949 row has been reviewed before importing.",
                         "Review every row, then import with review confirmed.")
        reader = csv.DictReader(io.StringIO(text))
        need = ["box", "description", "acquired", "sold", "proceeds", "cost", "adjustment", "code"]
        if reader.fieldnames is None or [c.strip() for c in reader.fieldnames] != need:
            raise refuse("Form 8949", "CSV header",
                         "The CSV header must be exactly: " + ", ".join(need),
                         "Use the CSV columns box, description, acquired, sold, proceeds, cost, adjustment, code.")
        rows = [{**{k.strip(): (v or "").strip() for k, v in r.items()}, "reviewed": True} for r in reader]
        for r in rows:
            r["adjustment"] = r["adjustment"] or "0.00"
        pages = sheets(rows, name, ssn)
        self.set_print_instances("8949", pages)
        return len(pages)

    def set_print_instances(self, form, instances):
        """Forms printed more than once (Form 8949 continuation sheets, one Schedule K-1 per partner): a list of {(page, line): text}.

        Used instead of the screen values when the form is printed. Passing [] removes them.
        """
        self._need_store()
        if form not in form_screens.TITLES:
            raise refuse(str(form), "Form", f"Unknown form {form!r}.",
                         "Choose one of the forms that have a field map.")
        stored = [{f"{page}:{line}": text for (page, line), text in inst.items()} for inst in instances]
        bucket = self._draft.setdefault("instances", {})
        if stored:
            bucket[form] = stored
        else:
            bucket.pop(form, None)
        self.dirty = True

    def set_k1_from_allocation(self, result, *, reviewed, partners=None, headers=None, item_l=None):
        """One Schedule K-1 (Form 1065) per partner from a reviewed partnership allocation workpaper; returns how many.

        Refused unless reviewed=True (the preparer has checked each partner's boxes). See taxora.k1_print for the boxes built and the refusals.
        """
        if reviewed is not True:
            raise refuse("Schedule K-1 (Form 1065)", "Review",
                         "Review every partner's K-1 amounts before loading them for printing.",
                         "Review every partner's amounts, then load them with review confirmed.")
        from taxora.k1_print import k1_instances
        instances = k1_instances(result, partners, headers, item_l)
        self.set_print_instances("1065sk1", instances)
        return len(instances)

    def set_scorp_k1_from_allocation(self, result, *, reviewed, shareholders=None, headers=None):
        """One Schedule K-1 (Form 1120-S) per shareholder from a reviewed S-corporation allocation workpaper; returns how many.

        Refused unless reviewed=True. See taxora.k1_print.scorp_k1_instances for the boxes built and the refusals.
        """
        if reviewed is not True:
            raise refuse("Schedule K-1 (Form 1120-S)", "Review",
                         "Review every shareholder's K-1 amounts before loading them for printing.",
                         "Review every shareholder's amounts, then load them with review confirmed.")
        from taxora.k1_print import scorp_k1_instances
        instances = scorp_k1_instances(result, shareholders, headers)
        self.set_print_instances("1120ssk", instances)
        return len(instances)

    # ---- tax year 2026 entry screens (taxora.screens_2026) ----
    def entries_2026(self, key):
        """The saved boxes of one 2026 screen ({box: text}) for the open client."""
        snap = self._need_store().get_draft(2026)
        return dict(snap["data"].get("screens_2026", {}).get(key, {})) if snap else {}

    def save_entries_2026(self, key, entries):
        """Save one 2026 screen in the client file now and return the 2026 revision.

        The 2026 screens are their own tax-year draft, so they never change the 2025 return or its revisions.
        """
        store = self._need_store()
        from . import screens_2026
        kept = screens_2026.entered(key, entries)
        snap = store.get_draft(2026)
        data, revision = (copy.deepcopy(snap["data"]), snap["revision"]) if snap else ({}, 0)
        screens = data.setdefault("screens_2026", {})
        if kept != screens.get(key, {}):
            screens.pop(key, None)
            if kept:
                screens[key] = kept
            revision = store.save_draft(2026, data, expected_revision=revision)["revision"]
        self.persist()       # also retries a write that failed the last time
        return revision

    def print_instances(self, form):
        self._need_store()
        out = []
        for inst in self._draft.get("instances", {}).get(form, []):
            out.append({(int(k.split(":", 1)[0]), k.split(":", 1)[1]): v for k, v in inst.items()})
        return out

    def browser_draft(self):
        """A copy of the in-memory return for the automatic browser draft, without a saved revision."""
        self._need_store()
        return copy.deepcopy(self._draft)

    def browser_restore(self, data):
        """Put an automatic browser draft's in-memory return back as unsaved changes."""
        self._need_store()
        if not isinstance(data, dict):
            raise refuse("Client file", "Draft", "The draft data is not a return.", "Discard the draft or start again.")
        self._draft = copy.deepcopy(data)
        self.dirty = True

    def save(self):
        store = self._need_store()
        if not self.dirty:
            return self._revision
        snap = store.save_draft(self.year, self._draft, expected_revision=self._revision)
        self._revision = snap["revision"]
        self.persist()       # if this fails the workspace stays marked unsaved
        self.dirty = False
        return self._revision

    # ---- forms and screens ----
    def forms(self):
        self._need_store()
        out = []
        for key in form_screens.available_forms():
            entered = len(self._draft["screens"].get(key, {}))
            entered += sum(len(inst) for inst in self._draft.get("instances", {}).get(key, []))
            if key == "6765":
                entered += len(self._draft.get("section_g", {}).get("components", []))
            out.append({"form": key, "title": form_screens.TITLES[key], "entered": entered})
        return out

    # ---- spreadsheet entry (taxora.entry_grids) ----
    def grids_available(self):
        """The grids are for a 2025 Form 1040 client."""
        return self.store is not None and self.year == SUPPORTED_YEAR and self.store.client["entity_type"] == "1040"

    def grid_rows(self, key):
        self._need_store()
        return [dict(r) for r in self._draft.get("grids", {}).get(key, [])]

    def set_grid(self, key, rows):
        """Store one grid and put every grid's totals on the return again. Returns entry_grids.Result."""
        self._need_store()
        if not self.grids_available():
            raise refuse("Spreadsheet entry", "Return type", "These entry grids are for a 2025 Form 1040 client.",
                         "Open a 2025 Form 1040 client to use the entry grids.")
        rows = entry_grids.clean_rows(key, rows)
        grids = dict(self._draft.get("grids", {}))
        if grids.get(key, []) != rows:
            if rows:
                grids[key] = rows
            else:
                grids.pop(key, None)
            self._draft["grids"] = grids
            self.dirty = True
        return self.apply_grids()

    def apply_grids(self):
        """Fill the screens from the grids. A value the preparer typed is never replaced; the difference is noted instead.

        "grid_values" records what the grids wrote, so a later change can replace or remove it.
        """
        self._need_store()
        before = self._draft.get("grid_values", {})
        typed = {("client", "name"): self.store.client["display_name"]}
        for form, screen in self._draft["screens"].items():
            for name, text in screen.items():
                if before.get(name) != text:
                    typed[(form, name.split(":", 2)[2] if name.startswith(f"{form}:p1:") else name)] = text
                    if form == "1040sd":
                        typed[(form, name.split(":", 2)[2])] = text
        result = entry_grids.compute(self._draft.get("grids", {}), typed)
        written = {}
        for (form, line), text in result.values.items():
            name = self._grid_field(form, line)
            now = self._draft["screens"].get(form, {}).get(name)
            if now is not None and now != before.get(name) and not _same_amount(now, text):
                for key, share in result.routed.items():
                    if (form, line) in share:
                        result.notes[key].append(entry_grids.Note(-1, "", f"{form_screens.TITLES[form]} line {line} has {now} typed on "
                                                 f"its screen. The grids total {text}. The typed entry was kept; clear it to use "
                                                 "the total.", "check"))
                continue
            if now is None or now == before.get(name):
                if now != text:
                    self.set_value(form, name, text)
                written[name] = text
        for name, text in before.items():
            form = name.split(":", 1)[0]
            if name not in written and self._draft["screens"].get(form, {}).get(name) == text:
                self.set_value(form, name, "")
        if result.instances.get("8949"):
            self.set_print_instances("8949", result.instances["8949"])
        elif self._draft.get("grid_sheets"):
            self.set_print_instances("8949", [])
        if bool(result.instances.get("8949")) != bool(self._draft.get("grid_sheets")):
            self._draft["grid_sheets"] = bool(result.instances.get("8949"))
        extra = {form: [{f"{page}:{line}": text for (page, line), text in sheet.items()} for sheet in more if sheet]
                 for form, more in result.extra.items()}
        extra = {form: more for form, more in extra.items() if more}
        if extra != self._draft.get("extra_sheets", {}):
            self._draft["extra_sheets"] = extra
            self.dirty = True
        if written != before:
            self._draft["grid_values"] = written
            self.dirty = True
        before_state = self._draft.get("grid_state_values", {})
        state_entries = result.state_wages.get("entries", {}) if result.state_wages else {}
        state_written = {}
        for key in sorted(set(before_state) | set(state_entries)):
            current = self.state_entries(key)
            previous = before_state.get(key, {})
            merged = {k: v for k, v in current.items() if not (k in previous and previous[k] == v)}
            fresh = state_entries.get(key, {})
            for name, text in fresh.items():
                if name in merged and not _same_amount(merged[name], text):      # typed by the preparer: keep it, say so
                    result.notes["w2"].append(entry_grids.Note(-1, "states", f"{key} {name} has {merged[name]} typed on its "
                                              f"screen. The grids total {text}. The typed entry was kept; clear it to use the "
                                              "total.", "check"))
                else:
                    merged[name] = text
            if merged != current:
                self.set_state_entries(key, merged)
            after = self.state_entries(key)
            kept = {k: v for k, v in fresh.items() if after.get(k) == v}
            if kept:
                state_written[key] = kept
        if state_written != before_state:
            self._draft["grid_state_values"] = state_written
            self.dirty = True
        return result

    @staticmethod
    def _grid_field(form, line):
        if line.startswith("p2:"):
            return form_screens.field_name(form, 2, line[3:])
        page = next(int(s.key.rsplit("-p", 1)[1]) for s in form_screens.sections_for(form) for f in s.fields
                    if f.line == line and (line[0] not in "cw" or s.key.endswith(_grid_page(form, line))))
        return form_screens.field_name(form, page, line)

    # ---- Form 6765 Section G (pages 3-4) ----
    def section_g_inputs(self):
        self._need_store()
        return dict(self._draft.get("section_g", {}))

    def set_section_g(self, inputs):
        """Store the reviewed Section G entries and return the computed rows and lines 42-48. None removes them.

        Only the entries are stored; the form values are recomputed at print time.
        """
        self._need_store()
        if inputs is None:
            self.dirty = self._draft.pop("section_g", None) is not None or self.dirty
            return None
        result = form6765_section_g.section_g(**inputs)
        self._draft["section_g"] = dict(inputs)
        self.dirty = True
        return result

    def _with_section_g(self, values):
        """Form 6765 screen values plus the computed Section G cells; a typed line that disagrees is refused."""
        inputs = self._draft.get("section_g")
        if not inputs:
            return values
        computed = form6765_section_g.section_g(**inputs)["print_values"]
        for (page, line), text in computed.items():
            typed = values.get((page, line))
            if typed is not None and typed != text:
                raise refuse("Form 6765", str(line),
                             f"Form 6765 line {line} is typed as {typed} but Section G computes {text}.",
                             "Clear the typed line or correct the components.")
        return {**values, **computed}

    def screen(self, form):
        self._need_store()
        return build_entry_screen(self.values(form), tax_year=self.year, sections=form_screens.sections_for(form))

    # ---- diagnostics ----
    def review_resident(self, key, federal_inputs, names):
        """Preview reviewed 1040 links on this saved state draft. No client writes."""
        self._need_store()
        from taxora.review_return import review
        draft = self.state_entries(key)
        if self.year != 2025 or self.store.client["entity_type"] != "1040" or not draft:
            raise refuse(str(key), "Draft", "A 2025 state draft is required.",
                         "Open a matching 2025 individual return and enter the state inputs.")
        return review({"tax_year": self.year, "federal": federal_inputs,
                       "state_returns": {key: draft}, "resident_links": {key: names}})

    def review_linked_individual(self, federal_inputs, *, state_keys=(), resident_links=None, w2_only=None):
        """Read-only recalculation on selected 2025 state drafts, using this client's federal inputs."""
        store = self._need_store()
        if self.year != 2025 or store.client["entity_type"] != "1040":
            raise refuse("Form 1040", "Client", "Linked review requires an individual 2025 draft.",
                         "Open a matching individual return for 2025.")
        keys = list(state_keys)
        selected = {key:self.state_entries(key) for key in keys}
        if len(selected) != len(keys) or any(not values for values in selected.values()):
            raise refuse("State returns", "Draft", "Duplicate or missing state draft.",
                         "Choose distinct state drafts for the current client.")
        from .review_return import review
        request = {"tax_year":2025,"federal":federal_inputs,"state_returns":selected}
        if resident_links is not None:
            request["resident_links"] = resident_links
        if w2_only is not None:
            request["w2_only"] = w2_only
        return review(request)

    def state_review_packet(self, keys):
        """Render selected in-memory state drafts. No autosave or changes to client data."""
        from .supplement_review import review_supplement, review_pdf
        self._need_store()
        names = list(keys)
        if not names or len(names) != len(set(names)):
            raise refuse("State returns", "Selection", "Empty or duplicate selection.",
                         "Choose distinct state drafts.")
        inputs = {key: self.state_entries(key) for key in names}
        report = review_supplement({"tax_year": self.year, "form": "state-packet",
                                    "reviewed_scope": True, "inputs": inputs})
        return report["status"], review_pdf(report)

    def state_workpapers(self):
        """Recompute all open state drafts without changing the file or the process switch."""
        self._need_store()
        return entry_states.review_saved(self._draft.get("state_returns", {}), self.year)

    def diagnostics(self, *, include_states=True):
        """Entry problems for every form with values, as panel diagnostics that jump to the field."""
        self._need_store()
        found = []
        for form in self._draft["screens"]:
            for d in self.screen(form).diagnostics:
                found.append(make("blocker", d.form, d.line, d.message, d.fix, Target(form, d.field)))
        if include_states:
            for record in self.state_workpapers().values():
                found.extend(record["diagnostics"])
        return found

    # ---- printing ----
    def primary_form(self):
        return PRIMARY_FOR_ENTITY[self._need_store().client["entity_type"]]

    # ---- form library (blank official PDFs) ----
    @property
    def library_dir(self):
        return self.template_dir if self.template_dir is not None else self.folder / "Form Library"

    def library_status(self):
        return form_library.status(self.library_dir, self.year)

    def import_library(self, paths):
        return form_library.import_files(paths, self.library_dir, self.year)

    def download_library(self):
        return form_library.download_missing(self.library_dir, self.year)

    def sheets(self, form):
        """Every sheet of a form as {(page, line): text}, as it prints now."""
        if self.print_instances(form):
            return self.print_instances(form)
        vals = form_screens.print_values(form, self.values(form))
        if form == "6765":
            vals = self._with_section_g(vals)
        if not vals:
            return []
        # More properties, K-1s or activities than one sheet holds print on further sheets (taxora.entry_grids).
        return [vals] + [{(int(k.split(":", 1)[0]), k.split(":", 1)[1]): v for k, v in sheet.items()}
                         for sheet in self._draft.get("extra_sheets", {}).get(form, [])]

    def print_set(self, forms, *, copy="client", output=None):
        store = self._need_store()
        primary = self.primary_form()
        chosen = {}
        for form in forms:
            sheets = self.sheets(form)
            if sheets:
                chosen[form] = sheets
        if not chosen:
            raise refuse("Print", "Forms", "Nothing to print: no values are entered on the chosen forms.",
                         "Enter values on at least one form, then print again.")
        if primary not in chosen and all(f in form_screens.NICHE_TITLES for f in chosen):
            # A niche return (1041, 706, 990, 8840 ...) is filed on its own; its schedules print behind it.
            primary = next((f for f in chosen if f in STANDALONE_RETURNS), primary)
        if primary not in chosen:
            raise refuse("Print", "Primary return",
                         f"Enter values on the primary return ({form_screens.TITLES[primary]}) before printing.",
                         "Enter values on the primary return, then print again.")
        absent = [f for f in chosen if form_library.status(self.library_dir, self.year).get(f) not in (None, "ok")]
        if absent:
            raise refuse("Print", "Form library",
                         "The blank official PDF is missing or is a different revision for: " + ", ".join(sorted(absent)) +
                         ". Open Settings and import or download the form library.",
                         "Open Settings and import or download the form library.")
        # Only federal forms are present in this print set. State review blockers
        # stay visible in the diagnostic panel without preventing a federal review.
        problems = self.diagnostics(include_states=False)
        if problems:
            raise refuse("Print", "Entry problems",
                         f"Fix {len(problems)} entry problem(s) first; the first is {problems[0].text()}",
                         "Fix the listed entry problems, then print again.")
        pdf, manifest = build_print_set(primary, chosen, self.library_dir, copy=copy, year=self.year)
        if output is not None:
            Path(output).write_bytes(pdf)
        store.record_audit(store.client["preparer"] or self.preparer or "unknown", "print",
                           f"{copy} copy of {','.join(f['form'] for f in manifest['forms'])}, {manifest['pages']} pages")
        self.persist()
        return pdf, manifest

    # ---- backup, restore and audit ----
    def backup(self, destination):
        """Encrypted client: password backup under the client's password. Plain client: backup under the key file."""
        store = self._need_store()
        if isinstance(store, ReturnStoreClient):
            path = store.backup(destination)
            manifest = {"format": "taxora-return-store-v2", "path": str(path), "bytes": Path(path).stat().st_size}
            store.record_audit(store.client["preparer"] or self.preparer or "unknown", "backup", Path(destination).name)
            return manifest
        if self.encrypted:
            manifest = store.backup_encrypted_with_password(destination)
        else:
            if self.backup_key is None:
                raise refuse("Backup", "Backup key", "Set a backup key before making a backup.",
                             "Set a backup key in Settings, then make the backup.")
            manifest = backup_mod.backup_store(store, destination, self.backup_key)
        store.record_audit(store.client["preparer"] or self.preparer or "unknown", "backup", Path(destination).name)
        self.persist()
        return manifest

    def restore(self, archive, *, overwrite=False, password=None):
        if is_v2_file(archive):
            raise refuse("Backup", "Restore",
                         "This is a version 2 client file, not a backup archive. Open a copy of it directly instead.",
                         "Open the version 2 file from Clients, or import it into the workspace folder.")
        protected = enc.is_password_backup(archive)
        if protected and not password:
            raise refuse("Backup", "Restore",
                         "This backup is encrypted with a password; enter it to restore.",
                         "Type the backup password, then restore again.")
        if not protected and self.backup_key is None:
            raise refuse("Backup", "Backup key", "Set the backup key before restoring.",
                         "Set the backup key that matches the backup, then restore again.")
        actor = self.preparer or "unknown"
        # restore into a new client file named from the archived client number
        staged = self.folder / ("restore-" + hashlib.sha256(Path(archive).read_bytes()).hexdigest()[:12] + ".taxora")
        if protected:
            enc.restore_password_backup(archive, staged, password, actor=actor)
            opened = enc.EncryptedClientStore.open_with_password(staged, password)
        else:
            backup_mod.restore_store(archive, staged, self.backup_key, actor=actor)
            opened = ClientStore(staged)
        with opened as s:
            number = s.client["client_number"]
        final = self.folder / _filename(number)
        if final.exists() and not overwrite:
            staged.unlink()
            raise refuse("Backup", "Restore",
                         f"Client {number!r} already exists; restore again with overwrite to replace it.",
                         "Restore again with overwrite, or remove the existing client file first.")
        if self.store is not None and Path(self.store.path) == final.resolve():
            staged.unlink()
            raise refuse("Backup", "Restore",
                         f"Client {number!r} is open; open another client or restart before replacing it.",
                         "Open another client, or restart Taxora, then restore again.")
        staged.replace(final)
        return str(final)

    def audit(self):
        return self._need_store().audit_entries()

    # ---- saved revisions ----
    def revisions(self):
        """Saved draft revisions of the open client for this year, oldest first."""
        self._need_store()
        return [dict(row) for row in self.store.revision_history(self.year)]

    def restore_revision(self, revision):
        """Restore an older saved revision as a new revision. Earlier revisions stay in the file."""
        self._need_store()
        if self.dirty:
            raise refuse("History", "Restore", "Save or discard the unsaved changes before restoring an older revision.",
                         "Save the changes, then restore the revision again.")
        try:
            chosen = int(revision)
            snap = self.store.restore_revision(self.year, chosen, expected_revision=self._revision)
        except ValueError as exc:
            raise refuse("History", str(revision), str(exc),
                         "Choose a revision number from the saved revision list.") from None
        self._revision = snap["revision"]
        self._draft = dict(snap["data"])
        self._draft.setdefault("screens", {})
        self.dirty = False
        self.persist()
        return {"revision": snap["revision"], "restored_from": chosen}

    # ---- prior-year opening record ----
    def prior_year_opening(self):
        """The kept prior-year opening record, or None. It is never posted to the return."""
        self._need_store()
        opening = self._draft.get("prior_year_opening")
        return dict(opening) if isinstance(opening, dict) and opening else None

    def import_prior_year(self, prior, *, replace=False):
        """Validate a prior-year return package for the year before this one and keep it as an unposted opening record.

        Only prior-year facts and explicit carryforward origins are kept; nothing is written to current-year amounts.
        """
        store = self._need_store()
        from taxora.prior_year_rollover import roll_forward
        if self._draft.get("prior_year_opening") and replace is not True:
            raise refuse("Prior-year rollover", "Opening record",
                         "A prior-year opening record is already kept for this client.",
                         "Confirm replace to replace the existing opening record.")
        try:
            opening = roll_forward(prior, expected_client_id=store.client["client_number"],
                                   expected_prior_year=self.year - 1)
        except ValueError as exc:
            raise refuse("Prior-year rollover", str(self.year - 1), str(exc),
                         "Check that the prior-year return package belongs to this client and to the prior year, "
                         "then import it again.") from None
        self._draft["prior_year_opening"] = opening
        self.dirty = True
        self.save()
        store.record_audit(store.client["preparer"] or self.preparer or "unknown", "prior_year_rollover",
                           f"{opening['prior_tax_year']} to {opening['tax_year']} input digest "
                           f"{opening['source']['input_digest'][:12]}")
        self.persist()
        return opening
