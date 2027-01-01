"""Tax year 2026 entry screens for a whole Form 1065 or Form 1120-S set.

Each form has its page 1 screen (taxora.screens_2026) plus screens for the details and Schedule B, Schedule K,
Schedule L, Schedules M-1 and M-2, statements, and one screen per owner (up to OWNERS). ``package`` turns the saved
screens into the input of taxora.business_return_2026, which ties them together and prints the set. Captions follow
the pinned 2026 form faces. An unanswered question is passed on as unanswered, so the set lists it as open; a blank
amount is zero only on a screen marked as reviewed.
"""
from .diagnostics import refuse
from .money import money

OWNERS = 6
ENTITY = ("1a general partnership", "1b limited partnership", "1c limited liability company",
          "1d limited liability partnership", "1e foreign partnership", "1f other")
METHODS = ("cash", "accrual", "other")
YES = ("", "yes", "no")          # "" first: the question may be left open
CHECK = ("", "X")
NAME = {"1065": "Form 1065", "1120s": "Form 1120-S"}
OWNER = {"1065": "Partner", "1120s": "Shareholder"}

_ADDRESS = (("name", "Name"), ("street", "Street"), ("room", "Room or suite"), ("city", "City"), ("state", "State"),
            ("country", "Country (if foreign)"), ("zip", "ZIP code"), ("ein", "Employer identification number"))
_YEAR = (("begin", "Tax year beginning, if not calendar 2026"), ("end", "Tax year ending"), ("end_yy", "Ending year (two digits)"))
_PREPARER = (("preparer", "Preparer's name"), ("ptin", "PTIN"), ("firm", "Firm's name"), ("firm_address", "Firm's address"),
             ("firm_ein", "Firm's EIN"), ("firm_phone", "Firm's phone"))
_BOXES = (("final", "Final return"), ("name_change", "Name change"), ("address_change", "Address change"),
          ("amended", "Amended return"), ("m3", "Schedule M-3 attached"), ("at_risk", "Aggregated activities for at-risk purposes"),
          ("passive_groups", "Grouped activities for passive activity purposes"), ("self_employed", "Preparer is self-employed"))
HEADER_TEXT = {
    "1065": _ADDRESS + (("activity", "A Principal business activity"), ("product", "B Principal product or service"),
                        ("code", "C Business code number"), ("started", "E Date business started")) + _YEAR
    + (("method_other", "H Other accounting method (specify)"),) + _PREPARER,
    "1120s": _ADDRESS + (("election_date", "A S election effective date"), ("code", "B Business activity code"),
                         ("incorporated", "E Date incorporated")) + _YEAR
    + (("officer_title", "Officer's title"),) + _PREPARER,
}
HEADER_CHECK = {"1065": (("initial", "Initial return"),) + _BOXES,
                "1120s": (("termination", "S election termination"),) + _BOXES}
HEADER_YES = {"1065": (("discuss", "IRS may discuss this return with the preparer"),),
              "1120s": (("electing", "G Electing to be an S corporation beginning with this tax year"),
                        ("discuss", "IRS may discuss this return with the preparer"))}

