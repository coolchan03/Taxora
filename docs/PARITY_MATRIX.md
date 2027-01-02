# Web, Android and Windows parity matrix (audit BUG-016)

Status: 1.0.10, 2026-12-25. This is the formal parity list the audit asked for. It is checked by
`tests/test_audit_documents.py` so a feature cannot silently move between columns.

Platforms:

- **Windows**: the Tk desktop workspace (`taxora/ui/`), started by `Launch_Taxora.cmd` or the built exe.
- **Web**: the static browser app (`web/`), same Python engine in Pyodide.
- **Android (web wrapper)**: `android-web/`, the web build in a WebView (`com.taxora.web`), no permissions.
- **Android (estimate)**: the separate native Compose app (`android/`, `com.taxora.mobile`), debug estimate only.

| Feature | Windows | Web | Android (web wrapper) | Android (estimate) |
|---|---|---|---|---|
| One return file per person with optional password | Yes (encrypted or plain client file) | Yes (download `.taxora`, optional password) | Yes | No |
| Opt-in schema-v2 client copy and one v2 return (synthetic only, unencrypted) | Yes (desktop Audit screen: open a v2 return or save a separate v2 copy; no automatic cutover) | No | No | No |
| Encrypted one-person draft that resumes after reload or app eviction | Not needed (client files are saved) | Yes (automatic draft in IndexedDB with a non-extractable key; Resume or Discard) | Yes | No |
| Remembered grid/detail split | Yes (paned grid screen, saved in workspace-settings.json) | Yes (drag handle or arrow keys, saved in this browser) | Yes | No |
| Encrypted client files on the device | Yes (AES-256-GCM + scrypt) | Yes (IndexedDB holds only encrypted files) | Yes | No (unencrypted SharedPreferences) |
| Spreadsheet entry grids (W-2, 1099s, 8949, K-1, rentals, assets) | Yes | Yes | Yes | No |
| Live preview of the draft official form | Yes | Yes | Yes | No |
| Form 1040 calculation from entered lines (2024, 2025, 2026) | Yes | Yes | Yes | No (2025 estimate only) |
| Entry screens for 164 mapped 2025 forms | Yes | Yes | Yes | No (form reference list) |
| Calculate button on a screen (standalone form calculation) | Yes (58 forms) | Yes (same 58 forms) | Yes | No |
| Print 2025 entries onto official forms | Yes | Yes | Yes | No |
| Form 6765 Section G screen | Yes | Yes | Yes | No |
| K-1 set from an allocation workpaper | Yes | Yes | Yes | No |
| Offline use | Yes | Yes (after first load) | Yes | Yes |
| 2026 screens and review PDFs | Yes | Yes | Yes | No |
| 2018-2023 Form 1040 core calculation | Yes | Yes | Yes | No |
| State workpapers (switched off, unreviewed) | Yes | Yes | Yes | No |
| Desktop command-line workpaper routes (JSON) | Yes | Yes (28 routes) | Yes | No |
| Document reading (OCR) of scans and photos, local AI assistant, MCP tools | Yes | No | No | No |
| HOA (1120-H) workpaper viewer | Yes | No | No | No |
| Approvals screen and approved-value posting | Yes | Yes (reads text PDFs only) | Yes (same) | No |
| Audit log viewer, preparer name, revision restore | Yes (Audit screen: history, saved revisions, restore as a new revision) | Yes (History list, preparer name, saved revisions and restore) | Yes (History list, preparer name, saved revisions and restore) | No |
| Backup with a 32-byte key file; restore it | Yes | Restore only (save the encrypted client file to back up) | Restore only | No |
| Prior-year client rollover and proforma carryovers | Yes (keep a validated prior-year opening record; not posted; no automatic proforma amounts) | Yes (same, under More > Prior-year opening) | Yes (same) | No |
| Approve and print filing copies | Yes (Filing copies button) | Yes (More > Filing copies, and on state forms) | Yes (same) | No |
| E-filing and acknowledgments | No (filing states recorded only; `submit_efile` refuses) | No | No | No |

Notes:

- No feature in any column makes a return filing-ready. Every platform prints review copies marked not for filing.
- Web/Android one-person recovery: the web app and Android web wrapper keep an automatic encrypted draft in IndexedDB
  and offer Resume or Discard after a reload or eviction, so the in-memory session is not lost before a file is saved.
  The native Android estimate companion has no return flow.
- Android signing (BUG-014): both Android builds run a fail-closed owner-signing preflight and sign the release APK with
  the owner's keystore when the repository secrets exist (`TAXORA_KEYSTORE_BASE64`, `TAXORA_KEYSTORE_PASSWORD`,
  `TAXORA_KEY_ALIAS`, `TAXORA_KEY_PASSWORD`). Without them the APK is debug-signed, cannot update in place, and
  uninstalling deletes the clients stored on the phone. Export first. The native app has a CI in-place upgrade test
  (10009 to 10010); it was not run in the build container. Owner secrets and a real-device check remain open.
- Android (estimate) is a separate debug companion. It is not the canonical Android app for return preparation.
- State packages stay off and no state or caption has had a second-person review; the sign-off sheets are `docs/STATE_REVIEW.md`
  and `docs/CAPTION_REVIEW.md`. Storage-v2 files are synthetic development data only and are not encrypted.
