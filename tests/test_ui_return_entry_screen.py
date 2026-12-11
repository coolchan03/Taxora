import os
import unittest

from taxora.return_entry_screen import EntryField, EntrySection


class ReturnEntryScreenUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not os.environ.get("DISPLAY") and os.name != "nt":
            raise unittest.SkipTest("Tk display unavailable")
        import tkinter as tk
        cls.tk = tk

    def setUp(self):
        self.root = self.tk.Tk()
        self.root.withdraw()
        from taxora.ui.return_entry_screen import ReturnEntryScreen
        self.screen = ReturnEntryScreen(self.root, tax_year=2025, sections=(EntrySection(
            "income", "Income", (EntryField("wages", "Wages", "Form 1040", "1a"),)),
        ))
        self.screen.pack()

    def tearDown(self):
        self.screen.destroy()
        self.root.destroy()

    def test_guidance_focus_and_refresh(self):
        self.assertFalse(self.screen.model.ready)
        self.assertEqual(self.screen.target_for(0), "wages")
        self.screen._vars["wages"].set("1200.00")
        model = self.screen.refresh()
        self.assertTrue(model.ready)
        self.assertEqual(self.screen.guidance_list.size(), 0)


if __name__ == "__main__":
    unittest.main()
