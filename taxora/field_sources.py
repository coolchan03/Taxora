"""Plain-language source labels for entry screens.

People know a number by where it comes from: "W-2 box 1", "SSA-1099 box 5",
"the interest on my 1099-INT".  This module turns the reviewed map in
``data/field_sources-2025.json`` into labels for the printed lines of the
entry screens, and lets a caller search fields by those plain words.

Data schema (``taxora/field-sources-1``), one entry per (form key, printed line):

    {
      "form": "1040",                      # key used by taxora.form_screens.TITLES
      "line": "1a",                        # printed line on that form
      "plain_name": "Wages from your employer",
      "source": "Form W-2",                # tax form or record the number comes from
      "box": "box 1",                      # printed box, or null when the pinned source names no box
      "aliases": ["wages", "salary", "w-2"],
      "source_note": "pinned file checked for this entry"
    }

Rules:
* ``box`` is a string only when the pinned 2025 source checked for that entry names the box.
  When the pinned source names the form or record but no box, ``box`` is ``null``; no box
  number is made up.
* Unknown forms and lines fail closed: ``source_for`` returns ``None`` and
  ``display_label`` returns the printed caption unchanged.
* ``source_note`` cites a pinned PDF (SHA-256 pins in ``data/irs-2025-pdf-sha256.json``)
  or the printed form caption used for the reading.

Public API:
    source_for(form, line)              -> FieldSource | None
    plain_name(form, line)              -> str | None
    source_text(entry)                  -> str (for example "Form W-2 box 1")
    display_label(form, line, caption)  -> str
    search(query)                       -> tuple[FieldSource, ...]
    all_entries() / entries_for_form(form)
    query_tokens(query), score_texts(texts, query)  # shared by form_screens.find_fields
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from .diagnostics import refuse

SCHEMA = "taxora/field-sources-1"
TAX_YEAR = 2025
_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / f"field_sources-{TAX_YEAR}.json"


@dataclass(frozen=True)
class FieldSource:
    form: str
    line: str
    plain_name: str
    source: str
    box: str | None
    aliases: tuple[str, ...]
    source_note: str

    def source_text(self) -> str:
        """The document and box, for example 'Form W-2 box 1' or 'Form 1098'."""
        if self.box:
            return f"{self.source} {self.box}"
        return self.source


def _norm_line(line) -> str:
    text = "" if line is None else str(line).strip()
    text = re.sub(r"^line\s+", "", text, flags=re.IGNORECASE)
    return text.strip()


def _norm_form(form) -> str:
    return "" if form is None else str(form).strip()


@lru_cache(maxsize=None)
def _load() -> tuple[FieldSource, ...]:
    if not _DATA_PATH.is_file():
        return ()
    try:
        raw = json.loads(_DATA_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise refuse('Field Sources', 'n/a', f"Field source data could not be read: {exc}", f"Field source data could not be read: {exc}") from None
    if not isinstance(raw, dict) or raw.get("schema") != SCHEMA:
        raise refuse('Field Sources', 'n/a', "Field source data does not use the reviewed schema.", "Field source data does not use the reviewed schema.")
    if raw.get("tax_year") != TAX_YEAR:
        raise refuse('Field Sources', 'n/a', "Field source data is for the wrong tax year.", "Field source data is for the wrong tax year.")
    entries = raw.get("entries")
    if not isinstance(entries, list):
        raise refuse('Field Sources', 'n/a', "Field source data needs an entries list.", "Field source data needs an entries list.")
    out, seen = [], set()
    for item in entries:
        if not isinstance(item, dict):
            raise refuse('Field Sources', 'n/a', "Field source entries must be objects.", "Field source entries must be objects.")
        form = _norm_form(item.get("form"))
        line = _norm_line(item.get("line"))
        plain = str(item.get("plain_name") or "").strip()
        source = str(item.get("source") or "").strip()
        box = item.get("box")
        box = str(box).strip() if isinstance(box, str) and str(box).strip() else None
        note = str(item.get("source_note") or "").strip()
        aliases = item.get("aliases")
        if not form or not line or not plain or not source or not note:
            raise refuse('Field Sources', 'see message', f"Field source entry for {form or '?'} line {line or '?'} is incomplete.", f"Field source entry for {form or '?'} line {line or '?'} is incomplete.")
        if (form, line) in seen:
            raise refuse('Field Sources', 'see message', f"Duplicate field source entry for {form} line {line}.", f"Duplicate field source entry for {form} line {line}.")
        seen.add((form, line))
        if not isinstance(aliases, list) or any(not isinstance(a, str) for a in aliases):
            raise refuse('Field Sources', 'see message', f"Aliases for {form} line {line} must be a list of strings.", f"Aliases for {form} line {line} must be a list of strings.")
        out.append(FieldSource(form, line, plain, source, box,
                               tuple(a.strip().lower() for a in aliases if a.strip()), note))
    return tuple(out)


@lru_cache(maxsize=None)
def _by_key() -> dict[tuple[str, str], FieldSource]:
    return {(entry.form, entry.line): entry for entry in _load()}


def all_entries() -> tuple[FieldSource, ...]:
    """Every reviewed source entry, in file order."""
    return _load()


def entries_for_form(form) -> tuple[FieldSource, ...]:
    key = _norm_form(form)
    return tuple(entry for entry in _load() if entry.form == key)


def source_for(form, line) -> FieldSource | None:
    """Return the reviewed source entry for a form key and printed line, or None."""
    return _by_key().get((_norm_form(form), _norm_line(line)))


def plain_name(form, line) -> str | None:
    entry = source_for(form, line)
    return entry.plain_name if entry else None


def source_text(entry: FieldSource | str, line=None) -> str | None:
    """Document and box text for a FieldSource, or for a (form, line) pair."""
    if isinstance(entry, str):
        entry = source_for(entry, line)
    return entry.source_text() if entry else None


_LINE_PREFIX = re.compile(r"^(?:line\s+)?[0-9]+[a-z]?\b\.?\s*", re.IGNORECASE)


def _drop_words(text: str, count: int) -> str:
    """Remove the first ``count`` words from text and trim leading punctuation."""
    parts = re.split(r"([A-Za-z0-9]+)", text)
    seen, out = 0, []
    for part in parts:
        if re.fullmatch(r"[A-Za-z0-9]+", part) and seen < count:
            seen += 1
            continue
        out.append(part)
    remainder = "".join(out).lstrip(" .,:;-–—")
    return remainder


def _clean_caption(line: str, caption: str) -> str:
    """Remove a leading line marker that the label already shows (for example '1a ' or 'a ')."""
    text = " ".join(str(caption or "").split())
    if not text:
        return ""
    stripped = _LINE_PREFIX.sub("", text, count=1).strip()
    if stripped:
        text = stripped
    else:
        return ""
    suffix = re.search(r"[a-z]$", line)
    if suffix:
        candidate = re.sub(rf"^{suffix.group(0)}\.?\s+", "", text, count=1, flags=re.IGNORECASE).strip()
        if candidate:
            text = candidate
    # A caption like "b Taxable amount" on line 4b still starts with the box letter.
    candidate = re.sub(r"^[a-z]\s+(?=[A-Z0-9])", "", text, count=1).strip()
    return candidate or text


def _squash(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(text or "").lower()).strip()


def display_label(form, line, printed_caption: str = "") -> str:
    """Combined label: printed line, plain name, source box, then the official caption.

    Example: ``Line 1a · Wages from your employer — Form W-2 box 1 · Total amount from
    Form(s) W-2, box 1 (see instructions)``.  Without a reviewed entry the printed caption
    is returned unchanged, so existing screens and tests keep their captions.
    """
    caption = " ".join(str(printed_caption or "").split())
    entry = source_for(form, line)
    if entry is None:
        return caption
    shown_line = _norm_line(line)
    parts = [f"Line {shown_line}", entry.plain_name]
    src = entry.source_text()
    label = f"{parts[0]} · {parts[1]}"
    if _squash(src) not in _squash(entry.plain_name):
        label += f" — {src}"
    cleaned = _clean_caption(shown_line, caption)
    plain_words = _words(entry.plain_name)
    if cleaned and plain_words and _words(cleaned)[:len(plain_words)] == plain_words:
        cleaned = _drop_words(cleaned, len(plain_words))
    if cleaned and _squash(cleaned) not in _squash(label):
        label += f" · {cleaned}"
    return label


def query_tokens(query) -> tuple[str, ...]:
    """Lower-case search words from a query; empty for a blank query."""
    if not isinstance(query, str):
        return ()
    return tuple(re.findall(r"[a-z0-9]+", query.lower()))


def _words(text: str) -> tuple[str, ...]:
    return tuple(re.findall(r"[a-z0-9]+", str(text or "").lower()))


def score_texts(texts: tuple[str, ...] | list[str], query: str) -> int | None:
    """Score a set of display texts against a query, or None when any query word is missing.

    Every query word must start a word in one of the texts (short words must match a whole
    word).  Exact alias or phrase hits score higher than scattered word hits.
    """
    tokens = query_tokens(query)
    if not tokens:
        return None
    words = []
    for text in texts:
        words.extend(_words(text))
    if not words:
        return None
    word_set = set(words)
    phrase = " " + " ".join(tokens) + " "
    haystack = " " + " ".join(words) + " "
    score = 0
    for token in tokens:
        if len(token) <= 2:
            if token not in word_set:
                return None
        elif not any(word.startswith(token) for word in words):
            return None
        score += 4
    if phrase in haystack:
        score += 12
    for text in texts:
        if token_phrase_match(text, phrase.strip()):
            score += 20
            break
    return score


def token_phrase_match(text: str, phrase: str) -> bool:
    """True when the normalized phrase is a word-prefix match inside text."""
    if not phrase:
        return False
    target = _words(phrase)
    source = _words(text)
    if not target or len(target) > len(source):
        return False
    for start in range(len(source) - len(target) + 1):
        chunk = source[start:start + len(target)]
        if all(word == want or (len(want) > 2 and word.startswith(want)) for word, want in zip(chunk, target)):
            return True
    return False


def _entry_texts(entry: FieldSource) -> tuple[str, ...]:
    return (entry.plain_name, entry.source, entry.box or "", entry.source_text(),
            " ".join(entry.aliases), entry.line)


def search(query) -> tuple[FieldSource, ...]:
    """Find reviewed fields by plain words, aliases or source names (for example 'wages').

    Returns entries best match first.  An empty or unmatched query returns an empty tuple.
    """
    phrase = " ".join(query_tokens(query))
    if not phrase:
        return ()
    ranked = []
    for index, entry in enumerate(_load()):
        score = score_texts(_entry_texts(entry), query)
        if score is None:
            continue
        if _squash(entry.plain_name) == phrase:
            score += 40
        elif any(_squash(alias) == phrase for alias in entry.aliases):
            score += 30
        elif token_phrase_match(entry.plain_name, phrase):
            score += 15
        ranked.append((-score, index, entry))
    ranked.sort(key=lambda row: (row[0], row[1]))
    return tuple(entry for _, _, entry in ranked)
