"""Form 8582 Parts IV to IX: per-activity and per-form passive-loss allocations (2025).

Method and column definitions are from the printed 2025 Instructions for Form 8582
(https://www.irs.gov/pub/irs-prior/i8582--2025.pdf, sha256 76787e11a385d1205faf70a07924cdec4efd5e66628e6f47e5316d29e6035f71):
Part VI allocates the special allowance by loss ratio over rental activities; Part VII
allocates unallowed losses (column c = ratio x (line 3 loss - line 9 allowance)); Parts VIII
and IX allocate allowed and unallowed losses to reporting forms. Prior-year CRD is refused.
Review-only.
"""
from decimal import Decimal, ROUND_HALF_UP
from taxora.money import money
from taxora.form8582 import form8582, Form8582Error
from taxora.diagnostics import make


def _q(x):
    return x.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _refused(line, message, fix):
    raise Form8582Error(make("blocker", "Form 8582", line, message, fix))


def allocate_8582(*, filing_status, magi, activities, lived_with_spouse=False) -> dict:
    rows = []
    for a in activities:
        if not isinstance(a, dict):
            _refused("activity", "Each Form 8582 activity must be a mapping.",
                     "Provide reviewed activity records with name, kind, current, and prior fields.")
        required_activity = {"name", "kind", "current", "prior", "form"}
        if not required_activity.issubset(a):
            _refused("activity", "Form 8582 activity record is missing required fields.",
                     "Provide name, kind, current, prior, and form for every activity.")
        if not isinstance(a["name"], str) or not a["name"].strip():
            _refused("activity", "Form 8582 activity name is required.",
                     "Provide the reviewed activity name used on the form.")
        if a["kind"] not in ("rental", "other"):
            _refused("activity", f"Activity {a['name']!r}: kind must be rental or other.",
                     "Classify the activity as rental or other passive activity before allocating it.")
        cur = money(a["current"])
        prior = money(a["prior"])
        if prior < 0:
            _refused("Part VIII", f"Activity {a['name']!r}: prior unallowed loss must be positive.",
                     "Enter a zero or positive prior unallowed loss amount.")
        parts = a.get("parts")
        if parts is None:
            income = max(cur, Decimal("0"))
            loss = max(-cur, Decimal("0"))
            part_rows = None
        else:
            if not isinstance(parts, list) or not parts:
                _refused("Part IX", f"Activity {a['name']!r}: form-level records must be a nonempty list.",
                         "Provide each reviewed form or schedule row with nonnegative loss, prior loss, and income.")
            if len(parts) < 2:
                _refused("Part IX", f"Activity {a['name']!r}: Part IX requires at least two reporting rows.",
                         "Use Part VIII for an activity reported on only one form or schedule.")
            part_rows = []
            for p in parts:
                if not isinstance(p, dict) or not {"form", "loss", "prior", "income"}.issubset(p):
                    _refused("Part IX", f"Activity {a['name']!r}: a form-level record is incomplete.",
                             "Provide form, loss, prior, and income for each Part IX row.")
                if not isinstance(p["form"], str) or not p["form"].strip():
                    _refused("Part IX", f"Activity {a['name']!r}: a form or schedule name is required.",
                             "Identify the form, schedule, and part for each Part IX row.")
                part_loss, part_prior, part_income = (money(p[key]) for key in ("loss", "prior", "income"))
                if min(part_loss, part_prior, part_income) < 0:
                    _refused("Part IX", f"Activity {a['name']!r}: form-level amounts must be nonnegative.",
                             "Enter losses, prior unallowed losses, and income as positive amounts in Part IX.")
                line1a = part_loss + part_prior
                net_loss = max(Decimal("0"), line1a - part_income)
                part_rows.append(dict(form=p["form"].strip(), loss=part_loss, prior=part_prior,
                                      income=part_income, line1a=line1a, line1c=net_loss))
            part_current = sum((p["income"] - p["loss"] for p in part_rows), Decimal("0"))
            part_prior = sum((p["prior"] for p in part_rows), Decimal("0"))
            if part_current != cur or part_prior != prior:
                _refused("Part IX", f"Activity {a['name']!r}: form-level rows do not reconcile to the activity totals.",
                         "Ensure form-level income less losses equals current activity net income and prior losses sum to the activity prior amount.")
            income = sum((p["income"] for p in part_rows), Decimal("0"))
            loss = sum((p["loss"] for p in part_rows), Decimal("0"))
        overall = income - loss - prior
        rows.append(dict(name=a["name"], kind=a["kind"], form=a.get("form", ""),
                         income=income, loss=loss, prior=prior, overall=overall, parts=part_rows))

    def tot(kind, key):
        return sum((r[key] for r in rows if r["kind"] == kind), Decimal("0"))

    # Form 8582 Part I separately includes current losses and prior unallowed losses.
    rental_income, rental_loss, rental_prior = tot("rental", "income"), tot("rental", "loss"), tot("rental", "prior")
    other_income, other_loss, other_prior = tot("other", "income"), tot("other", "loss"), tot("other", "prior")

    base = form8582(filing_status=filing_status, magi=magi,
                    rental_income=str(rental_income), rental_loss=str(-rental_loss), rental_prior=str(-rental_prior),
                    other_income=str(other_income), other_loss=str(-other_loss), other_prior=str(-other_prior),
                    lived_with_spouse=lived_with_spouse)
    line3 = money(base["line3"])
    line9 = money(base["line9"]) if not base.get("all_allowed") else Decimal("0")
    line10 = money(base["line10"])

    if base.get("all_allowed"):
        return {"line3": base["line3"], "line9": "0.00", "line11": f"{_q(line10):.2f}",
                "all_allowed": True, "part6": [], "part7": [], "part8": [], "part9": [], "unallowed": "0.00"}

    # Part VI: rental activities with an overall loss share the special allowance by ratio.
    rental_losses = [r for r in rows if r["kind"] == "rental" and r["overall"] < 0]
    rental_total = sum((-r["overall"] for r in rental_losses), Decimal("0"))
    part6 = []
    allocated_allowance = Decimal("0")
    for index, r in enumerate(rental_losses):
        loss = -r["overall"]
        ratio = loss / rental_total
        allowance = (line9 - allocated_allowance if index == len(rental_losses) - 1
                     else _q(ratio * line9))
        allocated_allowance += allowance
        part6.append(dict(name=r["name"], col_a=f"{loss:.2f}", ratio=f"{ratio:.4f}",
                          col_c=f"{allowance:.2f}", col_d=f"{_q(loss - allowance):.2f}"))
    if line9 > 0 and rental_losses:
        vii_basis = {id(r): Decimal(p["col_d"]) for r, p in zip(rental_losses, part6)}
    else:
        vii_basis = {id(r): -r["overall"] for r in rental_losses}

    # Part VII allocates the Form 8582 line 3 loss less line 9.
    seven = []
    for r in rows:
        if r["kind"] == "other" and r["overall"] < 0:
            seven.append((r, -r["overall"]))
        elif r["kind"] == "rental" and r["overall"] < 0:
            seven.append((r, vii_basis[id(r)] + r["prior"]))
    total7 = sum((v for _, v in seven), Decimal("0"))
    residual = abs(line3) - line9
    part7 = []
    allocated_unallowed = Decimal("0")
    for index, (r, v) in enumerate(seven):
        ratio = v / total7 if total7 else Decimal("0")
        unallowed = (residual - allocated_unallowed if index == len(seven) - 1
                     else _q(ratio * residual))
        allocated_unallowed += unallowed
        part7.append((r, v, unallowed))

    # Part VIII: allowed = (net loss + prior unallowed) - unallowed.
    part8 = []
    part9 = []
    for r, v, unallowed in part7:
        col_a = r["loss"] + r["prior"]
        if r["parts"] is None:
            part8.append(dict(name=r["name"], form=r["form"], col_a=f"{col_a:.2f}",
                              col_b=f"{unallowed:.2f}", col_c=f"{col_a - unallowed:.2f}"))
            continue
        eligible = [p for p in r["parts"] if p["line1c"] > 0]
        total_net_loss = sum((p["line1c"] for p in eligible), Decimal("0"))
        if total_net_loss <= 0:
            _refused("Part IX", f"Activity {r['name']!r}: Part IX has no net form-level losses.",
                     "Reconcile form-level losses and income to the activity loss.")
        allocated = Decimal("0")
        for index, p in enumerate(eligible):
            net_loss = p["line1c"]
            disallowed = (unallowed - allocated if index == len(eligible) - 1
                          else _q(unallowed * net_loss / total_net_loss))
            allocated += disallowed
            allowed = p["line1a"] - disallowed
            part9.append(dict(name=r["name"], form=p["form"], col_a=f"{p['line1a']:.2f}",
                              col_b=f"{p['income']:.2f}", ratio=f"{net_loss / total_net_loss:.4f}",
                              col_d=f"{disallowed:.2f}", col_e=f"{allowed:.2f}",
                              line1c=f"{net_loss:.2f}"))
        part9.extend(dict(name=r["name"], form=p["form"], col_a=f"{p['line1a']:.2f}",
                          col_b=f"{p['income']:.2f}", ratio="0.0000", col_d="0.00",
                          col_e=f"{p['line1a']:.2f}",
                          line1c=f"{p['line1c']:.2f}")
                      for p in r["parts"] if p["line1c"] == 0)
    unallowed_total = sum((u for _, _, u in part7), Decimal("0"))
    line11 = line9 + line10
    return {"line3": f"{line3:.2f}", "line9": f"{line9:.2f}", "line11": f"{line11:.2f}",
            "all_allowed": False, "part6": part6,
            "part7": [dict(name=r["name"], col_a=f"{v:.2f}", col_c=f"{u:.2f}") for r, v, u in part7],
            "part8": part8, "part9": part9, "unallowed": f"{unallowed_total:.2f}"}
