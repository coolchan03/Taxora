"""New Jersey 2025 partnership returns: NJ-1065, Schedule NJK-1 and NJ-CBT-1065.

Official pinned sources (references/state-local/US-NJ/2025, SHA-256 in data/nj-2025-sources-sha256.json):
  nj1065-2025.pdf (2025 NJ-1065, pages 1-15), nj1065i-2025.pdf (2025 NJ-1065 instructions),
  njk1-2025.pdf (2025 Schedule NJK-1), cbt1065-2025.pdf (2025 NJ-CBT-1065), cbt1065i-2025.pdf (instructions),
  schedule-a-2025.pdf (2025 Schedule A, Tiered Partnerships).

NJ-1065 (pinned instructions pages 7-12):
  1-11 = federal Schedule K amounts; 12 = 1 to 11; 13d = 13a + 13b + 13c; 14 = 12 + 13d;
  15a = line 4 guaranteed payments; 15g = 15a to 15f; 16 = 14 - 15g;
  17 = Schedule O Part I line 16; 18 = Schedule A Part III line 2; 19a = 16 - 17 - 18;
  19b = 19a x allocation factor (NJ-NR-A line 8 = line 6 / line 7 to six decimals; 1.000000 when all receipts are in New Jersey);
  20A = 17, 20B = Schedule O Part II line 16; 21A = 18, 21B = Schedule A Part III line 3;
  22A = 19a + 20A + 21A; 22B = 19b + 20B + 21B;
  23a = line 4; 23b = guaranteed payments to retired partners (pension); 23cA = 23a - 23b; 23cB = 23cA x factor;
  24A/24B = partner complete-liquidation gains; 25/26 = Partners Directory columns I/J totals.
  Partners Directory: H = D + F for nonresident (codes NR, NT, NE, NP, FC, NO) when positive; I = H x 6.37% for
  noncorporate codes NR/NT/NE; J = H x 9% for corporate codes NP/FC/NO. No column H entry for a qualified investment
  partnership or a partnership listed on a national exchange; none for noncorporate partners of a hedge fund or an exempt
  investment club. Partner code PI (part-year resident) is refused because residency is measured at year end.
  Filing fee (instructions pages 12-13): $150 per owner - resident, nonresident with physical nexus (codes NPM, FCM, NOM),
  and nonresident without physical nexus x factor - only when there are more than two owners and the partnership is not an
  exempt investment club, capped at $250,000; line 2 = 50% of line 1d (zero on a final return); lines 6/7 = balance/refund.
  Schedule NJK-1 (instructions pages 14-15): 1 = partner share of line 22; 2 = net guaranteed payments (line 23c);
  3 = partner 401(k); 4 = 1 + 2 - 3; 5 = pension, column B blank; 6 = complete-liquidation gain; Part III line 1 = the
  partner's share of tax from column I or J.
  NJ-CBT-1065 (pinned form and instructions): 4 = 2 + 3; 6 = 4 + 5; 11/12 = balance/overpayment after lines 7-10;
  13 = credit to 2026; 14 = refund. Line 5 (CBT-160-P interest) is entered; CBT-160-P itself is not built.
Rounding: whole dollars, 50 cents up; percentages and the allocation factor keep six decimals.
Refused: unreviewed input, unknown partner code or PI, negative amounts, allocation factor with receipts, receipts above
  total receipts, partner guaranteed payments or liquidation gains that do not add to the return, pension above guaranteed
  payments, more than $250,000 of fee is capped, filing fee credit or payments when no fee is due, line 13 above line 12.
Entered, not computed: Schedules A, O, L and B details, PTET share per partner, HEZ and sheltered workshop credits.
Not built: Schedule A, O and L calculations, NJ-1065E, CBT-160-P, composite returns (NJ-1080-C), PTE-100.
"""
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from taxora._state_lines import Sheet, ZERO, form_lines, nonneg, ratio, whole
from taxora.entry_state_tables import Box, rows
from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

