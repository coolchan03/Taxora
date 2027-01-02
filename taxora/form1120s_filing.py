"""Form 1120-S (2025) entries that only matter on the copy to mail, and what that copy can't hold.

The return input may carry ``filing``, which the calculation never sees:

    electing                item G, true or false (true also needs form_2553_filed: true)
    item_h                  list of final, name_change, address_change; [] when none applies
    irs_center              Schedule K-1 item C, the service center the paper return goes to
    credited_to_2026        line 28a; the rest of line 27 prints as the refund on line 28b
    shareholder_addresses   {shareholder id: {street, suite, city, state, zip}}
    gross_receipts_448c     an amount to report as box 17 code AC, or the words "not required"
    rental_form_4562        "not required", when Form 8825 line 14 has depreciation that needs no Form 4562
    section_199a            {reviewed, businesses: [{name, sstb, qbi, w2_wages, ubia}],
                             qualified_reit_dividends, qualified_ptp_income}

Section 199A shares (box 17 code V):
- 26 CFR 1.199A-6(b)(3): the corporation reports each shareholder's share of QBI, W-2 wages and UBIA
  for every trade or business, whether each is an SSTB, and qualified REIT dividends and PTP income.
- 26 CFR 1.199A-2(b)(4): W-2 wages follow the wage expense, which is shared per share, per day.
- 26 CFR 1.199A-2(a)(3)(iii): UBIA follows the shares held on the last day of the tax year.
The amounts, and which activities are trades or businesses, are reviewed inputs. Aggregated
businesses and items from a lower-tier entity are not built.

UNVERIFIED: when box 17 code AC must be reported. The corporation's 2025 instructions for that code
could not be read (KNOWN_ISSUES.md), so the preparer must answer; nothing is assumed.
"""
import re
from decimal import Decimal
from textwrap import wrap

from .diagnostics import refuse
from .scorp_allocation import _allocate, _weights

KEYS = ("electing", "form_2553_filed", "item_h", "irs_center", "credited_to_2026", "shareholder_addresses",
        "gross_receipts_448c", "section_199a", "rental_form_4562")
ITEM_H = {"final": "cb4", "name_change": "cb5", "address_change": "cb6"}
ADDRESS = ("street", "suite", "city", "state", "zip")
BUSINESS = ("name", "sstb", "qbi", "w2_wages", "ubia")
POOLED = ("qualified_reit_dividends", "qualified_ptp_income")
NOT_REQUIRED = "not required"
M1_ITEMIZED = ("2", "5", "6")
F3 = {"qsst": "QSST", "esbt": "ESBT", "section_678_trust": "Section 678 trust"}
# Schedule K lines this set can report in full. Any other nonzero line calls for a form or a
# shareholder statement that is not printed here.
K_LINES = {"1", "3a", "3c", "4", "5a", "5b", "6", "8b", "12a", "12c", "15a", "16a", "16b", "16c", "16d", "16e",
           "17a", "17b", "18"}
B_ATTACHMENTS = {"3": "Schedule B-1", "6": "Form 8918", "7": "Form 8281", "9": "the section 163(j) election details",
                 "10": "Form 8990", "13": "the QSub election details", "15": "Form 8996"}
M3_ASSETS = Decimal("10000000")


def _no(message, fix="Correct the entry named in the message under filing."):
    return refuse("Form 1120-S", "filing copy", message, fix)


def _money(value, label, signed=False):
    text = str(value).replace(",", "") if type(value) in (str, int) else ""
    if not re.fullmatch((r"-?" if signed else "") + r"\d{1,13}(\.\d{1,2})?", text):
        raise _no(f"{label} must be a dollar amount with no more than two decimals.")
    return Decimal(text)


RELEASED_199A = {"trade", "sstb", "qbi", "w2_wages", "ubia"}


def from_released(q):
    """A return file from versions 1.0.15 to 1.0.22, with its mailing details moved into ``filing``.

    Those versions kept the service center under ``mailing`` and the other two parts beside it. They did not ask for item
    G, item H, line 28a or box 17 code AC, so those stay missing and approval asks for them.
    """
    mailing = q.get("mailing")
    center = type(mailing) is dict and "irs_center" in mailing
    if not (center or "shareholder_addresses" in q or "section_199a" in q):
        return q
    out = {key: value for key, value in q.items() if key not in ("shareholder_addresses", "section_199a")}
    filing = {}
    if center:
        out["mailing"] = {key: value for key, value in mailing.items() if key != "irs_center"}
        filing["irs_center"] = mailing["irs_center"]
    if "shareholder_addresses" in q:
        filing["shareholder_addresses"] = q["shareholder_addresses"]
    if "section_199a" in q:
        given = q["section_199a"]
        none = given == {"none": True}
        if not none and (type(given) is not dict or set(given) != RELEASED_199A):
            raise _no("section_199a needs exactly " + ", ".join(sorted(RELEASED_199A)) + ".")
        businesses = [] if none else [{"name" if key == "trade" else key: value for key, value in given.items()}]
        filing["section_199a"] = {"reviewed": True, "businesses": businesses, **dict.fromkeys(POOLED, "0")}
    given = q.get("filing") or {}
    if type(given) is not dict:
        raise _no("filing must be an object.")
    out["filing"] = {**filing, **given}
    return out


