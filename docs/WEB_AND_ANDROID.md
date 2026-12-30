# Taxora web app and Android web wrapper

Status: built; tested in desktop Chromium and, for the APK, on an Android emulator. **Not full parity with the desktop app.** Not published yet.

## Changes 2026-12-30

- **Android owner signing by default.** `web-android.yml` and `publish-web-android.yml` require the repository owner secrets for a release when the publish workflow is run with its default inputs. The release build deletes the temporary keystore and checks that exactly one owner-signed APK is produced. Publishing a debug-signed APK requires the explicit `allow_debug_signed_apk` workflow input; the workflow logs a warning and the file keeps `DEBUG-SIGNED` in its name. `scripts/create_android_keystore.sh` creates the keystore for the owner. Owner secrets remain absent, so a published debug-signed APK cannot update an owner-signed install in place.

## Changes 2026-12-29

- **Automatic one-person draft.** The web app and Android web wrapper now keep an encrypted local draft in IndexedDB automatically. The key is a non-extractable WebCrypto AES-GCM key; after a reload or WebView eviction the first screen offers **Resume unsaved return** or **Discard draft**. The draft opens without a password on that device, is deleted when another return starts or is discarded, and is not a backup file. This closes loss of the in-memory one-person session before a file is saved (BUG-015). The older optional password recovery copy remains separate.
- **Android owner signing preflight.** `scripts/check_android_signing.py` fails closed when the owner keystore secrets are missing or incomplete; both Gradle builds and the Android workflows run it. Owner secrets and a real-device in-place update are still open (BUG-014).
- **Historical printing.** Core 2018-2023 Form 1040 review-copy printing is available in the Python engine; the web UI still covers its existing years.

## Changes in 1.0.10 (from the 2026-12-24 audit)

- Row limit: Add row, Duplicate, Paste and Import CSV share one guard. Nothing is inserted above the limit and rows are not changed on refusal (BUG-001).
- Duplicate says the copy is not reviewed (BUG-006). Undo and Redo (Ctrl+Z / Ctrl+Y) cover add, duplicate, paste and delete (BUG-007).
- Saving is revision-aware: writes go through one ordered chain, a reply is applied only while it is still the latest revision, and `grid_put` refuses an older revision or a closed form (`open_id`) (BUG-003).
- Tab after the last grid cell focuses the detail editor; Shift+Tab before the first cell returns to the page controls; F2 focuses the detail editor (BUG-002).
- Form drafts are keyed by return and form with a revision; a slow save never deletes newer typing (BUG-008). A failed or obsolete preview update shows "Preview unavailable" and keeps the entries (BUG-004). Section G joins the unsaved-change guard; a failed "Remove all" keeps the entries (BUG-009).
- The header reads the tax year from the open return and marks it as a draft, not for filing (BUG-005, BUG-022). The one-person flow originally kept work in memory only (BUG-015); the 2026-12-29 automatic encrypted draft now covers a reload or background eviction before a file is saved.
- Still open: parity gaps (BUG-016), Android in-place updates without a stable signing key (BUG-014), owner secrets and real-device checks. See `KNOWN_ISSUES.md`.
- Later in 1.0.10 (second batch):
  - Each entry screen says what it does: entry and print only, or calculate and print (BUG-019). The picker marks screens with a Calculate button, and the screen shows the plain label.
  - State workpapers show a coverage table for all 50 states and DC: switched off and unreviewed, or partial and unreviewed, with entry-screen and print counts. Nothing is marked filing-ready (BUG-013).
  - `docs/PARITY_MATRIX.md` lists each feature for Windows, web, Android (web wrapper) and Android (estimate) (BUG-016).
  - The preview on/off choice and the last form per return are remembered in this browser (display settings only).
  - The one-person return shows a backup status line: not yet saved to a file, or file downloaded. A PDF is named as a draft review copy, not a filing (BUG-015, BUG-022).
  - A CI test forbids new plain `ValueError` refusals in the user-facing modules; new ones must use structured diagnostics with a fix (BUG-010, first guard).
  - Fourth batch (BUG-016): the open client shows a read-only History list from the audit log (No., time in UTC, who, action, detail) on the Clients page and on the one-person return page. More > Preparer name sets the name written in audit entries for new clients, new one-person returns and the open client; this browser keeps the name in local storage for the next visit. Revision restore is still desktop only.
  - Later in 1.0.10 (third batch): the one-person return has an optional encrypted recovery copy in this browser (BUG-015). It is off until you turn it on and choose a recovery password. A random data key is wrapped with that password; the session data is encrypted with the data key and kept in IndexedDB. The copy is refreshed after each save. After a reload or crash, the Return page shows the copy and opens it only with the recovery password. Starting or opening another return deletes it. Turning it off deletes it at once. It is not a backup file: download a file for your records.
  - Later in 1.0.10 (fifth and sixth batches):
    - Saved Revisions on the Clients open card and the one-person Return page lists saved revisions and restores an older one as a new revision. Earlier revisions stay in the file (BUG-016).
    - More > Prior-year opening keeps a validated prior-year return package for the open client as an unposted opening record with its source digest. Replacing an existing record needs a separate confirmation. Nothing is posted to current-year amounts (BUG-020).
    - The grid/detail split can be dragged or moved with the arrow keys and is remembered in this browser. Windows remembers the same split in `workspace-settings.json` (pane persistence).
    - Every plain refusal in the user-facing modules now uses a structured diagnostic with a form or grid, a line, a reason and a fix (BUG-010).
  - Later in 1.0.10 (batches 8-14):
    - 2026 Form 1040 now takes the wired 2026 Schedule 2 and 3 lines (final 2026 form faces). Unsupported 2026 Schedule 2/3 lines still refuse with a message. Business 2026 returns stay calculation-only until the official forms and instructions are final.
    - Filing states: the readiness report says which state the evidence supports (draft to reviewed) and always says e-filing is not available. `submit_efile` refuses; printed copies and saved files are not filings.
    - The desktop workspace can open one opt-in schema-v2 return or save a separate v2 copy (synthetic data only, unencrypted, no automatic cutover). The web app does not open v2 files.
    - Second-person sign-off sheets: `docs/CAPTION_REVIEW.md` with `docs/caption_review_sheet.csv` (captions) and `docs/STATE_REVIEW.md` (states). Both start with zero reviews recorded.
    - Android: owner-keystore signing and an in-place 10009 to 10010 upgrade test are configured in `.github/workflows/android-debug.yml`; they were not run in the build container. Without the owner secrets the APK is debug-signed and cannot update in place.

