"""Schedules K-2 and K-3 (Form 1120-S), tax year 2025: the domestic filing exception and the small
S corporation filing exception.

Source: S Corporation Instructions for Schedules K-2 and K-3 (Form 1120-S) (2025), pages 1-3,
"Domestic Filing Exception" and "Small S Corporation Filing Exception"
(references/federal/irs/2025/i1120s23--2025.pdf, sha256
79b0ba1006fded35f1565b40e9d6cdbe7e5c49b07a7f35298500df7447f34a91).

Domestic filing exception, all three criteria:
1. no foreign activity, or only passive category foreign income with not more than $300 of
   creditable foreign income taxes, shown on a payee statement furnished to the corporation;
2. each shareholder is notified, at the latest with its Schedule K-1, that it won't receive
   Schedule K-3 unless it asks;
3. no shareholder asks for Schedule K-3 information on or before the 1-month date (1 month
   before the date the corporation files Form 1120-S).
A request after the 1-month date keeps the exception, but that shareholder gets Schedule K-3
within 1 month of the request (Example 3: August 20, 2026 -> September 20, 2026).

Small S corporation filing exception: both conditions of Schedule B question 11 (total receipts
and year-end total assets each under $250,000), with the same notification and the same rule on
requests by the 1-month date.

The 1-month date and its weekend move are the partnership module's (taxora.k2k3_filing_exception),
whose rule is inferred from the instructions' "latest 1-month date is August 17, 2026" example and
leaves legal holidays to review.

Tax year 2024 (S Corporation Instructions for Schedules K-2 and K-3 (Form 1120-S) (2024),
irs.gov/pub/irs-prior/i1120s23--2024.pdf, compared with 2025 on 2026-12-24): the domestic filing
exception has the same three criteria, but a shareholder who asks after the 1-month date gets
Schedule K-3 "on the later of the date on which the S corporation files the Form 1120-S or 1 month
from the date on which the S corporation receives the request", and there is no small S corporation
filing exception (it is new for 2025). Whether the facts meet each criterion is the preparer's reviewed
answer; this module applies the rules to those answers.
"""
from decimal import Decimal

from taxora.individual_payroll import WorkpaperError, guided
from taxora.k2k3_filing_exception import _date, one_month_after, one_month_date
from taxora.money import money

SOURCE = "S Corporation Instructions for Schedules K-2 and K-3 (Form 1120-S) (2025), pages 1-3"
SOURCE_2024 = ("S Corporation Instructions for Schedules K-2 and K-3 (Form 1120-S) (2024), "
               "https://www.irs.gov/pub/irs-prior/i1120s23--2024.pdf, pages 1-3")
TAX_LIMIT = Decimal("300")
KEYS = {"foreign_activity", "notified", "filing_date", "k3_requests"}
FOREIGN = {"none", "passive_category_only", "creditable_foreign_taxes", "on_payee_statement"}


def _flag(v, label):
    if type(v) is not bool:
        raise guided("Schedules K-2 and K-3 (Form 1120-S)", label,
            f"{label} must be true or false.",
            f"Set {label} to true or false.")
    return v


