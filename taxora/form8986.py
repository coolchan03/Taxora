"""Form 8986, Partner's Share of Adjustment(s) to Partnership-Related Item(s), Part II
items D-G and Part V columns (d)-(h), for a partnership pushing out adjustments.

Source: Instructions for Form 8986 (https://www.irs.gov/instructions/i8986, read
2026-12-14). An audited partnership that elects under section 6226 furnishes the forms to
its reviewed-year partners and submits them with Form 8985 within 60 days after the
partnership adjustments are finally determined. A partnership filing an administrative
adjustment request (AAR) includes Forms 8985 and 8986 with the AAR when it elects to push
the adjustments out or when they do not result in an imputed underpayment. Part II: item
D the reviewed year's end, E the adjustment year's end, F the extended due date of the
adjustment-year return, G the date the forms were furnished. Part V: column (d) as
reported on the Schedule K-1 (or as previously corrected), (f) approved modifications
(approved amended returns and closing agreements), (g) the partner's share of the
reviewed-year adjustment net of (f), (h) = (d) + (g); increases are positive and
decreases negative. Reviewed-year partners on an AAR push-out figure their additional
reporting year tax under 26 CFR 301.6226-3 without the 2-point higher interest rate
(301.6227-3(b)).

How each partner's share is determined (the partnership agreement, the final
determination or a reallocation) is a reviewed input. The workpaper checks that, for each
adjusted line, the partners' columns (f) and (g) add up to the partnership's total
adjustment; that every reviewed-year partner is listed is a reviewed attestation.
"""
import datetime

from .individual_payroll import WorkpaperError, shape, ident, reviewed, cents, usd, digest, rows, guided
from .return_due_dates import due_dates

SOURCE = "Instructions for Form 8986 (irs.gov web version, read 2026-12-14)"
ROOT = ("push_out", "reviewed_year_end", "adjustment_year_begins", "adjustment_year_end",
        "final_determination_date", "furnished_date", "adjustments", "partners", "source_id", "reviewed")
ADJUSTMENT = ("line", "title", "code", "total_adjustment")
PARTNER = ("partner_id", "lines")
LINE = ("line", "code", "as_reported", "approved_modification", "share_of_adjustment")
PUSH_OUT = ("section_6226_election", "aar")


def _day(v, what):
    try:
        if type(v) is str and len(v) == 10:
            return datetime.date.fromisoformat(v)
    except ValueError:
        pass
    raise guided("Form 8986", what,
        f"{what} must be a YYYY-MM-DD date.",
        "Enter " + what + " as YYYY-MM-DD.")


def _key(line, code):
    if type(line) is not str or not 1 <= len(line) <= 8:
        raise guided("Form 8986", "Part II line",
            "Give the Schedule K-1 line number as printed, for example 1 or 11.",
            "Enter the K-1 line number as printed, such as 1 or 11.")
    if code is not None and (type(code) is not str or not code.isalnum() or len(code) > 3):
        raise guided("Form 8986", "Part II code",
            "A code is the printed K-1 code letters, or null.",
            "Enter the printed K-1 code letters or null.")
    return line, code