_P = "New Jersey NJ-1065"
_PK = "New Jersey Schedule NJK-1"
_PC = "New Jersey NJ-CBT-1065"
VERIFICATION = "Official pinned 2025 NJ-1065, Schedule NJK-1 and NJ-CBT-1065 forms and instructions (nj.gov)."
SOURCES = ("https://www.nj.gov/treasury/taxation/pdf/partnership/2025/1065part.pdf",
           "https://www.nj.gov/treasury/taxation/pdf/partnership/2025/1065i.pdf",
           "https://www.nj.gov/treasury/taxation/pdf/current/part/njk1.pdf",
           "https://www.nj.gov/treasury/taxation/pdf/partnership/2025/cbt1065.pdf")

INCOME = ("1 Ordinary income (loss) from trade or business activities; 2 Net income (loss) from rental real estate activities; "
          "3 Net income (loss) from other rental activities; 4 Guaranteed payments to partners; 5 Interest income; 6 Dividend income; "
          "7 Royalty income; 8 Net gain (loss) from disposition of property; 9 Net IRC section 1231 gain (loss); 10 Other income (loss); "
          "11 Tax-exempt interest income")
ADDITIONS = "13a Taxes based on income; 13b Nonunitary partnership addition; 13c Other additions (attach schedule)"
SUBTRACTIONS = ("15b Interest from federal obligations; 15c Interest from New Jersey obligations; 15d IRC section 179 expense; "
                "15e Nonunitary partnership subtraction; 15f Other subtractions (attach schedule)")
RECEIPTS = ("1 Sales of tangible personal property shipped to New Jersey; 2 Services received in New Jersey; "
            "3 Rentals of property in New Jersey; 4 Royalties for use in New Jersey; 5 Other business receipts earned in New Jersey; "
            "7 Total receipts everywhere")
PARTNER_BOXES = (Box("code", "Partners Directory column A code (for example RI, NR, NP, FC, NEG)"), Box("profit_share", "Profit-sharing percentage"),
                 Box("loss_share", "Loss-sharing percentage (blank = profit share)"), Box("guaranteed_payments", "Gross guaranteed payments"),
                 Box("pension", "Guaranteed payments - pension"), Box("k401", "Partner 401(k) contribution"),
                 Box("liquidation_gain_total", "Complete-liquidation gain (loss), total"), Box("liquidation_gain_nj", "Complete-liquidation gain (loss), New Jersey"),
                 Box("ptet_share", "Share of pass-through business alternative income tax"), Box("hez_deduction", "HEZ deduction"),
                 Box("sheltered_workshop_credit", "Sheltered workshop tax credit"))
ENTRY_TABLES = {"income": form_lines(INCOME), "additions": form_lines(ADDITIONS), "subtractions": form_lines(SUBTRACTIONS),
                "receipts": form_lines(RECEIPTS), "partners": rows(*PARTNER_BOXES, limit=200)}
ENTRY_CAPTIONS = {
    "nonoperational_total": "Line 17 / 20A: Schedule O, Part I, line 16", "nonoperational_nj": "Line 20B: Schedule O, Part II, line 16",
    "nonunitary_total": "Line 18 / 21A: Schedule A, Part III, line 2", "nonunitary_nj": "Line 21B: Schedule A, Part III, line 3",
    "allocation_factor": "Line 19b: NJ-NR-A line 8 allocation factor (six decimals)", "receipts": "Form NJ-NR-A receipts",
    "qualified_investment_partnership": "Qualified investment partnership (box on page 1)",
    "listed_on_exchange": "Listed on a U.S. national stock exchange (box on page 1)",
    "hedge_fund": "Hedge fund (box on page 1)", "investment_club_exempt": "Investment club exempt from the filing fee and nonresident payments",
    "final_return": "Final return (line 2 installment is zero)", "ptet_credit_to_filing_fee": "Filing Fee line 3: PTET credit",
    "installment_from_2024": "Filing Fee line 4: installment payment from 2024", "part200t_payment": "Filing Fee line 5: PART-200-T payment",
    "ptet_allocated_to_partners": "Schedule A Part II line 3 allocates the PTET credit to the partners (column K)",
}
CODES = {"RI", "NR", "PI", "RP", "NP", "NPM", "RT", "NT", "RE", "NE", "RC", "FC", "FCM", "EFC", "RO", "NO", "NOE", "NOM", "NUC"}
RESIDENT = {"RI", "RP", "RT", "RE", "RC", "RO"}
NEXUS = {"NPM", "FCM", "NOM"}
NONCORPORATE = {"NR", "NT", "NE"}
CORPORATE = {"NP", "FC", "NO"}
PERSONAL = {"RI", "NR", "PI"}


