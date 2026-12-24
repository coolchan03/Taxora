"""Partner certificates (Form 8804-C) and the state and local tax reduction under Regulations
section 1.1446-6, figured for one Form 8813 installment or for Form 8804.

Source: 26 CFR 1.1446-6 (eCFR, read 2026-12-14), paraphrased:
- (c)(1)(i): a foreign partner may certify deductions (not charitable) and losses, including a net
  operating loss, that it reasonably expects to claim; a certified net operating loss may be
  considered only up to the section 56(a)(4) and (d) percentage times the partner's allocable ECTI
  after the other certified deductions and losses and the (c)(1)(iii) state and local amount (the
  regulation's examples use 90 percent, so the percentage is a reviewed entry here).
- (c)(1)(ii): a nonresident alien individual whose only effectively connected activity for the year
  is its investment in the partnership may certify that; the partnership then pays no 1446 tax for
  the partner when the tax it would otherwise owe, before certified items and the state and local
  amount, is less than $1,000.
- (c)(1)(iii): 90 percent of the state and local income taxes the partnership withheld and paid for
  the partner on its ECTI share may be treated as a deduction, with or without a certificate.
- (c)(2)(ii): the partnership may rely only on the first certificate for the year, for an
  installment or Form 8804 due on or after the day it is received; Example 6 shows the partnership
  may consider only part of the certified amount.
- (d)(3)(i): a copy of the certificate and the computation go with Form 8813 and Form 8805.

The Instructions for Forms 8804, 8805 and 8813 (lines 4c, 4g, 4k, 4o and 4s) say a certified
reduction offsets the income categories under the section 1(h) netting rules and Notice 97-59; when a
partner has ECTI in more than one category the split is a reviewed entry, or the reviewed choice
``{"method": "section_1h_order", "no_capital_losses_certified": true}``. That order reads 26 U.S.C.
1(h)(1) at the top rates the section 1446 tax uses: (A) taxes taxable income less net capital gain,
(E) taxes unrecaptured section 1250 gain less the amount by which the (A) base plus net capital gain
exceeds taxable income, (B)-(D) tax adjusted net capital gain up to taxable income, and (F) taxes
what is left at 28%. So deductions come off ordinary ECTI first, then unrecaptured section 1250 gain,
then 28% rate gain, then adjusted net capital gain. Certified capital losses net under Notice 97-59
instead, so the order is refused for them. For a partner with no tax under the $1,000 rule, pass
``de_minimis_certificate`` true to taxora/form8804.py, which leaves the partner out of line 4. Updated and defective certificates are
reviewed by the preparer, and a publicly traded
partnership (which withholds on distributions under 1.1446-4) is not covered: this module attests only that the certificate used is the first for the
year and has not been revoked.
"""
import datetime

from .form8804 import GROUPS, KINDS, _group
from .individual_payroll import WorkpaperError, shape, ident, reviewed, cents, usd, digest, rows, rate, guided

SOURCE = "26 CFR 1.1446-6(c) and (d)(3)"
ROOT = ("tax_year", "filing", "filing_due_date", "nol_percentage", "partners", "source_id", "reviewed")
FILINGS = ("installment_1", "installment_2", "installment_3", "installment_4", "form_8804")
PARTNER = ("partner_id", "corporate", "ecti", "state_local_tax_withheld", "certificate", "reduction_split")
CERTIFICATE = ("received_date", "first_certificate_for_year_and_not_revoked", "deductions_and_losses",
               "net_operating_loss", "amount_considered", "de_minimis")
DE_MINIMIS = ("nonresident_alien_individual", "only_effectively_connected_activity_is_this_partnership")
SPLIT = ("state_local", "certified")
ORDER_SPLIT = ("method", "no_capital_losses_certified")
SECTION_1H_ORDER = ("ordinary", "unrecaptured_1250", "gain_28_rate", "adjusted_net_capital_gain")