## The web app is for one person (1.0.9)

Pick the tax year and return type and start: no client number and no password. An encrypted local draft is kept automatically in this browser so a reload or crash does not lose work; the optional password recovery copy is separate (see above).
Save downloads the return file (password optional, asked only then) and can make the PDF of the forms. Open the
file again to continue. The PDF is never password protected. Entry covers tax year 2025. Returns stored by an
earlier web version stay reachable from a link on the first screen. The Android app keeps its client list.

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
- A password of 8 or more characters is required. There is no recovery for stored clients. The optional recovery copy for the one-person return is protected only by its own recovery password and is not a backup.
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
| History (audit log) and preparer name | Show history on the Clients page and on the one-person return page; More > Preparer name |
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
- Backup with a 32-byte key file (export the client file instead). Restore of key-file backups.
- Automatic prior-year proforma amounts and carryover posting (the opening record is kept, not posted), engagements, firm directory, approvals, return revision binding, Aera import.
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
gradle -p android-web assembleRelease # after web/build.py; Android SDK 35, Java 17+, Gradle 8.9 or later
node android-web/tests/device.mjs app.apk   # one running emulator, adb, Playwright; web/dist present
```

The web app must be served over HTTPS (or from 127.0.0.1); opening `index.html` as a file does not work.
If the IRS replaces a pinned form, the build stops until the pin is reviewed.

## What was tested

In Chromium at 390x844 and 1366x900: the 1040 result equals the desktop engine's output byte for byte for one synthetic
return; encrypted storage, unlock, refusals, export/import with the desktop code; a printed PDF identical to the
desktop's; offline reload; 2026 calculation and review PDF; one workpaper route compared with the desktop command; the
state switch and unverified label; no requests off the app's origin and no console errors.

**The APK on an Android emulator.** `web-android.yml` installs the exact APK file it uploads on an Android 15 (API 35)
x86_64 emulator, WebView 124, and uses it (`android-web/tests/device.mjs`). A failure turns the run red and
`publish-web-android.yml` then publishes nothing. Screenshots: the **Taxora-android-screenshots** artifact. It checks:

- the APK has no permission and is not debuggable, starts, and shows no page error, crash or "not responding" in the log;
- the synthetic Form 1040 equals the desktop engine line by line;
- a client is created (one field through the phone's keyboard), saved, the app force-closed, started, unlocked, and the
  entry is there; Form 4952 is calculated and saved;
- Back goes to the previous screen; turning the phone keeps the client open;
- Save PDF through Android's file picker gives the desktop's pages; Print through Android's print screen ("Save as PDF")
  gives a two-page PDF with the amount;
- Export through the file picker opens with the desktop code; delete asks first; import through the picker brings it back;
- the client's name, the password and the database are not readable in the app's stored client files.

The APK contains no test hook. The test can look inside the page only because emulator images are "userdebug" systems, on
which Android allows that for every app. The app is a release build even when signed with a debug key: up to 1.0.6 the APK was
debuggable, so somebody with the phone unlocked and a USB cable could have read an open client.

**Still needs a person or a device:** a real phone (ARM processor) and tablet; Android 8 to 14 and older WebViews; the owner-signed APK
and updating it in place; paper printers; low-memory phones; being pushed out of memory in the background (the client
locks and unsaved typing is lost); Android dark theme; large real returns; TalkBack and other screen readers;
Firefox, Safari/iOS. The engine needs a current browser or Android System WebView. Before relying on the APK, do the same steps
once on your own phone with a practice client.

## Publishing (manual)

Workflows: `web-android.yml` builds and tests and keeps artifacts only. `publish-web-android.yml` runs only when started
by hand, takes `release_tag`, attaches the web zip and APK to that release, and optionally deploys to GitHub Pages.

The owner must:

1. Merge the branch to the default branch (GitHub only offers "Run workflow" for workflows there).
2. Settings > Pages > Build and deployment > Source: **GitHub Actions** (a private repository needs a paid plan).
3. For a properly signed APK, run `scripts/create_android_keystore.sh` (or use `keytool -genkeypair -v -keystore taxora.jks -alias taxora -keyalg RSA -keysize 4096 -validity 10000`) once and keep the keystore and passwords safe. Add repository secrets `TAXORA_KEYSTORE_BASE64` (`base64 -w0 taxora.jks`), `TAXORA_KEYSTORE_PASSWORD`, `TAXORA_KEY_ALIAS`, `TAXORA_KEY_PASSWORD`.
4. Actions > Publish web app and Android APK > Run workflow, with the release tag (for example `v1.0.5`).

By default the publish workflow requires all four owner secrets and refuses the debug-signed APK. To publish a debug-signed APK when the owner secrets are absent, run it with `allow_debug_signed_apk=true`; the workflow logs a warning and the APK keeps `DEBUG-SIGNED` in its name. That key differs on every build, so it cannot update an owner-signed install in place: installing a newer one means uninstalling, **which deletes the clients on the phone**. Export them first.