def _amount(p, label, value):
    """Whole dollars from text; a signed amount."""
    m = whole(money(value))
    return m


def _share(p, label, value):
    try:
        d = Decimal(str(value).strip())
    except (InvalidOperation, ValueError):
        raise refuse("State NJ 1065", label, f"{p} {label} must be a percentage from 0 to 100.", "Enter a percentage.") from None
    if not d.is_finite() or d < 0 or d > 100:
        raise refuse("State NJ 1065", label, f"{p} {label} must be a percentage from 0 to 100.", "Enter a percentage.")
    return d


def _factor(p, allocation_factor):
    try:
        f = Decimal(str(allocation_factor).strip())
    except (InvalidOperation, ValueError):
        raise refuse("State NJ 1065", "19b", f"{p} allocation factor must be a decimal from 0 to 1.", "Enter the NJ-NR-A factor.") from None
    if not f.is_finite() or f < 0 or f > 1:
        raise refuse("State NJ 1065", "19b", f"{p} allocation factor must be a decimal from 0 to 1.", "Enter the NJ-NR-A factor.")
    return f.quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)


def _code(p, raw):
    text = str(raw or "").strip().upper()
    general = text.endswith("G") and text not in CODES and text[:-1] in CODES
    base = text[:-1] if general else text
    if base not in CODES:
        raise refuse("State NJ 1065", "Partners Directory", f"{p} partner code {raw!r} is not a 2025 code.", "Use a code from the 2025 instructions, with G when the partner is a general partner.")
    if base == "PI":
        raise refuse("State NJ 1065", "Partners Directory", f"{p} part-year resident code PI is refused: use RI or NR for the partner's status at year end.",
                     "Enter RI if the partner is a resident at year end, otherwise NR.")
    return base, general


def _subject(base):
    return base in NONCORPORATE or base in CORPORATE


def _rate(base):
    return Decimal("0.0637") if base in NONCORPORATE else Decimal("0.09") if base in CORPORATE else ZERO


def _nra(p, receipts, allocation_factor):
    if receipts is not None and allocation_factor is not None:
        raise refuse("State NJ 1065", "19b", f"{p} enter either the NJ-NR-A receipts or the allocation factor, not both.", "Leave one of them blank.")
    if receipts is None:
        if allocation_factor is None:
            raise refuse("State NJ 1065", "19b", f"{p} line 19b needs the NJ-NR-A allocation factor or the receipts.", "Enter the allocation factor or NJ-NR-A lines 1-5 and 7.")
        return _factor(p, allocation_factor), {}
    r = Sheet(p + " NJ-NR-A")
    r.typed(receipts, "1 2 3 4 5 7", label="NJ-NR-A line")
    r.total("6", "1:5")
    if r("7") <= 0:
        raise refuse("State NJ 1065", "NJ-NR-A line 7", f"{p} NJ-NR-A line 7 (total receipts everywhere) must be more than zero.", "Enter total receipts everywhere.")
    if r("6") > r("7"):
        raise refuse("State NJ 1065", "NJ-NR-A line 6", f"{p} NJ-NR-A New Jersey receipts cannot be more than total receipts everywhere.", "Check the receipts.")
    r["8"] = ratio(r("6"), r("7"), 6)
    return r["8"], {"nra_1": r("1"), "nra_2": r("2"), "nra_3": r("3"), "nra_4": r("4"), "nra_5": r("5"),
                    "nra_6": r("6"), "nra_7": r("7"), "nra_8": r("8")}