def _in_order(total, room):
    out = dict.fromkeys(KINDS, 0)
    for k in SECTION_1H_ORDER:
        take = min(total, room[k])
        out[k], total = take, total - take
    return out
DE_MINIMIS_LIMIT = 100000  # $1,000 in cents


def _date(v, label):
    try:
        return datetime.date.fromisoformat(v)
    except (TypeError, ValueError):
        raise guided("Form 8804-C", label,
            f"{label} is a date like 2025-04-15.",
            "Enter " + label + " as YYYY-MM-DD.") from None


def _flag(v, label):
    if v is not True:
        raise guided("Form 8804-C", label,
            f"Confirm {label}.",
            "Review and confirm " + label + ".")


def _split(total, ecti, given, label, pid):
    used = [k for k in KINDS if ecti[k]]
    if not total:
        return dict.fromkeys(KINDS, 0)
    if len(used) == 1 and given is None:
        return {k: total if k == used[0] else 0 for k in KINDS}
    if given is None:
        raise guided("Form 8804-C", label,
            f"{pid}: split the {label} across rate categories under "
                             "the section 1(h) netting rules and Notice 97-59 (reviewed entry).",
            "Enter the reviewed rate category split for " + label + ".")
    shape(given, KINDS)
    out = {k: cents(given[k]) for k in KINDS}
    if sum(out.values()) != total or any(out[k] and not ecti[k] for k in KINDS):
        raise guided("Form 8804-C", label,
            f"{pid}: the {label} split must add up to {usd(total)} and fall on ECTI.",
            "Make the " + label + " split add up to the total and fall on ECTI.")
    return out


