"""Schedules K-2 and K-3 (Form 1065) domestic filing exception, tax year 2025.

Source: Partnership Instructions for Schedules K-2 and K-3 (Form 1065) (2025),
"Domestic filing exception", https://www.irs.gov/instructions/i1065s23 (read 2026-12-14).

A domestic partnership that isn't a QDD partnership need not file Schedules K-2 and
K-3, or furnish Schedule K-3 to a partner, when all four criteria are met:

1. no foreign activity, or only passive category foreign income with not more than
   $300 of creditable foreign income taxes, shown on a payee statement furnished to
   the partnership;
2. every direct partner is one of the kinds (a)-(h) the instructions list;
3. each partner is notified, at the latest when its Schedule K-1 is furnished, that
   it won't receive Schedule K-3 unless it asks;
4. no partner asks for Schedule K-3 information on or before the 1-month date
   (1 month before the date the partnership files Form 1065).

A request after the 1-month date keeps the exception but the requesting partner
must get Schedule K-3 within 1 month of the request.

The 1-month date is computed as the same day of the previous month (the last day
of that month when it is shorter). The instructions give August 17, 2026 as the
latest 1-month date for an extended calendar-year 2025 return due September 15,
2026; August 15, 2026 is a Saturday, so this module moves a Saturday or Sunday
1-month date to the next Monday. That weekend rule is inferred from that example,
and legal holidays are not modeled: a 1-month date moved this way, or one that may
fall on a legal holiday, is flagged for review. Whether the facts meet each
criterion is a reviewed attestation, not something this module decides.

Tax year 2024 (Partnership Instructions for Schedules K-2 and K-3 (Form 1065) (2024),
irs.gov/pub/irs-prior/i1065s23--2024.pdf, compared with 2025 on 2026-12-24): criterion 2 allows
(f) "S corporations with a sole shareholder" (facts: sole_shareholder) and has no item (h)
(domestic partnerships), so (g)'s sole member is one of (a)-(f); a request after the 1-month date
gets Schedule K-3 "on the later of the date on which the partnership files Form 1065 or 1 month
from the date on which the partnership receives the request". Criteria 1, 3 and 4 read the same.
"""
from datetime import date, timedelta

from .individual_payroll import WorkpaperError, shape, ident, reviewed, rows, cents, usd, guided

SOURCE = ("Partnership Instructions for Schedules K-2 and K-3 (Form 1065) (2025), https://www.irs.gov/instructions/i1065s23; "
          "(2024), https://www.irs.gov/pub/irs-prior/i1065s23--2024.pdf")
FOREIGN_TAX_LIMIT_CENTS = 30000
# Criterion 2, items (a)-(h), with what each kind needs reviewed.
PARTNER_KINDS = {
    "us_citizen": (),
    "resident_alien": (),
    "domestic_decedent_estate": ("beneficiaries_us_individuals_only",),
    "domestic_grantor_trust": ("grantors_us_individuals_only", "beneficiaries_us_individuals_only"),
    "domestic_nongrantor_trust": ("beneficiaries_us_individuals_only",),
    "s_corporation": (),
    "single_member_llc_disregarded": ("sole_member_kind",),
    "domestic_partnership": ("direct_partner_kinds",),
}
_ALLOWED_THROUGH_G = tuple(k for k in PARTNER_KINDS if k != "domestic_partnership")
ROOT = ("tax_year", "domestic_partnership", "qdd_partnership", "foreign_activity", "partners",
        "form1065_filing_date", "k3_requests", "source_id", "reviewed")
FOREIGN = ("none", "passive_category_only", "creditable_foreign_taxes", "on_payee_statement")
PARTNER = ("partner_id", "kind", "facts", "k1_furnished_date", "notified_date", "source_id", "reviewed")
REQUEST = ("partner_id", "request_date", "source_id", "reviewed")


def _date(v, label):
    try:
        if type(v) is not str:
            raise ValueError
        return date.fromisoformat(v)
    except ValueError:
        raise guided("Schedules K-2 and K-3 (Form 1065) domestic filing exception", label,
            f"{label} must be an ISO date such as 2026-03-15.",
            "Enter " + label + " as YYYY-MM-DD.") from None


def _flag(v, label):
    if type(v) is not bool:
        raise guided("Schedules K-2 and K-3 (Form 1065) domestic filing exception", label,
            f"{label} must be true or false.",
            "Set " + label + " to true or false.")
    return v


def one_month_before(d):
    """Same day of the previous month, or that month's last day when shorter."""
    y, m = (d.year, d.month - 1) if d.month > 1 else (d.year - 1, 12)
    last = (date(y + (m == 12), m % 12 + 1, 1) - timedelta(days=1)).day
    return date(y, m, min(d.day, last))


def one_month_after(d):
    y, m = (d.year, d.month + 1) if d.month < 12 else (d.year + 1, 1)
    last = (date(y + (m == 12), m % 12 + 1, 1) - timedelta(days=1)).day
    return date(y, m, min(d.day, last))


