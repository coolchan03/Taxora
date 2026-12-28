"""Wisconsin 2025 Form 4 (corporation) with Schedules 4V and 4W, Form 5S (tax-option S corporation) and Form 3 (partnership), with their
entity-level tax schedules 5S-ET and 3-ET.

Sources (pinned in data/wi-2025-sources-sha256.json): the 2025 forms, schedules and instructions named above from revenue.wi.gov.
  Corporations pay 7.9% of apportioned income after loss carryforwards. Economic development surcharge when gross receipts are $4,000,000 or
  more: Form 4, 3% of gross tax; Form 5S, 0.2% of Wisconsin income; at least $25 and at most $9,800.
  Form 5S: 7.9% of government interest and of net built-in gains; both pass-through returns may elect a 7.9% entity-level tax.
  Percentages keep four decimals of a percent, as the instructions say.
Readings: line 7 of Form 5S is Schedule Q plus Schedule 5S-ET. Schedule 5K line 19 and 3K line 23 are the income lines less the deduction lines;
  items of the "other items" line that change income are not added.
Refused: unreviewed input, reserved lines, a loss carryforward above income, a credit to 2026 above the overpayment, entity-level amounts without
  the election, separate accounting.
Entered, not computed: apportionment schedule totals, Forms N, 4I, 4BL and U, credits (Schedules CR, MS, ET-OS), related entity schedules.
Not built: combined returns (Form 6), Schedules 5K-1 and 3K-1, PW-1, 1CNS, 1CNP. Forms 5S and 3 are posted as samples and are filed electronically.
"""
from decimal import Decimal

from taxora._state_lines import Sheet, ZERO, form_lines, nonneg, ratio, signed, whole
from taxora.entry_state_tables import grid
from taxora.release_scope import require_state_package
from .diagnostics import refuse

RATE, SURCHARGE_RATE, S_SURCHARGE_RATE = Decimal("0.079"), Decimal("0.03"), Decimal("0.002")
SURCHARGE_MINIMUM, SURCHARGE_MAXIMUM, SURCHARGE_RECEIPTS = Decimal(25), Decimal(9800), Decimal(4000000)
_S_INCOME = (("1", "Ordinary business income or loss"), ("2", "Net rental real estate income or loss"), ("3", "Other net rental income or loss"),
             ("4", "Interest"), ("5", "Ordinary dividends"), ("6", "Royalties"), ("7", "Net short-term capital gain or loss"),
             ("8", "Net long-term capital gain or loss"), ("9", "Net section 1231 gain or loss"))
_S_LINES = _S_INCOME + (("10", "Other income or loss"), ("11", "Section 179 deduction"), ("12a", "Contributions"), ("12b", "Investment interest expense"),
                        ("12c", "Section 59(e)(2) expenditures"), ("12d", "Other deductions"), ("16a", "Tax-exempt interest"),
                        ("16b", "Other tax-exempt income"), ("16c", "Nondeductible expenses"), ("16d", "Property distributions"),
                        ("16e", "Repayment of shareholder loans"), ("16f", "Foreign taxes"), ("17a", "Investment income"), ("17b", "Investment expenses"),
                        ("17c", "Dividends from earnings and profits"), ("17d", "Other items"))
_P_INCOME = (("1", "Ordinary business income or loss"), ("2", "Net rental real estate income or loss"), ("3", "Other net rental income or loss"),
             ("4a", "Guaranteed payments: services"), ("4b", "Guaranteed payments: capital"), ("5", "Interest"), ("6", "Ordinary dividends"),
             ("7", "Royalties"), ("8", "Net short-term capital gain or loss"), ("9", "Net long-term capital gain or loss"),
             ("10", "Net section 1231 gain or loss"))
_P_LINES = _P_INCOME + (("11", "Other income or loss"), ("12", "Section 179 deduction"), ("13a", "Cash contributions"), ("13b", "Noncash contributions"),
                        ("13c", "Investment interest expense"), ("13d", "Section 59(e)(2) expenditures"), ("13e", "Other deductions"),
                        ("18a", "Tax-exempt interest"), ("18b", "Other tax-exempt income"), ("18c", "Nondeductible expenses"),
                        ("19a", "Distributions of cash and securities"), ("19b", "Distributions of other property"), ("20a", "Investment income"),
                        ("20b", "Investment expenses"), ("20c", "Other items"), ("21", "Foreign taxes"))
