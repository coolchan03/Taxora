"""Data-only 2025 filings: required entries and the few printed cross-checks, no tax computation.

Forms 56, 2848, 8821, 8822, 8822-B, 8233, 8833, 8288-A, 8979 and 706-CE. Sources are the pinned blank forms named in
SOURCES (data/irs-niche-2025-pdf-sha256.json, data/irs-niche2-2025-pdf-sha256.json and
data/irs-2025-pdf-sha256.json); Form 56 is Rev. November 2022 and Form 8979 Rev. September 2025. Instructions that are not
pinned are not applied: a record accepted here is complete on its face only. Not built: printing.
"""
from taxora.diagnostics import refuse
from taxora.niche_inputs import amount, require_reviewed

SOURCES = {name: digest for name, digest in (
    ("f2848.pdf", "14377021f95856c453d903aae6a178d8371b3a96e65c28418862394d9f8c2d8e"), ("f8821.pdf", "8c9561c2059c30866d8e80e8db85e3847d68e6fa74cebf4062d6dadca372799c"), ("f8822.pdf", "200ec0db82a1f8ea0c37f5ffdad562926dfe26c1d537ff701755989ce4197be6"),
    ("f8822b.pdf", "fd3d92787b8344f5895236723ddf6e43a215108493b7c6b45ea4edb4aaced021"), ("f8233.pdf", "6a614673727fcb21fa8b3d2a9d5c0cb05ed1b18e7344a858125d2c91007abd9a"), ("f8833.pdf", "e678fe7cb1042cc6c388a2c1b44ff5cc9e262c939465f9c2fffdbb33c653f5ff"),
    ("f8288a.pdf", "63e6703e522d6ff9986109df8dd1348e9341786bf52057243c1dc7dcfb26eace"), ("f706ce--2025.pdf", "8559905c871f90bb45532aa81063d8caf2281744e54f4fdd0a875031009352a1"))}

SOURCES["f56--2022.pdf"] = "e5d5258289c677a091527e492491daf9d412149994dde10ea747152f001ae9d8"
SOURCES["f8979--2025.pdf"] = "3028646b7ad55e99a5d92cb5175f1bde43212e201be25ce59b0d431b60b82fb1"

# form -> {entry name: printed line}
REQUIRED = {
    "Form 56": {"person": "Part I", "identifying_number": "Part I", "fiduciary": "Part I", "authority": "1",
                "authority_date": "2", "tax_types": "3", "tax_forms": "4"},
    "Form 8979": {"partnership": "Name", "ein": "EIN", "tax_year_ending": "Year", "reason": "I",
                  "representative": "II-III", "signed": "IV"},
    "Form 2848": {"taxpayer": "1", "taxpayer_id": "1", "representatives": "2", "matters": "3", "signed": "7"},
    "Form 8821": {"taxpayer": "1", "taxpayer_id": "1", "designees": "2", "tax_information": "3", "signed": "6"},
    "Form 8822": {"returns_affected": "1", "name": "3a", "taxpayer_id": "3b", "old_address": "6a",
                  "new_address": "7", "signed": "Sign"},
    "Form 8822-B": {"returns_affected": "1", "business_name": "4a", "ein": "4b", "change": "5", "signed": "10"},
    "Form 8233": {"name": "1", "address": "4", "services": "11a", "compensation": "11b", "treaty": "12a",
                  "article": "12b", "exempt_amount": "12c", "country": "12d", "facts": "14"},
    "Form 8833": {"name": "Name", "taxpayer_id": "Name", "treaty_country": "1a", "article": "1b",
                  "code_provision": "2", "explanation": "6"},
    "Form 8288-A": {"date_of_transfer": "1", "withholding_agent": "Agent", "foreign_person": "Person",
                    "amount_realized": "3", "tax_withheld": "4", "section": "5", "person_type": "6"},
    "Form 706-CE": {"decedent": "1a", "date_of_death": "4", "executor": "6", "foreign_government": "9",
                    "tax_determined": "10", "convention": "11", "payments": "12", "property": "13"},
}


def record(form, entries, *, reviewed, corporation=False):
    if form not in REQUIRED:
        raise refuse("Form", "?", f"{form} is not handled here.", "Choose a listed form.")
    require_reviewed(form, "1", reviewed)
    needed = REQUIRED[form]
    for name, line in needed.items():
        value = entries.get(name)
        if value is None or (isinstance(value, (str, list, tuple)) and not value) or value == "":
            raise refuse(form, line, f"{name} (line {line}) is missing.", f"Enter {name}.")
    out = {"form": form, "entries": dict(entries), "sources": dict(SOURCES)}
    if form == "Form 8233":
        total = amount(form, "11b", "compensation", entries["compensation"])
        if amount(form, "12c", "exempt amount", entries["exempt_amount"]) > total:
            raise refuse(form, "12c", "The exempt amount exceeds line 11b.", "Correct line 12c.")
    if form == "Form 8833":
        out["penalty_if_not_disclosed"] = 10000 if corporation else 1000
    if form == "Form 8288-A":
        realized = amount(form, "3", "amount realized", entries["amount_realized"])
        if amount(form, "4", "tax withheld", entries["tax_withheld"]) > realized:
            raise refuse(form, "4", "Tax withheld exceeds the amount realized.", "Correct box 4.")
        if entries["section"] not in ("1445", "1446(f)(1)"):
            raise refuse(form, "5", "Box 5 is section 1445 or 1446(f)(1).", "Choose one.")
    return out
