"""Connecticut 2025 Form CT-1120 (corporation business tax) with CT-1120A and CT-1120 ATT, and Form CT-1065/CT-1120SI (composite income tax).

Sources (pinned in data/ct-2025-sources-sha256.json, all Rev. 12/25): ct-1120, ct-1120a, ct-1120-att, ct-1065-ct-1120si and the instructions of
CT-1120 and CT-1065/CT-1120SI.
  CT-1120: the greater of 7.5% of apportioned net income after losses (losses up to half of that income), 0.21% of apportioned capital
  (at most $1,000,000, prorated by month) and $250; a 10% surtax when federal gross income is $100,000,000 or more and the tax is above $250;
  credits up to 50.01% of the tax and never below $250; then the pass-through entity credit.
  Dividends: 70% (less than 20% owned) or 100%, less 5% related expenses.
  Composite return: 6.99% of each nonresident member's Connecticut-sourced income, less credits.
Readings: "carry to six places" is rounded at the sixth place. Loss years are used oldest first. The line 12 total is the overpayment left after
  penalty and interest. Schedule A line 2 of the composite return is the sum of the members' column D, as the instructions say they must agree.
Refused: unreviewed input, credits above line 4, pass-through credit above line 6, a financial service company with capital entries, members with
  negative income, a credit to 2026 above the overpayment.
Entered, not computed: Forms CT-1120K, CT-1120AB, CT-1120I, CT-PET amounts, penalties, corporation interest.
Not built: Parts 3 to 7 of the composite return, Schedule CT K-1, Form CT-PET, combined unitary returns, special apportionment forms.
"""
from decimal import Decimal

from taxora._state_lines import Sheet, ZERO, count, form_lines, nonneg, ratio, signed, whole
from taxora.entry_state_tables import grid, rows
from taxora.release_scope import require_state_package
from .diagnostics import refuse

INCOME_RATE, CAPITAL_RATE, SURTAX, COMPOSITE_RATE = Decimal("0.075"), Decimal("0.0021"), Decimal("0.10"), Decimal("0.0699")
CAPITAL_MAXIMUM, MINIMUM, SURTAX_INCOME, CREDIT_SHARE = Decimal(1000000), Decimal(250), Decimal(100000000), Decimal("0.4999")
_LOSS_YEARS = [str(y) for y in range(2005, 2025)]
_BONUS_YEARS = [str(y) for y in range(2000, 2026) if y != 2006]
_CT = (("a", "Connecticut"), ("b", "Everywhere"))
_K = {"1": "Ordinary business income or loss", "2": "Net rental real estate income or loss", "3": "Other net rental income or loss",
      "4": "Guaranteed payments", "5": "Interest", "6a": "Ordinary dividends", "7": "Royalties", "8": "Net short-term capital gain or loss",
      "9a": "Net long-term capital gain or loss", "10": "Net section 1231 gain or loss", "11": "Other income or loss", "12": "Section 179 deduction",
      "13": "Other deductions"}


def _g(lines, *boxes):
    return grid(tuple(lines.items()), *boxes)


