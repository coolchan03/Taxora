"""Forms 8867, 5472, 8858 and 8938 for tax year 2025: the continuous-use revisions in force for 2025.

Checked 2026-12-24 against irs.gov/pub/irs-prior (pins in data/irs-continuous-use-2025-pdf-sha256.json).
None of these forms has a revision dated 2025, but each has an earlier continuous-use revision that the IRS
used for 2025 returns; the next revision of each is dated November or December 2026:

- Form 8867 (Rev. November 2024) with its instructions (Rev. November 2025), which cover 2025 returns;
  no November 2025 form was issued.
- Form 5472 (Rev. December 2023) with its instructions (Rev. December 2024), which say "Use with December
  2023 revision of Form 5472".
- Form 8858 (Rev. December 2024) with its instructions (Rev. December 2024), which say "Use with the
  December 2024 revision of Form 8858".
- Form 8938 (Rev. November 2021) with its instructions (Rev. November 2021).

Earlier, by the owner's direction while no 2025 revision was known, tax year 2025 used the 2026 copies with
an "unverified" warning. Taxora computes nothing inside these forms; the returns only count or flag them
(Form 1040 EIC, Form 1120 Schedule K question 7, Form 1065 Schedule B lines 13a and 20), so with the 2025
revisions identified no 2025 output carries the warning. The warning machinery stays for any form put
back in UNVERIFIED_2025.
"""

HEADER_WARNING = "2026 form revision used for tax year 2025 - unverified"

UNVERIFIED_2025 = {}

REVISIONS_2025 = {
    "8867": {"form": ("f8867--2024.pdf", "(Rev. November 2024)",
                      "626b6c8da0305aebf218f2ec3ea5b99072fab19dff8d361d73bcf84508321fa3"),
             "instructions": ("i8867--2025.pdf", "(Rev. November 2025)",
                              "c37c22953050c106d7f5233f6e521fbca38949209f2c6657e4f133532e2ab623")},
    "5472": {"form": ("f5472--2023.pdf", "(Rev. December 2023)",
                      "7ac5b2c3ea1c1184cde04f52b6f2faa88d30124d8617beda350da1be5e0c2c1d"),
             "instructions": ("i5472--2024.pdf", "(Rev. December 2024)",
                              "a2493d8dd967b9ec085984d1e6123dc408522d1f03fe19c9acfe546e755b7ac3")},
    "8858": {"form": ("f8858--2024.pdf", "(Rev. December 2024)",
                      "a15554afc0f5e7ec13976e35b19b91357689c86b5e35210683c95ac64b9217c9"),
             "instructions": ("i8858--2024.pdf", "(Rev. December 2024)",
                              "9b2c161b142f222689eb96afd55731902122357e358672b2d513b1794c3c3b67")},
    "8938": {"form": ("f8938--2021.pdf", "(Rev. November 2021)",
                      "841fe09a3999c44080ef33f0e476aed45acc8c9e60f034ffdb7f27cf969601ef"),
             "instructions": ("i8938--2021.pdf", "(Rev. November 2021)",
                              "6c6a5317c4a5f561b7b96ea48747a340b3cada7406538cbbca899d9eef83d430")},
}

# Pinned 2026 reference copies (sha256 from data/irs-v1-sources-sha256.json; usable_for_2025 false).
REFERENCE_SHA256 = {
    "8867": "67d011ae6bf378ce370f551c2dc5da8068fa3aafc7b972d9fdcf7ac3c55ea150",
    "5472": "e885f1535c617fa2fd572c99240ec7ac52e279a4ca6b6372dfd5790b459c8d7f",
    "8858": "457475ab5a4746ad7d508b9f4854d31ab312e975662a44df6343f73bd0fa2c47",
    "8938": "dbc61d2a5b9828fed2471ff356e7af00b09b1f01ab46661e1a6f6ba23f47072e",
}


def is_unverified_2025(tax_year, form_number: str) -> bool:
    return tax_year == 2025 and form_number in UNVERIFIED_2025


def warning(form_number: str, where: str) -> dict:
    """A visible, non-blocking warning naming the form and where it is used."""
    return {"severity": "warning", "form": form_number, "where": where,
            "header": HEADER_WARNING, "message": UNVERIFIED_2025[form_number]}
