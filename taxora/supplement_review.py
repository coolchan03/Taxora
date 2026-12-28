"""2025 supplementary workpapers. Inputs are reviewed amounts, never filing authority."""
from decimal import Decimal, localcontext
from .diagnostics import refuse
from .expanded_review import ordinary_tax, estate_tax, credits, covered_wages, foreign_portfolio
from .money import money, amount, arithmetic_context

ZERO = Decimal("0.00")


def require(condition, field):
    if not condition:
        raise refuse("Supplement", field, "Incomplete or inconsistent review inputs.",
                     "Check the specified control against the 2025 source and the example.")


def fields(data, names):
    require(type(data) is dict and set(data) == set(names.split()), names)


def positive(v):
    value = money(v)
    require(value >= 0, "Unsigned amount")
    return value


def amounts(data, names):
    fields(data, names)
    return {k: positive(v) for k, v in data.items()}


def fiduciary(data):
    """Taxable interest only, no exempt amounts, capital gains or other adjustments."""
    fields(data, "interest deductions required additional exemption beneficiaries")
    d = amounts(data["deductions"], "10 11 12 13 14 15a")
    b = amounts({"9": data["required"], "10": data["additional"]}, "9 10")
    d["1"] = d["9"] = positive(data["interest"])
    d["16"] = sum(d[k] for k in "10 11 12 13 14 15a".split())
    d["17"] = d["9"] - d["16"]
    require(d["17"] >= 0, "Loss and carryover review")
    b["1"] = b["7"] = b["14"] = d["17"]
    b["11"] = b["13"] = b["9"] + b["10"]
    d["18"] = b["15"] = min(b["13"], b["14"])
    d["21"] = positive(data["exemption"])
    d["22"] = d["18"] + d["21"]
    d["23"] = d["17"] - d["22"]
    controls = data["beneficiaries"]
    require(type(controls) is dict and all(k.strip() for k in controls), "Beneficiary IDs")
    boxes = {k: {"1": positive(v)} for k, v in controls.items()}
    require(sum(row["1"] for row in boxes.values()) == d["18"], "K-1 interest vs Schedule B 15")
    return {"1041": d, "Schedule B": b, "K-1 controls": boxes}


def estate(data):
    fields(data, "V death_taxes adjusted_gifts")
    v = amounts(data["V"], "1 2 3 4 5 6 7 8 9 10 12 14 15 16 18 19 20 21 22 23")
    v["11"] = sum(v[str(i)] for i in range(1, 11))
    v["13"] = v["11"] - v["12"]
    v["17"] = sum(v[str(i)] for i in range(14, 17))
    require(v["18"] <= v["17"], "V 18 allowable expenses")
    v["24"] = sum(v[str(i)] for i in range(18, 24))
    p = {"1": v["13"], "2": v["24"], "3b": positive(data["death_taxes"]),
         "4": positive(data["adjusted_gifts"])}
    p["3a"] = p["1"] - p["2"]
    p["3c"] = p["3a"] - p["3b"]
    require(p["3c"] >= 0, "706 negative estate requires review")
    p["5"] = p["3c"] + p["4"]
    return {"V": v, "II": p}


def nonprofit(data):
    fields(data, "I VIII12 IX25 opening_net other_changes")
    p = {k: money(v) for k,v in data["I"].items()}
    fields(p, "8 9 10 11 13 14 15 16a 17 20 21")
    x = amounts(data["IX25"], "A B C D")
    require(x["A"] == x["B"] + x["C"] + x["D"], "IX 25 functional expenses")
    p["12"] = sum(p[str(i)] for i in range(8, 12))
    p["16b"] = x["D"]
    p["18"] = sum(p[k] for k in "13 14 15 16a 17".split())
    require(p["12"] == money(data["VIII12"]) and p["18"] == x["A"], "VIII / IX vs Part I")
    p["19"] = p["12"] - p["18"]
    p["22"] = p["20"] - p["21"]
    closing = money(data["opening_net"]) + p["19"] + money(data["other_changes"])
    require(closing == p["22"], "Net assets vs Part XI")
    return {"I": p, "IX25": x, "closing_net": closing}


def foreign(data):
    """1065 Part II section 1 line 6 only. Reviewed country and owner sourcing."""
    from .owner_review import review_issuer
    fields(data, "country K2_interest K3_interest issuer allocation_digest")
    issuer = review_issuer(data["issuer"], data["allocation_digest"])
    require(issuer["form"] == "1065" and issuer["status"] == "review", "Reviewed partnership")
    require(set(issuer["owners"]) == set(data["K3_interest"]), "K-3 partner roster")
    code = data["country"]
    require(type(code) is str and len(code)==2 and code.isascii() and code.isalpha()
            and code.isupper() and code != "US", "Foreign country code")
    values = data["K3_interest"]
    require(type(values) is dict and values and all(k.strip() for k in values), "Partners")
    shares = {k: positive(v) for k,v in values.items()}
    for key, owner in issuer["owners"].items():
        interest = next(row["amount"] for row in owner["lines"] if row["box"] == "5")
        require(shares[key] <= money(interest), "K-3 exceeds owner box 5")
    total = positive(data["K2_interest"])
    require(sum(shares.values()) == total, "K-3 interest vs K-2")
    return {"country": code, "K-2 II.1.6 passive": total, "K-3 II.1.6 passive": shares}


