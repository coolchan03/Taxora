"""North Carolina 2025 Form D-403 (Partnership Income Tax Return): Part 1 lines 1-27 with Parts 2, 3, 4 and 6.

Pinned official sources (references/state-local/US-NC/2025/, SHA-256 in data/nc-2025-sources-sha256.json):
  2025-d-403-web-fill-version.pdf (D-403 Web-Fill 9-25), 2025-d-403a-partnership-tax-return-instructions.pdf
  (D-403A, Web 1-26) and 2025-d-403-nc-npa-nonresident-partner-affirmation.pdf (D-403 NC-NPA, Web 7-25).

Rules from the 2025 form and D-403A instructions (pp. 3-4, 9-14):
  line 1 = Part 6 line 12 (sum of lines 1-11) or the federal Schedule K income entered on line 1;
  line 3 = 1 - 2; line 5 = 3 + 4; line 7 = 5 - 6; line 8 = Part 3 line 1; line 9 = 7 - 8;
  line 10 = Part 3 line 2.
  Part 2: factor = North Carolina receipts / everywhere receipts, 4 places as a percent (6 as a fraction);
  no receipts or no out-of-state activity gives 100% (Part 2 A); Part 2 C special apportionment factor is
  entered with 4 decimals.
  Part 4: per partner, line 11 = 9 + 10; line 13 = 11 x line 12 factor; line 17 = 13 + 14 + 15 + 16;
  Part C tax = 4.25% of line 17 when positive (zero for a loss); line 20 = 18 - 19;
  Part E tax = 4.25% of line 24 when positive; line 27 = 25 - 26.
  Line 11 = total Part C line 18 + total Part E line 25; line 12 = total line 19 + total line 26;
  line 13 = total line 20 + total line 27. The rate is 4.25% for 2025 (D-403A p. 6).
  Lines 14e = 14a + 14b + 14c + 14d; 16 = 14e + 15; 18 = 16 - 17; 19 = 13 - 18 when positive;
  20 = 18 - 13 when positive; 21d = 21a + 21b + 21c; 22 = 19 + 21d - 20 when positive;
  23 = 20 - 21d when positive; 27 = 23 - 24 - 25 - 26 (cannot be below zero).
  Taxed Partnership (D-403A pp. 3-5): a publicly traded partnership cannot elect and an entity with a Foreign
  Gov partner is not eligible (D-403A p. 3); Part E applies to every partner that is not a C corporation,
  S corporation or partnership; Part C applies to a nonresident corporate or partnership partner unless Form
  NC-NPA is attached. Without the election, Part C applies to every nonresident partner unless a complete
  NC-NPA is attached for a corporate, partnership, estate, non-grantor trust or tax-exempt partner. Form
  NC-NPA itself lists S Corporation, C Corporation, Partnership and Estate or Non-Grantor Trust, excludes
  individuals and grantor trusts (including their beneficial owners of disregarded entities), and D-403A
  p. 4 also names tax-exempt entities.
Entered, not computed: lines 4 and 6 (Form NC-PE), partner lines 6-10 and 14-16 (distributive shares),
credits (partner lines 8, 19 and 26; lines 12 and 13 follow from them), payments, penalties and interest
(lines 14a-15, 17, 21a-21c, 24-26). Part 5 ordinary business income detail is not built: enter Part 6
line 1 (or attach federal Form 1065, which D-403A permits in place of Parts 5 and 6).
Refused: unreviewed input, bad amounts, an unknown partner box or entity type, NC-NPA for a partner that
cannot file it, credits above the tax, lines 15 or 17 on a return not marked amended, line 21c without the
Taxed Partnership election, and amounts applied or contributed above the overpayment.
"""
from decimal import Decimal, InvalidOperation

from taxora._state_business import exclusive, over, read, reviewed_only, share, times, total
from taxora.entry_state_tables import Box, grid, record, rows
from taxora.release_scope import require_state_package
from taxora.whole_dollars import ZERO, amount, signed, whole
from .diagnostics import refuse

