"""Section 1446 withholding tax on foreign partners' effectively connected taxable income (ECTI):
Form 8804 Part III and each foreign partner's Form 8805 line 10.

Sources (read 2026-12-14):
- Form 8804 (Rev. December 2025), irs.gov/pub/irs-prior/f8804--2025.pdf, pinned in
  data/irs-2025-pdf-sha256.json (read 2026-12-22): lines 3a-3c counts; 4a-4t (ECTI allocable to
  corporate partners; to non-corporate partners other than on 4i, 4m and 4q; 28% rate gain;
  unrecaptured section 1250 gain; adjusted net capital gain including qualified dividend income and
  net section 1231 gain), each followed by a reduction for state and local taxes under Regulations
  section 1.1446-6(c)(1)(iii), a reduction for certified foreign partner-level items submitted on
  Form 8804-C, and a line that combines the three; 5a-5e multiply those results by 21%, 37%, 28%,
  25% and 20%; 5f adds them; 6a-6g payments and credits; 7 adds 6a-6g; 8 the Schedule A (Form 8804)
  penalty; 9 = 5f + 8; 10 balance due; 11 overpayment; 12 the part of line 11 allocated to partners
  on Forms 8805; 13 = 11 - 12; 14a the part of line 13 to be refunded; 15 = 13 - 14a credited to
  next year. The 2025 instructions are not served (404), so the rules below come from the 12/2026
  instructions; on 2026-12-24 they were also found word for word in the Rev. November 2022
  instructions (irs-prior i8804--2022.pdf, SHA-256 3ee8f92f...d0dd, in the niche manifest): 21% and
  37% with preferential rates only where the partner would get them, a PTP at 37%/21% without
  preferential rates, no negative entries on lines 4a, 4e, 4i, 4m and 4q, the 1.1446-6(c)(1)(ii)
  certificate leaving a partner's ECTI out of line 4, and Form 8805 line 10's reductions. Since the
  revisions on either side of 2025 agree, the 2025 text very likely does too.
- Instructions for Forms 8804, 8805 and 8813 (Revised 12/2026, irs.gov/instructions/i8804): 21% for
  corporate partners; 37% generally for non-corporate partners, with the preferential rates only for
  income the partner would get a preferential rate on (Regulations 1.1446-3(a)(2)); a publicly traded
  partnership uses 37% and 21% with no preferential rates; amounts on lines 4a, 4e, 4i, 4m and 4q are
  not negative; Form 8805 line 10 applies the same reductions and rates to each partner's ECTI.

Tax year 2024 (added 2026-12-24) files Form 8804 (Rev. November 2022), irs-prior f8804--2022.pdf, pinned in
the niche manifest as f8804--rev11-2022.pdf: the same Part III lines 4a-5f and rates, lines 6a-13 and 15, with
the refund on line 14 (14a in Rev. December 2025); its instructions (Rev. November 2022, i8804--2022.pdf) are
the ones quoted above. The Schedule A penalty on line 8 is entered.

A partner for whom the partnership relied on a certificate under 1.1446-6(c)(1)(ii) (optional
``de_minimis_certificate`` true; see taxora/form8804c.py) is left out of the line 4 ECTI and gets -0-
on Form 8805 line 10, though a Form 8805 is still completed with the certificate and a computation
attached (Instructions for Forms 8804, 8805 and 8813, lines 4 and Form 8805 line 10).

Reductions are reviewed amounts and cannot exceed the ECTI they reduce. Each Form 8805 is figured on
the partner's own amounts; Form 8804 line 5 is figured on the totals, so the two can differ by
rounding cents, which is reported. Installment payments (Form 8813) and the Schedule A penalty
are reviewed inputs.
"""
from .individual_payroll import WorkpaperError, shape, ident, reviewed, cents, usd, digest, rows, rate, guided

SOURCE = "Form 8804 (Rev. 12-2025) Part III; Instructions for Forms 8804, 8805 and 8813 (Rev. 12/2026)"
ROOT = ("tax_year", "publicly_traded_partnership", "partners", "payments", "schedule_a_penalty", "allocated_to_partners",
        "source_id", "reviewed")
