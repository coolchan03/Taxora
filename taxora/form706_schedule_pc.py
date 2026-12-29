"""Schedule PC (Form 706) (August 2025), Protective Claim for Refund: reviewed claim record.

Sources (pinned, verified against data/irs-2025-pdf-sha256.json):
  f706spc--2025.pdf (Part I lines 1-8, Part II lines 9-12, Part III line 13)
  i706--2025.pdf pages 55-56, "Schedule PC--Protective Claim for Refund" and
  "How to Complete Schedule PC (Form 706)"

This schedule is a protective claim for refund under section 2053. The printed form has no
tax computation. This module validates and records the claim fields the form and
instructions require; it computes no tax, applies no deduction, and does not decide
whether a claim is deductible or timely.

Validation from the form and instructions:
  - Part I: decedent, fiduciary, date of death, contact details and line 7 number of
    claims; line 8 says whether the same fiduciary filed the original Form 706.
  - Part II: exactly one of line 9a (protective/initial), 10a (partial) or 11a (full and
    final) applies. Line 9b amount in contest belongs to 9a; lines 10b/10c and 11b/11c
    (prior protective claim filing date and amount presently claimed) belong to 10a/11a.
  - Line 12: at least one claim row with schedule, line, item and identification. Columns
    (g) ancillary expenses and (h) amount of tax to be refunded are completed only for a
    partial or final claim (i706 page 56).
  - Part III line 13: required when line 7 is more than one or another Schedule PC or
    Form 843 was previously filed. Each row gives date of death, IRS office, date filed,
    claim kind and amount in contest.

Refused (ValueError): unreviewed; missing or malformed identities/dates; more than one
claim type; amounts that belong to another claim type; no claim rows; a required Part III
left out; a partial or final claim without its prior date, claimed amount or refund
amount. Not built: Form 706 schedule/item cross-checks; amended-return lines 13/14a/14b.
"""
import datetime

from taxora.diagnostics import refuse
from taxora.money import money

FORM = "Schedule PC (Form 706)"
ZERO = "0.00"
CLAIM_TYPES = ("protective", "partial", "final")
ANCILLARY_STATUS = ("estimated", "agreed_upon", "paid")
SOURCES = {
    "f706spc--2025.pdf": "b20cbbe6e3af1235ca7aee0b547a3f00cf6dadc759e43b1e7e7fef3f7bd87a19",
    "i706--2025.pdf": "2a770dc8b7866838395d272b0ccfd4c6d4dc24efa6a1d9adf05c28f19f3d0411",
}


def _text(line, label, value, *, required=True):
    if value is None:
        if required:
            raise refuse(FORM, line, f"Missing Schedule PC {label}.", f"Enter Schedule PC {label}.")
        return None
    if not isinstance(value, str):
        raise refuse(FORM, line, f"Schedule PC {label} must be text.", f"Enter Schedule PC {label} as text.")
    text = value.strip()
    if not text and required:
        raise refuse(FORM, line, f"Missing Schedule PC {label}.", f"Enter Schedule PC {label}.")
    return text or None


def _date(line, label, value, *, required=True):
    text = _text(line, label, value, required=required)
    if text is None:
        return None
    try:
        return datetime.date.fromisoformat(text).isoformat()
    except ValueError:
        raise refuse(FORM, line, f"Schedule PC {label} must be a date as YYYY-MM-DD.",
                     f"Enter Schedule PC {label} as YYYY-MM-DD.") from None


def _amount(line, label, value, *, required=True, default=None):
    if value is None or (isinstance(value, str) and not value.strip()):
        if required:
            raise refuse(FORM, line, f"Missing Schedule PC {label}; enter 0 if none.",
                         f"Enter Schedule PC {label}; enter 0 if none.")
        return default
    text = value.strip() if isinstance(value, str) else str(value)
    amount = money(text)
    if amount < 0:
        raise refuse(FORM, line, f"Schedule PC {label} can't be negative.",
                     f"Enter Schedule PC {label} as zero or a positive amount.")
    return f"{amount:.2f}"


def _bool(line, label, value, *, default):
    if value is None or value == "":
        return default
    if type(value) is not bool:
        raise refuse(FORM, line, f"Schedule PC {label} must be true or false.",
                     f"Set Schedule PC {label} to true or false.")
    return value


def _mapping(line, label, value):
    if not isinstance(value, dict):
        raise refuse(FORM, line, f"Schedule PC {label} must be a mapping.",
                     f"Enter Schedule PC {label} as a mapping of fields.")
    return value


