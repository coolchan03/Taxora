"""Form 1041 (2025) ESBT NIIT: the S-portion Form 8960 worksheet that feeds the combined ESBT
Form 8960 lines 7 and 19a (taxora/form1041_schedule_g.py niit_esbt).

Sources (pinned, official IRS 2025 text; hashes in data/irs-2025-pdf-sha256.json):
  i8960--2025.pdf (b10fbb23...) "Special computational rules for electing small business
    trusts (ESBTs)": the ESBT computes NII for the S portion and non-S portion separately;
    complete lines 1-11 of Form 8960 with the non-S items and add the S portion's undistributed
    NII to line 7; AGI for line 19a is the non-S AGI plus the net income or loss from the S
    portion as a single item; "the S portion's Form 8960 worksheet" supplies the line 7 and
    line 19a amounts. Line 18b is the Section 170(b) charitable rule for the S portion (entered
    as a combined reviewed deduction, see Refused below). Line 21 goes to Form 1041 Schedule G
    line 5 (a single combined NIIT, not a separate S-portion tax).
  i1041--2025.pdf "Electing Small Business Trusts (ESBTs)" and "ESBT (S Portion Only)": the
    S-portion AGI is computed as for an individual, except administration costs allocable to the
    S portion are deducted in arriving at AGI.

Computed here (S-portion worksheet, i8960 2025 style; amounts are reviewed caller entries):
  12 = 8 - 11 (signed; the S-portion undistributed NII, which goes to the combined line 7)
  19a item = S-portion gross income in AGI - S-portion AGI deductions (signed; one item)

Refused (ValueError with guidance), never estimated:
  - any S-portion item outside the entries below (passive activity, CFC/PFIC/QEF, disposition of
    S corporation stock, deduction recoveries, Form 8814, etc.): each needs its own Form 8960
    worksheet that is not built; complete it by hand and enter only lines 8, 11 and the AGI pair.
  - a grantor portion of the ESBT (its own grantor-trust rules) and nonresident-alien grantor
    reallocations.
  - negative line 8, line 11 or AGI deductions; a missing entry; unreviewed input.
"""
from taxora.form1041_schedule_g import _amt, _signed_amt, niit_esbt
from .diagnostics import refuse

ALLOWED = ("line8", "line11", "s_gross_income_agi", "s_agi_deductions")
GUIDE = ("ESBT S-portion Form 8960 worksheet: enter only line 8 (S-portion investment income), "
         "line 11 (deductions allocable to that income), the S-portion gross income included in "
         "AGI and the S-portion AGI deductions (administration costs allocable to the S portion). "
         "Passive activity, CFC/PFIC/QEF, disposition of S corporation stock, deduction recoveries "
         "and grantor-portion items need their own Form 8960 worksheets, which are not built.")


def s_portion_worksheet(*, entries, reviewed):
    """Return {"12": S-portion NII (signed), "7": same, "19a": S-portion AGI item (signed)}.

    entries: dict with keys from ALLOWED (strings or Decimals). Optional "grantor_portion"
      must be absent or falsy. reviewed must be True.
    """
    if reviewed is not True:
        raise refuse('Form 1041', 'n/a', "ESBT S-portion Form 8960 worksheet requires an explicitly reviewed "
                         "input set.", "ESBT S-portion Form 8960 worksheet requires an explicitly reviewed "
                         "input set.")
    if not isinstance(entries, dict):
        raise refuse('Form 1041', 'n/a', "ESBT S-portion worksheet entries must be a dict.", "ESBT S-portion worksheet entries must be a dict.")
    if entries.get("grantor_portion"):
        raise refuse('Form 1041', 'n/a', "ESBT grantor portion NIIT (grantor-trust rules and nonresident alien "
                         "reallocations) is refused; it is not built.", "ESBT grantor portion NIIT (grantor-trust rules and nonresident alien "
                         "reallocations) is refused; it is not built.")
    extra = set(entries) - set(ALLOWED) - {"grantor_portion"}
    if extra:
        raise refuse('Form 1041', 'n/a', f"ESBT S-portion worksheet item(s) not built: {sorted(extra)}. {GUIDE}", f"ESBT S-portion worksheet item(s) not built: {sorted(extra)}. {GUIDE}")
    l8 = _amt("ESBT S-portion Form 8960 line 8", entries.get("line8"))
    l11 = _amt("ESBT S-portion Form 8960 line 11", entries.get("line11"))
    gross = _signed_amt("ESBT S-portion gross income in AGI", entries.get("s_gross_income_agi"))
    agi_ded = _amt("ESBT S-portion AGI deductions", entries.get("s_agi_deductions"))
    l12 = l8 - l11
    l19a = gross - agi_ded
    return {"8": l8, "11": l11, "12": l12, "7": l12, "19a": l19a,
            "s_gross_income_agi": gross, "s_agi_deductions": agi_ded}


def esbt_niit(*, non_s_line8, deductions_line11, non_s_agi, deductions_18b, s_portion_entries,
              reviewed):
    """Combined ESBT NIIT (Form 8960 lines 7-21) with the S-portion worksheet.

    non_s_line8, deductions_line11 (non-S portion line 11 only), non_s_agi and deductions_18b
    are passed to niit_esbt; the S-portion worksheet supplies line 7 and the 19a item.
    """
    s = s_portion_worksheet(entries=s_portion_entries, reviewed=reviewed)
    out = niit_esbt(non_s_line8=non_s_line8, s_portion_nii=s["7"],
                    deductions_line11=deductions_line11, non_s_agi=non_s_agi,
                    s_portion_net_income=s["19a"], deductions_18b=deductions_18b,
                    reviewed=True)
    out["s_portion_worksheet"] = s
    return out
