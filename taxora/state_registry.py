"""Nationwide state and DC registry. Every jurisdiction starts unsupported.

No state form is supported until a reviewed, year-specific rule package exists. The
registry never falls back to another state or year. Unknown codes are refused.
"""

class StateRegistryError(ValueError):
    pass

STATE_CODES = (
    "AL","AK","AZ","AR","CA","CO","CT","DE","FL","GA","HI","ID","IL","IN","IA","KS","KY","LA",
    "ME","MD","MA","MI","MN","MS","MO","MT","NE","NV","NH","NJ","NM","NY","NC","ND","OH","OK",
    "OR","PA","RI","SC","SD","TN","TX","UT","VT","VA","WA","WV","WI","WY","DC",
)
PRIORITY = ("TX", "MS", "LA")  # MASTER_PLAN.md: prioritize TX/MS/LA, then nationwide.


def jurisdiction_status(code: str, year: int | None = None) -> dict:
    if code not in STATE_CODES:
        raise StateRegistryError(f"Unknown jurisdiction code {code!r}.")
    if code == "LA" and year == 2025:
        return {
            "code": code, "year": year, "status": "partial",
            "priority": True,
            "package": "taxora/state_la.py",
            "scope": ("2025 IT-540 bounded line arithmetic and reviewed R-10606 credit; "
                      "CIT-620 Schedule H corporate tax and lines 2-12 reviewed settlement"),
            "sources": ("references/state-local/US-LA/2025/IT540i-WEB-2025.pdf",
                        "references/state-local/US-LA/2025/R-10606i-1-26.pdf",
                        "references/state-local/US-LA/2025/Cit620i-2025-revised 4-10-2026 FINAL.pdf",
                        "references/state-local/US-LA/2025/Cit620WEB-BC-2025-revised 4-10-26-F FINAL.pdf"),
            "return_complete": False,
            "reason": ("Partial 2025 Louisiana workpapers only; source schedules, full return "
                       "composition, desktop review, official print, and filing are incomplete."),
        }
    if code == "MS" and year == 2025:
        return {
            "code": code, "year": year, "status": "partial",
            "priority": True,
            "package": "taxora/state_ms.py",
            "scope": ("2025 resident 80-105 lines 10-17 and 20-37 with standard deduction, "
                      "reviewed resident AGI input, limited supported tax/payment composition"),
            "sources": ("references/state-local/US-MS/2025/80105258.pdf",
                        "references/state-local/US-MS/2025/80100251.pdf"),
            "return_complete": False,
            "reason": ("Mississippi nonresident and part-year returns, source income schedules, "
                       "itemized deductions, credits, other taxes, penalties, print and filing remain incomplete."),
        }
    return {
        "code": code, "year": year,
        "status": "unsupported",
        "priority": code in PRIORITY,
        "reason": "No reviewed, year-specific rule package exists for this jurisdiction; no return is produced.",
    }