def _filing(q):
    filing = q.get("filing") or {}
    if type(filing) is not dict:
        raise _no("filing must be an object.")
    unknown = sorted(set(filing) - set(KEYS))
    if unknown:
        raise _no("filing has unknown entries: " + ", ".join(unknown) + ".", "Use only " + ", ".join(KEYS) + ".")
    for key in ("electing", "form_2553_filed"):
        if key in filing and type(filing[key]) is not bool:
            raise _no(f"filing {key} must be true or false.")
    boxes = filing.get("item_h", [])
    if type(boxes) is not list or any(type(b) is not str or b not in ITEM_H for b in boxes):
        raise _no("filing item_h takes only " + ", ".join(ITEM_H) + "; amended returns and returns ending the "
                  "S election are not built.")
    center = filing.get("irs_center", "")
    if (type(center) is not str or len(center) > 60 or any(ord(c) < 32 or ord(c) > 255 for c in center)
            or re.search(r"e-?fil", center, re.I)):
        raise _no("filing irs_center must be one line naming the service center; this copy is mailed, not e-filed.")
    return filing


def _shares(q):
    """(owner ids, year weights, shares held on the last day as weights)."""
    from fractions import Fraction

    owners, weights, _, last, _ = _weights(q["allocation"]["workpaper"], 2025)
    total = sum(last.values())
    return owners, weights, {o: Fraction(last.get(o, 0), total) for o in owners}


def _split(amount, weights):
    return {o: Decimal(n) / 100 for o, n in _allocate(int(amount * 100), weights).items()}


def section_199a(q):
    """{shareholder id: that shareholder's Section 199A amounts}, or {} when none are entered."""
    given = _filing(q).get("section_199a")
    if given is None:
        return {}
    if type(given) is not dict or set(given) != {"reviewed", "businesses", *POOLED}:
        raise _no("filing section_199a needs exactly reviewed, businesses, " + " and ".join(POOLED) + ".")
    if given["reviewed"] is not True or type(given["businesses"]) is not list:
        raise _no("filing section_199a must be reviewed and list every trade or business; an item left off is "
                  "presumed to be zero for the shareholder.")
    owners, weights, last = _shares(q)
    out = {o: {"businesses": []} for o in owners}
    for row in given["businesses"]:
        if type(row) is not dict or set(row) != set(BUSINESS):
            raise _no("Each section_199a business needs exactly " + ", ".join(BUSINESS) + ".")
        name = row["name"]
        if (type(name) is not str or not name.strip() or len(name) > 60
                or any(ord(c) < 32 or ord(c) > 255 for c in name)):
            raise _no("Each section_199a business needs a one-line name of 60 characters or fewer.")
        if type(row["sstb"]) is not bool:
            raise _no(f"section_199a sstb for {name} must be true or false.")
        qbi = _split(_money(row["qbi"], "section_199a qbi", signed=True), weights)
        wages = _split(_money(row["w2_wages"], "section_199a w2_wages"), weights)
        ubia = _split(_money(row["ubia"], "section_199a ubia"), last)
        for o in owners:
            out[o]["businesses"].append({"name": name.strip(), "sstb": row["sstb"], "qbi": f"{qbi[o]:.2f}",
                                         "w2_wages": f"{wages[o]:.2f}", "ubia": f"{ubia[o]:.2f}"})
    for key in POOLED:
        split = _split(_money(given[key], f"section_199a {key}", signed=key == "qualified_ptp_income"), weights)
        for o in owners:
            out[o][key] = f"{split[o]:.2f}"
    return out


def _address(row):
    street = " ".join(str(row.get(k) or "").strip() for k in ("street", "suite")).strip()
    town = f"{str(row.get('city') or '').strip()}, {str(row.get('state') or '').strip()} {str(row.get('zip') or '').strip()}"
    return [street, town]