def limitation(data):
    d = amounts(data, "14 15 18 20")
    require(d["18"] > 0, "1116 denominator")
    d["16"] = d["22"] = ZERO
    d["17"] = d["15"]
    d["19"] = min(Decimal(1), d["17"] / d["18"])
    d["21"] = d["23"] = Decimal(amount(d["20"] * d["19"]))
    d["24"] = min(d["14"], d["23"])
    return {"1116 III": d}


def local(data):
    from .state_mo_local import compute_st_louis_e1
    fields(data, "w2")
    rows = data["w2"]
    require(type(rows) is dict and 1 <= len(rows) <= 4, "St Louis resident W-2 count")
    args, withheld = {}, ZERO
    for suffix, (key, row) in zip("abcd", rows.items()):
        require(key.strip(), "Document ID")
        r = amounts(row, "wages box19")
        args[f"line_1{suffix}_wages_of_w2_{suffix}"] = amount(r["wages"])
        withheld += r["box19"]
    return {"St Louis E-1": compute_st_louis_e1(**args,
            line_6_earnings_tax_withheld_box_19=amount(withheld), reviewed=True)}


def reciprocal(data):
    fields(data, "work_state wages withheld ordinary_employee_only")
    require(data["ordinary_employee_only"] is True, "Exclude shareholder and special cases")
    require(data["work_state"] in ("IN","MD","NJ","OH","VA","WV"), "PA wage agreement")
    return {"work_state": data["work_state"], "PA resident compensation": positive(data["wages"]),
            "work state covered compensation": ZERO,
            "work state withholding for separate refund review": positive(data["withheld"])}


def state_packet(data):
    from .entry_states import review_saved, result_rows
    require(type(data) is dict and data and all(type(x) is dict and x for x in data.values()),
            "Select state or local drafts with inputs")
    packet = {}
    for key, row in review_saved(data, 2025).items():
        notes = {str(i): d.message + " " + d.fix for i,d in enumerate(row["diagnostics"], 1)}
        lines = {f"{i} {label}": v for i,(label,v) in enumerate(result_rows(row["result"]), 1)}
        packet[key] = {"status": row["status"], "notes": notes, "lines": lines}
    return packet


FORMS = {"K23-portfolio": foreign_portfolio,"1041-ordinary": ordinary_tax, "706-tax": estate_tax, "1116-combined": credits,
         "wage-agreements": covered_wages, "state-packet": state_packet,"1041-interest": fiduciary, "706-base": estate, "990-controls": nonprofit,
         "1065-K2-K3": foreign, "1116-limit": limitation, "MO-STL-E1": local,
         "PA-reciprocal": reciprocal}


def review_supplement(request):
    fields(request, "tax_year form reviewed_scope inputs")
    require(type(request["tax_year"]) is int and request["tax_year"] == 2025
            and request["reviewed_scope"] is True, "Reviewed 2025 scope")
    with localcontext(arithmetic_context()):
        result = FORMS[request["form"]](request["inputs"])
    status = "review"
    if request["form"] == "state-packet":
        status = max((row["status"] for row in result.values()),
                     key=("review", "unverified", "blocked").index)
    return {"form": request["form"], "tax_year": 2025, "workpaper": result,
            "status": status, "can_finalize": False, "can_file": False, "can_efile": False,
            "scope": "Partial controls only. Read docs/EXPANDED_V7.md and docs/SUPPLEMENTS_V6.md."}


def review_pdf(report):
    """Render only the supported review controls. Never use as an agency form."""
    from io import BytesIO
    from textwrap import wrap
    from pypdf import PdfWriter
    from .print_set import text_page

    def rows(node, prefix):
        if isinstance(node, dict):
            for key, value in node.items():
                yield from rows(value, prefix + " / " + key)
        else:
            yield from wrap(f"{prefix} = {node}", 62)

    require(report.get("form") in FORMS, "Select a supported supplement")
    groups = [(report["form"], report["workpaper"], report["status"])]
    if report["form"] == "state-packet":
        groups = [(key, row, row["status"]) for key,row in report["workpaper"].items()]
    writer = PdfWriter()
    for name, workpaper, status in groups:
        lines = list(rows(workpaper, name))
        for start in range(0, len(lines), 30):
            writer.add_page(text_page(["2025 INTERNAL REVIEW - NOT FOR FILING",
                f"{status.upper()} / {name[:46]} / page {start//30+1}",
                "Review EXPANDED_V7.md and SUPPLEMENTS_V6.md.",
                *lines[start:start+30]]))
    buf = BytesIO()
    writer.write(buf)
    return buf.getvalue()
