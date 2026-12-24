"""2025 Form 3800 for direct nonpassive credits and carryforwards on Form 1120-H."""
from hashlib import sha256
from io import BytesIO
import re
from pypdf import PdfReader, PdfWriter

from .diagnostics import refuse
from .form3800 import form3800_limit, form3800_bcd
from .form3800_part3_carryforward import FORM_SOURCE, part_iii_detail, part_iv_detail
from .money import money


# f3800--2025.pdf pp. 3–4. Preserve reserved and excluded row positions.
ROWS = {
    "1d": (3, "3468"), "1v": (21, "3468"), "4a": (1, "3468"),
    "1b": (1, "7207"), "1c": (2, "6765"), "1e": (4, "8826"), "1f": (5, "8835"),
    "1g": (6, "7210"), "1h": (7, "8820"), "1i": (8, "8874"), "1j": (9, "8881"),
    "1k": (10, "8882"), "1l": (11, "8864"), "1m": (12, "8896"), "1n": (13, "8906"),
    "1p": (15, "8908"), "1q": (16, "7218"), "1s": (18, "8911"), "1t": (19, "8830"),
    "1u": (20, "7213"), "1w": (22, "8932"), "1x": (23, "8933"), "1y": (24, "8936"),
    "1aa": (26, "8936"), "1bb": (27, "8904"), "1cc": (28, "7213"), "1dd": (29, "8881"),
    "1ee": (30, "8881"), "1ff": (31, "8864"), "1gg": (32, "7211"), "3": (0, "8844"),
    "4b": (2, "5884"), "4c": (3, "6478"), "4d": (4, "8586"), "4e": (5, "8835"),
    "4f": (6, "8846"), "4g": (7, "8900"), "4h": (8, "8941"), "4i": (9, "6765"),
    "4j": (10, "8994"),
}


INVESTMENT_ELECTIONS = {"1d", "1v", "4a"}  # Sections 48C, 48E and 48.


def _facility_pages(facilities):
    """f3800--2025.pdf p. 8. Match each upper row to its lower half."""
    pages = []
    count = 0
    for line, entries in facilities.items():
        if len(entries) == 1:
            continue
        for registration, amount, applied in entries:
            index = count % 15
            if index == 0:
                pages.append({})
            upper, lower = index * 10, 150 + index * 8
            pages[-1].update({upper + 1: line, upper + 2: registration, upper + 9: amount,
                              lower + 2: amount, lower + 3: amount, lower + 4: 0,
                              lower + 5: 0, lower + 6: applied, lower + 7: amount - applied,
                              lower + 8: 0})
            count += 1
    return pages


# i3800--2025.pdf p. 4. Oldest year first, then statutory credit order within class.
ORDER = "4b 4c 1c 4i 4d 1t 1e 1f 4e 3 4f 1h 1i 1j 1k 4g 1l 1m 1bb 1n 1cc 1p 1s 1w 1x 1y 4h 4j 1dd 1u 1ff 1g 1aa 1b 1gg 1q 1ee".split()


