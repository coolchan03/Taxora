"""Schedule R (Form 990), Related Organizations and Unrelated Partnerships: Parts I-VI.

Sources (pinned, data/irs-990-schedules-pdf-sha256.json): f990sr.pdf and i990sr.pdf (Rev. December
2024, the continuous-use revision; checked 2026-12-22, the irs-prior f990sr--2025.pdf is only a
placeholder page). The 2025 Form 990 Part IV lines 33-37 send filers here.

- Parts I-IV: identification rows. A partnership, corporation or trust that is related only as a
  parent or brother/sister with no ownership carries only the identifying columns; the rest print
  "N/A". Part III column (g) is the ending capital account plus the share of liabilities; column (k)
  is the greater of the profits or capital percentage. A C corporation's columns (f) and (g) are its
  total income and assets times the value fraction of the shares held.
- Part V line 1 is answered when Parts II-IV have entries. Line 2 lists, per organization and type:
  every type "a" receipt from a section 512(b)(13) controlled entity; other types with a controlled
  entity over $50,000; and, for a section 501(c)(3) filer, types b-s over $50,000 with a related
  exempt organization that is not 501(c)(3).
- Part VI: an unrelated partnership is listed when more than 5% of activities run through it,
  measured by total assets or total revenue, whichever is greater, unless the investment-partnership
  exclusion applies (95% or more of revenue from it is investment income and it is held for income
  or appreciation).

Not built: who is a related organization or controlled entity (reviewed inputs), Part VII, printing.
"""
from decimal import ROUND_HALF_UP, Decimal, localcontext

from taxora.diagnostics import refuse
from taxora.money import arithmetic_context, money

FORM = "Schedule R (Form 990)"
ZERO = Decimal("0.00")
THRESHOLD = Decimal("50000")
NA = "N/A"
TYPES = tuple("abcdefghijklmnopqrs")
INCOME = ("related", "unrelated", "excluded")


def _amount(value, line, *, negative=False):
    try:
        v = money(str(value))
    except ValueError:
        raise refuse(FORM, line, "Entry is not a dollar amount.", "Enter the amount or 0.")
    if v < ZERO and not negative:
        raise refuse(FORM, line, "Entry cannot be negative.", "Correct the amount.")
    return v


def _percent(value, line):
    v = _amount(value, line)
    if v > 100:
        raise refuse(FORM, line, "Percentage is more than 100.", "Correct the percentage.")
    return v


def _text(row, key, line):
    v = str(row.get(key) or "").strip()
    if not v:
        raise refuse(FORM, line, f"{key} is blank.", f"Enter {key}.")
    return v


def _flag(row, key, line):
    if type(row.get(key)) is not bool:
        raise refuse(FORM, line, f"State {key} as yes or no.", f"Set {key}.")
    return row[key]


def _ident(row, part):
    return {"a": _text(row, "name", f"{part} column a"), "b": _text(row, "activity", f"{part} column b"),
            "c": _text(row, "domicile", f"{part} column c")}


def _reviewed(reviewed, line):
    if reviewed is not True:
        raise refuse(FORM, line, "Inputs are not reviewed.", "Review the related organization records.")


def part1(entities, *, reviewed):
    """{"name", "activity", "domicile", "total_income", "assets", "controller"}."""
    _reviewed(reviewed, "I")
    return [{**_ident(e, "I"), "d": _amount(e.get("total_income"), "I column d", negative=True),
             "e": _amount(e.get("assets"), "I column e"), "f": _text(e, "controller", "I column f")}
            for e in entities]


def part2(organizations, *, reviewed):
    """{"name", "activity", "domicile", "exempt_section", "charity_status", "controller",
    "controlled": bool}. exempt_section and charity_status may be blank as the instructions allow."""
    _reviewed(reviewed, "II")
    rows = []
    for o in organizations:
        section = str(o.get("exempt_section") or "").strip()
        status = str(o.get("charity_status") or "").strip()
        if status and section != "501(c)(3)":
            raise refuse(FORM, "II column e", "Public charity status is only for a 501(c)(3) organization.",
                         "Leave column (e) blank or correct column (d).")
        rows.append({**_ident(o, "II"), "d": section, "e": status,
                     "f": _text(o, "controller", "II column f"), "g": _flag(o, "controlled", "II column g")})
    return rows


