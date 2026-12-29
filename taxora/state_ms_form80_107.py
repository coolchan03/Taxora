"""Mississippi 2025 Form 80-107, Income / Withholding Tax Schedule.

Pinned source (references/state-local/US-MS/2025/80107258.pdf, SHA-256 in
data/ms-2025-sources-sha256.json): Form 80-107-25-8-1-000 (Rev. 09/25); 2025
Form 80-100 instructions page 15.

The form has four statement blocks. Each block lists the state wages, tips,
etc. (column B, "State Wages, Tips, Etc."), the Mississippi withholding only,
and income from another state. The form has no total boxes: its total
Mississippi withholding is Form 80-105 line 24 (Form 80-205 line 26) and is
reconciled to the control amount when one is supplied. W-2G income and
withholding are not included on this form (80-100 instructions page 15).
Amounts are whole dollars.

Refused: unreviewed input; more than four statements (a second Form 80-107 is
needed); a W-2G statement; a missing or duplicate statement reference; an
unknown kind; a negative amount; a control total that differs from the sum.
"""
from taxora.entry_state_tables import Box, rows
from taxora.release_scope import require_state_package
from taxora.whole_dollars import ZERO, amount
from .diagnostics import refuse

YEAR = 2025
MAX_STATEMENTS = 4
KINDS = ("W-2", "1099", "1099-R")
FORM_SHA256 = "4e9aea160e43f6d93e7d1451eaaf1c1353a7c90c22189a9d215ab118db57039a"
SOURCES = {
    "form_80_107": "references/state-local/US-MS/2025/80107258.pdf",
    "form_80_107_sha256": FORM_SHA256,
    "instructions": "references/state-local/US-MS/2025/80100251.pdf",
    "instructions_sha256": "f0d2eb70d26f0934dba9d7dbceb21ee519d038061210f703c084cfcc85f85824",
}

ENTRY_TABLES = {
    "statements": rows(Box("statement_id", "Statement or payer reference", "text", True),
                       Box("kind", "Type: W-2, 1099 or 1099-R", "text", True),
                       Box("wages", "State wages, tips, etc.", "text"),
                       Box("ms_withholding", "Mississippi withholding only", "text"),
                       Box("other_state_income", "Income from another state", "text"), limit=4),
}
ENTRY_CAPTIONS = {
    "statements": "Form 80-107 statements (up to four blocks)",
    "control": "Total Mississippi withholding control (entered on Form 80-105 line 24)",
}


def _whole(label, value):
    return amount("Form 80-107", label, str(value if value not in (None, "") else "0"))


def compute_80_107(*, statements=None, control=None, reviewed=False):
    """Compute the Form 80-107 statement amounts and the withholding total."""
    require_state_package("MS")
    if reviewed is not True:
        raise refuse("80-107", "Statements", "Mississippi Form 80-107 input must be reviewed.",
                     "Tick the reviewed box after checking each statement against its W-2 or 1099.")
    if statements is None:
        statements = []
    if not isinstance(statements, list):
        raise refuse("80-107", "Statements", "Expected a list of statement rows.",
                     "Enter one row per W-2 or 1099 statement.")
    if len(statements) > MAX_STATEMENTS:
        raise refuse("80-107", "Statements",
                     f"Form 80-107 has four statement blocks; {len(statements)} rows were given.",
                     "Print the first four statements on Form 80-107 and attach a second Form 80-107 for the rest.")
    required = {"statement_id", "kind"}
    allowed = required | {"wages", "ms_withholding", "other_state_income"}
    detail, seen = [], set()
    for index, row in enumerate(statements, start=1):
        if type(row) is not dict or not required <= set(row) <= allowed:
            raise refuse("80-107", "Statement", f"Statement row {index} is incomplete.",
                         "Use statement_id and kind, with optional wages, ms_withholding and other_state_income.")
        reference = row["statement_id"]
        if not isinstance(reference, (str, int)) or str(reference).strip() == "":
            raise refuse("80-107", "Statement", f"Statement row {index} has no reference.",
                         "Enter a unique payer or statement reference.")
        reference = str(reference).strip()
        if reference in seen:
            raise refuse("80-107", "Statement", f"Statement reference {reference!r} is repeated.",
                         "Give each statement its own reference.")
        seen.add(reference)
        kind = row["kind"]
        if kind == "W-2G":
            raise refuse("80-107", "Statement", "Do not include W-2G income or withholding on Form 80-107.",
                         "Leave W-2G gambling winnings off this schedule (80-100 instructions page 15).")
        if kind not in KINDS:
            raise refuse("80-107", "Statement", f"Unknown statement kind {kind!r}.",
                         "Use W-2, 1099 or 1099-R.")
        detail.append({
            "statement_id": reference, "kind": kind,
            "wages": _whole(f"{reference} state wages", row.get("wages", "0")),
            "ms_withholding": _whole(f"{reference} Mississippi withholding", row.get("ms_withholding", "0")),
            "other_state_income": _whole(f"{reference} income from another state", row.get("other_state_income", "0")),
        })
    total_wages = sum((r["wages"] for r in detail), ZERO)
    total_ms = sum((r["ms_withholding"] for r in detail), ZERO)
    total_other = sum((r["other_state_income"] for r in detail), ZERO)
    control = None if control in (None, "") else control
    if control is not None and _whole("control", control) != total_ms:
        raise refuse("80-107", "Withholding", "Statement total differs from the control amount.",
                     "Reconcile the Mississippi withholding total with the return.")
    out = {
        "form": "80-107", "tax_year": YEAR, "statement_count": len(detail),
        "total_wages": total_wages, "total_ms_withholding": total_ms,
        "total_other_state_income": total_other,
        "statements": [{**r, "wages": f"{r['wages']:.2f}",
                        "ms_withholding": f"{r['ms_withholding']:.2f}",
                        "other_state_income": f"{r['other_state_income']:.2f}"} for r in detail],
        "verification_status": "verified", "sources": dict(SOURCES), "can_finalize": False,
        "can_file": False, "can_efile": False,
    }
    for index, row in enumerate(detail, start=1):
        out[f"s{index}_wages"] = row["wages"]
        out[f"s{index}_ms"] = row["ms_withholding"]
        out[f"s{index}_other"] = row["other_state_income"]
    return out
