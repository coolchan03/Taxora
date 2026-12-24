"""Tk screen for the HOA user flow (Form 1120-H, item 3.9).

Renders taxora.hoa_screen.build_view with ttk. Keyboard-first: Enter in the amount field
adds the item, Delete removes the selected item, F5 re-checks. No network access.
Light and dark themes come from taxora.ui_theme.apply_theme.
"""
import tkinter as tk
from dataclasses import asdict
from tkinter import ttk

from taxora.diagnostics import DiagnosticError
from taxora.hoa_income_classification import IncomeItem
from taxora.hoa_screen import ASSOCIATION_TYPES, CATEGORY_CHOICES, CATEGORY_LABELS, build_view
from taxora.ui_theme import apply_theme


def open_hoa(parent=None):
    window = tk.Tk() if parent is None else tk.Toplevel(parent)
    window.title("Taxora | 2025 Form 1120-H qualification")
    ttk.Label(window, text="Standalone worksheet. Entries are cleared when you close this window.",
              padding=8).pack(anchor="w")
    screen = HoaScreen(window, mode="Light" if parent is None else None)
    screen.pack(fill="both", expand=True)
    return window


class HoaReviewEditor(ttk.Notebook):
    """Edit a single return's qualification, identity and statement details."""

    def __init__(self, parent, inputs, review):
        super().__init__(parent)
        self.kind = inputs.get("association_type")
        self.screen = HoaScreen(self, mode=None)
        self.add(self.screen, text="Qualification")
        self.screen.assoc_var.set(self.kind or "")
        self.screen.items = [IncomeItem(**row) for row in review.get("items", [])]
        self.screen.expend_var.set(review.get("expenditures", ""))
        self.screen.qualifying_var.set(review.get("qualifying_expenditures", ""))
        self.screen._refresh()
        eligibility = review.get("eligibility") or {}
        checks = ttk.Frame(self, padding=12)
        self.add(checks, text="Eligibility")
        definition = {
            "condominium": "Substantially all condominium units are homes for individuals.",
            "residential": "Substantially all lots or buildings are homes for individuals.",
            "timeshare": "Members hold timeshare use or ownership rights in association real property. "
                         "This is not a condominium management association.",
        }.get(self.kind, "Select a valid association type on the return.")
        self.confirm_type = tk.BooleanVar(checks, value=eligibility.get("type_confirmed") == self.kind)
        self.no_profit = tk.BooleanVar(checks, value=eligibility.get("no_private_profit") is True)
        self.elect = tk.BooleanVar(checks, value=eligibility.get("elect_528") is True)
        for var, label in (
            (self.confirm_type, f"The association is organized and operated to acquire, build, manage, "
                                f"maintain and care for its project or development. {definition}"),
            (self.no_profit, "No private shareholder or individual benefits from net earnings except "
                             "through association property care or acquisition, construction, management, "
                             "maintenance or rebates of excess membership dues, fees or assessments."),
            (self.elect, "The association intends to elect section 528 for 2025 by filing Form 1120-H."),
        ):
            row_frame = ttk.Frame(checks)
            row_frame.pack(anchor="w", pady=(0, 10))
            button = ttk.Checkbutton(row_frame, variable=var)
            button.pack(side="left", anchor="n")
            caption = ttk.Label(row_frame, text=label, wraplength=540)
            caption.pack(side="left")
            caption.bind("<Button-1>", lambda event, check=button: check.invoke())
        ttk.Label(checks, text="Creating a review PDF does not file the election.").pack(anchor="w")
        details = ttk.Frame(self, padding=12)
        self.add(details, text="Association and refund")
        identity = review.get("identity", {})
        self.identity = {}

        def entry(row, label, value):
            ttk.Label(details, text=label).grid(row=row, column=0, sticky="w", pady=3)
            var = tk.StringVar(details, value=value)
            ttk.Entry(details, textvariable=var, width=44).grid(row=row, column=1, padx=10)
            return var

        for row, (key, label) in enumerate(zip(
                ("name", "street", "suite", "city", "state", "country", "zip", "ein", "formed"),
                ("Association name", "Street", "Suite (optional)", "City", "State or province",
                 "Country", "Postal code", "EIN", "Date formed"))):
            self.identity[key] = entry(row, label, identity.get(key, ""))
        self.interest = entry(9, "E  Tax-exempt interest", review.get("tax_exempt_interest", ""))
        split = review.get("overpayment") or {}
        self.credit = entry(10, "26a  Apply to 2026 (if overpaid)", split.get("credit", ""))
        self.refund = entry(11, "26b  Refund (if overpaid)", split.get("refund", ""))
        from taxora import corporate_4797
        sales_tab = ttk.Frame(self, padding=10)
        self.add(sales_tab, text="6  Form 4797")
        form = review.get("form_4797") or {}
        self.ordinary_only = tk.BooleanVar(sales_tab, value=form.get("ordinary_only") is True)
        ttk.Checkbutton(sales_tab, variable=self.ordinary_only,
                        text="Only full, direct sales of section 1245 business equipment.\n"
                             "No partial dispositions, related parties, special rules or other Form 4797 items."
                        ).grid(row=0, column=0, columnspan=5, sticky="w")
        ttk.Label(sales_tab, text="Classify equipment gains before losses. Enter ordinary income on line 6 and Schedule D net gain on line 5."
                  ).grid(row=1, column=0, columnspan=5, sticky="w", pady=6)
        self.sales = []
        labels = ("Equipment", "Acquired YYYY-MM-DD", "Sold YYYY-MM-DD", "Price",
                  "Depreciation allowed or allowable", "Cost or other basis", "Selling expenses")
        for row, label in enumerate(labels, 2):
            ttk.Label(sales_tab, text=label).grid(row=row, column=0, sticky="w")
        ttk.Label(sales_tab, text="Reported on 1099-B or S").grid(row=9, column=0, sticky="w")
        existing = form.get("sales", [])
        self.prior_losses = tk.StringVar(sales_tab, value=form.get("prior_1231_losses", ""))
        ttk.Label(sales_tab, text="Unrecaptured net section 1231 losses from 2020–2024\n"
                  "Required for sales held over one year. Enter 0 if none.").grid(
                      row=10, column=0, columnspan=3, sticky="w", pady=6)
        ttk.Entry(sales_tab, textvariable=self.prior_losses, width=14).grid(row=10, column=3)
        for i in range(4):
            saved = existing[i] if i < len(existing) else {}
            values = {}
            for row, key in enumerate(corporate_4797.FIELDS, 2):
                values[key] = tk.StringVar(sales_tab, value=saved.get(key, ""))
                ttk.Entry(sales_tab, textvariable=values[key], width=14).grid(row=row, column=i+1)
            reported = tk.BooleanVar(sales_tab, value=saved.get("reported") is True)
            ttk.Checkbutton(sales_tab, variable=reported).grid(row=9, column=i+1)
            self.sales.append((values, reported))
        from taxora.corporate_schedule_d import FIELDS
        schedule = review.get("schedule_d") or {}
        tab = ttk.Frame(self, padding=12)
        self.add(tab, text="5  Schedule D")
        self.direct_only = tk.BooleanVar(tab, value=schedule.get("direct_only", False))
        ttk.Checkbutton(tab, text="Besides automatic Form 4797 gains, only basis-reported sales without adjustments and distributions.\n"
                        "No QOF sales, carryovers or other transactions.",
                        variable=self.direct_only).grid(row=0, column=0, columnspan=2, sticky="w")
        self.capital = {}
        for row, (key, label) in enumerate(zip(FIELDS, ("Short-term proceeds", "Short-term basis",
                "Long-term proceeds", "Long-term basis", "Capital gain distributions")), 1):
            ttk.Label(tab, text=label).grid(row=row, column=0, sticky="w", pady=4)
            self.capital[key] = tk.StringVar(tab, value=schedule.get(key, ""))
            ttk.Entry(tab, textvariable=self.capital[key]).grid(row=row, column=1, sticky="w")
        from taxora.corporate_4562 import KEYS
        tab = ttk.Frame(self, padding=12)
        self.add(tab, text="14  Form 4562")
        inventory = review.get("form_4562") or {}
        self.inventory_reviewed = tk.BooleanVar(tab, value=inventory.get("reviewed") is True)
        ttk.Checkbutton(tab, variable=self.inventory_reviewed,
                        text="Complete inventory for one nonexempt activity, full calendar years, standard GDS equipment only.\n"
                             "Only directly connected basis. No dispositions, listed assets, elections other than section 179,\n"
                             "section 263A costs, aircraft or long-production property.").pack(anchor="w")
        ttk.Label(tab, text="One row per asset. Separate fields with spaces. Dates use YYYY-MM-DD.\n"
                  "ID   Service date   Recovery years   Basis   Treatment\n"
                  "2025 additions use pre-bonus basis and qualified acquisition date or ineligible.\n"
                  "Earlier assets use original MACRS basis after bonus and expensing, then HY or MQ.\n"
                  "Example   Pump 2025-03-01 5 1000 2025-01-19").pack(anchor="w", pady=6)
        self.assets = tk.Text(tab, height=9, width=68, wrap="none")
        self.assets.pack(fill="both", expand=True)
        for asset in inventory.get("assets", []):
            self.assets.insert("end", " ".join(str(asset[k]) for k in KEYS) + "\n")
        tab = ttk.Frame(self, padding=12)
        self.add(tab, text="§179")
        election = inventory.get("section179", {})
        self.confirm_179 = tk.BooleanVar(tab, value=election.get("confirmed") is True)
        ttk.Checkbutton(tab, variable=self.confirm_179,
                        text="All eligible 2025 equipment costs included. One active business, no controlled group,\n"
                             "no real property or other special limits. Income and carryover reviewed.").pack(anchor="w")
        self.section_values = {}
        for key, caption in (("active_income", "Active taxable income before §179, NOL and special deductions, after other depreciation"),
                             ("carryover", "2024 Form 4562 line 13 carryover")):
            ttk.Label(tab, text=caption).pack(anchor="w")
            self.section_values[key] = tk.StringVar(tab, value=election.get(key, ""))
            ttk.Entry(tab, textvariable=self.section_values[key]).pack(anchor="w")
        ttk.Label(tab, text="One eligible asset per row. Enter its descriptive Form 4562 ID and elected amount.\n"
                  "Include eligible equipment with zero elected. Example   Pump 200").pack(anchor="w")
        self.elections = tk.Text(tab, height=7, width=55)
        self.elections.pack(fill="both", expand=True)
        for key, value in election.get("eligible", {}).items():
            self.elections.insert("end", f"{key} {value}\n")
        tab = ttk.Frame(self, padding=12)
        self.add(tab, text="21–22")
        ttk.Label(tab, text="One entry per row. Separate fields with |. Source IDs identify your records.\n"
                  "The draft lists required attachments. Supply the actual forms separately.").pack(anchor="w")
        self.support = {}
        for key, names, caption in (
                ("credit_rows", ("form", "amount", "source_id"), "21  Form 1118 or 3800 | Amount | Source ID"),
                ("recapture_rows", ("kind", "support_form", "amount", "source_id"),
                 "22  LIHTC, QEV or NMTC | Support form | Amount | Source ID"),
                ("form_3800", ("line", "amount", "applied"),
                 "3800 Part III line | Nonpassive credit (e) | Applied (i)"),
                ("carryovers_3800", ("line", "year", "amount"),
                 "Part IV line | Origin year | Nonpassive amount | Original credit and year=allowed amounts\n"
                 "Optional: | pass-through EIN | passive before | passive after | source item count. "
                 "Example 1e | 2024 | 150 | 200 2024=0 | 12-3456789 | 80 | 60 | 2")):
            if key == "form_3800":
                tab = ttk.Frame(self, padding=12)
                self.add(tab, text="3800")
                ttk.Label(tab, text="Direct credits only. No transfers, CAMT, BEAT, pass-throughs, carrybacks,\n"
                          "controlled groups or special limits. Check application order and prior balances.\n"
                          "Combine ordinary entries by line, for example 1e | 100 | 100. Enter line 38 on the 21–22 tab.\n"
                          "For reviewed full elections only, append | registration number from Form 3468\n"
                          "on 1d (48C), 1v (48E) or 4a (48). Enter one row per facility with the first registration first.\n"
                          "Enter the net payment on line 23f.").pack(anchor="w")
            ttk.Label(tab, text=caption).pack(anchor="w")
            box = tk.Text(tab, height=5, width=65, wrap="none")
            box.pack(fill="both", expand=True)
            for item in review.get(key, []):
                extra = (("registration",) if key == "form_3800" and "registration" in item else ())
                if key == "carryovers_3800":
                    extra = tuple(k for k in ("history", "pass_through_ein", "passive_before",
                                               "passive_after", "part_vi_item_count") if k in item)
                columns = names + extra
                box.insert("end", " | ".join(str(item[name]) for name in columns) + "\n")
            verified = tk.BooleanVar(tab, value=bool(review.get(key)) and
                                     all(item.get("reviewed") is True for item in review.get(key, [])))
            ttk.Checkbutton(tab, text="I reviewed these amounts against the source records.",
                            variable=verified).pack(anchor="w")
            box.edit_modified(False)
            box.bind("<<Modified>>", lambda event, flag=verified: self._reset_review(event.widget, flag))
            self.support[key] = (box, names, verified)
        tab = ttk.Frame(self, padding=12)
        self.add(tab, text="8826")
        access = review.get("form_8826", {})
        self.access = {}
        for name, label in (("receipts", "2024 gross receipts including predecessors, less returns and allowances"),
                            ("employees", "2024 employees working at least 30 hours per week for at least 20 weeks")):
            ttk.Label(tab, text=label).pack(anchor="w")
            var = tk.StringVar(tab, value=access.get(name, ""))
            self.access[name] = var
            ttk.Entry(tab, textvariable=var).pack(anchor="w")
        ttk.Label(tab, text="If this is the only credit, leave tabs 3800 and 21–22 blank and enter the allowed amount on line 21.\n"
                  "2025 eligible costs, one per row. Enter audio, visual, equipment or barrier and amount.\n"
                  "For barrier removal include the facility's first service date. Example   barrier 650 1989-05-01").pack(anchor="w")
        self.access_costs = tk.Text(tab, height=6, width=65)
        self.access_costs.pack(fill="both", expand=True)
        for expense in access.get("expenses", []):
            self.access_costs.insert("end", f"{expense['kind']} {expense['amount']} {expense.get('facility_date', '')}\n")
        self.access_reviewed = tk.BooleanVar(tab, value=access.get("reviewed") is True)
        ttk.Checkbutton(tab, variable=self.access_reviewed,
                        text="Elect disabled access credit. Reviewed reasonable, necessary ADA costs. No common control\n"
                             "or pass-throughs. Excluded line 6 credit from deductions, basis and other credits.").pack(anchor="w")
        for var in self.access.values():
            var.trace_add("write", lambda *_: self.access_reviewed.set(False))
        self.access_costs.edit_modified(False)
        self.access_costs.bind("<<Modified>>", lambda event: self._reset_review(event.widget, self.access_reviewed))
        from taxora import form4136
        tab = ttk.Frame(self, padding=12)
        self.add(tab, text="4136")
        fuel = review.get("form_4136", {})
        ttk.Label(tab, text="One row per qualifying business activity. Diesel types: 2 off-highway, 6 qualified local bus,\n"
                  "7 school bus, 8 non-propulsion use, 11 blood collector, 13 nonprofit education,\n"
                  "14 government, or 15 aircraft museum. Type 2 is the default.\n"
                  "Enter eight required fields, then optional columns: diesel type, gasoline type (4 fishing, 5/7 bus,\n"
                  "11 blood collector, 13 nonprofit education, 14 government, 15 aircraft museum), aviation gas\n"
                  "type 1/2/9/10/11/13/14/15, other gasoline gallons/cost, farm gas gallons/cost,\n"
                  "farm diesel gallons/cost, train diesel gallons/cost, bus diesel gallons/cost, aviation gas 2b gallons/cost,\n"
                  "exported aviation gas 2c gallons/cost, foreign-trade aviation gas 2d gallons/cost, commercial\n"
                  "aviation gas 2a gallons/cost, exported gasoline 1d gallons/cost, exported diesel 3e gallons/cost.").pack(anchor="w")
        ttk.Label(tab, text="Line 11 optional columns: for each fuel in this order, enter quantity | unit | actual cost | use type: LPG, P-Series, CNG, liquefied hydrogen, coal-derived liquid, biomass liquid, LNG, biomass-derived gas; then an optional shared use type default. Types: 1, 2, 4, 5, 6, 7, 11, 13, 14, 15. LPG units: gallons/pounds; CNG: pounds/cubic_feet; LNG: gallons/pounds; other fuels: gallons. IRS GGE/DGE conversions are calculated.").pack(anchor="w")
        self.fuel_rows = tk.Text(tab, height=8, width=68, wrap="none")
        self.fuel_rows.pack(fill="both", expand=True)
        for activity in fuel.get("activities", []):
            row_values = [*(activity[k] for k in form4136.FIELDS)]
            if any(activity.get(key) not in (None, "", "0", "0.00")
                   for key in form4136.ACTIVITY_OPTIONAL_FIELDS):
                row_values.extend(activity.get(key, "") for key in form4136.ACTIVITY_OPTIONAL_FIELDS)
            self.fuel_rows.insert("end", " | ".join(str(value) for value in row_values) + "\n")
        ttk.Label(tab, text="Registered ultimate-vendor sales: one pipe-delimited row per sale and claim. Columns: activity number (1-based) | line (6a-8f) | invoice/reference | gallons | actual cost | IRS registration (UV/UP/UB/UA + number) | use type when required | buyer name | buyer TIN | buyer address | sale date (YYYY-MM-DD) | required buyer certificate/waiver checked (yes). Use types are required for 8d/e/f. A sale may appear twice only for a matching 8f claim paired to the same type 9 line 8d/e sale.").pack(anchor="w")
        self.vendor_rows = tk.Text(tab, height=5, width=68, wrap="none")
        self.vendor_rows.pack(fill="both", expand=True)
        for row in fuel.get("ultimate_vendor_claims", []):
            columns = ("activity_index", "line", "sale_id", "gallons", "cost", "registration",
                       "use_type", "buyer_name", "buyer_tin", "buyer_address", "sale_date")
            self.vendor_rows.insert("end", " | ".join(str(row.get(key, "")) for key in columns)
                                    + " | yes\n")
        self.fuel_vendor_sales_reviewed = tk.BooleanVar(
            tab, value=fuel.get("ultimate_vendor_sales_reviewed") is True)
        ttk.Checkbutton(tab, variable=self.fuel_vendor_sales_reviewed,
                        text="I reviewed each active registration, eligible tax-excluded/repaid/consented sale, undyed fuel, required unexpired buyer certificate or waiver (including no reason to doubt it), and no-duplicate-gallon support.").pack(anchor="w")
        self.vendor_rows.edit_modified(False)
        self.vendor_rows.bind("<<Modified>>", lambda event: self._reset_review(event.widget, self.fuel_vendor_sales_reviewed))
        self.fuel_alternative_use_reviewed = tk.BooleanVar(
            tab, value=fuel.get("alternative_fuel_use_reviewed") is True)
        ttk.Checkbutton(tab, variable=self.fuel_alternative_use_reviewed,
                        text="For line 11, I reviewed ultimate-purchaser status, federal tax paid, eligible nontaxable use, and that no gallons were claimed or refunded elsewhere.").pack(anchor="w")
        self.fuel_reviewed = tk.BooleanVar(tab, value=fuel.get("reviewed") is True)
        ttk.Checkbutton(tab, variable=self.fuel_reviewed,
                        text="I reviewed qualifying business use, activity codes, taxed fuel, costs, sellers and dates.\n"
                             "No highway vehicles, personal use, visible dye, prior claims or duplicate refunds.").pack(anchor="w")
        self.fuel_farm_use_reviewed = tk.BooleanVar(tab, value=fuel.get("farm_use_reviewed") is True)
        ttk.Checkbutton(tab, variable=self.fuel_farm_use_reviewed,
                        text="For farm fuel, including kerosene line 4b: reviewed use on a farm for farming purposes.").pack(anchor="w")
        self.fuel_type8_reviewed = tk.BooleanVar(tab, value=fuel.get("diesel_type8_use_reviewed") is True)
        ttk.Checkbutton(tab, variable=self.fuel_type8_reviewed,
                        text="For type 8 diesel: reviewed it was not used to propel a train or diesel highway vehicle,\n"
                             "and was not off-highway business use (for example, qualifying heating oil/motorboat use).").pack(anchor="w")
        self.fuel_type67_reviewed = tk.BooleanVar(tab, value=fuel.get("diesel_type67_use_reviewed") is True)
        ttk.Checkbutton(tab, variable=self.fuel_type67_reviewed,
                        text="For diesel type 6 or 7: reviewed qualified local-bus or school-bus use and eligibility.").pack(anchor="w")
        self.fuel_diesel_other_reviewed = tk.BooleanVar(tab, value=fuel.get("diesel_other_use_reviewed") is True)
        ttk.Checkbutton(tab, variable=self.fuel_diesel_other_reviewed,
                        text="For diesel type 11, 13, 14, or 15: reviewed qualified organization/use and claimant eligibility; "
                             "for types 13/14, also verified the claim right was not waived.").pack(anchor="w")
        self.fuel_fishing_reviewed = tk.BooleanVar(tab, value=fuel.get("fishing_use_reviewed") is True)
        ttk.Checkbutton(tab, variable=self.fuel_fishing_reviewed,
                        text="For gasoline type 4: reviewed the boat was engaged in commercial fishing.").pack(anchor="w")
        self.fuel_gas_bus_reviewed = tk.BooleanVar(tab, value=fuel.get("gas_bus_use_reviewed") is True)
        ttk.Checkbutton(tab, variable=self.fuel_gas_bus_reviewed,
                        text="For gasoline type 5 or 7: reviewed qualifying intercity/local or school-bus use.").pack(anchor="w")
        self.fuel_gas_other_reviewed = tk.BooleanVar(tab, value=fuel.get("gas_other_use_reviewed") is True)
        ttk.Checkbutton(tab, variable=self.fuel_gas_other_reviewed,
                        text="For gasoline type 11, 13, 14, or 15: reviewed qualified organization/use and claimant eligibility; "
                             "for types 13/14, also verified the claim right was not waived.").pack(anchor="w")
        self.fuel_aviation_use_reviewed = tk.BooleanVar(tab, value=fuel.get("aviation_use_reviewed") is True)
        ttk.Checkbutton(tab, variable=self.fuel_aviation_use_reviewed,
                        text="For aviation gasoline line 2b: reviewed an eligible type of use and ultimate-purchaser status; "
                             "for types 13/14, verified the claim was not waived and no certificate was given to the card issuer.").pack(anchor="w")
        self.fuel_aviation_export_reviewed = tk.BooleanVar(
            tab, value=fuel.get("aviation_export_reviewed") is True)
        ttk.Checkbutton(tab, variable=self.fuel_aviation_export_reviewed,
                        text="For exported aviation gasoline line 2c: reviewed the type 3 export and retained IRS-accepted proof of exportation.").pack(anchor="w")
        self.fuel_aviation_lust_reviewed = tk.BooleanVar(
            tab, value=fuel.get("aviation_lust_reviewed") is True)
        ttk.Checkbutton(tab, variable=self.fuel_aviation_lust_reviewed,
                        text="For aviation fuel line 2d: reviewed type 9 foreign-trade use and that LUST tax was paid.").pack(anchor="w")
        self.fuel_aviation_commercial_reviewed = tk.BooleanVar(
            tab, value=fuel.get("aviation_commercial_reviewed") is True)
        ttk.Checkbutton(tab, variable=self.fuel_aviation_commercial_reviewed,
                        text="For aviation gasoline line 2a: reviewed use in commercial aviation other than foreign trade.").pack(anchor="w")
        self.fuel_kerosene_reviewed = tk.BooleanVar(tab, value=fuel.get("kerosene_use_reviewed") is True)
        ttk.Checkbutton(tab, variable=self.fuel_kerosene_reviewed,
                        text="For kerosene line 4a: reviewed eligible use, ultimate-purchaser status, undyed fuel, and any type 13/14 no-waiver rule.").pack(anchor="w")
        self.fuel_kerosene_offhighway_reviewed = tk.BooleanVar(
            tab, value=fuel.get("kerosene_offhighway_reviewed") is True)
        ttk.Checkbutton(tab, variable=self.fuel_kerosene_offhighway_reviewed,
                        text="For kerosene lines 4e/4f: reviewed type 2 off-highway business use, ultimate-purchaser status, undyed fuel, and tax-rate records.").pack(anchor="w")
        self.fuel_kerosene_bus_reviewed = tk.BooleanVar(
            tab, value=fuel.get("kerosene_bus_use_reviewed") is True)
        ttk.Checkbutton(tab, variable=self.fuel_kerosene_bus_reviewed,
                        text="For kerosene line 4c: reviewed eligible intercity/local-bus use and ultimate-purchaser status.").pack(anchor="w")
        self.fuel_kerosene_commercial_aviation_reviewed = tk.BooleanVar(
            tab, value=fuel.get("kerosene_commercial_aviation_reviewed") is True)
        ttk.Checkbutton(tab, variable=self.fuel_kerosene_commercial_aviation_reviewed,
                        text="For kerosene lines 5a/5b: reviewed ultimate-purchaser commercial aviation use outside foreign trade and the tax rate paid.").pack(anchor="w")
        self.fuel_kerosene_noncommercial_aviation_reviewed = tk.BooleanVar(
            tab, value=fuel.get("kerosene_noncommercial_aviation_reviewed") is True)
        ttk.Checkbutton(tab, variable=self.fuel_kerosene_noncommercial_aviation_reviewed,
                        text="For kerosene lines 5c/5d: reviewed nonexempt noncommercial aviation use, eligible type, claimant status, and no waiver.").pack(anchor="w")
        self.fuel_kerosene_aviation_lust_reviewed = tk.BooleanVar(
            tab, value=fuel.get("kerosene_aviation_lust_reviewed") is True)
        ttk.Checkbutton(tab, variable=self.fuel_kerosene_aviation_lust_reviewed,
                        text="For kerosene line 5e: reviewed type 9 foreign-trade aviation use and LUST tax paid.").pack(anchor="w")
        self.fuel_diesel_water_use_reviewed = tk.BooleanVar(
            tab, value=fuel.get("diesel_water_use_reviewed") is True)
        ttk.Checkbutton(tab, variable=self.fuel_diesel_water_use_reviewed,
                        text="For diesel-water emulsion line 14a: reviewed qualifying emulsion, allowed use, ultimate-purchaser status, and any type 13/14 no-waiver rule.").pack(anchor="w")
        self.fuel_diesel_water_export_reviewed = tk.BooleanVar(
            tab, value=fuel.get("diesel_water_export_reviewed") is True)
        ttk.Checkbutton(tab, variable=self.fuel_diesel_water_export_reviewed,
                        text="For diesel-water emulsion line 14b: reviewed type 3 export and retained proof of exportation.").pack(anchor="w")
        self.fuel_diesel_water_blending_reviewed = tk.BooleanVar(
            tab, value=fuel.get("diesel_water_blending_reviewed") is True)
        ttk.Checkbutton(tab, variable=self.fuel_diesel_water_blending_reviewed,
                        text="For Form 4136 line 15: reviewed that the filer produced and sold or used the emulsion, verified an active IRS Form 637 M registration, and reviewed all four certifications.").pack(anchor="w")
        self.fuel_dyed_export_reviewed = tk.BooleanVar(
            tab, value=fuel.get("dyed_fuel_export_reviewed") is True)
        ttk.Checkbutton(tab, variable=self.fuel_dyed_export_reviewed,
                        text="For Form 4136 lines 16a-b: reviewed exporter eligibility, dyed-fuel identity, $.001 tax paid and proof of exportation.").pack(anchor="w")
        self.fuel_diesel_water_blender_registration = tk.StringVar(
            tab, value=fuel.get("diesel_water_blender_registration", ""))
        ttk.Label(tab, text="Form 637 M registration number").pack(anchor="w")
        ttk.Entry(tab, textvariable=self.fuel_diesel_water_blender_registration).pack(fill="x")
        self.fuel_card_issuer_registration = tk.StringVar(
            tab, value=fuel.get("card_issuer_registration", ""))
        ttk.Label(tab, text="Form 4136 line 13 registered credit-card issuer registration number").pack(anchor="w")
        ttk.Entry(tab, textvariable=self.fuel_card_issuer_registration).pack(fill="x")
        self.fuel_card_issuer_eligibility_reviewed = tk.BooleanVar(
            tab, value=fuel.get("card_issuer_eligibility_reviewed") is True)
        ttk.Checkbutton(tab, variable=self.fuel_card_issuer_eligibility_reviewed,
                        text="For line 13: reviewed active IRS registration, government-only purchase, tax not collected or purchaser consent, vendor reimbursement, and valid purchaser certificate.").pack(anchor="w")
        self.fuel_card_issuer_vars = {}
        for issuer_fuel, label in (("diesel", "Diesel"), ("kerosene", "Kerosene"),
                            ("aviation_kerosene", "Aviation kerosene")):
            ttk.Label(tab, text=f"Line 13 {label}: gallons and actual cost").pack(anchor="w")
            gallons = tk.StringVar(tab, value=fuel.get(f"card_issuer_{issuer_fuel}_gallons", "0"))
            cost = tk.StringVar(tab, value=fuel.get(f"card_issuer_{issuer_fuel}_cost", "0"))
            ttk.Entry(tab, textvariable=gallons).pack(fill="x")
            ttk.Entry(tab, textvariable=cost).pack(fill="x")
            self.fuel_card_issuer_vars[issuer_fuel] = (gallons, cost)
        self.fuel_card_issuer_aviation_rate = tk.StringVar(
            tab, value=fuel.get("card_issuer_aviation_kerosene_tax_rate", "0.219"))
        ttk.Label(tab, text="Line 13c aviation kerosene tax paid").pack(anchor="w")
        ttk.Combobox(tab, textvariable=self.fuel_card_issuer_aviation_rate,
                     values=("0.219", "0.244"), state="readonly").pack(fill="x")
        self.fuel_exported_reviewed = tk.BooleanVar(tab, value=fuel.get("exported_fuel_reviewed") is True)
        ttk.Checkbutton(tab, variable=self.fuel_exported_reviewed,
                        text="For exported gasoline, diesel, or nonaviation kerosene: reviewed type 3 export and retained proof of exportation.").pack(anchor="w")
        self.fuel_rows.edit_modified(False)
        self.fuel_rows.bind("<<Modified>>", lambda event: self._reset_review(event.widget, self.fuel_reviewed))
        self.fuel_rows.bind("<<Modified>>", lambda event: self._reset_review(event.widget, self.fuel_alternative_use_reviewed), add="+")
        self.funds = list(review.get("form_2439", []))
        tab = ttk.Frame(self, padding=12)
        self.add(tab, text="2439")
        ttk.Label(tab, text="Select the issuer's Copy B PDF page. Include box 1a as Form 2439 income in Qualification.\n"
                  "Enter the net Schedule D gain on line 5 and box 2 tax on line 23d.").pack(anchor="w")
        self.fund_list = tk.Listbox(tab, height=5)
        self.fund_list.pack(fill="x")
        for fund in self.funds:
            self._show_fund(fund)
        self.fund_inputs = []
        for label in ("Copy B page number", "Box 1a gain", "Box 2 tax", "Form 8949 box F or L (digital assets)"):
            ttk.Label(tab, text=label).pack(anchor="w")
            entry = ttk.Entry(tab)
            entry.pack(anchor="w")
            self.fund_inputs.append(entry)
        ttk.Button(tab, text="Confirm 2025 amounts and shareholder, then import Copy B",
                   command=self._add_fund).pack(anchor="w")
        ttk.Button(tab, text="Remove selected notice", command=self._remove_fund).pack(anchor="w")
        self.statements = {}
        for line, title in (("7", "Other income"), ("15", "Other deductions")):
            tab = ttk.Frame(self, padding=12)
            self.add(tab, text=f"{line}  {title}")
            ttk.Label(tab, text="One item per row. Enter the description followed by a space and the amount.").pack(anchor="w")
            box = tk.Text(tab, height=12, width=68, wrap="none")
            box.pack(fill="both", expand=True)
            for item in review.get("statements", {}).get(line, []):
                box.insert("end", f"{item['type']} {item['amount']}\n")
            self.statements[line] = box

    @staticmethod
    def _reset_review(box, flag):
        if box.edit_modified():
            flag.set(False)
            box.edit_modified(False)

    def _show_fund(self, fund):
        self.fund_list.insert("end", f"Copy B   {fund['box']}   gain {fund['gain']}   tax {fund['tax']}")

    def _remove_fund(self):
        selected = self.fund_list.curselection()
        if selected:
            self.funds.pop(selected[0])
            self.fund_list.delete(selected[0])

    def _add_fund(self):
        from tkinter import filedialog, messagebox
        from taxora import form2439
        page, gain, tax, box = (entry.get().strip() for entry in self.fund_inputs)
        path = filedialog.askopenfilename(parent=self, filetypes=[("Copy B", "*.pdf")])
        if not path:
            return
        try:
            ein = self.identity["ein"].get().strip()
            if not ein:
                raise ValueError("Enter the association EIN first.")
            fund = dict(gain=gain, tax=tax, box=box.upper(), reviewed=True, ein=ein,
                        copy=form2439.capture_copy(path, int(page)))
            form2439.compute([*self.funds, fund], ein)
        except (ValueError, OSError) as exc:
            messagebox.showerror("Form 2439", str(exc), parent=self)
            return
        from PIL import ImageTk
        image = form2439.copy_image(fund["copy"])
        image.thumbnail((950, 1150))
        preview = tk.Toplevel(self)
        preview.title("Verify Form 2439 Copy B")
        photo = ImageTk.PhotoImage(image, master=preview)
        confirmed = []
        ttk.Label(preview, text=f"Confirm the 2025 Copy B shows EIN {ein}, gain {gain} and tax {tax}. "
                  "Cancel if any information is missing.").pack()
        def accept():
            confirmed.append(True)
            preview.destroy()
        ttk.Button(preview, text="Confirm visible Copy B details", command=accept).pack()
        ttk.Button(preview, text="Cancel", command=preview.destroy).pack()
        canvas = tk.Canvas(preview, width=image.width, height=min(image.height, 550),
                           scrollregion=(0, 0, image.width, image.height))
        scroll = ttk.Scrollbar(preview, command=canvas.yview)
        canvas.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        canvas.pack(fill="both", expand=True)
        canvas.create_image(0, 0, anchor="nw", image=photo)
        preview.transient(self.winfo_toplevel())
        preview.grab_set()
        self.wait_window(preview)
        if not confirmed:
            return
        self.funds.append(fund)
        self._show_fund(fund)
        for entry in self.fund_inputs:
            entry.delete(0, "end")

    def payload(self):
        screen = self.screen
        if screen.amount_var.get().strip() or screen.label_var.get().strip():
            raise ValueError("Add or clear the unfinished income item before saving.")
        if screen.assoc_var.get() != self.kind:
            raise ValueError("Association type must match the open return.")
        data = dict(identity={k: v.get().strip() for k, v in self.identity.items()},
                    eligibility=dict(type_confirmed=self.kind if self.confirm_type.get() else None,
                                     no_private_profit=self.no_profit.get(), elect_528=self.elect.get()),
                    items=[asdict(item) for item in screen.items],
                    expenditures=screen.expend_var.get().strip(),
                    qualifying_expenditures=screen.qualifying_var.get().strip(),
                    tax_exempt_interest=self.interest.get().strip())
        credit, refund = self.credit.get().strip(), self.refund.get().strip()
        capital = {key: value.get().strip() for key, value in self.capital.items()}
        from taxora.corporate_4562 import KEYS
        assets = []
        for line in self.assets.get("1.0", "end").splitlines():
            if not line.strip():
                continue
            parts = line.split()
            if len(parts) != len(KEYS) or not parts[2].isdecimal():
                raise ValueError("Enter five fields per asset with whole recovery years.")
            parts[2] = int(parts[2])
            assets.append(dict(zip(KEYS, parts)))
        if assets or self.inventory_reviewed.get():
            data["form_4562"] = dict(assets=assets, reviewed=self.inventory_reviewed.get())
        values = {key: v.get().strip() for key, v in self.section_values.items()}
        eligible = {}
        for line in self.elections.get("1.0", "end").splitlines():
            if not line.strip():
                continue
            parts = line.split()
            if len(parts) != 2 or parts[0] in eligible:
                raise ValueError("Enter each eligible asset ID once with its elected amount.")
            eligible[parts[0]] = parts[1]
        if eligible or self.confirm_179.get() or any(values.values()):
            if "form_4562" not in data:
                raise ValueError("Complete Form 4562 before claiming section 179.")
            data["form_4562"]["section179"] = dict(values, eligible=eligible, confirmed=self.confirm_179.get())
        sales = []
        for values, reported in self.sales:
            row = {key: var.get().strip() for key, var in values.items()}
            if any(row.values()) or reported.get():
                sales.append(dict(row, reported=reported.get()))
        prior = self.prior_losses.get().strip()
        if sales or self.ordinary_only.get() or prior:
            data["form_4797"] = dict(sales=sales, ordinary_only=self.ordinary_only.get())
            if prior:
                data["form_4797"]["prior_1231_losses"] = prior
        if any(capital.values()) or self.direct_only.get():
            data["schedule_d"] = dict(capital, direct_only=self.direct_only.get())
        if credit or refund:
            data["overpayment"] = dict(credit=credit, refund=refund)
        for line, box in self.statements.items():
            for i, text in enumerate(box.get("1.0", "end-1c").splitlines(), 1):
                if not text.strip():
                    continue
                parts = text.rsplit(None, 1)
                if len(parts) != 2:
                    raise ValueError(f"Line {line}, row {i} needs a description and amount.")
                data.setdefault("statements", {}).setdefault(line, []).append(
                    {"type": parts[0].strip(), "amount": parts[1]})
        from taxora import form4136
        activities = []
        for line in self.fuel_rows.get("1.0", "end").splitlines():
            if line.strip():
                parts = [part.strip() for part in line.split("|")]
                if len(parts) < len(form4136.FIELDS) or len(parts) > len(form4136.FIELDS) + len(form4136.ACTIVITY_OPTIONAL_FIELDS):
                    raise ValueError("Enter eight required Form 4136 fields followed by the documented optional columns.")
                activity = dict(zip(form4136.FIELDS, parts[:len(form4136.FIELDS)]))
                for key, value in zip(form4136.ACTIVITY_OPTIONAL_FIELDS, parts[len(form4136.FIELDS):]):
                    if value:
                        activity[key] = value
                activities.append(activity)
        if activities or self.fuel_reviewed.get():
            data["form_4136"] = dict(activities=activities,
                                     reviewed=self.fuel_reviewed.get() and not self.fuel_rows.edit_modified(),
                                     farm_use_reviewed=self.fuel_farm_use_reviewed.get(),
                                     diesel_type8_use_reviewed=self.fuel_type8_reviewed.get(),
                                     diesel_type67_use_reviewed=self.fuel_type67_reviewed.get(),
                                     diesel_other_use_reviewed=self.fuel_diesel_other_reviewed.get(),
                                     fishing_use_reviewed=self.fuel_fishing_reviewed.get(),
                                     gas_bus_use_reviewed=self.fuel_gas_bus_reviewed.get(),
                                     gas_other_use_reviewed=self.fuel_gas_other_reviewed.get(),
                                     aviation_use_reviewed=self.fuel_aviation_use_reviewed.get(),
                                     aviation_export_reviewed=self.fuel_aviation_export_reviewed.get(),
                                     aviation_lust_reviewed=self.fuel_aviation_lust_reviewed.get(),
                                     aviation_commercial_reviewed=self.fuel_aviation_commercial_reviewed.get(),
                                     kerosene_use_reviewed=self.fuel_kerosene_reviewed.get(),
                                     kerosene_offhighway_reviewed=self.fuel_kerosene_offhighway_reviewed.get(),
                                     kerosene_bus_use_reviewed=self.fuel_kerosene_bus_reviewed.get(),
                                     kerosene_commercial_aviation_reviewed=self.fuel_kerosene_commercial_aviation_reviewed.get(),
                                     kerosene_noncommercial_aviation_reviewed=self.fuel_kerosene_noncommercial_aviation_reviewed.get(),
                                     kerosene_aviation_lust_reviewed=self.fuel_kerosene_aviation_lust_reviewed.get(),
                                     diesel_water_use_reviewed=self.fuel_diesel_water_use_reviewed.get(),
                                     diesel_water_export_reviewed=self.fuel_diesel_water_export_reviewed.get(),
                                     diesel_water_blending_reviewed=self.fuel_diesel_water_blending_reviewed.get(),
                                     diesel_water_blender_registration=self.fuel_diesel_water_blender_registration.get().strip(),
                                     dyed_fuel_export_reviewed=self.fuel_dyed_export_reviewed.get(),
                                     exported_fuel_reviewed=self.fuel_exported_reviewed.get())
            if self.fuel_alternative_use_reviewed.get():
                data["form_4136"]["alternative_fuel_use_reviewed"] = (
                    not self.fuel_rows.edit_modified())
            registration = self.fuel_card_issuer_registration.get().strip()
            if registration:
                data["form_4136"]["card_issuer_registration"] = registration
            if self.fuel_card_issuer_eligibility_reviewed.get():
                data["form_4136"]["card_issuer_eligibility_reviewed"] = True
            if self.fuel_card_issuer_aviation_rate.get() != "0.219":
                data["form_4136"]["card_issuer_aviation_kerosene_tax_rate"] = self.fuel_card_issuer_aviation_rate.get()
            for issuer_fuel, (gallons, cost) in self.fuel_card_issuer_vars.items():
                gallons_value, cost_value = gallons.get().strip(), cost.get().strip()
                if gallons_value not in ("", "0", "0.0", "0.00") or cost_value not in ("", "0", "0.0", "0.00"):
                    data["form_4136"][f"card_issuer_{issuer_fuel}_gallons"] = gallons_value
                    data["form_4136"][f"card_issuer_{issuer_fuel}_cost"] = cost_value
            vendor_rows = []
            for line in self.vendor_rows.get("1.0", "end").splitlines():
                if not line.strip():
                    continue
                parts = [part.strip() for part in line.split("|")]
                if len(parts) != 12:
                    raise ValueError("Each ultimate-vendor sale needs 12 pipe-delimited fields.")
                vendor_rows.append(dict(zip(("activity_index", "line", "sale_id", "gallons", "cost",
                                             "registration", "use_type", "buyer_name", "buyer_tin",
                                             "buyer_address", "sale_date"), parts[:11]),
                                        supporting_document_reviewed=parts[11].casefold() == "yes"))
            if vendor_rows or self.fuel_vendor_sales_reviewed.get():
                data["form_4136"]["ultimate_vendor_claims"] = vendor_rows
                data["form_4136"]["ultimate_vendor_sales_reviewed"] = (
                    self.fuel_vendor_sales_reviewed.get() and not self.vendor_rows.edit_modified())
        access = {k: v.get().strip() for k, v in self.access.items()}
        costs = self.access_costs.get("1.0", "end").strip()
        if any(access.values()) or costs or self.access_reviewed.get():
            if not access["employees"].isdecimal():
                raise ValueError("Enter a whole number of full-time employees for Form 8826.")
            access["employees"] = int(access["employees"])
            expenses = []
            for line in costs.splitlines():
                parts = line.split()
                if not parts:
                    continue
                if len(parts) not in (2, 3):
                    raise ValueError("Enter expense type, amount and facility date if applicable.")
                expenses.append(dict(zip(("kind", "amount", "facility_date"), parts)))
            data["form_8826"] = dict(access, expenses=expenses,
                                     reviewed=self.access_reviewed.get() and not self.access_costs.edit_modified())
        for key, (box, names, verified) in self.support.items():
            for line in box.get("1.0", "end").splitlines():
                if not line.strip():
                    continue
                parts = [part.strip() for part in line.split("|")]
                columns = names + (("registration",) if key == "form_3800" and len(parts) == 4 else ())
                if key == "carryovers_3800":
                    optional = ("history", "pass_through_ein", "passive_before", "passive_after",
                                "part_vi_item_count")
                    if len(parts) > len(names) + len(optional):
                        raise ValueError("Too many Form 3800 carryover fields.")
                    columns = names + optional[:max(0, len(parts) - len(names))]
                if len(parts) != len(columns):
                    raise ValueError("Separate all credit and recapture fields with |.")
                reviewed = verified.get() and not box.edit_modified()
                if key == "carryovers_3800":
                    if len(parts[1]) != 4 or not parts[1].isdecimal():
                        raise ValueError("Enter a four-digit Form 3800 origin year.")
                    parts[1] = int(parts[1])
                data.setdefault(key, []).append(dict(zip(columns, parts), reviewed=reviewed))
        if any(entry.get().strip() for entry in self.fund_inputs):
            raise ValueError("Import or clear the unfinished Form 2439 notice.")
        if self.funds:
            data["form_2439"] = list(self.funds)
        return data


