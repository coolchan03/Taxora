"""Schedule K-1 (Form 1065) 2025, Part I (items A-D) and Part II (items E-K3).

Printed wording read 2026-12-14 from the Schedule K-1 in the IRS Assurance Testing System copy
of Form 1065 (2025), https://www.irs.gov/pub/irs-wi/ty25-f1065-ats-scenario-a.pdf. Rules from
the 2025 Partner's Instructions for Schedule K-1 (Form 1065), i1065sk1--2025.pdf:
- E: an individual's SSN or ITIN, otherwise the EIN; for a disregarded entity, the beneficial
  owner's TIN goes in E (and its address in F), and the disregarded entity's TIN and name in H2.
- J: generally from the partnership agreement; a partner admitted during the year shows in
  "Beginning" the percentages immediately after admission, and a partner who left shows in
  "Ending" the percentages immediately before termination; the ending capital percentage is the
  share the partner would receive on liquidation at year end and is zero if the capital account
  is zero or negative; the Sale or Exchange box is checked for a sale or an exchange of all or
  part of the interest.
- K1: the partner's share of nonrecourse liabilities, partnership-level qualified nonrecourse
  financing and other recourse liabilities, beginning and end (immediately before a total
  disposition for a partner who left); the partner uses their total for adjusted basis. If K3
  is checked, box 20 code X applies.

Checks added here: percentages of the partners present at the start (or at the end) add up to
100% for profit, loss and capital, within 0.00001 per partner for rounding; the ending capital
percentage is zero when the partner's item L ending capital is zero or negative; the
sale/exchange boxes need a decrease in at least one percentage. How the liabilities are
shared (Treas. Reg. 1.752-2 and 1.752-3) is a reviewed input, not computed. The item I1 entity
type wording was not read and is a reviewed entry.
"""
import re
from decimal import Decimal, InvalidOperation

from .individual_payroll import WorkpaperError, cents, usd, guided

SOURCE = "Schedule K-1 (Form 1065) 2025, IRS ATS copy; 2025 Partner's Instructions for Schedule K-1"
CAPTIONS = {
    "A": "Partnership's employer identification number",
    "B": "Partnership's name, address, city, state, and ZIP code",
    "C": "IRS center where partnership filed return",
    "D": "Check if this is a publicly traded partnership (PTP)",
    "E": "Partner's SSN or TIN (Do not use TIN of a disregarded entity. See instructions.)",
    "F": "Name, address, city, state, and ZIP code for partner entered in E. See instructions.",
    "G": ("General partner or LLC member-manager", "Limited partner or other LLC member"),
    "H1": ("Domestic partner", "Foreign partner"),
    "H2": "If the partner is a disregarded entity (DE), enter the partner's:",
    "I1": "What type of entity is this partner?",
    "I2": "If this partner is a retirement plan (IRA/SEP/Keogh/etc.), check here",
    "J": "Partner's share of profit, loss, and capital (see instructions):",
    "J_box": "Check if decrease is due to: Sale or Exchange of partnership interest. See instructions.",
    "K1": "Partner's share of liabilities:",
    "K2": "Check this box if item K1 includes liability amounts from lower-tier partnerships",
    "K3": "Check if any of the above liability is subject to guarantees or other payment obligations by the partner. "
          "See instructions",
}
EIN = re.compile(r"[0-9]{2}-[0-9]{7}")
SSN = re.compile(r"[0-9]{3}-[0-9]{2}-[0-9]{4}")
PARTNERSHIP = ("ein", "name_address", "irs_center", "ptp")
PARTNER = ("partner_id", "tin", "tin_kind", "name_address", "general_partner", "foreign", "disregarded_entity",
           "entity_type", "retirement_plan", "joined_during_year", "left_during_year", "percentages",
           "decrease_due_to", "liabilities", "lower_tier_liabilities", "guaranteed_liabilities",
           "item_l_ending_capital")
SHARES = ("profit", "loss", "capital")
LIABILITIES = ("nonrecourse", "qualified_nonrecourse_financing", "recourse")