_KC = (("b", "Federal amount"), ("c", "Adjustment"))
_EC = (("b", "Residents"), ("c", "Nonresidents"), ("d", "Entity-level adjustments"))
_CREDITS = "a Schedule; b Schedule; c Schedule; d Schedule; e Schedule; f Schedule; g Schedule; h Schedule".split("; ")


def _credit_lines(n, last):
    return "; ".join([f"{n}{c}" for c in _CREDITS] + [f"{n}i-{k} Tax paid to another state" for k in (1, 2, 3)] + [f"{n}j Wisconsin tax withheld", last])


def _deductions(first):
    return ((str(first), "Section 179 deduction"), (str(first + 1), "Investment interest expense"), (str(first + 2), "Section 59(e)(2) expenditures"),
            *((f"{first + 3}{c}", "Other deductions") for c in "abc"))


_ET_S = _S_INCOME + tuple((f"10{c}", "Other income or loss") for c in "abc") + _deductions(12)
_ET_P = _P_INCOME + tuple((f"11{c}", "Other income or loss") for c in "abc") + _deductions(13)
_MODS = ("1 State taxes; 2 Related entity expenses; 3 Expenses of nontaxable income; 4 Depreciation and amortization difference; 5 Basis of assets disposed of;"
         " 6a Business development credit; 6b Community rehabilitation credit; 6e Electronics zone credit; 6f College savings credit;"
         " 6g Enterprise zone jobs credit; 6i Manufacturing and agriculture credit; 6k Research credits; ")
ENTRY_TABLES = {
    "additions": form_lines("1 Municipal bond interest; 2 State taxes; 3 Related entity expenses; 4 Distributions of previously taxed income;"
                            " 5 Expenses of nontaxable income; 6 Depreciation and amortization difference; 7 Basis of assets disposed of;"
                            " 8a Business development credit; 8b Community rehabilitation credit; 8e Electronics zone credit; 8f College savings credit;"
                            " 8g Enterprise zone jobs credit; 8h Farmland preservation credit; 8j Manufacturing and agriculture credit; 8k Research credits;"
                            " 9 Insurance companies; " + "; ".join(f"10{c} Other addition" for c in "abcdefgh")),
    "subtractions": form_lines("1 Dividends; 2 Related entity expenses; 3 Income from related entities; 4 Subpart F and 965(a) income; 5 GILTI;"
                               " 6 Gross-up of foreign dividends; 7 Nontaxable income; 8 Foreign taxes; 9 Cost depletion; 10 Depreciation and amortization;"
                               " 11 Basis of assets disposed of; 12 Federal credits; 13 Federal research credit expenses; 14 Financial institution loans; "
                               + "; ".join(f"15{c} Other subtraction" for c in "abcdefgh") + "; 16 Life insurance operations"),
    "company_totals": form_lines("37 Total gross receipts; 38 Total assets; 39 Wisconsin tangible property; 40 Total tangible property;"
                                 " 41 Wisconsin payroll; 42 Total payroll"),
    "s_company_totals": form_lines("g1 Wisconsin property; g2 Total property; h1 Wisconsin payroll; h2 Total payroll; 23 Total gross receipts; 24 Total assets;"
                                   " 25 Withholding paid for nonresident shareholders"),
    "p_company_totals": form_lines("13 Wisconsin property; 14 Total property; 15 Wisconsin payroll; 16 Total payroll"),
    "schedule_5k": grid(_S_LINES, *_KC), "schedule_3k": grid(_P_LINES, *_KC),
    "schedule_5k_other": form_lines(_credit_lines(13, "15a Post-1986 depreciation adjustment") + "; 15b Adjusted gain or loss; 15c Depletion;"
                                    " 15d Oil and gas gross income; 15e Oil and gas deductions; 15f Other AMT items; 18a Related entity expense added back;"
                                    " 18b Related entity expense allowed; 20 Gross income"),
    "schedule_3k_other": form_lines(_credit_lines(15, "14 Net earnings from self-employment") + "; 17a Post-1986 depreciation adjustment;"
                                    " 17b Adjusted gain or loss; 17c Depletion; 17d Oil and gas gross income; 17e Oil and gas deductions; 17f Other AMT items;"
                                    " 22a Related entity expense added back; 22b Related entity expense allowed; 24 Gross income"),
    "s_modifications": form_lines(_MODS + "7 Built-in gains tax adjustment; 8 Federal capital gains and passive income taxes; 9a Other; 9b Other; 9c Other;"
                                  " 11 Related entity expenses subtracted; 12 Income from related entities; 13 Depreciation and amortization;"
                                  " 14 Basis of assets disposed of; 15 Built-in gains tax adjustment; 16 Federal wage credits;"
                                  " 17 Federal research credit expenses; 18 Commercial loans; 19a Other; 19b Other; 19c Other"),
    "p_modifications": form_lines(_MODS + "7a Other; 7b Other; 7c Other; 9 Related entity expenses subtracted; 10 Income from related entities;"
                                  " 11 Depreciation and amortization; 12 Basis of assets disposed of; 13 Federal wage credits;"
                                  " 14 Federal research credit expenses; 15a Other; 15b Other; 15c Other"),
    "adjustments_account": grid((("1", "Beginning balance"), ("2", "Ordinary income"), ("3", "Other additions"), ("4", "Loss"), ("5", "Other reductions"),
                                 ("7", "Distributions")), ("a", "Accumulated adjustments account"), ("b", "Other adjustments account")),
    "s_entity_items": grid(_ET_S, *_EC), "p_entity_items": grid(_ET_P, *_EC)}
