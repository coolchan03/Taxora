"""New York 2025 Form IT-204 (partnership return): Sections 2 to 10.

Sources (pinned in data/ny-2025-sources-sha256.json): it204_2025_fill_in.pdf (line arithmetic printed on the form), it204i_2025.pdf
(Section 10 instructions).
  Section 2: 3 = 1 - 2; 5 = 3 - 4 (line 4 is line 34 when Section 3 is filled in); 10 = 5 to 9; 20 = 18 - 19; 25 = 11-17 and 20-24; 26 = 10 - 25.
  Section 3: 32 = 27 to 31; 34 = 32 - 33. Section 4: contra lines 42, 50, 52, 55 net against the line above; 57 and 65 are the totals.
  Section 5: 70 = 66 to 69; 73 = 71 + 72; 74 = 70 - 73. Section 6: 80 = 75 to 79; 84 = 81 to 83; 85 = 80 - 84. Section 7: 89 = 88a - 88b.
  Section 10: property, payroll and gross income percentages to two decimals (four decimal places); owned property is the average of the beginning
    and end of year; rented property is eight times the gross rent; 126 = 125 / the number of percentages used.
Readings: a factor with nothing in column A is left out of the count on line 126; line 86 is line 26 when Section 2 is filled in and line 86 is blank.
Refused: unreviewed input, negative amounts on lines that are not income or loss, a New York amount above the total, more than six letters or codes,
  line 100 and other blank lines.
Entered, not computed: every amount from the federal Form 1065 and its schedules, IT-225 totals, partner credit amounts, MCTD percentages.
Not built: Section 1 questions, the analysis by type of partner under line 106, IT-204-IP and IT-204-CP partner schedules (the partner's shares),
  Section 11 lines 133 to 135, 140 to 144 and 149 to 151.
"""
from decimal import Decimal

from taxora._state_lines import Sheet, ZERO, form_lines, ratio
from taxora.entry_state_tables import grid, rows
from taxora.release_scope import require_state_package
from .diagnostics import refuse

INCOME = ("1 Gross receipts or sales; 2 Returns and allowances; 4 Cost of goods sold, if Section 3 is blank; 6 Income or loss from other partnerships,"
          " estates and trusts; 7 Net farm profit or loss; 8 Net gain or loss, Form 4797; 9 Other income or loss; 11 Salaries and wages; 12 Guaranteed"
          " payments to partners; 13 Repairs and maintenance; 14 Bad debts; 15 Rent; 16 Taxes and licenses; 17 Interest; 18 Depreciation; 19"
          " Depreciation on Form 1125-A and elsewhere; 21 Depletion; 22 Retirement plans; 23 Employee benefit programs; 23a Energy efficient"
          " commercial building deductions; 24 Other deductions")
GOODS = ("27 Inventory at beginning of year; 28 Purchases; 29 Cost of labor; 30 Section 263A costs; 31 Other costs; 33 Inventory at end of year;"
         " 37b Closing inventory under LIFO")
ASSETS = (("40", "Cash"), ("41", "Trade notes and accounts receivable"), ("42", "Less allowances for bad debts"), ("43", "Inventories"),
          ("44", "U.S. government obligations"), ("45", "Tax-exempt securities"), ("46", "Other current assets"), ("47a", "Loans to partners"),
          ("47b", "Mortgage and real estate loans"), ("48", "Other investments"), ("49", "Buildings and other depreciable assets"),
          ("50", "Less accumulated depreciation"), ("51", "Depletable assets"), ("52", "Less accumulated depletion"), ("53", "Land"),
          ("54", "Intangible assets"), ("55", "Less accumulated amortization"), ("56", "Other assets"), ("58", "Accounts payable"),
          ("59", "Mortgages, notes payable in less than one year"), ("60", "Other current liabilities"), ("61", "Nonrecourse loans"),
          ("62a", "Loans from partners"), ("62b", "Mortgages, notes payable in one year or more"), ("63", "Other liabilities"),
          ("64", "Partners' capital accounts"))
CONTRA = {"42": "41", "50": "49", "52": "51", "55": "54"}
BOOKS = ("66 Net income or loss per books; 67 Income on the return not recorded on books; 68 Guaranteed payments; 69 Expenses on books not on the return;"
         " 71 Income on books not on the return; 72 Deductions not charged against book income")
