"""Schedule B-2 (Form 1065): election out of the centralized partnership audit regime.

Sources: Instructions for Schedule B-2 (Form 1065) (December 2018),
https://www.irs.gov/instructions/i1065sb2, and 26 CFR 301.6221(b)-1 (law.cornell.edu).

- Eligible partnership: it must furnish 100 or fewer statements (Schedules K-1), counting each
  statement an S corporation partner must furnish its shareholders (301.6221(b)-1(b)(2)); the
  S corporation itself is one of the partnership's statements. Example 4 there: 51 + 50 = 101
  partners, not eligible.
- Every partner must be an eligible partner: individual (code I), C corporation (C), S
  corporation (S), estate of a deceased partner (E) or a foreign entity that would be a C
  corporation if domestic (F). A partnership, trust, other foreign entity, disregarded entity,
  estate of anyone but a deceased partner, nominee or qualified subchapter S subsidiary makes the
  partnership ineligible (301.6221(b)-1(b)(3)(ii)). An S corporation partner is eligible even when
  some of its shareholders are not; shareholders carry codes I, T, E or O.
- Part I lists the partners with a correct U.S. TIN and code; more than 15 continue in Part IV.
  Part II lists each S corporation partner's shareholders; more than 12 for one S corporation
  continue in Part V. Part III: line 1 partners (Parts I and IV), line 2 shareholders (Parts II
  and V), line 3 = line 1 + line 2, which goes on Schedule B (2025 question 33).
- The election is made on a timely filed return, including extensions, and each partner must be
  notified within 30 days of making the election (301.6221(b)-1(c)(3)).
A preview and eligibility check, not a filing copy. The printed form's own wording was not read.
"""
import datetime
import re

from .individual_payroll import WorkpaperError, guided

PARTNER_CODES = {"I": "Individual", "C": "C corporation", "S": "S corporation",
                 "E": "Estate of deceased partner", "F": "Foreign entity treated as a C corporation if domestic"}
INELIGIBLE = {"partnership": "a partnership", "trust": "a trust",
              "foreign_other": "a foreign entity that would not be a C corporation if domestic",
              "disregarded_entity": "a disregarded entity", "estate_other": "an estate of someone other than a deceased partner",
              "nominee": "a person holding the interest on behalf of another person",
              "qsub": "a qualified subchapter S subsidiary"}
SHAREHOLDER_CODES = {"I": "Individual", "T": "Trust", "E": "Estate of deceased shareholder", "O": "Other"}
TIN = re.compile(r"[0-9]{3}-[0-9]{2}-[0-9]{4}|[0-9]{2}-[0-9]{7}")
PART_I_ROWS, PART_II_ROWS, LIMIT = 15, 12, 100


def _name(v, label):
    if type(v) is not str or not v.strip() or len(v) > 200:
        raise guided("Schedule B-2 (Form 1065)", label,
            f"Schedule B-2 {label} needs a name.",
            f"Enter a name of 1 to 200 characters for the {label}.")
    return v.strip()


def _tin(v, label):
    if type(v) is not str or not TIN.fullmatch(v):
        raise guided("Schedule B-2 (Form 1065)", label,
            f"Schedule B-2 {label} needs a correct U.S. TIN (NNN-NN-NNNN or NN-NNNNNNN).",
            f"Enter the {label} TIN as NNN-NN-NNNN or NN-NNNNNNN.")
    return v


