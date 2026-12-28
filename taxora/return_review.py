"""Reviewer checklist and headless review screen model for filing readiness.

The screen model follows design-system/taxora/MASTER.md and
design-system/taxora/pages/preparation.md: one dense labeled table, keyboard
navigation, visible severity words (not color alone), and diagnostic fixes
next to the affected form and line. No Tk dependency is required.
"""
from __future__ import annotations
from .diagnostics import refuse

SEVERITY_LABELS = {"blocker": "BLOCKER", "warning": "WARNING", "info": "INFO"}
COLUMNS = ("Severity", "Form", "Line", "Issue", "Fix")


def checklist_text(report):
    """Return a concise text reviewer checklist for one readiness report."""
    if not isinstance(report, dict) or report.get("schema") != "taxora/filing-readiness/1":
        raise refuse('Return Review', 'n/a', "A Taxora filing-readiness report is required.", "A Taxora filing-readiness report is required.")
    lines = [
        f"Review checklist: {report['form']} tax year {report['tax_year']} "
        f"(client {report['client_id']}, return {report['return_id']})",
        f"Status: {report['status'].upper()} - {report['summary']}",
    ]
    for item in report["checklist"]:
        mark = "[x]" if item["ok"] else "[ ]"
        lines.append(f"{mark} {item['label']} ({item['detail']})")
    for severity, key in (("blocker", "blockers"), ("warning", "warnings"), ("info", "info")):
        items = report.get(key, [])
        if items:
            lines.append(f"{SEVERITY_LABELS[severity]} items: {len(items)}")
            for item in items:
                lines.append(
                    f"- [{SEVERITY_LABELS[item['severity']]}] {item['form']} line {item['line']}: "
                    f"{item['message']} Fix: {item['fix']}")
    return "\n".join(lines)


def _rows(report):
    rows = []
    for item in report.get("diagnostics", []):
        rows.append({
            "severity": item["severity"],
            "severity_label": SEVERITY_LABELS.get(item["severity"], item["severity"].upper()),
            "form": item["form"],
            "line": item["line"],
            "issue": item["message"],
            "fix": item["fix"],
            "target": item.get("target"),
            "text": item["text"],
        })
    return rows


def review_workspace_model(report, *, selected=0):
    """Return a UI-agnostic review workspace model for a readiness report.

    ``selected`` is the index of the focused diagnostic row, or None when no
    row exists. The rows are sorted blockers first, then warnings, then info,
    matching the gate report order. Keyboard shortcuts and explicit labels are
    included so a Tk view can implement them without guessing.
    """
    if not isinstance(report, dict) or report.get("schema") != "taxora/filing-readiness/1":
        raise refuse('Return Review', 'n/a', "A Taxora filing-readiness report is required.", "A Taxora filing-readiness report is required.")
    rows = _rows(report)
    if selected is not None and type(selected) is not int:
        raise refuse('Return Review', 'n/a', "selected must be a valid diagnostic row index or None.", "selected must be a valid diagnostic row index or None.")
    if not rows:
        selected_index = None
    elif selected is None or not 0 <= selected < len(rows):
        raise refuse('Return Review', 'n/a', "selected must be a valid diagnostic row index or None.", "selected must be a valid diagnostic row index or None.")
    else:
        selected_index = selected
    first_blocker = next((i for i, row in enumerate(rows) if row["severity"] == "blocker"), None)
    return {
        "screen": "review_filing_gate",
        "title": "Review and filing gate",
        "status": report["status"],
        "status_label": "READY" if report["fileable"] else "BLOCKED",
        "summary": report["summary"],
        "fileable": report["fileable"],
        "can_efile": False,
        "columns": COLUMNS,
        "rows": rows,
        "row_count": len(rows),
        "selected": selected_index,
        "initial_focus": first_blocker if first_blocker is not None else 0 if rows else None,
        "checklist": report["checklist"],
        "labels": {
            "summary": "Filing readiness summary",
            "diagnostics": "Review diagnostics",
            "checklist": "Reviewer checklist",
            "jump": "Open the input screen that fixes this issue",
            "refresh": "Run the readiness check again",
        },
        "keyboard": {
            "next": "Down",
            "previous": "Up",
            "jump": "Return",
            "refresh": "F5",
            "toggle_theme": "F2",
        },
        "empty_state": (None if rows else
                        "No diagnostics. Review the checklist, then record the reviewer sign-off."),
        "report_digest": report.get("report_digest"),
    }
