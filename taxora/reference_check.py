"""Check pinned IRS and Mississippi PDFs. Only --fetch downloads missing official copies."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
from urllib.parse import urlsplit
from urllib.request import build_opener, HTTPRedirectHandler

from .diagnostics import refuse
from .reference_files import reference_root

DATA = Path(__file__).resolve().parents[1] / "data"
LIMIT = 32 * 1024 * 1024
HOSTS = {"www.irs.gov","dor.ms.gov","www.dor.ms.gov"}
REVIEW = set("""f1065sk1--2025.pdf f1120ssk--2025.pdf f1040se--2025.pdf f8582--2025.pdf
f1120--2025.pdf i1120--2025.pdf f1120h--2025.pdf i1120h--2025.pdf
f8993--2025.pdf i8993--2025.pdf f8611--2021-12.pdf f1118sk--2018.pdf i1118sk--2018.pdf
f1118--2025.pdf f1120sd--2025.pdf f3800--2025.pdf f4562--2025.pdf f4797--2025.pdf f8949--2025.pdf f8810--2025.pdf
80105258.pdf 80100251.pdf 80320258.pdf""".split())


def manifest():
    for year in (2025,2026):
        pins = json.loads((DATA / f"irs-{year}-pdf-sha256.json").read_text("utf-8"))
        for row in [*pins["files"], *pins.get("current_revisions", ())]:
            yield f"federal/irs/{year}", row
    for row in json.loads((DATA / "ms-2025-sources-sha256.json").read_text("utf-8"))["files"]:
        yield "state-local/US-MS/2025", row


def official(url):
    parsed = urlsplit(url)
    if parsed.scheme != "https" or parsed.netloc not in HOSTS:
        raise refuse("Reference check", 'Source URL', "Only HTTPS agency hosts are allowed.", 'Use an HTTPS irs.gov or dor.ms.gov address from the pinned manifest.')
    return url


class OfficialRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return super().redirect_request(req, fp, code, msg, headers, official(newurl))


def candidates(row):
    name = row["file"]
    if row.get("url"):
        yield row["url"]
        if "dor.ms.gov/" in row["url"]:
            yield row["url"].replace("https://dor.ms.gov/", "https://www.dor.ms.gov/")
            return
    yield "https://www.irs.gov/pub/irs-prior/" + name
    if "--" in name:
        yield "https://www.irs.gov/pub/irs-pdf/" + name.split("--")[0] + ".pdf"


def check(root, item, fetch=False):
    folder, row = item
    name, expected = row["file"], row["sha256"]
    if not re.fullmatch(r"(?:[A-Za-z0-9_.-]|%20)+\.pdf",name) or not re.fullmatch("[a-f0-9]{64}",expected):
        raise refuse("Reference check", 'Manifest', "Invalid reference metadata.", 'Restore the pinned manifest entry from the repository.')
    path = root / folder / name
    record = {"file":folder+"/"+name}
    if not path.resolve().is_relative_to(root.resolve()):
        raise refuse("Reference check", 'File path', "Reference outside the configured library.", 'Keep reference files inside the configured library folder.')
    if path.is_symlink():
        return dict(record,status="mismatch")
    if path.exists():
        valid = path.is_file() and path.stat().st_size <= LIMIT and sha256(path.read_bytes()).hexdigest() == expected
        return dict(record,status="verified" if valid else "mismatch")
    if not fetch:
        return dict(record,status="missing")
    errors = []
    for url in dict.fromkeys(candidates(row)):
        try:
            with build_opener(OfficialRedirect()).open(official(url),timeout=15) as response:
                data = response.read(LIMIT+1)
            if len(data)>LIMIT or not data.startswith(b"%PDF-") or sha256(data).hexdigest()!=expected:
                errors.append("unexpected bytes")
                continue
            path.parent.mkdir(parents=True,exist_ok=True)
            tmp = NamedTemporaryFile(dir=path.parent,delete=False)
            temp = Path(tmp.name)
            try:
                with tmp:
                    tmp.write(data)
                os.link(temp,path)  # Atomic creation, never replace an existing file.
            finally:
                temp.unlink(missing_ok=True)
            return dict(record,status="installed",url=url)
        except (OSError, ValueError) as error:
            errors.append(type(error).__name__)
    return dict(record,status="unavailable",errors=errors)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch",action="store_true")
    parser.add_argument("--all",action="store_true",help="Include every entry in all three manifests.")
    args = parser.parse_args(argv)
    from .print_2026 import PRINT_FORMS_2026
    wanted = REVIEW.union(PRINT_FORMS_2026.values())
    items = [x for x in manifest() if args.all or x[1]["file"] in wanted]
    missing = wanted - {r["file"] for _,r in items}
    if missing:
        parser.error("Unpinned files: "+", ".join(sorted(missing)))
    root = reference_root()
    with ThreadPoolExecutor(max_workers=4) as pool:
        report = list(pool.map(lambda item:check(root,item,args.fetch),items))
    print(json.dumps(report,indent=2))
    return int(any(r["status"] not in ("verified","installed") for r in report))


if __name__ == "__main__":
    raise SystemExit(main())
