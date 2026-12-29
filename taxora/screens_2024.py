"""Tax year 2024 entry screens for Schedule F and Schedule E Part I.

Kept apart from taxora.form_screens (the 2025 print-value screens). Each screen takes
typed fields, requires the reviewed box, and hands the entries to the 2024 rules already
in taxora.schedule_f and taxora.schedule_e. Nothing is computed here and no 2025/2026
form layout is used. Results are review copies, not for filing.

Window: ``python -m taxora entry-2024``. The screens do not save client data.
"""
import json
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path

from taxora import field_map_generated as maps
from taxora.reference_files import reference_path
from taxora.return_entry_screen import EntryField, EntrySection
from .diagnostics import refuse

YEAR = 2024
REFERENCE_DIR = reference_path("federal", "irs", "2024")
YES_NO = ("yes", "no")


@dataclass(frozen=True)
class Screen:
    key: str
    title: str
    fields: tuple
    run: object
    print_form: str = ""


def _money(name, caption):
    return (name, caption, "money", ())


def _choice(name, caption, choices):
    return (name, caption, "choice", tuple(choices))


def _text(name, caption):
    return (name, caption, "text", ())


REVIEWED = _choice("reviewed", "I have reviewed these entries (X)", ("X",))


def _clean(screen, values):
    """Blank money becomes 0; amounts and choices are checked here and named by field."""
    unknown = set(values) - {f[0] for f in screen.fields}
    if unknown:
        raise refuse("Screens 2024", "n/a", f"{screen.title}: unknown field(s) {sorted(unknown)}.",
                     f"{screen.title}: remove the unknown field(s).")
    out = {}
    for name, caption, kind, choices in screen.fields:
        text = str(values.get(name) or "").strip()
        if kind == "money":
            try:
                number = Decimal(text or "0")
            except InvalidOperation:
                raise refuse("Screens 2024", _printed_line(caption),
                             f"{caption}: {text!r} is not an amount.",
                             f"Enter {caption} as digits with at most two decimals.") from None
            if not number.is_finite() or number.as_tuple().exponent < -2:
                raise refuse("Screens 2024", _printed_line(caption),
                             f"{caption}: {text!r} is not an amount with at most two decimals.",
                             f"Round {caption} to two decimals or fewer.")
            out[name] = text or "0"
        elif kind == "choice":
            if text not in choices:
                raise refuse("Screens 2024", _printed_line(caption),
                             f"{caption}: choose one of {', '.join(choices)}.",
                             f"Choose one of {', '.join(choices)} for {caption}.")
            out[name] = text
        else:
            out[name] = text
    return out


# 2024 Schedule F (Form 1040), printed lines 1a-32f (f1040sf--2024.pdf).
_SF_CASH_INCOME = ("1a", "1b", "2", "3a", "3b", "4a", "4b", "5a", "5b", "5c",
                   "6a", "6b", "6d", "7", "8")
_SF_ACCRUAL_INCOME = ("37", "38a", "38b", "39a", "39b", "40a", "40b", "40c", "41", "42", "43", "45", "46", "48")
# Printed 2024 expense lines. The engine keeps line 24 as one aggregate key; the screen asks
# for printed lines 24a and 24b and adds them when calling the engine.
_SF_EXPENSES = (tuple(map(str, range(10, 21))) + ("21a", "21b") + tuple(map(str, range(22, 24)))
                + ("24a", "24b") + tuple(map(str, range(25, 32))) + tuple(f"32{letter}" for letter in "abcdef"))