PARTNER = ("partner_id", "corporate", "ecti", "state_local_reduction", "certified_reduction")
KINDS = ("ordinary", "gain_28_rate", "unrecaptured_1250", "adjusted_net_capital_gain")
# Form 8804 line groups: (ECTI line, reductions, combined line, tax line, rate in percent)
GROUPS = {"corporate": ("4a", "4b", "4c", "4d", "5a", 21), "ordinary": ("4e", "4f", "4g", "4h", "5b", 37),
          "gain_28_rate": ("4i", "4j", "4k", "4l", "5c", 28),
          "unrecaptured_1250": ("4m", "4n", "4o", "4p", "5d", 25),
          "adjusted_net_capital_gain": ("4q", "4r", "4s", "4t", "5e", 20)}
PAYMENTS = ("6a", "6b", "6c", "6d", "6e", "6f", "6g")


def _group(corporate, kind, ptp):
    if corporate:
        return "corporate"
    if ptp:
        return "ordinary"  # no preferential rates for a PTP
    return kind


def _amounts(v, label):
    shape(v, KINDS)
    return {k: cents(v[k]) for k in KINDS}


def calculate(q, expected_digest):
    """Return Form 8804 lines 4a-13 and each partner's Form 8805 line 10.

    Optional q["refund"] is line 14a; it adds lines 14a and 15. "part3_line3" holds the line 3a and
    3b counts; line 3c (Forms 8804-C attached) is not counted here.
    """
    if type(expected_digest) is not str or digest(q) != expected_digest:
        raise guided("Form 8804", "Review digest",
            "Form 8804 input changed after review.",
            "Review the changed input again and recompute its digest.")
    shape(q, ROOT + ("refund",) if type(q) is dict and "refund" in q else ROOT)
    reviewed(q["reviewed"])
    ident(q["source_id"])
    if type(q["tax_year"]) is not int or q["tax_year"] not in (2024, 2025):
        raise guided("Form 8804", "Tax year",
            "Form 8804 is supported for tax years 2024 (Rev. November 2022) and 2025 (Rev. December 2025).",
            "Use tax_year 2024 or 2025.")
    ptp = q["publicly_traded_partnership"]
    if type(ptp) is not bool:
        raise guided("Form 8804", "Publicly traded",
            "Say whether the partnership is publicly traded.",
            "Answer whether the partnership is publicly traded.")
    sums = {g: [0, 0, 0] for g in GROUPS}
    out, ids = [], set()
    for p in rows(q["partners"], 5000):
        shape(p, PARTNER + ("de_minimis_certificate",) if type(p) is dict and "de_minimis_certificate" in p else PARTNER)
        dm = p.get("de_minimis_certificate", False)
        if type(dm) is not bool:
            raise guided("Form 8804", "De minimis certificate",
                "Say whether a de minimis certificate is relied on for the partner.",
                "Answer whether a certificate is relied on for this partner.")
        pid = ident(p["partner_id"])
        if pid in ids:
            raise guided("Form 8804", "Forms 8805",
                "Form 8804 lists a foreign partner twice.",
                "List each foreign partner once.")
        ids.add(pid)
        if type(p["corporate"]) is not bool:
            raise guided("Form 8804", f"Form 8805 {pid}",
                f"Form 8805 for {pid}: say whether the partner is a corporation.",
                "Answer whether the partner is a corporation.")
        ecti = _amounts(p["ecti"], "ECTI")
        state = _amounts(p["state_local_reduction"], "state and local reduction")
        cert = _amounts(p["certified_reduction"], "certified reduction")
        own = {g: [0, 0, 0] for g in GROUPS}
        if dm and (p["corporate"] or ptp or any(state.values()) or any(cert.values())):
            raise guided("Form 8804", f"Form 8805 {pid}",
                f"Form 8805 for {pid}: a de minimis certificate is for a nonresident alien individual "
                                 "in a partnership that is not publicly traded, with no other reductions.",
                "Remove the de minimis certificate; its conditions are not met.")
        for k in KINDS:
            if state[k] + cert[k] > ecti[k]:
                raise guided("Form 8804", f"Form 8805 {pid}",
                    f"Form 8805 for {pid}: reductions to {k} exceed its ECTI.",
                    "Lower the reductions to no more than the partner's ECTI in that category.")
            g = _group(p["corporate"], k, ptp)
            for i, v in enumerate((ecti[k], state[k], cert[k])):
                own[g][i] += v
                if not dm:
                    sums[g][i] += v
        tax = 0
        lines = {}
        for g, (a, _, _, _, _, pct) in GROUPS.items():
            net = own[g][0] - own[g][1] - own[g][2]
            if own[g][0]:
                lines[g] = {"ecti": usd(own[g][0]), "net": usd(net), "rate": f"{pct}%",
                            "tax": usd(rate(net, pct, 100))}
                tax += rate(net, pct, 100)
        if dm:
            tax = 0
            for v in lines.values():
                v["tax"] = usd(0)
        out.append({"partner_id": pid, "corporate": p["corporate"], "by_rate": lines, "line_10": usd(tax),
                    "de_minimis_certificate": dm, "_tax": tax})
    if not out:
        raise guided("Form 8804", "Line 4",
            "Form 8804 needs at least one foreign partner's ECTI.",
            "Add at least one foreign partner's ECTI.")
    lines = {}
    for g, (a, b, c, d, t, pct) in GROUPS.items():
        e, s, r = sums[g]
        lines[a], lines[b], lines[c] = e, -s, -r
        lines[d] = e - s - r
        lines[t] = rate(lines[d], pct, 100)
    lines["5f"] = sum(lines[GROUPS[g][4]] for g in GROUPS)
    pay = q["payments"]
    shape(pay, PAYMENTS)
    for k in PAYMENTS:
        lines[k] = cents(pay[k])
    lines["7"] = sum(lines[k] for k in PAYMENTS)
    lines["8"] = cents(q["schedule_a_penalty"])
    lines["9"] = lines["5f"] + lines["8"]
    lines["10"] = max(0, lines["9"] - lines["7"])
    lines["11"] = max(0, lines["7"] - lines["9"])
    lines["12"] = cents(q["allocated_to_partners"])
    if lines["12"] > lines["11"]:
        raise guided("Form 8804", "Line 12",
            "Form 8804 line 12 cannot be more than the line 11 overpayment.",
            "Lower line 12 to no more than the line 11 overpayment.")
    lines["13"] = lines["11"] - lines["12"]
    if "refund" in q:
        lines["14a"] = cents(q["refund"])
        if lines["14a"] > lines["13"]:
            raise guided("Form 8804", "Line 14a",
                "Form 8804 line 14a cannot be more than line 13.",
                "Lower the refund to no more than line 13.")
        lines["15"] = lines["13"] - lines["14a"]
    partner_total = sum(p.pop("_tax") for p in out)
    review = []
    if partner_total != lines["5f"]:
        review.append(f"Forms 8805 line 10 add up to {usd(partner_total)}; Form 8804 line 5f is {usd(lines['5f'])} "
                      "(rounding on totals).")
    if lines["8"]:
        review.append("Attach Schedule A (Form 8804) for the line 8 penalty and check the box on line 8.")
    if any(sums[g][1] for g in GROUPS):
        review.append("Attach the state and local tax reduction calculation to Forms 8805 and 8813.")
    if any(p["de_minimis_certificate"] for p in out):
        review.append("Attach the Form 8804-C relied on for no tax (1.1446-6(c)(1)(ii)) and the calculation statement "
                      "to that partner's Form 8805.")
    if any(sums[g][2] for g in GROUPS):
        review.append("Attach the Forms 8804-C relied on, with the calculation statement, to Forms 8805.")
    return {"lines": {k: usd(v) for k, v in lines.items()}, "forms_8805": out, "number_of_forms_8805": len(out),
            "part3_line3": {"3a": len(out), "3b": len(out)},
            "review": review, "tax_year": q["tax_year"],
            "refund_line": "14a" if q["tax_year"] == 2025 else "14",
            "source": SOURCE if q["tax_year"] == 2025 else
                      "Form 8804 (Rev. 11-2022) Part III; Instructions for Forms 8804, 8805 and 8813 (Rev. 11-2022)"}