ENTRY_CAPTIONS = {"additions": "Schedule 4V additions", "subtractions": "Schedule 4W subtractions", "s_entity_items": "Schedule 5S-ET",
                  "p_entity_items": "Schedule 3-ET", "schedule_5k": "Schedule 5K pro rata share items", "schedule_3k": "Schedule 3K distributive share items",
                  "s_modifications": "Part IV additions and subtractions", "p_modifications": "Part III additions and subtractions",
                  "adjustments_account": "Schedule 5M adjustments accounts", "other_state_credit": "Credit for tax paid to another state (Schedule ET-OS)"}


def _share(p, wisconsin, total):
    wi, all_ = nonneg(p, "apportionment", wisconsin), nonneg(p, "apportionment", total)
    if wi > all_:
        raise refuse('State WI Business', 'n/a', f"{p}: the Wisconsin amount cannot be more than the total.", f"{p}: the Wisconsin amount cannot be more than the total.")
    return wi, all_, ratio(wi, all_, 6) if all_ else Decimal(1)


def _balance(p, s, tax, paid, due, over, credit, credit_to_2026):
    s[due], s[over] = max(tax - paid, ZERO), max(paid - tax, ZERO)
    s[credit] = nonneg(p, "credit to 2026", credit_to_2026)
    if s[credit] > s[over]:
        raise refuse('State WI Business', 'n/a', f"{p}: the credit to 2026 cannot be more than the overpayment.", f"{p}: the credit to 2026 cannot be more than the overpayment.")
    s[str(int(credit) + 1)] = s[over] - s[credit]


def _surcharge(receipts, amount):
    if receipts < SURCHARGE_RECEIPTS:
        return ZERO
    return min(max(whole(amount), SURCHARGE_MINIMUM), SURCHARGE_MAXIMUM)


def _entity(p, table, lines, elected, credit):
    """Schedules 5S-ET and 3-ET; `lines` are their typed lines. The last income group is x a-c, then deductions."""
    if not elected:
        if table or nonneg(p, "credit", credit):
            raise refuse('State WI Business', 'n/a', f"{p}: entity-level items need the election.", f"{p}: entity-level items need the election.")
        return None
    s, names = Sheet(p), [n for n, _ in lines]
    first = int(next(n for n, t in lines if t.startswith("Section 179")))      # 12 on 5S-ET, 13 on 3-ET
    s.columns(table, dict.fromkeys(names, "bcd"), losses=names)
    for n in names:
        if any(f"{n}{c}" in s for c in "bcd"):
            s[n + "e"] = sum((s(n + c) for c in "bcd"), ZERO)
    income = [n for n in names if int(n.rstrip("abc")) < first]
    for c in "bcde":
        if "4a" in names:
            s["4c" + c] = s("4a" + c) + s("4b" + c)
        s[f"{first - 1}{c}"] = sum((s(n + c) for n in income), ZERO)
        s[f"{first + 4}{c}"] = sum((s(n + c) for n in names if n not in income), ZERO)
    t = first + 5
    s[str(t)] = s[f"{first - 1}e"] - s[f"{first + 4}e"]
    s[str(t + 1)], s[str(t + 2)] = whole(max(s[str(t)], ZERO) * RATE), nonneg(p, "credit", credit)
    s[str(t + 3)] = max(s[str(t + 1)] - s[str(t + 2)], ZERO)
    return dict(s), s[str(t + 3)]