# Schedule B: (line, kind, caption); a "line_sub" entry is the amount or text printed with that question.
B_LINES = {
    "1065": (
        ("2a", "yes", "An entity owned 50% or more"), ("2b", "yes", "An individual or estate owned 50% or more"),
        ("3a", "yes", "Owned 20% directly, or 50%, of a corporation's voting stock"),
        ("3b", "yes", "Owned 20% directly, or 50%, of a partnership or trust"),
        ("4a", "yes", "Total receipts less than $250,000"), ("4b", "yes", "Total assets less than $1 million"),
        ("4c", "yes", "Schedules K-1 filed and furnished on time"), ("4d", "yes", "Schedule M-3 not filed and not required"),
        ("5", "yes", "Publicly traded partnership"), ("6", "yes", "Debt canceled, forgiven or modified"),
        ("7", "yes", "Form 8918 filed or required"), ("8", "yes", "Foreign financial account"), ("8_country", "text", "Country"),
        ("9", "yes", "Foreign trust distribution, grantor or transferor"), ("10a", "yes", "Section 754 election in effect"),
        ("10a_date", "text", "Effective date of the election"), ("10b", "yes", "Section 743(b) adjustment made"),
        ("10b_positive", "text", "Net positive amount"), ("10b_negative", "text", "Net negative amount (without a minus sign)"),
        ("10c", "yes", "Section 734(b) adjustment made"), ("10c_positive", "text", "Net positive amount"),
        ("10c_negative", "text", "Net negative amount (without a minus sign)"),
        ("10d", "yes", "Basis adjustment required for a substantial built-in loss or basis reduction"),
        ("10d_amount", "text", "Amount"), ("11", "check", "Distributed or contributed like-kind exchange property"),
        ("12", "yes", "Distributed an undivided interest in property"), ("13a", "text", "Number of Forms 8858"),
        ("14", "yes", "Has foreign partners"), ("14_count", "text", "Number of Forms 8805"),
        ("15", "text", "Number of Forms 8865"), ("16a", "yes", "Made payments that need Forms 1099"),
        ("16b", "yes", "Filed or will file those Forms 1099"), ("17", "text", "Number of Forms 5471"),
        ("18", "text", "Number of foreign government partners"), ("19", "yes", "Payments that need Forms 1042 and 1042-S"),
        ("20", "yes", "Required to file Form 8938"), ("21", "yes", "Section 721(c) partnership"),
        ("22", "yes", "Interest or royalty disallowed under section 267A"), ("22_amount", "text", "Disallowed amount"),
        ("23", "yes", "Section 163(j) real property or farming election"), ("24", "yes", "Meets a Form 8990 condition"),
        ("25", "yes", "Qualified opportunity fund"), ("25_amount", "text", "Form 8996 line 24"),
        ("26", "text", "Number of foreign partners subject to section 864(c)(8)"),
        ("27", "yes", "Transfers that need section 1.707-8 disclosure"), ("28", "yes", "Acquired by a foreign corporation (section 7874)"),
        ("28a", "text", "Percentage by vote"), ("28b", "text", "Percentage by value"),
        ("29a", "yes", "Form 7208 under the applicable foreign corporation rules"),
        ("29b", "yes", "Form 7208 under the covered surrogate foreign corporation rules"), ("30", "yes", "Digital assets"),
        ("32", "check", "Electing out of subchapter K (section 761)"), ("33", "yes", "Electing out of the centralized audit regime"),
        ("33_amount", "text", "Schedule B-2 Part III line 3")),
    "1120s": (
        ("2a", "text", "Business activity"), ("2b", "text", "Product or service"),
        ("3", "yes", "A shareholder was a disregarded entity, trust, estate or nominee"),
        ("4a", "yes", "Owned 20% directly, or 50%, of a corporation's stock"),
        ("4b", "yes", "Owned 20% directly, or 50%, of a partnership or trust"), ("5a", "yes", "Restricted stock outstanding"),
        ("5a(i)", "text", "Shares of restricted stock"), ("5a(ii)", "text", "Shares of non-restricted stock"),
        ("5b", "yes", "Stock options, warrants or similar outstanding"), ("5b(i)", "text", "Shares outstanding at year end"),
        ("5b(ii)", "text", "Shares outstanding if all were executed"), ("6", "yes", "Form 8918 filed or required"),
        ("7", "check", "Issued publicly offered debt with original issue discount"), ("8", "text", "Net unrealized built-in gain"),
        ("9", "yes", "Section 163(j) real property or farming election"), ("10", "yes", "Meets a Form 8990 condition"),
        ("11", "yes", "Receipts and assets both less than $250,000"), ("12a", "yes", "Non-shareholder debt canceled, forgiven or modified"),
        ("12b", "text", "Principal reduction"), ("13", "yes", "Qualified subchapter S subsidiary election ended"),
        ("14a", "yes", "Made payments that need Forms 1099"), ("14b", "yes", "Filed or will file those Forms 1099"),
        ("15a", "yes", "Qualified opportunity fund"), ("15b", "text", "Form 8996 line 24"), ("16", "yes", "Digital assets")),
}
DUAL = {"8", "10a", "10b", "10c", "10d", "14", "22", "25", "33"}       # Form 1065 questions that take {"yes", sub}

_INCOME = ("Ordinary business income (loss)", "Net rental real estate income (loss)", "Other gross rental income (loss)",
           "Expenses from other rental activities")
