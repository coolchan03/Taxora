import unittest


class Form709DoneeScreenUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            import tkinter as tk
            cls.root = tk.Tk()
        except Exception as exc:
            raise unittest.SkipTest(f"Tk unavailable: {exc}")
        cls.root.withdraw()

    @classmethod
    def tearDownClass(cls):
        cls.root.destroy()

    def test_add_remove_and_validate_repeatable_rows(self):
        from taxora.ui.return_entry_screen import Form709DoneeScreen

        screen = Form709DoneeScreen(self.root, rows=({"donee": "Alice", "gift": "20000"},))
        self.assertTrue(screen.refresh())
        screen.add_row("Bob", "1000")
        self.assertEqual(len(screen.values()), 2)
        self.assertTrue(screen._entry_pairs[0][0].bind("<Return>"))
        self.assertTrue(screen._entry_pairs[0][1].bind("<Return>"))
        screen.remove_row(*screen._rows[1])
        self.assertEqual(screen.values(), [{"donee": "Alice", "gift": "20000"}])
        screen._rows[0][1].set("-1")
        self.assertFalse(screen.refresh())
        screen.destroy()


if __name__ == "__main__":
    unittest.main()