STATE = "North Carolina"
REFUSE_FORM = "State NC D-403"
RATE = Decimal("0.0425")
ENTITIES = ("C Corp", "Estate", "Foreign Gov", "Grantor Trust", "Individual", "IRA", "Partnership", "S Corp", "Tax Exempt", "Trust")
CORPORATE = frozenset({"C Corp", "S Corp", "Partnership"})
NPA_ENTITIES = frozenset({"C Corp", "S Corp", "Partnership", "Estate", "Trust", "Tax Exempt"})

DISTRIBUTIVE = tuple((str(i), f"Line {i}: {text}") for i, text in enumerate((
    "ordinary business income (loss)", "net rental real estate income (loss)", "other net rental income (loss)",
    "guaranteed payments", "interest income", "ordinary dividends", "royalties", "net short-term capital gain (loss)",
    "net long-term capital gain (loss)", "net section 1231 gain (loss)", "other income (loss)"), 1))
RECEIPTS = (("1", "Line 1: gross receipts subject to apportionment"), ("2", "Line 2: gross rents subject to apportionment"),
            ("3", "Line 3: gross royalties subject to apportionment"), ("4", "Line 4: dividends subject to apportionment"),
            ("5", "Line 5: interest subject to apportionment"), ("6", "Line 6: other apportionable income"),
            ("7", "Line 7: share of receipts from noncorporate entities subject to apportionment"))
PAYMENTS = (("14a", "Line 14a: extension payment"), ("14b", "Line 14b: other partnerships"),
            ("14c", "Line 14c: withholding from services"), ("14d", "Line 14d: other (include estimated tax payments)"),
            ("15", "Line 15: additional payments (amended returns only)"), ("17", "Line 17: previous refunds (amended returns only)"),
            ("21a", "Line 21a: penalties"), ("21b", "Line 21b: interest"),
            ("21c", "Line 21c: interest on the underpayment of estimated income tax (Taxed Partnerships only)"),
            ("24", "Line 24: applied to 2026 estimated income tax"), ("25", "Line 25: N.C. Nongame and Endangered Wildlife Fund"),
            ("26", "Line 26: N.C. Education Endowment Fund"))
PARTNER_BOXES = ("name", "id", "share_percent", "entity", "resident", "npa", "additions", "deductions", "credits_passed",
                 "gp_apportionable", "share_line9", "gp_nonapportionable", "share_line10", "separately_stated",
                 "credits_taken", "entity_credits")

ENTRY_TABLES = {
    "part_6": record(*DISTRIBUTIVE),
    "receipts": grid(RECEIPTS, ("nc", "Within North Carolina"), ("everywhere", "Everywhere")),
    "nonapportionable": rows(Box("kind", "(A) nonapportionable income (loss)", "text", True),
                             ("gross", "(B) gross amounts"), ("expenses", "(C) related expenses"),
                             ("nc", "(E) net amounts allocated directly to N.C.")),
    "partners": rows(Box("name", "Partner name (Part 4 line 2)", "text", True),
                     Box("id", "Partner identifying number (Part 4 line 1)", "text", True),
                     Box("share_percent", "Line 4: share of profit and loss (%)"),
                     Box("entity", "Line 5: entity type", "text", True),
                     Box("resident", "NC resident", "bool", True),
                     Box("npa", "NC-NPA attached", "bool", True),
                     Box("additions", "Line 6: share of additions"),
                     Box("deductions", "Line 7: share of deductions"),
                     Box("credits_passed", "Line 8: credits passed through to the partner"),
                     Box("gp_apportionable", "Line 9: guaranteed payments on apportionable income"),
                     Box("share_line9", "Line 10: partner's share of line 9"),
                     Box("gp_nonapportionable", "Line 14: guaranteed payments on line 10 income"),
                     Box("share_line10", "Line 15: partner's share of line 10"),
                     Box("separately_stated", "Line 16: separately stated income items"),
                     Box("credits_taken", "Line 19: credits taken for this nonresident partner"),
                     Box("entity_credits", "Line 26: credits taken by the Taxed Partnership for this partner")),
    "payments": record(*PAYMENTS),
}
ENTRY_CAPTIONS = {
    "part_6": "Part 6: partners' distributive share items", "income": "Line 1: income (loss) when Part 6 is not entered",
    "guaranteed_payments": "Line 2: guaranteed payments to partners", "additions": "Line 4: additions to income (loss) from Form NC-PE",
    "deductions": "Line 6: deductions from income (loss) from Form NC-PE", "receipts": "Part 2: apportionment percentage",
    "special_percent": "Part 2C: special apportionment percent (up to 4 decimals)", "nonapportionable": "Part 3: nonapportionable income (loss)",
    "partners": "Part 4: partners and their North Carolina tax", "taxed_partnership": "Taxed Partnership election",
    "publicly_traded": "Publicly traded partnership", "payments": "Part 1: payments, penalties and uses of the overpayment",
    "amended": "Amended return",
}