def _carryovers(rows):
    items = []
    seen = set()
    optional = {"history", "history_changed", "pass_through_ein", "part_vi_item_count",
                "passive_before", "passive_after"}
    if not isinstance(rows, list):
        raise refuse("Form 3800", "Part IV", "Provide a list of Form 3800 carryforwards.",
                     "Pass carryovers as a list of reviewed line, year and amount rows.")
    for row in rows:
        if (type(row) is not dict
                or set(row) - optional != {"line", "year", "amount", "reviewed"}
                or row["reviewed"] is not True or row["line"] not in ORDER
                or type(row["year"]) is not int):
            raise refuse("Form 3800", "Part IV",
                         "Review the Form 3800 carryforward line, originating year and positive amount.",
                         "Give line, year, amount and reviewed=true, and use a supported Part IV line.")
        amount = money(str(row["amount"]))
        passive_before = money(str(row.get("passive_before", 0)))
        passive_after = money(str(row.get("passive_after", 0)))
        if (min(amount, passive_before, passive_after) < 0 or passive_after > passive_before
                or amount + passive_before <= 0):
            raise refuse("Form 3800", "Part IV",
                         "Form 3800 carryover needs nonnegative, reconciled passive and nonpassive balances.",
                         "Enter nonnegative passive and nonpassive amounts with passive_after not above passive_before.")
        ein = row.get("pass_through_ein")
        if ein is not None and (type(ein) is not str or not re.fullmatch(r"[0-9]{2}-[0-9]{7}", ein)):
            raise refuse("Form 3800", "Part IV",
                         "Form 3800 pass-through entity EIN must use NN-NNNNNNN format.",
                         "Enter the pass-through EIN as NN-NNNNNNN.")
        item_count = row.get("part_vi_item_count")
        history_changed = row.get("history_changed", False)
        if type(history_changed) is not bool:
            raise refuse("Form 3800", "Part IV",
                         "Form 3800 carryforward history-change review must be true or false.",
                         "Set history_changed to true or false.")
        if item_count is not None and (type(item_count) is not int or item_count < 1):
            raise refuse("Form 3800", "Part VI", "Form 3800 Part VI item count must be a positive integer.",
                         "Enter part_vi_item_count as a whole number of 1 or more.")
        key = (row["line"], row["year"], ein)
        if key in seen:
            raise refuse("Form 3800", "Part IV",
                         "Combine carryforwards for the same line, year and pass-through EIN.",
                         "Add same line, year and EIN rows together before entering them.")
        seen.add(key)
        item = dict(line=row["line"], origin_year=row["year"], nonpassive=str(amount),
                    passive_before=str(passive_before), passive_after=str(passive_after),
                    adjusted=0, applied=0)
        if ein is not None:
            item["pass_through_ein"] = ein
        if item_count is not None:
            item["part_vi_item_count"] = item_count
        if "history_changed" in row:
            item["history_changed"] = history_changed
        items.append(item)
    items.sort(key=lambda item: (item["origin_year"], ORDER.index(item["line"])))
    return items, part_iv_detail(items, tax_year=2025)["totals"]


def history_statements(rows):
    """i3800--2025.pdf p. 11. Unchanged credit history through the end of 2024."""
    statements, missing = [], []
    for row in rows:
        line, year = row["line"], row["year"]
        ein = row.get("pass_through_ein")
        title = f"Form 3800 Part IV {line} - Form {ROWS[line][1]} ({year})"
        if ein:
            title += f" - pass-through EIN {ein}"
        if "history" not in row:
            missing.append(title + " history statement")
            continue
        history = row["history"]
        if not isinstance(history, str) or not history.strip() or not history.isprintable():
            raise refuse("Form 3800", "Part IV history",
                         "Enter the original credit followed by year=allowed amounts.",
                         "Write the history as 'original year=amount year=amount ...'.")
        original, *entries = history.split()
        original = money(original)
        allowed = {}
        carryback_years = 5 if line == "1bb" else 3 if line in {
            "1s", "1f", "4e", "1x", "1u", "1g", "1aa", "1b", "1gg", "1q"
        } else 1
        for entry in entries:
            key, _, amount = entry.partition("=")
            if (len(key) != 4 or not key.isdecimal() or not year - carryback_years <= int(key) < 2025
                    or int(key) in allowed):
                raise refuse("Form 3800", "Part IV history",
                             "Check duplicate or invalid credit history years.",
                             "List each carryback, origin and carryforward year once, within the carryback window.")
            allowed[int(key)] = money(amount)
        if any(y not in allowed for y in range(year, 2025)) or any(v < 0 for v in allowed.values()):
            raise refuse("Form 3800", "Part IV history",
                         "Include nonnegative amounts for every year from origin through 2024.",
                         "Give a year=amount entry for each year from the origin year through 2024.")
        balance = money(str(row["amount"])) + money(str(row.get("passive_before", 0)))
        if original - sum(allowed.values()) != balance:
            raise refuse("Form 3800", "Part IV history",
                         "Original credit less prior use must match the carryforward into 2025.",
                         "Correct the history amounts so original less prior use equals the 2025 carryforward.")
        changed = "Yes" if row.get("history_changed", False) else "No"
        body = [f"Original credit {original:.2f}   Carryforward changed from original report: {changed}"]
        for y, value in sorted(allowed.items()):
            kind = "Carryback" if y < year else "Origin" if y == year else "Carryforward"
            body.append(f"{y}  {kind:<15} {value:>18.2f}")
        body.append(f"Balance entering 2025: {balance:.2f}")
        statements.append((title, body))
    return statements, missing


