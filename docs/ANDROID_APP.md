# Taxora Android app (debug build)

Taxora Android is a separate Jetpack Compose app in `android/`. It is a mobile companion for the desktop engine. It does not replace the desktop app yet.

## What works in the debug APK

- **Federal 2025 estimate.** Enter filing status, wages, taxable interest, ordinary dividends, qualified dividends and net long-term capital gain or loss. The app uses:
  - the exact published 2025 IRS tax table below $100,000 taxable income;
  - the 2025 rate schedule above $100,000 taxable income;
  - the qualified dividend and capital gain worksheet;
  - the 2025 standard deduction and capital loss limit.
- **Client list.** Add, search, view and delete clients. Data stays in the app's private `SharedPreferences` on the device.
- **Form reference.** Search and filter 18 forms that the desktop engine covers. This is reference only; it does not print or fill PDFs.
- **Settings.** System, light and dark appearance; calculation scope; build information and design credit.

The calculation is ported from `taxora/individual_regular_tax.py` and `taxora/year_rules.py`. The generated file `TaxTable2025.kt` comes from `taxora/tax_table_2025.py` (same SHA-256 pin).

## Limits of this debug build

- Estimate only; not for filing.
- Standard deduction only. Credits, itemized deductions, AMT, NIIT, self-employment tax and state tax are excluded.
- No withholding, estimated payments, dependents, age/blind additions or prior-year carryforwards.
- Client records are not encrypted. Do not store Social Security numbers or bank details.
- The debug APK is debug-signed and is for sideloading. It is not on Google Play. A debug-signed APK cannot update over another debug key; the owner key is needed for in-place updates. The release and publish workflows run a signing preflight (`scripts/check_android_signing.py`) and require the owner secrets by default. The publish workflow can publish a debug-signed APK only with the explicit `allow_debug_signed_apk=true` input; it logs a warning, keeps `DEBUG-SIGNED` in the file name and cannot update an owner-signed install in place. `scripts/create_android_keystore.sh` creates the keystore. Owner secrets and a real-device in-place check remain open (2026-12-30).
- The separate Android **web wrapper** (`android-web/`, `com.taxora.web`) uses the web app; its one-person flow now keeps an automatic encrypted local draft in WebView storage and offers Resume or Discard after a reload or eviction. This native estimate companion has no return flow.

## Build and release

Workflow: `.github/workflows/android-debug.yml`

- Runs on pushes to `main` that change `android/**` or the workflow file, and on manual dispatch.
- Uses Java 17, Gradle 8.9, Android SDK platform 35, build-tools 35.0.0.
- Runs `gradle testDebugUnitTest assembleDebug`. The unit test task includes 8 calculator tests and 11 UI tests.
- UI tests use Robolectric 4.14.1 and Roborazzi 1.50.0. They drive the real Compose screens on a Pixel 7 profile at SDK 35 and save 16 PNGs to `android/app/build/outputs/roborazzi/`. They check the client, estimate, forms and theme flows.
- Verifies the APK with `aapt dump badging`, zips the 16 screenshots, uploads the artifacts `Taxora-android-debug-apk` and `Taxora-android-ui-screenshots`, and publishes `Taxora-1.0.10-debug.apk` and `Taxora-1.0.10-ui-screenshots.zip` to the prerelease `android-debug-v1.0.10`. On failure it uploads screenshots and test XML for diagnosis.

Latest verified build: workflow run `50850670919` on `main` (commit `649860d`, 2026-12-21). All 19 tests passed, the APK was built and verified, 16 screenshots were captured, and the prerelease assets were updated. APK: 16,595,541 bytes, SHA-256 `9d14fc92777f85276d51b4b336c9f33fc800ec47a4a1bf2b973b07269a308108`.

Download: https://github.com/coolchan03/Taxora/releases/tag/android-debug-v1.0.10

Screenshots: see `Taxora-1.0.10-ui-screenshots.zip` on the same prerelease.

## UI verification

All 16 rendered screens were viewed: Home (empty, with client, dark), Clients list, New client (empty, filled), Client detail, Federal estimate (empty, filled, errors), Estimate result, Forms list (all, Business filter), Form detail, and Settings (light, dark). Layout, spacing, color contrast, labels, inline errors and both themes look consistent.

Limits: the screens are rendered on the JVM with Robolectric at 411 x 914 dp and 420 dpi. They were not checked on a real phone or emulator, so keyboard behavior, real font rendering, system bars and small or large screens are still open.

Local build command (needs Android SDK 35 and Java 17):

```bash
cd android
gradle testDebugUnitTest assembleDebug
```

Install on a phone with USB debugging:

```bash
adb install -r Taxora-1.0.10-debug.apk
```

