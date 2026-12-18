"""Form 8082 (October 2025) for a BBA partnership's administrative adjustment request (AAR).

Source: Instructions for Form 8082 (10/2025), https://www.irs.gov/instructions/i8082, read
2026-12-14. Part I line 1 box (b) marks a BBA AAR. Item B says whether the adjustments result
in an imputed underpayment (the computation is attached even when it is zero or less); item
C1 is the section 6227(b)(2) push-out election; item C2 applies when adjustments do not
result in an imputed underpayment, and Form 8986 then goes to each reviewed-year partner;
item E says modifications are reported on Form 8980 attached to the AAR (the modified
amount goes on Form 1065 line 26); they are disregarded under a valid push-out. Form 8980
itself is not printed here. Part II lines 8-11 hold four items per form, column (e) = (d) - (c). When the
partnership pays, a schedule attached to Form 1065 shows line 1 the imputed underpayment,
line 2 estimated interest, line 3 estimated penalties (with an explanation) and line 4 their
total, which goes on Form 1065 page 1 line 26. Forms 8985 and 8986 are attached under a
push-out, and Schedules K-1 are not. Filing period: within 3 years after the later of the
date the reviewed-year return was filed or its due date without extensions, and before a
notice of administrative proceeding for that year is mailed. The deadline here is moved
past a weekend or legal holiday under section 7503, which is a review point.

The imputed underpayment comes from taxora.imputed_underpayment (the result dictionary).
"""
import datetime

from .individual_payroll import WorkpaperError, shape, ident, reviewed, cents, usd, digest, rows
from .return_due_dates import _add_months, next_business_day

SOURCE = "Instructions for Form 8082 (10/2025)"
ROOT = ("reviewed_year_begins", "reviewed_year_end", "return_filed_date", "aar_date",
        "notice_of_administrative_proceeding_date", "items", "imputed_underpayment_result", "push_out",
        "estimated_interest", "estimated_penalties", "penalty_explanation", "no_form_8980_modifications",
        "source_id", "reviewed")
ITEM = ("description", "amount_changed", "treatment_changed", "previously_reported", "correct_amount",
        "explanation")
IU_KEYS = ("imputed_underpayment", "adjustments_not_resulting_in_imputed_underpayment", "reviewed_year")


def _day(v, what):
    try:
        if type(v) is str and len(v) == 10:
            return datetime.date.fromisoformat(v)
    except ValueError:
        pass
    raise WorkpaperError(f"{what} must be a YYYY-MM-DD date.")


def _plus_years(d, n):
    try:
        return d.replace(year=d.year + n)
    except ValueError:
        return datetime.date(d.year + n, 3, 1)


def _text(v, what, limit=500):
    if type(v) is not str or not v.strip() or len(v) > limit:
        raise WorkpaperError(f"Give {what}.")
    return v.strip()


