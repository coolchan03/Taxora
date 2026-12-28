"""2025 ordinary Schedule E review. Separate non-PTP activities after basis and at-risk review."""
from decimal import Decimal
from .diagnostics import refuse
from .form8582_allocation import allocate_8582
from .linked_k1 import calculate, BOX_MAP, _box
from .money import money
from .schedule_e import schedule_e_part1, schedule_e_total

ZERO = Decimal("0.00")


def need(ok, location, problem):
    if not ok:
        raise refuse("Schedule E", location, problem, "Review the activities, loss limits and source totals.")


def fmt(n):
    return format(n if n else ZERO, ".2f")


def build(data, status, year):
    required = {"reviewed","magi","lived_with_spouse","rentals","treatment"}
    need(year == 2025 and type(data) is dict and required <= data.keys()
         and not data.keys() - required - {"inventory","inventory_digest","nonlinked_portfolio"}
         and data["reviewed"] is True and type(data["lived_with_spouse"]) is bool,
         "Scope","Supply reviewed 2025 activity inputs and Form 8582 MAGI.")
    need(type(data["rentals"]) is list and type(data["treatment"]) is dict,
         "Activities","Use a rental list and a treatment map.")
    items, properties, controls, portfolio = {}, [], [], {}
    def add(name, mode, current, prior, source):
        need(name not in items and type(name) is str and name.strip()==name and name,
             "Activity","Require unique, nonblank activity IDs.")
        loss = money(prior)
        need(loss >= 0 and (mode != "nonpassive" or not loss),name,"Review prior suspended losses separately.")
        items[name] = dict(name=name,kind=mode,current=fmt(current),prior=fmt(loss),source=source)

    from .expanded_review import election, election_notes
    ledgers, asset_ids, bonus_choices = {}, set(), {}
    for prop in data["rentals"]:
        need(type(prop) is dict and set(prop)-{"assets"}=={"name","rents","expenses","prior","active_participation"}
             and type(prop["active_participation"]) is bool and type(prop["expenses"]) is dict,
             "Part I","One ordinary passive rental per record. Enter eligible expenses and prior losses.")
        base = {k:prop[k] for k in ("name","rents","expenses")}
        if "assets" in prop:
            from .fixed_asset_ledger import build_ledger
            assets = prop["assets"]
            need(type(assets) is list and assets and "18" not in base["expenses"]
                 and 18 not in base["expenses"], "18", "Choose asset detail or manual depreciation.")
            for asset in assets:
                need(type(asset) is dict and type(asset.get("asset_id")) is str
                     and asset["asset_id"].strip() and asset["asset_id"] not in asset_ids
                     and asset.get("activity") == prop["name"] and asset.get("depreciation_reviewed") is True
                     and not set(asset) & {"disposed","proceeds","listed_property","section_179"},
                     "18", "Use unique reviewed rental assets without sales, listed property or section 179.")
                asset_ids.add(asset["asset_id"])
            rows = [{k:v for k,v in a.items() if k != "depreciation_reviewed"} for a in assets]
            ledger = build_ledger([election(row, bonus_choices) for row in rows], tax_year=year)
            ledgers[prop["name"]] = ledger
            totals = ledger["totals"]
            expense = money(totals["current_macrs"]) + money(totals["special_allowance"])
            base["expenses"] = {**base["expenses"], "18": fmt(expense)}
        calc = schedule_e_part1([dict(base,line22="0")])["properties"][0]
        add(prop["name"],"rental" if prop["active_participation"] else "other",
            money(calc["line21"]),prop["prior"],"property")
        properties.append(base)

    choices = dict(data["treatment"])
    if "inventory" in data:
        need("inventory_digest" in data and "nonlinked_portfolio" in data,"K-1","Supply digest and nonlinked income controls.")
        stock = calculate(data["inventory"], data["inventory_digest"])
        need(stock["filing_status"] == status and stock["component_reconciled"],"K-1","Filing status or issuer controls differ.")
        totals = stock["source_income_totals"]
        nonlinked = data["nonlinked_portfolio"]
        need(type(nonlinked) is dict and set(nonlinked)=={"2b","3a","3b"} and
             all(money(v)>=0 for v in nonlinked.values()) and money(nonlinked["3a"])<=money(nonlinked["3b"]),
             "Portfolio","Supply taxable non-K-1 controls for 2b, 3a and 3b.")
        for line, key in (("2b","interest"),("3a","qualified_dividends"),("3b","ordinary_dividends")):
            portfolio[line] = fmt(money(nonlinked[line])+money(totals[key]))
        for entry in stock["entries"]:
            doc, form = entry["document_id"], entry["form"]
            need(not entry["statement_refs"] and not entry["provenance"]["unhandled_issuer_items"],
                 doc,"Resolve supplemental issuer items before using this limited path.")
            mapped = {_box(form,BOX_MAP[form][k]) for k in ("interest","ordinary_dividends","qualified_dividends")}
            for field in entry["lines"]:
                box = field["box"]
                value = money(field["amount"])
                key = doc+"/"+box
                if box in mapped:
                    continue
                if not value and key not in choices:
                    continue
                need(box in ("1","2","3"),key,"Separately stated amount requires unsupported recipient treatment.")
                choice = choices.pop(key,None)
                need(type(choice) is dict and set(choice)=={"mode","prior","basis_at_risk_reviewed"}
                     and choice["basis_at_risk_reviewed"] is True, key,"Confirm basis and at-risk limits before passive limits.")
                mode = choice["mode"]
                need(mode=="other" or (box=="1" and mode=="nonpassive") or (box=="2" and mode=="rental"),
                     key,"Check participation and eligibility for the rental allowance.")
                add(key,mode,value,choice["prior"],form)
                controls.append({"document":doc,"owner":entry["owner_id"],"box":box,"amount":fmt(value),
                                 "source":field["evidence_id"],"revision":entry["provenance"]["issuer_revision_id"]})
    else:
        need("inventory_digest" not in data and "nonlinked_portfolio" not in data,
             "K-1","No inventory supplied for these controls.")
    need(not choices and (items or portfolio),"Activities","Unknown treatment key or empty workpaper.")
    passive = [dict(x,form="Schedule E") for x in items.values() if x["kind"]!="nonpassive"]
    calc = allocate_8582(filing_status=status,magi=data["magi"],activities=passive,
                         lived_with_spouse=data["lived_with_spouse"]) if passive else None
    blocked = {r["name"]:money(r["col_b"]) for r in calc["part8"]} if calc else {}
    partners, closing = [], {}
    for key, item in items.items():
        net = money(item["current"])
        loss = max(-net,ZERO)+money(item["prior"])
        held = blocked.get(key,ZERO)
        need(0 <= held <= loss,key,"Allocated suspended amount exceeds available loss.")
        item.update(allowed=fmt(loss-held),suspended=fmt(held))
        if held:
            closing[key]=fmt(held)
        if item["source"] != "property":
            prefix = "nonpassive" if item["kind"]=="nonpassive" else "passive"
            partners.append({"name":key,prefix+"_income":fmt(max(net,ZERO)),
                             prefix+("_loss" if prefix=="nonpassive" else "_loss_allowed"):fmt(held-loss)})
    for prop in properties:
        item = items[prop["name"]]
        prop.update(prior_unallowed=item["prior"],line22=item["allowed"])
    part1 = schedule_e_part1(properties)
    summary = schedule_e_total(part1=part1,partnerships=partners,estates_trusts=[])
    return {"asset_ledgers":ledgers,"bonus_choices":election_notes(bonus_choices),"property_inputs":properties,"part1":part1,"part2":partners,"summary":summary,"activities":items,"portfolio":portfolio,
            "form8582":calc,"carryforward_candidates":closing,"sources":controls,"can_file":False}