def _sequence(line, label, value, *, required=False):
    if value is None:
        value = []
    if not isinstance(value, (list, tuple)):
        raise refuse(FORM, line, f"Schedule PC {label} must be a list.", f"Enter Schedule PC {label} as a list.")
    value = list(value)
    if required and not value:
        raise refuse(FORM, line, f"Schedule PC {label} needs at least one row.",
                     f"Enter at least one row for Schedule PC {label}.")
    return value


def _ssn(value):
    text = _text("2", "decedent's social security number", value)
    digits = text.replace("-", "").replace(" ", "")
    if len(digits) != 9 or not digits.isdigit():
        raise refuse(FORM, "2", "Schedule PC line 2 must be a nine-digit social security number.",
                     "Enter the decedent's nine-digit social security number.")
    return text


def _claim_row(index, raw, claim_type):
    row = _mapping("12", f"line 12 claim {index}", raw)
    claim = {
        "schedule": _text("12", f"line 12 claim {index} column (a) Form 706 schedule", row.get("schedule")),
        "schedule_line": _text("12", f"line 12 claim {index} column (b) schedule line number",
                               row.get("schedule_line")),
        "item_number": _text("12", f"line 12 claim {index} column (c) schedule item number",
                             row.get("item_number")),
        "identification": _text("12", f"line 12 claim {index} column (d) identification of the claim",
                                row.get("identification")),
        "prior_deducted": _amount("12", f"line 12 claim {index} column (e) amount already deducted",
                                  row.get("prior_deducted"), required=False),
        "present_deduction": _amount("12", f"line 12 claim {index} column (f) amount presently claimed",
                                     row.get("present_deduction"), required=False, default=ZERO),
    }
    status = row.get("ancillary_status")
    if isinstance(status, str):
        status = status.strip().lower().replace(" ", "_").replace("-", "_")
    ancillary = _amount("12", f"line 12 claim {index} column (g) ancillary expenses",
                        row.get("ancillary_amount"), required=False)
    refund = _amount("12", f"line 12 claim {index} column (h) amount of tax to be refunded",
                     row.get("refund_amount"), required=False)
    if claim_type == "protective":
        if status not in (None, "") or (ancillary not in (None, ZERO)) or (refund not in (None, ZERO)):
            raise refuse(FORM, "12", "Schedule PC columns (g) and (h) are completed only for a partial or "
                         "final claim, not an initial protective claim.",
                         "Clear columns (g) and (h), or mark the claim partial or final.")
        claim.update({"ancillary_status": None, "ancillary_amount": None, "refund_amount": None})
        return claim
    if status not in (None, "") and status not in ANCILLARY_STATUS:
        raise refuse(FORM, "12", f"Schedule PC line 12 claim {index} ancillary status must be estimated, "
                     "agreed upon or paid.",
                     "Set ancillary_status to estimated, agreed_upon or paid.")
    if ancillary not in (None, ZERO) and status in (None, ""):
        raise refuse(FORM, "12", f"Schedule PC line 12 claim {index} has ancillary expenses without a status.",
                     "Set ancillary_status to estimated, agreed_upon or paid.")
    if refund is None:
        raise refuse(FORM, "12", f"Schedule PC line 12 claim {index} needs column (h) amount of tax to be "
                     "refunded for a partial or final claim.",
                     "Enter the amount of tax to be refunded in column (h).")
    claim.update({"ancillary_status": status or None, "ancillary_amount": ancillary, "refund_amount": refund})
    return claim


def _other_row(index, raw):
    row = _mapping("13", f"line 13 other filing {index}", raw)
    kind = _text("13", f"line 13 other filing {index} claim kind", row.get("kind"))
    kind = kind.lower().replace(" ", "_").replace("-", "_")
    if kind not in CLAIM_TYPES:
        raise refuse(FORM, "13", f"Schedule PC line 13 other filing {index} kind must be protective, "
                     "partial or final.",
                     "Set kind to protective, partial or final.")
    return {
        "date_of_death": _date("13", f"line 13 other filing {index} date of death", row.get("date_of_death")),
        "irs_office": _text("13", f"line 13 other filing {index} IRS office", row.get("irs_office")),
        "date_filed": _date("13", f"line 13 other filing {index} date filed", row.get("date_filed")),
        "kind": kind,
        "amount_in_contest": _amount("13", f"line 13 other filing {index} amount in contest",
                                     row.get("amount_in_contest")),
    }


