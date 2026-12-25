"""Tax year 2026 entry screens: a Form 1040 wage/interest screen and one screen per 2026 calculator.

Kept apart from taxora.form_screens (the 2025 print-value screens). Each screen is a list of typed fields, a
``calculate`` function that hands them to the 2026 engine unchanged, and, where a visually checked 2026 map exists,
a review PDF. Nothing is computed here and nothing is defaulted from 2025: a blank money field is zero only for
optional amounts, and every screen needs the "reviewed" box (X). Results are a review copy, not for filing.

The screens do not save client data; close the window and the entries are gone.

Window: ``python -m taxora entry-2026`` (design-system/taxora: compact, keyboard-first, labelled fields).
Keys: Tab / Enter move between fields, Ctrl+Return calculates, Ctrl+S saves the review PDF.
"""
import json
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path

from taxora import print_2026
from taxora.return_entry_screen import EntryField, EntrySection
from .diagnostics import refuse

YEAR = 2026
STATUSES = ("single", "mfj", "mfs", "hoh", "qss")
YES_NO = ("yes", "no")


@dataclass(frozen=True)
class Screen:
    key: str
    title: str
    fields: tuple          # (name, caption, kind, choices)
    run: object            # values dict -> result dict
    print_form: str = ""   # 2026 map for the review PDF, "" when there is none


def _money(name, caption):
    return (name, caption, "money", ())


def _choice(name, caption, choices):
    return (name, caption, "choice", tuple(choices))


def _text(name, caption):
    return (name, caption, "text", ())


REVIEWED = _choice("reviewed", "I have reviewed these entries (X)", ("X",))


def _clean(screen, values):
    """Blank money becomes "0"; amounts are checked here so a typo is named by its field."""
    unknown = set(values) - {f[0] for f in screen.fields}
    if unknown:
        raise refuse('Screens 2026', 'n/a', f"{screen.title}: unknown field(s) {sorted(unknown)}.", f"{screen.title}: unknown field(s) {sorted(unknown)}.")
    out = {}
    for name, caption, kind, choices in screen.fields:
        text = str(values.get(name) or "").strip()
        if kind == "money":
            try:
                number = Decimal(text or "0")
            except InvalidOperation:
                raise refuse('Screens 2026', 'n/a', f"{caption}: {text!r} is not an amount.", f"{caption}: {text!r} is not an amount.") from None
            if not number.is_finite() or number.as_tuple().exponent < -2:
                raise refuse('Screens 2026', 'n/a', f"{caption}: {text!r} is not an amount with at most two decimals.", f"{caption}: {text!r} is not an amount with at most two decimals.")
            out[name] = text or "0"
        elif kind == "choice":
            if text not in choices:
                raise refuse('Screens 2026', 'n/a', f"{caption}: choose one of {', '.join(choices)}.", f"{caption}: choose one of {', '.join(choices)}.")
            out[name] = text
        else:
            out[name] = text
    return out


def _f1040(v):
    from taxora.form1040_from_data import form1040_from_data
    lines = {k: v["l" + k] for k in ("1z", "2b", "3a", "3b", "4b", "5b", "6b", "12e", "13b", "25d", "26", "30")}
    hsa = []
    if v["hsa_coverage"] != "none":
        hsa = [{"months": [v["hsa_coverage"]] * 12, "line2": v["hsa_line2"], "line9_employer": v["hsa_line9"]}]
    return form1040_from_data(filing_status=v["filing_status"], lines=lines, itemized=False, hsa=hsa, tax_year=YEAR)


def _f8606(v):
    from taxora.form8606_part3_roth import traditional_ira
    return traditional_ira(nondeductible_contributions=v["l1"], prior_basis=v["l2"], late_contributions=v["l4"],
                           year_end_value=v["l6"], distributions=v["l7"], converted=v["l8"],
                           qualified_disaster_15b=v["l15b"], repayments_treated_as_rollovers=v["rep"], reviewed=True)


def _f8606r(v):
    from taxora.form8606_part3_roth import roth_distributions
    return dict(roth_distributions(line19=v["l19"], homebuyer_expenses=v["l20"],
                                   prior_homebuyer_distributions=v["prior"], roth_contribution_basis=v["l22"],
                                   conversion_basis=v["l24"], qualified_disaster_25b=v["l25b"],
                                   repayments_treated_as_rollovers=v["rep"], reviewed=True, tax_year=YEAR),
                tax_year=YEAR)