def _carry_pages(items, limits):
    """2025 Form 3800 pp. 5–7 and 9. Match each vintage to its own class limit."""
    grouped = {}
    for item in items:
        line = item["line"]
        group = {"1": "2", "3": "3", "4": "5"}[line[0]]
        amount = money(item["nonpassive"])
        passive_after = money(item["passive_after"])
        applied = min(amount + passive_after, limits[group])
        limits[group] -= applied
        item["applied"] = str(applied)
        if item["origin_year"] == 2005:
            item["adjusted"] = str(max(amount + passive_after - applied, money(0)))
        grouped.setdefault(line, []).append(item)
    result = part_iv_detail(items, tax_year=2025)
    pages = [{}, {}, {}]
    breakdown = []
    for line, values in {**result["lines"], **result["totals"]}.items():
        if line in ("5", "6", "7"):
            page, index = 2, 15 + int(line) - 5
        else:
            page, index = {"1": 0, "3": 1, "4": 2}[line[0]], ROWS[line][0]
            if line == "3":
                index = 27
            pages[page][9 * index + 2] = values["b"]
            ein_values = values["c"]
            if ein_values and len(grouped[line]) == 1:
                pages[page][9 * index + 3] = ein_values[0]
            needs_breakdown = (len(grouped[line]) > 1
                               or any(item.get("part_vi_item_count", 1) > 1 for item in grouped[line])
                               or any(item["origin_year"] != 2024 for item in grouped[line]))
            if needs_breakdown:
                pages[page][9 * index + 1] = sum(
                    item.get("part_vi_item_count", 1) for item in grouped[line])
                breakdown.extend(grouped[line])
            for offset, key in enumerate("de", 4):
                if values[key]:
                    pages[page][9 * index + offset] = values[key]
        for offset, key in enumerate("fghi", 6):
            pages[page][9 * index + offset] = values[key]
    extra = []
    for n, item in enumerate(breakdown):
        if n % 35 == 0:
            extra.append({})
        start = 9 * (n % 35)
        fields = part_iv_detail([item], tax_year=2025)["lines"][item["line"]]
        extra[-1].update({start + 1: item["line"], start + 2: item["origin_year"]})
        if item.get("pass_through_ein"):
            extra[-1][start + 3] = item["pass_through_ein"]
        for offset, key in enumerate("de", 4):
            if fields[key]:
                extra[-1][start + offset] = fields[key]
        for offset, key in enumerate("fghi", 6):
            extra[-1][start + offset] = fields[key]
    return pages, extra