def part3(partnerships, *, reviewed):
    """{"name", "activity", "domicile", "owns_interest": bool, "controller", "predominant_income",
    "share_income", "capital_account", "liability_share", "disproportionate": bool, "code_v" (None if
    no box 20 code V), "general_partner": bool, "profits_percent", "capital_percent"}."""
    _reviewed(reviewed, "III")
    rows = []
    for p in partnerships:
        row = _ident(p, "III")
        if not _flag(p, "owns_interest", "III"):
            row.update({k: NA for k in "defgik"}, h=None, j=None)
            rows.append(row)
            continue
        if p.get("predominant_income") not in INCOME:
            raise refuse(FORM, "III column e", "Predominant income is related, unrelated or excluded.",
                         "Choose one.")
        row.update(
            d=_text(p, "controller", "III column d"), e=p["predominant_income"],
            f=_amount(p.get("share_income"), "III column f", negative=True),
            g=_amount(p.get("capital_account"), "III column g", negative=True)
            + _amount(p.get("liability_share"), "III column g"),
            h=_flag(p, "disproportionate", "III column h"),
            i=NA if p.get("code_v") is None else _amount(p["code_v"], "III column i", negative=True),
            j=_flag(p, "general_partner", "III column j"),
            k=max(_percent(p.get("profits_percent"), "III column k"),
                  _percent(p.get("capital_percent"), "III column k")))
        rows.append(row)
    return rows


def part4(entities, *, reviewed):
    """{"name", "activity", "domicile", "type": "C"|"S"|"T", "owns_interest": bool, "controller",
    "percent", "controlled": bool}; a C corporation adds "total_income", "total_assets", "value_held",
    "value_outstanding"; an S corporation or trust adds "share_income" and "share_assets"."""
    _reviewed(reviewed, "IV")
    rows = []
    for c in entities:
        row, kind = _ident(c, "IV"), c.get("type")
        if kind not in ("C", "S", "T"):
            raise refuse(FORM, "IV column e", "Type of entity is C, S or T.", "Choose one.")
        row["e"] = kind
        row["i"] = _flag(c, "controlled", "IV column i")
        if not _flag(c, "owns_interest", "IV"):
            row.update({k: NA for k in "dfgh"})
            rows.append(row)
            continue
        row["d"] = _text(c, "controller", "IV column d")
        if kind == "C":
            held = _amount(c.get("value_held"), "IV column f")
            out = _amount(c.get("value_outstanding"), "IV column f")
            if not out or held > out:
                raise refuse(FORM, "IV column f", "Value held must be part of the value outstanding.",
                             "Correct the share values.")
            with localcontext(arithmetic_context()):
                for column, key in (("f", "total_income"), ("g", "total_assets")):
                    total = _amount(c.get(key), f"IV column {column}", negative=column == "f")
                    row[column] = (total * held / out).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        else:
            row["f"] = _amount(c.get("share_income"), "IV column f", negative=True)
            row["g"] = _amount(c.get("share_assets"), "IV column g")
        row["h"] = _percent(c.get("percent"), "IV column h")
        rows.append(row)
    return rows