def compute(q, *, shareholders, question_11, tax_year=2025):
    """Return whether Schedules K-2 and K-3 must be filed, and who gets Schedule K-3 when."""
    if tax_year not in (2024, 2025) or type(tax_year) is not int:
        raise guided("Schedules K-2 and K-3 (Form 1120-S)", "tax year",
            "Only the 2024 and 2025 filing exceptions are built.",
            "Use tax year 2024 or 2025.")
    if type(q) is not dict or set(q) != KEYS:
        raise guided("Schedules K-2 and K-3 (Form 1120-S)", "filing exceptions",
            f"k2k3 needs exactly {', '.join(sorted(KEYS))}.",
            f"Give k2k3 with exactly these keys: {', '.join(sorted(KEYS))}.")
    fa = q["foreign_activity"]
    if type(fa) is not dict or set(fa) != FOREIGN:
        raise guided("Schedules K-2 and K-3 (Form 1120-S)", "domestic filing exception, criterion 1",
            f"k2k3 foreign_activity needs {', '.join(sorted(FOREIGN))}.",
            f"Give foreign_activity with exactly these keys: {', '.join(sorted(FOREIGN))}.")
    failures = []
    if _flag(fa["none"], "foreign_activity none"):
        if any(fa[k] is not None for k in FOREIGN - {"none"}):
            raise guided("Schedules K-2 and K-3 (Form 1120-S)", "domestic filing exception, criterion 1",
                "With no foreign activity, leave the other foreign activity answers null.",
                "Set the other foreign_activity answers to null, or set none to false if there was foreign "
                "activity.")
        foreign_ok = True
    else:
        try:
            taxes = money(fa["creditable_foreign_taxes"])
        except (TypeError, ValueError) as exc:
            raise guided("Schedules K-2 and K-3 (Form 1120-S)", "domestic filing exception, criterion 1",
                f"k2k3 creditable_foreign_taxes: {exc}",
                "Enter creditable_foreign_taxes as a dollar amount (0 if none).") from None
        if taxes < 0:
            raise guided("Schedules K-2 and K-3 (Form 1120-S)", "domestic filing exception, criterion 1",
                "k2k3 creditable_foreign_taxes can't be negative.",
                "Enter zero or a positive creditable_foreign_taxes amount.")
        if not _flag(fa["passive_category_only"], "foreign_activity passive_category_only"):
            failures.append("Criterion 1: foreign activity isn't limited to passive category income.")
        if taxes > TAX_LIMIT:
            failures.append(f"Criterion 1: creditable foreign income taxes of {taxes:,.2f} are more than $300.")
        if not _flag(fa["on_payee_statement"], "foreign_activity on_payee_statement"):
            failures.append("Criterion 1: the foreign income and taxes aren't shown on a payee statement "
                            "furnished to the corporation.")
        foreign_ok = not failures

    notified = q["notified"]
    if type(notified) is not dict or set(notified) != set(shareholders):
        raise guided("Schedules K-2 and K-3 (Form 1120-S)", "filing exceptions, shareholder notification",
            "k2k3 notified needs a true or false answer for every shareholder.",
            "Give k2k3 notified one true or false entry for each shareholder, and no others.")
    unnotified = sorted(pid for pid in shareholders if not _flag(notified[pid], f"k2k3 notified {pid}"))
    if unnotified:
        failures.append("Criterion 2: not notified by the time the Schedule K-1 was furnished: "
                        + ", ".join(unnotified) + ".")

    filed = _date(q["filing_date"], "k2k3 filing_date")
    raw, cutoff = one_month_date(filed)
    requests = q["k3_requests"]
    if type(requests) is not list:
        raise guided("Schedules K-2 and K-3 (Form 1120-S)", "domestic filing exception, criterion 3",
            "k2k3 k3_requests needs a list (empty when none).",
            "Give k3_requests as a list; use an empty list when nobody asked.")
    early, late = [], []
    for i, r in enumerate(requests, 1):
        if type(r) is not dict or set(r) != {"shareholder", "date"} or r["shareholder"] not in shareholders:
            raise guided("Schedules K-2 and K-3 (Form 1120-S)", "domestic filing exception, criterion 3",
                f"k2k3 request {i} needs a listed shareholder and a date.",
                f"Give k3_requests entry {i} exactly shareholder (a listed shareholder id) and date.")
        d = _date(r["date"], f"k2k3 request {i} date")
        (early if d <= cutoff else late).append((r["shareholder"], d))
    if early:
        failures.append("Criterion 3: Schedule K-3 information was asked for on or before the 1-month date ("
                        + ", ".join(sorted({p for p, _ in early})) + ").")

    domestic = not failures
    small = tax_year == 2025 and bool(question_11) and not unnotified and not early
    met = domestic or small
    review = []
    if raw != cutoff:
        review.append(f"The 1-month date {raw.isoformat()} is a weekend day and was moved to "
                      f"{cutoff.isoformat()}; confirm it.")
    review.append("Confirm the 1-month date doesn't fall on a legal holiday; holidays aren't modeled.")
    if tax_year == 2024 and late and met:
        review.append("2024 instructions: a shareholder who asked after the 1-month date and is still a "
                      "shareholder in 2025 also gets 2025 Schedules K-2 and K-3 filed by the 2025 deadline.")
    return {
        "domestic_exception": domestic, "small_corporation_exception": small, "file_k2_k3": not met,
        "failures": [] if met else failures, "one_month_date": cutoff.isoformat(),
        "foreign_activity_within_criterion_1": foreign_ok,
        # Shareholders who asked on or before the 1-month date get Schedule K-3 with the filed return;
        # those who asked later get it 1 month after asking.
        "k3_with_return": sorted({p for p, _ in early}),
        "k3_due_after_request": [{"shareholder": p, "request_date": d.isoformat(),
                                  "due": (one_month_after(d) if tax_year == 2025
                                          else max(filed, one_month_after(d))).isoformat()}
                                 for p, d in sorted(late, key=lambda x: (x[1], x[0]))],
        "review": review, "source": SOURCE if tax_year == 2025 else SOURCE_2024,
    }