def _f5695(v):
    from taxora.form5695_residential_energy import carryforward_2026
    return carryforward_2026(carryforward_from_2025=v["l1"], limit_line2=v["l2"], reviewed=True)


def _f8880(v):
    from taxora.form8880_savers_credit import savers_credit
    persons = {"a": {"iras": v["a1"], "deferrals": v["a2"], "eligible": v["a_eligible"] == "yes"}}
    line4 = {"a": v["a4"]}
    if v["filing_status"] == "mfj":
        persons["b"] = {"iras": v["b1"], "deferrals": v["b2"], "eligible": v["b_eligible"] == "yes"}
        line4["b"] = v["b4"]
    r = savers_credit(filing_status=v["filing_status"], persons=persons, line4=line4, line8_agi=v["l8"],
                      form1040_line18=v["l18"], schedule3_credits=v["s3"], reviewed=True, tax_year=YEAR)
    r = dict(r, tax_year=YEAR)
    r["line8"], r["line12"] = Decimal(v["l8"]), r["credit"]
    r.pop("line6", None)
    return r


def _f6252(v):
    from taxora.form6252 import form6252
    return form6252(kind=v["kind"], year_of_sale=v["year_of_sale"] == "yes", line5=v["l5"], line6=v["l6"],
                    line8=v["l8"], line9=v["l9"], line11=v["l11"], line12=v["l12"], line15=v["l15"],
                    line21=v["l21"], line23=v["l23"], line25=v["l25"], tax_year=YEAR)


def _f4684a(v):
    from taxora.form4684_section_a import event, summary
    one = event(properties=[{"basis": v["basis"], "reimbursement": v["reimbursement"], "fmv_before": v["before"],
                             "fmv_after": v["after"]}], federally_declared=v["declared"] == "yes",
                qualified_disaster=v["qualified"] == "yes")
    total = summary([one], agi=v["agi"], reviewed=True, tax_year=YEAR)
    column = {f"{k[4:]}A": x for k, x in one["cols"][0].items()}
    lines = dict(column, **{k: one["line" + k] for k in ("10", "11", "12")},
                 **{k[4:]: x for k, x in total.items() if k.startswith("line")})
    return {"tax_year": YEAR, "lines": lines, "net_gain_to_schedule_d": total.get("net_gain", Decimal("0.00"))}


def _f4684b(v):
    from taxora.form4684_section_b import casualty, part2
    one = casualty([{"reviewed": True, "held": v["held"], "kind": v["use"], "basis": v["basis"],
                     "reimbursement": v["reimbursement"], "fmv_before": v["before"], "fmv_after": v["after"],
                     "totally_destroyed": v["destroyed"] == "yes"}])
    r = part2([one], line33=v["l33"], tax_year=YEAR)
    column = {f"{k}A": x for k, x in one["properties"][0].items()}
    lines = dict(column, **{"28": one["line28"]}, **{k: x for k, x in r["lines"].items() if "_" not in k and k != "30c"})
    lines.update({"30A": r["lines"]["30b_i"], "30B": r["lines"]["30b_ii"], "30C": r["lines"]["30c"],
                  "35A": r["lines"]["35b_i"], "35B": r["lines"]["35b_ii"]})
    return dict(r, lines=lines)


def _f8824(v):
    from taxora.form8824_part3 import part3
    return part3(fmv_other_given=v["l12"], basis_other_given=v["l13"], cash_received=v["cash_in"],
                 fmv_other_received=v["other_in"], liabilities_assumed_by_other=v["debt_out"],
                 liabilities_assumed_by_you=v["debt_in"], cash_paid=v["cash_out"], exchange_expenses=v["expenses"],
                 basis_like_kind_given=v["basis"], fmv_like_kind_received=v["l16"],
                 section_1245_recapture=v["recapture"], line22_character=v["character"], reviewed=True,
                 tax_year=YEAR)


def _f4137(v):
    from taxora.form4137_unreported_tips import unreported_tips
    r = unreported_tips([{"received": v["received"], "reported": v["reported"]}], tips_under_20=v["l5"],
                        social_security_wages=v["l8"], reviewed=True, tax_year=YEAR)
    return dict(r, tax_year=YEAR)


def _f8919(v):
    from taxora.form8919_uncollected import uncollected_tax
    firm = {"reason_code": v["code"], "wages": v["wages"], "determination_date": v["date"],
            "form_1099_received": v["f1099"] == "yes"}
    r = uncollected_tax([firm], other_ss_wages=v["l8"], form4137_line10=v["f4137"], reviewed=True, tax_year=YEAR)
    return dict(r, tax_year=YEAR)