class HoaScreen(ttk.Frame):
    def __init__(self, master, mode="Light", accent="Green"):
        super().__init__(master, padding=8)
        self.items: list[IncomeItem] = []
        self.view = None
        self._label_to_key = {label: key for key, label, _ in CATEGORY_CHOICES}
        self._build()
        self._refresh()
        if mode:
            try:
                apply_theme(master, mode=mode, accent=accent)
            except tk.TclError:
                pass

    # ----- layout -----
    def _build(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(3, weight=1)

        head = ttk.Frame(self)
        head.grid(row=0, column=0, sticky="ew")
        ttk.Label(head, text="Form 1120-H  Items B and C").pack(side="left")
        self.status_var = tk.StringVar()
        ttk.Label(head, textvariable=self.status_var, font=("", 10, "bold")).pack(side="right")

        entry = ttk.LabelFrame(self, text="Income item (Alt+I to focus)", padding=4)
        entry.grid(row=1, column=0, sticky="ew", pady=4)
        self.label_var = tk.StringVar()
        self.category_var = tk.StringVar(value=CATEGORY_CHOICES[0][1])
        self.amount_var = tk.StringVar()
        ttk.Label(entry, text="Label").grid(row=0, column=0, sticky="w")
        self.label_entry = ttk.Entry(entry, textvariable=self.label_var, width=28)
        self.label_entry.grid(row=1, column=0, padx=(0, 6))
        ttk.Label(entry, text="Category").grid(row=0, column=1, sticky="w")
        self.category_box = ttk.Combobox(entry, textvariable=self.category_var, width=30,
                                         values=[label for _, label, _ in CATEGORY_CHOICES], state="readonly")
        self.category_box.grid(row=1, column=1, padx=(0, 6))
        ttk.Label(entry, text="Amount").grid(row=0, column=2, sticky="w")
        self.amount_entry = ttk.Entry(entry, textvariable=self.amount_var, width=14)
        self.amount_entry.grid(row=1, column=2, padx=(0, 6))
        self.amount_entry.bind("<Return>", lambda _e: self.add_item())
        ttk.Button(entry, text="Add item (Enter)", command=self.add_item).grid(row=1, column=3)

        ttk.Label(entry, text="Association type").grid(row=2, column=0, sticky="w", pady=(6, 0))
        self.assoc_var = tk.StringVar(value="residential")
        self.assoc_box = ttk.Combobox(entry, textvariable=self.assoc_var, values=list(ASSOCIATION_TYPES),
                                      state="readonly", width=14)
        self.assoc_box.grid(row=3, column=0, sticky="w")
        ttk.Label(entry, text="Total expenditures").grid(row=2, column=1, sticky="w", pady=(6, 0))
        self.expend_var = tk.StringVar()
        self.expend_entry = ttk.Entry(entry, textvariable=self.expend_var, width=14)
        self.expend_entry.grid(row=3, column=1, sticky="w")
        ttk.Label(entry, text="Qualifying expenditures").grid(row=2, column=2, sticky="w", pady=(6, 0))
        self.qualifying_var = tk.StringVar()
        self.qualifying_entry = ttk.Entry(entry, textvariable=self.qualifying_var, width=14)
        self.qualifying_entry.grid(row=3, column=2, sticky="w")
        ttk.Button(entry, text="Check (F5)", command=self._refresh).grid(row=3, column=3)

        body = ttk.Panedwindow(self, orient="vertical")
        body.grid(row=3, column=0, sticky="nsew")

        top = ttk.Frame(body)
        self.items_tree = ttk.Treeview(top, columns=("label", "category", "exempt", "amount"),
                                       show="headings", height=5, selectmode="browse")
        for col, text, width, anchor in (("label", "Label", 200, "w"), ("category", "Category", 220, "w"),
                                         ("exempt", "Exempt", 70, "center"), ("amount", "Amount", 110, "e")):
            self.items_tree.heading(col, text=text, anchor=anchor)
            self.items_tree.column(col, width=width, anchor=anchor, stretch=col == "label")
        self.items_tree.pack(fill="both", expand=True)
        self.items_tree.bind("<Delete>", lambda _e: self.remove_selected())
        self.items_tree.bind("<BackSpace>", lambda _e: self.remove_selected())
        body.add(top, weight=1)

        middle = ttk.Frame(body)
        self.tests_tree = ttk.Treeview(middle, columns=("test", "result", "ratio", "detail"),
                                       show="headings", height=3, selectmode="browse")
        for col, text, width, anchor in (("test", "Test", 180, "w"), ("result", "Result", 110, "w"),
                                         ("ratio", "Ratio", 80, "e"), ("detail", "Detail", 420, "w")):
            self.tests_tree.heading(col, text=text, anchor=anchor)
            self.tests_tree.column(col, width=width, anchor=anchor, stretch=col == "detail")
        self.tests_tree.pack(fill="both", expand=True)
        body.add(middle, weight=1)

        bottom = ttk.Frame(body)
        self.diag_tree = ttk.Treeview(bottom, columns=("sev", "where", "message", "fix"),
                                      show="headings", height=5, selectmode="browse")
        for col, text, width, anchor in (("sev", "Severity", 90, "w"), ("where", "Form / line", 160, "w"),
                                         ("message", "Error", 320, "w"), ("fix", "Fix", 360, "w")):
            self.diag_tree.heading(col, text=text, anchor=anchor)
            self.diag_tree.column(col, width=width, anchor=anchor, stretch=col in ("message", "fix"))
        self.diag_tree.pack(fill="both", expand=True)
        body.add(bottom, weight=1)

        window = self.winfo_toplevel()
        window.bind("<F5>", lambda _e: self._refresh(), add="+")
        window.bind("<Alt-i>", lambda _e: self.label_entry.focus_set(), add="+")
        self.label_entry.focus_set()

    # ----- actions -----
    def focus_field(self, name):
        """Focus the widget that fixes a diagnostic target on this screen, when mapped."""
        widgets = {
            "association_type": self.assoc_box,
            "income_items": self.label_entry,
            "gross_income": self.label_entry,
            "exempt_function_income": self.label_entry,
            "expenditures": self.expend_entry,
            "qualifying_expenditures": self.qualifying_entry,
        }
        widget = widgets.get(str(name))
        if widget is not None:
            widget.focus_set()
        return widget is not None

    def add_item(self):
        label = self.label_var.get().strip() or f"Item {len(self.items) + 1}"
        key = self._label_to_key.get(self.category_var.get(), "")
        amount = self.amount_var.get().strip()
        self.items.append(IncomeItem(label=label, category=key, amount=amount))
        self.label_var.set("")
        self.amount_var.set("")
        self.label_entry.focus_set()
        self._refresh()

    def remove_selected(self):
        selection = self.items_tree.selection()
        if not selection:
            return
        index = self.items_tree.index(selection[0])
        del self.items[index]
        self._refresh()

    def _refresh(self):
        self.view = build_view(self.assoc_var.get(), self.items,
                               self.expend_var.get().strip() or None,
                               self.qualifying_var.get().strip() or None)
        self._render(self.view)

    # ----- rendering -----
    def _render(self, view):
        status = {"qualifies": "Qualifies (screen only)", "does_not_qualify": "Does not qualify",
                  "blocked": "Blocked: fix errors"}[view.status]
        self.status_var.set(status)

        self.items_tree.delete(*self.items_tree.get_children())
        # income_rows follow the entered items one-to-one when classification ran; otherwise exempt is blank
        rows = view.income_rows if len(view.income_rows) == len(self.items) else None
        for idx, item in enumerate(self.items):
            exempt = "" if rows is None else ("Yes" if rows[idx].exempt else "No")
            self.items_tree.insert("", "end", iid=str(idx),
                                   values=(item.label, CATEGORY_LABELS.get(item.category, item.category),
                                           exempt, item.amount))

        self.tests_tree.delete(*self.tests_tree.get_children())
        for test in view.tests:
            result = "Not evaluated" if test.met is None else ("Met" if test.met else "Not met")
            self.tests_tree.insert("", "end", values=(test.name, result, test.ratio, test.detail))

        self.diag_tree.delete(*self.diag_tree.get_children())
        for diag in view.diagnostics:
            self.diag_tree.insert("", "end", values=(diag.severity, f"{diag.form} line {diag.line}",
                                                     diag.message, diag.fix))