def schedule_pc(*, identity, claim_type, claims, reviewed, amount_in_contest=None,
                prior_filing_date=None, claim_amount=None, other_filings=None):
    """Validate and record one Schedule PC (Form 706). Computes no tax."""
    if reviewed is not True:
        raise refuse(FORM, "n/a", "Schedule PC requires an explicitly reviewed input set.",
                     "Review the claim information, then mark the input set reviewed.")
    part1_in = _mapping("1", "Part I identity", identity)
    decedent_name = _text("1", "line 1 decedent name", part1_in.get("decedent_name"))
    decedent_ssn = _ssn(part1_in.get("decedent_ssn"))
    fiduciary_name = _text("3", "line 3 fiduciary name", part1_in.get("fiduciary_name"))
    date_of_death = _date("4", "line 4 date of death", part1_in.get("date_of_death"))
    number_of_claims = part1_in.get("number_of_claims")
    if isinstance(number_of_claims, bool) or not isinstance(number_of_claims, int) or number_of_claims < 1:
        raise refuse(FORM, "7", "Schedule PC line 7 number of claims must be a whole number of 1 or more.",
                     "Enter the number of Schedules PC filed with Form 706.")
    same_fiduciary = _bool("8", "line 8 same fiduciary", part1_in.get("same_fiduciary"), default=True)
    prior_filed = _bool("7", "line 7 prior Schedule PC or Form 843 filed", part1_in.get("prior_filed"),
                        default=False)
    part1 = {
        "decedent_name": decedent_name, "decedent_ssn": decedent_ssn,
        "fiduciary_name": fiduciary_name, "date_of_death": date_of_death,
        "address": _text("5", "line 5 address", part1_in.get("address"), required=False),
        "telephone": _text("6", "line 6 daytime telephone number", part1_in.get("telephone"), required=False),
        "number_of_claims": number_of_claims, "same_fiduciary": same_fiduciary,
        "prior_filed": prior_filed,
    }

    if not isinstance(claim_type, str) or claim_type.strip().lower() not in CLAIM_TYPES:
        raise refuse(FORM, "9a", "Schedule PC needs claim_type: protective, partial or final.",
                     "Check line 9a, 10a or 11a and give claim_type as protective, partial or final.")
    claim_type = claim_type.strip().lower()
    part2 = {"claim_type": claim_type}
    if claim_type == "protective":
        if prior_filing_date not in (None, "") or claim_amount not in (None, ""):
            raise refuse(FORM, "9a", "Schedule PC lines 10b/10c and 11b/11c belong to a partial or final "
                         "claim, not an initial protective claim.",
                         "Clear prior_filing_date and claim_amount, or mark the claim partial or final.")
        part2.update({
            "amount_in_contest": _amount("9b", "line 9b amount in contest", amount_in_contest),
            "prior_filing_date": None, "claim_amount": None,
        })
        claim_line = "9a"
    else:
        partial = claim_type == "partial"
        date_line = "10b" if partial else "11b"
        amount_line = "10c" if partial else "11c"
        claim_line = "10a" if partial else "11a"
        if amount_in_contest not in (None, ""):
            raise refuse(FORM, "9b", "Schedule PC line 9b amount in contest belongs to an initial protective "
                         "claim, not a partial or final claim.",
                         "Clear amount_in_contest, or mark the claim protective.")
        if prior_filing_date in (None, ""):
            raise refuse(FORM, date_line, f"Schedule PC line {date_line} prior protective claim filing date "
                         "is required for a partial or final claim.",
                         f"Enter the date the protective claim was filed on line {date_line}.")
        part2.update({
            "amount_in_contest": None,
            "prior_filing_date": _date(date_line, f"line {date_line} prior protective claim filing date",
                                       prior_filing_date),
            "claim_amount": _amount(amount_line, f"line {amount_line} amount presently claimed", claim_amount),
        })

    rows = _sequence("12", "line 12 claim information", claims)
    if not rows:
        raise refuse(FORM, "12", "Schedule PC line 12 needs at least one claim or expense row.",
                     "Enter the claim or expense information on line 12.")
    part2["claims"] = [_claim_row(index, row, claim_type) for index, row in enumerate(rows, 1)]

    others_raw = _sequence("13", "line 13 other filings", other_filings)
    if (number_of_claims > 1 or prior_filed) and not others_raw:
        raise refuse(FORM, "13", "Schedule PC Part III line 13 is required when line 7 is more than one or "
                     "another Schedule PC or Form 843 was previously filed.",
                     "Complete Part III line 13 with each earlier claim.")
    others = [_other_row(index, row) for index, row in enumerate(others_raw, 1)]
    return {
        "form": FORM, "tax_computed": False,
        "note": "Schedule PC is a protective claim for refund. It computes no tax and decides no deductibility.",
        "part1": part1, "part2": part2, "part3": {"other_filings": others},
        "claim_line": claim_line, "lines": {"7": number_of_claims},
        "sources": dict(SOURCES),
    }