def _addresses(filing, owners):
    from .corporate_filing import mail_problems

    given = filing.get("shareholder_addresses") or {}
    if type(given) is not dict or set(given) - set(owners) or any(type(row) is not dict for row in given.values()):
        raise _no("filing shareholder_addresses must be one address for each shareholder in the allocation.")
    for owner, row in given.items():
        unknown = sorted(set(row) - set(ADDRESS))
        problems = mail_problems(None, row) + [f"{key} is not an address entry" for key in unknown]
        if problems:
            raise _no(f"Shareholder {owner}'s address: " + "; ".join(problems) + ".")
    return given


def complete(values, q, result):
    """Fill the print-only boxes of the 2025 set in place: page 1 and every Schedule K-1."""
    from .form1120s_pdf import _put

    filing, page = _filing(q), values["1120s"]
    inputs = q.get("page1") or {}
    for name, line in (("gross_receipts", "w17"), ("returns_allowances", "w18"), ("estimated_payments", "24a"),
                       ("tax_deposited_7004", "24b"), ("fuel_credit", "24c"), ("elective_payment_3800", "24d")):
        _put(page, 1, line, inputs.get(name))
    if "electing" in filing:
        page[(1, "cb2" if filing["electing"] else "cb3")] = "X"
    for name in filing.get("item_h", []):
        page[(1, ITEM_H[name])] = "X"
    over = result["page1"]["27"]
    if "credited_to_2026" in filing:
        credit = _money(filing["credited_to_2026"], "filing credited_to_2026")
        if credit > over:
            raise _no(f"filing credited_to_2026 is more than the overpayment on line 27 ({over}).")
        if over:
            _put(page, 1, "w19", credit)
            _put(page, 1, "28b", over - credit)
    owners = sorted(result["k1s"])
    addresses, qbi = _addresses(filing, owners), section_199a(q)
    receipts = filing.get("gross_receipts_448c", NOT_REQUIRED)
    shared = {}
    if receipts != NOT_REQUIRED:
        shared = _split(_money(receipts, "filing gross_receipts_448c"), _shares(q)[1])
    mailing, name = q.get("mailing") or {}, (q.get("header") or {}).get("name", "")
    for owner, k1 in zip(owners, values["1120ssk"]):
        part = result["k1_parts"].get(owner) or {}
        if mailing.get("street"):
            k1[(1, "B")] = "\n".join([name, *_address(mailing)])
        if filing.get("irs_center", "").strip():
            k1[(1, "C")] = filing["irs_center"].strip()
        if addresses.get(owner):
            k1[(1, "F1")] = "\n".join([k1[(1, "F1")], *_address(addresses[owner])])
        kind = part.get("F3")
        if kind:
            k1[(1, "F3")] = F3.get(kind, kind.replace("_", " ").capitalize())
        for key in ("name", "tin"):
            if (part.get("F2") or {}).get(key):
                k1[(1, f"F2.{key}")] = part["F2"][key]
        if "final" in filing.get("item_h", []) or Decimal(str((part.get("H") or {}).get("ending", 1))) == 0:
            k1[(1, "final")] = "X"
        # The K-1's footnote marks an attached statement with *.
        extra = [("V*", "STMT")] if owner in qbi else []
        extra += [("AC", shared[owner])] if owner in shared else []
        used = sum((1, f"17.{n}.code") in k1 for n in range(1, 11))
        if used + len(extra) > 10:
            raise _no("Schedule K-1 box 17 has more than 10 codes.", "Report the extra codes by hand.")
        for slot, (code, amount) in enumerate(extra, used + 1):
            k1[(1, f"17.{slot}.code")] = code
            _put(k1, 1, f"17.{slot}.amount", amount)
    return values