def figure_credit_use(rows, regular_tax, foreign_credit, *, carryovers=None):
    """Column (i) and Form 1120-H line 21 figured instead of entered (no elections).

    i3800--2025.pdf "Credit Ordering Rule": carryforwards to 2025 are used first, earliest first
    (as compute already does), then the credit earned in 2025; credits arising in one year are
    used in the order listed under "Order in which credits are used" (ORDER). Each class (Part III
    lines 2, 3 and 5) gets its own limit (Part II lines 17, 26 and 37). Section 48, 48C and 48E
    elections keep their reviewed column (i) because the net elective payment depends on it.
    Returns the rows with "applied" filled in, line 21 (Part II line 38) and the unused 2025
    credit (carried back to 2024 first, then forward).
    """
    if not isinstance(rows, list):
        raise refuse("Form 3800", "Part III", "Enter reviewed Form 3800 Part III credits.",
                     "Pass the reviewed Part III credit rows as a list.")
    if any(not isinstance(row, dict) or "applied" in row or row.get("line") in INVESTMENT_ELECTIONS
           for row in rows):
        raise refuse("Form 3800", "Part III",
                     "Leave column (i) out of every row to have it figured; section 48, 48C "
                     "and 48E elections keep a reviewed column (i).",
                     "Remove applied from each row, or leave section 48, 48C and 48E elections out of the figured route.")
    figured = {}
    pages, forms, unused = compute([dict(row, applied=0) for row in rows], regular_tax,
                                   foreign_credit, None, carryovers=carryovers, _figured=figured)
    filled = [dict(row, applied=str(figured["applied"][n])) for n, row in enumerate(rows)]
    return {"rows": filled, "line21": figured["line38"], "unused_2025_credit": unused,
            "pages": pages, "forms": forms}


