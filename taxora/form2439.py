"""Reviewed 2025 fund notices. Preserve issuer Copy B and report box 1a on Form 8949."""
from base64 import b64decode, b64encode
from hashlib import sha256
from io import BytesIO
from threading import Lock

from pypdf import PdfReader, PdfWriter

from .money import money
from .source_registry import require_verified
from .diagnostics import refuse


_render_lock = Lock()


def capture_copy(source, number):
    """Import one selected PDF page without copying links, scripts or unrelated pages."""
    import pypdfium2 as pdfium
    if type(number) is not int or number < 1:
        raise refuse('Form 2439', 'n/a', "Choose the Copy B page number starting at 1.", "Choose the Copy B page number starting at 1.")
    try:
        with _render_lock, pdfium.PdfDocument(source) as pdf:
            if number > len(pdf):
                raise refuse('Form 2439', 'n/a', "Copy B page number exceeds the PDF length.", "Copy B page number exceeds the PDF length.")
            pdf.init_forms()
            page = pdf[number - 1]
            width, height = page.get_size()
            if not (0 < width <= 1440 and 0 < height <= 1440):
                raise refuse('Form 2439', 'n/a', "Unsupported Copy B page dimensions.", "Unsupported Copy B page dimensions.")
            bitmap = page.render(scale=min(3, 3000 / max(width, height)), draw_annots=True)
            output = BytesIO()
            bitmap.to_pil().convert("RGB").save(output, "PNG")
            return b64encode(output.getvalue()).decode("ascii")
    except pdfium.PdfiumError as exc:
        raise refuse('Form 2439', 'n/a', "Open an unlocked PDF containing the issuer's Copy B.", "Open an unlocked PDF containing the issuer's Copy B.") from exc


def copy_image(encoded):
    from PIL import Image
    if not isinstance(encoded, str) or len(encoded) > 40_000_000:
        raise refuse('Form 2439', 'n/a', "Invalid Copy B image.", "Invalid Copy B image.")
    try:
        image = Image.open(BytesIO(b64decode(encoded, validate=True)), formats=["PNG"])
        if max(image.size) > 3000 or image.mode != "RGB":
            raise refuse('Form 2439', 'n/a', "Invalid Copy B dimensions or color format.", "Invalid Copy B dimensions or color format.")
        image.load()
        return image
    except (OSError, ValueError, Image.DecompressionBombError) as exc:
        raise refuse('Form 2439', 'n/a', "Provide a valid Copy B image.", "Provide a valid Copy B image.") from exc


def compute(rows, ein):
    require_verified("f2439", 2025)
    if type(rows) is not list or not rows:
        raise refuse('Form 2439', 'n/a', "Provide the fund's Form 2439 Copy B.", "Provide the fund's Form 2439 Copy B.")
    seen = set()
    gains = []
    tax = money(0)
    for row in rows:
        if (type(row) is not dict or set(row) != {"gain", "tax", "copy", "box", "reviewed", "ein"}
                or row["reviewed"] is not True or row["ein"] != ein or row["box"] not in ("F", "L")):
            raise refuse('Form 2439', 'n/a', "Review the Form 2439 shareholder, year, amounts and Form 8949 box.", "Review the Form 2439 shareholder, year, amounts and Form 8949 box.")
        gain, paid = money(row["gain"]), money(row["tax"])
        if gain <= 0 or not 0 <= paid <= gain:
            raise refuse('Form 2439', 'n/a', "Check Form 2439 boxes 1a and 2.", "Check Form 2439 boxes 1a and 2.")
        image = copy_image(row["copy"])
        digest = sha256(image.tobytes()).digest()
        if digest in seen:
            raise refuse('Form 2439', 'n/a', "Duplicate Form 2439 Copy B.", "Duplicate Form 2439 Copy B.")
        seen.add(digest)
        gains.append(gain)
        tax += paid
    return sum(gains), tax


def append_pdf(writer, root, identity, rows, draw_boxes):
    source = (root / "f8949--2025.pdf").read_bytes()
    if sha256(source).hexdigest() != require_verified("f8949", 2025).sha256:
        raise refuse('Form 2439', 'n/a', "Unexpected 2025 Form 8949 template.", "Unexpected 2025 Form 8949 template.")
    for box, index in (("F", 2), ("L", 5)):
        gains = [money(row["gain"]) for row in rows if row["box"] == box]
        for start in range(0, len(gains), 11):
            chunk = gains[start:start + 11]
            doc = PdfWriter()
            doc.append(PdfReader(BytesIO(source)), pages=[1])
            fields = {"f2_01[0]": identity["name"], "f2_02[0]": identity["ein"],
                      f"c2_1[{index}]": f"/{index + 1}", "f2_95[0]": str(sum(chunk))}
            for i, gain in enumerate(chunk):
                fields[f"f2_{3 + 8*i:02}[0]"] = "From Form 2439"
                fields[f"f2_{10 + 8*i:02}[0]"] = str(gain)
            doc.update_page_form_field_values(doc.pages[0], fields, auto_regenerate=False)
            draw_boxes(doc.pages[0], ("c2_1[",))
            buffer = BytesIO()
            doc.write(buffer)
            reader = PdfReader(buffer)
            reader.add_form_topname(f"Form8949{box}{start // 11 + 1}")
            writer.append(reader)
    for row in rows:
        image = copy_image(row["copy"])
        buffer = BytesIO()
        image.save(buffer, "PDF", resolution=max(image.width / 8.5, image.height / 11), quality=98)
        writer.append(PdfReader(buffer))