def statement_items(q, result):
    """[(title, body lines)]: Schedule M-2 detail, then one set of pages for each shareholder."""
    from .form1065_pdf import STATEMENT_WIDTH, _statement_lines

    items = []
    for key, rows in sorted(((result.get("schedule_m2") or {}).get("statements") or {}).items()):
        if rows:
            items.append((f"Schedule M-2, line {key[1:]}, column ({key[0]})", _statement_lines(rows)))
    notice = result.get("k2k3") and not result["k2k3"]["file_k2_k3"]
    qbi = section_199a(q)
    for owner in sorted(result["k1s"]):
        holder = q["shareholders"][owner]
        who = f"{holder['name']} ({holder['tin']})"
        if owner in qbi:
            body = wrap(f"Shareholder: {who}", STATEMENT_WIDTH)
            for row in qbi[owner]["businesses"]:
                body += ["", *wrap(f"Trade or business: {row['name']}", STATEMENT_WIDTH),
                         f"Specified service trade or business: {'Yes' if row['sstb'] else 'No'}"]
                body += _statement_lines([(label, f"{Decimal(row[key]):,.2f}") for label, key in
                                          (("Qualified business income (loss)", "qbi"), ("W-2 wages", "w2_wages"),
                                           ("Unadjusted basis of qualified property (UBIA)", "ubia"))])
            body += ["", *_statement_lines([
                ("Qualified REIT dividends", f"{Decimal(qbi[owner][POOLED[0]]):,.2f}"),
                ("Qualified PTP income (loss)", f"{Decimal(qbi[owner][POOLED[1]]):,.2f}")])]
            items.append(("Schedule K-1, box 17, code V - Section 199A information", body))
        if notice:
            items.append(("Schedule K-1 - notice about Schedule K-3", [
                *wrap(f"Shareholder: {who}", STATEMENT_WIDTH), "",
                *wrap("You won't receive a Schedule K-3 (Form 1120-S) from the corporation unless you request it.",
                      STATEMENT_WIDTH)]))
    return items


def missing(q, result):
    """Filing entries that must be given before a copy can be mailed."""
    filing = _filing(q)
    if not filing:
        return ["filing"]
    out = [key for key in ("electing", "item_h", "gross_receipts_448c", "section_199a") if key not in filing]
    if not filing.get("irs_center", "").strip():
        out.append("irs_center")
    if result["page1"]["27"] and "credited_to_2026" not in filing:
        out.append("credited_to_2026")
    addresses = filing.get("shareholder_addresses") or {}
    for owner in sorted(result["k1s"]):
        row = addresses.get(owner) or {}
        out += [f"address of shareholder {owner}: {key}" for key in ("street", "city", "state", "zip")
                if not str(row.get(key) or "").strip()]
    return out


def problems(q, result, lines):
    """Everything on this return that the printed set would leave incomplete."""
    filing, page, out = _filing(q), result["page1"], []
    if filing.get("electing") and filing.get("form_2553_filed") is not True:
        out.append("item G is Yes, so Form 2553 must already be filed (form_2553_filed); it is not printed here")
    if not (filing.get("section_199a") or {}).get("businesses"):
        out.append("section_199a lists no trade or business")
    for line, what in (("23a", "its computation"), ("23b", "Schedule D"), ("23c", "its computation"),
                       ("25", "Form 2220")):
        if page[line]:
            out.append(f"page 1 line {line} needs {what}")
    if Decimal(str(q["page1"].get("elective_payment_3800") or 0)):
        out.append("page 1 line 24d needs Form 3800")
    if result.get("form4797_part3") or "form4797_inputs" in q["page1"]:
        out.append("the Form 4797 entries are not printed in this set")
    rentals = result.get("form8825")
    if rentals:
        if any(Decimal(p["lines"]["14"]) for p in rentals["properties"]) \
                and filing.get("rental_form_4562") != NOT_REQUIRED:
            out.append('rental depreciation: a rental Form 4562 is not printed here, so rental_form_4562 must be '
                       '"not required"')
        if Decimal(rentals["summary"]["21"]):
            out.append("Form 8825 line 21 needs a Form 4797 that is not printed here")
        if rentals["activity_statement"]:
            out.append("more than one rental activity needs a statement with each Schedule K-1")
        if any("section 280A" in note for note in rentals["review"]):
            out.append("a rental property has personal use over the section 280A limit")
    out += [f"Schedule K line {line} needs a form or statement that is not printed here"
            for line, value in result["schedule_k"].items() if value and line not in K_LINES
            and not (line == "2" and rentals)
            and {"7": "schedule_d", "8a": "schedule_d", "9": "form_4797", "11": "form_4562"}.get(line) not in (result.get("sources") or {})]
    answers = result.get("schedule_b") or {}
    out += [f"Schedule B question {n} is Yes, which needs {what}" for n, what in B_ATTACHMENTS.items()
            if answers.get(n) is True]
    if Decimal(str((result.get("header_items") or {}).get("F") or 0)) >= M3_ASSETS:
        out.append("total assets of $10 million or more need Schedule M-3")
    m1 = result.get("schedule_m1") or {}
    for line in M1_ITEMIZED:
        rows = lines.get(f"p5:M1.{line}") or []
        if Decimal(str(m1.get(line) or 0)) != sum((Decimal(str(r["amount"]).replace(",", "")) for r in rows), Decimal(0)):
            out.append(f"Schedule M-1 line {line} needs an itemized statement (p5:M1.{line}) that adds up to it")
    return out