def _text(v, label, limit=300):
    if type(v) is not str or not v.strip() or len(v) > limit:
        raise guided("Schedule K-1 (Form 1065)", label,
            f"Schedule K-1 {label} needs an entry.",
            "Enter " + label + " within the allowed length.")
    return v.strip()


def _bool(v, label):
    if type(v) is not bool:
        raise guided("Schedule K-1 (Form 1065)", label,
            f"Schedule K-1 {label} is a checkbox (true or false).",
            "Set " + label + " to true or false.")
    return v


def _pct(v, label):
    try:
        d = Decimal(v) if type(v) is str and re.fullmatch(r"[0-9]{1,3}(?:\.[0-9]{1,6})?", v) else None
    except InvalidOperation:
        d = None
    if d is None or d > 100:
        raise guided("Schedule K-1 (Form 1065)", f"Item J {label}",
            f"Schedule K-1 item J {label} needs a percentage from 0 to 100 (up to 6 decimals).",
            "Enter the percentage as a string from 0 to 100 with at most 6 decimals.")
    return d


def parts_1_2(*, partnership, partners):
    """Validate Part I and each partner's Part II; return the models and the partnership-level checks."""
    if type(partnership) is not dict or set(partnership) != set(PARTNERSHIP):
        raise guided("Schedule K-1 (Form 1065)", "Part I",
            "Schedule K-1 Part I needs ein, name_address, irs_center and ptp.",
            "Supply exactly ein, name_address, irs_center and ptp.")
    if type(partnership["ein"]) is not str or not EIN.fullmatch(partnership["ein"]):
        raise guided("Schedule K-1 (Form 1065)", "Item A",
            "Schedule K-1 item A needs the partnership's EIN (NN-NNNNNNN).",
            "Enter the partnership EIN as NN-NNNNNNN.")
    part1 = {"A": partnership["ein"], "B": _text(partnership["name_address"], "item B"),
             "C": _text(partnership["irs_center"], "item C", 60), "D": _bool(partnership["ptp"], "item D")}
    if type(partners) is not list or len(partners) < 2 or len(partners) > 5000:
        raise guided("Schedule K-1 (Form 1065)", "Partners",
            "A partnership's Schedules K-1 need at least two partners.",
            "Supply from 2 to 5000 partner rows.")
    out, ids, sums_begin, sums_end, n_begin, n_end, totals = [], set(), dict.fromkeys(SHARES, Decimal(0)), \
        dict.fromkeys(SHARES, Decimal(0)), 0, 0, {"beginning": 0, "ending": 0}
    for p in partners:
        if type(p) is not dict or set(p) != set(PARTNER):
            raise guided("Schedule K-1 (Form 1065)", "Part II",
                "Schedule K-1 Part II rows need: " + ", ".join(PARTNER) + ".",
                "Supply each partner row with exactly the fields this message lists.")
        pid = _text(p["partner_id"], "partner id", 160)
        if pid in ids:
            raise guided("Schedule K-1 (Form 1065)", "Partners",
                f"Schedule K-1 lists partner {pid} twice.",
                "Give each partner a unique partner_id.")
        ids.add(pid)
        kind = p["tin_kind"]
        if kind not in ("SSN", "ITIN", "EIN") or type(p["tin"]) is not str or \
                not (EIN if kind == "EIN" else SSN).fullmatch(p["tin"]):
            raise guided("Schedule K-1 (Form 1065)", "Item E",
                f"Schedule K-1 item E for {pid} needs an SSN or ITIN (NNN-NN-NNNN) or an EIN.",
                "Enter the TIN type as SSN, ITIN or EIN and the number in that format.")
        if (kind == "ITIN") != p["tin"].startswith("9") and kind != "EIN":
            raise guided("Schedule K-1 (Form 1065)", "Item E",
                f"Schedule K-1 item E for {pid}: an ITIN begins with 9 and an SSN does not.",
                "Correct the TIN type or number: an ITIN begins with 9 and an SSN does not.")
        de = p["disregarded_entity"]
        if de is not None:
            if type(de) is not dict or set(de) != {"tin", "name"} or type(de["tin"]) is not str \
                    or not EIN.fullmatch(de["tin"]):
                raise guided("Schedule K-1 (Form 1065)", "Item H2",
                    f"Schedule K-1 item H2 for {pid} needs the disregarded entity's TIN and name.",
                    "Enter the disregarded entity's tin as NN-NNNNNNN and its name.")
            if de["tin"] == p["tin"]:
                raise guided("Schedule K-1 (Form 1065)", "Item E",
                    f"Schedule K-1 item E for {pid} is the beneficial owner's TIN, not the "
                                     "disregarded entity's.",
                    "Enter the beneficial owner's TIN in item E and the disregarded entity's TIN in item H2.")
            de = {"tin": de["tin"], "name": _text(de["name"], "item H2 name")}
        joined, left = _bool(p["joined_during_year"], "joined during year"), _bool(p["left_during_year"],
                                                                                 "left during year")
        pc = p["percentages"]
        if type(pc) is not dict or set(pc) != {"beginning", "ending"} or \
                any(type(pc[c]) is not dict or set(pc[c]) != set(SHARES) for c in pc):
            raise guided("Schedule K-1 (Form 1065)", "Item J",
                f"Schedule K-1 item J for {pid} needs beginning and ending profit, loss and capital.",
                "Supply beginning and ending profit, loss and capital percentages.")
        j = {c: {s: _pct(pc[c][s], f"{c} {s}") for s in SHARES} for c in ("beginning", "ending")}
        cap = cents(p["item_l_ending_capital"], signed=True)
        if cap <= 0 and j["ending"]["capital"] != 0:
            raise guided("Schedule K-1 (Form 1065)", "Item J",
                f"Schedule K-1 item J for {pid}: the ending capital percentage is zero when the "
                                 "item L ending capital account is zero or negative.",
                "Set the ending capital percentage to zero, or correct the item L ending capital.")
        dec = p["decrease_due_to"]
        if dec not in (None, "sale", "exchange"):
            raise guided("Schedule K-1 (Form 1065)", "Item J",
                "Schedule K-1 item J decrease box is sale, exchange or none.",
                "Set decrease_due_to to sale, exchange or null.")
        if dec is not None and not any(j["ending"][s] < j["beginning"][s] for s in SHARES):
            raise guided("Schedule K-1 (Form 1065)", "Item J",
                f"Schedule K-1 item J for {pid}: check Sale or Exchange only for a decrease.",
                "Clear decrease_due_to unless an ending percentage is lower than the beginning one.")
        if not joined:
            n_begin += 1
            for s in SHARES:
                sums_begin[s] += j["beginning"][s]
        if not left:
            n_end += 1
            for s in SHARES:
                sums_end[s] += j["ending"][s]
        li = p["liabilities"]
        if type(li) is not dict or set(li) != {"beginning", "ending"} or \
                any(type(li[c]) is not dict or set(li[c]) != set(LIABILITIES) for c in li):
            raise guided("Schedule K-1 (Form 1065)", "Item K1",
                f"Schedule K-1 item K1 for {pid} needs beginning and ending nonrecourse, qualified "
                                 "nonrecourse financing and recourse amounts.",
                "Supply beginning and ending amounts for all three liability types.")
        k1 = {c: {s: cents(li[c][s]) for s in LIABILITIES} for c in ("beginning", "ending")}
        for c in totals:
            totals[c] += sum(k1[c].values())
        out.append({"partner_id": pid, "E": p["tin"], "F": _text(p["name_address"], "item F"),
                    "G": CAPTIONS["G"][0 if _bool(p["general_partner"], "item G") else 1],
                    "H1": CAPTIONS["H1"][1 if _bool(p["foreign"], "item H1") else 0], "H2": de,
                    "I1": _text(p["entity_type"], "item I1", 60), "I2": _bool(p["retirement_plan"], "item I2"),
                    "J": {c: {s: str(v) for s, v in j[c].items()} for c in j}, "J_decrease": dec,
                    "K1": {c: {s: usd(v) for s, v in k1[c].items()} for c in k1},
                    "K1_total": {c: usd(sum(k1[c].values())) for c in k1},
                    "K2": _bool(p["lower_tier_liabilities"], "item K2"),
                    "K3": _bool(p["guaranteed_liabilities"], "item K3")})
    for label, sums, n in (("beginning", sums_begin, n_begin), ("ending", sums_end, n_end)):
        if not n:
            continue
        tol = Decimal("0.00001") * n
        for s in SHARES:
            if s == "capital" and label == "ending" and sums[s] == 0:
                continue  # every partner's capital account is zero or negative at year end
            if abs(sums[s] - 100) > tol:
                raise guided("Schedule K-1 (Form 1065)", "Item J",
                    f"Schedule K-1 item J {label} {s} percentages of the partners "
                                     f"{'at the start' if label == 'beginning' else 'at year end'} add up to "
                                     f"{sums[s]}%, not 100%.",
                    "Correct the partners' percentages so each column totals 100.")
    review = []
    if any(r["K3"] for r in out):
        review.append("Item K3 is checked for at least one partner; complete box 20 code X for that partner.")
    review.append("Liability shares in item K1 come from the reviewed section 752 allocation, not computed here.")
    return {"part_i": part1, "part_ii": out,
            "k1_liabilities_total": {c: usd(v) for c, v in totals.items()}, "review": review, "source": SOURCE}