ENTRY_TABLES = {
    "net_income_lines": form_lines("1 Federal taxable income before losses and special deductions; 2 Exempt interest; 3 State and local income taxes;"
                                   " 4 Interest paid to a related member; 5 Intangible expenses paid to a related member; 6 Federal bonus depreciation;"
                                   " 7 Business interest carried forward and deducted; 8 80% of section 179; 9 Other additions; 12 Capital loss carryover;"
                                   " 13 Gain on preserved land; 15 Exception to interest add back (line 1); 16 Exception (line 2); 17 Exception (line 3);"
                                   " 18 Exception for intangible expenses; 19 25% of section 179 of earlier years; 20 Disallowed business interest;"
                                   " 21 Contributions from Connecticut; 22 Cannabis business expenses; 23 Other subtractions"),
    "capital": _g({"1": "Capital stock", "2": "Surplus and undivided profits", "3": "Surplus reserves", "5": "Stock of private corporations"},
                    ("a", "Beginning of year"), ("b", "End of year")),
    "income_receipts": _g({"1": "Sales of goods", "2": "Services", "3": "Rent of property", "4": "Rent of intangibles", "5": "Interest",
                             "6": "Real or intangible property held for sale", "7": "Other"}, *_CT),
    "capital_assets": _g({"1a": "Cash", "1b": "Notes and receivables", "1c": "Investments other than stock", "1d": "Other intangibles",
                            "2a": "Inventories", "2b": "Depreciable assets", "2c": "Land", "2d": "Other tangible property"}, *_CT),
    "loss_carryovers": _g({y: y for y in _LOSS_YEARS}, ("loss", "Apportioned loss"), ("used", "Used through 2024")),
    "bonus_depreciation": _g({y: y for y in _BONUS_YEARS}, ("federal", "2025 MACRS, federal basis"), ("connecticut", "2025 MACRS, Connecticut basis")),
    "schedule_k": _g(_K, ("a", "This entity"), ("b", "From subsidiary entities")),
    "receipts": _g({"1": "Sales of goods", "2": "Services", "3": "Rent of tangible property", "4": "Rent of intangibles",
                      "5": "Intangible property held for sale", "6": "Other"}, *_CT),
    "members": rows(("identification", "Identification number", "text"), ("income", "Connecticut-sourced income"), ("credit", "Member's credit"),
                    ("pe_credit", "Credit from Form CT-PET"), ("indirect_credit", "Indirect credit"), limit=8),
    "subsidiaries": rows(("name", "Name", "text"), ("a", "Amount on federal K-1"), ("b", "From Connecticut sources"), ("c", "Income tax liability"),
                         ("d", "Tax credit reported"), limit=5)}
ENTRY_CAPTIONS = {"net_income_lines": "Schedule D net income", "capital": "Schedule E minimum tax base", "income_receipts": "CT-1120A Schedule Q receipts",
                  "capital_assets": "CT-1120A Schedule S average assets", "dividends_under_20": "Dividends of corporations less than 20% owned",
                  "schedule_k": "Part 1 Schedule C: federal Schedule K", "receipts": "Part 2 receipts", "months_late": "Months late (interest 1% a month)"}
_LETTERS = {"a", "b"}


def _fraction(prefix, sheet, table, lines):
    """Store the two columns and their totals; returns the six place fraction."""
    sheet.columns(table, dict.fromkeys(lines, "ab"))
    a, b = (sum((v for k, v in sheet.items() if k.startswith(sheet.pre) and k.endswith(c)), ZERO) for c in "ab")
    if a > b or not b:
        raise refuse('State CT Business', 'n/a', f"{prefix}: the everywhere total must be entered and cannot be less than the Connecticut total.", f"{prefix}: the everywhere total must be entered and cannot be less than the Connecticut total.")
    return a, b, ratio(a, b, 6)


