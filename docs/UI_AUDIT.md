# UI audit against ui-ux-pro-max

2026-12-23, branch `work/r7-ui`. Source of rules: the pinned skill (`.claude/skills/ui-ux-pro-max`, ux domain and
design-system search) and `design-system/taxora/MASTER.md`. All data was synthetic.

How it was checked:
- Web: axe-core (WCAG 2 A, AA, 2.1, 2.2 and best practice) plus screenshots looked at, at 320, 390, 820 and 1366 px wide, light and dark. Chromium only.
- Desktop: screenshots under Linux at 100, 125 and 150 %, 1366x768 and 1920x1080, with a substitute font.
- Not done: a run on Windows, on a real phone, or with a screen reader; no user testing.

## Web and Android

| Rule | Finding | Result |
|---|---|---|
| Contrast 4.5:1 text, 3:1 controls | Text passed. Box and button outlines were about 1.5:1 | Fixed: outlines at least 3:1 in both schemes |
| Error placement | Errors appeared away from the field; an engine refusal could blank the page | Fixed: beside the field, plus a summary that jumps to it |
| Keep input after errors | Unsaved entries were lost on leaving the screen or on a refusal | Fixed: kept until saved or the client is locked |
| Blank required lines | 1040 screen refused with one message for all | Fixed: marked at each field |
| Touch target 44 px | Two 20 px links; 22 px check boxes; small preview buttons | Fixed. Check boxes are 24 px with a clickable label |
| Keyboard | Grid area could not be reached by keyboard; no Ctrl+S | Fixed |
| Focus visible | Passed | |
| Navigation icons and labels | Text only | Fixed: own line icons with the words kept |
| Page title | Always "Taxora" | Fixed: names the screen |
| Loading and failure | Start-up failure had no way on | Fixed: "Try again" |
| Screen reader announcements | Whole result tables were live regions | Fixed: one short sentence |
| Password | No way to see what was typed | Fixed: Show / Hide on every password box |
| State clarity | The open client was listed as "Locked client" with a password box | Fixed |
| Destructive actions apart | Delete sat beside Export | Fixed: moved to the far side; still asks first |
| Imported client name | An imported client showed only "Locked client" and a code | Fixed: the import form takes a label (it is stored outside the encrypted file, so it cannot travel with it) |
| Plain words | Raw codes such as "single", "mfj" | Fixed for filing status and yes/no |
| Dark mode | Followed the device only | Fixed: More > About > Appearance |
| Reduced motion | Passed | |
| Horizontal scroll | None on the page; grids scroll inside their own frame | |
| Sticky bar | axe reports a field partly under the save bar on a tablet | Not fixed: depends on scroll position; focus scrolls the field clear |
| JSON entry | Schedules 1-3, 2018-2023 and Section G were typed as JSON or missing | Fixed. Other 1040 worksheets and workpaper routes remain JSON |
| Web fonts in MASTER | Poppins and Open Sans come from a CDN | Not adopted: the app makes no outside request |

## Desktop

| Rule | Finding | Result |
|---|---|---|
| Real labels | 200 boxes read only "Amount", "No" or "Field N" | Fixed from the printed forms; `tests/test_caption_quality.py` guards it |
| Contrast 3:1 controls | Faint outlines, white outlines in dark mode | Fixed |
| Clear at 125-150 % | The program did not declare its scaling, so Windows would stretch and blur it | Fixed in code; **not seen on Windows** |
| Clipped text | At 150 % on 1366x768: Settings ran off the right edge; the Clients and Approvals buttons were below the window; "Undo delete" and amounts were cut; fixed column widths | Fixed |
| Small screens | The window opened at 1240x800, larger than a 1024x768 screen | Fixed: it opens to fit; checked at 1008x688 with and without the preview |
| Response while typing | Form search ran on every letter (0.2-0.5 s each) | Fixed: runs once after a 0.25 s pause, or on Enter |
| Empty states | Clients, Problems and Approvals were blank tables | Fixed |
| Header alignment | Headings centered over left-aligned text | Fixed |
| Keyboard | Ctrl+1 to 8, grid keys, F8 | Passed |
| Screen reader | Tk exposes almost nothing to screen readers | Not fixed: a limit of the toolkit. The web app is the accessible route |
| Employer text in the grid cell | Long text is cut in the cell | By design; the whole text is in the detail below |
| Fonts | Sizes are fixed at 9-16 pt | Not changed: they follow the Windows display scale, not the separate text-size setting |

## New layout (owner's request)

Spreadsheet on top with detail below, and a live preview, on the desktop and web. The pattern is in MASTER.md. Checked
with 1, 50 and 500 rows. Limits of what the engine takes from a grid are in `docs/WHAT_IS_MISSING.md`.