def part5(*, line1, transactions=(), organizations, filer_501c3, reviewed):
    """line1: {"a".."s": bool}. organizations: {name: {"controlled": bool, "exempt_not_501c3": bool}}
    for every organization listed in Parts II-IV. transactions: {"organization", "type", "amount",
    "method"}."""
    _reviewed(reviewed, "V")
    if type(filer_501c3) is not bool:
        raise refuse(FORM, "V line 2", "State whether the filer is a 501(c)(3).", "Set filer_501c3.")
    if not organizations:
        raise refuse(FORM, "V line 1", "Line 1 applies only when Parts II-IV list an organization.",
                     "Leave Part V blank.")
    for name, facts in organizations.items():
        _flag(facts, "controlled", "V line 2")
        _flag(facts, "exempt_not_501c3", "V line 2")
    if set(line1) != set(TYPES) or any(type(v) is not bool for v in line1.values()):
        raise refuse(FORM, "V line 1", "Lines 1a through 1s each need Yes or No.", "Answer every line.")
    totals = {}
    for t in transactions:
        name, kind = t.get("organization"), t.get("type")
        if name not in organizations:
            raise refuse(FORM, "V line 2 column a", "Organization is not listed in Parts II-IV.",
                         "List it first; disregarded entities are not reported here.")
        if kind not in TYPES or not line1[kind]:
            raise refuse(FORM, "V line 2 column b", "Transaction type is unknown or line 1 says No.",
                         "Correct the type or the line 1 answer.")
        entry = totals.setdefault((name, kind), [ZERO, []])
        entry[0] += _amount(t.get("amount"), "V line 2 column c")
        entry[1].append(_text(t, "method", "V line 2 column d"))
    rows = []
    for (name, kind), (amount, methods) in totals.items():
        facts = organizations[name]
        over = amount > THRESHOLD
        if kind == "a":
            report = facts["controlled"]
        else:
            report = over and (facts["controlled"] or (filer_501c3 and facts["exempt_not_501c3"]))
        if report:
            rows.append({"a": name, "b": kind, "c": amount, "d": "; ".join(dict.fromkeys(methods))})
    return {"1": {k: line1[k] for k in TYPES}, "2": rows}


def part6(partnerships, *, total_assets, total_revenue, reviewed):
    """{"name", "activity", "domicile", "capital_account", "share_revenue", "investment_revenue",
    "held_for_investment": bool, "predominant_income", "all_partners_501c3": bool, "share_income",
    "disproportionate": bool, "code_v", "general_partner": bool, "profits_percent",
    "capital_percent"}. total_assets is Form 990 Part X line 16 (B); total_revenue Part VIII line 12."""
    _reviewed(reviewed, "VI")
    assets = _amount(total_assets, "VI")
    revenue = _amount(total_revenue, "VI")
    by_assets = assets >= revenue
    base = assets if by_assets else revenue
    if not base:
        raise refuse(FORM, "VI", "Total assets and total revenue are both zero.", "Check Form 990.")
    rows, below, excluded = [], [], []
    for p in partnerships:
        row = _ident(p, "VI")
        capital = _amount(p.get("capital_account"), "VI column g", negative=True)
        gross = _amount(p.get("share_revenue"), "VI")
        investment = _amount(p.get("investment_revenue"), "VI")
        if investment > gross:
            raise refuse(FORM, "VI", "Investment income is more than the share of revenue.",
                         "Correct the amounts.")
        if _flag(p, "held_for_investment", "VI") and gross and investment * 100 >= gross * 95:
            excluded.append(row["a"])
            continue
        if not (capital if by_assets else gross) * 100 > base * 5:
            below.append(row["a"])
            continue
        if p.get("predominant_income") not in INCOME:
            raise refuse(FORM, "VI column d", "Predominant income is related, unrelated or excluded.",
                         "Choose one.")
        row.update(
            d=p["predominant_income"], e=_flag(p, "all_partners_501c3", "VI column e"),
            f=_amount(p.get("share_income"), "VI column f", negative=True), g=capital,
            h=_flag(p, "disproportionate", "VI column h"),
            i=NA if p.get("code_v") is None else _amount(p["code_v"], "VI column i", negative=True),
            j=_flag(p, "general_partner", "VI column j"),
            k=max(_percent(p.get("profits_percent"), "VI column k"),
                  _percent(p.get("capital_percent"), "VI column k")))
        rows.append(row)
    return {"rows": rows, "not_over_5_percent": below, "investment_exclusion": excluded,
            "measured_by": "total assets" if by_assets else "total revenue",
            "revision": "Rev. December 2024"}
