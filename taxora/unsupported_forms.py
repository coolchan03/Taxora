"""Forms 8867, 5472, 8858 and 8938: no 2025 revision published by the IRS.

Owner decision: for tax year 2025 these forms are computed and printed from the 2026 revision copies
(references/federal/irs/2026-reference, hash-matched to the pins in data/irs-v1-sources-sha256.json,
usable_for_2025 false). Every output that uses one carries a visible warning and is recorded as
partial, not complete. The 2024 and 2026 paths are unchanged.
"""

HEADER_WARNING = "2026 form revision used for tax year 2025 - unverified"

UNVERIFIED_2025 = {
    "8867": "Form 8867 (Paid Preparer's Due Diligence Checklist): 2026 revision used for 2025",
    "5472": "Form 5472 (Foreign-Owned U.S. Corporation): 2026 revision used for 2025",
    "8858": "Form 8858 (Foreign Disregarded Entities and Foreign Branches): 2026 revision used for 2025",
    "8938": "Form 8938 (Specified Foreign Financial Assets): 2026 revision used for 2025",
}

# Pinned 2026 reference copies (sha256 from data/irs-v1-sources-sha256.json; usable_for_2025 false).
REFERENCE_SHA256 = {
    "8867": "67d011ae6bf378ce370f551c2dc5da8068fa3aafc7b972d9fdcf7ac3c55ea150",
    "5472": "e885f1535c617fa2fd572c99240ec7ac52e279a4ca6b6372dfd5790b459c8d7f",
    "8858": "457475ab5a4746ad7d508b9f4854d31ab312e975662a44df6343f73bd0fa2c47",
    "8938": "dbc61d2a5b9828fed2471ff356e7af00b09b1f01ab46661e1a6f6ba23f47072e",
}

# Attachment Sequence No. printed in the pinned 2026 reference copies.  Form 5472 prints no
# sequence number.  These order the four reference forms in a 2025 print set only; they do
# not turn the 2026 revisions into verified 2025 forms.
REFERENCE_SEQUENCE = {"8867": 70, "8858": 140, "8938": 938, "5472": None}


def is_unverified_2025(tax_year, form_number: str) -> bool:
    return tax_year == 2025 and form_number in UNVERIFIED_2025


def is_reference_2026_form(tax_year, form_number) -> bool:
    """True for the four forms printed from pinned 2026 copies on a 2025 return."""
    return tax_year == 2025 and str(form_number) in REFERENCE_SEQUENCE


def warning(form_number: str, where: str) -> dict:
    """A visible, non-blocking warning naming the form and where it is used."""
    return {"severity": "warning", "form": form_number, "where": where,
            "header": HEADER_WARNING, "message": UNVERIFIED_2025[form_number]}
