"""Add names, descriptions, columns and check boxes to the 2026 individual field maps.

scripts/build_2026_calc_maps.py keys the numbered amount lines. This script adds the boxes a whole return also needs,
read from the printed 2026 forms: the name and number at the top of each form, Schedule B payers, Schedule C, E and F
headings and questions, Schedule E property columns, Form 2441 providers and persons, Form 8829 column (b) and the
Form 8839 child columns. Every box is checked against the official inventory; an unknown box stops the run.

Usage: python scripts/add_2026_entry_boxes.py [--check]
"""
import json
import re
import sys
from pathlib import Path

MAPS = Path(__file__).resolve().parent.parent / "data" / "pdf_field_maps"
# The first two text boxes of page 1 are the name and the number on each of these forms (Form 8863 splits the number).
NAMED = ("1040sb", "1040sc", "1040sd", "1040se", "1040sei", "1040sf", "1040sse", "2441", "4137", "461", "4684", "4835",
         "4952", "4970", "5329", "5695", "6251", "6252", "8582", "8606", "8801", "8824", "8829", "8839", "8863", "8880",
         "8889", "8919", "8941", "8959")
NOTE = ("2026-12-31: names, descriptions, columns and check boxes added by scripts/add_2026_entry_boxes.py and read on "
        "the rendered pages.")


def _yes_no(line, box):
    return {f"{line}.yes": f"c{box}[0]", f"{line}.no": f"c{box}[1]"}


def boxes():
    """{form: {page: {key: n or "c1_2[0]"}}}; a number n is text box f<page>_<n>."""
    out = {
        "1040sc": {
            1: {"A": 3, "B": 4, "C": 5, "D": 6, "E.street": 7, "E.apt": 8, "E.city": 9, "E.state": 10, "E.zip": 11,
                "F.cash": "c1_1[0]", "F.accrual": "c1_1[1]", "F.other": "c1_1[2]", "F.specify": 12,
                **_yes_no("G", "1_2"), "H": "c1_3[0]", **_yes_no("I", "1_4"), **_yes_no("J", "1_5"),
                "1.statutory": "c1_6[0]", "30.home_sqft": 48, "30.business_sqft": 49,
                "32a": "c1_7[0]", "32b": "c1_7[1]"},
            2: {"33a": "c2_1[0]", "33b": "c2_2[0]", "33c": "c2_3[0]", **_yes_no("34", "2_4"),
                "43.month": 9, "43.day": 10, "43.year": 11, "44a": 12, "44b": 13, "44c": 14,
                **_yes_no("45", "2_5"), **_yes_no("46", "2_6"), **_yes_no("47a", "2_7"), **_yes_no("47b", "2_8"),
                **{f"48.{n + 1}.text": 15 + 2 * n for n in range(9)},
                **{f"48.{n + 1}.amount": 16 + 2 * n for n in range(9)}}},
        "1040sb": {1: {**{f"1.{n + 1}.payer": 3 + 2 * n for n in range(14)},
                       **{f"1.{n + 1}.amount": 4 + 2 * n for n in range(14)},
                       **{f"5.{n + 1}.payer": 34 + 2 * n for n in range(15)},
                       **{f"5.{n + 1}.amount": 35 + 2 * n for n in range(15)},
                       **_yes_no("7a", "1_1"), **_yes_no("7a.fincen", "1_2"), "7b.1": 65, "7b.2": 66,
                       **_yes_no("8", "1_3")}},
        "1040sf": {1: {"A": 3, "B": 4, "D": 5, "C.cash": "c1_1[0]", "C.accrual": "c1_1[1]", **_yes_no("E", "1_2"),
                       **_yes_no("F", "1_3"), **_yes_no("G", "1_4"), "6c": "c1_5[0]",
                       **{f"32{x}.text": 48 + 2 * n for n, x in enumerate("abcdef")},
                       "36a": "c1_6[0]", "36b": "c1_6[1]"}},
        "4835": {1: {"ein": 3, **_yes_no("A", "1_1"), **{f"30{x}.text": 42 + 2 * n for n, x in enumerate("abcdefg")}}},
        "8824": {1: {"1": 3, "2": 4, **_yes_no("7", "1_1")}, 2: {"w_name": 1, "w_ssn": 2}},
        "2441": {1: {"A": "c1_1[0]", "B": "c1_2[0]", "1.more": "c1_3[0]", "2.more": "c1_7[0]",
                     **{f"1a.{n}": 2 + n for n in (1, 2, 3)}, **{f"1b.{n}": 5 + n for n in (1, 2, 3)},
                     **{f"1c.{n}": 8 + n for n in (1, 2, 3)}, **{f"1e.{n}": 11 + n for n in (1, 2, 3)},
                     **{k: v for n in (1, 2, 3) for k, v in _yes_no(f"1d.{n}", f"1_{3 + n}").items()},
                     **{f"2.{n}.{k}": 15 + 4 * (n - 1) + i for n in (1, 2, 3)
                        for i, k in enumerate(("first", "last", "ssn", "amount"))},
                     **{f"2.{n}.disabled": f"c1_{7 + n}[0]" for n in (1, 2, 3)}}},
        "8889": {1: {"1.self": "c1_1[0]", "1.family": "c1_1[1]", "17a": "c1_2[0]"}},
        "8829": {1: {"6": 8, **{f"{line}.b": box for line, box in
                                zip((9, 10, 11, 12, 16, 17, 18, 19, 20, 21, 22, 23),
                                    (12, 14, 16, 18, 23, 25, 27, 29, 31, 33, 35, 37))}}},
        "8839": {1: {**{f"1.{n}.{k}": 3 + 4 * (n - 1) + i for n in (1, 2, 3)
                        for i, k in enumerate(("first", "last", "birth_year", "ssn"))},
                     **{f"1.{n}.{k}": f"c1_{4 * (n - 1) + i}[0]" for n in (1, 2, 3)
                        for i, k in enumerate(("disabled", "special_needs", "foreign", "final"), 1)},
                     "2": 15, "2.2": 16, "2.3": 17, "3": 18, "3.2": 19, "3.3": 20, "4.2": 22, "4.3": 23,
                     "5.2": 25, "5.3": 26, "6.2": 28, "6.3": 29, "9.whole": 32, "9.decimals": 33,
                     "10.2": 35, "10.3": 36, "11a.2": 38, "11a.3": 39, "11b.2": 41, "11b.3": 42,
                     "3.no": "c1_13[0]", "3.yes": "c1_13[1]", "8.no": "c1_14[0]", "8.yes": "c1_14[1]"}},
    }
    e = {**_yes_no("A", "1_1"), **_yes_no("B", "1_2"), "1b.other": 27, "19.text": 82}
    for n, prop in enumerate("ABC"):
        e.update({f"1a.{prop}.{k}": 3 + 5 * n + i for i, k in enumerate(("street", "apt", "city", "state", "zip"))})
        e.update({f"1b.{prop}": 18 + n, f"2.{prop}.rental_days": 21 + 2 * n, f"2.{prop}.personal_days": 22 + 2 * n,
                  f"2.{prop}.qjv": f"c1_{3 + n}[0]"})
    lines = ("3", "4", "5", "6", "7", "8", "9", "10", "11", "12", None, "13a", "13b", "14", "15", "16", "17", "18")
    for n, line in enumerate(lines):
        if line:
            e.update({f"{line}.B": 29 + 3 * n, f"{line}.C": 30 + 3 * n})
    for line, first in (("19", 84), ("20", 87), ("21", 90), ("22", 93)):
        e.update({f"{line}.B": first, f"{line}.C": first + 1})
    out["1040se"] = {1: e}
    return out


