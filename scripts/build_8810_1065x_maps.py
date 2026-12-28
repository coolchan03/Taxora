"""Build the reviewed 2025 Forms 8810 and 1065-X field maps and captions.

The PDFs are the pinned IRS files (f8810--2025.pdf, f1065x--2025.pdf) and were rendered
with scripts/render_map.py and looked at on 2026-12-25 before the review status was set.
Page 2 of Form 1065-X repeats the same three columns (a) original, (b) net change and
(c) correct for every Part II line, so the map uses semantic line.column keys.
"""
import hashlib
import json
from pathlib import Path

import pypdf

ROOT = Path(__file__).resolve().parent.parent
PDFS = ROOT / "references" / "federal" / "irs" / "2025"
MAPS = ROOT / "data" / "pdf_field_maps"
CAPS = ROOT / "data" / "pdf_captions"

P1_1065X = {
    "w1": "For tax year ending (enter month and year)",
    "w2": "Name",
    "w3": "Employer identification number (EIN)",
    "w4": "Number, street, and room or suite no. (If a P.O. box, see instructions.)",
    "w5": "City or town",
    "w6": "State",
    "w7": "ZIP code",
    "w8": "Telephone number (optional)",
    "w9": "Enter name and address used on original return. (If same as above, enter Same.)",
    "w10": "Internal Revenue Service Center where original return was filed. If electronically filed, enter e-filed.",
    "w11": "Partnerships enter the number of Forms 8986 (if subject to BBA) or amended Schedules K-1 being filed with this return",
    "w12": "REMICs enter the number of Forms 8986 (if subject to BBA) or amended Schedules Q being filed with this return",
    "w13": "Audited partnership name",
    "w14": "EIN of audited partnership",
    "w15": "Reviewed year of audited partnership",
    "w16": "Audit control number",
}

CB_1065X = {
    "cb1": "Part I: BBA AAR - go to Section 1",
    "cb2": "Part I: Non-BBA (see instructions) - go to Part II",
    "cb3": "Part I: Partnership-partner modification amended return (filed as part of modification of the IU for an audited BBA partnership) - go to Section 2",
    "cb4": "Section 1 A: Yes (complete and attach Form 8979)",
    "cb5": "Section 1 A: No (go to item B)",
    "cb6": "Section 1 B: Yes (go to item C1)",
    "cb7": "Section 1 B: No (go to item D)",
    "cb8": "Section 1 C1: Yes (go to item D)",
    "cb9": "Section 1 C1: No (go to item C2)",
    "cb10": "Section 1 C2: Yes (go to item D and then answer item E)",
    "cb11": "Section 1 C2: No (go to item E)",
    "cb12": "Section 1 E: Yes (complete and attach Form 8980)",
    "cb13": "Section 1 E: No",
}

P2_1065X = {
    "1": "Ordinary business income (loss)", "2": "Net rental real estate income (loss)",
    "3": "Other net rental income (loss) (see instructions)", "4": "Guaranteed payments", "5": "Interest income",
    "6a": "Ordinary dividends", "6b": "Qualified dividends", "6c": "Dividend equivalents", "7": "Royalties",
    "8": "Net short-term capital gain (loss)", "9a": "Net long-term capital gain (loss)",
    "9b": "Collectibles (28%) gain (loss)", "9c": "Unrecaptured section 1250 gain (see instructions)",
    "10": "Net section 1231 gain (loss)", "11": "Other income (loss) (see instructions)",
    "12": "Section 179 deduction", "13a": "Cash contributions", "13b": "Noncash contributions",
    "13c": "Investment interest expense", "13d": "Section 59(e) expenditures",
    "13e": "Other deductions (see instructions)", "14a": "Net earnings (loss) from self-employment",
    "14b": "Gross farming or fishing income", "14c": "Gross nonfarm income",
    "15a": "Low-income housing credit (section 42(j)(5))", "15b": "Low-income housing credit (other)",
    "15c": "Qualified rehabilitation expenditures (rental real estate)",
    "15d": "Other rental real estate credits (see instructions)", "15e": "Other rental credits (see instructions)",
    "15f": "Other credits (see instructions)",
    "16a": "Attach Schedule K-2 (Form 1065), Partners' Distributive Share Items - International, and check this box to indicate that you are reporting items of international tax relevance",
    "16b": "Check this box if you qualified for an exception to filing Schedule K-2 (Form 1065)",
    "17a": "Post-1986 depreciation adjustment", "17b": "Adjusted gain or loss",
    "17c": "Depletion (other than oil or gas)", "17d": "Oil, gas, and geothermal properties - gross income",
    "17e": "Oil, gas, and geothermal properties - deductions", "17f": "Other AMT items (see instructions)",
    "18a": "Tax-exempt interest income", "18b": "Other tax-exempt income", "18c": "Nondeductible expenses",
    "19a": "Distributions of cash and marketable securities", "19b": "Distributions of other property",
    "20a": "Investment income", "20b": "Investment expenses", "20c": "Other items and amounts (see instructions)",
    "21": "Total foreign taxes paid or accrued",
}