def one_month_date(filing_date):
    raw = one_month_before(filing_date)
    moved = raw + timedelta(days=(7 - raw.weekday()) % 7) if raw.weekday() >= 5 else raw
    return raw, moved


PARTNER_KINDS_2024 = dict({k: v for k, v in PARTNER_KINDS.items() if k != "domestic_partnership"},
                          s_corporation=("sole_shareholder",))


def _partner_failures(p, tax_year=2025):
    kinds = PARTNER_KINDS if tax_year == 2025 else PARTNER_KINDS_2024
    kind = p["kind"]
    if kind not in kinds:
        return [f"Partner {p['partner_id']} is not a kind of direct partner the {tax_year} domestic filing exception allows."]
    facts = p["facts"]
    need = kinds[kind]
    if type(facts) is not dict or set(facts) != set(need):
        raise guided("Schedules K-2 and K-3 (Form 1065) domestic filing exception", "Partner facts",
            f"Partner {p['partner_id']} ({kind}) needs exactly these reviewed facts: {', '.join(need) or 'none'}.",
            "Supply exactly the reviewed facts this message lists.")
    out = []
    for f in need:
        v = facts[f]
        if f == "sole_member_kind":
            if v not in _ALLOWED_THROUGH_G or v == "single_member_llc_disregarded":
                out.append(f"Partner {p['partner_id']}: the disregarded LLC's sole member is not a kind listed in (a) through (f).")
            elif tax_year == 2024 and v == "s_corporation":
                out.append(f"Partner {p['partner_id']}: for 2024 an S corporation qualifies only with a sole shareholder, "
                           "which isn't recorded for an LLC's member; review this partner outside the exception.")
        elif f == "direct_partner_kinds":
            if type(v) is not list or not v:
                raise guided("Schedules K-2 and K-3 (Form 1065) domestic filing exception", "Partner facts",
                    f"Partner {p['partner_id']}: list the kinds of the partnership's own direct partners.",
                    "List the kinds of the partnership partner's own direct partners.")
            if any(k not in _ALLOWED_THROUGH_G for k in v):
                out.append(f"Partner {p['partner_id']}: the partnership has a direct partner that is not a kind listed in (a) through (g).")
        elif not _flag(v, f"Partner {p['partner_id']} {f}"):
            out.append(f"Partner {p['partner_id']}: {f.replace('_', ' ')} is not met.")
    return out


def domestic_filing_exception(q):
    shape(q, ROOT)
    reviewed(q["reviewed"]); ident(q["source_id"])
    if type(q["tax_year"]) is not int or q["tax_year"] not in (2024, 2025):
        raise guided("Schedules K-2 and K-3 (Form 1065) domestic filing exception", "Tax year",
            "Only the 2024 and 2025 domestic filing exceptions are built.",
            "Use tax year 2024 or 2025.")
    year = q["tax_year"]
    failures = []
    if not _flag(q["domestic_partnership"], "domestic_partnership"):
        failures.append("Only a domestic partnership can use the domestic filing exception.")
    if _flag(q["qdd_partnership"], "qdd_partnership"):
        failures.append("A QDD partnership can't use the domestic filing exception.")
    fa = q["foreign_activity"]
    shape(fa, FOREIGN)
    if _flag(fa["none"], "foreign_activity.none"):
        if fa["passive_category_only"] is not None or fa["creditable_foreign_taxes"] is not None or fa["on_payee_statement"] is not None:
            raise guided("Schedules K-2 and K-3 (Form 1065) domestic filing exception", "Foreign activity",
                "With no foreign activity, leave the other foreign activity answers empty.",
                "Leave the other foreign activity answers empty.")
    else:
        taxes = cents(fa["creditable_foreign_taxes"])
        if not _flag(fa["passive_category_only"], "foreign_activity.passive_category_only"):
            failures.append("Criterion 1: foreign activity is not limited to passive category income.")
        if taxes > FOREIGN_TAX_LIMIT_CENTS:
            failures.append(f"Criterion 1: creditable foreign income taxes of {usd(taxes)} are more than $300.")
        if not _flag(fa["on_payee_statement"], "foreign_activity.on_payee_statement"):
            failures.append("Criterion 1: the foreign income and taxes are not shown on a payee statement furnished to the partnership.")
    partners = {}
    for p in rows(q["partners"], 10000):
        shape(p, PARTNER); reviewed(p["reviewed"]); pid = ident(p["partner_id"]); ident(p["source_id"])
        if pid in partners:
            raise guided("Schedules K-2 and K-3 (Form 1065) domestic filing exception", "Partners",
                "Duplicate partner.",
                "List each partner once.")
        partners[pid] = p
        failures += [f"Criterion 2: {m}" for m in _partner_failures(p, year)]
        furnished = _date(p["k1_furnished_date"], "Schedule K-1 furnished date")
        notified = None if p["notified_date"] is None else _date(p["notified_date"], "Notification date")
        if notified is None or notified > furnished:
            failures.append(f"Criterion 3: partner {pid} was not notified by the time its Schedule K-1 was furnished.")
    if not partners:
        raise guided("Schedules K-2 and K-3 (Form 1065) domestic filing exception", "Partners",
            "List every direct partner.",
            "List every direct partner.")
    filed = _date(q["form1065_filing_date"], "Form 1065 filing date")
    raw, cutoff = one_month_date(filed)
    early, late = [], []
    for r in rows(q["k3_requests"], 10000):
        shape(r, REQUEST); reviewed(r["reviewed"]); pid = ident(r["partner_id"]); ident(r["source_id"])
        if pid not in partners:
            raise guided("Schedules K-2 and K-3 (Form 1065) domestic filing exception", "Schedule K-3 requests",
                "A Schedule K-3 request must come from a listed partner.",
                "Record requests only from listed partners.")
        d = _date(r["request_date"], "Schedule K-3 request date")
        (early if d <= cutoff else late).append((pid, d))
    if early:
        failures.append("Criterion 4: a partner asked for Schedule K-3 information on or before the 1-month date ("
                        + ", ".join(sorted({p for p, _ in early})) + ").")
    met = not failures
    if met:
        k3_due = [{"partner_id": p, "request_date": d.isoformat(),
                   "schedule_k3_due": (one_month_after(d) if year == 2025 else max(filed, one_month_after(d))).isoformat()}
                  for p, d in sorted(late, key=lambda x: (x[1], x[0]))]
        required = "Schedules K-2 and K-3 need not be filed; Schedule K-3 goes only to a partner that asked after the 1-month date."
    else:
        k3_due = []
        required = ("Schedules K-2 and K-3 must be filed, and Schedule K-3 furnished as the instructions require."
                    + (" Partners that asked on or before the 1-month date get Schedule K-3." if early else ""))
    review = []
    if raw != cutoff:
        review.append(f"The 1-month date {raw.isoformat()} is a weekend day and was moved to {cutoff.isoformat()}; confirm it.")
    review.append("Confirm the 1-month date does not fall on a legal holiday; holidays are not modeled.")
    return {"exception_met": met, "failures": failures, "requirement": required,
            "one_month_date": cutoff.isoformat(), "schedule_k3_due": k3_due,
            "review": review, "source": SOURCE, "source_id": q["source_id"]}