def extend(form, pages, data):
    """Return ``data`` with the extra keys; stop on a box the inventory does not have exactly once."""
    mapped = dict(data["mapped"])
    for page, keys in pages.items():
        leaves = {}
        for item in data["inventory"]:
            if item["page"] == page:
                leaves.setdefault(item["field"].rsplit(".", 1)[-1], []).append(item["field"])
        for key, box in keys.items():
            names = (box,) if isinstance(box, str) else (f"f{page}_{box}[0]", f"f{page}_{box:02d}[0]")
            found = next((leaves[n] for n in names if n in leaves), [])
            if len(found) != 1:
                raise SystemExit(f"{form} page {page} {key}: {box} matches {len(found)} boxes")
            full = f"p{page}:{key}"
            if mapped.get(full, found[0]) != found[0]:
                raise SystemExit(f"{form} {full} is already mapped to {mapped[full]}")
            for old in [k for k, v in mapped.items() if v == found[0] and k != full]:
                if not re.fullmatch(r"p\d:w\d+", old):       # only a positional name may give way
                    raise SystemExit(f"{form} {full}: the box is already {old}")
                del mapped[old]
            mapped[full] = found[0]
    review = dict(data["review"])
    if NOTE not in str(review.get("note", "")):
        review["note"] = f"{review.get('note', '')} {NOTE}".strip()
    return {**data, "mapped": dict(sorted(mapped.items())), "review": review}


def main(argv):
    extra, stale = boxes(), []
    for form in sorted(set(NAMED) | set(extra)):
        pages = {n: dict(keys) for n, keys in extra.get(form, {}).items()}
        pages.setdefault(1, {}).update({"w_name": 1, "w_ssn": 2} if form != "8863" else {"w_name": 1})
        path = MAPS / f"{form}-2026.json"
        text = path.read_text(encoding="utf-8")
        data = json.loads(text)
        new = extend(form, pages, data)
        if new != data:
            stale.append(form)
            if "--check" not in argv:
                indent = 1 if text.startswith("{\n \"") else 2 if text.startswith("{\n  ") else None
                path.write_text(json.dumps(new, indent=indent, ensure_ascii=False) + ("\n" if text.endswith("\n") else ""),
                                encoding="utf-8", newline="\n")
    if stale and "--check" in argv:
        print("stale: " + ", ".join(stale))
        return 1
    print(f"updated: {', '.join(stale) or 'nothing'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