_SF_LOANS = {
    "1a": "sales of purchased livestock and other resale items",
    "1b": "cost or other basis of purchased livestock or items reported on line 1a",
    "2": "sales of livestock, produce, grains, and other products you raised",
    "3a": "cooperative distributions (Form(s) 1099-PATR)",
    "3b": "taxable amount of cooperative distributions",
    "4a": "agricultural program payments",
    "4b": "taxable amount of agricultural program payments",
    "5a": "Commodity Credit Corporation (CCC) loans reported under election",
    "5b": "CCC loans forfeited",
    "5c": "taxable amount of CCC loans forfeited",
    "6a": "crop insurance proceeds and federal crop disaster payments received in 2024",
    "6b": "taxable amount of crop insurance proceeds and disaster payments",
    "6d": "amount deferred from 2023",
    "7": "custom hire (machine work) income",
    "8": "other income, including federal and state gasoline or fuel tax credit or refund",
    "37": "sales of livestock, produce, grains, and other products raised",
    "38a": "sales of livestock and other items purchased for resale",
    "38b": "taxable amount of purchased livestock and other resale items",
    "39a": "agricultural program payments",
    "39b": "taxable amount of agricultural program payments",
    "40a": "CCC loans reported under election",
    "40b": "CCC loans forfeited",
    "40c": "taxable amount of CCC loans forfeited",
    "41": "crop insurance proceeds and federal crop disaster payments",
    "42": "custom hire (machine work) income",
    "43": "other income",
    "45": "inventory of livestock, produce, grains, and other products at beginning of year",
    "46": "cost of livestock, produce, grains, and other products purchased during the year",
    "48": "inventory of livestock, produce, grains, and other products at end of year",
}
_SF_EXPENSE_LABELS = {
    "10": "car and truck expenses",
    "11": "chemicals",
    "12": "conservation expenses",
    "13": "custom hire (machine work)",
    "14": "depreciation and section 179 expense",
    "15": "employee benefit programs other than line 23",
    "16": "feed",
    "17": "fertilizers and lime",
    "18": "freight and trucking",
    "19": "gasoline, fuel, and oil",
    "20": "insurance (other than health)",
    "21a": "interest: mortgage (paid to banks, etc.)",
    "21b": "interest: other",
    "22": "labor hired (less employment credits)",
    "23": "pension and profit-sharing plans",
    "24a": "rent or lease: vehicles, machinery, equipment",
    "24b": "rent or lease: other (land, animals, etc.)",
    "25": "repairs and maintenance",
    "26": "seeds and plants",
    "27": "storage and warehousing",
    "28": "supplies",
    "29": "taxes",
    "30": "utilities",
    "31": "veterinary, breeding, and medicine",
    "32a": "other expenses (specify): a",
    "32b": "other expenses (specify): b",
    "32c": "other expenses (specify): c",
    "32d": "other expenses (specify): d",
    "32e": "other expenses (specify): e",
    "32f": "other expenses (specify): f",
}


def _f1040sf(v):
    from taxora.schedule_f import compute_accrual_method, compute_cash_method
    entered_expenses = {k: v["e" + k] for k in _SF_EXPENSES}
    expenses = dict(entered_expenses)
    expenses.pop("24a", None)
    expenses.pop("24b", None)
    expenses["24"] = str(Decimal(v["e24a"] or "0") + Decimal(v["e24b"] or "0"))
    if v["method"] == "cash":
        income = {k: v["i" + k] for k in _SF_CASH_INCOME}
        r = compute_cash_method(income=income, expenses=expenses, tax_year=YEAR)
        entered = income
    else:
        income = {k: v["a" + k] for k in _SF_ACCRUAL_INCOME}
        r = compute_accrual_method(income=income, expenses=expenses, inventory_method=v["inventory_method"],
                                   tax_year=YEAR)
        entered = income
    lines = dict(entered, **entered_expenses)
    lines.update({"24a": v["e24a"], "24b": v["e24b"]})
    lines.update({k: val for k, val in r["lines"].items()})
    return dict(r, lines=lines, reviewed=True)


# 2024 Schedule E (Form 1040), Part I property columns A-C (f1040se--2024.pdf, lines 3-26).
_SE_EXPENSE_LABELS = {
    "5": "advertising",
    "6": "auto and travel",
    "7": "cleaning and maintenance",
    "8": "commissions",
    "9": "insurance",
    "10": "legal and other professional fees",
    "11": "management fees",
    "12": "mortgage interest paid to banks, etc.",
    "13": "other interest",
    "14": "repairs",
    "15": "supplies",
    "16": "taxes",
    "17": "utilities",
    "18": "depreciation expense or depletion",
    "19": "other (list)",
}


def _f1040se(v):
    from taxora.schedule_e import EXPENSE_LINES_BY_YEAR, schedule_e_part1, schedule_e_total
    expense_lines = EXPENSE_LINES_BY_YEAR[YEAR]
    expenses = {k: v["e" + k] for k in expense_lines + ("19",)}
    p = {"name": v["name"] or "Rental", "rents": v["rents"], "royalties": v["royalties"],
         "expenses": expenses, "prior_unallowed": v["prior_unallowed"], "line22": v["l22"]}
    r = schedule_e_part1([p], tax_year=YEAR)
    summary = schedule_e_total(part1=r, partnerships=[], estates_trusts=[])
    lines = {"3": v["rents"], "4": v["royalties"]}
    lines.update(expenses)
    lines.update({k[4:]: val for k, val in r["properties"][0].items() if k.startswith("line")})
    lines.update({k[4:]: val for k, val in r.items() if k.startswith("line")})
    lines.update({k[4:]: val for k, val in summary.items() if k.startswith("line")})
    return dict(r, lines=lines, summary=summary, reviewed=True)


