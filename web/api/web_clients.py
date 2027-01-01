"""Clients and entry screens for the web app, on the desktop Workspace. Client files are only ever the desktop's
password-encrypted .taxora containers; a plaintext client file is never kept."""
import base64
import binascii
import hashlib
import json
import secrets
import shutil
from datetime import datetime, timezone
from pathlib import Path

from taxora import backup
from taxora import encrypted_storage as enc
from taxora import form_calcs, form_capabilities, form_screens, workspace
from taxora.diagnostics import refuse
from taxora.form1040_from_data import form1040_from_data
from taxora_web import method

ROOT = Path("/home/pyodide/clients")   # held in memory; the page copies each encrypted file into IndexedDB
INBOX = Path("/tmp/inbox")
SESSION = Path("/tmp/session")   # one-person web flow working file; only an encrypted draft is kept in browser storage
OUTBOX = Path("/tmp/outbox")
_session_password = None
FORMS = Path("/tmp/forms2025")
MIN_PASSWORD = 8
_ws = None
# Optional browser recovery copy (BUG-015): the session SQLite bytes are sealed with a random
# data key; only that key is wrapped with the user's recovery password. Both values stay in the
# browser's IndexedDB; neither is ever written to a client file.
_recovery_key = None
_recovery_wrapped = None
RECOVERY_VERSION = 1
DRAFT_VERSION = 1


def _stamp():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def ws():
    global _ws
    if _ws is None:
        FORMS.mkdir(parents=True, exist_ok=True)
        _ws = workspace.Workspace(ROOT, template_dir=FORMS)
    return _ws


def _new_password(password):
    if not isinstance(password, str) or len(password) < MIN_PASSWORD:
        raise refuse("Client file", "Password",
                     f"Use a password of at least {MIN_PASSWORD} characters. A lost password cannot be recovered.",
                     f"Type a password with at least {MIN_PASSWORD} characters.")


def _path(name):
    if not isinstance(name, str) or Path(name).name != name or not name.endswith(".taxora"):
        raise refuse("Client file", "File name", "That is not a client file.",
                     "Choose a Taxora client file that ends in .taxora.")
    path = ROOT / name
    if not path.is_file():
        raise refuse("Client file", "File name", "That client file is not on this device.",
                     "Import the client file, then open it again.")
    return path


def _current():
    store = ws().store
    if store is None:
        raise refuse("Clients", "Open client", "Unlock a client first.",
                     "Open a saved client or start a return.")
    return store


def _summary():
    store = ws().store
    if store is None:
        return None
    client = store.client
    return {"file": Path(store.path).name, "number": client["client_number"], "code": client["client_code"],
            "name": client["display_name"], "entity": client["entity_type"], "synthetic": bool(client["synthetic"]),
            "primary": ws().primary_form(), "year": ws().year, "years": store.list_years(),
            "session": Path(store.path).parent == SESSION.resolve()}


