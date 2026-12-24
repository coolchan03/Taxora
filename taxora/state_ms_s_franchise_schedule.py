"""Mississippi 2025 Form 84-110 S-Corporation Franchise Tax Schedule, lines 1-18.

Sources (pinned): Form 84-110-25 (Rev. 10/25) `84110258.pdf` and Form 83-110-25 `83110258.pdf`, SHA-256 values in
data/ms-2025-sources-sha256.json (84-110) and taxora/state_ms_franchise_capital.py (83-110), and the 2025 PTE instructions.
The 84-110 printed lines 1-18 carry the same captions and arithmetic as Form 83-110 (capital base, property/gross-receipts ratio, Mississippi
assessed-value floor, short-year proration, capital exemption, round up to the next $1,000); a caption-by-caption comparison of the two PDFs showed
only layout differences. This module therefore reuses `compute_83_110` and relabels the result. Line 18 is entered on Form 84-105 line 1
(`taxora.state_ms_pte_return.compute_84_105`, taxable_capital).
Refused: everything `compute_83_110` refuses (negative amounts, missing multistate factors, bad county codes, bad month counts).
Entered, not computed: capital classifications, holding-company exclusion, exempt capital, property and receipts, assessed values by county.
"""
from taxora.state_ms_franchise_capital import compute_83_110
from taxora.release_scope import require_state_package


def compute_84_110(**kwargs):
    require_state_package("MS")
    result = dict(compute_83_110(**kwargs))
    result["form"] = "Mississippi Form 84-110"
    result["form_84_105_line_1"] = result["lines"]["18"]
    return result