SCREENS = {s.key: s for s in (
    Screen("1040sf", "Schedule F (Form 1040) farm income (2024)", (
        _choice("method", "Part I C. Accounting method", ("cash", "accrual")),
        _choice("inventory_method", "Part III inventory valuation method", (
            "general", "unit_livestock_price", "farm_price")),
    ) + tuple(_money("i" + k, f"Line {k} {_SF_LOANS[k]}") for k in _SF_CASH_INCOME)
        + tuple(_money("a" + k, f"Line {k} {_SF_LOANS[k]}") for k in _SF_ACCRUAL_INCOME)
        + tuple(_money("e" + k, f"Line {k} {_SF_EXPENSE_LABELS[k]}") for k in _SF_EXPENSES)
        + (REVIEWED,), _f1040sf, "1040sf"),
    Screen("1040se", "Schedule E Part I rental and royalty income (2024)", (
        _text("name", "Property name (for your records; blank shows Rental)"),
    ) + tuple(_money(n, c) for n, c in (
        ("rents", "Line 3 rents received"), ("royalties", "Line 4 royalties received"),
        ("prior_unallowed", "Prior unallowed passive loss (control)"),
        ("l22", "Line 22 deductible rental real estate loss after limitation")))
        + tuple(_money("e" + k, f"Line {k} {_SE_EXPENSE_LABELS[k]}") for k in _SE_EXPENSE_LABELS)
        + (REVIEWED,), _f1040se, "1040se"),
)}


def _printed_line(caption):
    words = caption.split()
    return words[1] if len(words) > 1 and words[0] == "Line" else "-"


def sections_for(key):
    screen = SCREENS[key]
    fields = tuple(
        EntryField(f"{key}:{n}", c, screen.title, _printed_line(c), kind=k, choices=ch,
                   required=k == "choice", allow_negative=(n == "e32f"))
        for n, c, k, ch in screen.fields)
    return (EntrySection(key, screen.title, fields),)


def calculate(key, values):
    """values: {field name (with or without the "key:" prefix): text}. Returns the engine result."""
    screen = SCREENS[key]
    plain = {n.split(":", 1)[-1]: v for n, v in values.items()}
    return screen.run(_clean(screen, plain))


def _calculation_lines(result):
    out = {}
    for key, value in (result.get("lines") or {}).items():
        if isinstance(value, (bool, dict, list, tuple)) or value is None:
            continue
        number = Decimal(str(value))
        if not number.is_finite():
            continue
        out[str(key)] = f"{number.quantize(Decimal('0.01')):.2f}"
    return out


def review_pdf(key, result, folder=REFERENCE_DIR):
    """(pdf bytes, manifest) for a 2024 screen result on its pinned official form.

    Refuses when the 2024 result is another year, has no mapped amount, or the
    pinned 2024 map/PDF is not ready for print.
    """
    from io import BytesIO

    from pypdf import PdfReader, PdfWriter

    from taxora.individual_payroll import WorkpaperError
    from taxora.pdf_fill import fill_form
    from taxora.print_set import PrintSetError, text_page

    screen = SCREENS[key]
    form = screen.print_form
    if not form:
        raise refuse("Screens 2024", _printed_line(screen.title), f"{screen.title} has no 2024 print map.",
                     "Copy the results onto the official 2024 form.")
    if result.get("tax_year") != YEAR:
        raise PrintSetError(f"2024 print is refused: the result is for tax year {result.get('tax_year')}.")
    boxes = {}
    for mapped in maps.mapped_lines(form, YEAR):
        page, _, line = mapped.partition(":")
        boxes.setdefault(line, []).append(int(page[1:]))
    values, unprinted = {}, []
    for line, text in _calculation_lines(result).items():
        if len(boxes.get(line, ())) == 1:
            values[(boxes[line][0], line)] = text
        else:
            unprinted.append(line)
    if not values:
        raise PrintSetError(f"2024 print is refused: the result has no amount with a box on form {form}.")
    cover = ["2024 REVIEW COPY - NOT FOR FILING",
             f"Form {form}: computed amounts only. Names, numbers, descriptions and check boxes are blank."]
    if unprinted:
        cover.append("Computed lines with no box, not printed: " + ", ".join(sorted(unprinted)))
    template = Path(folder) / f"f{form}--2024.pdf"
    try:
        filled = fill_form(form, YEAR, template, values)
    except WorkpaperError as exc:
        raise PrintSetError(f"2024 Form {form} print is refused: {exc}") from None
    writer = PdfWriter()
    writer.add_page(text_page(cover))
    writer.append(PdfReader(BytesIO(filled)))
    out = BytesIO()
    writer.write(out)
    return out.getvalue(), {"form": form, "year": YEAR, "review_copy": True,
                            "not_printed_lines": sorted(unprinted)}