## Changes in 1.0.10

- Version 1.0.10-debug (versionCode 10010). The workflow tag is `android-debug-v1.0.10`.
- Settings says the client records are stored only on the phone and are not encrypted, and that uninstalling the app or an update that cannot be installed in place deletes them.
- No calculator changes. The web-wrapper APK (`com.taxora.web`) also takes version 1.0.10 from `taxora/__version__.py`.
- **Owner signing key (BUG-014).** `android/app/build.gradle.kts` reads the keystore path from `TAXORA_KEYSTORE`, with `TAXORA_KEYSTORE_PASSWORD`, `TAXORA_KEY_ALIAS` and `TAXORA_KEY_PASSWORD` (the same variable names as the web wrapper). When `TAXORA_KEYSTORE` is set, the release build is signed with that owner key. When it is not set, the release build is signed with the runner's debug key for local testing only; that key changes on each runner and cannot update an installed app.
- **Version overrides.** `-PtaxoraVersionCode=...` and `-PtaxoraVersionName=...` override the defaults (10010 and `1.0.10-debug`); the upgrade test uses this to build 10009 and 10010 from the same tree.
- **In-place upgrade test (BUG-014).** New instrumentation tests in `android/app/src/androidTest/java/com/taxora/mobile/UpgradeTests.kt`: `UpgradeSeedTest` writes one client to the app's real `SharedPreferences` store (`ClientStore.saveClients` now uses `commit()`), and `UpgradeVerifyTest` checks that `versionCode` is 10010 and the seeded client (name, filing status, state, created time) is still readable. `scripts/android_upgrade_test.sh` builds the old APK (10009), seeds it, builds the new APK (10010), installs it with `adb install -r` over the old one (no uninstall), and runs the verify test. The script writes `upgrade-*.log` files in the repository root.
- **CI job.** `.github/workflows/android-debug.yml` has a new `upgrade` job that runs the script on an Android 15 (API 35) x86_64 emulator and uploads the logs. The main build job also builds an owner-signed release APK and uploads it as the artifact `Taxora-android-owner-signed-apk` (and adds it to the prerelease) when the repository secret `TAXORA_KEYSTORE_BASE64` exists. The keystore file is decoded only into `$RUNNER_TEMP` and deleted after the build.
- **Still unverified (updated 2026-12-30):** the upgrade job and signed release build have not run in the build container (no Android SDK, emulator or real phone). The web-wrapper release and publish workflows now fail closed when the owner secrets are missing; `scripts/create_android_keystore.sh` creates the keystore. `scripts/check_android_signing.py` and tests check the signing preflight. The owner must create the keystore and add the four repository secrets (`TAXORA_KEYSTORE_BASE64`, `TAXORA_KEYSTORE_PASSWORD`, `TAXORA_KEY_ALIAS`, `TAXORA_KEY_PASSWORD`); keep a safe copy of the key file and passwords, because a lost key blocks in-place updates. A real-phone in-place update is still an owner check.

## UI/UX design source

The interface uses [nicohodt/claude-code-ui-ux-skill](https://github.com/nicohodt/claude-code-ui-ux-skill) (UI/UX Pro Max):

- Generated design system: `design-system/taxora-android/MASTER.md` (query: `tax preparation finance accounting mobile app professional`, variance 3, motion 2, density 5).
- Mobile override: `design-system/taxora-android/pages/app.md`.
- Stack guidance: Jetpack Compose rules for semantics, event-based navigation and accessibility.
- Interface rules used: bottom navigation with four items, 48dp minimum touch targets, visible labels, errors near fields, validate on submit, accessible color contrast, light and dark themes, no emoji as icons, no gradients or heavy motion.

## Project layout

| Path | Purpose |
|---|---|
| `android/app/src/main/java/com/taxora/mobile/tax/` | Pure Kotlin calculator and generated 2025 IRS tax table |
| `android/app/src/main/java/com/taxora/mobile/data/` | Local client and preference store |
| `android/app/src/main/java/com/taxora/mobile/ui/` | Compose screens and shared components |
| `android/app/src/main/java/com/taxora/mobile/ui/theme/` | Palette, typography and shapes |
| `android/app/src/test/java/` | JUnit tests for the calculator and Robolectric/Roborazzi UI tests with screenshots |
| `android/THIRD_PARTY_LICENSES/` | Plus Jakarta Sans and UI/UX Pro Max license texts |

## Next steps for Android

- Add full calculator coverage and shared test vectors with the desktop engine.
- Add encrypted storage and document import/export.
- Add PDF generation or a share flow that uses the desktop engine.
- Add release signing and Play Store metadata when the owner creates a signing key and account.