@method
def stored_files():
    """What the page must keep: name and digest of each encrypted client file. Anything unencrypted is refused."""
    out = []
    for path in sorted(ROOT.glob("*.taxora")):
        if not enc.is_password_encrypted(path):
            raise refuse("Stored files", path.name, f"{path.name} is not encrypted; it is not saved on this device.",
                         "Open the client again so it is saved encrypted on this device.")
        out.append({"name": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
    return out


@method
def list_clients():
    ws()
    return {"files": [p.name for p in sorted(ROOT.glob("*.taxora"))], "open": _summary(),
            "entities": list(workspace.ENTITY_TYPES)}


@method
def create_client(number, code, name, entity, password, real_data):
    _new_password(password)
    if entity not in workspace.ENTITY_TYPES:
        raise refuse("New client", "Return type", f"Entity must be one of {workspace.ENTITY_TYPES}.",
                     "Choose a return type from the list.")
    ws()
    path = ROOT / workspace._filename(number)
    if path.exists():
        raise refuse("New client", "Client number", f"Client number {number!r} is already in use.",
                     "Enter a different client number, or open the existing client.")
    identity = dict(client_number=number, client_code=code, display_name=name, entity_type=entity,
                    synthetic=not real_data)
    if real_data:   # the engine's plaintext warning; here the only file written to storage is encrypted
        identity["acknowledge_unencrypted"] = True
    with enc.EncryptedClientStore.create_with_password(path, password, **identity) as store:
        if ws().preparer:
            store.update_client(preparer=ws().preparer, _actor=ws().preparer)
    return open_client(path.name, password)


@method
def open_client(file, password):
    path = _path(file)
    if not enc.is_password_encrypted(path):
        raise refuse("Client file", "Encryption", "This file is not encrypted and is not opened here.",
                     "Import the file first; the web app opens only encrypted client files.")
    ws().open_client(path, password)
    return _summary()


@method
def lock():
    global _recovery_key, _recovery_wrapped
    ws().close()
    _recovery_key = _recovery_wrapped = None


@method
def delete_client(file):
    path = _path(file)
    if ws().store is not None and Path(ws().store.path) == path.resolve():
        ws().close()
    path.unlink()


@method
def change_password(current, new):
    store = _current()
    _new_password(new)
    path = Path(store.path)
    ws().save()
    ws().close()
    ws().change_password(path, current, new)
    return open_client(path.name, new)


def _place(source, number):
    target = ROOT / workspace._filename(number)
    if target.exists():
        raise refuse("Import client", "Client file",
                     f"Client {number!r} is already on this device; delete it first to replace it.",
                     "Delete the existing client, or export it, then import again.")
    shutil.move(source, target)
    return target.name


@method
def import_client(source, password, key_file=""):
    """A .taxora file (encrypted or not) or a password backup from the desktop app. Stored encrypted only."""
    ws()
    staged = INBOX / Path(source).name
    converted = INBOX / "converted.taxora"
    try:
        with open(staged, "rb") as handle:
            keyed = handle.read(len(backup.MAGIC)) == backup.MAGIC
        if keyed:
            if not key_file:
                raise refuse("Import client", "Key file", "This backup was made with a key file.",
                             "Choose the 32-byte key file as well as the backup.")
            _new_password(password)
            converted.unlink(missing_ok=True)
            backup.restore_backup(staged, converted, Path(key_file).read_bytes())
            staged.unlink()
            converted.rename(staged)
        if enc.is_password_backup(staged):
            return Path(ws().restore(staged, password=password)).name
        if not enc.is_password_encrypted(staged):
            with open(staged, "rb") as handle:
                if not handle.read(16).startswith(enc.SQLITE_MAGIC):
                    raise refuse("Import client", "File", "This is not a Taxora client file or password backup.",
                                 "Choose a .taxora client file or a password backup from Taxora.")
            _new_password(password)
            converted.unlink(missing_ok=True)
            enc.migrate_to_encrypted(staged, converted, password)
            staged.unlink()
            converted.rename(staged)
        with enc.EncryptedClientStore.open_with_password(staged, password) as store:
            number = store.client["client_number"]
        return _place(staged, number)
    finally:
        staged.unlink(missing_ok=True)
        converted.unlink(missing_ok=True)
        if key_file:
            Path(key_file).unlink(missing_ok=True)       # the key is not kept


def _open_session(path, password):
    """Open `path` as the one return in memory and drop whatever return was there before."""
    global _session_password, _recovery_key, _recovery_wrapped
    ws().open_client(path, password)
    _session_password = password
    _recovery_key = _recovery_wrapped = None
    for other in SESSION.glob("*.taxora"):
        if other != path:
            other.unlink()
    return _summary()


def _session_path():
    SESSION.mkdir(parents=True, exist_ok=True)
    return SESSION / f"{secrets.token_hex(8)}.taxora"


@method
def start_return(entity, year):
    """A new return for one person: no client number and no password until the file is saved."""
    if entity not in workspace.ENTITY_TYPES:
        raise refuse("New return", "Return type", f"Return type must be one of {workspace.ENTITY_TYPES}.",
                     "Choose a return type from the list.")
    if int(year) != workspace.SUPPORTED_YEAR:
        raise refuse("New return", "Tax year", f"Returns can be entered for tax year {workspace.SUPPORTED_YEAR} only.",
                     f"Start a return for tax year {workspace.SUPPORTED_YEAR}.")
    path, password = _session_path(), secrets.token_urlsafe(32)
    with enc.EncryptedClientStore.create_with_password(path, password, client_number="1", client_code="SELF",
                                                      display_name="My return", entity_type=entity, synthetic=False,
                                                      acknowledge_unencrypted=True) as store:
        if ws().preparer:
            store.update_client(preparer=ws().preparer, _actor=ws().preparer)
    return _open_session(path, password)


@method
def open_saved(source, password):
    """A file saved earlier, with or without a password. The return already open is kept if this one fails."""
    staged = INBOX / Path(source).name
    plain = INBOX / "plain.taxora"
    path, session_password = _session_path(), secrets.token_urlsafe(32)
    try:
        plain.unlink(missing_ok=True)
        if enc.is_password_encrypted(staged):
            if not password:
                raise refuse("Open saved return", "Password", "This file has a password. Type it and open the file again.",
                             "Type the file password, then open the file again.")
            enc.decrypt_to_plaintext(staged, plain, password)
        else:
            with open(staged, "rb") as handle:
                if not handle.read(16).startswith(enc.SQLITE_MAGIC):
                    raise refuse("Open saved return", "File", "This is not a saved Taxora return.",
                                 "Choose a file saved from Taxora.")
            shutil.copyfile(staged, plain)
        enc.migrate_to_encrypted(plain, path, session_password)
        return _open_session(path, session_password)
    finally:
        staged.unlink(missing_ok=True)
        plain.unlink(missing_ok=True)


@method
def save_file(password=""):
    """Write the open return to a file for download. A password is optional."""
    store = _current()
    if Path(store.path).parent != SESSION.resolve():
        raise refuse("Save file", "Return type", "This return is a stored client; use Export instead.",
                     "Use Export on the client, or start a one-person return to save a file.")
    if password:
        _new_password(password)
    ws().save()
    ws().persist()
    OUTBOX.mkdir(parents=True, exist_ok=True)
    out, plain = OUTBOX / "return.taxora", OUTBOX / "plain.taxora"
    out.unlink(missing_ok=True)
    plain.unlink(missing_ok=True)
    try:
        enc.decrypt_to_plaintext(store.path, plain, _session_password)
        if password:
            enc.migrate_to_encrypted(plain, out, password)
        else:
            shutil.copyfile(plain, out)
    finally:
        plain.unlink(missing_ok=True)
    return {"path": str(out)}


@method
def recovery_state():
    """Whether a recovery copy is being updated for the open browser return in this session."""
    store = ws().store
    enabled = (_recovery_key is not None and store is not None
               and Path(store.path).parent == SESSION.resolve())
    return {"enabled": enabled}


def _recovery_snapshot():
    store = _current()
    if _recovery_key is None or _recovery_wrapped is None:
        return None
    if Path(store.path).parent != SESSION.resolve():
        raise refuse("Recovery copy", "Return type",
                     "A recovery copy is only for a return in this browser; stored clients are already kept in this browser.",
                     "Use a stored client under Clients; it is already saved in this browser.")
    payload = enc._decrypt_password(store.path, _session_password)
    inner = json.dumps({"v": 1, "payload": base64.b64encode(payload).decode("ascii"),
                        "pending": ws().browser_draft()}, separators=(",", ":")).encode("utf-8")
    return {"v": RECOVERY_VERSION,
            "wrapped": _recovery_wrapped,
            "body": base64.b64encode(enc.seal_bytes(inner, _recovery_key)).decode("ascii"),
            "savedAt": _stamp(),
            "title": f"{store.client['display_name']} ({ws().primary_form()}, {ws().year})",
            "year": ws().year}


@method
def draft_snapshot():
    """Plain payload for the automatic browser draft, or None when no one-person session is open.

    The browser worker encrypts this payload with a non-extractable WebCrypto key before it
    writes the draft to IndexedDB. No plaintext session data is stored in the browser.
    """
    store = ws().store
    if store is None or Path(store.path).parent != SESSION.resolve():
        return None
    payload = enc._decrypt_password(store.path, _session_password)
    return {"v": DRAFT_VERSION,
            "payload": base64.b64encode(payload).decode("ascii"),
            "pending": ws().browser_draft(),
            "savedAt": _stamp(),
            "title": f"{store.client['display_name']} ({ws().primary_form()}, {ws().year})",
            "year": ws().year}


@method
def draft_restore(snapshot):
    """Restore the automatic browser draft as the open one-person session.

    A damaged draft is refused before any existing return or session file is changed.
    """
    if (type(snapshot) is not dict or snapshot.get("v") != DRAFT_VERSION
            or not isinstance(snapshot.get("payload"), str)):
        raise refuse("Local draft", "Draft", "That is not a Taxora local draft.",
                     "Discard the draft and open a saved return, or start again.")
    try:
        payload = base64.b64decode(snapshot["payload"], validate=True)
    except (ValueError, binascii.Error):
        raise refuse("Local draft", "Draft", "The local draft in this browser is damaged.",
                     "Discard the draft and open a saved return, or start again.") from None
    if not payload.startswith(enc.SQLITE_MAGIC):
        raise refuse("Local draft", "Draft", "The local draft in this browser is not a Taxora return.",
                     "Discard the draft and open a saved return, or start again.")
    pending = snapshot.get("pending")
    if pending is not None and type(pending) is not dict:
        raise refuse("Local draft", "Draft", "The local draft in this browser is damaged.",
                     "Discard the draft and open a saved return, or start again.")
    INBOX.mkdir(parents=True, exist_ok=True)
    plain = INBOX / "draft-plain.taxora"
    plain.unlink(missing_ok=True)
    path, session_password = _session_path(), secrets.token_urlsafe(32)
    try:
        plain.write_bytes(payload)
        enc.migrate_to_encrypted(plain, path, session_password)
        summary = _open_session(path, session_password)
        if pending is not None:
            ws().browser_restore(pending)
    except BaseException:
        path.unlink(missing_ok=True)
        raise
    finally:
        plain.unlink(missing_ok=True)
    return {"summary": summary, "snapshot": draft_snapshot()}


@method
def recovery_enable(password):
    """Turn on the optional encrypted recovery copy. Returns the first snapshot for browser storage."""
    global _recovery_key, _recovery_wrapped
    store = _current()
    if Path(store.path).parent != SESSION.resolve():
        raise refuse("Recovery copy", "Return type",
                     "A recovery copy is only for a return in this browser; stored clients are already kept in this browser.",
                     "Use a stored client under Clients; it is already saved in this browser.")
    _new_password(password)
    key = secrets.token_bytes(32)
    wrapped = enc._encrypt_password(key, password)
    _recovery_key, _recovery_wrapped = key, base64.b64encode(wrapped).decode("ascii")
    try:
        return _recovery_snapshot()
    except BaseException:
        _recovery_key = _recovery_wrapped = None
        raise


@method
def recovery_snapshot():
    """A fresh snapshot when recovery is on; None when recovery is off."""
    if _recovery_key is None or ws().store is None:
        return None
    return _recovery_snapshot()


@method
def recovery_disable():
    """Stop updating the recovery copy. The page deletes its browser copy too."""
    global _recovery_key, _recovery_wrapped
    _recovery_key = _recovery_wrapped = None
    return None


@method
def recovery_restore(snapshot, password):
    """Open a return from a recovery copy in this browser, after checking the password and the data.

    A wrong password or damaged copy fails before the open return or any session file is touched.
    """
    global _recovery_key, _recovery_wrapped
    if (type(snapshot) is not dict or snapshot.get("v") != RECOVERY_VERSION
            or not isinstance(snapshot.get("wrapped"), str) or not isinstance(snapshot.get("body"), str)):
        raise refuse("Recovery copy", "Recovery copy", "That is not a Taxora recovery copy.",
                     "Turn on a recovery copy from the open return, then reload this page and try again.")
    try:
        wrapped_bytes = base64.b64decode(snapshot["wrapped"], validate=True)
        body_bytes = base64.b64decode(snapshot["body"], validate=True)
    except (ValueError, binascii.Error):
        raise refuse("Recovery copy", "Recovery copy", "The recovery copy in this browser is damaged.",
                     "Download a saved file, or start again from a saved copy.") from None
    key = enc._open_v2(wrapped_bytes, password, enc.PASSWORD_MAGIC_V2)
    if len(key) != 32:
        raise enc.EncryptedStorageError("The recovery copy has an invalid key.")
    raw = enc.open_bytes(body_bytes, key)
    pending = None
    if raw.startswith(enc.SQLITE_MAGIC):
        payload = raw
    else:
        try:
            inner = json.loads(raw)
            payload = base64.b64decode(inner["payload"], validate=True)
            pending = inner.get("pending")
        except (ValueError, TypeError, KeyError, binascii.Error):
            raise refuse("Recovery copy", "Recovery copy", "The recovery copy in this browser is damaged.",
                         "Download a saved file, or start again from a saved copy.") from None
        if not payload.startswith(enc.SQLITE_MAGIC) or (pending is not None and type(pending) is not dict):
            raise refuse("Recovery copy", "Recovery copy", "The recovery copy in this browser is damaged.",
                         "Download a saved file, or start again from a saved copy.")
    INBOX.mkdir(parents=True, exist_ok=True)
    plain = INBOX / "recovery-plain.taxora"
    plain.unlink(missing_ok=True)
    path, session_password = _session_path(), secrets.token_urlsafe(32)
    try:
        plain.write_bytes(payload)
        enc.migrate_to_encrypted(plain, path, session_password)
        summary = _open_session(path, session_password)
        if pending is not None:
            ws().browser_restore(pending)
    except BaseException:
        path.unlink(missing_ok=True)
        raise
    finally:
        plain.unlink(missing_ok=True)
    _recovery_key, _recovery_wrapped = key, base64.b64encode(wrapped_bytes).decode("ascii")
    return {"summary": summary, "snapshot": _recovery_snapshot()}


@method
def screen_list():
    return [{"form": key, "title": form_screens.TITLES[key], "niche": key in form_screens.NICHE_TITLES,
             "capability": form_capabilities.capability(key)}
            for key in form_screens.available_forms()]


@method
def screen(form):
    _current()
    values = ws().values(form)
    sections = [{"title": s.title, "fields": [{"name": f.name, "line": f.line, "label": f.caption, "kind": f.kind}
                                              for f in s.fields]} for s in form_screens.sections_for(form)]
    calc = form_calcs.CALCS.get(form)
    return {"form": form, "title": form_screens.TITLES[form], "capability": form_capabilities.capability(form),
            "sections": sections, "values": values,
            "problems": [{"field": d.field, "line": d.line, "message": d.message, "fix": d.fix}
                         for d in ws().screen(form).diagnostics],
            "calc": None if calc is None else {"scope": calc.scope, "questions": [
                {"key": q.key, "label": q.label, "kind": q.kind, "choices": list(q.choices)} for q in calc.questions]}}


@method
def save_screen(form, values):
    _current()
    for name, text in values.items():
        ws().set_value(form, name, text)
    ws().save()
    return screen(form)


@method
def calculate_screen(form, values, answers, reviewed):
    save_screen(form, values)
    unmapped = ws().calculate(form, answers, reviewed=reviewed)
    ws().save()
    return {**screen(form), "unmapped": unmapped}


@method
def apply_1040(data):
    """Figure the return again and put its Form 1040 lines on the open client's Form 1040 screen."""
    _current()
    if ws().primary_form() != "1040" or data.get("tax_year", 2025) != workspace.SUPPORTED_YEAR:
        raise refuse("Form 1040", "Apply result",
                     "Only a 2025 result can go on the Form 1040 screen of an individual (1040) client.",
                     "Use a 2025 result and an individual (1040) client.")
    result = form1040_from_data(**data)
    unmapped = ws().apply_calculation("1040", result["form1040"])
    ws().save()
    return {"unmapped": unmapped}


@method
def preparer():
    return {"name": ws().preparer}


@method
def set_preparer(name):
    """Set the preparer name written in audit entries. Also updates the open client's preparer field."""
    if not isinstance(name, str):
        raise refuse("Preparer name", "Name", "Enter the preparer name as text.", "Type the preparer name.")
    clean = " ".join(name.split())
    if len(clean) > 80 or any(ord(ch) < 32 for ch in clean):
        raise refuse("Preparer name", "Name", "The preparer name must be one line of at most 80 characters.",
                     "Shorten the name and keep it on one line.")
    ws().preparer = clean
    store = ws().store
    if store is not None and (store.client.get("preparer") or "") != clean:
        store.update_client(preparer=clean, _actor=clean or "unknown")
        store.persist()
    return {"name": clean}


@method
def audit():
    _current()
    return [dict(row) for row in ws().audit()]


@method
def revisions():
    """Saved draft revisions of the open client and year, oldest first."""
    _current()
    return [dict(row) for row in ws().revisions()]


@method
def restore_revision(revision):
    """Restore an older saved revision as a new revision; earlier revisions stay in the file."""
    _current()
    made = ws().restore_revision(revision)
    return {**made, "summary": _summary(), "revisions": [dict(row) for row in ws().revisions()]}