P3_1065X = {
    "1": "Description of item being amended or adjusted (see instructions)",
    "2": "Description of item being amended or adjusted (see instructions)",
    "3": "Description of item being amended or adjusted (see instructions)",
    "4": "Description of item being amended or adjusted (see instructions)",
    "5": "Description of item being amended or adjusted (see instructions)",
    "6": "REMICs ONLY: Tax on net income from prohibited transactions",
    "7": "REMICs ONLY: Tax on net income from foreclosure property",
    "8": "REMICs ONLY: Tax on contributions after the startup day",
    "9": "Total tax",
    "10": "Tax paid with Form 7004",
    "11": "Tax paid with (or after) the filing of the original return",
    "12": "Add lines 10 and 11, column (d)",
    "13": "Overpayment, if any, as shown on original return or as later adjusted",
    "14": "Subtract line 13 from line 12",
    "15": "Tax due. Subtract line 14 from line 9, column (d). For details on how to pay, see instructions",
    "16": "Overpayment. Subtract line 9, column (d), from line 14",
    "IV.1": "Part IV line 1: IU", "IV.2": "Part IV line 2: Total amount due",
    "IV.3": "Part IV line 3: Total payment", "IV.4": "Part IV line 4: Balance due (subtract line 3 from line 2)",
}


def widgets(pdf):
    reader = pypdf.PdfReader(str(pdf))
    out = {}
    for pi, page in enumerate(reader.pages, 1):
        for annot in page.get("/Annots", []) or []:
            w = annot.get_object()
            if w.get("/Subtype") != "/Widget":
                continue
            parts, node = [], w
            while node is not None:
                node = node.get_object()
                if node.get("/T") is not None:
                    parts.append(str(node["/T"]))
                node = node.get("/Parent")
            full = ".".join(reversed(parts))
            x0, y0, x1, y1 = (float(v) for v in w["/Rect"])
            out[full] = {"page": pi, "x": x0, "y": y1, "ft": str(w.get("/FT"))}
    return out


def leaf(full):
    import re
    return re.search(r"(f\d+_\d+|c\d+_\d+)\[\d+\]", full).group(1)


def write(form, pdf, mapped, captions, text_lines, refused, review):
    data = json.loads((MAPS / f"{form}-2025.json").read_text())
    assert hashlib.sha256(pdf.read_bytes()).hexdigest() == data["sha256"]
    data["mapped"] = dict(sorted(mapped.items()))
    data["text_lines"] = sorted(text_lines, key=lambda k: (int(k.split(":")[0][1:]), k.split(":", 1)[1]))
    data["refused"] = refused
    data["review"] = review
    data["method"] = "semantic printed line/column keys from the 2025 PDF widget names and positions (scripts/build_8810_1065x_maps.py)"
    (MAPS / f"{form}-2025.json").write_text(json.dumps(data, indent=1, sort_keys=True) + "\n")
    caps = json.loads((CAPS / f"{form}-2025.captions.json").read_text())
    caps["captions"] = dict(sorted(captions.items()))
    caps["method"] = data["method"]
    (CAPS / f"{form}-2025.captions.json").write_text(json.dumps(caps, indent=1, sort_keys=True, ensure_ascii=False) + "\n")
    print(form, "mapped", len(mapped))