def _f8959(v):
    from taxora.form8959 import FIELDS, form8959
    return dict(form8959(v["filing_status"], tax_year=YEAR, **{k: v[k] for k in FIELDS}), tax_year=YEAR)


def _f4952(v):
    from taxora.form4952 import investment_interest
    keys = ("1", "2", "4a", "4b", "4d", "net_capital_gain", "4g", "5")
    r = investment_interest(entries={k: v["l" + k] for k in keys}, reviewed=True, tax_year=YEAR)
    return {"tax_year": YEAR, "lines": {k: x for k, x in r.items() if k[0].isdigit()}}


def _f8396(v):
    from taxora.form8396_mortgage_interest_credit import mortgage_interest_credit
    return dict(mortgage_interest_credit(interest_paid=v["l1"], credit_rate_percent=v["rate"],
                                         credit_limit_line8=v["l8"], carry_2023=v["c2023"],
                                         carry_2024=v["c2024"], carry_2025=v["c2025"], reviewed=True,
                                         tax_year=YEAR), tax_year=YEAR)


def _f8859(v):
    from taxora.form8859_dc_homebuyer import dc_homebuyer_credit
    return dict(dc_homebuyer_credit(carryforward_from_2025=v["l1"], tax_before_credits=v["tax"],
                                    other_credits_total=v["other"], reviewed=True, tax_year=YEAR), tax_year=YEAR)


def _f1065(v):
    from taxora import business_2026 as b
    return b.form1065_page1({k: v["l" + k] for k in b.F1065}, reviewed=True)


def _f1120s(v):
    from taxora import business_2026 as b
    return b.form1120s_page1({k: v["l" + k] for k in b.F1120S}, reviewed=True)


def _f1120h(v):
    from taxora import business_2026 as b
    return b.form1120h({k: v["l" + k] for k in b.F1120H}, timeshare=v["timeshare"] == "yes",
                       qualifies=v["qualifies"] == "yes", reviewed=True)


def _page1(keys):
    return tuple(_money("l" + k, f"Line {k}") for k in keys.split())


def _m(*pairs):
    return tuple(_money(n, c) for n, c in pairs)


_PROPERTY = _m(("basis", "Cost or adjusted basis"), ("reimbursement", "Insurance or reimbursement"),
               ("before", "Fair market value before"), ("after", "Fair market value after"))

