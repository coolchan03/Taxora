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
- The APK is unsigned and is for sideloading. It is not on Google Play.

## Build and release

Workflow: `.github/workflows/android-debug.yml`

- Runs on pushes to `main` that change `android/**` or the workflow file, and on manual dispatch.
- Uses Java 17, Gradle 8.9, Android SDK platform 35, build-tools 35.0.0.
- Runs `gradle testDebugUnitTest assembleDebug`. The unit test task includes 8 calculator tests and 11 UI tests.
- UI tests use Robolectric 4.14.1 and Roborazzi 1.50.0. They drive the real Compose screens on a Pixel 7 profile at SDK 35 and save 16 PNGs to `android/app/build/outputs/roborazzi/`. They check the client, estimate, forms and theme flows.
- Verifies the APK with `aapt dump badging`, zips the 16 screenshots, uploads the artifacts `Taxora-android-debug-apk` and `Taxora-android-ui-screenshots`, and publishes `Taxora-1.0.2-debug.apk` and `Taxora-1.0.2-ui-screenshots.zip` to the prerelease `android-debug-v1.0.2`. On failure it uploads screenshots and test XML for diagnosis.

Latest verified build: workflow run `50850670919` on `main` (commit `649860d`, 2026-12-21). All 19 tests passed, the APK was built and verified, 16 screenshots were captured, and the prerelease assets were updated. APK: 16,595,541 bytes, SHA-256 `9d14fc92777f85276d51b4b336c9f33fc800ec47a4a1bf2b973b07269a308108`.

Download: https://github.com/coolchan03/Taxora/releases/tag/android-debug-v1.0.2

Screenshots: see `Taxora-1.0.2-ui-screenshots.zip` on the same prerelease.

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
adb install -r Taxora-1.0.2-debug.apk
```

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