def render_text(model, partner_id):
    """Plain-text preview of one partner's Parts I and II."""
    a = model["part_i"]
    p = next((r for r in model["part_ii"] if r["partner_id"] == partner_id), None)
    if p is None:
        raise guided("Schedule K-1 (Form 1065)", "Partners",
            "No such partner on the Schedules K-1.",
            "Choose a partner_id that is on these Schedules K-1.")
    x = lambda v: "[X]" if v else "[ ]"
    lines = ["Part I  Information About the Partnership",
             f"A  {CAPTIONS['A']}  {a['A']}", f"B  {CAPTIONS['B']}  {a['B']}", f"C  {CAPTIONS['C']}  {a['C']}",
             f"D  {x(a['D'])} {CAPTIONS['D']}", "Part II  Information About the Partner",
             f"E  {CAPTIONS['E']}  {p['E']}", f"F  {CAPTIONS['F']}  {p['F']}",
             "G  " + "  ".join(f"{x(p['G'] == c)} {c}" for c in CAPTIONS["G"]),
             "H1 " + "  ".join(f"{x(p['H1'] == c)} {c}" for c in CAPTIONS["H1"]),
             f"H2 {x(p['H2'])} {CAPTIONS['H2']}" + (f"  TIN {p['H2']['tin']}  Name {p['H2']['name']}" if p["H2"] else ""),
             f"I1 {CAPTIONS['I1']}  {p['I1']}", f"I2 {x(p['I2'])} {CAPTIONS['I2']}",
             f"J  {CAPTIONS['J']}  Beginning | Ending"]
    for s in SHARES:
        lines.append(f"     {s.capitalize():8} {p['J']['beginning'][s]}% | {p['J']['ending'][s]}%")
    lines.append(f"   {CAPTIONS['J_box']}  Sale {x(p['J_decrease'] == 'sale')}  Exchange "
                 f"{x(p['J_decrease'] == 'exchange')}")
    lines.append(f"K1 {CAPTIONS['K1']}  Beginning | Ending")
    for s, label in zip(LIABILITIES, ("Nonrecourse", "Qualified nonrecourse financing", "Recourse")):
        lines.append(f"     {label}  ${p['K1']['beginning'][s]} | ${p['K1']['ending'][s]}")
    lines += [f"K2 {x(p['K2'])} {CAPTIONS['K2']}", f"K3 {x(p['K3'])} {CAPTIONS['K3']}"]
    return "\n".join(lines)