def _shares(p, table, other, lines, positive_other, first_deduction, result, extra=None):
    """Schedules 5K and 3K; `result` is the income line."""
    k = Sheet(p, "k")
    names = [n for n, _ in lines]
    k.columns(table, dict.fromkeys(names, "bc"), losses=names)
    if extra:
        for c in "bc":
            if any(f"k{n}{c}" in k for n in extra[1]):
                k[f"k{extra[0]}{c}"] = sum((k(n + c) for n in extra[1]), ZERO)
        names = names + [extra[0]]
    for n in names:
        if f"k{n}b" in k or f"k{n}c" in k:
            k[f"k{n}d"] = k(n + "b") + k(n + "c")
    at = [n for n, _ in lines]
    cut = at.index(first_deduction)
    end = at.index("16a" if "16a" in at else "18a")
    for c in "bd":
        k[f"k{result}{c}"] = sum((k(n + c) for n in at[:cut]), ZERO) - sum((k(n + c) for n in at[cut:end]), ZERO)
    k.typed(other, positive_other, " ".join(str(n) for n in other or () if n in ("14", "15a", "15b", "15c", "15f", "17a", "17b", "17c", "17f")
                                            and n not in positive_other.split()), label="Schedule K line")
    return k


def _mods(p, table, pairs):
    """Additions and subtractions of the pass-through returns; `pairs` are their total formulas."""
    m = Sheet(p, "m")
    m.typed(table, pairs["typed"], label="modification line")
    for line, terms in pairs["totals"]:
        m.total(line, terms)
    return m


def compute_wi4(*, federal_income="0", additions=None, subtractions=None, nonapportionable_income="0", receipts_wisconsin=0, receipts_everywhere=0,
                wisconsin_nonapportionable_income="0", insurance_loss_adjustment=0, loss_carryforward=0, insurance_tax_adjustment=0, credits=0,
                company_totals=None, endangered_resources=0, veterans_trust=0, estimated_payments=0, withholding=0, refundable_credits=0,
                previously_paid=0, previously_refunded=0, interest_and_penalty=0, credit_to_2026=0, reviewed=False):
    require_state_package("WI")
    p = "Wisconsin Form 4"
    if not reviewed:
        raise refuse('State WI Business', 'n/a', f"{p} input must be reviewed.", f"{p} input must be reviewed.")
    letters = "a b c d e f g h".split()
    v = Sheet(p + " Schedule 4V").typed(additions, "1 2 3 4 5 7 8a 8b 8e 8f 8g 8h 8j 8k 9 " + " ".join("10" + c for c in letters), "6", label="addition line")
    v.total("8l", "8a 8b 8e 8f 8g 8h 8j 8k")
    v.total("10i", " ".join("10" + c for c in letters))
    v.total("11", "1:7 8l 9 10i")
    w = Sheet(p + " Schedule 4W").typed(subtractions, "1 2 3 4 5 6 7 8 9 10 11 12 13 14 16 " + " ".join("15" + c for c in letters), label="subtraction line")
    w.total("15i", " ".join("15" + c for c in letters))
    w.total("17", "1:14 15i 16")
    s = Sheet(p)
    s["1"], s["2"], s["4"], s["6"] = signed(federal_income), v["11"], w["17"], signed(nonapportionable_income)
    s.total("3", "1 2")
    s.total("5", "3 -4")
    s.total("7", "5 -6")
    s["43"], s["44"], share = _share(p, receipts_wisconsin, receipts_everywhere)
    s["8"], s["9"] = share * 100, whole(s["7"] * share)
    s["10"] = signed(wisconsin_nonapportionable_income)
    s.total("11", "9 10")
    s["12"] = nonneg(p, "line 12", insurance_loss_adjustment)
    if s["12"] and s["11"] >= 0:
        raise refuse('State WI Business', '12', f"{p} line 12 applies only to a loss on line 11.", f"{p} line 12 applies only to a loss on line 11.")
    s.total("13", "11 12")
    s["14"] = nonneg(p, "line 14", loss_carryforward)
    if s["14"] > max(s["13"], ZERO):
        raise refuse('State WI Business', '14', f"{p} line 14 cannot be more than the income on line 13.", f"{p} line 14 cannot be more than the income on line 13.")
    s.total("15", "13 -14")
    s["16"], s["17"] = whole(max(s["15"], ZERO) * RATE), nonneg(p, "line 17", insurance_tax_adjustment)
    if s["17"] > s["16"]:
        raise refuse('State WI Business', '17', f"{p} line 17 cannot be more than the tax.", f"{p} line 17 cannot be more than the tax.")
    s.total("18", "16 -17")
    s["19"] = nonneg(p, "line 19", credits)
    s.total("20", "18 -19", least=0)
    s.typed(company_totals, "37 38 39 40 41 42")
    s["21"] = _surcharge(s("37"), s["18"] * SURCHARGE_RATE)
    for line, amount in (("22", endangered_resources), ("23", veterans_trust), ("25", estimated_payments), ("26", withholding), ("27", refundable_credits),
                         ("28", previously_paid), ("30", previously_refunded), ("32", interest_and_penalty)):
        s[line] = nonneg(p, "line " + line, amount)
    s.total("24", "20:23")
    s.total("29", "25:28")
    s.total("31", "29 -30")
    _balance(p, s, s["24"] + s["32"], s["31"], "33", "34", "35", credit_to_2026)
    return {**s, "schedule_4v": dict(v), "schedule_4w": dict(w)}


