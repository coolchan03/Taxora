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
- Runs `gradle testDebugUnitTest assembleDebug`.
- Verifies the APK with `aapt dump badging`.
- Uploads the artifact `Taxora-android-debug-apk` and publishes `Taxora-1.0.2-debug.apk` to the prerelease `android-debug-v1.0.2`.

Latest verified build: workflow run `50842788661` on `main` (2026-12-21). Unit tests, `aapt` check, artifact upload and prerelease publish all passed. Download: https://github.com/coolchan03/Taxora/releases/tag/android-debug-v1.0.2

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
| `android/app/src/test/java/` | JUnit tests for the calculator against desktop engine values |
| `android/THIRD_PARTY_LICENSES/` | Plus Jakarta Sans and UI/UX Pro Max license texts |

## Next steps for Android

- Add full calculator coverage and shared test vectors with the desktop engine.
- Add encrypted storage and document import/export.
- Add PDF generation or a share flow that uses the desktop engine.
- Add release signing and Play Store metadata when the owner creates a signing key and account.