def eligibility(*, partners, s_corporation_shareholders):
    """Count the statements and test each partner. Returns the Part I-III model and any reasons it fails."""
    if type(partners) is not list or not partners or len(partners) > 5000:
        raise guided("Schedule B-2 (Form 1065)", "Part I",
            "Schedule B-2 needs the list of partners who get a Schedule K-1.",
            "Give partners as a list of 1 to 5,000 rows, one for each Schedule K-1 recipient.")
    if type(s_corporation_shareholders) is not dict:
        raise guided("Schedule B-2 (Form 1065)", "Part II",
            "Schedule B-2 needs each S corporation partner's shareholder list (by partner TIN).",
            "Give s_corporation_shareholders as a mapping of S corporation partner TIN to shareholder rows.")
    part1, reasons, seen = [], [], set()
    for p in partners:
        if type(p) is not dict or set(p) != {"name", "tin", "type"}:
            raise guided("Schedule B-2 (Form 1065)", "Part I",
                "Schedule B-2 partner rows need name, tin and type.",
                "Give each partner row exactly name, tin and type.")
        name, tin = _name(p["name"], "partner"), _tin(p["tin"], f"partner {p.get('name')}")
        if p["type"] in INELIGIBLE:
            reasons.append(f"{name} is {INELIGIBLE[p['type']]}, which is not an eligible partner.")
        elif p["type"] not in PARTNER_CODES:
            raise guided("Schedule B-2 (Form 1065)", "Part I, code",
                f"Schedule B-2 partner {name} needs a partner type code I, C, S, E or F, "
                "or one of the ineligible types.",
                f"Set partner {name}'s type to I, C, S, E, F or one of: {', '.join(INELIGIBLE)}.")
        # Each row is one Schedule K-1 the partnership must furnish.
        if (name.casefold(), tin) in seen:
            raise guided("Schedule B-2 (Form 1065)", "Part I",
                f"Schedule B-2 lists partner {name} twice.",
                f"List partner {name} only once.")
        seen.add((name.casefold(), tin))
        part1.append({"name": name, "tin": tin, "code": p["type"]})
    s_partners = {r["tin"]: r for r in part1 if r["code"] == "S"}
    if set(s_corporation_shareholders) != set(s_partners):
        raise guided("Schedule B-2 (Form 1065)", "Part II",
            "Schedule B-2 Part II needs a shareholder list for each S corporation partner and no other.",
            "Give s_corporation_shareholders one entry per Part I partner with code S, keyed by that TIN, and "
            "no others.")
    part2 = []
    for tin, holders in sorted(s_corporation_shareholders.items()):
        if type(holders) is not list or not holders:
            raise guided("Schedule B-2 (Form 1065)", "Part II",
                f"Schedule B-2 Part II: S corporation {s_partners[tin]['name']} needs its shareholders.",
                f"List the shareholders of {s_partners[tin]['name']} in s_corporation_shareholders.")
        rows, own = [], set()
        for h in holders:
            if type(h) is not dict or set(h) != {"name", "tin", "code"}:
                raise guided("Schedule B-2 (Form 1065)", "Part II",
                    "Schedule B-2 shareholder rows need name, tin and code.",
                    "Give each shareholder row exactly name, tin and code.")
            if h["code"] not in SHAREHOLDER_CODES:
                raise guided("Schedule B-2 (Form 1065)", "Part II, code",
                    "Schedule B-2 shareholder code is I, T, E or O.",
                    "Set the shareholder code to I, T, E or O.")
            row = {"name": _name(h["name"], "shareholder"), "tin": _tin(h["tin"], f"shareholder {h.get('name')}"),
                   "code": h["code"]}
            if (row["name"].casefold(), row["tin"]) in own:
                raise guided("Schedule B-2 (Form 1065)", "Part II",
                    f"Schedule B-2 lists shareholder {row['name']} twice for one S corporation.",
                    f"List shareholder {row['name']} only once for that S corporation.")
            own.add((row["name"].casefold(), row["tin"]))
            rows.append(row)
        part2.append({"s_corporation": s_partners[tin]["name"], "s_corporation_tin": tin, "shareholders": rows})
    line1 = len(part1)
    line2 = sum(len(s["shareholders"]) for s in part2)
    line3 = line1 + line2
    if line3 > LIMIT:
        reasons.append(f"Part III line 3 is {line3}; the partnership must furnish 100 or fewer statements, "
                       "counting each S corporation partner's statements to its shareholders.")
    return {"part_i": part1[:PART_I_ROWS], "part_iv": part1[PART_I_ROWS:],
            "part_ii": [dict(s, shareholders=s["shareholders"][:PART_II_ROWS]) for s in part2],
            "part_v": [dict(s, shareholders=s["shareholders"][PART_II_ROWS:]) for s in part2
                       if len(s["shareholders"]) > PART_II_ROWS],
            "part_iii": {"1": line1, "2": line2, "3": line3}, "eligible": not reasons, "reasons": reasons}