def compute(rows, regular_tax, foreign_credit, claimed, *, elective_payment=0, carryovers=None,
            _figured=None):
    """i3800--2025.pdf pp. 6–10. Reconcile reviewed column (i) by credit class."""
    prior, iv = _carryovers([] if carryovers is None else carryovers)
    if not isinstance(rows, list) or not (rows or prior):
        raise refuse("Form 3800", "Part III", "Enter reviewed Form 3800 Part III credits.",
                     "Pass at least one reviewed Part III credit row or a carryforward.")
    items = []
    seen = set()
    registrations = set()
    facilities = {}
    passive_allowed_by_report = {"3": money(0), "24": money(0), "33": money(0)}
    for row in rows:
        if (not isinstance(row, dict) or row.get("reviewed") is not True or type(row.get("line")) is not str
                or row["line"] not in ROWS):
            raise refuse("Form 3800", "Part III",
                         "Use reviewed entries for supported Form 3800 Part III lines.",
                         "Set reviewed=true and use a printed Form 3800 Part III line.")
        election = row["line"] in INVESTMENT_ELECTIONS
        if not election and row["line"] in seen:
            raise refuse("Form 3800", row["line"],
                         "Combine non-election credits for each Form 3800 Part III line.",
                         "Add same-line credits into one row; keep section 48, 48C and 48E elections separate.")
        required = {"line", "amount", "applied", "reviewed"}
        if election:
            required.add("registration")
        passive_fields = {"passive", "passive_allowed", "passive_report_line"}
        has_passive = bool(set(row) & passive_fields)
        if has_passive:
            required.update(passive_fields)
        if set(row) != required:
            raise refuse("Form 3800", row["line"],
                         "Section 48, 48C and 48E elections require a Form 3468 registration number.",
                         "Give registration for each election row and no extra fields.")
        registration = row.get("registration")
        if election:
            if (not isinstance(registration, str) or not registration.isascii()
                    or not registration.isalnum() or len(registration) != 12
                    or registration.upper() in registrations):
                raise refuse("Form 3800", row["line"],
                             "Check the unique registration number from each Form 3468.",
                             "Enter the 12-character alphanumeric registration number once.")
            registrations.add(registration.upper())
        seen.add(row["line"])
        amount, applied = money(row["amount"]), money(row["applied"])
        passive = money(row.get("passive", 0))
        passive_allowed = money(row.get("passive_allowed", 0))
        report_line = row.get("passive_report_line")
        if amount < 0 or passive < 0 or passive_allowed < 0 or passive_allowed > passive:
            raise refuse("Form 3800", row["line"],
                         "Form 3800 passive and nonpassive credit amounts are invalid.",
                         "Enter nonnegative amounts with passive_allowed not above passive.")
        if amount + passive <= 0:
            raise refuse("Form 3800", row["line"], "Enter a positive Form 3800 credit.",
                         "Enter a credit amount above zero.")
        if has_passive:
            expected_report_line = "24" if row["line"] == "3" else "33" if row["line"].startswith("4") else "3"
            if report_line != expected_report_line:
                raise refuse("Form 3800", row["line"],
                             "Passive Form 3800 credit has the wrong 2025 destination line.",
                             "Use report line 3 for general business credits, 24 for the zone credit and 33 for specified credits.")
            passive_allowed_by_report[report_line] += passive_allowed
        if not 0 <= applied <= amount + passive_allowed:
            message = ("Applied credit cannot exceed the credit for that facility or line."
                       if not has_passive else
                       "Applied credit cannot exceed nonpassive plus allowed passive credit.")
            raise refuse("Form 3800", row["line"], message,
                         "Reduce the applied credit to the credit available for that line or facility.")
        if election:
            facilities.setdefault(row["line"], []).append((registration, amount, applied))
        items.append(dict(line=row["line"], nonpassive=amount, applied=applied, passive=passive,
                          passive_allowed=passive_allowed, passive_transfer=0, nonpassive_transfer=0,
                          registration_number=registration, epe=amount if election else 0))
    detail = part_iii_detail(items)
    totals = detail["totals"]
    ordinary = totals["2"]["e"]
    zone_nonpassive = totals["3"]["e"] + iv["7"]["f"] - iv["6"]["f"] - iv["5"]["f"]
    zone_passive_before = totals["3"]["d"] + sum(
        (money(item["passive_before"]) for item in prior if item["line"] == "3"), money(0))
    zone_passive_allowed = passive_allowed_by_report["24"] + iv["7"]["e"] - iv["6"]["e"] - iv["5"]["e"]
    zone = zone_nonpassive + zone_passive_allowed
    specified = totals["5"]["e"]
    specified_passive_allowed = passive_allowed_by_report["33"] + iv["5"]["e"]
    specified_passive_before = totals["5"]["d"] + sum(
        (money(item["passive_before"]) for item in prior if item["line"].startswith("4")), money(0))
    passive_before = totals["2"]["d"] + iv["6"]["d"]
    passive_general_allowed = passive_allowed_by_report["3"] + iv["6"]["e"]
    if passive_general_allowed > passive_before:
        raise refuse("Form 3800", "3",
                     "Form 3800 Part I line 3 cannot exceed passive credits on line 2.",
                     "Reduce the passive credits allowed to line 2 or less.")
    # Without CAMT, corporate line 11 equals line 12 and line 14 is zero.
    a = form3800_limit(regular_tax=regular_tax, amt=0, tmt=0, ftc=str(foreign_credit),
                       other_10b=0, credits=str(ordinary + passive_general_allowed + iv["6"]["f"]))
    b = form3800_bcd(line11=a["line11"], line13=a["line13"], line14=0, line17=a["line17"],
                     line25=str(zone), line30=str(specified), line33=str(specified_passive_allowed),
                     line34=str(iv["5"]["f"]), line35=0)
    limits = {"2": money(a["line17"]), "3": money(b["line26"]), "5": money(b["line37"])}
    carry_pages, breakdown = _carry_pages(prior, limits)
    if _figured is not None:
        # What each class has left after its carryforwards goes to the 2025 credits in ORDER.
        left = dict(limits)
        order = sorted(range(len(items)), key=lambda n: ORDER.index(items[n]["line"]))
        applied = {}
        for n in order:
            item = items[n]
            group = {"1": "2", "3": "3", "4": "5"}[item["line"][0]]
            use = min(item["nonpassive"] + item["passive_allowed"], left[group])
            left[group] -= use
            item["applied"] = use
            applied[n] = use
        detail = part_iii_detail(items)
        totals = detail["totals"]
        claimed = money(b["line38"])
        _figured.update(applied=applied, line38=claimed)
    for group, allowed in limits.items():
        if totals[group]["i"] != allowed:
            raise refuse("Form 3800", str(group),
                         f"Form 3800 Part III line {group} applied credit must total {allowed}.",
                         f"Set the applied amounts so Part III line {group} column (i) totals {allowed}.")
    if claimed != money(b["line38"]):
        raise refuse("Form 3800", "38",
                     f"Form 3800 line 38 ({b['line38']}) must match the business credit on line 21.",
                     "Make line 38 equal the business credit shown on Form 1120-H line 21.")
    # 26 CFR 1.6417-2(e)(2)(iii). Column (i) allocations must preserve the aggregate net election.
    total = totals["6"]
    excess = max(0, total["g"] + iv["7"]["f"] - money(a["line16"]))
    net = min(total["h"], excess)
    if total["j"] != net:
        raise refuse("Form 3800", "6(j)",
                     "Review Form 3800 column (i) allocations against the aggregate net election.",
                     "Set each election row's applied amount so column (i) totals the aggregate net election.")
    if money(elective_payment) != net:
        raise refuse("Form 3800", "6(j)",
                     f"Form 3800 Part III line 6(j) ({net:.2f}) must match Form 1120-H line 23f.",
                     "Make Form 1120-H line 23f equal Form 3800 Part III line 6(j).")
    first = {4: ordinary, 5: passive_before, 6: passive_general_allowed,
             7: iv["6"]["f"], 9: ordinary + passive_general_allowed + iv["6"]["f"],
             10: regular_tax, 11: 0, 12: regular_tax, 13: foreign_credit,
             15: foreign_credit, 16: a["line11"], 21: a["line16"], 22: a["line17"]}
    if money(a["line11"]):
        first.update({17: a["line12"], 18: a["line13"], 19: 0, 20: a["line15"]})
    second = {int(key[4:]) - 17: value for key, value in b.items() if zone or int(key[4:]) >= 26}
    if zone_nonpassive or zone_passive_before or zone_passive_allowed:
        second.update({5: zone_nonpassive, 6: zone_passive_before,
                       7: zone_passive_allowed, 8: zone})
    if specified_passive_before or specified_passive_allowed:
        second.update({15: specified_passive_before, 16: specified_passive_allowed})
    second[13] = specified
    second[17] = iv["5"]["f"]
    pages = [first, second, {}, {}]
    summary = {"2": 36, "3": 0, "5": 15, "6": 16}
    for line, values in {**detail["lines"], **totals}.items():
        index = summary[line] if line in summary else ROWS[line][0]
        page = 2 if line.startswith("1") or line == "2" else 3
        if any(values[key] for key in ("d", "e", "f", "g", "h", "i", "j")):
            for offset, column in ((4, "d"), (5, "e"), (7, "g"), (9, "i")):
                pages[page][10 * index + offset] = values[column]
            if values["h"]:
                pages[page][10 * index + 8] = values["h"]
                pages[page][10 * index + 10] = values["j"]
                if line in INVESTMENT_ELECTIONS:
                    # i3800--2025.pdf p. 9: use the first listed registration, not sorted order.
                    entries = facilities[line]
                    pages[page][10 * index + 2] = entries[0][0]
                    if len(entries) > 1:
                        pages[page][10 * index + 1] = len(entries)
    extra = _facility_pages(facilities)
    if prior or extra:
        pages.extend([*carry_pages, extra[0] if extra else {}, breakdown[0] if breakdown else {}])
        pages.extend((8, fields) for fields in extra[1:])
        pages.extend((9, fields) for fields in breakdown[1:])
    unused = total["g"] - total["i"] - net
    return pages, sorted({f"Form {ROWS[line][1]}" for line in seen}), unused


