"""Additional 2025 review-only routes. See docs/EXPANDED_V7.md for scope."""
from datetime import date
from decimal import Decimal
from .money import amount, money
from .bonus_depreciation import special_allowance_rate, election_out_statement
from .diagnostics import refuse


def check(ok, field):
    if not ok:
        raise refuse("2025 review", field, "Outside reviewed scope or inconsistent source values.",
                     "Check the supplied facts and docs/EXPANDED_V7.md.")


def shape(row, keys):
    check(type(row) is dict and set(row) == set(keys.split()), keys)


def unsigned(raw):
    value = money(raw)
    check(value >= 0, "Negative amount")
    return value


def progressive(value, rows):
    floor, base, percent = next(row for row in reversed(rows) if value >= row[0])
    return money(amount(base + (value - floor) * percent / 100))


# 2025 1041 ordinary schedule and 706 instructions Table A.
TRUST = [(0,0,10),(3150,315,24),(11450,2307,35),(15650,3777,37)]
TRANSFER = [(0,0,18),(10000,1800,20),(20000,3800,22),(40000,8200,24),
            (60000,13000,26),(80000,18200,28),(100000,23800,30),(150000,38800,32),
            (250000,70800,34),(500000,155800,37),(750000,248300,39),(1000000,345800,40)]


def ordinary_tax(data):
    from .supplement_review import fiduciary
    shape(data, "interest_case ordinary_only")
    check(data["ordinary_only"] is True, "Ordinary fiduciary income")
    result = fiduciary(data["interest_case"])
    taxable = max(money(0), result["1041"]["23"])
    result["Schedule G"] = {"1a": progressive(taxable, TRUST)}
    return result


def estate_tax(data):
    from .supplement_review import estate
    shape(data, "base gift_tax_payable")
    result = estate(data["base"])
    part = result["II"]
    part["6"] = progressive(part["5"], TRANSFER)
    part["7"] = unsigned(data["gift_tax_payable"])
    check(part["7"] <= part["6"], "Gift tax payable exceeds tentative tax")
    part["8"] = part["6"] - part["7"]
    return result


def credits(data):
    from .supplement_review import limitation
    shape(data, "18 20 categories")
    worldwide, tax = unsigned(data["18"]), unsigned(data["20"])
    categories = data["categories"]
    targets = {"branch":"26","passive":"27","general":"28"}
    check(type(categories) is dict and categories and categories.keys() <= targets.keys(),
          "1116 category")
    out, summary, seen = {}, {}, set()
    for category, case in categories.items():
        shape(case, "sources carry reduction")
        rows = case["sources"]
        check(type(rows) is list and rows, "Foreign sources")
        gross = expense = paid = money(0)
        by_country = {}
        for row in rows:
            shape(row, "id country gross deductions tax")
            key, country = row["id"], row["country"]
            check(type(key) is str and key.strip() == key and key and key not in seen, "Source ID")
            seen.add(key)
            check(type(country) is str and country.isascii() and country.isalpha()
                  and country.isupper() and len(country)==2 and country != "US", "Country")
            income, costs, taxes = map(unsigned, (row["gross"],row["deductions"],row["tax"]))
            check(income >= costs, "Foreign losses require separate review")
            gross += income
            expense += costs
            paid += taxes
            totals = by_country.setdefault(country, dict.fromkeys(("1a","6","7","8"),money(0)))
            for line, value in zip(("1a","6","7","8"),(income,costs,income-costs,taxes)):
                totals[line] += value
        carry, reduction = unsigned(case["carry"]), unsigned(case["reduction"])
        available = paid + carry - reduction
        check(available >= 0 and gross > expense, "1116 adjusted tax and income")
        part = limitation({"14":amount(available),"15":amount(gross-expense),
                           "18":amount(worldwide),"20":amount(tax)})["1116 III"]
        part.update({"9":paid,"10":carry,"11":paid+carry,"12":-reduction,"13":money(0)})
        out[category] = {"countries":by_country,"III":part}
        summary[targets[category]] = part["24"]
    summary["32"] = sum(summary.values())
    summary["33"] = min(summary["32"],tax)
    summary["34"] = money(0)
    summary["35"] = summary["33"]
    out["IV"] = summary
    return out


# Bilateral wage agreements. No inference for an absent pair.
PAIRS = set()
for _home, _others in {
    "PA":"IN MD NJ OH VA WV", "IL":"IA KY MI WI", "WI":"IN KY MI",
    "MI":"IN KY MN OH", "IN":"KY OH", "OH":"KY WV", "KY":"VA WV",
    "MN":"ND", "ND":"MT", "MD":"DC VA WV", "VA":"DC WV"
}.items():
    for _other in _others.split():
        PAIRS.update(((_home,_other),(_other,_home)))


