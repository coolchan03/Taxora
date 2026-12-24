"""New York 2025 Form IT-205, fiduciary income tax return (New York State, New York City, Yonkers).

Sources (pinned in data/ny-2025-sources-sha256.json): it205_2025_fill_in.pdf, it205i_2025.pdf (rate schedules, tax computation worksheets 1 to 5,
NYAGI worksheet, Yonkers worksheet).
  Schedule A: 51 = 43-50; 61 = 52-60; 62 = 51 - 61. Schedule B: 66 = 63-65; 69 = 67 + 68; 70 = 66 - 69. Schedule C: column 4 = column 3 / total,
  column 5 = line 70 x column 4. 1 = 62; 3 = 1 + 2; 4 = the fiduciary's column 5; 5 = 3 + 4; 6 = tax on line 5 (the individual single schedule
  and worksheets carry the same amounts); 14 = 11 + 12; 25 = 16.75% of line 14 less refundable credits; 29 to 42a payments and balance.
Readings: NYAGI worksheet line 3 is taken as line 4 unless entered. The percentages have four decimals and the last share takes the rounding.
Refused: unreviewed input, more than three beneficiaries, a resident return with an allocated tax (line 9) and the reverse, credits above the
  tax, City resident and part-year tax together, line 40 above the overpayment.
Entered, not computed: Form IT-205-A (nonresident estates and trusts and part-year trusts), IT-230, Y-206, part-year City and Yonkers tax,
  credits (Form IT-112-R line 34 is added to line 10 when given as it112r), penalties (line 42 comes from Form IT-2105.9 when given as it2105_9: line 1 = line 29 - 28, 10 = line 33,
  14 = lines 34-36). Not built: Form IT-205-A itself, IT-205-T.
"""
from decimal import Decimal

from taxora._state_lines import Sheet, ZERO, form_lines, nonneg, ratio, signed, whole
from taxora.entry_state_tables import rows
from taxora.release_scope import require_state_package
from taxora.state_ny_it201 import _CITY, _SINGLE, _exact, state_tax

_ENTITIES = ("resident", "nonresident or part-year")
YONKERS_RATE = Decimal("0.1675")
ENTRY_CHOICES = {"residency": _ENTITIES}
ENTRY_TABLES = {
    "income": form_lines("43 Interest; 44 Dividends; 45 Business income or loss; 46 Capital gain or loss; 47 Rents, partnerships, other trusts;"
                         " 48 Farm income or loss; 49 Ordinary gain or loss; 50 Other income"),
    "deductions": form_lines("52 Interest; 53 Taxes; 54 Fiduciary fees; 55 Charitable deduction; 56 Attorney and preparer fees; 57 Other deductions;"
                             " 58 Income distribution deduction; 59 Estate tax deduction; 59a Qualified business income deduction; 60 Exemption (federal)"),
    "adjustment": form_lines("63 Interest on other states' bonds; 64 Income taxes deducted; 65 Other additions; 67 U.S. interest;"
                             " 68 Other subtractions"),
    "beneficiaries": rows(("income", "Share of distributable net income"), limit=3),
    "state_taxes": form_lines("7 IT-230 amount (resident); 9 Allocated tax from IT-205-A; 10 Nonrefundable credits; 12 Separate tax and addbacks"),
    "city_taxes": form_lines("15b New York City part-year tax; 16 New York City IT-230 amount; 18 City accumulation distribution credit;"
                             " 20 City separate tax; 22 Other City credits; 26 Yonkers part-year surcharge; 27 Yonkers nonresident earnings tax;"
                             " 28 Sales or use tax"),
    "payments": form_lines("30 Estimated tax paid; 31 Allocated to beneficiaries; 32a Paid with original return; 33 Refundable credits;"
                           " 34 State tax withheld; 35 City tax withheld; 36 Yonkers tax withheld; 40 Applied to 2026; 42 Estimated tax penalty;"
                           " 42a Other penalties and interest")}
ENTRY_CAPTIONS = {"income": "Schedule A income", "deductions": "Schedule A deductions", "adjustment": "Schedule B New York adjustment",
                  "fiduciary_income": "Schedule C: fiduciary's share of distributable net income", "principal_modifications": "Line 2 modifications",
                  "federal_agi": "Federal adjusted gross income (NYAGI worksheet)", "nyagi_adjustment": "NYAGI worksheet line 3, when not line 4",
                  "claim_of_right_credit": "Claim of right credit in line 33"}


