"""New Jersey 2025 partnership returns: Form NJ-1065 with Schedules A, B, L, O, NJ-NR-A and NJK-1, and Form NJ-CBT-1065 with Schedule T.

Sources (pinned in data/nj-2025-sources-sha256.json): 1065part-2025.pdf, 1065i-2025.pdf, cbt1065-2025.pdf, cbt1065i-2025.pdf, schedl-2025.pdf.
  12 = 1 to 11; 14 = 12 + 13d; 16 = 14 - 15g; 19a = 16 - 17 - 18; 19b = 19a x the NJ-NR-A factor (6 places); 22 = 19a (19b) + 20 + 21;
  23c = 23a - 23b, column B x the factor; 24 = Schedule L line 12. Partners Directory: H = D + F, never a loss; I = 6.37% of H for nonresident
  individuals, estates and trusts (NR, NT, NE); J = 9% of H for nonresident partnerships, corporations and others (NP, FC, NO).
  Filing fee: $150 for each owner (owners without physical nexus x the factor), at most $250,000, with more than two owners; the installment is
  half of it, none on a final return. NJK-1: 4 = 1 + 2 - 3. Schedule B: 20% of the wages, at most $1,000 each.
Readings: each partner's share is a percentage of line 22, of line 24 and of the workshop credit; the largest share takes the rounding.
Refused: unreviewed input, unknown partner codes, percentages that do not add to 100, more rows than the form has, credit applied twice,
  the credit given to partners when one of them is not an individual, estate or trust, line 13 above the overpayment.
Entered, not computed: GIT-DEP adjustments, CBT-160-P interest, penalty. Not built: a substitute allocation method, amended partner tax floors, PTE-100.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import Sheet, ZERO, count, form_lines, nonneg, signed, split, whole
from taxora.entry_state_tables import grid, rows, values
from taxora.release_scope import require_state_package

_ITEMS = "1 Ordinary business income; 2 Rental real estate; 3 Other rentals; 4 Guaranteed payments; 5 Interest; 6 Dividends; 7 Royalties;" \
         " 8 Gain on property; 9 Section 1231 gain; 10 Other income; 11 Tax-exempt interest"
_LOSSES = "1 2 3 8 9 10"
_POSITIVE = "4 5 6 7 11"
_ROWS = tuple(tuple(q.strip().split(" ", 1)) for q in _ITEMS.split(";"))
_PERSONS = ("RI", "NR", "PI", "RT", "NT", "RE", "NE")
_NONCORPORATE, _CORPORATE = ("NR", "NT", "NE"), ("NP", "FC", "NO")
PARTNER_CODES = _PERSONS + ("RP", "NP", "NPM", "RC", "FC", "FCM", "EFC", "RO", "NO", "NOE", "NOM", "NUC")
ENTRY_CHOICES = {
    "partnership_type": ("operating", "hedge fund", "investment club", "qualified investment or listed"),
    "credit_applied_to": ("none", "partners", "filing fee", "nonresident partners tax", "PTE-100")}
ENTRY_TABLES = {
    "income": form_lines(_ITEMS), "nonunitary_income": form_lines(_ITEMS),
    "additions": form_lines("13a Taxes based on income; 13b Nonunitary NJK-1 above K-1; 13c Other additions"),
    "subtractions": form_lines("15b Federal obligation interest; 15c New Jersey obligation interest; 15d Section 179 expense;"
                               " 15e Nonunitary NJK-1 below K-1; 15f Other subtractions"),
    "nonoperational": form_lines(_ITEMS + "; 13a Taxes based on income; 13b Other additions; 14a Federal obligation interest;"
                                 " 14b New Jersey obligation interest; 14c Section 179 expense; 14d Other subtractions; 16 New Jersey's taxable portion"),
    "nonunitary_partnerships": rows(("income", "D Share of income or loss"), ("new_jersey", "E New Jersey share"), limit=3),
    "liquidation": grid((("8", "Gain on property"), ("9", "Section 1231 gain"), ("10", "Other income")), ("b", "From liquidation"), ("c", "Adjustment")),
    "receipts": form_lines("1 Goods shipped to New Jersey; 2 Services received in New Jersey; 3 New Jersey rentals; 4 New Jersey royalties;"
                           " 5 Other New Jersey receipts; 7 Receipts everywhere"),
    "partners": rows(("code", "Partner code (RI, NR, FC...)", "text"), ("percent", "Share of income, percent"), ("guaranteed", "Guaranteed payments"),
                     ("pension", "Of these, pension"), ("retirement", "401(k) contribution"), ("no_tax", "No tax: PTE paid", "yes")),
    "tiered": rows(("tax", "I Nonresident tax paid for you"), ("credit", "J Alternative income tax credit"), limit=5),
    "workshop_wages": values("Wages of one qualified employee", limit=5),
    "fee_partners": form_lines("1a Resident partners; 1b Nonresident partners with nexus; 1c Nonresident partners without nexus"),
    "fee_payments": form_lines("4 Installment paid with the 2024 return; 5 PART-200-T payment"),
    "payments": form_lines("5 Underpayment interest (CBT-160-P); 7 Alternative income tax credit; 9 Estimated payments and 2024 credit; 10 CBT-206 payment;"
                           " 13 Credit to 2026"),
    "tiered_payments": rows(("tax", "Share of New Jersey tax"), ("credit", "Alternative income tax"), limit=6)}
ENTRY_CAPTIONS = {
    "nonunitary_income": "Schedule A Part I column B", "nonoperational": "Schedule O column B", "nonunitary_partnerships": "Schedule A Part III",
    "liquidation": "Schedule L complete liquidation", "receipts": "Schedule NJ-NR-A (empty: all in New Jersey)", "tiered": "Schedule A Part II",
    "workshop_wages": "Schedule B", "fee_partners": "Filing fee: number of partners", "tiered_payments": "Schedule T",
    "all_income": "Line 1: NJ-1065 line 12", "noncorporate_tax": "Line 2: NJ-1065 line 25", "corporate_tax": "Line 3: NJ-1065 line 26"}


def business_allocation(receipts, prefix="New Jersey"):
    """Schedule NJ-NR-A: 6 = 1 to 5, 8 = 6 / 7 to six places."""
    require_state_package("NJ")
    r = Sheet(prefix + " Schedule NJ-NR-A", "r").typed(receipts, "1 2 3 4 5 7", label="line")
    r.total("6", "1:5")
    if not r("7") or r["r6"] > r["r7"]:
        raise ValueError(f"{prefix} Schedule NJ-NR-A line 7 must be the receipts everywhere, at least line 6.")
    r["r8"] = (r["r6"] / r["r7"]).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)
    return dict(r)


def compute_nj1065(*, partnership_type="operating", final_return=False, income=None, nonunitary_income=None, additions=None, subtractions=None,
                   nonoperational=None, nonunitary_partnerships=(), liquidation=None, receipts=None, partners=(), tiered=(), credit_applied_to="none",
                   workshop_wages=(), fee_partners=None, fee_payments=None, reviewed=False):
    require_state_package("NJ")
    p = "New Jersey NJ-1065"
    if not reviewed:
        raise ValueError(f"{p} input must be reviewed.")
    for name, value in (("partnership_type", partnership_type), ("credit_applied_to", credit_applied_to)):
        if value not in ENTRY_CHOICES[name]:
            raise ValueError(f"{p}: {name.replace('_', ' ')} must be one of " + ", ".join(ENTRY_CHOICES[name]) + ".")
    n = [str(i) for i in range(1, 12)]
    reported = Sheet(p, "").typed(income, _POSITIVE, _LOSSES, label="line")
    allocation = business_allocation(receipts, p) if receipts else {}
    factor = allocation.get("r8", Decimal(1))
    s, a, o, sl = Sheet(p), Sheet(p, "a"), Sheet(p, "o"), Sheet(p + " Schedule L", "l")
    # Schedule L, then lines 1 to 11
    if liquidation:
        sl.columns(liquidation, {"8": "bc", "9": "bc", "10": "bc"}, ("8", "9", "10"))
        for q in n:
            sl[f"l{q}a"] = reported(q)
        for q in ("8", "9", "10"):
            sl[f"l{q}d"] = sl(q + "b") + sl(q + "c")
            sl[f"l{q}e"] = whole(sl[f"l{q}d"] * factor)
        for q in n:
            sl[f"l{q}f"] = sl[f"l{q}a"] - sl(q + "b")
        s["24"], s["24b"] = sl.total("12d", "8d 9d 10d"), sl.total("12e", "8e 9e 10e")
    for q in n:
        s[q] = sl.get(f"l{q}f", reported(q))
    s.total("12", "1:11")
    s.typed(additions, "13a 13b 13c", label="line")
    s.total("13d", "13a 13b 13c")
    s.total("14", "12 13d")
    s["15a"] = s["4"]
    s.typed(subtractions, "15b 15c 15d 15e 15f", label="line")
    s.total("15g", "15a 15b 15c 15d 15e 15f")
    s.total("16", "14 -15g")
    # Schedule A Parts I and III, Schedule O
    apart = [r for r in nonunitary_partnerships if any(r.values())]
    if len(apart) > 3:
        raise ValueError(f"{p} Schedule A Part III has room for three partnerships.")
    if nonunitary_income or apart or tiered:
        part = Sheet(p + " Schedule A", "").typed(nonunitary_income, _POSITIVE, _LOSSES, label="line")
        for q in n:
            a[f"a{q}a"], a[f"a{q}b"], a[f"a{q}c"] = s[q], part(q), s[q] - part(q)
        for k in "abc":
            a.total("12" + k, " ".join(q + k for q in n))
    for i, r in enumerate(apart, 1):
        a[f"u{i}d"], a[f"u{i}e"] = signed(r.get("income") or "0"), signed(r.get("new_jersey") or "0")
    if apart:
        s["18"] = s["21"] = a["u2"] = sum((a[f"u{i}d"] for i in range(1, len(apart) + 1)), ZERO)
        s["21b"] = a["u3"] = sum((a[f"u{i}e"] for i in range(1, len(apart) + 1)), ZERO)
    if nonoperational:
        more = ("13a", "13b", "14a", "14b", "14c", "14d")
        part = Sheet(p + " Schedule O", "").typed(nonoperational, _POSITIVE + " " + " ".join(more), _LOSSES + " 16", label="line")
        for q in n:
            o[f"o{q}a"], o[f"o{q}b"] = a.get(f"a{q}c", s[q]), part(q)
        for q, line in zip(more, ("13a", "13c", "15b", "15c", "15d", "15f")):
            o[f"o{q}a"], o[f"o{q}b"] = s(line), part(q)
        for q in (*n, *more):
            o[f"o{q}c"], o[f"t{q}"] = o[f"o{q}a"] - o[f"o{q}b"], o[f"o{q}b"]
        for k in "abc":
            o.total("12" + k, " ".join(q + k for q in n))
        s["20b"], o["t12"] = part("16"), o["o12b"]
        for k, line in zip("abc", ("15", "16", "17")):
            o.total(line, f"12{k} 13a{k} 13b{k} -14a{k} -14b{k} -14c{k} -14d{k}")
        s["17"] = s["20"] = o["t15"] = o["o16"]
        o["t16"] = s["20b"]
    s.total("19a", "16 -17 -18")
    s["19b"], s["19factor"] = whole(s["19a"] * factor), factor
    s.total("22", "19a 20 21")
    s.total("22b", "19b 20b 21b")
    # partners
    people = [r for r in partners if r.get("code") or r.get("percent")]
    codes = [str(r.get("code") or "").strip().upper() for r in people]
    if any(c not in PARTNER_CODES and c.removesuffix("G") not in PARTNER_CODES for c in codes):
        raise ValueError(f"{p}: use the partner codes of the instructions, " + ", ".join(PARTNER_CODES) + " (add G for a general partner).")
    codes = [c if c in PARTNER_CODES else c.removesuffix("G") for c in codes]
    shares = [nonneg(p, "partner's percentage", r.get("percent") or "0") for r in people]
    if people and sum(shares) != 100:
        raise ValueError(f"{p}: the partners' percentages must add to 100.")
    amounts = lambda total: [x for _, x in split(total, shares, lambda v: v)]
    each = [{name: nonneg(p, "partner's " + name, r.get(name) or "0") for name in ("guaranteed", "pension", "retirement")} for r in people]
    s["23a"], s["23b"] = s["15a"], sum((e["pension"] for e in each), ZERO)
    if people and sum((e["guaranteed"] for e in each), ZERO) != s["23a"]:
        raise ValueError(f"{p}: the partners' guaranteed payments must add to line 23a.")
    if any(e["pension"] > e["guaranteed"] for e in each):
        raise ValueError(f"{p}: a pension cannot be more than the partner's guaranteed payments.")
    s.total("23c", "23a -23b")
    s["23cb"] = whole(s["23c"] * factor)
    # Schedule A Part II and Schedule B
    lower = [r for r in tiered if any(r.values())]
    if len(lower) > 5 or len(workshop_wages) > 5:
        raise ValueError(f"{p} has room for five partnerships in Schedule A Part II and five employees in Schedule B.")
    for i, r in enumerate(lower, 1):
        a[f"q{i}i"], a[f"q{i}j"] = (nonneg(p, "Schedule A Part II " + k, r.get(k) or "0") for k in ("tax", "credit"))
    if lower:
        a["qi"], a["qj"] = (sum((a[f"q{i}{k}"] for i in range(1, len(lower) + 1)), ZERO) for k in "ij")
    credit = a.get("qj", ZERO)
    if credit and credit_applied_to == "none":
        raise ValueError(f"{p} Schedule A Part II line 3: choose where the credit is applied.")
    if credit_applied_to == "partners" and any(c not in _PERSONS for c in codes):
        raise ValueError(f"{p}: the credit goes to the partners only when all are individuals, estates or trusts.")
    b = Sheet(p + " Schedule B", "w")
    for i, w in enumerate(workshop_wages, 3):
        b[f"w{i}c"] = nonneg(p, "Schedule B wages", w)
        b[f"w{i}d"] = min(whole(b[f"w{i}c"] / 5), Decimal(1000))
    if b:
        b["w8"] = sum((b[f"w{i}d"] for i in range(3, 3 + len(workshop_wages))), ZERO)
    # Partners Directory and Schedules NJK-1
    d, k1 = Sheet(p, "d"), {}
    given = zip(*(amounts(t) for t in (s["22"], s["22b"], s("24"), s("24b"), b.get("w8", ZERO), credit if credit_applied_to == "partners" else ZERO)))
    totals = {"i": ZERO, "j": ZERO, "k": ZERO}
    for i, (r, code, e, (one, one_b, gain, gain_b, workshop, passed)) in enumerate(zip(people, codes, each, given), 1):
        k = Sheet(p + " Schedule NJK-1", "")
        k["1a"], k["1b"], k["2a"], k["3a"], k["5a"], k["6a"], k["6b"] = one, one_b, e["guaranteed"] - e["pension"], e["retirement"], e["pension"], gain, gain_b
        k["2b"], k["3b"] = whole(k["2a"] * factor), whole(k["3a"] * factor)
        for col in "ab":
            k.total("4" + col, f"1{col} 2{col} -3{col}")
        k["percent"] = shares[i - 1]
        taxed = max(k["4b"] + gain_b, ZERO)
        if partnership_type == "qualified investment or listed" or (partnership_type != "operating" and code in _NONCORPORATE):
            taxed = ZERO
        rate = Decimal("0.0637") if code in _NONCORPORATE else Decimal("0.09") if code in _CORPORATE else None
        tax = whole(taxed * rate) if rate and r.get("no_tax") not in (True, "yes") else ZERO
        k["p1"], k["p3"], k["p4"] = tax, workshop, passed
        for col, v in (("i", tax if code in _NONCORPORATE else ZERO), ("j", tax if code in _CORPORATE else ZERO), ("k", passed)):
            totals[col] += v
            if i <= 3:
                d[f"d{i}{col}"] = v
        if i <= 3:
            d.update({f"d{i}c": k["4a"], f"d{i}d": k["4b"], f"d{i}e": gain, f"d{i}f": gain_b, f"d{i}g": e["pension"], f"d{i}h": taxed if rate else ZERO,
                      f"d{i}percent": shares[i - 1]})
        k1["schedule_k1" + ("" if i == 1 else f"_{i}")] = dict(k)
    for col, v in totals.items():
        d["d1a" + col + "t"] = first = sum((d.get(f"d{i}{col}", ZERO) for i in (1, 2, 3)), ZERO)
        d["d1b" + col + "t"], d["d1c" + col + "t"] = v - first, v
    d["pages"] = Decimal(max(0, -(-(len(people) - 3) // 4)))
    s["25"], s["26"] = totals["i"], totals["j"]
    # filing fee
    f = Sheet(p + " filing fee", "f")
    owners = {str(k): count(p, "number of partners", v, 99999) for k, v in (fee_partners or dict()).items() if v not in (None, "")}
    if set(owners) - {"1a", "1b", "1c"}:
        raise ValueError(f"{p} filing fee takes lines 1a, 1b and 1c.")
    if people and sum(owners.values()) != len(people):
        raise ValueError(f"{p}: the filing fee lines must count every partner once.")
    if sum(owners.values()) > 2 and partnership_type != "investment club" and (s["22b"] or s["23cb"] or s("24b")):
        for line in ("1a", "1b", "1c"):
            f["n" + line] = Decimal(owners.get(line, 0))
        f["f1a"], f["f1b"], f["f1c"], f["factor"] = 150 * f["n1a"], 150 * f["n1b"], whole(150 * f["n1c"] * factor), factor
        f["f1d"] = min(f["f1a"] + f["f1b"] + f["f1c"], Decimal(250000))
        f["f2"] = ZERO if final_return in (True, "yes") else whole(f["f1d"] / 2)
    f["f3"] = credit if credit_applied_to == "filing fee" else ZERO
    f.typed(fee_payments, "4 5", label="line")
    due = f("1d") + f("2") - f["f3"] - f("4") - f("5")
    f["f6"], f["f7"] = max(due, ZERO), max(-due, ZERO)
    return {**s, **a, **o, **b, **d, **f, **allocation, **k1, **({"schedule_l": dict(sl)} if sl else {})}


def compute_njcbt1065(*, all_income="0", noncorporate_tax="0", corporate_tax="0", tiered_payments=(), payments=None, reviewed=False):
    """Nonresident partners tax. Line 7 is typed only when Schedule A line 3 of the NJ-1065 applies the credit to this return."""
    require_state_package("NJ")
    p = "New Jersey NJ-CBT-1065"
    if not reviewed:
        raise ValueError(f"{p} input must be reviewed.")
    s = Sheet(p)
    s["1"], s["2"], s["3"] = signed(all_income), nonneg(p, "line 2", noncorporate_tax), nonneg(p, "line 3", corporate_tax)
    s.total("4", "2 3")
    s.typed(payments, "5 7 9 10 13", label="line")
    lower = [r for r in tiered_payments if any(r.values())]
    if len(lower) > 6:
        raise ValueError(f"{p} Schedule T has room for six partnerships.")
    for i, r in enumerate(lower, 1):
        s[f"t{i}c"], s[f"t{i}d"] = (nonneg(p, "Schedule T " + k, r.get(k) or "0") for k in ("tax", "credit"))
    if lower:
        s["8"] = s["tc"] = sum((s[f"t{i}c"] for i in range(1, len(lower) + 1)), ZERO)
        s["td"] = sum((s[f"t{i}d"] for i in range(1, len(lower) + 1)), ZERO)
    if s("7") > s("td"):
        raise ValueError(f"{p} line 7 cannot be more than the Schedule T credit.")
    s.total("6", "4 5")
    s.total("11", "6 -7 -8 -9 -10", least=0)
    s.total("12", "7 8 9 10 -6", least=0)
    if s("13") > s["12"]:
        raise ValueError(f"{p} line 13 cannot be more than the overpayment.")
    s.total("14", "12 -13")
    return dict(s)