def prepare(q, expected_digest):
    """Return Form 8082 items, Part II pages, the payment schedule and the AAR filing window."""
    if type(expected_digest) is not str or digest(q) != expected_digest:
        raise WorkpaperError("Form 8082 input changed after review.")
    shape(q, ROOT)
    reviewed(q["reviewed"])
    ident(q["source_id"])
    begins = _day(q["reviewed_year_begins"], "Reviewed year start")
    end = _day(q["reviewed_year_end"], "Reviewed year end")
    if not begins <= end or (end - begins).days > 371:
        raise WorkpaperError("The reviewed year's first and last days don't fit together.")
    if begins.year < 2018:
        raise WorkpaperError("A BBA AAR is for partnership years beginning after 2017.")
    filed = _day(q["return_filed_date"], "Return filed date")
    aar = _day(q["aar_date"], "AAR date")
    if filed <= end:
        raise WorkpaperError("The reviewed-year return is filed after the year ends.")
    y, m = _add_months(end.year, end.month, 3)
    due = datetime.date(y, m, 15)
    deadline = next_business_day(_plus_years(max(filed, due), 3))
    if aar < filed:
        raise WorkpaperError("An AAR comes after the reviewed-year return is filed.")
    if aar > deadline:
        raise WorkpaperError(f"The AAR period ended {deadline.isoformat()} (3 years after the later of the filing "
                             "date and the due date without extensions).")
    notice = q["notice_of_administrative_proceeding_date"]
    if notice is not None and aar >= _day(notice, "Notice date"):
        raise WorkpaperError("An AAR cannot be filed once a notice of administrative proceeding for the year has "
                             "been mailed.")
    if type(q["push_out"]) is not bool:
        raise WorkpaperError("Say whether the partnership elects to push the adjustments out.")

    iu = q["imputed_underpayment_result"]
    if type(iu) is not dict or not set(IU_KEYS) <= set(iu):
        raise WorkpaperError("Attach the imputed underpayment result from taxora.imputed_underpayment.")
    if iu["reviewed_year"] != end.year and iu["reviewed_year"] != begins.year:
        raise WorkpaperError("The imputed underpayment was figured for another reviewed year.")
    amount = cents(iu["imputed_underpayment"])
    modified = bool(iu.get("modifications"))
    if q["no_form_8980_modifications"] is not (not modified):
        raise WorkpaperError("no_form_8980_modifications must match whether the imputed underpayment was modified.")
    non_iu = bool(iu["adjustments_not_resulting_in_imputed_underpayment"]) or amount == 0

    pages, page = [], []
    for it in rows(q["items"], 400):
        shape(it, ITEM)
        if type(it["amount_changed"]) is not bool or type(it["treatment_changed"]) is not bool or not (
                it["amount_changed"] or it["treatment_changed"]):
            raise WorkpaperError("Check amount of item, treatment of item, or both.")
        c, d = cents(it["previously_reported"], signed=True), cents(it["correct_amount"], signed=True)
        if it["amount_changed"] != (c != d):
            raise WorkpaperError("Amount of item is checked exactly when columns (c) and (d) differ.")
        page.append({"line": str(8 + len(page)), "a": _text(it["description"], "the form line and description", 120),
                     "b_amount": it["amount_changed"], "b_treatment": it["treatment_changed"], "c": usd(c),
                     "d": usd(d), "e": usd(d - c), "part_iii": _text(it["explanation"], "a Part III explanation")})
        if len(page) == 4:
            pages.append(page)
            page = []
    if page:
        pages.append(page)
    if not pages:
        raise WorkpaperError("Enter at least one changed item for Part II.")

    interest, penalties = cents(q["estimated_interest"]), cents(q["estimated_penalties"])
    if penalties and q["penalty_explanation"] is None:
        raise WorkpaperError("Explain the estimated penalties.")
    if q["penalty_explanation"] is not None:
        _text(q["penalty_explanation"], "the penalty explanation")
    review = []
    if q["push_out"]:
        if interest or penalties:
            raise WorkpaperError("Under a push-out election the partnership does not pay the imputed underpayment; "
                                 "leave interest and penalties at zero.")
        schedule = None
        line26 = 0
        attachments = ["Form 8985", "Forms 8986 for each reviewed-year partner", "imputed underpayment computation"]
        review.append("Do not attach Schedules K-1 to the AAR.")
        if modified:
            review.append("Modifications are disregarded under a valid push-out election.")
    else:
        line26 = amount + interest + penalties if amount else 0
        if not amount and (interest or penalties):
            raise WorkpaperError("With no imputed underpayment there is nothing to pay on line 26.")
        schedule = {"1": usd(amount), "2": usd(interest), "3": usd(penalties), "4": usd(line26)} if amount else None
        attachments = ["imputed underpayment computation"] + (["Form 8980"] if modified else [])
        if non_iu:
            attachments += ["Form 8985", "Forms 8986 for the adjustments that do not result in an imputed "
                            "underpayment"]
        if amount:
            review.append("Pay with the AAR: payment type BBA AAR Imputed Underpayment.")
    review.append("The partnership representative (or designated individual) signs item D by hand; attach Form "
                  "8082 as a PDF to Form 1065.")
    review.append(f"AAR deadline {deadline.isoformat()} is moved past a weekend or holiday under section 7503; "
                  "confirm it.")
    return {"line_1_box_b_bba_aar": True, "item_b_results_in_imputed_underpayment": amount > 0,
            "item_c1_push_out_election": q["push_out"], "item_c2_form_8986_furnished": q["push_out"] or non_iu,
            "item_e_modifications": modified and not q["push_out"], "part_ii_pages": pages, "iu_payment_schedule": schedule,
            "form_1065_line_26": usd(line26), "aar_deadline": deadline.isoformat(), "attachments": attachments,
            "review": review, "source": SOURCE}
