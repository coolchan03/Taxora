"""Android release-signing preflight (BUG-014). Uses fake non-secret inputs only."""
import base64
import importlib.util
import os
import shutil
import stat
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

    def test_cli_json_does_not_expose_secret_values(self):
        import contextlib
        import io
        out = io.StringIO()
        with mock.patch.dict("os.environ", GOOD_ENV, clear=True), contextlib.redirect_stdout(out):
            self.assertEqual(signing.main(["--require-owner", "--json"]), 0)
        text = out.getvalue()
        self.assertNotIn("fake-store-password", text)
        self.assertNotIn("fake-key-password", text)
        self.assertNotIn(GOOD_ENV["TAXORA_KEYSTORE_BASE64"], text)


class ReleaseWorkflowSafetyTests(unittest.TestCase):
    def test_publish_requires_owner_signing_by_default_and_needs_explicit_debug_override(self):
        publish = (ROOT / ".github" / "workflows" / "publish-web-android.yml").read_text(encoding="utf-8")
        self.assertIn("allow_debug_signed_apk:", publish)
        self.assertIn("default: false", publish)
        self.assertIn("require_owner_signing: ${{ !inputs.allow_debug_signed_apk }}", publish)
        self.assertIn("ALLOW_DEBUG_APK: ${{ inputs.allow_debug_signed_apk }}", publish)
        self.assertIn("DEBUG-SIGNED", publish)
        self.assertIn("Refusing to publish", publish)
        self.assertIn("Expected exactly one APK", publish)
        self.assertIn("explicit workflow input", publish)

    def test_web_workflow_fails_closed_when_release_signing_missing(self):
        web = (ROOT / ".github" / "workflows" / "web-android.yml").read_text(encoding="utf-8")
        self.assertIn("require_owner_signing:", web)
        self.assertIn("REQUIRE_OWNER_SIGNING", web)
        self.assertIn("Refusing to publish a debug-signed APK", web)
        self.assertIn("TAXORA_REQUIRE_OWNER_SIGNING=1", web)
        self.assertIn("trap 'rm -f \"$RUNNER_TEMP/taxora.jks\"' EXIT", web)
        self.assertIn("--apk \"$apk\" --apksigner", web)

    def test_workflows_are_valid_yaml_when_parser_is_available(self):
        try:
            import yaml
        except ImportError:
            return
        for name in ("web-android.yml", "publish-web-android.yml"):
            data = yaml.safe_load((ROOT / ".github" / "workflows" / name).read_text(encoding="utf-8"))
            self.assertIsInstance(data, dict, name)


class CreateKeystoreHelperTests(unittest.TestCase):
    HELPER = ROOT / "scripts" / "create_android_keystore.sh"

    def test_helper_has_valid_bash_syntax_and_help(self):
        self.assertEqual(subprocess.run(["bash", "-n", str(self.HELPER)], capture_output=True).returncode, 0)
        done = subprocess.run(["bash", str(self.HELPER), "--help"], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0)
        for name in ("TAXORA_KEYSTORE_BASE64", "TAXORA_KEYSTORE_PASSWORD", "TAXORA_KEY_ALIAS", "TAXORA_KEY_PASSWORD"):
            self.assertIn(name, done.stdout)
        self.assertNotIn("fake-store-password", done.stdout)

    def test_helper_refuses_existing_file_and_repository_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "existing.p12"
            target.write_bytes(b"keep me")
            done = subprocess.run(["bash", str(self.HELPER), str(target)], capture_output=True, text=True)
            self.assertNotEqual(done.returncode, 0)
            self.assertIn("Refusing to overwrite", done.stderr)
            self.assertEqual(target.read_bytes(), b"keep me")
        inside = ROOT / "test-owner-keystore-should-not-exist.p12"
        if inside.exists():
            self.fail("test path already exists")
        done = subprocess.run(["bash", str(self.HELPER), str(inside)], capture_output=True, text=True)
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("inside the repository", done.stderr)
        self.assertFalse(inside.exists())

    def test_helper_invokes_keytool_without_password_arguments_and_sets_permissions(self):
        if shutil.which("bash") is None:
            self.skipTest("bash is not available")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            stub = root / "keytool"
            log = root / "keytool.args"
            stub.write_text(
                "#!/usr/bin/env bash\n"
                "set -euo pipefail\n"
                "printf '%s\\n' \"$*\" > \"${KEYTOOL_LOG}\"\n"
                "out=''\n"
                "while [ $# -gt 0 ]; do\n"
                "  case \"$1\" in\n"
                "    -keystore) out=\"$2\"; shift 2 ;;\n"
                "    *) shift ;;\n"
                "  esac\n"
                "done\n"
                "[ -n \"$out\" ]\n"
                "printf 'not-a-real-keystore' > \"$out\"\n",
                encoding="utf-8",
            )
            stub.chmod(0o700)
            target = root / "owner.p12"
            env = dict(os.environ, KEYTOOL=str(stub), KEYTOOL_LOG=str(log), TMPDIR=str(root))
            done = subprocess.run(["bash", str(self.HELPER), str(target)], input="\n", text=True,
                                  capture_output=True, env=env)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertTrue(target.is_file())
            self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o600)
            args = log.read_text(encoding="utf-8")
            self.assertIn("-genkeypair", args)
            self.assertIn("-alias taxora", args)
            self.assertNotIn("-storepass", args)
            self.assertNotIn("-keypass", args)
            self.assertNotIn("not-a-real-keystore", done.stdout + done.stderr)
            self.assertIn("TAXORA_KEYSTORE_BASE64", done.stdout)
            self.assertFalse(any(p.name.startswith("taxora-keystore.") for p in root.iterdir()))

    def test_helper_refuses_missing_keytool(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(os.environ, KEYTOOL="definitely-not-a-real-keytool-binary")
            done = subprocess.run(["bash", str(self.HELPER), str(Path(tmp) / "owner.p12")],
                                  capture_output=True, text=True, env=env)
            self.assertNotEqual(done.returncode, 0)
            self.assertIn("keytool was not found", done.stderr)


if __name__ == "__main__":
    unittest.main()
