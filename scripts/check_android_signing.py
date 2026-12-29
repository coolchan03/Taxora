#!/usr/bin/env python3
"""Fail-closed preflight for Android release signing (BUG-014).

Checks that all owner keystore inputs are present without printing any secret value.
With --apk and --apksigner it also verifies that the built APK is not signed with the
generic Android debug certificate when owner signing is required.

Exit 0 when owner signing is configured and valid (or when --allow-missing is given
for a local debug build). Exit 1 when owner signing is missing or incomplete.
"""
from __future__ import annotations

import argparse
import base64
import binascii
import json
import os
import stat
import subprocess
import sys
from pathlib import Path

VARS = ("TAXORA_KEYSTORE_PASSWORD", "TAXORA_KEY_ALIAS", "TAXORA_KEY_PASSWORD")
UNBLOCK = (
    "Create the owner keystore once and keep a safe copy of the file and passwords:",
    "  keytool -genkeypair -v -keystore taxora.jks -alias taxora -keyalg RSA -keysize 4096 -validity 10000",
    "Add repository secrets TAXORA_KEYSTORE_BASE64 (base64 -w0 taxora.jks), "
    "TAXORA_KEYSTORE_PASSWORD, TAXORA_KEY_ALIAS and TAXORA_KEY_PASSWORD.",
    "For a local release build set TAXORA_KEYSTORE to the keystore file path and the same three password/alias variables.",
)


def check_signing(env=None, *, keystore_path=None, require_owner=True) -> dict:
    """Return {ok, mode, problems, unblock}; env defaults to os.environ. Never includes values."""
    env = os.environ if env is None else env
    problems = []
    b64 = (env.get("TAXORA_KEYSTORE_BASE64") or "").strip()
    path = (keystore_path if keystore_path is not None else env.get("TAXORA_KEYSTORE") or "").strip()
    if b64:
        try:
            raw = base64.b64decode(b64, validate=True)
        except (ValueError, binascii.Error):
            problems.append("TAXORA_KEYSTORE_BASE64 is not valid base64.")
        else:
            if not raw:
                problems.append("TAXORA_KEYSTORE_BASE64 decodes to an empty file.")
    elif path:
        candidate = Path(path)
        try:
            info = candidate.stat()
        except OSError:
            problems.append("TAXORA_KEYSTORE does not point to a readable file.")
        else:
            if not stat.S_ISREG(info.st_mode) or info.st_size == 0:
                problems.append("TAXORA_KEYSTORE is not a non-empty regular file.")
    else:
        problems.append("No owner keystore is configured (TAXORA_KEYSTORE_BASE64 or TAXORA_KEYSTORE).")
    for name in VARS:
        if not (env.get(name) or "").strip():
            problems.append(f"{name} is not set.")
    if problems:
        mode = "missing"
    else:
        mode = "owner"
    return {"ok": not problems, "mode": mode, "problems": problems, "unblock": list(UNBLOCK)
            if problems and require_owner else []}


def verify_apk(apk, apksigner, *, require_owner=True) -> dict:
    """Run apksigner --print-certs and refuse the generic Android debug certificate for a release."""
    problems = []
    if not Path(apk).is_file():
        return {"ok": False, "mode": "missing", "problems": [f"APK not found: {apk}"], "certificate": ""}
    try:
        done = subprocess.run([apksigner, "verify", "--print-certs", str(apk)],
                              capture_output=True, text=True, check=False)
    except OSError:
        return {"ok": False, "mode": "missing", "problems": [f"apksigner not found: {apksigner}"], "certificate": ""}
    output = (done.stdout or "") + "\n" + (done.stderr or "")
    if done.returncode != 0:
        problems.append("apksigner verify failed; the APK signature is not valid.")
    debug = "CN=Android Debug" in output or "Android Debug" in output
    if require_owner and debug:
        problems.append("The APK is signed with the generic Android debug certificate, not the owner key.")
    return {"ok": not problems, "mode": "debug" if debug else "owner",
            "problems": problems, "certificate": ""}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require-owner", action="store_true", default=True,
                        help="fail when owner signing is missing (default)")
    parser.add_argument("--allow-missing", action="store_true",
                        help="allow a debug-signed local build when owner signing is missing")
    parser.add_argument("--keystore", help="keystore file path (overrides TAXORA_KEYSTORE)")
    parser.add_argument("--apk", help="verify this APK after the build")
    parser.add_argument("--apksigner", help="path to apksigner for --apk verification")
    parser.add_argument("--json", action="store_true", help="print machine-readable result")
    args = parser.parse_args(argv)
    require_owner = not args.allow_missing
    result = check_signing(os.environ, keystore_path=args.keystore, require_owner=require_owner)
    if args.apk:
        if not args.apksigner:
            result = {**result, "ok": False, "problems": result["problems"] + ["--apksigner is required with --apk."]}
        else:
            checked = verify_apk(args.apk, args.apksigner, require_owner=require_owner)
            result = {**result, "ok": result["ok"] and checked["ok"], "mode": checked["mode"] if result["ok"] else result["mode"],
                      "problems": result["problems"] + checked["problems"]}
    if args.json:
        print(json.dumps(result, sort_keys=True))
    elif result["ok"]:
        print("Android signing preflight OK (owner signing configured).")
    else:
        print("Android signing preflight FAILED:")
        for problem in result["problems"]:
            print(f"- {problem}")
        if result.get("unblock"):
            print("Owner unblock steps:")
            for line in result["unblock"]:
                print(line)
        if args.allow_missing:
            print("Continuing with a debug-signed local build; it cannot update an owner-signed app in place.")
    return 0 if result["ok"] or args.allow_missing else 1


if __name__ == "__main__":
    sys.exit(main())
