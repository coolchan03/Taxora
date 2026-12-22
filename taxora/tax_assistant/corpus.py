"""Build the passage corpus from pinned official sources.

A file is indexed only when all of these hold:
  * its manifest entry has an official origin (a .gov host, or an IRS manifest
    with no per-file URL), and it is not marked usable_for_2025 == False;
  * a file with the pinned basename exists under the references directory;
  * the file's SHA-256 equals the pin in the manifest.
Everything else is recorded in ``Corpus.report`` with the reason and is not indexed.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlsplit

OFFICIAL_HOSTS = frozenset({"floridarevenue.com"})
CHUNK_WORDS = 150


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    source_id: str
    page: int
    text: str
    sha256: str


@dataclass(frozen=True)
class SourceRecord:
    source_id: str
    manifest: str
    file: str
    status: str  # indexed | missing | hash_mismatch | secondary | not_official | not_for_year | unreadable
    reason: str


@dataclass
class Corpus:
    chunks: list[Chunk] = field(default_factory=list)
    report: list[SourceRecord] = field(default_factory=list)

    def count(self, status: str) -> int:
        return sum(1 for r in self.report if r.status == status)


def is_official_origin(url: str | None, manifest_name: str, archive: str | None) -> tuple[bool, str]:
    """Return (official, reason) for one manifest entry."""
    if url:
        host = (urlsplit(url).hostname or "").lower()
        if host in OFFICIAL_HOSTS or host.endswith(".gov"):
            return True, f"official host {host}"
        return False, f"secondary source host {host or '(none)'}; not indexed"
    if manifest_name.startswith("irs-") or (archive or "").startswith("federal/irs"):
        return True, "IRS manifest without per-file URL"
    return False, "no URL and not an IRS manifest; origin not established"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def extract_pages(path: Path) -> list[str]:
    """Return the text of each page (index 0 = page 1)."""
    if path.suffix.lower() == ".pdf":
        from pypdf import PdfReader  # pinned dependency; imported lazily

        reader = PdfReader(str(path))
        return [(page.extract_text() or "") for page in reader.pages]
    return path.read_text(encoding="utf-8", errors="replace").split("\f")


def chunk_pages(source_id: str, sha256: str, pages: list[str]) -> list[Chunk]:
    chunks: list[Chunk] = []
    for page_no, text in enumerate(pages, start=1):
        words = text.split()
        for n, start in enumerate(range(0, len(words), CHUNK_WORDS), start=1):
            body = " ".join(words[start : start + CHUNK_WORDS])
            chunks.append(
                Chunk(
                    chunk_id=f"{source_id}#p{page_no}c{n}",
                    source_id=source_id,
                    page=page_no,
                    text=body,
                    sha256=sha256,
                )
            )
    return chunks


def load_manifest_entries(data_dir: Path) -> list[tuple[str, str | None, dict]]:
    entries = []
    for manifest_path in sorted(data_dir.glob("*sha256*.json")):
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        archive = manifest.get("archive") if isinstance(manifest, dict) else None
        for entry in manifest.get("files", []) if isinstance(manifest, dict) else []:
            entries.append((manifest_path.name, archive, entry))
    return entries


def _index_files(references_dir: Path) -> dict[str, list[Path]]:
    found: dict[str, list[Path]] = {}
    if not references_dir.is_dir():
        return found
    for path in references_dir.rglob("*"):
        if path.is_file():
            found.setdefault(path.name, []).append(path)
    return found


def build_corpus(references_dir: Path, data_dir: Path) -> Corpus:
    corpus = Corpus()
    files = _index_files(references_dir)
    for manifest_name, archive, entry in load_manifest_entries(data_dir):
        name = str(entry.get("file", ""))
        source_id = f"{Path(manifest_name).stem}/{name}"
        pinned = str(entry.get("sha256", "")).lower()

        def record(status: str, reason: str) -> None:
            corpus.report.append(SourceRecord(source_id, manifest_name, name, status, reason))

        official, reason = is_official_origin(entry.get("url"), manifest_name, archive)
        if not official:
            status = "secondary" if entry.get("url") else "not_official"
            record(status, reason)
            continue
        if entry.get("usable_for_2025") is False:
            record("not_for_year", "marked usable_for_2025 false")
            continue
        candidates = files.get(name, [])
        if not candidates:
            record("missing", f"{name} not found under {references_dir}")
            continue
        match = next((p for p in candidates if sha256_file(p) == pinned), None)
        if match is None:
            record("hash_mismatch", f"{name} present but no copy matches the pinned SHA-256")
            continue
        try:
            pages = extract_pages(match)
        except Exception as exc:  # noqa: BLE001 - any parser failure means not indexed
            record("unreadable", f"text extraction failed: {type(exc).__name__}")
            continue
        chunks = chunk_pages(source_id, pinned, pages)
        corpus.chunks.extend(chunks)
        record("indexed", f"{len(pages)} pages, {len(chunks)} passages ({reason})")
    return corpus


_WHITESPACE = re.compile(r"\s+")


def normalize(text: str) -> str:
    return _WHITESPACE.sub(" ", text).strip()