def compute_wi5s(*, government_interest=0, receipts_wisconsin=0, receipts_everywhere=0, sales_tax_credit=0, built_in_gain=0, income_before_apportionment="0",
                 built_in_loss_carryforward=0, entity_level_election=False, s_entity_items=None, other_state_credit=0, nonapportionable_income="0",
                 s_company_totals=None, endangered_resources=0, veterans_trust=0, estimated_payments=0, withholding=0, previously_paid=0,
                 entity_level_job_credits=0, previously_refunded=0, interest_and_penalty=0, credit_to_2026=0, schedule_5k=None, schedule_5k_other=None,
                 s_modifications=None, adjustments_account=None, reviewed=False):
    require_state_package("WI")
    p = "Wisconsin Form 5S"
    if not reviewed:
        raise refuse('State WI Business', 'n/a', f"{p} input must be reviewed.", f"{p} input must be reviewed.")
    k = _shares(p + " Schedule 5K", schedule_5k, schedule_5k_other, _S_LINES,
                "13a 13b 13c 13d 13e 13f 13g 13h 13i-1 13i-2 13i-3 13j 15d 15e 18a 18b 20", "11", "19")
    s = Sheet(p)
    s.typed(s_company_totals, "g1 g2 h1 h2 23 24 25")
    _, _, share = _share(p, receipts_wisconsin, receipts_everywhere)
    s["1"], s["2"] = nonneg(p, "line 1", government_interest), share * 100
    s["3"] = whole(s["1"] * share)
    s["4"], s["5"] = whole(s["3"] * RATE), nonneg(p, "line 5", sales_tax_credit)
    s.total("6", "4 -5", least=0)
    s["q1"], s["q2"] = nonneg(p, "Schedule Q line 1", built_in_gain), signed(income_before_apportionment)
    s["q3"], s["q4"] = max(min(s["q1"], s["q2"]), ZERO), s["2"]
    s["q5"], s["q6"] = whole(s["q3"] * share), nonneg(p, "Schedule Q line 6", built_in_loss_carryforward)
    s["q7"] = max(s["q5"] - s["q6"], ZERO)
    s["q8"] = whole(s["q7"] * RATE)
    entity = _entity(p + " Schedule 5S-ET", s_entity_items, _ET_S, entity_level_election, other_state_credit)
    s["7"] = s["q8"] + (entity[1] if entity else ZERO)
    s["s1"], s["s2"], s["s4"] = k["k19d"], s["2"], signed(nonapportionable_income)
    s["s3"] = whole(s["s1"] * share)
    s["s5"] = s["s3"] + s["s4"]
    s["s6"] = s["8"] = _surcharge(s("23"), max(s["s5"], ZERO) * S_SURCHARGE_RATE)
    for line, amount in (("9", endangered_resources), ("10", veterans_trust), ("12", estimated_payments), ("13", withholding), ("14", previously_paid),
                         ("16", previously_refunded), ("18", interest_and_penalty)):
        s[line] = nonneg(p, "line " + line, amount)
    s.total("11", "6:10")
    s["15"] = s["12"] + s["13"] + s["14"] + nonneg(p, "job credits", entity_level_job_credits)
    s.total("17", "15 -16")
    _balance(p, s, s["11"] + s["18"], s["17"], "19", "20", "21", credit_to_2026)
    m = _mods(p + " Part IV", s_modifications, {
        "typed": "1 2 3 4 5 6a 6b 6e 6f 6g 6i 6k 7 8 9a 9b 9c 11 12 13 14 15 16 17 18 19a 19b 19c",
        "totals": (("6l", "6a 6b 6e 6f 6g 6i 6k"), ("9d", "9a 9b 9c"), ("10", "1:5 6l 7 8 9d"), ("19d", "19a 19b 19c"), ("20", "11:18 19d"), ("21", "10 -20"))})
    a = Sheet(p + " Schedule 5M", "a").columns(adjustments_account, {"1": "ab", "2": "a", "3": "ab", "4": "a", "5": "ab", "7": "ab"}, losses=("1",))
    for c in "ab" if adjustments_account else "":
        a["a6" + c] = a("1" + c) + a("2" + c) + a("3" + c) - a("4" + c) - a("5" + c)
        a["a8" + c] = a["a6" + c] - a("7" + c)
    out = {**s, **k, **m, **a}
    if entity:
        out["schedule_5set"] = entity[0]
    return out


