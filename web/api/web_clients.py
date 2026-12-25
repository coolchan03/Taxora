"""Clients and entry screens for the web app, on the desktop Workspace. Client files are only ever the desktop's
password-encrypted .taxora containers; a plaintext client file is never kept."""
import hashlib
import secrets
import shutil
from pathlib import Path

from taxora import encrypted_storage as enc
from taxora import form_calcs, form_screens, workspace
from taxora.form1040_from_data import form1040_from_data
from taxora_web import method

ROOT = Path("/home/pyodide/clients")   # held in memory; the page copies each encrypted file into IndexedDB
INBOX = Path("/tmp/inbox")
SESSION = Path("/tmp/session")   # the one-person web flow: in memory only, never copied into browser storage
OUTBOX = Path("/tmp/outbox")
_session_password = None
FORMS = Path("/tmp/forms2025")
MIN_PASSWORD = 8
_ws = None


def ws():
    global _ws
    if _ws is None:
        FORMS.mkdir(parents=True, exist_ok=True)
        _ws = workspace.Workspace(ROOT, template_dir=FORMS)
    return _ws


def _new_password(password):
    if not isinstance(password, str) or len(password) < MIN_PASSWORD:
        raise ValueError(f"Use a password of at least {MIN_PASSWORD} characters. A lost password cannot be recovered.")


def _path(name):
    if not isinstance(name, str) or Path(name).name != name or not name.endswith(".taxora"):
        raise ValueError("That is not a client file.")
    path = ROOT / name
    if not path.is_file():
        raise ValueError("That client file is not on this device.")
    return path


def _current():
    store = ws().store
    if store is None:
        raise ValueError("Unlock a client first.")
    return store


def _summary():
    store = ws().store
    if store is None:
        return None
    client = store.client
    return {"file": Path(store.path).name, "number": client["client_number"], "code": client["client_code"],
            "name": client["display_name"], "entity": client["entity_type"], "synthetic": bool(client["synthetic"]),
            "primary": ws().primary_form(), "years": store.list_years(),
            "session": Path(store.path).parent == SESSION.resolve()}


@method
def stored_files():
    """What the page must keep: name and digest of each encrypted client file. Anything unencrypted is refused."""
    out = []
    for path in sorted(ROOT.glob("*.taxora")):
        if not enc.is_password_encrypted(path):
            raise ValueError(f"{path.name} is not encrypted; it is not saved on this device.")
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
        raise ValueError(f"Entity must be one of {workspace.ENTITY_TYPES}.")
    ws()
    path = ROOT / workspace._filename(number)
    if path.exists():
        raise ValueError(f"Client number {number!r} is already in use.")
    identity = dict(client_number=number, client_code=code, display_name=name, entity_type=entity,
                    synthetic=not real_data)
    if real_data:   # the engine's plaintext warning; here the only file written to storage is encrypted
        identity["acknowledge_unencrypted"] = True
    enc.EncryptedClientStore.create_with_password(path, password, **identity).close()
    return open_client(path.name, password)


@method
def open_client(file, password):
    path = _path(file)
    if not enc.is_password_encrypted(path):
        raise ValueError("This file is not encrypted and is not opened here.")
    ws().open_client(path, password)
    return _summary()


@method
def lock():
    ws().close()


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
        raise ValueError(f"Client {number!r} is already on this device; delete it first to replace it.")
    shutil.move(source, target)
    return target.name


@method
def import_client(source, password):
    """A .taxora file (encrypted or not) or a password backup from the desktop app. Stored encrypted only."""
    ws()
    staged = INBOX / Path(source).name
    converted = INBOX / "converted.taxora"
    try:
        if enc.is_password_backup(staged):
            return Path(ws().restore(staged, password=password)).name
        if not enc.is_password_encrypted(staged):
            with open(staged, "rb") as handle:
                if not handle.read(16).startswith(enc.SQLITE_MAGIC):
                    raise ValueError("This is not a Taxora client file or password backup.")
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