_GAINS = ("Net short-term capital gain (loss)", "Net long-term capital gain (loss)", "Collectibles (28%) gain (loss)",
          "Unrecaptured section 1250 gain", "Net section 1231 gain (loss)", "Other income (loss)")
_CREDITS = ("Low-income housing credit (section 42(j)(5))", "Low-income housing credit (other)",
            "Qualified rehabilitation expenditures (rental real estate)", "Other rental real estate credits", "Other rental credits")
_AMT = ("Post-1986 depreciation adjustment", "Adjusted gain or loss", "Depletion (other than oil and gas)",
        "Oil, gas and geothermal gross income", "Oil, gas and geothermal deductions", "Other AMT items")
K_LINES = {
    "1065": dict(zip("1 2 3a 3b 4a 4b 5 6a 6b 6c 7 8 9a 9b 9c 10 11 12 13a 13b 13c 13d 13e 14a 14b 14c 15a 15b 15c 15d 15e "
                     "15f 17a 17b 17c 17d 17e 17f 18a 18b 18c 19a 19b 20a 20b 20c 21".split(), (
        *_INCOME, "Guaranteed payments for services", "Guaranteed payments for capital", "Interest income", "Ordinary dividends",
        "Qualified dividends", "Dividend equivalents", "Royalties", *_GAINS, "Section 179 deduction", "Cash contributions",
        "Noncash contributions", "Investment interest expense", "Section 59(e)(2) expenditures", "Other deductions",
        "Net earnings (loss) from self-employment", "Gross farming or fishing income", "Gross nonfarm income", *_CREDITS,
        "Other credits", *_AMT, "Tax-exempt interest income", "Other tax-exempt income", "Nondeductible expenses",
        "Distributions of cash and marketable securities", "Distributions of other property", "Investment income",
        "Investment expenses", "Other items and amounts", "Total foreign taxes paid or accrued"), strict=True)),
    "1120s": dict(zip("1 2 3a 3b 4 5a 5b 6 7 8a 8b 8c 9 10 11 12a 12b 12c 12d 12e 13a 13b 13c 13d 13e 13f 13g 15a 15b 15c 15d "
                      "15e 15f 16a 16b 16c 16d 16e 16f 17a 17b 17c 17d".split(), (
        *_INCOME, "Interest income", "Ordinary dividends", "Qualified dividends", "Royalties", *_GAINS, "Section 179 deduction",
        "Cash charitable contributions", "Noncash charitable contributions", "Investment interest expense",
        "Section 59(e)(2) expenditures", "Other deductions", *_CREDITS, "Biofuel producer credit", "Other credits", *_AMT,
        "Tax-exempt interest income", "Other tax-exempt income", "Nondeductible expenses", "Distributions",
        "Repayment of loans from shareholders", "Foreign taxes paid or accrued", "Investment income", "Investment expenses",
        "Dividend distributions paid from accumulated earnings and profits", "Other items and amounts"), strict=True)),
}
K_CHECKS = {"1065": (("16a", "Schedule K-2 is attached"), ("16b", "Excepted from filing Schedule K-2")),
            "1120s": (("14a", "Schedule K-2 is attached"), ("14b", "Excepted from filing Schedule K-2"))}
_ANALYSIS = (("i", "corporate"), ("ii", "individual (active)"), ("iii", "individual (passive)"), ("iv", "partnership"),
             ("v", "exempt organization"), ("vi", "nominee or other"))
_ASSETS = ("Cash", "Trade notes and accounts receivable", "Allowance for bad debts", "Inventories", "U.S. Government obligations",
           "Tax-exempt securities", "Other current assets")
_FIXED = ("Buildings and other depreciable assets", "Accumulated depreciation", "Depletable assets", "Accumulated depletion",
          "Land (net of any amortization)", "Intangible assets (amortizable only)", "Accumulated amortization", "Other assets")