def statements(q, expected_digest):
    """Return each partner's Form 8986 Part V rows and the Part II dates."""
    if type(expected_digest) is not str or digest(q) != expected_digest:
        raise guided("Form 8986", "Review digest",
            "Form 8986 input changed after review.",
            "Review the changed input again and recompute its digest.")
    shape(q, ROOT)
    reviewed(q["reviewed"])
    ident(q["source_id"])
    if q["push_out"] not in PUSH_OUT:
        raise guided("Form 8986", "Push-out type",
            "push_out must be section_6226_election or aar.",
            "Set push_out to section_6226_election or aar.")
    reviewed_end = _day(q["reviewed_year_end"], "Reviewed year end")
    begins = _day(q["adjustment_year_begins"], "Adjustment year start")
    adj_end = _day(q["adjustment_year_end"], "Adjustment year end")
    if adj_end <= reviewed_end:
        raise guided("Form 8986", "Adjustment year",
            "The adjustment year comes after the reviewed year.",
            "Enter an adjustment year later than the reviewed year.")
    if reviewed_end.year < 2018:
        raise guided("Form 8986", "Reviewed year",
            "The centralized audit regime applies to years beginning after 2017.",
            "Use a reviewed year beginning after 2017.")
    furnished = _day(q["furnished_date"], "Furnished date")
    review = []
    if q["push_out"] == "section_6226_election":
        final = _day(q["final_determination_date"], "Final determination date")
        deadline = final + datetime.timedelta(days=60)
        if furnished > deadline:
            raise guided("Form 8986", "Furnished date",
                "Under section 6226 the statements are due within 60 days after the adjustments "
                                 f"are finally determined ({deadline.isoformat()}).",
                "Check the determination and furnished dates against the 60-day deadline.")
        review.append(f"Submit the Forms 8986 with Form 8985 by {deadline.isoformat()}.")
    else:
        if q["final_determination_date"] is not None:
            raise guided("Form 8986", "Final determination date",
                "An AAR has no final determination date; leave it null.",
                "Set the final determination date to null for an AAR.")
        review.append("Include Forms 8985 and 8986 with the AAR, filed in the same manner as the AAR. Partners "
                      "figure their additional reporting year tax under 301.6226-3 without the 2-point higher "
                      "interest rate (301.6227-3(b)).")
    if furnished <= reviewed_end:
        raise guided("Form 8986", "Furnished date",
            "The statements are furnished after the reviewed year ends.",
            "Enter a furnished date after the reviewed year ends.")
    due = due_dates("1065", adj_end, begins)

    totals, titles = {}, {}
    for a in rows(q["adjustments"], 200):
        shape(a, ADJUSTMENT)
        k = _key(a["line"], a["code"])
        if k in totals:
            raise guided("Form 8986", "Part II adjustments",
                "Each adjusted K-1 line and code appears once.",
                "List each K-1 line and code once.")
        if type(a["title"]) is not str or not a["title"].strip() or len(a["title"]) > 80:
            raise guided("Form 8986", "Part II adjustments",
                "Give the K-1 line title as printed.",
                "Enter the printed K-1 line title.")
        totals[k] = cents(a["total_adjustment"], signed=True)
        titles[k] = a["title"]
    if not totals:
        raise guided("Form 8986", "Part II adjustments",
            "Enter at least one partnership adjustment.",
            "Add at least one partnership adjustment.")
    allotted = dict.fromkeys(totals, 0)
    out, seen = [], set()
    for p in rows(q["partners"], 1000):
        shape(p, PARTNER)
        pid = ident(p["partner_id"])
        if pid in seen:
            raise guided("Form 8986", "Partners",
                "Duplicate partner.",
                "List each partner once.")
        seen.add(pid)
        part_v, mine = [], set()
        for ln in rows(p["lines"], 200):
            shape(ln, LINE)
            k = _key(ln["line"], ln["code"])
            if k not in totals:
                raise guided("Form 8986", "Partner lines",
                    "A partner line names a K-1 line that has no partnership adjustment.",
                    "Add the partnership adjustment for this line, or remove the partner line.")
            if k in mine:
                raise guided("Form 8986", "Partner lines",
                    "A partner lists the same line twice.",
                    "List each line once for a partner.")
            mine.add(k)
            d = cents(ln["as_reported"], signed=True)
            f = cents(ln["approved_modification"], signed=True)
            g = cents(ln["share_of_adjustment"], signed=True)
            allotted[k] += f + g
            part_v.append({"a_line": k[0], "b_title": titles[k], "c_code": k[1], "d_as_reported": usd(d),
                           "f_approved_modifications": usd(f), "g_adjustment_net_of_modifications": usd(g),
                           "h_as_corrected": usd(d + g)})
        out.append({"partner_id": pid, "part_v": part_v})
    if not out:
        raise guided("Form 8986", "Partners",
            "Give a statement for each reviewed-year partner.",
            "Add a statement for each reviewed-year partner.")
    for k, total in totals.items():
        if allotted[k] != total:
            raise guided("Form 8986", "Columns (f) and (g)",
                f"Partners' columns (f) and (g) for line {k[0]}{k[1] or ''} add up to "
                                 f"{usd(allotted[k])}, not the {usd(total)} adjustment.",
                "Correct the partner amounts so they add up to the adjustment.")
    return {"push_out": q["push_out"],
            "part_ii": {"D_reviewed_year_end": reviewed_end.isoformat(), "E_adjustment_year_end": adj_end.isoformat(),
                        "F_extended_due_date": due["extended_due_date"], "G_date_furnished": furnished.isoformat()},
            "partners": out, "review": review, "source": SOURCE}


def form8985(result, *, corrected=False):
    """Return Form 8985 Part I items C and E, Part II items D-G and Part IV totals from a statements() result.

    Instructions for Form 8985 and 8985-V (https://irs.gov/instructions/i8985, read 2026-12-14):
    Part I item C is the number of Forms 8986; item E is "1 of 1" (batches over 500 partners
    are not built); Part II items D-G match the Forms 8986; Part IV totals each adjusted K-1
    line and code across the Forms 8986, columns (d), (f), (g) and (h) = (d) + (g), with
    "NA" in column (c) when no code applies and totals of (f), (g) and (h) at the bottom.
    An AAR partnership files it with the AAR; an audited partnership submits it electronically
    within 60 days after the adjustments are finally determined. A corrected Form 8985 must
    include all the Forms 8986 originally submitted.
    """
    if type(result) is not dict or not {"push_out", "part_ii", "partners"} <= set(result):
        raise guided("Form 8986", "Form 8985",
            "Give the result of form8986.statements().",
            "Pass the result of form8986.statements().")
    if type(corrected) is not bool:
        raise guided("Form 8986", "Form 8985",
            "Say whether this is a corrected Form 8985.",
            "Set the corrected flag to true or false.")
    n = len(result["partners"])
    if not 1 <= n <= 500:
        raise guided("Form 8986", "Form 8985",
            "More than 500 Forms 8986 go in batches; use form8985_batches.",
            "Split the Forms 8986 into batches with form8985_batches.")
    return _form8985(result, result["partners"], corrected, 1, 1)