def _partner(p, row, index):
    if not isinstance(row, dict):
        raise refuse("State NJ 1065", "partners", f"{p} partner row {index} must be a set of named boxes.", "Use the partner row boxes.")
    allowed = {"code", "profit_share", "loss_share", "guaranteed_payments", "pension", "k401", "liquidation_gain_total",
               "liquidation_gain_nj", "ptet_share", "hez_deduction", "sheltered_workshop_credit"}
    extra = set(row) - allowed
    if extra:
        raise refuse("State NJ 1065", "partners", f"{p} partner row {index} has no field {sorted(extra)[0]!r}.", "Use the partner row boxes.")
    if not any(str(v).strip() for v in row.values()):
        return None
    if not str(row.get("code", "")).strip():
        raise refuse("State NJ 1065", "partners", f"{p} partner row {index} needs a code.", "Enter the Partners Directory code.")
    if not str(row.get("profit_share", "")).strip():
        raise refuse("State NJ 1065", "partners", f"{p} partner row {index} needs a profit-sharing percentage.", "Enter the percentage.")
    loss = str(row.get("loss_share", "")).strip() or row.get("profit_share")
    out = {"code": _code(p, row["code"]), "profit_share": _share(p, f"partner {index} profit share", row["profit_share"]),
           "loss_share": _share(p, f"partner {index} loss share", loss)}
    for key, label in (("guaranteed_payments", "guaranteed payments"), ("pension", "pension"), ("k401", "401(k)"),
                       ("ptet_share", "PTET share"), ("hez_deduction", "HEZ deduction"),
                       ("sheltered_workshop_credit", "sheltered workshop credit")):
        out[key] = nonneg(p, f"partner {index} {label}", row.get(key) or "0")
    for key, label in (("liquidation_gain_total", "liquidation gain total"), ("liquidation_gain_nj", "liquidation gain New Jersey")):
        out[key] = _amount(p, f"partner {index} {label}", row.get(key) or "0")
    return out


def _njk1_lines(p, code, profit_share, loss_share, line22a, line22b, net_guaranteed, k401, pension,
                liquid_total, liquid_nj, factor, exempt, hez, workshop, ptet):
    share_a = profit_share if line22a >= 0 else loss_share
    share_b = profit_share if line22b >= 0 else loss_share
    l1a, l1b = whole(line22a * share_a / 100), whole(line22b * share_b / 100)
    l2a = net_guaranteed
    l2b = whole(l2a * factor)
    l3a, l3b = k401, whole(k401 * factor)
    l4a, l4b = l1a + l2a - l3a, l1b + l2b - l3b
    base = code[0]
    h = max(ZERO, l4b + liquid_nj) if _subject(base) and not exempt else ZERO
    tax = whole(h * _rate(base))
    return {"1a": l1a, "1b": l1b, "2a": l2a, "2b": l2b, "3a": l3a, "3b": l3b, "4a": l4a, "4b": l4b,
            "5a": pension, "6a": liquid_total, "6b": liquid_nj, "h": h, "partner_tax": tax,
            "pt1": tax, "pt2": hez, "pt3": workshop, "pt4": ptet}