def passive_carryovers_from_8810(allocation):
    """Convert reviewed Form 8810 Worksheet 6 vintages into Form 3800 Part IV rows."""
    if type(allocation) is not dict or type(allocation.get("vintages")) is not list:
        raise refuse("Form 3800", "Part IV",
                     "Form 3800 passive carryovers require computed Form 8810 Worksheet 6 vintages.",
                     "Pass the Form 8810 allocation result with its Worksheet 6 vintages.")
    rows = []
    for vintage in allocation["vintages"]:
        if vintage["origin_year"] >= 2025:
            continue
        amount = money(str(vintage["credits"]))
        if amount <= 0:
            continue
        line = vintage.get("part_iv_line")
        valid_line = (line in ORDER and
                      ((vintage["report_line"] == "3" and line.startswith("1"))
                       or (vintage["report_line"] == "24" and line == "3")
                       or (vintage["report_line"] == "33" and line.startswith("4"))))
        if not valid_line:
            raise refuse("Form 8810", "Worksheet 6",
                         "Form 8810 credit carryforward needs its reviewed Form 3800 Part IV originating line.",
                         "Set part_iv_line to a supported Form 3800 Part IV line for the vintage's report line.")
        item = {"line": line, "year": vintage["origin_year"], "amount": "0",
                "passive_before": str(vintage["credits"]),
                "passive_after": str(vintage["allowed"]), "reviewed": True}
        if vintage.get("pass_through_ein"):
            item["pass_through_ein"] = vintage["pass_through_ein"]
        if vintage.get("part_vi_item_count"):
            item["part_vi_item_count"] = vintage["part_vi_item_count"]
        if vintage.get("history"):
            item["history"] = vintage["history"]
        if "history_changed" in vintage:
            item["history_changed"] = vintage["history_changed"]
        rows.append(item)
    return rows


