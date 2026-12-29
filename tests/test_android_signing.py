"""Android release-signing preflight (BUG-014). Uses fake non-secret inputs only."""
import base64
import importlib.util
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("check_android_signing", ROOT / "scripts" / "check_android_signing.py")
signing = importlib.util.module_from_spec(spec)
spec.loader.exec_module(signing)

GOOD_ENV = {
    "TAXORA_KEYSTORE_BASE64": base64.b64encode(b"fake-keystore-bytes").decode("ascii"),
    "TAXORA_KEYSTORE_PASSWORD": "fake-store-password",
    "TAXORA_KEY_ALIAS": "fake-alias",
    "TAXORA_KEY_PASSWORD": "fake-key-password",
}


class AndroidSigningTests(unittest.TestCase):
    def test_valid_base64_secret_passes_without_exposing_values(self):
        result = signing.check_signing(GOOD_ENV)
        self.assertTrue(result["ok"])
        self.assertEqual(result["mode"], "owner")
        self.assertNotIn("fake-store-password", str(result))
        self.assertNotIn("fake-keystore-bytes", str(result))
        self.assertNotIn(GOOD_ENV["TAXORA_KEYSTORE_BASE64"], str(result))

    def test_valid_keystore_path_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "taxora.jks"
            path.write_bytes(b"fake-keystore-bytes")
            env = {k: v for k, v in GOOD_ENV.items() if k != "TAXORA_KEYSTORE_BASE64"}
            env["TAXORA_KEYSTORE"] = str(path)
            result = signing.check_signing(env)
            self.assertTrue(result["ok"])

    def test_missing_vars_fail_closed_with_unblock_steps(self):
        result = signing.check_signing({})
        self.assertFalse(result["ok"])
        self.assertEqual(result["mode"], "missing")
        joined = " ".join(result["problems"])
        for name in ("TAXORA_KEYSTORE_BASE64", "TAXORA_KEYSTORE_PASSWORD", "TAXORA_KEY_ALIAS", "TAXORA_KEY_PASSWORD"):
            self.assertIn(name, joined)
        self.assertTrue(any("TAXORA_KEYSTORE_BASE64" in step for step in result["unblock"]))

    def test_incomplete_or_invalid_inputs_fail(self):
        env = dict(GOOD_ENV, TAXORA_KEYSTORE_BASE64="not base64!")
        result = signing.check_signing(env)
        self.assertFalse(result["ok"])
        self.assertIn("not valid base64", " ".join(result["problems"]))
        env = dict(GOOD_ENV, TAXORA_KEY_ALIAS="")
        result = signing.check_signing(env)
        self.assertFalse(result["ok"])
        self.assertIn("TAXORA_KEY_ALIAS is not set", " ".join(result["problems"]))
        env = {k: v for k, v in GOOD_ENV.items() if k != "TAXORA_KEYSTORE_BASE64"}
        env["TAXORA_KEYSTORE"] = "/no/such/keystore.jks"
        self.assertFalse(signing.check_signing(env)["ok"])

    def test_apk_verification_refuses_debug_certificate(self):
        with tempfile.TemporaryDirectory() as tmp:
            apk = Path(tmp) / "app-release.apk"
            apk.write_bytes(b"fake apk")
            debug = subprocess.CompletedProcess(["apksigner"], 0, "Signer #1 certificate DN: CN=Android Debug, O=Android, C=US\n", "")
            with mock.patch.object(signing.subprocess, "run", return_value=debug) as run:
                result = signing.verify_apk(apk, "/fake/apksigner", require_owner=True)
            self.assertFalse(result["ok"])
            self.assertEqual(result["mode"], "debug")
            self.assertIn("debug certificate", " ".join(result["problems"]))
            self.assertEqual(run.call_args[0][0], ["/fake/apksigner", "verify", "--print-certs", str(apk)])
            owner = subprocess.CompletedProcess(["apksigner"], 0, "Signer #1 certificate DN: CN=Taxora Owner, O=Taxora, C=US\n", "")
            with mock.patch.object(signing.subprocess, "run", return_value=owner):
                result = signing.verify_apk(apk, "/fake/apksigner", require_owner=True)
            self.assertTrue(result["ok"])
            self.assertEqual(result["mode"], "owner")

    def test_cli_exit_codes(self):
        with mock.patch.dict("os.environ", {}, clear=True):
            self.assertEqual(signing.main(["--require-owner"]), 1)
            self.assertEqual(signing.main(["--allow-missing"]), 0)
        with mock.patch.dict("os.environ", GOOD_ENV, clear=True):
            self.assertEqual(signing.main(["--require-owner"]), 0)


if __name__ == "__main__":
    unittest.main()
