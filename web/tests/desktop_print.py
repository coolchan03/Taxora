"""Print the same entry with the desktop Workspace and compare it with the web app's PDF (given as argument)."""
import sys
import tempfile
from io import BytesIO
from pathlib import Path

WEB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WEB.parent))
from pypdf import PdfReader  # noqa: E402

from taxora.workspace import Workspace  # noqa: E402

with tempfile.TemporaryDirectory() as folder:
    ws = Workspace(folder, template_dir=WEB / "dist" / "forms" / "2025")
    path = ws.create_client(number="C-100", code="PRAC", name="Practice Taxpayer", entity="1040")
    ws.open_client(path)
    ws.set_value("1040", "1040:p1:1z", "120000")
    ws.save()
    desktop, _ = ws.print_set(["1040"], copy="client")
    ws.close()


def pages(data):
    return [(page.get_contents().get_data() if page.get_contents() else b"", page.extract_text())
            for page in PdfReader(BytesIO(data)).pages]


web = Path(sys.argv[1]).read_bytes()
assert pages(web) == pages(desktop), "web PDF pages differ from the desktop PDF"
assert "120000.00" in pages(web)[0][1]
print(f"   {len(pages(web))} pages identical; byte-identical: {web == desktop}")