SCREENS = {s.key: s for s in (
    Screen("1065", "Form 1065 page 1 (2026)",
           _page1("1a 1b 2 4 5 6 7 9 10 11 12 13 14 15 16a 16b 17 18 19 20 21 24 25 26 27 29 30") + (REVIEWED,),
           _f1065, "1065"),
    Screen("1120s", "Form 1120-S page 1 (2026)",
           _page1("1a 1b 2 4 5 7 8 9 10 11 12 13 14 15 16 17 18 19 20 23a 23b 24a 24b 24c 24d 25") + (REVIEWED,),
           _f1120s, "1120s"),
    Screen("1120h", "Form 1120-H (2026)",
           _page1("1 2 3 4 5 6 7 9 10 11 12 13 14 15 21 23a 23b 23c 23d 23e 23f")
           + (_choice("timeshare", "Timeshare association", YES_NO),
              _choice("qualifies", "Meets the 60% and 90% tests", YES_NO), REVIEWED), _f1120h, "1120h"),
    Screen("1040", "Form 1040 (2026)", (_choice("filing_status", "Filing status", STATUSES),) + _m(
        ("l1z", "Line 1z wages"), ("l2b", "Line 2b taxable interest"), ("l3a", "Line 3a qualified dividends"),
        ("l3b", "Line 3b ordinary dividends"), ("l4b", "Line 4b taxable IRA distributions"),
        ("l5b", "Line 5b taxable pensions"), ("l6b", "Line 6b taxable social security"),
        ("l12e", "Line 12e standard deduction"), ("l13b", "Schedule 1-A total"), ("l25d", "Line 25d withholding"),
        ("l26", "Line 26 estimated payments"), ("l30", "Line 30")) + (
        _choice("hsa_coverage", "HSA: full-year coverage (none if no HSA)", ("none", "self", "family")),)
        + _m(("hsa_line2", "Form 8889 line 2 your contributions"), ("hsa_line9", "Form 8889 line 9 employer")),
        _f1040, "1040"),
    Screen("8606", "Form 8606 Parts I and II", _m(
        ("l1", "Line 1 nondeductible contributions"), ("l2", "Line 2 total basis"),
        ("l4", "Line 4 contributions made in 2027"), ("l6", "Line 6 year-end value"), ("l7", "Line 7 distributions"),
        ("l8", "Line 8 converted"), ("l15b", "Line 15b disaster"), ("rep", "Repayments treated as rollovers"))
        + (REVIEWED,), _f8606, "8606"),
    Screen("8606r", "Form 8606 Part III (Roth)", _m(
        ("l19", "Line 19 distributions"), ("l20", "Line 20 homebuyer expenses"),
        ("prior", "Prior homebuyer distributions"), ("l22", "Line 22 contribution basis"),
        ("l24", "Line 24 conversion basis"), ("l25b", "Line 25b disaster"),
        ("rep", "Repayments treated as rollovers")) + (REVIEWED,), _f8606r, "8606"),
    Screen("5695", "Form 5695 carryforward", _m(("l1", "Line 1 carryforward from 2025"),
                                                 ("l2", "Line 2 limit worksheet")) + (REVIEWED,), _f5695, "5695"),
    Screen("8880", "Form 8880 saver's credit", (_choice("filing_status", "Filing status", STATUSES),) + _m(
        ("a1", "Line 1 IRA/ABLE (you)"), ("a2", "Line 2 deferrals (you)"), ("a4", "Line 4 distributions (you)"),
        ("b1", "Line 1 (spouse)"), ("b2", "Line 2 (spouse)"), ("b4", "Line 4 (spouse)"), ("l8", "Line 8 AGI"),
        ("l18", "Form 1040 line 18"), ("s3", "Schedule 3 lines 1-3, 6d, 6l")) + (
        _choice("a_eligible", "You are eligible", YES_NO), _choice("b_eligible", "Spouse is eligible", YES_NO),
        REVIEWED), _f8880, "8880"),
    Screen("6252", "Form 6252 installment sale", (
        _choice("kind", "Kind of gain", ("capital_short", "capital_long", "business_long",
                                         "business_short_or_ordinary")),
        _choice("year_of_sale", "2026 is the year of sale", YES_NO)) + _m(
        ("l5", "Line 5 selling price"), ("l6", "Line 6 debt assumed"), ("l8", "Line 8 basis"),
        ("l9", "Line 9 depreciation"), ("l11", "Line 11 expenses of sale"), ("l12", "Line 12 recapture"),
        ("l15", "Line 15 excluded home gain"), ("l21", "Line 21 payments this year"),
        ("l23", "Line 23 payments in prior years"), ("l25", "Line 25 ordinary recapture part")) + (REVIEWED,),
        _f6252, "6252"),
    Screen("4684a", "Form 4684 Section A (one property)", _PROPERTY + _m(("agi", "Adjusted gross income")) + (
        _choice("declared", "Federally or state-declared disaster", YES_NO),
        _choice("qualified", "Qualified disaster loss", YES_NO), REVIEWED), _f4684a, "4684"),
    Screen("4684b", "Form 4684 Section B (one property)", _PROPERTY + _m(("l33", "Line 33 from Form 4797")) + (
        _choice("held", "Held", ("short", "long")), _choice("use", "Use", ("business", "income_producing")),
        _choice("destroyed", "Totally destroyed or stolen", YES_NO), REVIEWED), _f4684b, "4684"),
    Screen("8824", "Form 8824 Part III", _m(
        ("l12", "Line 12 other property given up (FMV)"), ("l13", "Line 13 its basis"), ("cash_in", "Cash received"),
        ("other_in", "Other property received"), ("debt_out", "Your debt assumed by other party"),
        ("debt_in", "Debt you assumed"), ("cash_out", "Cash paid"), ("expenses", "Exchange expenses"),
        ("basis", "Basis of like-kind property given"), ("l16", "Line 16 like-kind FMV received"),
        ("recapture", "Section 1245 recapture")) + (
        _choice("character", "Line 22 character", ("1231", "capital")), REVIEWED), _f8824, "8824"),
    Screen("4137", "Form 4137 (one employer)", _m(
        ("received", "Tips received"), ("reported", "Tips reported to employer"),
        ("l5", "Line 5 months under $20"), ("l8", "Line 8 social security wages")) + (REVIEWED,), _f4137, "4137"),
    Screen("8919", "Form 8919 (one firm)", (_choice("code", "Reason code", ("A", "C", "G", "H")),
        _text("date", "Determination date (MM/DD/YYYY, codes A and C)"),
        _choice("f1099", "Form 1099 received", YES_NO)) + _m(
        ("wages", "Column (f) wages"), ("l8", "Other social security wages"), ("f4137", "Form 4137 line 10"))
        + (REVIEWED,), _f8919, "8919"),
    Screen("8959", "Form 8959 Additional Medicare Tax", (_choice("filing_status", "Filing status", STATUSES),) + _m(
        ("medicare_wages", "Medicare wages"), ("unreported_tips", "Unreported tips"),
        ("form8919_wages", "Form 8919 wages"), ("se_income", "Schedule SE line 6"),
        ("rrta_compensation", "RRTA compensation"), ("medicare_withheld", "Medicare tax withheld"),
        ("rrta_additional_withheld", "RRTA additional tax withheld")) + (REVIEWED,), _f8959, "8959"),
    Screen("4952", "Form 4952 investment interest", _m(
        ("l1", "Line 1 interest paid"), ("l2", "Line 2 carryover from 2025"), ("l4a", "Line 4a investment income"),
        ("l4b", "Line 4b qualified dividends"), ("l4d", "Line 4d net gain"),
        ("lnet_capital_gain", "Net capital gain from those dispositions"), ("l4g", "Line 4g election"),
        ("l5", "Line 5 expenses")) + (REVIEWED,), _f4952, "4952"),
    Screen("8396", "Form 8396 mortgage interest credit", _m(
        ("l1", "Line 1 interest paid")) + (_text("rate", "Line 2 certificate credit rate (percent)"),) + _m(
        ("l8", "Line 8 credit limit worksheet"), ("c2023", "2023 carryforward"), ("c2024", "2024 carryforward"),
        ("c2025", "2025 carryforward")) + (REVIEWED,), _f8396),
    Screen("8859", "Form 8859 DC homebuyer carryforward", _m(
        ("l1", "Line 1 carryforward from 2025"), ("tax", "Form 1040 line 18"),
        ("other", "Other credits (worksheet line 2)")) + (REVIEWED,), _f8859),
)}