def _open_session(path, password):
    """Open `path` as the one return in memory and drop whatever return was there before."""
    global _session_password
    ws().open_client(path, password)
    _session_password = password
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
        raise ValueError(f"Return type must be one of {workspace.ENTITY_TYPES}.")
    if int(year) != workspace.SUPPORTED_YEAR:
        raise ValueError(f"Returns can be entered for tax year {workspace.SUPPORTED_YEAR} only.")
    path, password = _session_path(), secrets.token_urlsafe(32)
    enc.EncryptedClientStore.create_with_password(path, password, client_number="1", client_code="SELF",
                                                  display_name="My return", entity_type=entity, synthetic=False,
                                                  acknowledge_unencrypted=True).close()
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
                raise ValueError("This file has a password. Type it and open the file again.")
            enc.decrypt_to_plaintext(staged, plain, password)
        else:
            with open(staged, "rb") as handle:
                if not handle.read(16).startswith(enc.SQLITE_MAGIC):
                    raise ValueError("This is not a saved Taxora return.")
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
        raise ValueError("This return is a stored client; use Export instead.")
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
def screen_list():
    return [{"form": key, "title": form_screens.TITLES[key], "niche": key in form_screens.NICHE_TITLES}
            for key in form_screens.available_forms()]


def _hide_dependents(sections, values):
    """The Dependents sheet (one row each) writes these boxes. Keep them on screen only if something is already there."""
    mine = lambda f: f["label"].startswith(("Dependent ", "Dependents"))
    if any(values.get(f["name"]) for s in sections for f in s["fields"] if mine(f)):
        return False
    for section in sections:
        section["fields"] = [f for f in section["fields"] if not mine(f)]
    return True


def _one_of(sections):
    """Check boxes where only one may apply (filing status, yes or no) become one drop-down."""
    for section in sections:
        groups = {}
        for f in section["fields"]:
            prefix, colon, choice = f["label"].rpartition(":")
            if f["kind"] == "choice" and colon:
                groups.setdefault(prefix, []).append((f, choice.strip()))
        for prefix, members in groups.items():
            names = {choice for _f, choice in members}
            if len(members) < 2 or not (names <= {"Yes", "No"} or prefix in ("Filing status", "Line 35c")):
                continue
            first = members[0][0]
            one = {"name": "one:" + first["name"], "line": first["line"], "kind": "one",
                   "label": "Line 35c account type" if prefix == "Line 35c" else prefix,
                   "options": [[f["name"], c.removeprefix("account type ")] for f, c in members]}
            at = section["fields"].index(first)
            taken = [f for f, _c in members]
            section["fields"] = [f for f in section["fields"] if f not in taken]
            section["fields"].insert(at, one)


def _split_first(sections):
    """Form 1040 asks for the usual things first; rarely used boxes are folded away at the end."""
    by_name = {f["name"].removeprefix("one:"): f for s in sections for f in s["fields"]}
    used = set()

    def pick(*names):
        found = [by_name[n] for n in (f"1040:{name}" for name in names) if n in by_name]
        used.update(f["name"] for f in found)
        return found

    you = pick("p1:cb8", "p1:w14", "p1:w15", "p1:w16", "p1:w20", "p1:w21", "p1:w22", "p1:w23", "p1:w24",
               "p2:w8", "p2:cb5", "p2:cb6", "p2:cb1", "p1:cb14")
    spouse = pick("p1:w17", "p1:w18", "p1:w19", "p2:w10", "p2:cb7", "p2:cb8", "p2:cb2", "p2:cb3", "p1:w28")
    refund = pick("p2:w3", "p2:cb16", "p2:w4", "p2:w12", "p2:w13")
    first, rest = sections[0], sections[1:]
    money = [f for f in first["fields"] if f["kind"] == "money"]
    other = [f for f in first["fields"] if f["kind"] != "money" and f["name"] not in used]
    for section in rest:
        section["fields"] = [f for f in section["fields"] if f["name"] not in used]
    return [{"title": "You", "fields": you, "open": True}, {"title": "Your spouse (joint return)", "fields": spouse},
            {"title": "Refund and contact", "fields": refund},
            {"title": "Income and amounts", "fields": money, "open": True}, *rest,
            {"title": "Less common boxes", "fields": other}]


@method
def screen(form):
    _current()
    values = ws().values(form)
    sections = [{"title": s.title, "fields": [{"name": f.name, "line": f.line, "label": f.caption, "kind": f.kind}
                                              for f in s.fields]} for s in form_screens.sections_for(form)]
    calc = form_calcs.CALCS.get(form)
    hidden_dependents = form == "1040" and _hide_dependents(sections, values)
    _one_of(sections)
    if form == "1040":
        sections = _split_first(sections)
    return {"form": form, "title": form_screens.TITLES[form], "sections": sections, "values": values,
            "dependents": hidden_dependents,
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
        raise ValueError("Only a 2025 result can go on the Form 1040 screen of an individual (1040) client.")
    result = form1040_from_data(**data)
    unmapped = ws().apply_calculation("1040", result["form1040"])
    ws().save()
    return {"unmapped": unmapped}


@method
def audit():
    _current()
    return [dict(row) for row in ws().audit()]