def compute_it205(*, residency="resident", nyc_resident=False, yonkers_resident=False, income=None, deductions=None, adjustment=None, beneficiaries=(),
                  fiduciary_income=0, principal_modifications="0", federal_agi="0", nyagi_adjustment=None, state_taxes=None, city_taxes=None,
                  payments=None, claim_of_right_credit=0, it2105_9=None, it112r=None, reviewed=False):
    require_state_package("NY")
    p = "New York IT-205"
    if not reviewed:
        raise ValueError(f"{p} input must be reviewed.")
    if residency not in _ENTITIES:
        raise ValueError(f"{p}: residency must be one of " + ", ".join(_ENTITIES) + ".")
    s = Sheet(p).typed(income, "43 44", "45 46 47 48 49 50", label="income line")
    s["a"] = s.total("51", "43:50")
    s.typed(deductions, "52 53 54 55 56 57 58 59 59a 60", label="deduction line")
    s.total("61", "52:60 59a")
    s["1"] = s.total("62", "51 -61")
    s.typed(adjustment, "63 64 65 67 68", label="adjustment line")
    s.total("66", "63 64 65")
    s.total("69", "67 68")
    s.total("70", "66 -69")
    shares = [nonneg(p, "Schedule C column 3", (r if isinstance(r, dict) else {"income": r}).get("income") or 0) for r in beneficiaries]
    if len(shares) > 3:
        raise ValueError(f"{p}: Schedule C on the form has three beneficiaries; additional sheets are not built.")
    own = nonneg(p, "fiduciary's share", fiduciary_income)
    pool, left = sum(shares, own), s["70"]
    for letter, share in zip("xyz", shares):
        part = ratio(share, pool) if pool else ZERO
        s["c3" + letter], s["c4" + letter], s["c5" + letter] = share, part * 100, whole(s["70"] * part)
        left -= s["c5" + letter]
    if s["70"] or shares:
        s["c3f"], s["c4f"], s["c5f"] = own, 100 - sum((s("c4" + x) for x in "xyz"), ZERO), left
        s["c3t"], s["c5t"] = pool, s["70"]
        if shares and not pool:
            raise ValueError(f"{p} Schedule C: enter the shares of distributable net income.")
        if own == 0 and shares:          # a rounding remainder stays with the last beneficiary
            last = "xyz"[len(shares) - 1]
            s["c5" + last] += s["c5f"]
            s["c4" + last] += s["c4f"]
            s["c4f"] = s["c5f"] = ZERO
    s["2"], s["4"] = signed(principal_modifications), s("c5f")
    s.total("3", "1 2")
    s.total("5", "3 4")
    s["b"] = signed(federal_agi) + s["2"] + (s["4"] if nyagi_adjustment in (None, "") else signed(nyagi_adjustment))
    taxable = max(s["5"], ZERO)
    s.typed(state_taxes, "7 9 10 12", label="State tax line")
    resident = residency == "resident"
    if ("9" in s and resident) or ("7" in s and not resident):
        raise ValueError(f"{p}: line 7 is for residents and line 9 for nonresidents and part-year trusts.")
    if resident:
        s["6"] = (whole(_exact(taxable, _SINGLE)) if s["b"] <= 107650
                  else state_tax(filing_status="single", ny_agi=str(s["b"]), taxable_income=str(taxable)))
        s.total("8", "6 7")
    if it112r is not None:
        # IT-112-R-I (2025): line 25 = line 8 (residents) or line 9 (part-year resident trusts); line 31 = the same
        # plus line 1 of the IT-205 line 12 Addbacks worksheet (att_line21 on each form); line 34 is included on
        # line 10 with the other credits entered there. The line 28 floor is entered as tax_if_excluded.
        from taxora.state_ny_it112r import compute_forms
        tax = s("8") if resident else s("9")
        resident_credit = compute_forms(it112r, line25=tax, line31=tax, line32=ZERO, label=p)
        s["10"] = s("10") + resident_credit[0]["34"]
    if s("10") > s("8") + s("9"):
        raise ValueError(f"{p} line 10: credits cannot be more than the tax.")
    s.total("11", "8 9 -10")
    s.total("14", "11 12")
    s.typed(city_taxes, "15b 16 18 20 22 26 27 28", label="City or Yonkers line")
    if nyc_resident:
        if "15b" in s:
            raise ValueError(f"{p}: enter New York City resident tax or part-year tax, not both.")
        s["15a"] = whole(_exact(taxable, _CITY["s"]))
    s.total("17", "15a 15b 16")
    s.total("19", "17 -18", least=0)
    s.total("21", "19 20")
    s.total("23", "21 -22", least=0)
    s.typed(payments, "30 31 32a 33 34 35 36 40 42 42a", label="payment line")
    if s("31") > s("30"):
        raise ValueError(f"{p} line 31 cannot be more than line 30.")
    if yonkers_resident:
        claim = nonneg(p, "claim of right credit", claim_of_right_credit)
        if claim > s("33"):
            raise ValueError(f"{p}: the claim of right credit cannot be more than line 33.")
        s["25"] = whole(max(s["14"] - s("33") + claim, ZERO) * YONKERS_RATE)
    s.total("29", "14 23 25 26 27 28")
    form2105 = None
    if it2105_9 is not None:
        from taxora.state_ny_it2105_9 import compute_it2105_9
        given = dict(it2105_9)
        if s("42") or {"line1", "refundable_credits", "withholding", "taxes_subject_to"} & set(given):
            raise ValueError(f"{p}: Form IT-2105.9 takes its lines from Form IT-205 and fills line 42; clear the typed penalty.")
        form2105 = compute_it2105_9(line1=str(s["29"] - s("28")), refundable_credits=str(s("33")),
                                    withholding=str(s("34") + s("35") + s("36")),
                                    taxes_subject_to=1 + bool(nyc_resident) + bool(yonkers_resident), **given)
        s["42"] = form2105["penalty"]
    s.total("32", "30 -31")
    s.total("37", "32 32a 33 34 35 36")
    s.total("38", "37 -29 -42", least=0)
    if s("40") > s["38"]:
        raise ValueError(f"{p} line 40 cannot be more than the overpayment.")
    s.total("39", "38 -40")
    s.total("41", "29 42 42a -37", least=0)
    return {**s, **({"it2105_9": form2105} if form2105 else {}), **({"it112r": resident_credit} if it112r is not None else {})}


from taxora.state_ny_it201 import ENTRY_TABLES as _IT201_TABLES  # noqa: E402

ENTRY_TABLES = {**ENTRY_TABLES, "it2105_9": _IT201_TABLES["it2105_9"], "it112r": _IT201_TABLES["it112r"]}
