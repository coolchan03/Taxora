# Item 14.1 — Single navigation, keyboard-first, theme tokens

Status: headless core built and tested. Not committed. COMPLETION_CHECKLIST.md and PROGRESS.md untouched (per task rules).

## Deviation: package name

The brief asked for `taxora/ui/theme.py` and `taxora/ui/navigation.py`. Not used because `taxora/ui.py` already exists
and `tests/test_workpaper_viewer.py` plus `scripts/verify_ui.py` import `taxora.ui`. A `taxora/ui/` package shadows that
module. The modules live in **`taxora/ui_kit/`** instead:

- `taxora/ui_kit/theme.py`
- `taxora/ui_kit/navigation.py`
- `taxora/ui_kit/__init__.py` (docstring only)

Note: during this session another change created `taxora/ui/__init__.py` (plus `client_list.py`, `diagnostics_panel.py`,
`hoa_screen.py`) in the same worktree. That shadows `taxora/ui.py`, so `tests/test_workpaper_viewer.py` fails with
`cannot import name 'TaxoraApp' from 'taxora.ui'`. This is not from item 14.1 and was not changed here. Whoever owns
`taxora/ui/` needs to resolve the name clash before 3.9/4.10/14.x import either package.

## Public API — theme (`taxora.ui_kit.theme`)

| Name | Purpose |
|---|---|
| `MODES` | `("light", "dark")` |
| `ACCENTS` | `{"blue": {...}, "green": {...}}`, per mode `(focus, selection, selection-foreground)` |
| `BODY_TEXT_MIN_RATIO` | `4.5` (WCAG AA body text) |
| `NON_TEXT_MIN_RATIO` | `3.0` (focus/boundary) |
| `resolve_tokens(mode, accent=None) -> dict[str, str]` | Fresh copy of every token. Raises `ValueError` for unknown mode or accent. |
| `resolve_token(mode, name, accent=None) -> str` | One token. Raises `KeyError` for an unknown name. |
| `contrast_ratio(fg, bg) -> float` | WCAG 2.x ratio for `#RRGGBB`. Raises `ValueError` otherwise. |

Token names (same set in both modes): `primary`, `on-primary`, `secondary`, `on-secondary`, `accent`, `on-accent`,
`background`, `foreground`, `card`, `card-foreground`, `muted`, `muted-foreground`, `border`, `border-strong`,
`destructive`, `on-destructive`, `ring`, `focus`, `selection`, `selection-foreground`, `warning`, `font-heading`, `font-body`.

Sources:
- Light colour tokens equal `design-system/taxora/tokens.json` (enforced by a test). `border-strong`, `focus`,
  `selection`, `warning` come from `design-system/taxora/pages/preparation.md`.
- Dark values come from `preparation.md` (background, card, foreground, muted-foreground, border-strong, destructive).
  The other dark values are chosen here to keep the same roles. They are not in any source file yet. Review them.

Accent rule: an accent changes only `focus`, `selection` and `selection-foreground`. Diagnostic colours (`destructive`,
`warning`) never change.

Font note: `tokens.json` specifies Atkinson Hyperlegible. `MASTER.md` says Poppins/Open Sans, and `preparation.md` says
Segoe UI 10 for Windows labels and Consolas for amounts. The token file was followed. Font choice is still open. The
Tk layer should use Segoe UI/Consolas until that is decided.

Accessibility guarantees (tested for every mode and accent): body text (`foreground`, `muted-foreground`) on
`background`, `card` and `muted` is at least 4.5:1. `selection-foreground` on `selection` is at least 4.5:1. `focus` on
`background` is at least 3:1.

## Public API — navigation (`taxora.ui_kit.navigation`)

| Name | Purpose |
|---|---|
| `Screen(key, title, shortcut, contexts=frozenset({"any"}))` | Frozen dataclass. A screen is visible when the context is in `contexts` or `"any"` is in it. |
| `ANY_CONTEXT`, `BACK_SHORTCUT = "alt+left"`, `FORWARD_SHORTCUT = "alt+right"` | Constants |
| `normalise_shortcut(text) -> str` | Lower case, modifiers in fixed order `ctrl, alt, shift, meta`, then one key. `"1+CTRL"` gives `"ctrl+1"`. |
| `NavigationModel(screens, start)` | One model for the whole app. Duplicate keys or shortcuts, an unknown start screen, or a bad shortcut raise `ValueError`. |

`NavigationModel` methods and properties:
- `current`, `context`, `screen(key)`, `is_visible(key)`
- `set_context(context)`: sets the context. Empty string raises `ValueError`.
- `visible_screens()`, `shortcut_map()`: only what is visible in the current context.
- `navigate(key) -> bool`: False for the current screen, a hidden or unknown key.
- `back()`, `forward()`, `can_go_back()`, `can_go_forward()`. History entries that are hidden in the current context are skipped.
- `handle_shortcut(text) -> bool`: runs back, forward, or a screen jump for a chord. Returns True only when the screen changed.

Intended use for the Tk layer: bind one key handler to `handle_shortcut`, render `visible_screens()` as the single
navigation list, and call `set_context` when the open entity changes (for example `"client"` or `"return"`).

## Tests

- `tests/test_ui_theme.py`: 13 tests. Light tokens against `tokens.json`, dark palette values, accent scope, bad
  mode/accent/token, hex format, contrast reference values, body-text 4.5:1 in both themes over every accent, focus 3:1.
- `tests/test_ui_navigation.py`: 14 tests. Start state, validation, context filtering, history and forward clearing,
  back/forward round trip, hidden-screen refusal, history skipping on context change, shortcuts (case and order
  insensitive), back/forward shortcuts, shortcut map.

Commands (repo root):

```
python -B -m unittest discover -s tests -p "test_ui_theme.py"
python -B -m unittest discover -s tests -p "test_ui_navigation.py"
python -B -m unittest discover -s tests -p "test_ui_*.py"
```

Last run: theme 13 OK, navigation 14 OK, `test_ui_*` pattern 70 OK.
Pre-existing failure, not from this item: `test_workpaper_viewer.py` (see the `taxora/ui` clash above).

## Not done

- No Tk wiring. `taxora/ui.py` and `taxora/ui_theme.py` are unchanged and do not use these modules yet.
- No compact table, keyboard-binding or screen-by-screen work (that is 14.2–14.5).
- Dark-mode screenshots and a real-contrast check on the live Tk widgets are not done (no GUI run here).
- Not committed. No git index changes.
