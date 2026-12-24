"""Form 1065 (2025) Paid Preparer Use Only section and the "May the IRS discuss" box.

Source: 2025 Instructions for Form 1065, "Paid Preparer" and "Paid Preparer Authorization"
(irs.gov/pub/irs-prior/i1065--2025.pdf, page 6, read 2026-12-14): anyone paid to prepare the
return signs it and fills in the other blanks of the section; "A paid preparer can't use a social
security number (SSN) in the Paid Preparer Use Only section. The paid preparer must use a PTIN."
The "Yes" box authorizes the IRS to discuss the return with the paid preparer who signs it, so it
is answered only when there is a paid preparer.

Signatures and dates are left for the signers; nothing here signs the return.
"""
import re

from .individual_payroll import WorkpaperError, guided

PREPARER = ("name", "ptin", "self_employed", "firm_name", "firm_ein", "firm_address", "phone")
PTIN = re.compile(r"P[0-9]{8}")
EIN = re.compile(r"[0-9]{2}-[0-9]{7}")
PHONE = re.compile(r"[0-9]{3}-[0-9]{3}-[0-9]{4}")


def _text(value, label):
    if type(value) is not str or not value.strip() or len(value) > 120:
        raise guided("Form 1065", f"Paid Preparer Use Only, {label}",
            f"The paid preparer {label} needs an entry.",
            f"Enter the paid preparer {label} as 1 to 120 characters.")
    return value.strip()


def preparer(given):
    """Validate {"paid_preparer": None or details, "irs_may_discuss": bool or None}."""
    if type(given) is not dict or set(given) != {"paid_preparer", "irs_may_discuss"}:
        raise guided("Form 1065", "Paid Preparer Use Only",
            "preparer needs paid_preparer (or null for a return the partnership prepares itself) "
            "and irs_may_discuss.",
            "Give preparer with exactly paid_preparer and irs_may_discuss.")
    p = given["paid_preparer"]
    if p is None:
        if given["irs_may_discuss"] is not None:
            raise guided("Form 1065", "May the IRS discuss this return",
                "'May the IRS discuss this return with the preparer' is answered only when a paid "
                "preparer signs the return.",
                "Set irs_may_discuss to null, or enter the paid preparer's details.")
        return {"paid_preparer": None, "irs_may_discuss": None}
    if type(given["irs_may_discuss"]) is not bool:
        raise guided("Form 1065", "May the IRS discuss this return",
            "Say whether the IRS may discuss the return with the paid preparer (true or false).",
            "Set irs_may_discuss to true or false.")
    if type(p) is not dict or set(p) != set(PREPARER):
        raise guided("Form 1065", "Paid Preparer Use Only",
            "The paid preparer needs " + ", ".join(PREPARER) + ".",
            f"Give paid_preparer with exactly these keys: {', '.join(PREPARER)}.")
    if type(p["self_employed"]) is not bool:
        raise guided("Form 1065", "Paid Preparer Use Only",
            "Say whether the paid preparer is self-employed (true or false).",
            "Set self_employed to true or false.")
    out = {k: _text(p[k], k.replace("_", " ")) for k in PREPARER
           if k != "self_employed" and not (k == "firm_ein" and p[k] is None and p["self_employed"])}
    out["self_employed"] = p["self_employed"]
    out.setdefault("firm_ein", None)  # a self-employed preparer without an EIN leaves it blank
    if not PTIN.fullmatch(out["ptin"]):
        raise guided("Form 1065", "Paid Preparer Use Only, PTIN",
            "The paid preparer must use a PTIN (P and 8 digits), not an SSN.",
            "Enter ptin as the letter P followed by 8 digits.")
    if out["firm_ein"] is not None and not EIN.fullmatch(out["firm_ein"]):
        raise guided("Form 1065", "Paid Preparer Use Only, firm's EIN",
            "The firm's EIN must be NN-NNNNNNN.",
            "Enter firm_ein as NN-NNNNNNN; a self-employed preparer without one gives null.")
    if not PHONE.fullmatch(out["phone"]):
        raise guided("Form 1065", "Paid Preparer Use Only, phone",
            "The firm's phone number must be NNN-NNN-NNNN.",
            "Enter phone as NNN-NNN-NNNN.")
    return {"paid_preparer": out, "irs_may_discuss": given["irs_may_discuss"]}