def build_8810():
    pdf = PDFS / "f8810--2025.pdf"
    ws = widgets(pdf)
    by_leaf = {leaf(f): f for f in ws}
    keys = {
        "f1_1": ("w1", "Name"), "f1_2": ("w2", "Employer identification number"),
        "f1_3": ("1a", "Line 1a - Current year income (from Worksheet 2, column (a))"),
        "f1_4": ("1b", "Line 1b - Current year deductions and losses (from Worksheet 2, column (b))"),
        "f1_5": ("1c", "Line 1c - Prior year unallowed losses (from Worksheet 2, column (c))"),
        "f1_6": ("1d", "Line 1d - Combine lines 1a, 1b, and 1c"),
        "f1_7": ("2", "Line 2 - Closely held corporations enter net active income; personal service corporations enter -0-"),
        "f1_8": ("3", "Line 3 - Unallowed passive activity deductions and losses"),
        "f1_9": ("4", "Line 4 - Total deductions and losses allowed"),
        "f1_10": ("5a", "Line 5a - Current year credits (from Worksheet 5, column (a))"),
        "f1_11": ("5b", "Line 5b - Prior year unallowed credits (from Worksheet 5, column (b))"),
        "f1_12": ("6", "Line 6 - Add lines 5a and 5b"),
        "f1_13": ("7", "Line 7 - Tax attributable to net passive income and net active income"),
        "f1_14": ("8", "Line 8 - Unallowed passive activity credit; subtract line 7 from line 6"),
        "f1_15": ("9", "Line 9 - Allowed passive activity credit; subtract line 8 from line 6"),
        "f1_16": ("11", "Line 11 - Name of passive activity disposed of"),
        "f1_17": ("12", "Line 12 - Description of the credit property for which the election is being made"),
        "f1_18": ("12.cont", "Line 12 - Description of the credit property (continued)"),
        "f1_19": ("13", "Line 13 - Amount of unallowed credit that reduced the property's basis"),
        "c1_1": ("cb1", "Line 10 - Election to increase basis of credit property"),
    }
    mapped, captions = {}, {}
    for lf, (key, cap) in keys.items():
        full = by_leaf[lf]
        k = f"p1:{key}"
        mapped[k] = full
        captions[k] = cap
    assert len(mapped) == len(ws), (len(mapped), len(ws))
    write("8810", pdf, mapped, captions, {"p1:11", "p1:12", "p1:12.cont"}, [],
          {"status": "visually_checked", "pages": [1],
           "note": "rendered page looked at 2026-12-25; all fields checked against the printed form"})