def combine_passive_carryovers(rows):
    """Combine Worksheet 6 source rows into the Part IV line/year/EIN aggregates."""
    combined = {}
    for row in rows:
        key = (row["line"], row["year"], row.get("pass_through_ein"))
        target = combined.get(key)
        if target is None:
            combined[key] = dict(row)
            continue
        for field in ("amount", "passive_before", "passive_after"):
            target[field] = str(money(str(target[field])) + money(str(row[field])))
        target["part_vi_item_count"] = (target.get("part_vi_item_count", 1)
                                         + row.get("part_vi_item_count", 1))
        target.pop("history", None)
        target.pop("history_changed", None)
    return list(combined.values())


def append_pdf(writer, root, identity, pages):
    source = (root / "f3800--2025.pdf").read_bytes()
    if sha256(source).hexdigest() != FORM_SOURCE["sha256"]:
        raise refuse("Form 3800", "template", "Unexpected 2025 Form 3800 template.",
                     "Use the pinned f3800--2025.pdf template.")
    document = PdfWriter(clone_from=PdfReader(BytesIO(source)))
    for number, fields in enumerate(pages[:9], 1):
        if not fields:
            continue
        values = {f"f{number}_{i}[0]": str(value) for i, value in fields.items()}
        if number == 1:
            values.update({"f1_1[0]": identity["name"], "f1_2[0]": identity["ein"],
                           "c1_1[1]": "/2", "c1_2[1]": "/2"})
        document.update_page_form_field_values(document.pages[number - 1], values, auto_regenerate=False)
    buffer = BytesIO()
    document.write(buffer)
    reader = PdfReader(buffer)
    reader.add_form_topname("Form3800")
    writer.append(reader)
    for index, (number, fields) in enumerate(pages[9:], 2):
        continuation = PdfWriter()
        continuation.append(PdfReader(BytesIO(source)), pages=[number - 1])
        values = {f"f{number}_{i}[0]": str(value) for i, value in fields.items()}
        continuation.update_page_form_field_values(continuation.pages[0], values, auto_regenerate=False)
        buffer = BytesIO()
        continuation.write(buffer)
        reader = PdfReader(buffer)
        part = "V" if number == 8 else "VI"
        reader.add_form_topname(f"Form3800Part{part}{index}")
        writer.append(reader)