def compute_nj_1065(*, income=None, additions=None, subtractions=None, nonoperational_total="0", nonoperational_nj="0",
                    nonunitary_total="0", nonunitary_nj="0", allocation_factor=None, receipts=None, partners=(),
                    qualified_investment_partnership=False, listed_on_exchange=False, hedge_fund=False,
                    investment_club_exempt=False, final_return=False, ptet_credit_to_filing_fee="0",
                    installment_from_2024="0", part200t_payment="0", ptet_allocated_to_partners=False, reviewed=False):
    """2025 NJ-1065 lines 1-26, Partners Directory, filing fee and each partner's Schedule NJK-1."""
    require_state_package("NJ")
    if not reviewed:
        raise refuse("State NJ 1065", "n/a", f"{_P} input must be reviewed.", "Review the return inputs first.")
    s = Sheet(_P)
    s.typed(income, "4 5 6 7 11", "1 2 3 8 9 10", label="income line")
    s.total("12", "1:11")
    a = Sheet(_P)
    a.typed(additions, "13a 13b 13c", label="addition line")
    a.total("13d", "13a 13b 13c")
    s.update(a)
    s["14"] = s["12"] + s["13d"]
    t = Sheet(_P)
    t.typed(subtractions, "15b 15c 15d 15e 15f", label="subtraction line")
    t["15a"] = s.get("4", ZERO)
    t.total("15g", "15a 15b 15c 15d 15e 15f")
    s.update(t)
    s["16"] = s["14"] - s["15g"]
    nonop = _amount(_P, "line 17 nonoperational income", nonoperational_total)
    nonop_nj = _amount(_P, "line 20B nonoperational New Jersey income", nonoperational_nj)
    nonuni = _amount(_P, "line 18 nonunitary income", nonunitary_total)
    nonuni_nj = _amount(_P, "line 21B nonunitary New Jersey income", nonunitary_nj)
    s["17"], s["18"] = nonop, nonuni
    s["19a"] = s["16"] - nonop - nonuni
    factor, nra = _nra(_P, receipts, allocation_factor)
    s.update(nra)
    s["19b_factor"] = factor
    s["19b"] = whole(s["19a"] * factor)
    s["20a"], s["20b"] = nonop, nonop_nj
    s["21a"], s["21b"] = nonuni, nonuni_nj
    s["22a"] = s["19a"] + nonop + nonuni
    s["22b"] = s["19b"] + nonop_nj + nonuni_nj
    seen = []
    for i, raw in enumerate(partners or (), 1):
        row = _partner(_P, raw, i)
        if row is not None:
            seen.append(row)
    if not seen:
        raise refuse("State NJ 1065", "partners", f"{_P} needs at least one partner row.", "Enter the partner's code and percentage.")
    if investment_club_exempt and any(r["code"][0] not in PERSONAL for r in seen):
        raise refuse("State NJ 1065", "Partners Directory", f"{_P}: an exempt investment club has individual owners only.", "Remove the exemption box or correct the partner codes.")
    gross_guaranteed = sum((r["guaranteed_payments"] for r in seen), ZERO)
    if gross_guaranteed != s.get("4", ZERO):
        raise refuse("State NJ 1065", "line 4", f"{_P} line 4 guaranteed payments ({s.get('4', ZERO)}) must equal the partners' guaranteed payments total ({gross_guaranteed}).",
                     "Make the partner guaranteed payments add to line 4.")
    pension_total = sum((r["pension"] for r in seen), ZERO)
    if any(r["pension"] > r["guaranteed_payments"] for r in seen):
        raise refuse("State NJ 1065", "line 23b", f"{_P}: a partner's pension cannot be more than that partner's guaranteed payments.", "Check the partner rows.")
    s["23a"], s["23b"] = s.get("4", ZERO), pension_total
    s["23c"] = s["23a"] - s["23b"]
    s["23cb"] = whole(s["23c"] * factor)
    s["24a"] = sum((r["liquidation_gain_total"] for r in seen), ZERO)
    s["24b"] = sum((r["liquidation_gain_nj"] for r in seen), ZERO)
    if any(r["ptet_share"] for r in seen) and not ptet_allocated_to_partners:
        raise refuse("State NJ 1065", "column K", f"{_P}: column K is completed only when Schedule A Part II line 3 allocates the PTET credit to the partners.",
                     "Check the allocation box or clear the PTET shares.")
    if ptet_allocated_to_partners or any(r["ptet_share"] for r in seen):
        allowed_k = {"RI", "NR", "PI", "RT", "NT", "RE", "NE"}
        if any(r["code"][0] not in allowed_k for r in seen):
            raise refuse("State NJ 1065", "column K", f"{_P}: column K is allowed only when every partner is an individual, trust or estate (codes RI, NR, PI, RT, NT, RE, NE).",
                         "Remove the corporate partner or clear the PTET allocation and shares.")
    directory = []
    tax_i = tax_j = ZERO
    for r in seen:
        (base, general) = r["code"]
        if r["pension"] > r["guaranteed_payments"]:
            raise refuse("State NJ 1065", "line 23b", f"{_P}: a partner's pension cannot be more than that partner's guaranteed payments.", "Check the partner rows.")
        exempt = (investment_club_exempt or qualified_investment_partnership or listed_on_exchange
                  or (hedge_fund and base in NONCORPORATE))
        net_guaranteed = r["guaranteed_payments"] - r["pension"]
        lines = _njk1_lines(_P, (base, general), r["profit_share"], r["loss_share"], s["22a"], s["22b"], net_guaranteed,
                            r["k401"], r["pension"], r["liquidation_gain_total"], r["liquidation_gain_nj"], factor, exempt,
                            r["hez_deduction"], r["sheltered_workshop_credit"], r["ptet_share"])
        h = lines["h"]
        col_i = whole(h * Decimal("0.0637")) if base in NONCORPORATE else ZERO
        col_j = whole(h * Decimal("0.09")) if base in CORPORATE else ZERO
        tax_i, tax_j = tax_i + col_i, tax_j + col_j
        entry = {"c": lines["4a"], "d": lines["4b"], "e": lines["6a"], "f": lines["6b"], "g": lines["5a"], "h": h,
                 "i": col_i, "j": col_j, "k": r["ptet_share"], "base_code": base, "general_partner": general,
                 "code_text": base + ("G" if general else ""), **lines}
        directory.append(entry)
    s["25"], s["26"] = tax_i, tax_j
    owners = len(seen)
    fee = {"1a": ZERO, "1b": ZERO, "1c": ZERO, "1d": ZERO, "2": ZERO, "3": ZERO, "4": ZERO, "5": ZERO, "6": ZERO, "7": ZERO}
    if owners <= 2 or investment_club_exempt:
        for key, value in (("ptet_credit_to_filing_fee", ptet_credit_to_filing_fee), ("installment_from_2024", installment_from_2024),
                           ("part200t_payment", part200t_payment)):
            if nonneg(_P, "filing fee " + key, value):
                raise refuse("State NJ 1065", "Partnership Filing Fee", f"{_P}: no filing fee is due with {owners} owner(s)"
                             + (" (exempt investment club)" if investment_club_exempt else "") + "; clear the filing fee credit and payments.",
                             "Leave filing fee lines 3-5 blank.")
    else:
        res = sum(1 for r in seen if r["code"][0] in RESIDENT)
        with_nexus = sum(1 for r in seen if r["code"][0] in NEXUS)
        without = owners - res - with_nexus
        fee["1a"] = Decimal(150 * res)
        fee["1b"] = Decimal(150 * with_nexus)
        fee["1c"] = whole(Decimal(150) * without * factor)
        fee["1d"] = min(Decimal(250000), fee["1a"] + fee["1b"] + fee["1c"])
        fee["2"] = ZERO if final_return else whole(fee["1d"] / 2)
        fee["3"] = nonneg(_P, "filing fee line 3 PTET credit", ptet_credit_to_filing_fee)
        fee["4"] = nonneg(_P, "filing fee line 4 installment from 2024", installment_from_2024)
        fee["5"] = nonneg(_P, "filing fee line 5 PART-200-T payment", part200t_payment)
        due, paid = fee["1d"] + fee["2"], fee["3"] + fee["4"] + fee["5"]
        fee["6"], fee["7"] = max(ZERO, due - paid), max(ZERO, paid - due)
    for key, value in fee.items():
        s["fee" + key] = value
    s["filing_fee"] = fee
    s["partners"] = directory
    s["verification"], s["sources"] = VERIFICATION, SOURCES
    return s