def describe(result):
    """The result as readable text."""
    shown = {k: v for k, v in result.items() if k not in ("trace", "sources")}
    return json.dumps(shown, indent=2, default=str)


def run_window(mode="Light"):
    """Open the 2024 entry window (Tk)."""
    import tkinter as tk
    from tkinter import filedialog, ttk

    from taxora.ui.return_entry_screen import ReturnEntryScreen
    from taxora.ui_theme import apply_theme, palette as ui_palette

    root = tk.Tk()
    root.title("Taxora 2024 entry - review only, not for filing")
    root.geometry("1100x720")
    apply_theme(root, mode)
    colors = ui_palette(mode)
    keys = list(SCREENS)
    state = {"key": None, "screen": None, "result": None}

    left = ttk.Frame(root)
    left.pack(side=tk.LEFT, fill=tk.Y, padx=8, pady=8)
    ttk.Label(left, text="2024 screens").pack(anchor="w")
    listing = tk.Listbox(left, width=40, exportselection=False, activestyle="dotbox")
    for key in keys:
        listing.insert(tk.END, SCREENS[key].title)
    listing.pack(fill=tk.Y, expand=True)

    right = ttk.Frame(root)
    right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=8, pady=8)
    bar = ttk.Frame(right)
    bar.pack(fill=tk.X)
    status = ttk.Label(right, text="Choose a screen.", wraplength=700, justify="left")
    status.pack(fill=tk.X, pady=4)
    output = tk.Text(right, height=12, wrap="word", state="disabled")
    output.pack(side=tk.BOTTOM, fill=tk.X)
    canvas = tk.Canvas(right, highlightthickness=0)
    scroll = ttk.Scrollbar(right, orient=tk.VERTICAL, command=canvas.yview)
    canvas.configure(yscrollcommand=scroll.set)
    scroll.pack(side=tk.RIGHT, fill=tk.Y)
    canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    host = ttk.Frame(canvas)
    inner = canvas.create_window((0, 0), window=host, anchor="nw")
    canvas.bind("<Configure>", lambda e: canvas.itemconfigure(inner, width=e.width))
    host.bind("<Configure>", lambda _e: canvas.configure(scrollregion=canvas.bbox("all")))

    def show(text, message):
        output.configure(state="normal")
        output.delete("1.0", tk.END)
        output.insert("1.0", text)
        output.configure(state="disabled")
        status.configure(text=message)

    def pick(_event=None):
        selected = listing.curselection()
        if not selected:
            return
        state.update(key=keys[selected[0]], result=None)
        if state["screen"] is not None:
            state["screen"].destroy()
        state["screen"] = ReturnEntryScreen(host, tax_year=YEAR, sections=sections_for(state["key"]),
                                            palette=colors, on_change=lambda: state.update(result=None))
        state["screen"].pack(fill=tk.BOTH, expand=True)
        show("", "Enter the amounts, then Calculate (Ctrl+Enter).")

    def compute(_event=None):
        if state["screen"] is None:
            return "break"
        try:
            state["result"] = calculate(state["key"], state["screen"].values())
        except Exception as exc:
            state["result"] = None
            show("", f"Not calculated: {exc}")
        else:
            show(describe(state["result"]), "Calculated. Review copy only, not for filing.")
        return "break"

    def save(_event=None):
        if state["result"] is None:
            show("", "Calculate first: a changed entry needs a new calculation.")
            return "break"
        try:
            data, _manifest = review_pdf(state["key"], state["result"])
            target = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDF", "*.pdf")])
            if target:
                Path(target).write_bytes(data)
                status.configure(text=f"Saved review copy to {target}")
        except Exception as exc:
            status.configure(text=f"Not saved: {exc}")
        return "break"

    ttk.Button(bar, text="Calculate (Ctrl+Enter)", command=compute).pack(side=tk.LEFT, padx=(0, 8))
    ttk.Button(bar, text="Save review PDF (Ctrl+S)", command=save).pack(side=tk.LEFT)
    listing.bind("<<ListboxSelect>>", pick)
    root.bind("<Control-Return>", compute)
    root.bind("<Control-s>", save)
    listing.focus_set()
    listing.selection_set(0)
    pick()
    root.mainloop()