def _decimal(value, message):
    try:
        out = Decimal(str(value if value not in (None, "") else "0"))
    except (InvalidOperation, ValueError):
        raise refuse(REFUSE_FORM, "n/a", message, message)
    if not out.is_finite():
        raise refuse(REFUSE_FORM, "n/a", message, message)
    return out


def _flag(value, label):
    if type(value) is not bool:
        raise refuse(REFUSE_FORM, "n/a", f"North Carolina D-403 {label} must be true or false.", f"North Carolina D-403 {label} must be true or false.")
    return value


def _factor(out, receipts, special_percent):
    """The Part 2 factor (a fraction) and its printed percent on line 9."""
    special = _decimal(special_percent, "North Carolina D-403 special apportionment percent must be a number.")
    if special:
        if receipts or not 0 < special <= 100 or special != round(special, 4):
            raise refuse(REFUSE_FORM, "n/a", "North Carolina D-403 special apportionment percent: up to 100 with four decimals, and not together with Part 2 receipts.",
                         "North Carolina D-403 special apportionment percent: up to 100 with four decimals, and not together with Part 2 receipts.")
        out["part_2"] = {"9": f"code:{special:.4f}"}
        return special / 100
    factor = Decimal(1)
    part = {}
    if receipts:
        if not isinstance(receipts, dict):
            raise refuse(REFUSE_FORM, "n/a", "North Carolina D-403 Part 2 receipts must be a table of lines 1 to 7.", "North Carolina D-403 Part 2 receipts must be a table of lines 1 to 7.")
        unknown = set(receipts) - {k for k, _ in RECEIPTS}
        if unknown:
            raise refuse(REFUSE_FORM, "n/a", "North Carolina D-403 Part 2: no such line: " + ", ".join(sorted(map(str, unknown))) + ".",
                         "North Carolina D-403 Part 2: no such line.")
        values = {f"{k}_{c}": amount(STATE, f"Part 2 line {k}", str((receipts.get(k) or {}).get(c) or "0")) for k, _ in RECEIPTS for c in ("nc", "everywhere")}
        part.update(values)
        part["8_nc"] = total(part, [f"{k}_nc" for k, _ in RECEIPTS])
        part["8_everywhere"] = total(part, [f"{k}_everywhere" for k, _ in RECEIPTS])
        if part["8_nc"] or part["8_everywhere"]:
            factor = share(STATE, "apportionment factor", part["8_nc"], part["8_everywhere"], 6)
    part["9"] = f"code:{factor * 100:.4f}"
    out["part_2"] = part
    return factor


def _nonapportionable(out, entered):
    if not entered:
        return ZERO, ZERO
    if not isinstance(entered, (list, tuple)):
        raise refuse(REFUSE_FORM, "n/a", "North Carolina D-403 Part 3 must be a list of rows.", "North Carolina D-403 Part 3 must be a list of rows.")
    part = {"rows": []}
    for i, row in enumerate(entered, 1):
        if not isinstance(row, dict):
            raise refuse(REFUSE_FORM, "n/a", f"North Carolina D-403 Part 3 row {i} must be an object.", f"North Carolina D-403 Part 3 row {i} must be an object.")
        b = signed(str(row.get("gross") or "0"))
        c = amount(STATE, f"Part 3 row {i} related expenses", str(row.get("expenses") or "0"))
        e = signed(str(row.get("nc") or "0"))
        part["rows"].append({"kind": str(row.get("kind") or "").strip(), "b": b, "c": c, "d": b - c, "e": e})
    part["1"] = sum((r["d"] for r in part["rows"]), ZERO)
    part["2"] = sum((r["e"] for r in part["rows"]), ZERO)
    out["part_3"] = part
    return part["1"], part["2"]