def schedule_b2(*, schedule_b, partners, s_corporation_shareholders, return_filed_on):
    """The Schedule B-2 model for an election out; refuses an ineligible partnership."""
    if type(schedule_b) is not dict or "answers" not in schedule_b:
        raise guided("Schedule B-2 (Form 1065)", "election out",
            "Schedule B-2 needs the Schedule B model.",
            "Pass the Schedule B model returned by schedule_b.")
    a = schedule_b["answers"]
    if not a["33"]:
        raise guided("Schedule B (Form 1065)", "33",
            "Schedule B-2 is attached only when Schedule B question 33 (election out) is Yes.",
            "Answer question 33 Yes if the partnership is electing out, otherwise remove schedule_b2.")
    model = eligibility(partners=partners, s_corporation_shareholders=s_corporation_shareholders)
    if not model["eligible"]:
        raise guided("Schedule B-2 (Form 1065)", "eligibility",
            "The partnership cannot elect out: " + " ".join(model["reasons"]),
            "Answer Schedule B question 33 No and remove schedule_b2; correct a partner row first if it is wrong.")
    if a["33_schedule_b2_total"] != model["part_iii"]["3"]:
        raise guided("Schedule B (Form 1065)", "33",
            "Schedule B question 33 must show Schedule B-2 Part III line 3 "
            f"({model['part_iii']['3']}).",
            f"Set 33_schedule_b2_total to {model['part_iii']['3']}, or correct the Schedule B-2 partner and shareholder lists.")
    try:
        filed = datetime.date.fromisoformat(return_filed_on)
    except (TypeError, ValueError):
        raise guided("Schedule B-2 (Form 1065)", "election out",
            "Schedule B-2 needs the date the timely return is filed (YYYY-MM-DD).",
            "Enter return_filed_on as a real YYYY-MM-DD date.") from None
    model["notify_partners_by"] = (filed + datetime.timedelta(days=30)).isoformat()
    model["review"] = ["The election is valid only on a timely filed return, including extensions; confirm the "
                       "filing date is on time.",
                       "Notify each partner of the election within 30 days of making it.",
                       "List every person the partnership must furnish a Schedule K-1 to during the year."]
    model["source"] = "Instructions for Schedule B-2 (Form 1065) (December 2018); 26 CFR 301.6221(b)-1"
    return model


def render_text(model):
    """Plain-text preview of Schedule B-2 Parts I-V."""
    out = ["SCHEDULE B-2 (Form 1065)  Election Out of the Centralized Partnership Audit Regime - preview",
           "Part I  List of Eligible Partners  (name | U.S. TIN | code)"]
    out += [f"  {r['name']} | {r['tin']} | {r['code']}" for r in model["part_i"]]
    out.append("Part II  List of S Corporation Shareholders")
    for s in model["part_ii"]:
        out.append(f"  S corporation {s['s_corporation']} | {s['s_corporation_tin']}")
        out += [f"    {h['name']} | {h['tin']} | {h['code']}" for h in s["shareholders"]]
    out.append("Part III  Total Number of Schedules K-1 Required To Be Issued")
    out += [f"  {k}  {model['part_iii'][k]}" for k in ("1", "2", "3")]
    if model["part_iv"]:
        out.append("Part IV  (continuation of Part I)")
        out += [f"  {r['name']} | {r['tin']} | {r['code']}" for r in model["part_iv"]]
    if model["part_v"]:
        out.append("Part V  (continuation of Part II)")
        for s in model["part_v"]:
            out.append(f"  S corporation {s['s_corporation']} | {s['s_corporation_tin']}")
            out += [f"    {h['name']} | {h['tin']} | {h['code']}" for h in s["shareholders"]]
    if "notify_partners_by" in model:
        out.append(f"Notify each partner of the election by {model['notify_partners_by']}.")
    return "\n".join(out)