def _form8985(result, partners, corrected, batch, of):
    n = len(partners)
    order, sums = [], {}
    for p in partners:
        for r in p["part_v"]:
            k = (r["a_line"], r["c_code"] or "NA")
            if k not in sums:
                order.append(k)
                sums[k] = {"b": r["b_title"], "d": 0, "f": 0, "g": 0}
            for col, key in (("d", "d_as_reported"), ("f", "f_approved_modifications"),
                             ("g", "g_adjustment_net_of_modifications")):
                sums[k][col] += cents(r[key], signed=True)
    part_iv = [{"a": k[0], "b": sums[k]["b"], "c": k[1], "d": usd(sums[k]["d"]), "f": usd(sums[k]["f"]),
                "g": usd(sums[k]["g"]), "h": usd(sums[k]["d"] + sums[k]["g"])} for k in order]
    total = {c: usd(sum(sums[k][c] for k in order)) for c in ("f", "g")}
    total["h"] = usd(sum(sums[k]["d"] + sums[k]["g"] for k in order))
    review = ["A corrected Form 8985 must include all the Forms 8986 originally submitted."] if corrected else []
    review.append("File with the AAR in the same manner as the AAR." if result["push_out"] == "aar" else
                  "Submit electronically within 60 days after the adjustments are finally determined.")
    if of > 1:
        review.append("Batched submission: each batch's Form 8985 totals its own Forms 8986 here; the "
                      "instructions don't say whether the summary Form 8985 (box D) totals every batch, so "
                      "check its Part IV.")
    return {"corrected": corrected, "part_i": {"C_number_of_forms_8986": n, "D_summary": batch == 1,
                                               "E_batch": f"{batch} of {of}"},
            "part_ii": dict(result["part_ii"]), "part_iv": part_iv, "part_iv_totals": total,
            "review": review, "source": "Instructions for Form 8985 and Form 8985-V (read 2026-12-14)"}


def form8985_batches(result, batches, *, corrected=False):
    """Forms 8985 for a batched push-out submission (Instructions for Form 8985 (Rev. December 2024),
    "Special instructions for ... more than 500 partners"): when the submission is too large for one
    electronic file, "each batch of Forms 8986 must have an associated Form 8985"; the first batch's
    Form 8985 is the summary, with box D checked and "1 of X" in box E; later batches leave box D
    unchecked and enter "2 of X" and so on; every batch has the same tracking numbers.

    batches: lists of partner ids, together naming each partner once (the file-size limit decides
    where to split, so the caller chooses the batches)."""
    if type(result) is not dict or "partners" not in result:
        raise guided("Form 8986", "Form 8985", "Give the result of form8986.statements().",
            "Pass the result of form8986.statements().")
    if type(batches) is not list or len(batches) < 2:
        raise guided("Form 8986", "Form 8985 batches", "A batched submission has two or more batches.",
            "Give two or more batches of partner ids, or use form8985 for one.")
    by_id = {p["partner_id"]: p for p in result["partners"]}
    named = [pid for b in batches if type(b) is list for pid in b]
    if any(type(b) is not list or not b for b in batches) or sorted(named) != sorted(by_id):
        raise guided("Form 8986", "Form 8985 batches",
            "The batches must name every partner's Form 8986 once, with no empty batch.",
            "List each partner id in exactly one batch.")
    return [_form8985(result, [by_id[pid] for pid in b], corrected, i, len(batches))
            for i, b in enumerate(batches, start=1)]


def aar_tracking_number(*, furnished_date, ein, sequence=1):
    """Outgoing tracking number for an AAR partnership pushing out adjustments (Instructions for Form
    8985, Rev. December 2024): YYMM of the date the Forms 8986 were sent (Part II item G), the last
    four digits of the EIN (Part II item C), a dash, then 000001 (000002 for the second AAR filed for
    the reviewed year, and so on)."""
    import datetime
    import re
    try:
        d = datetime.date.fromisoformat(furnished_date)
    except (TypeError, ValueError):
        raise guided("Form 8985", "Tracking number", "furnished_date must be YYYY-MM-DD.",
            "Enter the Part II item G date as YYYY-MM-DD.") from None
    if type(ein) is not str or not re.fullmatch(r"\d{2}-\d{7}", ein):
        raise guided("Form 8985", "Tracking number", "ein must be NN-NNNNNNN.", "Enter the EIN as NN-NNNNNNN.")
    if type(sequence) is not int or not 1 <= sequence <= 999999:
        raise guided("Form 8985", "Tracking number", "sequence counts the AARs filed for the reviewed year.",
            "Give 1 for the first AAR, 2 for the second, and so on.")
    return f"{d.year % 100:02d}{d.month:02d}{ein[-4:]}-{sequence:06d}"

