"""Question answering with citation validation.

Flow: retrieve passages; if none, refuse without calling the model. Otherwise
either return the passages (model off or unavailable), or ask the local model
for claims and keep only claims whose citations map to a retrieved passage and
whose content words appear in the cited passage.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

from taxora.tax_assistant.corpus import Chunk
from taxora.tax_assistant.retrieval import Index, tokenize

NOT_IN_SOURCES = "not in the indexed official sources"
MODEL_UNAVAILABLE = "Local model unavailable (Ollama is off or not reachable on localhost). Showing retrieved passages only."
MIN_CLAIM_OVERLAP = 0.6


@dataclass(frozen=True)
class Citation:
    label: str
    source_id: str
    page: int
    chunk_id: str

    def render(self) -> str:
        return f"[{self.label}] {self.source_id} p.{self.page}"


@dataclass
class Answer:
    question: str
    status: str  # no_hit | retrieval_only | answered | no_validated_claims
    text: str
    citations: list[Citation] = field(default_factory=list)
    claims: list[dict] = field(default_factory=list)
    dropped_claims: list[dict] = field(default_factory=list)
    notice: str = ""


class Assistant:
    def __init__(self, index: Index, adapter=None, top_k: int = 5) -> None:
        self.index = index
        self.adapter = adapter
        self.top_k = top_k

    def answer(self, question: str) -> Answer:
        hits = self.index.search(question, k=self.top_k)
        if not hits:
            return Answer(question, "no_hit", NOT_IN_SOURCES)

        citations = [
            Citation(f"S{i}", h.chunk.source_id, h.chunk.page, h.chunk.chunk_id)
            for i, h in enumerate(hits, start=1)
        ]
        by_label = {c.label: h.chunk for c, h in zip(citations, hits)}
        passages_text = passage_listing(citations, by_label)

        if self.adapter is None or not self.adapter.available():
            return Answer(question, "retrieval_only", passages_text, citations, notice=MODEL_UNAVAILABLE)

        try:
            raw = self.adapter.generate(build_prompt(question, citations, by_label))
        except Exception as exc:  # noqa: BLE001 - model failure falls back to passages
            return Answer(question, "retrieval_only", passages_text, citations,
                          notice=f"Local model call failed ({type(exc).__name__}); showing retrieved passages only.")

        claims, dropped = validate_claims(raw, by_label)
        if not claims:
            return Answer(question, "no_validated_claims", passages_text, citations,
                          dropped_claims=dropped,
                          notice="No model claim could be tied to a retrieved passage; showing passages only.")
        text = "\n".join(f"- {c['text']} {' '.join('[' + x + ']' for x in c['citations'])}" for c in claims)
        return Answer(question, "answered", text, citations, claims=claims, dropped_claims=dropped)


def passage_listing(citations: list[Citation], by_label: dict[str, Chunk]) -> str:
    lines = []
    for c in citations:
        lines.append(f"[{c.label}] {c.source_id} p.{c.page}: {by_label[c.label].text}")
    return "\n".join(lines)


def build_prompt(question: str, citations: list[Citation], by_label: dict[str, Chunk]) -> str:
    passages = "\n".join(f"[{c.label}] ({c.source_id} p.{c.page}) {by_label[c.label].text}" for c in citations)
    return (
        "You answer tax questions using ONLY the passages below. Do not use memory.\n"
        'Reply with JSON: {"claims": [{"text": "...", "citations": ["S1"]}]}. '
        "Each claim must cite passage labels it is supported by. If the passages do not answer, reply "
        '{"claims": []}.\n\n'
        f"Passages:\n{passages}\n\nQuestion: {question}\n"
    )


_JSON_OBJECT = re.compile(r"\{.*\}", re.DOTALL)


def validate_claims(raw: str, by_label: dict[str, Chunk]) -> tuple[list[dict], list[dict]]:
    """Keep claims whose citations resolve to retrieved passages and whose words appear in them."""
    match = _JSON_OBJECT.search(raw or "")
    if not match:
        return [], [{"text": raw, "reason": "model output had no JSON object"}]
    try:
        payload = json.loads(match.group(0))
    except json.JSONDecodeError:
        return [], [{"text": raw, "reason": "model output was not valid JSON"}]
    raw_claims = payload.get("claims", []) if isinstance(payload, dict) else []
    kept: list[dict] = []
    dropped: list[dict] = []
    for item in raw_claims if isinstance(raw_claims, list) else []:
        text = item.get("text") if isinstance(item, dict) else None
        cites = item.get("citations") if isinstance(item, dict) else None
        if not isinstance(text, str) or not text.strip():
            dropped.append({"text": str(item), "reason": "empty or non-text claim"})
            continue
        if not isinstance(cites, list) or not cites:
            dropped.append({"text": text, "reason": "uncited claim"})
            continue
        valid = [c for c in cites if isinstance(c, str) and c in by_label]
        if not valid:
            dropped.append({"text": text, "reason": "citations do not match a retrieved passage"})
            continue
        words = set(tokenize(text))
        if not words:
            dropped.append({"text": text, "reason": "no content words to verify"})
            continue
        support = max(
            len(words & set(tokenize(by_label[c].text))) / len(words) for c in valid
        )
        if support < MIN_CLAIM_OVERLAP:
            dropped.append({"text": text, "reason": f"claim not supported by cited passage ({support:.0%} overlap)"})
            continue
        kept.append({"text": text.strip(), "citations": valid})
    return kept, dropped
