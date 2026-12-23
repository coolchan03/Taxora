"""JSON bridge between the web page and the Taxora Python package. No tax logic lives here or in the JavaScript:
every figure comes from the same modules the desktop app calls."""
import json
import os
import traceback

from taxora.__version__ import __version__

METHODS = {}


def method(fn):
    METHODS[fn.__name__] = fn
    return fn


def dumps(value):
    return json.dumps(value, sort_keys=True, default=str, separators=(",", ":"))


def call(name, params_json):
    """One request from the page. Refusals come back as data with the module's own words."""
    try:
        return dumps({"ok": True, "result": METHODS[name](**json.loads(params_json))})
    except Exception as exc:  # every refusal and failure is shown to the user, never swallowed
        return dumps({"ok": False, "kind": type(exc).__name__, "error": str(exc),
                      "detail": traceback.format_exc(limit=8)})


@method
def about():
    from taxora import unsupported_forms
    import cryptography
    return {"version": __version__, "cryptography": cryptography.__version__,
            "unverified_2025": unsupported_forms.UNVERIFIED_2025, "unverified_header": unsupported_forms.HEADER_WARNING}


@method
def self_test_crypto():
    """The exact container the desktop app writes must work here; otherwise client storage stays disabled."""
    from taxora import encrypted_storage as enc
    sealed = enc._encrypt_password(b"taxora", "self-test password")
    assert sealed.startswith(enc.PASSWORD_MAGIC_V2) and sealed[len(enc.PASSWORD_MAGIC_V2) + 1] == enc.SCRYPT_LOG2_N
    assert enc._open_v2(sealed, "self-test password", enc.PASSWORD_MAGIC_V2) == b"taxora"
    try:
        enc._open_v2(sealed, "wrong", enc.PASSWORD_MAGIC_V2)
    except enc.EncryptedStorageError:
        return {"ok": True, "kdf": "scrypt n=2^%d r=%d p=%d" % (enc.SCRYPT_LOG2_N, enc.SCRYPT_R, enc.SCRYPT_P),
                "cipher": "AES-256-GCM"}
    raise AssertionError("wrong password was accepted")


@method
def form1040_fields():
    from taxora import form1040_from_data as f
    captions = dict(__import__("taxora.form1040_print", fromlist=["x"]).LINE_CAPTIONS)
    return {"entered": [[k, captions.get(k, "")] for k in f.ENTERED + f.OPTIONAL],
            "advanced": ["schedule_a_line7", "schedule_a", "schedule1", "schedule2", "schedule3", "capital", "hsa", "qbi",
                         "amt", "education", "child_credits", "eic", "overrides", "schedule_c", "schedule_se",
                         "schedule3a"],
            "captions": captions}


@method
def compute_1040(data):
    from taxora.form1040_from_data import form1040_from_data
    return form1040_from_data(**data)
