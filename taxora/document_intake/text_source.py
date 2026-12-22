"""Page text source: PDF text layer first, OCR backends only for pages without one.

When a page has no text layer and no OCR backend is installed, the page is
refused with an "OCR backend unavailable" message. Nothing is guessed.
"""
from __future__ import annotations

import hashlib
import importlib.util
import os
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol, Sequence

try:  # PyMuPDF >= 1.24 ships as pymupdf; older installs expose fitz.
    import pymupdf as fitz
except ImportError:  # pragma: no cover
    import fitz  # type: ignore[no-redef]

OCR_UNAVAILABLE = "OCR backend unavailable"


@dataclass(frozen=True)
class PageText:
    page: int  # one-based
    text: str
    source: str  # "text_layer" | "ocr" | "refused"
    refusal: str | None = None


class OcrBackend(Protocol):
    name: str

    def available(self) -> bool: ...

    def recognize(self, png_bytes: bytes) -> str: ...


class TesseractBackend:
    """Adapter for the tesseract command line (reads PNG on stdin)."""

    name = "tesseract"

    def available(self) -> bool:
        return shutil.which("tesseract") is not None

    def recognize(self, png_bytes: bytes) -> str:
        proc = subprocess.run(
            ["tesseract", "stdin", "stdout"],
            input=png_bytes, capture_output=True, check=True, timeout=180,
        )
        return proc.stdout.decode("utf-8", "replace")


class PaddleOcrBackend:
    """Adapter for PaddleOCR. Written against the 2.x ``ocr()`` API with a 3.x ``predict()`` fallback.

    Not exercised here: PaddleOCR is not installed in this environment.
    """

    name = "paddleocr"

    def available(self) -> bool:
        return importlib.util.find_spec("paddleocr") is not None

    def recognize(self, png_bytes: bytes) -> str:
        from paddleocr import PaddleOCR  # imported only when available

        fd, tmp = tempfile.mkstemp(suffix=".png")
        try:
            with os.fdopen(fd, "wb") as fh:
                fh.write(png_bytes)
            engine = PaddleOCR(use_angle_cls=True, lang="en", show_log=False)
            if hasattr(engine, "predict"):
                lines = []
                for res in engine.predict(tmp):
                    lines.extend(getattr(res, "rec_texts", []) or [])
                return "\n".join(lines)
            result = engine.ocr(tmp, cls=True) or []
            lines = []
            for page in result:
                for item in page or []:
                    lines.append(item[1][0])
            return "\n".join(lines)
        finally:
            os.unlink(tmp)


DEFAULT_BACKENDS: tuple[OcrBackend, ...] = (TesseractBackend(), PaddleOcrBackend())


def sha256_file(path: str | Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_pages(path: str | Path, backends: Sequence[OcrBackend] = ()) -> list[PageText]:
    """Return one ``PageText`` per page: text layer, OCR output, or a refusal."""
    out: list[PageText] = []
    doc = fitz.open(str(path))
    try:
        for index, page in enumerate(doc):
            number = index + 1
            text = page.get_text("text")
            if text.strip():
                out.append(PageText(number, text, "text_layer"))
                continue
            usable = next((b for b in backends if b.available()), None)
            if usable is None:
                names = ", ".join(b.name for b in backends) or "none configured"
                out.append(PageText(
                    number, "", "refused",
                    f"{OCR_UNAVAILABLE}: page {number} has no text layer and no OCR backend is "
                    f"installed (checked: {names}). Page not read.",
                ))
                continue
            png = page.get_pixmap(dpi=300).tobytes("png")
            out.append(PageText(number, usable.recognize(png), "ocr"))
    finally:
        doc.close()
    return out