L_LINES = {
    "1065": dict(zip("1 2a 2b 3 4 5 6 7a 7b 8 9a 9b 10a 10b 11 12a 12b 13 15 16 17 18 19a 19b 20 21".split(), (
        *_ASSETS, "Loans to partners", "Mortgage and real estate loans", "Other investments", *_FIXED, "Accounts payable",
        "Mortgages, notes, bonds payable in less than 1 year", "Other current liabilities", "All nonrecourse loans",
        "Loans from partners", "Mortgages, notes, bonds payable in 1 year or more", "Other liabilities",
        "Partners' capital accounts"), strict=True)),
    "1120s": dict(zip("1 2a 2b 3 4 5 6 7 8 9 10a 10b 11a 11b 12 13a 13b 14 16 17 18 19 20 21 22 23 24 25 26".split(), (
        *_ASSETS, "Loans to shareholders", "Mortgage and real estate loans", "Other investments", *_FIXED, "Accounts payable",
        "Mortgages, notes, bonds payable in less than 1 year", "Other current liabilities", "Loans from shareholders",
        "Mortgages, notes, bonds payable in 1 year or more", "Other liabilities", "Capital stock", "Additional paid-in capital",
        "Retained earnings", "Adjustments to shareholders' equity", "Cost of treasury stock"), strict=True)),
}
M1_LINES = {
    "1065": {"1": "Net income (loss) per books", "2": "Income on Schedule K not on books", "3": "Guaranteed payments",
             "4a": "Book depreciation not on Schedule K", "4b": "Travel and entertainment", "4_other": "Other book expenses not on Schedule K",
             "6a": "Tax-exempt interest", "6_other": "Other book income not on Schedule K", "7a": "Depreciation not on books",
             "7_other": "Other deductions not on books"},
    "1120s": {"1": "Net income (loss) per books", "2": "Income on Schedule K not on books",
              "3a": "Book depreciation not on Schedule K", "3b": "Travel and entertainment", "3_other": "Other book expenses not on Schedule K",
              "5a": "Tax-exempt interest", "5_other": "Other book income not on Schedule K", "6a": "Depreciation not on books",
              "6_other": "Other deductions not on books"},
}
M2_1065 = {"1": "Capital at beginning of year", "2a": "Cash contributed", "2b": "Property contributed", "3": "Net income (loss)",
           "4": "Other increases", "6a": "Cash distributed", "6b": "Property distributed", "7": "Other decreases"}
M2_1120S = {"1": "Balance at beginning of year", "2": "Ordinary income", "3": "Other additions",
            "4": "Loss (without a minus sign)", "5": "Other reductions", "7": "Distributions"}
ITEM_L = {"beginning": "Beginning capital account", "contributions": "Capital contributed",
          "current_year_income_loss": "Current year net income (loss)", "other_increase_decrease": "Other increase (decrease)",
          "withdrawals_distributions": "Withdrawals and distributions", "ending": "Ending capital account"}
K1_CAPTION = {"3": "Other net rental income (loss)", "12": "Section 179 deduction"}
K1_GROUP = {"1065": {"13": "Other deductions", "14": "Self-employment earnings (loss)", "15": "Credits", "17": "AMT items",
                     "18": "Tax-exempt income and nondeductible expenses", "19": "Distributions", "20": "Other information"},
            "1120s": {"12": "Other deductions", "13": "Credits", "15": "AMT items", "16": "Items affecting shareholder basis",
                      "17": "Other information"}}


def _boxes(form):
    from . import business_2026_pages as pages
    return pages.F1065_K1_BOXES if form == "1065" else pages.F1120S_K1_BOXES


def _tables(form):
    return (("3a", "corporations owned: name | EIN | country | percent"),
            ("3b", "entities owned: name | EIN | type | country | percent")) if form == "1065" else (
        ("4a", "corporations owned: name | EIN | country | percent | QSub date"),
        ("4b", "entities owned: name | EIN | type | country | percent"))