NOTICE = ("partner_id", "notice_date", "source_id", "reviewed")


def form1116_exemption_exception(partner_ids, notices, form1065_filing_date):
    """Form 1116 exemption exception (section 904(j)), same 2025 instructions.

    A partner's notice that it is eligible for the Form 1116 exemption, received by
    the 1-month date, means no Schedule K-3 is completed for that partner; when every
    partner gave one, Schedules K-2 and K-3 need not be completed. A partner with no
    such notice is presumed eligible to claim the credit and to need Form 1116, so
    Schedules K-2 and K-3 are completed for it (unless the domestic filing exception
    applies, which `domestic_filing_exception` checks separately). A notice received
    after the 1-month date is treated as no notice and flagged for review.
    """
    if type(partner_ids) is not list or not partner_ids or any(type(p) is not str for p in partner_ids) \
            or len(set(partner_ids)) != len(partner_ids):
        raise guided("Form 1116 exemption", "Partners",
            "List every direct partner once.",
            "List every direct partner once.")
    for p in partner_ids:
        ident(p)
    raw, cutoff = one_month_date(_date(form1065_filing_date, "Form 1065 filing date"))
    exempt, late, seen = set(), [], set()
    for n in rows(notices, 10000):
        shape(n, NOTICE); reviewed(n["reviewed"]); pid = ident(n["partner_id"]); ident(n["source_id"])
        if pid not in partner_ids:
            raise guided("Form 1116 exemption", "Notices",
                "A Form 1116 exemption notice must come from a listed partner.",
                "Record notices only from listed partners.")
        if pid in seen:
            raise guided("Form 1116 exemption", "Notices",
                "Duplicate Form 1116 exemption notice.",
                "Record one notice per partner.")
        seen.add(pid)
        if _date(n["notice_date"], "Form 1116 exemption notice date") <= cutoff:
            exempt.add(pid)
        else:
            late.append(pid)
    k3_partners = sorted(set(partner_ids) - exempt)
    review = [f"Partner {p}'s Form 1116 exemption notice came after the 1-month date; it is treated as no notice."
              for p in sorted(late)]
    if raw != cutoff:
        review.append(f"The 1-month date {raw.isoformat()} is a weekend day and was moved to {cutoff.isoformat()}; confirm it.")
    review.append("Confirm the 1-month date does not fall on a legal holiday; holidays are not modeled.")
    return {"exception_met_for_all": not k3_partners, "exempt_partners": sorted(exempt),
            "k2_k3_required": bool(k3_partners), "schedule_k3_partners": k3_partners,
            "one_month_date": cutoff.isoformat(), "review": review,
            "source": SOURCE + ", \"Form 1116 exemption exception\""}