def compute_wi3(*, entity_level_election=False, p_entity_items=None, other_state_credit=0, receipts_wisconsin=0, receipts_everywhere=0,
                p_company_totals=None, withholding=0, estimated_payments=0, previously_paid=0, entity_level_job_credits=0, previously_refunded=0,
                interest_and_penalty=0, credit_to_2026=0, schedule_3k=None, schedule_3k_other=None, p_modifications=None, reviewed=False):
    require_state_package("WI")
    p = "Wisconsin Form 3"
    if not reviewed:
        raise refuse('State WI Business', 'n/a', f"{p} input must be reviewed.", f"{p} input must be reviewed.")
    k = _shares(p + " Schedule 3K", schedule_3k, schedule_3k_other, _P_LINES,
                "15a 15b 15c 15d 15e 15f 15g 15h 15i-1 15i-2 15i-3 15j 17d 17e 22a 22b 24", "12", "23", extra=("4c", ("4a", "4b")))
    s = Sheet(p)
    entity = _entity(p + " Schedule 3-ET", p_entity_items, _ET_P, entity_level_election, other_state_credit)
    s["1"] = entity[1] if entity else ZERO
    for line, amount in (("2", previously_refunded), ("3", interest_and_penalty), ("5", withholding), ("6", estimated_payments), ("7", previously_paid)):
        s[line] = nonneg(p, "line " + line, amount)
    s.total("4", "1:3")
    s["8"] = s["5"] + s["6"] + s["7"] + nonneg(p, "job credits", entity_level_job_credits)
    _balance(p, s, s["4"], s["8"], "9", "10", "11", credit_to_2026)
    s.typed(p_company_totals, "13 14 15 16")
    s["17"], s["18"], share = _share(p, receipts_wisconsin, receipts_everywhere)
    s["19"] = share * 100
    m = _mods(p + " Part III", p_modifications, {
        "typed": "1 2 3 4 5 6a 6b 6e 6f 6g 6i 6k 7a 7b 7c 9 10 11 12 13 14 15a 15b 15c",
        "totals": (("6l", "6a 6b 6e 6f 6g 6i 6k"), ("7d", "7a 7b 7c"), ("8", "1:5 6l 7d"), ("15d", "15a 15b 15c"), ("16", "9:14 15d"), ("17", "8 -16"))})
    out = {**s, **k, **m}
    if entity:
        out["schedule_3et"] = entity[0]
    return out