def screens(make, reviewed):
    """The screens of both forms. ``make`` is screens_2026.Screen; ``reviewed`` its "I have reviewed" field."""
    from . import business_return_2026 as br
    kinds = {"yes": ("choice", YES), "check": ("choice", CHECK), "text": ("text", ())}
    out = []
    for form, name in NAME.items():
        note = f"This prints with the {name} page 1 screen when both are saved in the same client."
        info = [(f"h_{k}", c, "text", ()) for k, c in HEADER_TEXT[form]]
        info.append(("method", "Accounting method", "choice", ("", *METHODS)))
        if form == "1120s":
            info.append(("method_other", "Other accounting method (specify)", "text", ()))
        info += [(f"h_{k}", c, "choice", YES) for k, c in HEADER_YES[form]]
        info += [(f"h_{k}", c, "choice", CHECK) for k, c in HEADER_CHECK[form]]
        if form == "1065":
            info.append(("entity", "Schedule B 1 Type of entity", "choice", ("", *ENTITY)))
        info += [(f"b_{line}", f"Schedule B {line.replace('_', ' ')} {c}", *kinds[kind]) for line, kind, c in B_LINES[form]]
        if form == "1065":
            for who, title in (("pr", "Partnership representative"), ("di", "Designated individual")):
                info += [(f"{who}_{k}", f"{title}: {c}", "text", ()) for k, c in (
                    ("first", "first name or entity name"), ("last", "last name"), ("street", "street"), ("city", "city"),
                    ("state", "state"), ("zip", "ZIP code"), ("phone", "phone"))]
        else:
            info += [("p_28a", "Line 28a credited to 2027 estimated tax", "text", ()), ("p_28b", "Line 28b refunded", "text", ()),
                     ("p_form2220", "Form 2220 is attached", "choice", CHECK)]
        info += [("p_routing", "Direct deposit routing number", "text", ()), ("p_account", "Direct deposit account number", "text", ()),
                 ("p_account_type", "Direct deposit account type", "choice", ("", "checking", "savings"))]
        k = [(f"l{line}", f"Line {line} {c}", "money", ()) for line, c in K_LINES[form].items()]
        k += [(f"t_{line}", f"Line {line} type", "text", ()) for line in br.TYPES[form]]
        k += [(f"x_{line}", f"Line {line} {c}", "choice", YES) for line, c in K_CHECKS[form]]
        if form == "1065":
            k += [(f"a_{line}_{c}", f"Analysis line {line} {kind} partners, {who}", "text", ())
                  for line, kind in (("2a", "general"), ("2b", "limited")) for c, who in _ANALYSIS]
        sheet = [(period[0] + line, f"Line {line} {c}, {when}", "money", ()) for line, c in L_LINES[form].items()
                 for period, when in (("beginning", "beginning of year"), ("ending", "end of year"))]
        books = [(f"m1_{line}", f"Schedule M-1 line {line.replace('_', ' ')} {c}", "money", ()) for line, c in M1_LINES[form].items()]
        if form == "1065":
            books += [(f"m2_{line}", f"Schedule M-2 line {line} {c}", "money", ()) for line, c in M2_1065.items()]
        else:
            books += [(f"m2_{line}_{c}", f"Schedule M-2 line {line} {text}, column ({c})", "money", ())
                      for line, text in M2_1120S.items() for c in br.M2_COLUMNS.get(line, "abcd")]
        rows = [(f"s_{key}", f"{br._place(key)}: description = {'beginning / ending' if key.startswith('L.') else 'amount'}", "text", ())
                for key, document in br.ATTACH[form].items() if document == "statement"]
        rows += [(f"t_{key}", f"Schedule B {key} {c}", "text", ()) for key, c in _tables(form)]
        owner = [("name", f"{OWNER[form]}'s name", "text", ())]
        for box in _boxes(form):
            coded = K1_GROUP[form].get(box)
            text = coded or K1_CAPTION.get(box) or K_LINES[form].get(box, "")
            if box == "12" and form == "1120s":
                text = coded
            owner.append((f"b{box}", f"Box {box} {text}" + (" (amount, or by code: A 100; C 50)" if coded else ""),
                          "text" if coded else "money", ()))
        if form == "1065":
            owner += [(f"cap_{x}", f"Item L {c}", "text", ()) for x, c in ITEM_L.items()]
        for suffix, title, fields in (
                ("info", "details and Schedule B", info), ("k", "Schedule K", [*k, reviewed]),
                ("l", "Schedule L balance sheet", [*sheet, reviewed]), ("m", "Schedules M-1 and M-2", [*books, reviewed]),
                ("st", "statements and ownership tables", [*rows, reviewed]),
                *((f"o{n}", f"{OWNER[form].lower()} {n} (Schedule K-1)", [*owner, reviewed]) for n in range(1, OWNERS + 1))):
            out.append(make(form + suffix, f"{name} {title} (2026)", tuple(fields),
                            lambda v, form=form, suffix=suffix: _alone(form, suffix, v), note=note))
    return out


def _bad(form, line, message, fix):
    return refuse(f"{NAME[form]} (2026)", line, message, fix)


