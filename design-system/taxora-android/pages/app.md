# Taxora Android app override

This page adapts the generated `design-system/taxora-android/MASTER.md` to a mobile tax workspace. It uses UI/UX Pro Max from `nicohodt/claude-code-ui-ux-skill` at the current `main` commit.

## Basis and fit

- Generator query: `tax preparation finance accounting mobile app professional` with variance 3, motion 2, density 5.
- Result profile: professional finance palette, trust blue plus profit green on dark, Plus Jakarta Sans, minimal style.
- The generated landing-page pattern (App Store landing) does not fit an app workspace. It is replaced here by a bottom-navigation app shell with focused tools.
- Stack query: Jetpack Compose accessibility, semantics and event-based navigation.
- UX queries: touch target size (44px minimum; use 48dp), inline validation on submit, error messages near fields, predictable back behavior, screen state preservation.

## App decisions

- **Navigation:** four bottom tabs: Home, Clients, Forms, Settings. Detail flows (estimate, new client, client detail, form detail) open as full screens with a back arrow. Back returns from a result to its inputs first, then closes the flow.
- **Home:** one primary action (Start estimate), two workspace shortcuts, recent clients, and an explicit estimate-scope card. No hero images, carousels, charts or fake ratings.
- **Estimate:** status and income fields with visible labels; blank means zero; errors show under the field on submit; loss is a labeled toggle instead of a minus key; result replaces the form and keeps Edit inputs.
- **Clients:** local list with search, empty state, add screen and delete confirmation. The client record holds only name, filing status, state and creation time.
- **Forms:** searchable reference catalogue with category filters and a clear note that PDF filling is desktop-only.
- **Touch:** buttons and selectable rows are at least 48dp high; chips keep the Material minimum touch area.
- **Type:** Plus Jakarta Sans, base body 16sp, body 14sp, muted 13-14sp, line height 1.4-1.5; headings 20-32sp.
- **Color:** trust blue `#1E40AF` (light) / `#93C5FD` (dark text accent), profit green CTA `#059669` with near-black text `#0B1220` (5.5:1 contrast), light background `#F8FAFC`, dark background `#0F172A`, card `#101A34` in dark. Muted text passes 4.5:1 in both themes.
- **Motion:** subtle by default. Screen changes are immediate; pressed states and chips use Material defaults. No continuous or scroll animation.
- **Icons:** Material outlined vector icons only; icons inside labeled buttons use a null content description; back buttons have "Back".
- **State:** form inputs, filters and clients are hoisted in the app shell so they survive tab changes. Client and theme data persist in private app storage.

## Verification checklist

- [x] No emoji as icons; vector icons only.
- [x] Visible labels; errors beside fields, not only at the top.
- [x] Touch targets at least 48dp for primary controls.
- [x] Light and dark themes defined; contrast checked for text and CTA.
- [x] Back behavior handled for full-screen flows.
- [x] Build, unit tests and UI flow tests run in GitHub Actions.
- [x] Rendered screens reviewed in light and dark via JVM screenshot tests (Robolectric + Roborazzi, Pixel 7 profile, 16 screens).
- [ ] Real-device visual check in light and dark (open; no emulator or phone in this workspace).
