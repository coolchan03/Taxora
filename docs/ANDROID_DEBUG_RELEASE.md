# Taxora Android debug release

Release tag: `android-debug-v1.0.2` (prerelease)

Assets: `Taxora-1.0.2-debug.apk` and `Taxora-1.0.2-ui-screenshots.zip` (16 PNGs)

- Package: `com.taxora.mobile`
- Version name: `1.0.2-debug`
- Version code: `10002`
- Min SDK: 26 (Android 8.0)
- Target SDK: 35
- Build: debug, unsigned
- Built by: `.github/workflows/android-debug.yml` (run 50850670919 on `main` at commit `649860d`, success)

Size: 16,595,541 bytes

SHA-256: `9d14fc92777f85276d51b4b336c9f33fc800ec47a4a1bf2b973b07269a308108`

Download: https://github.com/coolchan03/Taxora/releases/tag/android-debug-v1.0.2

The release tag object stays at its first target commit; the workflow replaces both assets on each successful build from `main`.

This is a sideload test build. It is not for filing and is not on Google Play.

The build contains a 2025 federal estimate (standard deduction only), a local client list, a form reference catalogue and light/dark themes. See `docs/ANDROID_APP.md` for scope and limits.
