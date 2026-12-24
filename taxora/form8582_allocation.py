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
difference put on the final form so the column adds to the Part VII amount (my reading; the
instructions give no rounding rule). Review-only.
Prior-year unallowed CRD (2026-12-24, same instructions, Parts VI-VIII and the Line 9 Worksheet): a rental activity's
`prior_crd` goes into Part I line 3 and the Line 9 Worksheet (form8582 prior_crd); the first Part VI shares the smaller
of lines 4 and 8 among the rental losses and a second Part VI shares Worksheet line D among the CRD amounts; Part VII
takes each column (d) as its own line (the CRD lines marked "CRD"), and Part VIII shows each CRD on its own line.
Refused: CRD for an "other" (Part V) activity, which the instructions route through Part V and this build doesn't.
"""
from decimal import Decimal, ROUND_HALF_UP
from taxora.money import money
from taxora.form8582 import form8582, Form8582Error


def _q(x):
    return x.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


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
    lines, given = [], Decimal("0")
    last = max(i for i, f in enumerate(row["forms"]) if f["b"] > 0)
    for i, f in enumerate(row["forms"]):
        ratio = f["b"] / total
        d = Decimal("0") if f["b"] == 0 else (unallowed - given if i == last else _q(ratio * unallowed))
        given += d
        lines.append(dict(form=f["form"], col_a_1a=f"{f['a1']:.2f}", col_a_1b=f"{f['b1']:.2f}",
                          col_b=f"{f['b']:.2f}", ratio=f"{ratio:.4f}", col_d=f"{d:.2f}",
                          col_e=f"{f['a1'] - d:.2f}"))
    return {"name": row["name"], "unallowed": f"{unallowed:.2f}", "lines": lines}


def allocate_8582(*, filing_status, magi, activities, lived_with_spouse=False) -> dict:
    rows = []
    for a in activities:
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
        crd = money(a.get("prior_crd", "0"))
        if crd < 0:
            raise Form8582Error(f"Activity {a['name']!r}: prior-year unallowed CRD must be positive.")
        if crd and a["kind"] != "rental":
            raise Form8582Error(f"Activity {a['name']!r}: prior-year CRD for a Part V activity is not built.")
        if crd and forms:
            raise Form8582Error(f"Activity {a['name']!r}: prior-year CRD with Part IX forms is not built.")
        rows.append(dict(name=a["name"], kind=a["kind"], form=a.get("form", ""),
                         income=income, loss=loss, prior=prior, overall=overall, forms=forms, crd=crd))

    def tot(kind, key):
        return sum((r[key] for r in rows if r["kind"] == kind), Decimal("0"))

    rental_income, rental_loss, rental_prior = tot("rental", "income"), tot("rental", "loss"), tot("rental", "prior")
    other_income, other_loss, other_prior = tot("other", "income"), tot("other", "loss"), tot("other", "prior")

    base = form8582(filing_status=filing_status, magi=magi,
                    rental_income=str(rental_income), rental_loss=str(-rental_loss), rental_prior=str(-rental_prior),
                    other_income=str(other_income), other_loss=str(-other_loss), other_prior=str(-other_prior),
                    lived_with_spouse=lived_with_spouse, prior_crd=str(tot("rental", "crd")))
    line3 = money(base["line3"])
    line9 = money(base["line9"]) if not base.get("all_allowed") else Decimal("0")
    line10 = money(base["line10"])

    if base.get("all_allowed"):
        return {"line3": base["line3"], "line9": "0.00", "line11": f"{_q(line10):.2f}",
                "all_allowed": True, "part6": [], "part7": [], "part8": [], "unallowed": "0.00"}

    # Part VI: rental activities with an overall loss share the special allowance by ratio (with CRD, the smaller of
    # lines 4 and 8); a second Part VI shares the CRD allowance (Worksheet line D) among the CRD amounts.
    crd_allowed = money(base.get("crd_allowed", "0.00"))
    first_share = line9 - crd_allowed
    rental_losses = [r for r in rows if r["kind"] == "rental" and r["overall"] < 0]
    rental_total = sum((-r["overall"] for r in rental_losses), Decimal("0"))
    part6 = []
    for r in rental_losses:
        loss = -r["overall"]
        ratio = loss / rental_total
        allowance = _q(ratio * first_share)
        part6.append(dict(name=r["name"], col_a=f"{loss:.2f}", ratio=f"{ratio:.4f}",
                          col_c=f"{allowance:.2f}", col_d=f"{_q(loss - allowance):.2f}"))
    if first_share > 0 and rental_losses:
        vii_basis = {r["name"]: Decimal(p["col_d"]) for r, p in zip(rental_losses, part6)}
    else:
        vii_basis = {r["name"]: -r["overall"] for r in rental_losses}
    crd_rows = [r for r in rows if r["crd"] > 0]
    crd_total = sum((r["crd"] for r in crd_rows), Decimal("0"))
    part6_crd = []
    for r in crd_rows:
        ratio = r["crd"] / crd_total
        allowance = _q(ratio * crd_allowed)
        part6_crd.append(dict(name=r["name"] + " CRD", col_a=f"{r['crd']:.2f}", ratio=f"{ratio:.4f}",
                              col_c=f"{allowance:.2f}", col_d=f"{_q(r['crd'] - allowance):.2f}"))

    # Part VII: all overall-loss activities and the CRD lines; column c = ratio x (|line 3| - line 9).
    seven = []
    for r in rows:
        if r["kind"] == "other" and r["overall"] < 0:
            seven.append((r, -r["overall"]))
        elif r["kind"] == "rental" and r["overall"] < 0:
            seven.append((r, vii_basis[r["name"]]))
    for r, p in zip(crd_rows, part6_crd):
        seven.append((dict(r, name=p["name"], loss=Decimal("0"), prior=r["crd"], forms=[]), Decimal(p["col_d"])))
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
        raise Form8582Error(
            f"Allocation does not reconcile: allowed {allowed_total:.2f} vs line 9 plus income {expected:.2f}.")
    unallowed_total = sum((u for _, _, u in part7), Decimal("0"))
    part9 = [_part9(r, u) for r, _, u in part7 if r["forms"]]
    return {"part9": part9,"line3": f"{line3:.2f}", "line9": f"{line9:.2f}", "line11": f"{allowed_total:.2f}",
            "all_allowed": False, "part6": part6, "part6_crd": part6_crd,
            "part7": [dict(name=r["name"], col_a=f"{v:.2f}", col_c=f"{u:.2f}") for r, v, u in part7],
            "part8": part8, "unallowed": f"{unallowed_total:.2f}"}