def compute_njk1(*, code, profit_share, loss_share=None, partnership_income_total="0", partnership_income_nj="0",
                 net_guaranteed_payments="0", k401="0", pension="0", liquidation_gain_total="0", liquidation_gain_nj="0",
                 allocation_factor=None, nonresident_tax_exempt=False, hez_deduction="0", sheltered_workshop_credit="0",
                 ptet_share="0", reviewed=False):
    """One 2025 Schedule NJK-1: Part II lines 1-6 and Part III lines 1-4."""
    require_state_package("NJ")
    if not reviewed:
        raise refuse("State NJ 1065", "n/a", f"{_PK} input must be reviewed.", "Review the schedule inputs first.")
    if not str(code or "").strip():
        raise refuse("State NJ 1065", "Part I", f"{_PK} needs the partner code.", "Enter the code from the instructions.")
    norm = _code("State NJ 1065", code)
    if allocation_factor is None:
        raise refuse("State NJ 1065", "Part II", f"{_PK} needs the allocation factor for column B.", "Enter the NJ-NR-A allocation factor.")
    factor = _factor("State NJ 1065", allocation_factor)
    share = profit_share
    if not str(share or "").strip():
        raise refuse("State NJ 1065", "Part I", f"{_PK} needs the profit-sharing percentage.", "Enter the percentage.")
    loss = loss_share if str(loss_share or "").strip() else share
    ps, ls = _share("State NJ 1065", "profit share", share), _share("State NJ 1065", "loss share", loss)
    total = _amount(_PK, "line 1 partnership income total", partnership_income_total)
    nj = _amount(_PK, "line 1 partnership income New Jersey", partnership_income_nj)
    n = lambda label, v: nonneg(_PK, label, v)
    out = _njk1_lines("State NJ 1065", norm, ps, ls, total, nj, n("line 2 net guaranteed payments", net_guaranteed_payments),
                      n("line 3 401(k)", k401), n("line 5 pension", pension),
                      _amount(_PK, "line 6 liquidation gain total", liquidation_gain_total),
                      _amount(_PK, "line 6 liquidation gain New Jersey", liquidation_gain_nj), factor, bool(nonresident_tax_exempt),
                      n("Part III line 2 HEZ deduction", hez_deduction), n("Part III line 3 sheltered workshop credit", sheltered_workshop_credit),
                      n("Part III line 4 PTET share", ptet_share))
    out.update({"code": (norm[0] + ("G" if norm[1] else "")), "allocation_factor": factor,
                "nonresident_tax_exempt": bool(nonresident_tax_exempt), "verification": VERIFICATION, "sources": SOURCES})
    return out