def _partner(i, raw, factor, taxed_partnership):
    if not isinstance(raw, dict):
        raise refuse(REFUSE_FORM, "n/a", f"North Carolina D-403 partner {i} must be an object.", f"North Carolina D-403 partner {i} must be an object.")
    unknown = sorted(set(raw) - set(PARTNER_BOXES))
    if unknown:
        raise refuse(REFUSE_FORM, "n/a", f"North Carolina D-403 partner {i}: no such box: {', '.join(unknown)}.", f"North Carolina D-403 partner {i}: no such box: {', '.join(unknown)}.")
    entity = str(raw.get("entity") or "").strip()
    if entity not in ENTITIES:
        raise refuse(REFUSE_FORM, "n/a", f"North Carolina D-403 partner {i} line 5 entity type must be one of: " + ", ".join(ENTITIES) + ".", f"North Carolina D-403 partner {i} line 5 entity type must be one of: " + ", ".join(ENTITIES) + ".")
    if taxed_partnership and entity == "Foreign Gov":
        raise refuse(REFUSE_FORM, "n/a", f"North Carolina D-403 partner {i}: a Foreign Gov partner cannot be in a partnership that elects to be a Taxed Partnership (D-403A p. 3).",
                     f"North Carolina D-403 partner {i}: a Foreign Gov partner cannot be in a partnership that elects to be a Taxed Partnership (D-403A p. 3).")
    resident = _flag(raw.get("resident", False), f"partner {i} NC resident")
    npa = _flag(raw.get("npa", False), f"partner {i} NC-NPA")
    pct = _decimal(raw.get("share_percent"), f"North Carolina D-403 partner {i} line 4 share percent must be a number from 0 to 100.")
    if not 0 <= pct <= 100:
        raise refuse(REFUSE_FORM, "n/a", f"North Carolina D-403 partner {i} line 4 share percent must be from 0 to 100.", f"North Carolina D-403 partner {i} line 4 share percent must be from 0 to 100.")
    p = {"name": str(raw.get("name") or "").strip(), "id": str(raw.get("id") or "").strip(), "entity": entity, "resident": resident, "npa": npa, "4": pct}
    p["6"] = amount(STATE, f"partner {i} line 6", str(raw.get("additions") or "0"))
    p["7"] = amount(STATE, f"partner {i} line 7", str(raw.get("deductions") or "0"))
    p["8"] = amount(STATE, f"partner {i} line 8", str(raw.get("credits_passed") or "0"))
    p["9"] = signed(str(raw.get("gp_apportionable") or "0"))
    p["10"] = signed(str(raw.get("share_line9") or "0"))
    p["11"] = p["9"] + p["10"]
    p["12"] = (factor * 100).quantize(Decimal("0.0001"))
    p["13"] = whole(p["11"] * factor)
    p["14"] = signed(str(raw.get("gp_nonapportionable") or "0"))
    p["15"] = signed(str(raw.get("share_line10") or "0"))
    p["16"] = signed(str(raw.get("separately_stated") or "0"))
    p["17"] = p["13"] + p["14"] + p["15"] + p["16"]
    credits_taken = amount(STATE, f"partner {i} line 19", str(raw.get("credits_taken") or "0"))
    entity_credits = amount(STATE, f"partner {i} line 26", str(raw.get("entity_credits") or "0"))
    corporate = entity in CORPORATE
    part_c = part_e = False
    if taxed_partnership:
        if npa and not corporate:
            raise refuse(REFUSE_FORM, "n/a", f"North Carolina D-403 partner {i}: in a Taxed Partnership, Form NC-NPA applies only to a corporate or partnership partner.",
                         f"North Carolina D-403 partner {i}: in a Taxed Partnership, Form NC-NPA applies only to a corporate or partnership partner.")
        if corporate:
            part_c = not resident and not npa
        else:
            part_e = True
    else:
        if resident and npa:
            raise refuse(REFUSE_FORM, "n/a", f"North Carolina D-403 partner {i}: Form NC-NPA applies only to a nonresident partner.", f"North Carolina D-403 partner {i}: Form NC-NPA applies only to a nonresident partner.")
        if not resident:
            if npa and entity not in NPA_ENTITIES:
                raise refuse(REFUSE_FORM, "n/a", f"North Carolina D-403 partner {i}: Form NC-NPA relief applies only to a corporate, partnership, estate, non-grantor trust or tax-exempt partner.",
                             f"North Carolina D-403 partner {i}: Form NC-NPA relief applies only to a corporate, partnership, estate, non-grantor trust or tax-exempt partner.")
            part_c = not npa
    if credits_taken and not part_c:
        raise refuse(REFUSE_FORM, "n/a", f"North Carolina D-403 partner {i}: line 19 credits apply only to a nonresident partner on whose behalf the partnership pays tax.",
                     f"North Carolina D-403 partner {i}: line 19 credits apply only to a nonresident partner on whose behalf the partnership pays tax.")
    if entity_credits and not part_e:
        raise refuse(REFUSE_FORM, "n/a", f"North Carolina D-403 partner {i}: line 26 credits apply only to a Taxed Partnership partner taxed at the entity level.",
                     f"North Carolina D-403 partner {i}: line 26 credits apply only to a Taxed Partnership partner taxed at the entity level.")
    p["18"] = p["19"] = p["20"] = ZERO
    p["24"] = p["25"] = p["26"] = p["27"] = ZERO
    if part_c:
        p["18"] = times(max(p["17"], ZERO), RATE)
        if credits_taken > p["18"]:
            raise refuse(REFUSE_FORM, "n/a", f"North Carolina D-403 partner {i}: line 19 credits cannot be more than line 18 tax.", f"North Carolina D-403 partner {i}: line 19 credits cannot be more than line 18 tax.")
        p["19"], p["20"] = credits_taken, p["18"] - credits_taken
    if part_e:
        p["24"] = p["17"]
        p["25"] = times(max(p["17"], ZERO), RATE)
        if entity_credits > p["25"]:
            raise refuse(REFUSE_FORM, "n/a", f"North Carolina D-403 partner {i}: line 26 credits cannot be more than line 25 tax.", f"North Carolina D-403 partner {i}: line 26 credits cannot be more than line 25 tax.")
        p["26"], p["27"] = entity_credits, p["25"] - entity_credits
    return p


