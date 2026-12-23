# Taxora web app and Android web wrapper

Status: built and tested in desktop Chromium. **Not full parity with the desktop app.** Not published yet.

## How it works

- `web/` is a static app. The desktop Python package runs in the browser with Pyodide 0.29.5 (Python 3.13) in a
  web worker. There is no server and no tax logic in JavaScript.
- Pyodide, `cryptography`, `Pillow`, `sqlite3`, `pypdf` and the blank IRS forms are downloaded at build time, checked
  against SHA-256 (`web/pins.json`, form pins) and served by the app itself. Nothing comes from a CDN at run time.
- A strict Content Security Policy allows only the app's own files.
- `android-web/` packages the same build in a WebView (`com.taxora.web`). It asks for **no permissions**, including
  no `INTERNET`. It is separate from the native app in `android/`, which is unchanged.

## Client data

- A client file is the desktop's `.taxora` password container (AES-256-GCM, scrypt n=2^17). Only that encrypted form is
  written to IndexedDB. If encryption fails its self-test, client storage is switched off.
- A password of 8 or more characters is required. There is no recovery.
- Files move both ways: export from the web opens with the desktop code; desktop client files (encrypted or not) and
  password backups import. An unencrypted file is encrypted on import.
- The optional "label shown while locked" is **not** encrypted.
- While a client is unlocked, its data is readable in the page's memory. There is no automatic lock.
- One tab or window at a time.
- Clearing the site's or app's data, or uninstalling, deletes the clients. A browser may also evict storage. Export.
- On GitHub Pages, every site under the same `<account>.github.io` address shares one browser origin, so another site
  of that account could read or delete the stored (encrypted) files and the labels. Use a custom domain to isolate it.

## Present

| Feature | Notes |
|---|---|
| Form 1040 from entered data, 2024, 2025, 2026 | Same engine call as the desktop. Schedules 1-3 have labelled fields with that year's captions; other worksheets are still JSON |
| Spreadsheet entry | W-2, 1099-R, 1099-INT, 1099-DIV, 1099-NEC, stock sales (Form 8949, with CSV import), K-1s from 1065, 1120-S and 1041, dependents, rentals, assets. Same rules module as the desktop (`taxora/entry_grids.py`) |
| Live preview | On or off; the entered values on the official page, drawn in memory by pdf.js 5.4.394 (Apache-2.0, pinned, served by the app) |
| Form 6765 Section G entry; K-1 sets from an allocation workpaper | Print page and Form 6765 screen |
| Clients: create, unlock, lock, delete, change password, export, import | Individual, 1065, 1120, 1120-S |
| Entry screens for every 2025 form with a checked field map | Save, diagnostics, and the desktop's "Calculate" for the forms that have it |
| Print 2025 entries onto the official forms | Page content identical to the desktop in the tested case |
| 2026 screens and 2026 review PDFs | As on the desktop; not for filing |
| 2018-2023 Form 1040 core | Calculation only. Labelled entry screens; nothing is saved |
| State workpapers | Off until turned on; unsupported; unverified states labeled. Printing needs you to pick the blank official PDF |
| Desktop command-line JSON calculations | 28 routes, "More > Workpapers" |
| Offline use | Web: after the first load; blank forms after first print or "Get all forms". Android: always |

## Not present

- Reading documents (OCR, document intake), the local AI assistant (`tax_assistant`) and MCP tools.
- HOA (1120-H) qualification window, workpaper viewer, return evidence viewer, identity review.
- Audit log viewer, preparer name (audit shows "unknown").
- Backup with a 32-byte key file (export the client file instead). Restore of key-file backups.
- Prior-year client copy/roll-forward, engagements, firm directory, approvals, return revision binding, Aera import.
- CLI routes that write PDFs or open a return database (`--hoa-pdf`, `--form1065-pdf`, reviewed-workpaper binding).
- 2024 official-form printing; any 2018-2023 printing. Saving 2026, prior-year or state entries.
- Labelled fields for the 1040 screen's worksheets beyond Schedules 1-3, and for the workpaper routes (JSON only).
- E-filing (not in the desktop either).

Everything in `docs/WHAT_IS_MISSING.md` about the engine applies here too.

## Build and test

```bash
python web/build.py --zip          # web/dist/ and web/taxora-web-<version>.zip (about 33 MB)
python web/serve.py                # http://127.0.0.1:8080
node web/tests/e2e.mjs             # needs Playwright, Chromium, and a Python with the package's dependencies (PYTHON=...)
gradle -p android-web assembleDebug   # after web/build.py; Android SDK 35, Java 17+, Gradle 8.9 or later
```

The web app must be served over HTTPS (or from 127.0.0.1); opening `index.html` as a file does not work.
If the IRS replaces a pinned form, the build stops until the pin is reviewed.

## What was tested

In Chromium at 390x844 and 1366x900: the 1040 result equals the desktop engine's output byte for byte for one synthetic
return; encrypted storage, unlock, refusals, export/import with the desktop code; a printed PDF identical to the
desktop's; offline reload; 2026 calculation and review PDF; one workpaper route compared with the desktop command; the
state switch and unverified label; no requests off the app's origin and no console errors. The Android contract (origin,
headers, save/print/export bridge) was **simulated in Chromium**.

**Not tested:** the APK on a phone or emulator (no hardware virtualisation was available), Firefox, Safari/iOS, screen
readers, large real returns, low-memory phones. The engine needs a current browser or Android System WebView.
Before relying on the APK: install it, create a practice client, save, close and reopen, import, export and print.

## Publishing (manual)

Workflows: `web-android.yml` builds and tests and keeps artifacts only. `publish-web-android.yml` runs only when started
by hand, takes `release_tag`, attaches the web zip and APK to that release, and optionally deploys to GitHub Pages.

The owner must:

1. Merge the branch to the default branch (GitHub only offers "Run workflow" for workflows there).
2. Settings > Pages > Build and deployment > Source: **GitHub Actions** (a private repository needs a paid plan).
3. For a properly signed APK, create a keystore once and keep it safe:
   `keytool -genkeypair -v -keystore taxora.jks -alias taxora -keyalg RSA -keysize 4096 -validity 10000`
   Then add repository secrets `TAXORA_KEYSTORE_BASE64` (`base64 -w0 taxora.jks`), `TAXORA_KEYSTORE_PASSWORD`,
   `TAXORA_KEY_ALIAS`, `TAXORA_KEY_PASSWORD`.
4. Actions > Publish web app and Android APK > Run workflow, with the release tag (for example `v1.0.5`).

Without the secrets the APK is named `...-DEBUG-SIGNED.apk`. Its key differs on every build, so it cannot be updated in
place: installing a newer one means uninstalling, **which deletes the clients on the phone**. Export them first.