CAPITAL = ("75 Balance at beginning of year; 76 Capital contributed, cash; 77 Capital contributed, property; 78 Net income or loss per books;"
           " 79 Other increases; 81 Distributions, cash; 82 Distributions, property; 83 Other decreases")
SHARES = ("86 Ordinary business income or loss, if Section 2 is blank; 87 Net rental real estate income or loss; 88a Other gross rental income;"
          " 88b Expenses from other rental activities; 90 Guaranteed payments; 91 Interest income; 92 Ordinary dividends; 93 Royalties;"
          " 94 Net short-term capital gain or loss; 95 Net long-term capital gain or loss; 96 Net section 1231 gain or loss; 97 Other income or loss;"
          " 98 Section 179 deduction; 99 Other deductions; 101 Net earnings or loss from self-employment; 102 Tax-exempt income and nondeductible"
          " expenses; 103 Distributions, cash and securities; 104 Distributions, other property; 105 Other items reported separately;"
          " 106 Analysis of net income line 1")
OTHER = ("108 Addition modifications (IT-225 line 9); 110 Subtraction modifications (IT-225 line 18); 116a New York source gross income;"
         " 116d Receipts from goods sold by manufacturing; 116e New York basis of manufacturing property; 127 Site preparation credit; 128 Tangible"
         " property credit; 129 Groundwater remediation credit; 136 Excelsior jobs component; 137 Excelsior investment component; 138 Excelsior"
         " research component; 139 Excelsior real property component; 139a Excelsior child care component; 145 Long-term care insurance credit;"
         " 146a Investment credit; 146b Research investment credit; 146c Eligible farmer's rate investment credit")
_LETTERS = rows(("code", "Letter or code", "text"), ("amount", "Amount"), limit=6)
_CODES = rows(("code", "Code", "text"), ("amount", "Amount"), limit=8)
ENTRY_TABLES = {
    "income": form_lines(INCOME), "cost_of_goods": form_lines(GOODS), "books": form_lines(BOOKS), "capital": form_lines(CAPITAL),
    "shares": form_lines(SHARES), "other": form_lines(OTHER),
    "balance_sheet": grid(ASSETS, ("begin", "Beginning of tax year"), ("end", "End of tax year")),
    "itemized_additions": _LETTERS, "itemized_subtractions": _LETTERS, "recaptures": _LETTERS, "flow_through_credits": _CODES,
    "allocation": grid((("119", "Real property owned: average basis"), ("120", "Real property: gross rent paid"), ("121", "Tangible property owned: average"),
                        ("121a", "Tangible property: gross rent paid"), ("123", "Payroll"), ("124", "Gross sales or charges")),
                       ("a", "Everywhere"), ("b", "New York State")),
}
ENTRY_CAPTIONS = {"itemized_additions": "Line 111: additions to itemized deductions", "itemized_subtractions": "Line 113: subtractions from itemized deductions",
                  "flow_through_credits": "Line 147: other flow-through credits", "recaptures": "Line 148: addbacks and recaptures",
                  "allocation": "Section 10 Part 2, if books and records do not show New York income"}


def _names(text):
    return " ".join(item.split()[0] for item in text.split(";"))


def _coded(s, line, table, letters):
    if len(table) > len(letters):
        raise refuse('State NY It204', 'see message', f"{s.prefix} line {line} has room for {len(letters)} entries.", f"{s.prefix} line {line} has room for {len(letters)} entries.")
    for letter, row in zip(letters, table):
        if not str(row.get("code") or "").strip():
            raise refuse('State NY It204', 'see message', f"{s.prefix} line {line} needs a letter or code for each amount.", f"{s.prefix} line {line} needs a letter or code for each amount.")
        s.typed({line + letter: row.get("amount") or "0"}, line + letter)
    return sum((s(line + x) for x in letters), ZERO)