def compute_d403(*, part_6=None, income="0", guaranteed_payments="0", additions="0", deductions="0",
                 receipts=None, special_percent="0", nonapportionable=None, partners=None,
                 taxed_partnership=False, publicly_traded=False, payments=None, amended=False, reviewed=False):
    """North Carolina 2025 Form D-403 Part 1 lines 1-27 with Parts 2, 3, 4 and 6.

    Part E line 25 is figured as 4.25% of max(line 17, 0) for each partner: a partner loss produces no
    negative tax due, so the Partners' Total column does not net losses. D-403A does not state the loss
    treatment; confirm with NC DOR guidance if a partner has a loss.
    """
    require_state_package("NC")
    reviewed_only("North Carolina", "Form D-403", reviewed)
    _flag(taxed_partnership, "Taxed Partnership election")
    _flag(publicly_traded, "publicly traded flag")
    _flag(amended, "amended flag")
    if taxed_partnership and publicly_traded:
        raise refuse(REFUSE_FORM, "n/a", "North Carolina D-403: a publicly traded partnership cannot elect to be a Taxed Partnership.",
                     "North Carolina D-403: a publicly traded partnership cannot elect to be a Taxed Partnership.")
    if partners is not None and not isinstance(partners, (list, tuple)):
        raise refuse(REFUSE_FORM, "n/a", "North Carolina D-403 Part 4 partners must be a list of partner rows.", "North Carolina D-403 Part 4 partners must be a list of partner rows.")
    partners = list(partners or [])
    if taxed_partnership and not partners:
        raise refuse(REFUSE_FORM, "n/a", "North Carolina D-403: a Taxed Partnership election needs at least one partner row.", "North Carolina D-403: a Taxed Partnership election needs at least one partner row.")
    out = {}
    exclusive(STATE, "D-403 line 1", income, part_6)
    if part_6:
        if not isinstance(part_6, dict):
            raise refuse(REFUSE_FORM, "n/a", "North Carolina D-403 Part 6 must be a table of lines 1 to 11.", "North Carolina D-403 Part 6 must be a table of lines 1 to 11.")
        p6 = read(STATE, part_6, DISTRIBUTIVE, negative=True)
        p6["12"] = total(p6, tuple(str(i) for i in range(1, 12)))
        out["part_6"], out["1"] = p6, p6["12"]
    else:
        out["1"] = signed(str(income or "0"))
    out["2"] = amount(STATE, "line 2", str(guaranteed_payments or "0"))
    out["3"] = out["1"] - out["2"]
    out["4"] = amount(STATE, "line 4", str(additions or "0"))
    out["5"] = out["3"] + out["4"]
    out["6"] = amount(STATE, "line 6", str(deductions or "0"))
    out["7"] = out["5"] - out["6"]
    factor = _factor(out, receipts, special_percent)
    out["8"], out["10"] = _nonapportionable(out, nonapportionable)
    out["9"] = out["7"] - out["8"]
    out.update(read(STATE, payments, PAYMENTS))
    out["partners"] = [_partner(i, raw, factor, taxed_partnership) for i, raw in enumerate(partners, 1)]
    if not out["partners"]:
        out["11"] = out["12"] = out["13"] = ZERO
    else:
        out["11"] = sum((x["18"] + x["25"] for x in out["partners"]), ZERO)
        out["12"] = sum((x["19"] + x["26"] for x in out["partners"]), ZERO)
        out["13"] = sum((x["20"] + x["27"] for x in out["partners"]), ZERO)
    if out["12"] > out["11"]:
        raise refuse(REFUSE_FORM, "n/a", "North Carolina D-403 line 12 credits cannot be more than line 11 tax.", "North Carolina D-403 line 12 credits cannot be more than line 11 tax.")
    if not amended and (out["15"] or out["17"]):
        raise refuse(REFUSE_FORM, "n/a", "North Carolina D-403 lines 15 and 17 are for amended returns only.", "North Carolina D-403 lines 15 and 17 are for amended returns only.")
    if out["21c"] and not taxed_partnership:
        raise refuse(REFUSE_FORM, "n/a", "North Carolina D-403 line 21c interest on the underpayment of estimated income tax is for a Taxed Partnership only.",
                     "North Carolina D-403 line 21c interest on the underpayment of estimated income tax is for a Taxed Partnership only.")
    out["14e"] = out["14a"] + out["14b"] + out["14c"] + out["14d"]
    out["16"] = out["14e"] + out["15"]
    out["18"] = out["16"] - out["17"]
    out["19"], out["20"] = over(out["13"], out["18"]), over(out["18"], out["13"])
    out["21d"] = out["21a"] + out["21b"] + out["21c"]
    out["22"] = max(out["19"] + out["21d"] - out["20"], ZERO)
    out["23"] = max(out["20"] - out["21d"], ZERO)
    if out["24"] + out["25"] + out["26"] > out["23"]:
        raise refuse(REFUSE_FORM, "n/a", "North Carolina D-403 lines 24 through 26 cannot be more than the line 23 overpayment.", "North Carolina D-403 lines 24 through 26 cannot be more than the line 23 overpayment.")
    out["27"] = out["23"] - out["24"] - out["25"] - out["26"]
    return out