def compute_ct1120(*, net_income_lines=None, dividends_total=0, dividends_under_20=0, bonus_depreciation=None, loss_carryovers=None, capital=None,
                   income_receipts=None, capital_assets=None, months=12, financial_service_company=False, federal_gross_income=0,
                   recapture=0, credits=0, excess_credit_utilization=0, pe_credit_carryforward=0, pe_credit_applied=0, extension_payment=0,
                   estimated_payments=0, prior_overpayment=0, original_payments=0, refundable_credits=0, original_overpayment=0, penalty=0,
                   interest=0, form_1120i_interest=0, credit_to_2026=0, reviewed=False):
    require_state_package("CT")
    p = "Connecticut Form CT-1120"
    if not reviewed:
        raise refuse('State CT Business', 'n/a', f"{p} input must be reviewed.", f"{p} input must be reviewed.")
    att, app = Sheet(p + " ATT"), Sheet(p + "A")
    d = Sheet(p + " Schedule D", "d")
    d.typed(net_income_lines, "2 3 4 5 6 7 8 12 13 15 16 17 18 19 20 21 22", "1 9 23")
    total, small = nonneg(p, "dividends", dividends_total), nonneg(p, "dividends", dividends_under_20)
    if small > total:
        raise refuse('State CT Business', 'n/a', f"{p}: dividends of corporations less than 20% owned are part of all dividends.", f"{p}: dividends of corporations less than 20% owned are part of all dividends.")
    if total:
        att["i1a"], att["i2a"], att["i3a"] = total, small, total - small
        for line, share in (("i2", Decimal("0.70")), ("i3", Decimal(1))):
            a = att[line + "a"]
            att[line + "c"], att[line + "d"] = whole(a * share), whole(a * Decimal("0.05"))
            att[line + "e"] = att[line + "c"] - att[line + "d"]
        att["i4"] = att["i2e"] + att["i3e"]
        d["d11"] = att["i4"]
    if bonus_depreciation:
        for year, row in bonus_depreciation.items():
            if str(year) not in _BONUS_YEARS:
                raise refuse('State CT Business', 'n/a', f"{p} ATT Schedule J has no year {year}.", f"{p} ATT Schedule J has no year {year}.")
            line = f"j{_BONUS_YEARS.index(str(year)) + 1}"
            att[line + "a"], att[line + "b"] = (nonneg(p, "Schedule J", row.get(c, 0)) for c in ("federal", "connecticut"))
            att[line + "c"] = att[line + "b"] - att[line + "a"]
        d["d14"] = att["j26"] = sum((v for k, v in att.items() if k[0] == "j" and k[-1] == "c"), ZERO)
    d.total("10", "1:9")
    d.total("24", "11:23")
    d.total("25", "10 -24")
    s = Sheet(p)
    s["a1"] = s["a3"] = d["d25"]
    if income_receipts:
        app.pre = "q"
        app["q8a"], app["q8b"], app["q9"] = _fraction(p + "A Schedule Q", app, income_receipts, "1234567")
        s["a2"] = app["q9"]
        s["a3"] = whole(s["a1"] * s["a2"])
    room = whole(max(s["a3"], ZERO) / 2)
    used = left = ZERO
    for n, year in enumerate(_LOSS_YEARS, 1):
        row = {str(k): v for k, v in (loss_carryovers or dict()).items()}.get(year)
        if not row:
            continue
        loss, before = nonneg(p, "loss", row.get("loss", 0)), nonneg(p, "loss", row.get("used", 0))
        if before > loss or (before and year == "2024"):
            raise refuse('State CT Business', 'n/a', f"{p}: the {year} loss cannot have been used that much before 2025.", f"{p}: the {year} loss cannot have been used that much before 2025.")
        now = min(loss - before, room - used)
        used += now
        att.update({f"h{n}a": loss, f"h{n}b": before, f"h{n}c": loss - before, f"h{n}e": now})
        if year == "2024":
            del att["h20b"]                         # no box: that loss is new
        if n > 1:                                   # the 2005 loss ends with 2025
            att[f"h{n}g"] = loss - before - now
            left += loss - before - now
    if {str(k) for k in loss_carryovers or ()} - set(_LOSS_YEARS):
        raise refuse('State CT Business', 'n/a', f"{p}: loss years are 2005 to 2024.", f"{p}: loss years are 2005 to 2024.")
    if s["a3"] < 0:
        att["h21a"] = att["h21g"] = -s["a3"]
        left += -s["a3"]
    if used or left:
        att["h22"], att["h23"] = used, left
    s["a4"], s["a5"] = used, s["a3"] - used
    s["a6"] = whole(max(s["a5"], ZERO) * INCOME_RATE)
    if financial_service_company:
        if capital or capital_assets:
            raise refuse('State CT Business', 'n/a', f"{p}: a financial service company pays the $250 minimum and does not complete Schedule B.", f"{p}: a financial service company pays the $250 minimum and does not complete Schedule B.")
    else:
        e = Sheet(p + " Schedule E", "e").columns(capital, dict.fromkeys("1235", "ab"), losses=("2",))
        e["e4a"], e["e4b"] = (e("1" + c) + e("2" + c) + e("3" + c) for c in "ab")
        e["e4c"], e["e5c"] = whole((e["e4a"] + e["e4b"]) / 2), whole((e("5a") + e("5b")) / 2)
        e["e6"] = s["b1"] = s["b3"] = e["e4c"] - e["e5c"]
        if capital_assets:
            app.pre = "s"
            app["s3a"], app["s3b"], app["s3c"] = _fraction(p + "A Schedule S", app, capital_assets, ("1a", "1b", "1c", "1d", "2a", "2b", "2c", "2d"))
            for part in "12":
                for c in "ab":
                    app[f"s{part}total{c}"] = sum((app(f"{part}{q}{c}") for q in "abcd"), ZERO)
            s["b2"] = app["s3c"]
            s["b3"] = whole(s["b1"] * s["b2"])
        s["b4"] = Decimal(count(p, "months", months, 12))
        if not s["b4"]:
            raise refuse('State CT Business', 'n/a', f"{p}: enter the months covered by the return.", f"{p}: enter the months covered by the return.")
        s["b5"] = whole(s["b3"] * s["b4"] / 12)
        s["b6"] = min(whole(max(s["b5"], ZERO) * CAPITAL_RATE), CAPITAL_MAXIMUM)
        s.update(e)
    c = Sheet(p + " Schedule C", "c")
    c["c1a"] = max(s["a6"], s("b6"), MINIMUM)
    c["c1b"] = whole(c["c1a"] * SURTAX) if c["c1a"] > MINIMUM and nonneg(p, "gross income", federal_gross_income) >= SURTAX_INCOME else ZERO
    c["c1c"] = nonneg(p, "line 1c", recapture)
    c.total("1", "1a 1b 1c")
    c["c2"] = whole(c["c1"] * CREDIT_SHARE)
    c["c3"] = max(c["c2"], MINIMUM)
    c.total("4", "1 -3")
    c["c5a"], c["c5b"] = nonneg(p, "line 5a", credits), nonneg(p, "line 5b", excess_credit_utilization)
    if c["c5a"] > c["c4"]:
        raise refuse('State CT Business', '5a', f"{p} line 5a cannot be more than line 4.", f"{p} line 5a cannot be more than line 4.")
    c.total("5", "5a 5b")
    c.total("6", "1 -5")
    if c["c6"] < 0:
        raise refuse('State CT Business', 'n/a', f"{p} credits cannot be more than the tax.", f"{p} credits cannot be more than the tax.")
    carried, applied = nonneg(p, "Schedule PE", pe_credit_carryforward), nonneg(p, "Schedule PE", pe_credit_applied)
    if applied > min(carried, c["c6"]):
        raise refuse('State CT Business', '2', f"{p} Schedule PE line 2 cannot be more than the carryforward or line 6.", f"{p} Schedule PE line 2 cannot be more than the carryforward or line 6.")
    s["pe1"], s["pe2"], s["pe3"] = carried, applied, carried - applied
    c["c7"] = applied
    c.total("8", "6 -7", least=0)
    for line, amount in (("9a", extension_payment), ("9b", estimated_payments), ("9c", prior_overpayment), ("9d", original_payments),
                         ("9e", refundable_credits), ("10a", original_overpayment), ("11a", penalty), ("11b", interest), ("11c", form_1120i_interest)):
        c["c" + line] = nonneg(p, "line " + line, amount)
    c.total("9", "9a 9b 9c 9d 9e")
    c.total("10b", "9 -10a")
    c.total("10", "8 -10b")
    c.total("11", "11a 11b 11c")
    balance = c("10") + c("11")
    c["c12a"], c["c12"], c["c13"] = nonneg(p, "line 12a", credit_to_2026), max(-balance, ZERO), max(balance, ZERO)
    if c["c12a"] > c["c12"]:
        raise refuse('State CT Business', '12a', f"{p} line 12a cannot be more than the overpayment.", f"{p} line 12a cannot be more than the overpayment.")
    c.total("12b", "12 -12a")
    s.update(d)
    s.update(c)
    out = dict(s)
    if app:
        out["form_ct1120a"] = dict(app)
    if att:
        out["form_ct1120att"] = dict(att)
    return out