def consider(q, expected_digest):
    """Return each partner's state and local and certified reductions in the form8804 shape."""
    if type(expected_digest) is not str or digest(q) != expected_digest:
        raise guided("Form 8804-C", "Review digest",
            "Form 8804-C input changed after review.",
            "Review the changed input again and recompute its digest.")
    shape(q, ROOT)
    reviewed(q["reviewed"])
    ident(q["source_id"])
    if type(q["tax_year"]) is not int or q["tax_year"] not in (2024, 2025):
        raise guided("Form 8804-C", "Tax year",
            "Form 8804-C is supported for tax years 2024 and 2025 only.",
            "Use tax_year 2024 or 2025.")
    if q["filing"] not in FILINGS:
        raise guided("Form 8804-C", "Installment",
            "Say which installment, or Form 8804, this is for.",
            "Say which installment, or Form 8804, this is for.")
    due = _date(q["filing_due_date"], "The filing due date")
    pct = q["nol_percentage"]
    if type(pct) is not int or not 0 <= pct <= 100:
        raise guided("Form 8804-C", "Section 56 percentage",
            "Enter the reviewed section 56 percentage for net operating losses, such as 90.",
            "Enter the reviewed section 56 percentage for net operating losses.")
    out, ids, review = [], set(), []
    for p in rows(q["partners"], 5000):
        shape(p, PARTNER)
        pid = ident(p["partner_id"])
        if pid in ids:
            raise guided("Form 8804-C", "Partners",
                "Enter each foreign partner once.",
                "List each foreign partner once.")
        ids.add(pid)
        if type(p["corporate"]) is not bool:
            raise guided("Form 8804-C", "Partners",
                f"{pid}: say whether the partner is a corporation.",
                "Answer whether the partner is a corporation.")
        shape(p["ecti"], KINDS)
        ecti = {k: cents(p["ecti"][k]) for k in KINDS}
        total = sum(ecti.values())
        state = rate(cents(p["state_local_tax_withheld"]), 90, 100)
        if state > total:
            raise guided("Form 8804-C", "State and local reduction",
                f"{pid}: the state and local reduction is more than the partner's ECTI.",
                "Lower the reduction to no more than the partner's ECTI.")
        cert, row = 0, {"partner_id": pid, "state_local_reduction_total": usd(state), "certificate_used": False,
                        "de_minimis_no_tax": False}
        c = p["certificate"]
        if c is not None:
            shape(c, CERTIFICATE)
            received = _date(c["received_date"], "The certificate's received date")
            _flag(c["first_certificate_for_year_and_not_revoked"],
                  f"{pid}'s certificate is the first for the year and has not been revoked or updated")
            if received > due:
                review.append(f"{pid}: the certificate came after this filing's due date, so it is not considered "
                              "here (1.1446-6(c)(2)(ii)).")
            else:
                row["certificate_used"] = True
                other, nol = cents(c["deductions_and_losses"]), cents(c["net_operating_loss"])
                limit = rate(max(0, total - other - state), pct, 100)
                allowed = min(other + min(nol, limit), total - state)
                row["nol_limit"] = usd(limit)
                row["allowed"] = usd(allowed)
                cert = allowed if c["amount_considered"] is None else cents(c["amount_considered"])
                if cert > allowed:
                    raise guided("Form 8804-C", "Certified reductions",
                        f"{pid}: the amount considered is more than the {usd(allowed)} allowed.",
                        "Lower the amount considered to no more than the allowed amount.")
                if c["de_minimis"] is not None:
                    d = c["de_minimis"]
                    shape(d, DE_MINIMIS)
                    if p["corporate"]:
                        raise guided("Form 8804-C", "$1,000 rule",
                            f"{pid}: the $1,000 rule is for nonresident alien individuals.",
                            "Apply the $1,000 rule only to nonresident alien individuals.")
                    _flag(d["nonresident_alien_individual"], f"{pid} is a nonresident alien individual")
                    _flag(d["only_effectively_connected_activity_is_this_partnership"],
                          f"{pid}'s only effectively connected activity is this partnership")
                    gross = sum(rate(ecti[k], GROUPS[_group(False, k, False)][5], 100) for k in KINDS)
                    row["tax_before_reductions"] = usd(gross)
                    if gross < DE_MINIMIS_LIMIT:
                        row["de_minimis_no_tax"] = True
                        review.append(f"{pid}: no section 1446 tax is due for this partner (1.1446-6(c)(1)(ii)); "
                                      "Form 8805 line 10 is -0-.")
        split = p["reduction_split"]
        if type(split) is dict and set(split) == set(ORDER_SPLIT):
            if split["method"] != "section_1h_order" or split["no_capital_losses_certified"] is not True:
                raise guided("Form 8804-C", "Capital losses",
                    f"{pid}: the section 1(h) order needs confirmation that no capital losses "
                                     "are certified (they net under Notice 97-59).",
                    "Confirm that no capital losses are certified.")
            s = _in_order(state, ecti)
            r = _in_order(cert, {k: ecti[k] - s[k] for k in KINDS})
            row["reduction_order"] = "26 U.S.C. 1(h)(1): ordinary, unrecaptured section 1250, 28% rate, adjusted net capital gain"
        else:
            if split is not None:
                shape(split, SPLIT)
            s = _split(state, ecti, None if split is None else split["state_local"], "state and local reduction", pid)
            r = _split(cert, ecti, None if split is None else split["certified"], "certified reduction", pid)
        for k in KINDS:
            if s[k] + r[k] > ecti[k]:
                raise guided("Form 8804-C", f"{k} reductions",
                    f"{pid}: reductions to {k} exceed its ECTI.",
                    "Lower the reductions to no more than the partner's ECTI in this category.")
        row["state_local_reduction"] = {k: usd(s[k]) for k in KINDS}
        row["certified_reduction"] = {k: usd(r[k]) for k in KINDS}
        row["certified_reduction_total"] = usd(cert)
        if row["certificate_used"]:
            review.append(f"{pid}: attach a copy of the certificate and this computation to Form 8813 and "
                          "Form 8805 (1.1446-6(d)(3)(i)).")
        out.append(row)
    if not out:
        raise guided("Form 8804-C", "Partners",
            "Enter at least one foreign partner.",
            "Add at least one foreign partner.")
    return {"filing": q["filing"], "partners": out, "review": review, "source": SOURCE}
