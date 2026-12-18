"""Headless tests for theme token resolution and WCAG contrast of body text."""
import json
from pathlib import Path
import unittest

from taxora.ui_kit import theme

REPOSITORY = Path(__file__).resolve().parents[1]
TOKENS_FILE = REPOSITORY / "design-system" / "taxora" / "tokens.json"


class TokenResolutionTests(unittest.TestCase):
    def test_light_tokens_match_design_system_file(self):
        data = json.loads(TOKENS_FILE.read_text(encoding="utf-8"))
        colors = data["color"]
        light = theme.resolve_tokens("light")
        for name, entry in colors.items():
            self.assertEqual(light[name], entry["$value"].upper(), name)

    def test_every_mode_resolves_the_same_token_names(self):
        self.assertEqual(set(theme.resolve_tokens("light")), set(theme.resolve_tokens("dark")))

    def test_dark_mode_uses_documented_dark_palette(self):
        dark = theme.resolve_tokens("dark")
        self.assertEqual(dark["background"], "#111827")
        self.assertEqual(dark["card"], "#1F2937")
        self.assertEqual(dark["foreground"], "#F9FAFB")
        self.assertEqual(dark["muted-foreground"], "#CBD5E1")
        self.assertEqual(dark["border-strong"], "#64748B")
        self.assertEqual(dark["destructive"], "#FCA5A5")

    def test_resolution_is_a_fresh_copy(self):
        first = theme.resolve_tokens("light")
        first["background"] = "#000000"
        self.assertEqual(theme.resolve_tokens("light")["background"], "#F8FAFC")

    def test_accent_changes_only_selection_and_focus(self):
        base = theme.resolve_tokens("light")
        blue = theme.resolve_tokens("light", accent="blue")
        changed = {name for name in base if base[name] != blue[name]}
        self.assertTrue(changed)
        self.assertTrue(changed <= {"focus", "selection", "selection-foreground"}, changed)
        for diagnostic in ("destructive", "warning", "foreground"):
            self.assertEqual(base[diagnostic], blue[diagnostic])

    def test_unknown_mode_and_accent_are_rejected(self):
        with self.assertRaises(ValueError):
            theme.resolve_tokens("sepia")
        with self.assertRaises(ValueError):
            theme.resolve_tokens("dark", accent="magenta")

    def test_single_token_lookup(self):
        self.assertEqual(theme.resolve_token("dark", "foreground"), "#F9FAFB")
        with self.assertRaises(KeyError):
            theme.resolve_token("dark", "no-such-token")

    def test_every_value_is_a_six_digit_hex_colour_or_font(self):
        for mode in theme.MODES:
            for name, value in theme.resolve_tokens(mode).items():
                if name.startswith("font-"):
                    self.assertTrue(value)
                else:
                    self.assertRegex(value, r"^#[0-9A-F]{6}$", f"{mode}:{name}")


class ContrastTests(unittest.TestCase):
    def test_contrast_ratio_reference_values(self):
        self.assertAlmostEqual(theme.contrast_ratio("#000000", "#FFFFFF"), 21.0, places=2)
        self.assertAlmostEqual(theme.contrast_ratio("#FFFFFF", "#FFFFFF"), 1.0, places=2)
        self.assertAlmostEqual(theme.contrast_ratio("#777777", "#FFFFFF"), 4.48, places=1)

    def test_body_text_meets_4_5_to_1_in_both_themes(self):
        for mode in theme.MODES:
            for accent in (None, "blue", "green"):
                tokens = theme.resolve_tokens(mode, accent)
                for surface in ("background", "card", "muted"):
                    for text in ("foreground", "muted-foreground"):
                        ratio = theme.contrast_ratio(tokens[text], tokens[surface])
                        self.assertGreaterEqual(
                            ratio, theme.BODY_TEXT_MIN_RATIO,
                            f"{mode}/{accent}: {text} on {surface} is {ratio:.2f}:1")

    def test_selected_text_meets_body_minimum(self):
        for mode in theme.MODES:
            for accent in theme.ACCENTS:
                tokens = theme.resolve_tokens(mode, accent)
                ratio = theme.contrast_ratio(tokens["selection-foreground"], tokens["selection"])
                self.assertGreaterEqual(ratio, theme.BODY_TEXT_MIN_RATIO, f"{mode}/{accent}")

    def test_focus_ring_is_visible_against_background(self):
        for mode in theme.MODES:
            for accent in theme.ACCENTS:
                tokens = theme.resolve_tokens(mode, accent)
                ratio = theme.contrast_ratio(tokens["focus"], tokens["background"])
                self.assertGreaterEqual(ratio, 3.0, f"{mode}/{accent}")

    def test_contrast_ratio_rejects_bad_colour(self):
        with self.assertRaises(ValueError):
            theme.contrast_ratio("red", "#FFFFFF")


if __name__ == "__main__":
    unittest.main()