def compute_cbt1065(*, total_income="0", noncorporate_partner_tax="0", corporate_partner_tax="0", cbt160p_interest="0",
                    ptet_credit="0", tiered_tax_paid="0", estimated_payments="0", extension_payment="0", credit_to_2026="0",
                    reviewed=False):
    """2025 NJ-CBT-1065 lines 1-14 (Nonresident Partners Tax)."""
    require_state_package("NJ")
    if not reviewed:
        raise refuse("State NJ 1065", "n/a", f"{_PC} input must be reviewed.", "Review the return inputs first.")
    n = lambda label, v: nonneg(_PC, label, v)
    s = {"1": _amount(_PC, "line 1 total income", total_income)}
    s["2"] = n("line 2 noncorporate partner tax", noncorporate_partner_tax)
    s["3"] = n("line 3 corporate partner tax", corporate_partner_tax)
    s["4"] = s["2"] + s["3"]
    s["5"] = n("line 5 CBT-160-P interest", cbt160p_interest)
    s["6"] = s["4"] + s["5"]
    s["7"] = n("line 7 PTET credit", ptet_credit)
    s["8"] = n("line 8 tiered partnership tax paid", tiered_tax_paid)
    s["9"] = n("line 9 estimated payments", estimated_payments)
    s["10"] = n("line 10 CBT-206 payment", extension_payment)
    paid = s["7"] + s["8"] + s["9"] + s["10"]
    s["11"], s["12"] = max(ZERO, s["6"] - paid), max(ZERO, paid - s["6"])
    s["13"] = n("line 13 credit to 2026", credit_to_2026)
    if s["13"] > s["12"]:
        raise refuse("State NJ 1065", "line 13", f"{_PC} line 13 cannot be more than the line 12 overpayment.", "Reduce the credit to 2026.")
    s["14"] = s["12"] - s["13"]
    s["verification"], s["sources"] = VERIFICATION, SOURCES
    return s
