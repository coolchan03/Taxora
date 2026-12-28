"""Form 8582 Parts IV to VIII: per-activity allocation of the allowed and unallowed losses (2025).

Method and column definitions are from the printed 2025 Instructions for Form 8582
(https://www.irs.gov/pub/irs-prior/i8582--2025.pdf, sha256 76787e11a385d1205faf70a07924cdec4efd5e66628e6f47e5316d29e6035f71):
Part VI allocates the special allowance by loss ratio over rental activities; Part VII
allocates unallowed losses (column c = ratio x (line 3 loss - line 9 allowance)); Part VIII
gives allowed = net loss plus prior unallowed minus unallowed. Part IX, for an activity whose
losses go on two or more forms or schedules (or separate parts such as Form 8949 28% and
non-28% losses): column (b) = line 1a less line 1b (not below zero), column (c) = its share of
the column (b) total, column (d) = that share of the activity's Part VII unallowed loss, and
column (e) = line 1a less column (d). Column (d) is rounded to cents with any last-cent
difference distributed by largest remainder to reconcile to Part VII (implementation choice, the
instructions give no rounding rule). Prior-year CRD is not allocated here. Review-only.
"""
from decimal import Decimal, ROUND_HALF_UP
from taxora.money import money
from taxora.form8582 import form8582, Form8582Error


def _q(x):
    return x.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _share(amount, weights):
    """Apportion integer cents, using input order only to break equal remainders."""
    units = [int(x * 100) for x in weights]
    target = int(_q(amount) * 100)
    total = sum(units)
    if target < 0 or target > total or any(x < 0 for x in units):
        raise Form8582Error("Allocation exceeds the available activity balances.")
    if total == 0:
        return [Decimal("0.00")] * len(units)
    parts = [divmod(target * n, total) for n in units]
    amounts = [q for q, _ in parts]
    order = sorted(range(len(units)), key=lambda i: -parts[i][1])
    for i in order[:target - sum(amounts)]:
        amounts[i] += 1
    return [Decimal(n).scaleb(-2) for n in amounts]


def _part9_rows(name, forms, overall):
    if len(forms) < 2:
        raise Form8582Error(f"Activity {name!r}: Part IX needs two or more forms or schedules.")
    out = []
    for f in forms:
        a1 = money(f["loss_and_prior"])
        b1 = money(f.get("income", "0"))
        if a1 < 0 or b1 < 0:
            raise Form8582Error(f"Activity {name!r}: Part IX amounts are entered as positive numbers.")
        out.append(dict(form=f["form"], a1=a1, b1=b1, b=max(Decimal("0"), a1 - b1)))
    if sum((f["b1"] - f["a1"] for f in out), Decimal("0")) != overall:
        raise Form8582Error(f"Activity {name!r}: Part IX lines 1a and 1b do not add to the "
                            "activity's overall gain or loss.")
    return out


def _part9(row, unallowed):
    total = sum((f["b"] for f in row["forms"]), Decimal("0"))
    lines = []
    shares = _share(unallowed, [f["b"] for f in row["forms"]])
    for i, f in enumerate(row["forms"]):
        ratio = f["b"] / total
        d = shares[i]
        lines.append(dict(form=f["form"], col_a_1a=f"{f['a1']:.2f}", col_a_1b=f"{f['b1']:.2f}",
                          col_b=f"{f['b']:.2f}", ratio=f"{ratio:.4f}", col_d=f"{d:.2f}",
                          col_e=f"{f['a1'] - d:.2f}"))
    return {"name": row["name"], "unallowed": f"{unallowed:.2f}", "lines": lines}


def allocate_8582(*, filing_status, magi, activities, lived_with_spouse=False) -> dict:
    rows = []
    seen = set()
    for a in activities:
        name = a.get("name")
        if not isinstance(name, str) or not name.strip() or name.strip() in seen:
            raise Form8582Error("Each activity needs a distinct nonblank name.")
        seen.add(name.strip())
        if a.get("split_forms") and not a.get("forms"):
            raise Form8582Error(f"Activity {a['name']!r} reports losses on two forms; "
                                "list them under 'forms' for Part IX.")
        if a["kind"] not in ("rental", "other"):
            raise Form8582Error(f"Activity {a['name']!r}: kind must be rental or other.")
        cur = money(a["current"])
        prior = money(a.get("prior", "0"))
        if prior < 0:
            raise Form8582Error(f"Activity {a['name']!r}: prior unallowed loss must be positive.")
        income = max(cur, Decimal("0"))
        loss = max(-cur, Decimal("0"))
        overall = income - loss - prior
        forms = a.get("forms") or []
        if forms:
            forms = _part9_rows(a["name"], forms, overall)
        rows.append(dict(name=a["name"], kind=a["kind"], form=a.get("form", ""),
                         income=income, loss=loss, prior=prior, overall=overall, forms=forms))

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
    shares = _share(line9, [-r["overall"] for r in rental_losses])
    for r, allowance in zip(rental_losses, shares):
        loss = -r["overall"]
        ratio = loss / rental_total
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
    shares = _share(residual, [v for _, v in seven])
    for (r, v), unallowed in zip(seven, shares):
        part7.append((r, v, unallowed))

    # Part VIII: allowed = (net loss + prior unallowed) - unallowed.
    part8 = []
    for r, v, unallowed in part7:
        col_a = r["loss"] + r["prior"]
        part8.append(dict(name=r["name"], form=r["form"], col_a=f"{col_a:.2f}",
                          col_b=f"{unallowed:.2f}", col_c=f"{col_a - unallowed:.2f}"))
    # Income may absorb prior losses within an activity that has no overall loss.
    absorbed = sum((r["prior"] for r in rows if r["overall"] >= 0), Decimal("0"))
    allowed_total = sum((money(x["col_c"]) for x in part8), absorbed)
    expected = line9 + line10
    if allowed_total != expected:
        raise Form8582Error(
            f"Allocation does not reconcile: allowed {allowed_total:.2f} vs line 9 plus income {expected:.2f}.")
    unallowed_total = sum((u for _, _, u in part7), Decimal("0"))
    part9 = [_part9(r, u) for r, _, u in part7 if r["forms"]]
    return {"part9": part9,"line3": f"{line3:.2f}", "line9": f"{line9:.2f}", "line11": f"{allowed_total:.2f}",
            "all_allowed": False, "part6": part6,
            "part7": [dict(name=r["name"], col_a=f"{v:.2f}", col_c=f"{u:.2f}") for r, v, u in part7],
            "part8": part8, "unallowed": f"{unallowed_total:.2f}"}
