"""Schedule B-1 (Form 1120-S), Information on Certain Shareholders of an S Corporation (Rev. December 2020).

Source: f1120ssb.pdf from irs.gov/pub/irs-pdf (Rev. 12-2020, the revision in use for 2025; downloaded
2026-12-24, sha256 a180dd5b655241e2459d04d2931e3a9cb6d11334cddf5d2107834f6bf9f98a99), form and instructions:
- "Schedule B-1 (Form 1120-S) must be filed by all S corporations that answer 'Yes' to Form 1120-S, Schedule B,
  question 3", listing any shareholder that was a disregarded entity, a trust, an estate, or a nominee or
  similar person at any time during the tax year.
- Column (a) the shareholder (owner) of record; (b) its SSN or EIN (if any); (c) the type of shareholder of
  record; (d) the name and SSN or EIN (if any) of the individual or entity responsible for reporting the
  shareholder's Schedule K-1 items: the owner of a disregarded entity; the grantor of a grantor trust ("the
  grantor must be an individual. Enter the name and SSN"); the one individual beneficiary of a QSST ("Enter
  the name and SSN"); for an ESBT or an estate, "the information you entered under columns (a) and (b)".

The rows come from the return's shareholders and their Schedule K-1 items F2 and F3
(`taxora/form1120s_k1_parts.py`), so column (d) is item F2.
"""
import re

from taxora.individual_payroll import guided

SOURCE = "Schedule B-1 (Form 1120-S) (Rev. 12-2020) and its instructions"
TYPES = {"disregarded_entity": "Disregarded entity", "grantor_trust": "Grantor trust",
         "section_678_trust": "Section 678 trust", "qsst": "Qualified subchapter S trust (QSST)",
         "voting_trust": "Voting trust", "testamentary_trust": "Testamentary trust", "nominee": "Nominee",
         "esbt": "Electing small business trust (ESBT)", "estate": "Estate"}
EIN = re.compile(r"\d{2}-\d{7}\Z")


def build(owners, holders, k1_parts):
    """Return the Schedule B-1 rows, one for each shareholder whose item F3 isn't an individual."""
    rows = []
    for pid in owners:
        kind = k1_parts[pid]["F3"]
        if kind == "individual":
            continue
        if kind not in TYPES:
            raise guided("Schedule B-1 (Form 1120-S)", "(c)", f"Shareholder {pid}'s type {kind} isn't listed.",
                         "Use a listed shareholder kind.")
        f2 = k1_parts[pid]["F2"]
        if kind in ("grantor_trust", "qsst") and EIN.fullmatch(f2["tin"].strip()):
            raise guided("Schedule B-1 (Form 1120-S)", "(d)",
                f"Shareholder {pid} is a {TYPES[kind]}, so column (d) is an individual with an SSN, not an EIN.",
                "Enter the grantor's or the QSST beneficiary's own name and SSN as the beneficial owner.")
        rows.append({"shareholder": pid, "a": holders[pid]["name"], "b": holders[pid].get("tin"),
                     "c": TYPES[kind], "d": {"name": f2["name"], "tin": f2["tin"]}})
    return rows