def covered_wages(data):
    shape(data, "resident full_year ordinary_wages_only taxed_at_home jobs")
    home, jobs = data["resident"], data["jobs"]
    check(all(data[k] is True for k in ("full_year","ordinary_wages_only","taxed_at_home")),
          "Full-year ordinary employee only")
    check(type(jobs) is dict and jobs and all(k.strip() for k in jobs), "Unique job IDs")
    work, presence = {}, {}
    for job in jobs.values():
        shape(job, "state wages withheld days_in_state daily_commute eligible_reviewed")
        state, days = job["state"], job["days_in_state"]
        check((home,state) in PAIRS and job["eligible_reviewed"] is True, "Agreement and eligibility")
        check(type(days) is int and 0 < days <= 183 and presence.setdefault(state,days) == days,
              "Total annual presence per state, limited-presence scope")
        check(type(job["daily_commute"]) is bool, "Commuter flag")
        if "VA" in (home,state) and ("KY" in (home,state) or "DC" in (home,state)):
            check(job["daily_commute"], "Daily commute")
        row = work.setdefault(state, {"resident wages":money(0),"covered work state wages":money(0),
                                      "withheld for separate review":money(0)})
        row["resident wages"] += unsigned(job["wages"])
        row["withheld for separate review"] += unsigned(job["withheld"])
    return {"resident":home,"work states":work,"total resident wages":sum(r["resident wages"] for r in work.values())}


def election(asset, choices):
    """Calculate allowance on full-business-use GDS tangible property."""
    if "bonus_election" not in asset:
        return asset
    row = dict(asset)
    choice = row.pop("bonus_election")
    shape(choice, "acquired method eligible_reviewed")
    mode = choice["method"]
    years = row.get("recovery_years")
    check(type(years) is int and years in (3,5,7,10,15,20)
          and row.get("method","GDS")=="GDS" and row.get("business_use_percent",100)==100
          and not set(row) & {"special_allowance","prior_depreciation","property_kind"}
          and choice["eligible_reviewed"] is True and mode in ("standard","transition","out"),
          "Reviewed first-year GDS personal property")
    service = date.fromisoformat(row["placed_in_service"])
    acquired = date.fromisoformat(choice["acquired"])
    check(service.year==2025 and date(2017,9,27) < acquired <= service, "Acquisition date")
    check(mode != "transition" or acquired > date(2025,1,19), "Transition date")
    check(choices.setdefault(years,mode)==mode, "Conflicting recovery class elections")
    result = special_allowance_rate(kind="macrs_tangible", acquired=("after_jan19_2025" if acquired > date(2025,1,19) else "before_jan20_2025"),
                                    recovery_period=years, elect_40_percent=mode=="transition",
                                    elected_out=mode=="out")
    row["special_allowance"] = amount(unsigned(row["cost"]) * Decimal(result["rate"]))
    return row


def election_notes(choices):
    return {str(y): election_out_statement(2025, f"{y}-year property") if mode=="out" else mode
            for y,mode in choices.items()}


def foreign_portfolio(data):
    """Tie foreign passive-source controls to independently reviewed K-1 candidates."""
    from .owner_review import review_issuer
    shape(data, "issuer allocation_digest countries")
    issuer = review_issuer(data["issuer"], data["allocation_digest"])
    check(issuer["status"]=="review", "Unresolved issuer items")
    countries = data["countries"]
    check(type(countries) is dict and countries, "Source countries")
    keys = ("5","6a","6b") if issuer["form"]=="1065" else ("4","5a","5b")
    limits, shares, totals = {}, {}, {}
    for owner, record in issuer["owners"].items():
        boxes = {row["box"]:money(row["amount"]) for row in record["lines"]}
        interest, dividends, qualified = (boxes[k] for k in keys)
        limits[owner] = {"6":interest,"7":dividends-qualified,"8":qualified}
        shares[owner] = {}
    for code, block in countries.items():
        check(len(code)==2 and code.isascii() and code.isupper() and code.isalpha()
              and code!="US", "Foreign country")
        shape(block, "K2 K3")
        shape(block["K2"], "6 7 8")
        check(type(block["K3"]) is dict and block["K3"].keys()==shares.keys(), "Owner roster")
        totals[code] = {k:unsigned(v) for k,v in block["K2"].items()}
        for owner, values in block["K3"].items():
            shape(values, "6 7 8")
            shares[owner][code] = {k:unsigned(v) for k,v in values.items()}
            for line, value in shares[owner][code].items():
                limits[owner][line] -= value
                check(limits[owner][line]>=0, "K-3 country sum exceeds K-1 source")
        for line, total in totals[code].items():
            check(sum(v[code][line] for v in shares.values())==total, "K-2 / K-3 line "+line)
    return {"issuer":issuer["issuer"],"entity":issuer["form"],"K2":totals,
            "K3":shares,"remaining K1 controls":limits}
