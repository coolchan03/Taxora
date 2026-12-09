"""Form 8582 Parts IV to VIII: per-activity allocation of the allowed and unallowed losses (2025).

Method and column definitions are from the printed 2025 Instructions for Form 8582
(https://www.irs.gov/pub/irs-prior/i8582--2025.pdf, sha256 76787e11a385d1205faf70a07924cdec4efd5e66628e6f47e5316d29e6035f71):
Part VI allocates the special allowance by loss ratio over rental activities; Part VII
allocates unallowed losses (column c = ratio x (line 3 loss - line 9 allowance)); Part VIII
gives allowed = net loss plus prior unallowed minus unallowed. Part IX (losses reported on
two forms) and prior-year CRD are refused, not built. Review-only.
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
        if a.get("split_forms"):
            _refused("Part IX", f"Activity {a['name']!r} reports losses on two forms; Part IX is not built.",
                     "Complete the Part IX two-form activity calculation before allocating this activity.")
        if a["kind"] not in ("rental", "other"):
            _refused("activity", f"Activity {a['name']!r}: kind must be rental or other.",
                     "Classify the activity as rental or other passive activity before allocating it.")
        cur = money(a["current"])
        prior = money(a.get("prior", "0"))
        if prior < 0:
            _refused("Part VIII", f"Activity {a['name']!r}: prior unallowed loss must be positive.",
                     "Enter a zero or positive prior unallowed loss amount.")
        income = max(cur, Decimal("0"))
        loss = max(-cur, Decimal("0"))
        overall = income - loss - prior
        rows.append(dict(name=a["name"], kind=a["kind"], form=a.get("form", ""),
                         income=income, loss=loss, prior=prior, overall=overall))

    def tot(kind, key):
        return sum((r[key] for r in rows if r["kind"] == kind), Decimal("0"))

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
                "all_allowed": True, "part6": [], "part7": [], "part8": [], "unallowed": "0.00"}

    # Part VI: rental activities with an overall loss share the special allowance by ratio.
    rental_losses = [r for r in rows if r["kind"] == "rental" and r["overall"] < 0]
    rental_total = sum((-r["overall"] for r in rental_losses), Decimal("0"))
    part6 = []
    for r in rental_losses:
        loss = -r["overall"]
        ratio = loss / rental_total
        allowance = _q(ratio * line9)
        part6.append(dict(name=r["name"], col_a=f"{loss:.2f}", ratio=f"{ratio:.4f}",
                          col_c=f"{allowance:.2f}", col_d=f"{_q(loss - allowance):.2f}"))
    if line9 > 0 and rental_losses:
        vii_basis = {r["name"]: Decimal(p["col_d"]) for r, p in zip(rental_losses, part6)}
    else:
        vii_basis = {r["name"]: -r["overall"] for r in rental_losses}

    # Part VII: all overall-loss activities; column c = ratio x (|line 3| - line 9).
    seven = []
    for r in rows:
        if r["kind"] == "other" and r["overall"] < 0:
            seven.append((r, -r["overall"]))
        elif r["kind"] == "rental" and r["overall"] < 0:
            seven.append((r, vii_basis[r["name"]]))
    total7 = sum((v for _, v in seven), Decimal("0"))
    residual = abs(line3) - line9
    part7 = []
    for r, v in seven:
        ratio = v / total7 if total7 else Decimal("0")
        unallowed = _q(ratio * residual)
        part7.append((r, v, unallowed))

    # Part VIII: allowed = (net loss + prior unallowed) - unallowed.
    part8 = []
    for r, v, unallowed in part7:
        col_a = r["loss"] + r["prior"]
        part8.append(dict(name=r["name"], form=r["form"], col_a=f"{col_a:.2f}",
                          col_b=f"{unallowed:.2f}", col_c=f"{col_a - unallowed:.2f}"))
    allowed_total = sum((money(x["col_c"]) for x in part8), Decimal("0"))
    expected = line9 + line10
    if allowed_total != expected:
        _refused("Part VIII", f"Allocation does not reconcile: allowed {allowed_total:.2f} vs line 9 plus income {expected:.2f}.",
                 "Review activity amounts and allocation ratios until Part VIII reconciles.")
    unallowed_total = sum((u for _, _, u in part7), Decimal("0"))
    return {"line3": f"{line3:.2f}", "line9": f"{line9:.2f}", "line11": f"{allowed_total:.2f}",
            "all_allowed": False, "part6": part6,
            "part7": [dict(name=r["name"], col_a=f"{v:.2f}", col_c=f"{u:.2f}") for r, v, u in part7],
            "part8": part8, "unallowed": f"{unallowed_total:.2f}"}
