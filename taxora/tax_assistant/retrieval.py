"""Small BM25 index over passages (standard library only)."""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass

from taxora.tax_assistant.corpus import Chunk

_TOKEN = re.compile(r"[a-z0-9]+")
STOPWORDS = frozenset(
    "a an and are as at be by can do does for from how if in is it of on or the to "
    "what when where which who will with you your i my we our this that".split()
)
K1 = 1.5
B = 0.75


def tokenize(text: str) -> list[str]:
    return [t for t in _TOKEN.findall(text.lower()) if t not in STOPWORDS]


@dataclass(frozen=True)
class Hit:
    chunk: Chunk
    score: float


class Index:
    def __init__(self, chunks: list[Chunk]) -> None:
        self.chunks = list(chunks)
        self._tf: list[Counter[str]] = []
        self._len: list[int] = []
        df: Counter[str] = Counter()
        for chunk in self.chunks:
            tokens = tokenize(chunk.text)
            counts = Counter(tokens)
            self._tf.append(counts)
            self._len.append(len(tokens))
            df.update(counts.keys())
        n = len(self.chunks)
        self._avg = (sum(self._len) / n) if n else 0.0
        self._idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def __len__(self) -> int:
        return len(self.chunks)

    def search(self, query: str, k: int = 5) -> list[Hit]:
        terms = set(tokenize(query))
        if not terms or not self.chunks:
            return []
        scored: list[Hit] = []
        for i, counts in enumerate(self._tf):
            score = 0.0
            norm = K1 * (1 - B + B * self._len[i] / (self._avg or 1.0))
            for term in terms:
                f = counts.get(term, 0)
                if f:
                    score += self._idf[term] * f * (K1 + 1) / (f + norm)
            if score > 0:
                scored.append(Hit(self.chunks[i], score))
        scored.sort(key=lambda h: (-h.score, h.chunk.chunk_id))
        return scored[:k]
