"""Page text source: PDF text layer first; a page without one goes to the vision model or OCR.

When a local vision model is configured (taxora.document_intake.vision), pages with
no text layer go to it. Otherwise an installed OCR backend is used, and with neither
the page is refused with an "OCR backend unavailable" message. Nothing is guessed.
"""
from __future__ import annotations

import hashlib
import importlib.util
import io
import os
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterator, Protocol, Sequence

from PIL import Image, ImageOps

try:
    import pypdfium2 as pdfium
except ImportError:                 # the web and Android builds have no PDF renderer
    pdfium = None

RENDER_DPI = 200
MAX_PIXELS_PER_SIDE = 2400

OCR_UNAVAILABLE = "OCR backend unavailable"


@dataclass(frozen=True)
class PageText:
    page: int  # one-based
    text: str
    source: str  # "text_layer" | "ocr" | "vision" | "refused"
    refusal: str | None = None
    vision: "VisionPage | None" = None  # validated vision-model reading (source == "vision")
    refusal_code: str = "ocr_backend_unavailable"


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


def _png(image: Image.Image) -> bytes:
    image = image.convert("RGB")
    image.thumbnail((MAX_PIXELS_PER_SIDE, MAX_PIXELS_PER_SIDE))
    buf = io.BytesIO()
    image.save(buf, "PNG")
    return buf.getvalue()


def _iter_pages(path: Path) -> Iterator[tuple[str, Callable[[], bytes]]]:
    """Yield (text layer, render-to-PNG) per page of a PDF or image file (multi-page TIFF included)."""
    with open(path, "rb") as fh:
        head = fh.read(1024)
    if b"%PDF-" in head and pdfium is None:
        from pypdf import PdfReader

        def cannot_render():
            raise NotImplementedError

        for page in PdfReader(str(path)).pages:
            yield page.extract_text() or "", cannot_render
        return
    if b"%PDF-" in head:
        doc = pdfium.PdfDocument(str(path))
        try:
            for index in range(len(doc)):
                page = doc[index]
                textpage = page.get_textpage()
                text = textpage.get_text_range().replace("\r\n", "\n")
                textpage.close()
                yield text, lambda page=page: _png(page.render(scale=RENDER_DPI / 72).to_pil())
                page.close()
        finally:
            doc.close()
        return
    with Image.open(path) as image:
        for index in range(getattr(image, "n_frames", 1)):
            image.seek(index)
            yield "", lambda: _png(ImageOps.exif_transpose(image))


def read_pages(path: str | Path, backends: Sequence[OcrBackend] = (), vision=None) -> list[PageText]:
    """Return one ``PageText`` per page: text layer, vision reading, OCR output, or a refusal.

    ``vision`` is an enabled ``vision.VisionClient`` or None. When given it takes the pages with no
    text layer, and a failed request refuses the page rather than falling back to OCR.
    """
    out: list[PageText] = []
    for number, (text, render) in enumerate(_iter_pages(Path(path)), start=1):
        if text.strip():
            out.append(PageText(number, text, "text_layer"))
            continue
        if vision is not None:
            out.append(vision.read_page(number, render()))
            continue
        if pdfium is None:
            out.append(PageText(
                number, "", "refused",
                f"{OCR_UNAVAILABLE}: page {number} has no text layer, and scans and photos can only be read "
                "by the desktop program. Page not read.",
            ))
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
        out.append(PageText(number, usable.recognize(render()), "ocr"))
    return out
