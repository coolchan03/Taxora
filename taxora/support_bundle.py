"""Redacted support diagnostics for Taxora.

The bundle holds version, operating system, Python version, the schema state of one
optional .taxora store (table names and schema version only), and recent log lines.
It never reads client return data, never opens a network connection, and redacts
common personal and secret patterns before returning text.
"""
from __future__ import annotations

import platform
import re
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote
from .diagnostics import refuse

SCHEMA = "taxora/support-bundle/1"
MAX_LOG_LINES = 200
MAX_LINE_LENGTH = 500

_PATTERNS = (
    (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "[REDACTED-SSN]"),
    (re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "[REDACTED-EMAIL]"),
    (re.compile(r"(?i)\b(bearer)\s+[A-Za-z0-9._~+/-]+=*"), r"\1 [REDACTED]"),
    (re.compile(r"(?i)\b(password|passwd|secret|token|api[_-]?key|authorization)\s*[:=]\s*[^\s,;]+"),
     r"\1=[REDACTED]"),
    (re.compile(r"\b[a-fA-F0-9]{32,}\b"), "[REDACTED-HEX]"),
    (re.compile(r"(?i)([A-Z]:\\Users\\)[^\\\s]+"), r"\1[USER]"),
    (re.compile(r"/(?:home|Users)/[^/\s]+"), "/[USER]"),
)


def redact(text) -> str:
    """Remove common PII and secret patterns from one text value."""
    if not isinstance(text, str):
        text = str(text)
    for pattern, replacement in _PATTERNS:
        text = pattern.sub(replacement, text)
    return text


def _store_status(store_path):
    """Return only schema metadata for one .taxora file; never select data rows."""
    if store_path is None:
        return {"provided": False, "status": "not_provided"}
    path = Path(store_path)
    if not path.is_file():
        return {"provided": True, "status": "missing", "file": path.name}
    uri = "file:" + quote(str(path.resolve()), safe="/:") + "?mode=ro"
    db = None
    try:
        db = sqlite3.connect(uri, uri=True)
        db.execute("PRAGMA query_only=ON")
        version = db.execute("PRAGMA user_version").fetchone()[0]
        tables = [row[0] for row in db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
        ).fetchall()]
        return {"provided": True, "status": "ok", "file": path.name,
                "schema_version": int(version), "tables": tables}
    except sqlite3.Error:
        return {"provided": True, "status": "unreadable", "file": path.name}
    finally:
        if db is not None:
            db.close()


def build_support_bundle(*, logs=(), store_path=None, version=None,
                         platform_name=None, python_version=None) -> dict:
    """Build a JSON-safe, redacted support bundle."""
    if version is None:
        from taxora.__version__ import __version__ as version
    if platform_name is None:
        platform_name = platform.platform()
    if python_version is None:
        python_version = sys.version.split()[0]
    if logs is None:
        logs = ()
    if isinstance(logs, str):
        logs = logs.splitlines()
    lines = []
    for line in list(logs)[-MAX_LOG_LINES:]:
        text = redact(line)[:MAX_LINE_LENGTH]
        lines.append(text)
    return {
        "schema": SCHEMA,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "version": str(version),
        "os": redact(str(platform_name)),
        "python": redact(str(python_version)),
        "store": _store_status(store_path),
        "recent_logs": lines,
    }


def render_text(bundle: dict) -> str:
    """Render a bundle as plain text suitable for pasting into a support report."""
    if not isinstance(bundle, dict) or bundle.get("schema") != SCHEMA:
        raise refuse('Support Bundle', 'n/a', "Not a Taxora support bundle.", "Not a Taxora support bundle.")
    lines = [
        "Taxora support bundle",
        f"Generated: {bundle.get('generated_at', '')}",
        f"Version: {bundle.get('version', '')}",
        f"OS: {bundle.get('os', '')}",
        f"Python: {bundle.get('python', '')}",
    ]
    store = bundle.get("store") or {}
    lines.append(f"Store: {store.get('status', 'unknown')}")
    if store.get("schema_version") is not None:
        lines.append(f"Store schema version: {store.get('schema_version')}")
    if store.get("tables"):
        lines.append("Store tables: " + ", ".join(store["tables"]))
    lines.append("Recent logs:")
    recent = bundle.get("recent_logs") or []
    lines.extend("  " + line for line in recent) if recent else lines.append("  (none)")
    return "\n".join(lines) + "\n"


def write_support_bundle(path, bundle: dict) -> Path:
    """Write the rendered bundle to a text file and return its path."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(render_text(bundle), encoding="utf-8")
    return target