def _coded(form, box, text):
    """A K-1 box: a plain amount, or {code: amount} from "A 100; C 50"."""
    text = text or "0"
    try:
        money(text)
        return text
    except ValueError:
        pass
    out = {}
    for part in (p.strip() for p in text.split(";")):
        code, _, amount = part.partition(" ")
        try:
            money(amount.strip())
        except ValueError:
            amount = ""
        if not amount or not code.isalnum() or not code[0].isalpha() or code.upper() in out:
            raise _bad(form, f"K-1 box {box}", f"K-1 box {box}: {text!r} is not an amount or a list of codes.",
                       "Type an amount, or each code once with its amount, such as A 100; C 50.")
        out[code.upper()] = amount.strip()
    return out


def _rows(form, key, text):
    """Statement rows from "Description = amount; Description = amount" (Schedule L: beginning / ending)."""
    from . import business_return_2026 as br
    out = []
    for part in (p.strip() for p in text.split(";") if p.strip()):
        name, _, amounts = part.rpartition("=")
        values = [a.strip() for a in amounts.split("/")]
        try:
            [money(a) for a in values]
            good = bool(name.strip()) and len(values) == (2 if key.startswith("L.") else 1)
        except ValueError:
            good = False
        if not good:
            raise _bad(form, br._place(key), f"{br._place(key)}: {part!r} is not a description and its amount.",
                       "Type each row as Description = amount, with a semicolon between rows.")
        out.append([name.strip(), *values])
    return out


def _info(form, v):
    """header, schedule_b, representative and payments from the details screen; blanks are left out."""
    header = {k: v[f"h_{k}"] for k, _ in HEADER_TEXT[form] if v[f"h_{k}"]}
    header |= {k: True for k, _ in HEADER_CHECK[form] if v[f"h_{k}"]}
    header |= {k: v[f"h_{k}"] == "yes" for k, _ in HEADER_YES[form] if v[f"h_{k}"]}
    answers = {}
    if form == "1065":
        if v["method"]:
            header["other_method" if v["method"] == "other" else v["method"]] = True
        if v["entity"]:
            answers[v["entity"][:2]] = True
    elif v["method"]:
        if v["method"] == "other" and not v["method_other"]:
            raise _bad(form, "Schedule B 1c", "The other accounting method is not named.", "Name the accounting method.")
        answers |= {"cash": {"1a": True}, "accrual": {"1b": True}, "other": {"1c": v["method_other"]}}[v["method"]]
    subs = {}
    for line, kind, caption in B_LINES[form]:
        text = v[f"b_{line}"]
        base, _, sub = line.partition("_")
        if not text:
            continue
        if sub:
            subs.setdefault(base, {})[sub] = text
        else:
            answers[line] = True if kind == "check" else text
    for base, given in subs.items():
        if base not in answers:
            raise _bad(form, f"Schedule B {base}", f"Schedule B question {base} has a detail but no yes or no.",
                       f"Answer question {base}.")
        answers[base] = {"yes": answers[base], **given}
    if form == "1065" and "14" in answers and type(answers["14"]) is str:
        answers["14"] = {"yes": answers["14"]}            # a bare 14 would be read as the number of Forms 8805
    out = {"header": header, "schedule_b": answers}
    people = {w: {k: v[f"{w}_{k}"] for k in ("first", "last", "street", "city", "state", "zip", "phone") if v.get(f"{w}_{k}")}
              for w in (("pr", "di") if form == "1065" else ())}
    if any(people.values()):
        out["representative"] = {w: p for w, p in people.items() if p}
    payments = {k[2:]: v[k] for k in v if k.startswith("p_") and v[k]}
    if "form2220" in payments:
        payments["form2220"] = True
    if payments:
        out["payments"] = payments
    return out