def build_1065x():
    pdf = PDFS / "f1065x--2025.pdf"
    ws = widgets(pdf)
    by_leaf = {leaf(f): f for f in ws}
    mapped, captions, text_lines, refused = {}, {}, set(), []

    for n in range(1, 17):
        k = f"p1:w{n}"
        mapped[k] = by_leaf[f"f1_{n}"]
        captions[k] = P1_1065X[f"w{n}"]
    # Check boxes in printed order (top to bottom, left to right).
    checks = sorted((f for f in ws if ws[f]["page"] == 1 and ws[f]["ft"] == "/Btn"),
                    key=lambda f: (round(ws[f]["y"], 1), ws[f]["x"]))
    assert len(checks) == 13, len(checks)
    for n, full in enumerate(checks, 1):
        k = f"p1:cb{n}"
        mapped[k] = full
        captions[k] = CB_1065X[f"cb{n}"]

    cols = {"a": 338.4, "b": 417.6, "c": 496.8}
    for full, info in ws.items():
        if info["page"] != 2:
            continue
        import re
        m = re.search(r"\.Line(\w+)\[0\]\.(f2_\d+)", full)
        if not m:
            continue
        line, fn = m.group(1), m.group(2)
        if line in ("16a", "16b"):
            if info["ft"] == "/Btn":
                k = "p2:cb1" if line == "16a" else "p2:cb2"
                mapped[k] = full
                captions[k] = "Line 16a - check this box for international tax relevance" if line == "16a" else \
                    "Line 16b - check this box for an exception to filing Schedule K-2 (Form 1065)"
            else:
                refused.append({"line": f"p2:{line}.{fn}", "reason": "line takes only the check box; the PDF has unused text widgets"})
            continue
        col = min(cols, key=lambda c: abs(cols[c] - info["x"]))
        k = f"p2:{line}.{col}"
        assert k not in mapped, k
        mapped[k] = full
        heading = {"a": "(a) As originally reported on Schedule K or as previously adjusted",
                   "b": "(b) Net change - increase or (decrease) - explain in Part V",
                   "c": "(c) Correct amount"}[col]
        captions[k] = f"Line {line} {heading} - {P2_1065X[line]}"

    mapped["p2:cb1"] = by_leaf["c2_1"]
    captions["p2:cb1"] = "Line 16a - check this box to indicate international tax relevance (Schedule K-2)"
    mapped["p2:cb2"] = by_leaf["c2_2"]
    captions["p2:cb2"] = "Line 16b - check this box for an exception to filing Schedule K-2 (Form 1065)"

    for n in range(1, 6):
        k = f"p3:{n}.a"
        mapped[k] = by_leaf[f"f3_{4 * (n - 1) + 1}"]
        captions[k] = f"Part III line {n} (a) - {P3_1065X[str(n)]}"
        text_lines.add(k)
        for i, col in enumerate(("b", "c", "d"), 1):
            mapped[f"p3:{n}.{col}"] = by_leaf[f"f3_{4 * (n - 1) + i + 1}"]
            captions[f"p3:{n}.{col}"] = f"Part III line {n} ({col}) - {P3_1065X[str(n)]}"
    for n in range(6, 11):
        for i, col in enumerate(("b", "c", "d")):
            mapped[f"p3:{n}.{col}"] = by_leaf[f"f3_{21 + 3 * (n - 6) + i}"]
            captions[f"p3:{n}.{col}"] = f"Part III line {n} ({col}) - {P3_1065X[str(n)]}"
    for n in range(11, 17):
        k = f"p3:{n}.d"
        mapped[k] = by_leaf[f"f3_{36 + (n - 11)}"]
        captions[k] = f"Part III line {n} (d) - {P3_1065X[str(n)]}"
    for n in range(1, 5):
        k = f"p3:IV.{n}"
        mapped[k] = by_leaf[f"f3_{41 + n}"]
        captions[k] = P3_1065X[f"IV.{n}"]
    tail = {
        "w42": ("f3_46", "Signature date"),
        "w43": ("f3_47", "Sign Here - Title (LLC member, or partner)"),
        "w44": ("f3_48", "Paid Preparer Use Only - Preparer's name"),
        "w45": ("f3_49", "Paid Preparer Use Only - PTIN"),
        "w46": ("f3_50", "Paid Preparer Use Only - Firm's name"),
        "w47": ("f3_51", "Paid Preparer Use Only - Firm's EIN"),
        "w48": ("f3_52", "Paid Preparer Use Only - Firm's address"),
        "w49": ("f3_53", "Paid Preparer Use Only - Phone no"),
    }
    for key, (lf, cap) in tail.items():
        k = f"p3:{key}"
        mapped[k] = by_leaf[lf]
        captions[k] = cap
    mapped["p3:cb1"] = by_leaf["c3_1"]
    captions["p3:cb1"] = "Paid Preparer Use Only - Check if self-employed"
    mapped["p4:w1"] = by_leaf["f4_1"]
    captions["p4:w1"] = "Part V Explanations - Enter the Part II or Part III line number and give the reason for each change"

    expected = {f for f in ws if not (ws[f]["page"] == 2 and "f2_" in f and
                                      (".Line16a[" in f or ".Line16b[" in f) and ws[f]["ft"] == "/Tx")}
    assert set(mapped.values()) == expected, (set(expected) - set(mapped.values()), set(mapped.values()) - expected)
    write("1065x", pdf, mapped, captions, text_lines, refused,
          {"status": "visually_checked", "pages": [1, 2, 3, 4],
           "note": "rendered pages looked at 2026-12-25; Part II columns and Part III rows checked against the printed form"})


if __name__ == "__main__":
    build_8810()
    build_1065x()
