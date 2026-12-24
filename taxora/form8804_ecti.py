"""Each foreign partner's share of partnership ECTI for section 1446 (26 CFR 1.1446-2), shaped
for the `ecti` amounts that taxora.form8804 takes.

Sources (read 2026-12-14 at law.cornell.edu):
- 1.1446-2(a): partnership ECTI starts from section 703 taxable income, counts only items effectively
  connected (or treated as effectively connected) with a U.S. trade or business, and is the sum of the
  foreign partners' allocable shares; a deduction left out can still be claimed on the partner's return.
- 1.1446-2(b)(1): a foreign partner's share is its distributive share of effectively connected gross
  income and gain less its distributive share of connected deductions (sections 873(a), 882(c)), with
  allocations respected under section 704(b), special allocations and section 743 adjustments included.
- 1.1446-2(b)(2): income exempt under the Code or a treaty (with a valid Form W-8BEN with a TIN) is left
  out. 1.1446-2(b)(3): depletion without sections 613 and 613A; no section 170 deduction; no section 172
  net operating loss, suspended section 704(d) losses or capital loss carryovers (except under 1.1446-6);
  interest under 1.861-9T(e)(7) or 1.882-5; capital losses only up to the partner's capital gains; no
  personal exemptions or itemized deductions. 1.1446-2(b)(4): credits disregarded.
  Examples 1-3 of (b)(5) are reproduced in the tests.
- 1.1446-3(a)(2)(ii): for a non-corporate partner the partnership may use a preferential section 1(h)
  rate to the extent of the partner's share of that income or gain, without regard to the partner's
  income, but not without documentation of the partner's status.

Effectively connected status, treaty exemption, depletion and interest under the rules above are
reviewed before the amounts are entered. The regulation does not say how an allowed capital loss or
deductions beyond ordinary income reduce the preferential-rate categories, so that split is a
reviewed entry; ECTI is never below zero.
"""
from .individual_payroll import WorkpaperError, shape, ident, reviewed, cents, usd, digest, rows, guided

SOURCE = "26 CFR 1.1446-2, 1.1446-3(a)(2)"
ROOT = ("tax_year", "publicly_traded_partnership", "partners", "scope", "source_id", "reviewed")
SCOPE = ("only_effectively_connected_items", "treaty_and_code_exempt_income_left_out",
         "depletion_without_613_613a_and_interest_per_1_861_9t_or_1_882_5",
         "no_charitable_nol_suspended_loss_carryover_or_itemized_deductions")
PARTNER = ("partner_id", "corporate", "status_documented", "ordinary_income", "gain_28_rate",
           "unrecaptured_1250", "adjusted_net_capital_gain", "capital_loss", "deductions", "reviewed_reduction_split")
GAINS = ("gain_28_rate", "unrecaptured_1250", "adjusted_net_capital_gain")
KINDS = ("ordinary",) + GAINS


def calculate(q, expected_digest):
    """Return each foreign partner's ECTI by Form 8804 kind."""
    if type(expected_digest) is not str or digest(q) != expected_digest:
        raise guided("Form 8804", "Review digest",
            "ECTI input changed after review.",
            "Review the changed input again and recompute its digest.")
    shape(q, ROOT)
    reviewed(q["reviewed"])
    ident(q["source_id"])
    if type(q["tax_year"]) is not int or q["tax_year"] not in (2024, 2025):
        raise guided("Form 8804", "Tax year",
            "ECTI supports tax years 2024 and 2025 only.",
            "Use tax_year 2024 or 2025.")
    shape(q["scope"], SCOPE)
    if any(q["scope"][k] is not True for k in SCOPE):
        raise guided("Form 8804", "Scope",
            "Confirm every 1.1446-2 scope item.",
            "Review and confirm each 1.1446-2 scope item.")
    if type(q["publicly_traded_partnership"]) is not bool:
        raise guided("Form 8804", "Publicly traded",
            "Say whether the partnership is publicly traded.",
            "Answer whether the partnership is publicly traded.")
    out, seen = [], set()
    for p in rows(q["partners"], 500):
        shape(p, PARTNER)
        pid = ident(p["partner_id"])
        if pid in seen:
            raise guided("Form 8804", "Partners",
                "Duplicate foreign partner.",
                "List each foreign partner once.")
        seen.add(pid)
        if type(p["corporate"]) is not bool or type(p["status_documented"]) is not bool:
            raise guided("Form 8804", "Partner facts",
                "Answer corporate and status documented true or false.",
                "Answer corporate and status documented with true or false.")
        ordinary = cents(p["ordinary_income"])
        gains = {k: cents(p[k]) for k in GAINS}
        loss = cents(p["capital_loss"])
        deductions = cents(p["deductions"])
        allowed_loss = min(loss, sum(gains.values()))
        preferential = not p["corporate"] and p["status_documented"] and not q["publicly_traded_partnership"]
        row = {"partner_id": pid, "capital_loss_allowed": usd(allowed_loss),
               "capital_loss_disallowed": usd(loss - allowed_loss)}
        if not preferential:
            total = max(0, ordinary + sum(gains.values()) - allowed_loss - deductions)
            if p["reviewed_reduction_split"] is not None:
                raise guided("Form 8804", "Reduction split",
                    "A reduction split is used only with preferential rates.",
                    "Remove the split, or use preferential rates.")
            ecti = {"ordinary": total, **{k: 0 for k in GAINS}}
            if not p["corporate"] and not p["status_documented"]:
                row["note"] = "No documentation of status: the highest rate applies (1.1446-3(a)(2)(ii))."
        else:
            net_ordinary = ordinary - deductions
            absorb = allowed_loss + max(0, -net_ordinary)
            nonzero = [k for k in GAINS if gains[k]]
            split = p["reviewed_reduction_split"]
            if split is None:
                if absorb and len(nonzero) > 1:
                    raise guided("Form 8804", "Reduction split",
                        "Enter the reviewed split of the capital loss and excess deductions "
                                         "among the preferential-rate gains.",
                        "Enter the reviewed split among the preferential-rate gains.")
                split = {k: (min(absorb, gains[k]) if k in nonzero else 0) for k in GAINS}
            else:
                shape(split, GAINS)
                split = {k: cents(split[k]) for k in GAINS}
            if any(split[k] > gains[k] for k in GAINS):
                raise guided("Form 8804", "Reduction split",
                    "A reduction cannot exceed the gain it reduces.",
                    "Lower the reduction to no more than the gain it reduces.")
            if sum(split.values()) != min(absorb, sum(gains.values())):
                raise guided("Form 8804", "Reduction split",
                    "The reduction split must add up to the capital loss allowed plus the "
                                     "deductions beyond ordinary income, up to the gains.",
                    "Make the split total the allowed capital loss plus excess deductions, up to the gains.")
            ecti = {"ordinary": max(0, net_ordinary), **{k: gains[k] - split[k] for k in GAINS}}
            row["reduction_split"] = {k: usd(v) for k, v in split.items()}
        row["ecti"] = {k: usd(ecti[k]) for k in KINDS}
        row["total_ecti"] = usd(sum(ecti.values()))
        row["corporate"] = p["corporate"]
        out.append(row)
    return {"tax_year": q["tax_year"], "partners": out,
            "partnership_ecti": usd(sum(cents(r["total_ecti"]) for r in out)),
            "review": ["Deductions left out of ECTI may still be claimed on the partner's own return "
                       "(1.1446-2(a)).", "Credits are disregarded in figuring the 1446 tax (1.1446-2(b)(4))."],
            "source": SOURCE}