def _printed_line(caption):
    """The line number a caption names ("Line 1z wages" -> "1z"), else "-" (the entry has no printed line)."""
    words = caption.split()
    return words[1] if len(words) > 1 and words[0] == "Line" else "-"


def sections_for(key):
    screen = SCREENS[key]
    fields = tuple(EntryField(f"{key}:{n}", c, screen.title, _printed_line(c), kind=k, choices=ch,
                              required=k == "choice", allow_negative=n == "se_income") for n, c, k, ch in screen.fields)
    return (EntrySection(key, screen.title, fields),)


def calculate(key, values):
    """values: {field name (with or without the "key:" prefix): text}. Returns the engine's result."""
    screen = SCREENS[key]
    plain = {n.split(":", 1)[-1]: v for n, v in values.items()}
    return screen.run(_clean(screen, plain))


def review_pdf(key, result, folder=print_2026.REFERENCE_DIR):
    """(pdf bytes, manifest) for a screen's result; refuses a screen with no checked 2026 map."""
    screen = SCREENS[key]
    if not screen.print_form:
        raise refuse('Screens 2026', 'n/a', f"{screen.title} has no checked 2026 print map; copy the results onto the official form.", f"{screen.title} has no checked 2026 print map; copy the results onto the official form.")
    if key == "1040":
        from taxora.form1040_print_2026 import build
        return build(result, folder)
    return print_2026.calculation_review(screen.print_form, result, folder)


def describe(result):
    """The result as readable text."""
    shown = {k: v for k, v in result.items() if k not in ("trace", "sources")}
    return json.dumps(shown, indent=2, default=str)


def run_window(mode="Light"):
    """Open the 2026 entry window (Tk)."""
    import tkinter as tk
    from tkinter import filedialog, ttk

    from taxora.ui.return_entry_screen import ReturnEntryScreen
    from taxora.ui_theme import apply_theme, palette as ui_palette

    root = tk.Tk()
    root.title("Taxora 2026 entry - review only, not for filing")
    root.geometry("1100x720")
    apply_theme(root, mode)
    colors = ui_palette(mode)
    keys = list(SCREENS)
    state = {"key": None, "screen": None, "result": None}

    left = ttk.Frame(root)
    left.pack(side=tk.LEFT, fill=tk.Y, padx=8, pady=8)
    ttk.Label(left, text="2026 screens").pack(anchor="w")
    listing = tk.Listbox(left, width=34, exportselection=False, activestyle="dotbox")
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
        except Exception as exc:  # every engine refusal is shown to the user, never swallowed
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