def compute_it204(*, income=None, cost_of_goods=None, balance_sheet=None, books=None, capital=None, shares=None, other=None, itemized_additions=(),
                  itemized_subtractions=(), allocation=None, flow_through_credits=(), recaptures=(), reviewed=False):
    require_state_package("NY")
    p = "New York IT-204"
    if not reviewed:
        raise refuse('State NY It204', 'n/a', f"{p} input must be reviewed.", f"{p} input must be reviewed.")
    s = Sheet(p)
    s.typed(cost_of_goods, _names(GOODS))
    if cost_of_goods:
        s.total("32", "27:31")
        s.total("34", "32 -33")
    s.typed(income, "1 2 4 11 12 13 14 15 16 17 18 19 21 22 23 23a 24", "6 7 8 9")
    if cost_of_goods:
        if "4" in s and s["4"] != s["34"]:
            raise refuse('State NY It204', '4', f"{p} line 4 must equal line 34.", f"{p} line 4 must equal line 34.")
        s["4"] = s["34"]
    if income:
        s.total("3", "1 -2")
        s.total("5", "3 -4")
        s.total("10", "5:9")
        s.total("20", "18 -19")
        s.total("25", "11:17 20:23 23a 24")
        s.total("26", "10 -25")

    for when, gross, net in (("begin", "a", "b"), ("end", "c", "d")):
        for line, _ in ASSETS:
            v = ((balance_sheet or dict()).get(line) or {}).get(when)
            if v is not None:
                s.typed({line: v}, line if line != "64" else "", "64")
                s[line + (gross if line in CONTRA or line in CONTRA.values() else net)] = s.pop(line)
        for less, line in CONTRA.items():
            if line + gross in s or less + gross in s:
                s[less + net] = s(line + gross) - s(less + gross)
        if balance_sheet:
            s["57" + net] = sum((s(k + net) for k, _ in ASSETS[:18] if k not in CONTRA.values()), ZERO)
            s["65" + net] = sum((s(k + net) for k, _ in ASSETS[18:]), ZERO)
    unknown = set(balance_sheet or ()) - {k for k, _ in ASSETS}
    if unknown:
        raise refuse('State NY It204', 'see message', f"{p} Section 4 has no typed line {', '.join(sorted(unknown))}.", f"{p} Section 4 has no typed line {', '.join(sorted(unknown))}.")

    if books:
        s.typed(books, "67 68 69 71 72", "66")
        s.total("70", "66:69")
        s.total("73", "71 72")
        s.total("74", "70 -73")
    if capital:
        s.typed(capital, "76 77 79 81 82 83", "75 78")
        s.total("80", "75:79")
        s.total("84", "81:83")
        s.total("85", "80 -84")
    s.typed(shares, "88a 88b 91 92 93 98 99 103 104", "86 87 90 94 95 96 97 101 102 105 106")
    if income:
        if "86" in s and s["86"] != s["26"]:
            raise refuse('State NY It204', '86', f"{p} line 86 must equal line 26.", f"{p} line 86 must equal line 26.")
        s["86"] = s["26"]
    if "88a" in s or "88b" in s:
        s.total("89", "88a -88b")
    s.typed(other, _names(OTHER))
    if itemized_additions:
        s["112"] = _coded(s, "111", itemized_additions, "abcdef")
    if itemized_subtractions:
        s["114"] = _coded(s, "113", itemized_subtractions, "abcdef")
    _coded(s, "147", flow_through_credits, "abcdefgh")
    _coded(s, "148", recaptures, "abcdef")

    if allocation:
        s.columns(allocation, dict.fromkeys(("119", "120", "121", "121a", "123", "124"), "ab"))
        for c in "ab":
            for line in ("120", "121a"):
                if line + c in s:
                    s[line + c] *= 8
            s["122" + c] = s("119" + c) + s("120" + c) + s("121" + c) + s("121a" + c)
        used = 0
        for line in ("119", "120", "121", "121a", "122", "123", "124"):
            if s(line + "b") > s(line + "a"):
                raise refuse('State NY It204', 'see message', f"{p} line {line}: the New York amount cannot be more than the total.", f"{p} line {line}: the New York amount cannot be more than the total.")
        for line in ("122", "123", "124"):
            if s(line + "a"):
                s[line + "c"] = ratio(s(line + "b"), s(line + "a")) * 100
                used += 1
        if not used:
            raise refuse('State NY It204', 'n/a', f"{p} Section 10 Part 2 needs at least one total in column A.", f"{p} Section 10 Part 2 needs at least one total in column A.")
        s["125"] = s("122c") + s("123c") + s("124c")
        s["126"] = ratio(s["125"], Decimal(used), 2)
    return dict(s)
