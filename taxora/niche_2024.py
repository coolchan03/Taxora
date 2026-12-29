"""2024 federal niche/other-return coverage and refusal layer.

This module reads the pinned 2024 IRS source manifest (``data/irs-2024-pdf-sha256.json``)
and reports, for each return family, which official 2024 form/instruction PDFs are
pinned and whether a 2024 calculation engine exists. The family that has a 2024
engine is gift tax: Form 709 and Form 709-NA through ``form709_return`` and
``form709na`` with ``tax_year=2024``. Other niche engines remain 2025-only. The 2024
core business engines (Forms 1120, 1120-S and 1120-H) are separate and are not
counted here as niche engines.

Statuses:
- ``blocked_source``: no official 2024 form PDF is pinned for the family.
- ``source_partial_no_engine``: some official 2024 PDFs are pinned, but a required
  form or instruction is missing and no 2024 engine exists.
- ``source_pinned_no_engine``: the listed official 2024 forms and instructions are
  pinned, but no 2024 calculation engine exists.
- ``source_pinned_engine_built``: the listed official 2024 forms and instructions are
  pinned and a reviewed 2024 calculation engine exists for the family.

Every family is not filing-ready and never reuses the 2025 amounts for 2024.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from taxora.diagnostics import refuse

YEAR = 2024
_MANIFEST = Path(__file__).resolve().parent.parent / "data" / "irs-2024-pdf-sha256.json"

UNBLOCK = (
    "Download the official 2024 form and instruction PDFs for this family.",
    "Verify the documents and add their SHA-256 hashes to a pinned 2024 source manifest.",
    "Implement the 2024 return rules from those official sources; do not reuse 2025 amounts.",
    "Add hand-checked 2024 tests and screens, then remove the blocked status.",
)

# Each family lists the form keys whose f<key>--2024.pdf file is expected and the
# instruction keys whose i<key>--2024.pdf file is expected. The 2025-only engine
# modules are named for traceability; none accepts tax_year=2024 today.
FAMILIES = (
    {
        "key": "1040nr",
        "title": "Form 1040-NR and schedules (nonresident individual)",
        "forms": ("1040nr", "1040nra", "1040nrn", "1040nro", "1040nrp"),
        "instructions": ("1040nr",),
        "engine_modules": ("form1040nr_chain.py", "form1040nr_return.py"),
        "notes": "Pinned 2024 form faces and i1040nr--2024.pdf; the 1040-NR engines use 2025 rules.",
    },
    {
        "key": "1041",
        "title": "Form 1041 and schedules (estate and trust)",
        "forms": ("1041", "1041sd", "1041si", "1041sj", "1041sk1", "1041qft", "1041t", "1041es", "1041v"),
        "instructions": ("1041", "1041sd", "1041si", "1041sk1", "1041qft"),
        "engine_modules": ("form1041_return.py", "form1041_chain.py", "form1041_schedule_d.py"),
        "notes": "Pinned 2024 forms and main instructions; Form 1041 return assembly is 2025-only (Form 172 and i1041 2025).",
    },
    {
        "key": "990",
        "title": "Form 990 family (exempt organizations)",
        "forms": ("990", "990ez", "990pf", "990t", "990sa", "990sc", "990sh", "990sm", "990sn", "990sr", "990tsa"),
        "instructions": ("990", "990ez", "990pf", "990t", "990sa", "990sc", "990sh"),
        "engine_modules": ("form990.py", "form990ez_return.py", "form990pf_core.py", "form990t.py"),
        "notes": ("2024 form faces and main instructions are pinned; Schedules M/N/R and 990-T Schedule A have no separate "
                  "2024 instruction file in this manifest. Some schedules use the continuous-use Rev. December 2024 "
                  "revision for the 2025 return, not a 2024 return engine."),
    },
    {
        "key": "706",
        "title": "Form 706 and related estate/gift transfer returns",
        "forms": ("706",),
        "instructions": ("706",),
        "engine_modules": ("form706_return.py", "form706_tax.py"),
        "notes": "Only i706--2024.pdf is pinned; no f706--2024.pdf form face is pinned. Form 706 assembly is 2025-only.",
    },
    {
        "key": "709",
        "title": "Form 709 and 709-NA (gift tax)",
        "forms": ("709", "709na"),
        "instructions": ("709", "709na"),
        "engine_modules": ("form709_return.py", "form709_tax.py", "form709na.py"),
        "engine_tax_years": (2024, 2025),
        "notes": ("Pinned 2024 forms and instructions and a 2024 engine: Form 709 and 709-NA accept "
                  "tax_year=2024 using i709--2024 / i709na--2024 (annual exclusion $18,000, noncitizen "
                  "spouse $185,000, basic exclusion and GST exemption $13,610,000, basic credit $5,389,800). "
                  "Review copy only. The same limits as 2025 stay refused: noncitizen spouse marital/QDOT "
                  "rules, split gifts with GST, Schedule D ETIP and automatic allocation, Schedule B "
                  "recalculation and DSUE application order, and 709-NA Schedules B-D item detail."),
    },
    {
        "key": "8804_8805",
        "title": "Forms 8804 and 8805 (partnership withholding)",
        "forms": ("8804", "8804sa", "8805"),
        "instructions": ("8804", "8804sa", "8805"),
        "engine_modules": ("form8804.py", "form8805_print.py"),
        "notes": "Only f8804sa--2024.pdf is pinned; the Form 8804/8805 faces and instructions are not pinned for 2024.",
    },
    {
        "key": "5471_8865",
        "title": "Forms 5471 and 8865 (international information returns)",
        "forms": ("5471", "8865", "8865sk1", "8865sk2", "8865sk3"),
        "instructions": ("5471", "8865", "8865k23"),
        "engine_modules": ("form5471.py", "form8865.py"),
        "notes": "Pinned 2024 forms and instructions; no 2024 Form 5471/8865 engine exists.",
    },
    {
        "key": "1118",
        "title": "Form 1118 (foreign tax credit, corporations)",
        "forms": ("1118",),
        "instructions": ("1118",),
        "engine_modules": ("form1118.py",),
        "notes": "No 2024 Form 1118 form or instruction PDF is pinned; the 2025 engine is not reused.",
    },
    {
        "key": "1120_variants",
        "title": "Special Form 1120 variants (not the core 1120/1120-S/1120-H)",
        "forms": ("1120c", "1120f", "1120fh", "1120fi", "1120fm1", "1120fm3", "1120fp", "1120fq",
                  "1120icd", "1120l", "1120pc", "1120pol", "1120rei", "1120ric", "1120sn"),
        "instructions": ("1120c", "1120f", "1120fh", "1120fi", "1120fm3", "1120fp", "1120icd",
                         "1120l", "1120pc", "1120pol", "1120rei", "1120ric", "1120sn"),
        "engine_modules": ("form1120c.py", "form1120f.py", "form1120l.py", "form1120pc.py",
                           "form1120rei.py", "form1120ric.py", "form1120fsc.py", "form1120icd.py"),
        "notes": ("Pinned 2024 forms for these variants; i1120sn--2024.pdf (and some Schedule M-3 instructions) are not "
                  "pinned. Core 2024 Forms 1120, 1120-S and 1120-H are separate core business paths, not niche engines."),
    },
    {
        "key": "other_international",
        "title": "Other international/niche forms (1042, 8621, 8840, 8843, 8854, 8282, 8288, 8868, 8082, 8978)",
        "forms": ("1042", "8621", "8840", "8843", "8854", "8282", "8288", "8868", "8082", "8978"),
        "instructions": ("1042", "8621", "8840", "8843", "8854", "8282", "8288", "8868", "8082", "8978"),
        "engine_modules": (),
        "notes": "No 2024 form or instruction PDF for these forms is pinned in the 2024 manifest.",
    },
)
_BY_KEY = {family["key"]: family for family in FAMILIES}
_FORM_TO_FAMILY = {form: family["key"] for family in FAMILIES for form in family["forms"]}


@lru_cache(maxsize=1)
def _pinned_files() -> frozenset[str]:
    data = json.loads(_MANIFEST.read_text(encoding="utf-8"))
    return frozenset(entry["file"] for entry in data.get("files", ()))


def family_status(key: str) -> dict:
    """Return one honest 2024 status row for a return family. Unknown keys are refused."""
    if key not in _BY_KEY:
        raise refuse("2024 niche returns", "Family",
                     f"Unknown 2024 niche return family {key!r}.",
                     "Choose a family listed in taxora.niche_2024.FAMILIES.")
    family = _BY_KEY[key]
    pinned = _pinned_files()
    form_files = {form: f"f{form}--{YEAR}.pdf" for form in family["forms"]}
    instruction_files = {inst: f"i{inst}--{YEAR}.pdf" for inst in family["instructions"]}
    pinned_forms = [form for form, file in form_files.items() if file in pinned]
    missing_forms = [form for form, file in form_files.items() if file not in pinned]
    pinned_instructions = [inst for inst, file in instruction_files.items() if file in pinned]
    missing_instructions = [inst for inst, file in instruction_files.items() if file not in pinned]

    built_years = list(family.get("engine_tax_years", ()))
    engine_built = YEAR in built_years and bool(pinned_forms) and not missing_forms and not missing_instructions
    if engine_built:
        status = "source_pinned_engine_built"
        reason = (f"Official 2024 forms and instructions are pinned for {family['title']}, and a "
                  "2024 calculation engine is built (tax_year=2024); review copy only and not filing-ready.")
    elif not pinned_forms:
        status = "blocked_source"
        reason = (f"No official 2024 form PDF is pinned for {family['title']}"
                  + (f" (pinned instruction only: {', '.join(pinned_instructions)})" if pinned_instructions else "")
                  + "; the 2025 niche engine is not reused for 2024.")
    elif missing_forms or missing_instructions:
        status = "source_partial_no_engine"
        gaps = []
        if missing_forms:
            gaps.append("form(s) " + ", ".join(missing_forms))
        if missing_instructions:
            gaps.append("instruction(s) " + ", ".join(missing_instructions))
        reason = (f"Some official 2024 sources are pinned for {family['title']}, but "
                  + "; ".join(gaps) + " are not pinned and no 2024 engine exists.")
    else:
        status = "source_pinned_no_engine"
        reason = (f"Official 2024 forms and instructions are pinned for {family['title']}, "
                  "but no 2024 calculation engine exists; the 2025 engine is not reused for 2024.")

    return {
        "year": YEAR,
        "family": key,
        "title": family["title"],
        "status": status,
        "source_year": YEAR if pinned_forms else None,
        "rules_tax_year": YEAR if engine_built else None,
        "source_pinned": bool(pinned_forms),
        "engine_built": engine_built,
        "engine_tax_years": built_years if engine_built else [],
        "engine_modules": list(family["engine_modules"]),
        "forms": list(family["forms"]),
        "pinned_forms": pinned_forms,
        "missing_forms": missing_forms,
        "pinned_instructions": pinned_instructions,
        "missing_instructions": missing_instructions,
        "filing_ready": False,
        "can_file": False,
        "can_efile": False,
        "reason": reason,
        "notes": family["notes"],
        "unblock": list(UNBLOCK),
    }


def status_rows() -> list[dict]:
    """One 2024 status row per niche return family, in FAMILIES order."""
    return [family_status(family["key"]) for family in FAMILIES]


def family_for_form(form: str) -> str | None:
    """Return the 2024 niche family key for a form key, or None when it is not listed."""
    return _FORM_TO_FAMILY.get(str(form))


def form_status(form: str) -> dict | None:
    """Return the family status row for a form key, or None when it is not a listed niche form."""
    key = family_for_form(form)
    return None if key is None else family_status(key)


def require_family_2024(key: str) -> dict:
    """Refuse an unbuilt 2024 niche family with the blocker and unblock steps; return a built row."""
    info = family_status(key)
    if info["engine_built"]:
        return info
    steps = "; ".join(f"{index}) {step.rstrip('.')}" for index, step in enumerate(info["unblock"], 1))
    raise refuse("2024 niche returns", "Family",
                 f"{info['title']} tax year 2024 is {info['status']} ({info['reason']})",
                 f"Unblock: {steps}.")


def summary() -> dict:
    """Counts by status plus the global no-filing-ready flag."""
    rows = status_rows()
    counts = {}
    for row in rows:
        counts[row["status"]] = counts.get(row["status"], 0) + 1
    built = [row for row in rows if row["engine_built"]]
    return {"year": YEAR, "families": len(rows), "counts": counts,
            "engine_built_families": len(built),
            "engine_built_forms": [form for row in built for form in row["forms"]],
            "filing_ready": False, "can_file": False, "can_efile": False}
