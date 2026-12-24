"""Retrieval-augmented tax assistant over verified official sources.

Optional local model (Ollama on localhost only, off by default). Answers cite
a source ID and page; claims that do not map to a retrieved passage are dropped.
The assistant is read-only: it never reads or writes a client return.
"""

from taxora.tax_assistant.answer import Answer, Assistant, Citation, NOT_IN_SOURCES
from taxora.tax_assistant.corpus import Corpus, build_corpus
from taxora.tax_assistant.ollama_adapter import NonLocalHostError, OllamaAdapter
from taxora.tax_assistant.retrieval import Index

__all__ = [
    "Answer",
    "Assistant",
    "Citation",
    "Corpus",
    "Index",
    "NOT_IN_SOURCES",
    "NonLocalHostError",
    "OllamaAdapter",
    "build_corpus",
]