def _part(form, suffix, v):
    """The business_return_2026 input parts that one cleaned screen gives."""
    if suffix == "info":
        return _info(form, v)
    if suffix == "k":
        out = {"schedule_k": {line: v["l" + line] for line in K_LINES[form]}
               | {line: v["x_" + line] for line, _ in K_CHECKS[form] if v["x_" + line]}}
        types = {"K." + k[2:]: t for k, t in v.items() if k.startswith("t_") and t}
        rows = {}
        for key, text in v.items():
            if key.startswith("a_") and text:
                _, line, column = key.split("_")
                rows.setdefault(line, {})[column] = text
        return out | ({"types": types} if types else {}) | ({"analysis": rows} if rows else {})
    if suffix == "l":
        return {"schedule_l": {p: {line: v[p[0] + line] for line in L_LINES[form]} for p in ("beginning", "ending")}}
    if suffix == "m":
        if form == "1065":
            m2 = {line: v["m2_" + line] for line in M2_1065}
        else:
            m2 = {c: {line: v.get(f"m2_{line}_{c}", "0") for line in M2_1120S} for c in "abcd"}
        return {"schedule_m1": {line: v["m1_" + line] for line in M1_LINES[form]}, "schedule_m2": m2}
    if suffix == "st":
        given = {k[2:]: _rows(form, k[2:], t) for k, t in v.items() if k.startswith("s_") and t}
        tables = {k[2:]: [[c.strip() for c in row.split("|")] for row in t.split(";") if row.strip()]
                  for k, t in v.items() if k.startswith("t_") and t}
        return ({"statements": given} if given else {}) | ({"tables": tables} if tables else {})
    owner = {"name": v["name"], "boxes": {b: _coded(form, b, v["b" + b]) for b in _boxes(form)}}
    capital = {k: v.get("cap_" + k, "") for k in ITEM_L}
    if any(capital.values()):
        owner["item_l"] = {k: text or "0" for k, text in capital.items()}
    return {"k1s": {f"{OWNER[form]} {suffix[1:]}": owner}}


def _alone(form, suffix, v):
    """One screen checked by itself. Ties to the other schedules are checked when the set prints."""
    from . import business_return_2026 as br
    from . import business_2026 as b
    given = _part(form, suffix, v)
    long = "form1065" if form == "1065" else "form1120s"
    lines = given
    if suffix == "info":
        lines = given | {"schedule_b": getattr(b, long + "_schedule_b")(given["schedule_b"], reviewed=True)["lines"]}
    elif suffix == "k":
        tie = {"line23" if form == "1065" else "line22": given["schedule_k"]["1"]}
        made = getattr(b, long + "_schedule_k")(given["schedule_k"], reviewed=True, **tie)
        lines = {"schedule_k": made["lines"], **({"analysis_line_1": made["analysis"]["line1"]} if form == "1065" else {})}
    elif suffix == "l":
        lines = getattr(b, long + "_schedule_l")(*given["schedule_l"].values(), reviewed=True)["lines"]
    elif suffix == "m":
        lines = {p: getattr(b, f"{long}_{p}")(given[p], reviewed=True)["lines"] for p in ("schedule_m1", "schedule_m2")}
    elif suffix.startswith("o"):
        (who, owner), = given["k1s"].items()
        boxes = br._k1_boxes(form, who, owner["boxes"])
        extra = {"item_l": owner.get("item_l")} if form == "1065" else {}
        lines = getattr(b, long + "_k1")(boxes, reviewed=True, **extra)["lines"]
    return {"tax_year": 2026, "form": form, "lines": lines, "note": "Ties to the other screens are checked when the set prints.",
            "can_file": False}


def suffixes():
    return ("info", "k", "l", "m", "st", *(f"o{n}" for n in range(1, OWNERS + 1)))


def package(form, saved):
    """The business_return_2026 input from the saved screens. ``saved(key)`` gives a screen's entries, or nothing."""
    from .screens_2026 import SCREENS, _clean
    from . import business_2026 as b
    page1 = _clean(SCREENS[form], saved(form) or {})
    q = {"page1": {line: page1["l" + line] for line in (b.F1065 if form == "1065" else b.F1120S)}}
    for suffix in suffixes():
        entries = {k: t for k, t in (saved(form + suffix) or {}).items() if t}
        screen = SCREENS[form + suffix]
        if not entries:
            if suffix in ("info", "k", "o1"):
                raise _bad(form, screen.title, f"Nothing is saved on the screen {screen.title}.", "Fill in and save that screen.")
            continue
        if suffix != "info" and entries.get("reviewed") != "X":
            raise _bad(form, screen.title, f"{screen.title} is not marked as reviewed.",
                       "Review that screen, mark it and save it.")
        for part, value in _part(form, suffix, _clean(screen, entries)).items():
            q.setdefault(part, {}).update(value)
    return q
