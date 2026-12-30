#!/usr/bin/env bash
# In-place upgrade test for the native Taxora Android app (BUG-014).
#
# Run from any directory on a booted Android emulator with Java 17, Gradle and the Android SDK.
# It builds two APKs from this tree with the same CI debug keystore: versionCode 10012 and 10013.
# The old APK seeds one client in the app's real SharedPreferences storage, then the new APK is
# installed with `adb install -r` (no uninstall) and an instrumentation test checks that the
# new version is installed and the seeded client is still readable. Logs are written in the
# repository root as upgrade-*.log.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ADB="${ADB:-adb}"
GRADLE="${GRADLE:-gradle}"
APP_ID="com.taxora.mobile"
TEST_ID="com.taxora.mobile.test"

# One stable CI-only debug keystore for both builds and both test APKs. This is NOT the owner
# release key: it only proves that an install with the same key keeps the app data.
KEYSTORE="${HOME:-/root}/.android/debug.keystore"
mkdir -p "$(dirname "$KEYSTORE")"
if [ ! -f "$KEYSTORE" ]; then
  keytool -genkeypair -v -keystore "$KEYSTORE" -storepass android -alias androiddebugkey \
    -keypass android -dname "CN=Android Debug,O=Android,C=US" -keyalg RSA -keysize 2048 \
    -validity 10000 >/dev/null 2>&1
fi

"$ADB" wait-for-device
BOOTED=""
for _ in $(seq 1 90); do
  if [ "$("$ADB" shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = "1" ]; then
    BOOTED="yes"
    break
  fi
  sleep 2
done
if [ -z "$BOOTED" ]; then
  echo "The emulator did not finish booting." >&2
  exit 1
fi

build_apks() {
  local code="$1" name="$2"
  (
    cd "$ROOT/android"
    "$GRADLE" --no-daemon --no-build-cache :app:clean :app:assembleDebug :app:assembleDebugAndroidTest \
      "-PtaxoraVersionCode=$code" "-PtaxoraVersionName=$name"
  )
  cp "$ROOT/android/app/build/outputs/apk/debug/app-debug.apk" "$ROOT/upgrade-app-$code.apk"
  cp "$ROOT/android/app/build/outputs/apk/androidTest/debug/app-debug-androidTest.apk" "$ROOT/upgrade-test-$code.apk"
}

run_instrument() {
  local cls="$1" log="$2" out
  out="$("$ADB" shell am instrument -w -e class "com.taxora.mobile.$cls" \
    "$TEST_ID/androidx.test.runner.AndroidJUnitRunner" | tr -d '\r')"
  printf '%s\n' "$out" | tee "$ROOT/$log"
  if printf '%s\n' "$out" | grep -q "FAILURES"; then
    echo "$cls failed." >&2
    exit 1
  fi
  if ! printf '%s\n' "$out" | grep -q "OK (1 test)"; then
    echo "$cls did not report OK (1 test)." >&2
    exit 1
  fi
}

echo "Building the old APK (10012)..."
build_apks 10012 "1.0.12-upgrade-test"
"$ADB" install -r "$ROOT/upgrade-app-10012.apk" | tee "$ROOT/upgrade-install-old.log"
"$ADB" install -r "$ROOT/upgrade-test-10012.apk" | tee -a "$ROOT/upgrade-install-old.log"
run_instrument "UpgradeSeedTest" "upgrade-seed.log"

echo "Building and installing the new APK (10013) in place..."
build_apks 10013 "1.0.13-debug"
"$ADB" install -r "$ROOT/upgrade-app-10013.apk" | tee "$ROOT/upgrade-install-new.log"
"$ADB" install -r "$ROOT/upgrade-test-10013.apk" | tee -a "$ROOT/upgrade-install-new.log"
"$ADB" shell dumpsys package "$APP_ID" | grep -E "versionCode=|versionName=" | tee "$ROOT/upgrade-package.log"
run_instrument "UpgradeVerifyTest" "upgrade-verify.log"
echo "In-place upgrade test passed: the seeded client survived 10012 -> 10013."
