"""Add pages 1 (header) through 6 of the 2026 Forms 1065 and 1120-S to their field maps.

The page 1 amount keys made earlier are kept. New keys carry the schedule, so no key repeats a page 1 line:
``h.*`` header, ``B.<line>.yes/no`` and ``B.<line>`` Schedule B, ``K.<line>`` and ``K.<line>.type``, ``A.*`` Analysis,
``L.<line>.<a-d>``, ``M1.<line>`` and ``M2.<line>`` (1120-S: ``M2.<line>.<a-d>``). Every key is written out from the
printed 2026 form face below and checked against the widget inventory; nothing is matched by position at run time.
Running the script resets the review to page 1. After every key has been rendered into its box and looked at, run it
with ``--checked NOTE`` to record the review.

Usage: python3 scripts/build_2026_business_maps.py [--checked NOTE]
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAPS = ROOT / "data" / "pdf_field_maps"
PDFS = ROOT / "references" / "federal" / "irs" / "2026"


def _run(prefix, first, keys):
    """{key: text field number} for consecutive fields; None skips a field that is not used."""
    return {prefix + k: first + n for n, k in enumerate(keys.split()) if k != "-"}


def _yes_no(numbers):
    """{"B.<line>.yes": (checkbox number, 0), "B.<line>.no": (number, 1)}"""
    return {f"B.{line}.{word}": (n, i) for line, n in numbers.items() for i, word in enumerate(("yes", "no"))}


def _rows(table, first, rows, columns):
    return {f"B.{table}.{r + 1}.{c + 1}": first + r * columns + c for r in range(rows) for c in range(columns)}


def _grid(prefix, first, lines):
    return {f"{prefix}.{line}.{col}": first + 4 * i + j for i, line in enumerate(lines.split()) for j, col in enumerate("abcd")}


# {form: {page: (number of digits in the field name, {key: text field number}, {key: (check box number, index)})}}
LAYOUT = {
    "1065": {
        1: (1, _run("h.", 1, "begin end end_yy name street room city state country zip activity product code ein started "
                             "total_assets method_other k1_count")
            | {"32b": 55, "32d": 56, "h.preparer": 57, "h.ptin": 58, "h.firm": 59, "h.firm_address": 60,
               "h.firm_ein": 61, "h.firm_phone": 62},
            {"h.initial": (1, 0), "h.final": (2, 0), "h.name_change": (3, 0), "h.address_change": (4, 0),
             "h.amended": (5, 0), "h.cash": (6, 0), "h.accrual": (6, 1), "h.other_method": (6, 2), "h.m3": (7, 0),
             "h.at_risk": (8, 0), "h.passive_groups": (9, 0), "32c.checking": (10, 0), "32c.savings": (10, 1),
             "h.discuss.yes": (11, 0), "h.discuss.no": (11, 1), "h.self_employed": (12, 0)}),
        2: (1, {"B.1f.text": 1, "B.8.country": 47} | _rows("3a", 2, 5, 4) | _rows("3b", 22, 5, 5),
            {f"B.1{c}": (1, i) for i, c in enumerate("abcdef")}
            | _yes_no({"2a": 2, "2b": 3, "3a": 4, "3b": 5, "4": 6, "5": 7, "6": 8, "7": 9, "8": 10, "9": 11})),
        3: (1, _run("B.", 1, "10a.date 10b.positive 10b.negative 10c.positive 10c.negative 10d.amount 13a 14.count 15 "
                             "17 18 22.amount"),
            _yes_no({"10a": 1, "10b": 2, "10c": 3, "10d": 4, "12": 7, "14": 9, "16a": 10, "16b": 11, "19": 12,
                     "20": 13, "21": 14, "22": 15, "23": 16, "24": 17}) | {"B.11": (6, 0)}),
        4: (1, _run("", 1, "B.25.amount B.26 B.28a B.28b B.33.amount pr.first pr.last pr.street pr.city pr.state pr.zip "
                           "pr.phone di.first di.last di.street di.city di.state di.zip di.phone"),
            _yes_no({"25": 1, "27": 2, "28": 3, "29a": 4, "29b": 5, "30": 6, "33": 9}) | {"B.32": (8, 0)}),
        5: (1, _run("K.", 1, "1 2 3a 3b 3c 4a 4b 4c 5 6a 6b 6c 7 8 9a 9b 9c 10 11.type 11 12 13a 13b 13c 13d.type 13d "
                             "13e.type 13e 14a 14b 14c 15a 15b 15c 15d.type 15d 15e.type 15e 15f.type 15f 17a 17b 17c "
                             "17d 17e 17f 18a 18b 18c 19a 19b 20a 20b - 21"),
            {"K.16a": (1, 0), "K.16b": (2, 0)}),
        6: (1, {"A.1": 1} | _run("A.2a.", 2, "i ii iii iv v vi") | _run("A.2b.", 8, "i ii iii iv v vi")
            | _grid("L", 14, "1 2a 2b 3 4 5 6 7a 7b 8 9a 9b 10a 10b 11 12a 12b 13 14 15 16 17 18 19a 19b 20 21 22")
            | _run("M1.", 126, "1 2.text 2 3 4a 4b 4 5 6a 6.text 6 7a 7.text 7 8 9")
            | _run("M2.", 142, "1 2a 2b 3 4.text 4 5 6a 6b 7.text 7.text2 7 8 9"), {}),
    },
    "1120s": {
        1: (2, _run("h.", 1, "begin end end_yy name street room city state country zip election_date code ein "
                             "incorporated total_assets shareholders")
            | {"28c": 54, "28e": 55, "h.officer_title": 56, "h.preparer": 57, "h.ptin": 58, "h.firm": 59,
               "h.firm_ein": 60, "h.firm_address": 61, "h.firm_phone": 62},
            {"h.m3": (1, 0), "h.electing.yes": (2, 0), "h.electing.no": (2, 1), "h.final": (3, 0),
             "h.name_change": (4, 0), "h.address_change": (5, 0), "h.amended": (6, 0), "h.termination": (7, 0),
             "h.at_risk": (8, 0), "h.passive_groups": (9, 0), "25.form2220": (10, 0), "28d.checking": (11, 0),
             "28d.savings": (11, 1), "h.discuss.yes": (12, 0), "h.discuss.no": (12, 1), "h.self_employed": (13, 0)}),
        2: (2, {"B.1c.text": 1, "B.2a": 2, "B.2b": 3, "B.5a(i)": 44, "B.5a(ii)": 45, "B.5b(i)": 46, "B.5b(ii)": 47,
                "B.8": 48} | _rows("4a", 4, 4, 5) | _rows("4b", 24, 4, 5),
            {"B.1a": (1, 0), "B.1b": (1, 1), "B.1c": (1, 2), "B.7": (8, 0)}
            | _yes_no({"3": 2, "4a": 3, "4b": 4, "5a": 5, "5b": 6, "6": 7, "9": 9, "10": 10, "11": 11})),
        3: (2, {"B.12b": 1, "B.15b": 2}
            | _run("K.", 3, "1 2 3a 3b 3c 4 5a 5b 6 7 8a 8b 8c 9 10.type 10 11 12a 12b 12c 12d.type 12d 12e.type 12e 13a "
                            "13b 13c 13d.type 13d 13e.type 13e 13f 13g.type 13g 15a 15b 15c 15d 15e 15f 16a 16b 16c 16d "
                            "16e 16f"),
            _yes_no({"12a": 1, "13": 2, "14a": 3, "14b": 4, "15a": 5, "16": 6}) | {"K.14a": (8, 0), "K.14b": (9, 0)}),
        4: (2, _run("K.", 1, "17a 17b 17c 18")
            | _grid("L", 5, "1 2a 2b 3 4 5 6 7 8 9 10a 10b 11a 11b 12 13a 13b 14 15 16 17 18 19 20 21 22 23 24 25 26 27"),
            {}),
        5: (2, _run("M1.", 1, "1 2.text 2 3a 3a.text 3b 3b.text 3 4 5a 5.text 5 6a 6.text 6 7 8")
            | _grid("M2", 18, "1 2 3 4 5 6 7 8"), {}),
    },
}


def mapped(form):
    """{page key: full field name} for the layout above, each checked against the map's widget inventory."""
    data = json.loads((MAPS / f"{form}-2026.json").read_text(encoding="utf-8"))
    by_leaf = {}
    for item in data["inventory"]:
        by_leaf.setdefault((item["page"], item["field"].rsplit(".", 1)[-1]), []).append(item["field"])
    out = {}
    for page, (digits, texts, boxes) in LAYOUT[form].items():
        leaves = {k: f"f{page}_{n:0{digits}d}[0]" for k, n in texts.items()}
        leaves |= {k: f"c{page}_{n}[{i}]" for k, (n, i) in boxes.items()}
        for key, leaf in leaves.items():
            found = by_leaf.get((page, leaf), [])
            if len(found) != 1:
                raise SystemExit(f"{form} page {page} {key}: {leaf} is in the inventory {len(found)} times")
            out[f"p{page}:{key}"] = found[0]
    if len(set(out.values())) != len(out):
        raise SystemExit(f"{form}: two keys share a field")
    return out


def main(argv):
    note = argv[argv.index("--checked") + 1] if "--checked" in argv else None
    for form in LAYOUT:
        path = MAPS / f"{form}-2026.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        if hashlib.sha256((PDFS / f"f{form}--2026.pdf").read_bytes()).hexdigest() != data["sha256"]:
            raise SystemExit(f"f{form}--2026.pdf does not match the map's SHA-256")
        amounts = {k: v for k, v in data["mapped"].items() if "." not in k and k.startswith("p1:")
                   and k[3:] not in LAYOUT[form][1][1]}
        new = mapped(form)
        if set(amounts.values()) & set(new.values()):
            raise SystemExit(f"{form}: a new key reuses a page 1 amount field")
        data["mapped"] = amounts | new
        review = {"status": "visually_checked", "pages": [1],
                  "method": "page 1 money boxes filled with their line keys, rendered and looked at (2026-12-22)"}
        if note:
            review = {**review, "pages": sorted(LAYOUT[form]), "method": review["method"] + ". " + note}
        data["review"] = review
        path.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
        print(form, len(data["mapped"]), "keys, pages", review["pages"])


if __name__ == "__main__":
    main(sys.argv[1:])
