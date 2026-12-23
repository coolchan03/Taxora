# Windows test checklist

For the owner to run on a Windows PC. Use plain steps. Write PASS or FAIL on each line, and for any FAIL write
what you saw and the screen name. Use a test folder, not real client files, for the first run.

## What the build already checks

Every run of **Build Windows exe** starts the finished exe on a Windows Server 2025 machine and uses it with real keys,
clicks and Windows file dialogs (`packaging/smoke_windows.py`). If any of this fails, the run is red and nothing is
attached to a release. The exe has no test hook. Screenshots are in the run's **Taxora-windows-screenshots** artifact.

- `--version` ends with code 0. The main window opens from a plain start, stays open, and closes with code 0.
- A practice client is created and opened with the keyboard; one Form 1040 amount is entered and saved with Ctrl+S; after
  closing, the client file holds it; after a second start it is still on the screen.
- Form 4952 is calculated from its **Calculate** button, and the result is in the saved file.
- **Create PDF** writes the client copy, and both forms' amounts are in the PDF's text.
- **Back up this client** writes a backup, and the repository's code restores it with the right figures.
- All eight screens open without an error box, and nothing is written to the exe's error stream.
- The first start uses the light theme, the second the dark theme. The screen is 1920x1080 at 100% scaling.

**Still needs a person** (not checked by the build): SmartScreen and antivirus on a downloaded copy; Windows 10 and
Windows 11 PCs; screens smaller than 1240x800 and display scaling above 100%; whether the printed page looks right and
prints on paper; government and preparer copies; restoring a backup from inside the app; creating a key file; passwords and encrypted
clients; Form 8949 CSV and K-1 loading; document import; jumping from a problem to its field; the HOA screen; every entry
screen other than 1040 and 4952; large real returns; screen readers.

## A. Get the exe

1. Open the GitHub repository in a browser. Click **Actions**.
2. In the left list, click **Build Windows exe**.
3. Click the most recent successful run (green check).
4. At the bottom of the run page, under **Artifacts**, download **Taxora-windows-exe**.
5. Unzip it. You should have a file named `Taxora-<version>.exe`.
6. Put the exe in an empty folder, for example `C:\Taxora-test\`.

If the exe is attached to a GitHub release, you can also download it from the **Releases** page.

Expected: the file is there. It is unsigned, so Windows SmartScreen may warn. Click **More info**, then
**Run anyway**. Record that you saw the warning.

## B. Start and version

1. Open **Windows PowerShell** in `C:\Taxora-test\`.
2. Run: `.\Taxora-<version>.exe --version`
3. Expected output: `Taxora <version> foundation`. Exit code 0. (`echo $LASTEXITCODE` should print `0`.)

Result: PASS / FAIL  
Notes:

## C. Create a client

1. Start Taxora by double-clicking the exe.
2. Use the client list screen (section 14.2 below) and create a new client.
3. Enter a client name, a client number and tax year **2025**.
4. Save. Close Taxora and open it again. The client is still in the list.

Result: PASS / FAIL  
Notes:

## D. Enter a return

1. Open the new client.
2. Enter a simple individual return with a few wage and withholding amounts (test numbers only).
3. Check the diagnostics panel (section 14.4). Click one item. The screen should jump to the field that needs input.
4. Save. Close and reopen. The entered numbers are still there.

Result: PASS / FAIL  
Notes:

## E. Print the set

1. Open the **Print** screen (section 14.5).
2. Choose the government copy, the client copy and the preparer copy for the return.
3. Click the button to build the PDF set. Wait until it finishes.
4. Expected: a PDF is created and the page count is shown.

Result: PASS / FAIL  
Notes:

## F. Open the PDF

1. Open the PDF from the print screen (or from the folder it was saved to).
2. Check that the taxpayer name and numbers appear on page 1 of the 1040.
3. Check that the government copy has no preparer-only notes.

Result: PASS / FAIL  
Notes:

## G. Back up and restore

1. In **Settings**, click **Create a new backup key file** once and keep the file safe (not needed for an encrypted client).
   Create a backup of the client file from the backup option in the app. Note the backup file name and folder.
2. Change one number in the client and save.
3. Restore the backup. Choose the backup file you made in step 1.
4. Expected: the changed number is back to the value from step 1. The restore is recorded in the client audit history.
5. Confirm the restore did not leave a partial file behind.

Result: PASS / FAIL  
Notes:

## H. UI screen list (checklist 14.1 to 14.6)

For each screen, open it, use it for a minute, and check: text is readable, fields are not cut off, keyboard
Tab and Enter work, light and dark themes both look right.

| Section | Screen | Result (PASS / FAIL) | Notes |
|---|---|---|---|
| 14.1 | Navigation (single menu, keyboard shortcuts) | | |
| 14.1 | Light theme | | |
| 14.1 | Dark theme | | |
| 14.1 | Compact tables (sort a column) | | |
| 14.2 | Client list (sort by client number) | | |
| 14.3 | Return entry screen, Form 1040 | | |
| 14.3 | Return entry screen, Form 4562 | | |
| 14.3 | Return entry screen, Schedule C | | |
| 14.3 | Return entry screen, Schedule SE | | |
| 14.3 | Return entry screen, Form 8582 | | |
| 14.3 | Return entry screen, Form 8962 | | |
| 14.3 | Return entry screen, Form 3800 | | |
| 14.3 | Return entry screen, Form 2210 | | |
| 14.3 | Return entry screen, Form 8949 (CSV load) | | |
| 14.4 | Diagnostics panel (click jumps to the input) | | |
| 14.5 | Print screen (government, client and preparer copies) | | |
| 14.5 | Print preview | | |
| 14.6 | HOA editor (Form 1120-H, from its diagnostics) | | |
| 14.6 | Personal return screen | | |
| 13.1 | Save, autosave and status-bar save icon | | |
| 13.3 | Backup and restore screen | | |

Form 1040 items are the ones most people will use first. If a screen you need is not on this list, write it in
Notes under the table.

## I. Summary

- Exe downloaded and `--version` works: PASS / FAIL
- Client created and kept after restart: PASS / FAIL
- Return entered, diagnostics jump, saved: PASS / FAIL
- Print set built, PDF opens: PASS / FAIL
- Backup and restore: PASS / FAIL
- UI screens above: count PASS ___ FAIL ___

Send this page back with the results, the Windows version, and any screenshots of FAIL screens.