def compute_ct1065(*, members=(), subsidiaries=(), schedule_k=None, receipts=None, extension_payment=0, pet_overpayment=0, original_payments=0,
                   original_overpayment=0, penalty=0, months_late=0, reviewed=False):
    require_state_package("CT")
    p = "Connecticut Form CT-1065/CT-1120SI"
    if not reviewed:
        raise refuse('State CT Business', 'n/a', f"{p} input must be reviewed.", f"{p} input must be reviewed.")
    if len(members or ()) > 8 or len(subsidiaries or ()) > 5:
        raise refuse('State CT Business', 'n/a', f"{p}: the form has room for 8 members and 5 subsidiaries; the supplemental attachment is not built.", f"{p}: the form has room for 8 members and 5 subsidiaries; the supplemental attachment is not built.")
    s = Sheet(p)
    for n, m in enumerate(members or (), 1):
        income = nonneg(p, "Schedule B column C", m.get("income", 0))
        tax, credit = whole(income * COMPOSITE_RATE), nonneg(p, "Schedule B column E", m.get("credit", 0))
        direct, indirect = nonneg(p, "Part 8", m.get("pe_credit", 0)), nonneg(p, "Part 8", m.get("indirect_credit", 0))
        s.update({f"b{n}c": income, f"b{n}d": tax, f"b{n}e": credit, f"b{n}f": max(tax - credit, ZERO), f"p{n}b": direct, f"p{n}c": indirect,
                  f"p{n}d": direct + indirect, f"p{n}e": direct + indirect})
        s[f"b{n}g"] = min(s[f"b{n}f"], s[f"p{n}d"])
    for line, column in (("b10", "c"), ("b11", "d"), ("b12", "e"), ("b13", "f")):
        s[line] = sum((s(f"b{n}{column}") for n in range(1, 9)), ZERO)
    for column in "bcde":
        s["p11" + column] = sum((s(f"p{n}{column}") for n in range(1, 9)), ZERO)
    for n, row in enumerate(subsidiaries or (), 1):
        for column in "abcd":
            v = row.get(column, 0)
            s[f"d{n}{column}"] = signed(v) if column in _LETTERS else nonneg(p, "Schedule D", v)
    if subsidiaries:
        for column in "abcd":
            s["d7" + column] = sum((s(f"d{n}{column}") for n in range(1, 6)), ZERO)
    k = Sheet(p + " Schedule C", "k").columns(schedule_k, dict.fromkeys(_K, "ab"), losses=("1", "2", "3", "8", "9a", "10", "11"))
    for line in _K:
        if f"k{line}a" in k or f"k{line}b" in k:
            k[f"k{line}c"] = k(line + "a") - k(line + "b")
    s.update(k)
    if receipts:
        r = Sheet(p + " Part 2", "r")
        r["r7a"], r["r7b"], r["r8"] = _fraction(p + " Part 2", r, receipts, "123456")
        s.update(r)
    else:
        s["r8"] = Decimal("1.000000")
    a = Sheet(p, "a")
    a["a1"], a["a2"], a["a3"] = s["b10"], s["b11"], s["b12"]
    a.total("4", "2 -3", least=0)
    a["a5a"], a["a5b"], a["a5c"], a["a5d"] = nonneg(p, "line 5a", extension_payment), nonneg(p, "line 5b", pet_overpayment), s("d7c"), s["p11e"]
    a["a5e"], a["a6a"] = nonneg(p, "line 5e", original_payments), nonneg(p, "line 6a", original_overpayment)
    a.total("5", "5a 5b 5c 5d 5e")
    a.total("6b", "5 -6a")
    due = a.total("6", "4 -6b")
    a["a7a"], late = nonneg(p, "line 7a", penalty), count(p, "months late", months_late)
    a["a7b"] = whole(max(due, ZERO) * late * Decimal("0.01"))
    a.total("7", "7a 7b")
    a["a8"], a["a9"] = max(-due - a["a7"], ZERO), max(due + a["a7"], ZERO)
    s.update(a)
    return dict(s)
