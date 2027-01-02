"""Provisional 2026 placeholders that reuse 2025 rules, forms or instructions.

The owner directed on 2026-12-25 to use the 2025 version for missing final 2026 sources and to
mark every such use for later change. These results are UNVERIFIED for 2026: they must not be
called filing-ready, must not receive a 2026 SHA-256 pin, and must be replaced when the IRS posts
the final 2026 form or instructions. The 2026 form faces and inflation figures that are already
final stay in their own modules; this module covers only the missing final sources.
"""
from __future__ import annotations

from taxora.diagnostics import refuse

PROVISIONAL_LABEL = "PROVISIONAL 2026 - USES 2025 SOURCES; CHANGE WHEN FINAL 2026 SOURCES POST"

CHANGE_LATER = {
    "i1040gi": "2026 Form 1040 instructions (i1040gi) are not final; 2025 instructions are used as a placeholder.",
    "f1040sa": "2026 Schedule A (f1040sa) and i1040sca are not final; 2026 SALT limits apply to the 2025 Schedule A layout, used as a placeholder. Review charity and overall itemized limits separately.",
    "f8995a": "2026 Form 8995-A and i8995a are not final; 2026 thresholds apply to 2025 mechanics (placeholder). The minimum uses reviewed material participation. Verify the provisional line layout.",
    "f1120": "2026 Form 1120 and i1120 are not final; the 2025 Form 1120 chain is used as a placeholder.",
    "f4562": "2026 Form 4562 and i4562 are not final; 2026 section 179 limits apply to the 2025 form layout (placeholder).",
    "f4797": "2026 Form 4797 and i4797 are not final; 2025 Form 4797 rules are used as a placeholder.",
    "f8949": "2026 Form 8949 and i8949 are not final; 2025 Form 8949 rules are used as a placeholder.",
    "f3468": "2026 Form 3468 instructions (i3468) are not final; the 2026 form face is used with 2025 Form 3468 rules as a placeholder. CHANGE WHEN FINAL 2026 SOURCES POST.",
    "f3800": "The final 2026 Form 3800 instructions (i3800, Dec 16, 2026) are posted but not pinned or compared line by line; the 2026 form face is used with 2025 Form 3800 rules as a placeholder.",
    "f8962": "2026 Form 8962 instructions (i8962) are not final; the 2026 form face is used with the 2025 applicable figure table and federal poverty lines as placeholders (lines 28-29 are reserved on the 2026 face). CHANGE WHEN FINAL 2026 SOURCES POST.",
}


def warning(*keys: str) -> str:
    """Plain warning naming each provisional source and the change-later instruction."""
    if not keys:
        return PROVISIONAL_LABEL
    unknown = sorted(set(keys) - set(CHANGE_LATER))
    if unknown:
        raise refuse("Provisional 2026", "Source key", f"Unknown provisional 2026 source key(s): {unknown}.",
                     "Use a source key listed in provisional_2026.CHANGE_LATER.")
    return PROVISIONAL_LABEL + " " + " ".join(CHANGE_LATER[key] for key in keys) + " Result is not filing-ready."


def mark(result: dict, *keys: str) -> dict:
    """Return a copy of a result marked as provisional 2026 and never filing-ready."""
    if not isinstance(result, dict):
        raise refuse("Provisional 2026", "Result", "A provisional result must be a mapping.",
                     "Pass the result as a dictionary.")
    out = dict(result)
    sources = list(keys)
    out["unverified"] = warning(*sources)
    out["provisional_2026"] = True
    out["provisional_sources"] = sources
    out["rules_tax_year"] = 2025
    out["change_later"] = [CHANGE_LATER[key] for key in sources]
    out["can_file"] = False
    out["can_efile"] = False
    return out
