"""2025 Form 3800 for direct current-year nonpassive credits on Form 1120-H."""
from hashlib import sha256
from io import BytesIO
from pypdf import PdfReader, PdfWriter

from .form3800 import form3800_limit, form3800_bcd
from .form3800_part3_carryforward import FORM_SOURCE, part_iii_detail
from .money import money


# f3800--2025.pdf pp. 3–4. Preserve reserved and excluded row positions.
ROWS = {
    "1d": (3, "3468"), "1v": (21, "3468"), "4a": (1, "3468"),
    "1b": (1, "7207"), "1c": (2, "6765"), "1e": (4, "8826"), "1f": (5, "8835"),
    "1g": (6, "7210"), "1h": (7, "8820"), "1i": (8, "8874"), "1j": (9, "8881"),
    "1k": (10, "8882"), "1l": (11, "8864"), "1m": (12, "8896"), "1n": (13, "8906"),
    "1p": (15, "8908"), "1q": (16, "7218"), "1s": (18, "8911"), "1t": (19, "8830"),
    "1u": (20, "7213"), "1w": (22, "8932"), "1x": (23, "8933"), "1y": (24, "8936"),
    "1aa": (26, "8936"), "1bb": (27, "8904"), "1cc": (28, "7213"), "1dd": (29, "8881"),
    "1ee": (30, "8881"), "1ff": (31, "8864"), "1gg": (32, "7211"), "3": (0, "8844"),
    "4b": (2, "5884"), "4c": (3, "6478"), "4d": (4, "8586"), "4e": (5, "8835"),
    "4f": (6, "8846"), "4g": (7, "8900"), "4h": (8, "8941"), "4i": (9, "6765"),
    "4j": (10, "8994"),
}


INVESTMENT_ELECTIONS = {"1d", "1v", "4a"}  # Sections 48C, 48E and 48.


def _facility_pages(facilities):
    """f3800--2025.pdf p. 8. Match each upper row to its lower half."""
    pages = []
    count = 0
    for line, entries in facilities.items():
        if len(entries) == 1:
            continue
        for registration, amount, applied in entries:
            index = count % 15
            if index == 0:
                pages.append({})
            upper, lower = index * 10, 150 + index * 8
            pages[-1].update({upper + 1: line, upper + 2: registration, upper + 9: amount,
                              lower + 2: amount, lower + 3: amount, lower + 4: 0,
                              lower + 5: 0, lower + 6: applied, lower + 7: amount - applied,
                              lower + 8: 0})
            count += 1
    return pages


def compute(rows, regular_tax, foreign_credit, claimed, *, elective_payment=0):
    """i3800--2025.pdf pp. 6–10. Reconcile reviewed column (i) by credit class."""
    if not isinstance(rows, list) or not rows:
        raise ValueError("Enter reviewed Form 3800 Part III credits.")
    items = []
    seen = set()
    registrations = set()
    facilities = {}
    for row in rows:
        if (not isinstance(row, dict) or row.get("reviewed") is not True or type(row.get("line")) is not str
                or row["line"] not in ROWS):
            raise ValueError("Use reviewed entries for supported Form 3800 Part III lines.")
        election = row["line"] in INVESTMENT_ELECTIONS
        if not election and row["line"] in seen:
            raise ValueError("Combine non-election credits for each Form 3800 Part III line.")
        required = {"line", "amount", "applied", "reviewed"}
        if election:
            required.add("registration")
        if set(row) != required:
            raise ValueError("Section 48, 48C and 48E elections require a Form 3468 registration number.")
        registration = row.get("registration")
        if election:
            if (not isinstance(registration, str) or not registration.isascii()
                    or not registration.isalnum() or len(registration) != 12
                    or registration.upper() in registrations):
                raise ValueError("Check the unique registration number from each Form 3468.")
            registrations.add(registration.upper())
        seen.add(row["line"])
        amount, applied = money(row["amount"]), money(row["applied"])
        if amount <= 0:
            raise ValueError("Enter a positive Form 3800 credit.")
        if not 0 <= applied <= amount:
            raise ValueError("Applied credit cannot exceed the credit for that facility or line.")
        if election:
            facilities.setdefault(row["line"], []).append((registration, amount, applied))
        items.append(dict(line=row["line"], nonpassive=amount, applied=applied, passive=0,
                          passive_allowed=0, passive_transfer=0, nonpassive_transfer=0,
                          registration_number=registration, epe=amount if election else 0))
    detail = part_iii_detail(items)
    totals = detail["totals"]
    ordinary, zone, specified = (totals[k]["e"] for k in ("2", "3", "5"))
    # Without CAMT, corporate line 11 equals line 12 and line 14 is zero.
    a = form3800_limit(regular_tax=regular_tax, amt=0, tmt=0, ftc=str(foreign_credit),
                       other_10b=0, credits=str(ordinary))
    b = form3800_bcd(line11=a["line11"], line13=a["line13"], line14=0, line17=a["line17"],
                     line25=str(zone), line30=str(specified), line33=0, line34=0, line35=0)
    for group, allowed in (("2", a["line17"]), ("3", b["line26"]), ("5", b["line37"])):
        if totals[group]["i"] != money(allowed):
            raise ValueError(f"Form 3800 Part III line {group} applied credit must total {allowed}.")
    if claimed != money(b["line38"]):
        raise ValueError(f"Form 3800 line 38 ({b['line38']}) must match the business credit on line 21.")
    # 26 CFR 1.6417-2(e)(2)(iii). Column (i) allocations must preserve the aggregate net election.
    total = totals["6"]
    excess = max(0, total["g"] - money(a["line16"]))
    net = min(total["h"], excess)
    if total["j"] != net:
        raise ValueError("Review Form 3800 column (i) allocations against the aggregate net election.")
    if money(elective_payment) != net:
        raise ValueError(f"Form 3800 Part III line 6(j) ({net:.2f}) must match Form 1120-H line 23f.")
    first = {4: ordinary, 9: ordinary, 10: regular_tax, 11: 0, 12: regular_tax, 13: foreign_credit,
             15: foreign_credit, 16: a["line11"], 21: a["line16"], 22: a["line17"]}
    if money(a["line11"]):
        first.update({17: a["line12"], 18: a["line13"], 19: 0, 20: a["line15"]})
    second = {int(key[4:]) - 17: value for key, value in b.items() if zone or int(key[4:]) >= 26}
    if zone:
        second.update({5: zone, 8: zone})
    second[13] = specified
    pages = [first, second, {}, {}]
    summary = {"2": 36, "3": 0, "5": 15, "6": 16}
    for line, values in {**detail["lines"], **totals}.items():
        index = summary[line] if line in summary else ROWS[line][0]
        page = 2 if line.startswith("1") or line == "2" else 3
        if values["e"]:
            for offset, column in ((5, "e"), (7, "g"), (9, "i")):
                pages[page][10 * index + offset] = values[column]
            if values["h"]:
                pages[page][10 * index + 8] = values["h"]
                pages[page][10 * index + 10] = values["j"]
                if line in INVESTMENT_ELECTIONS:
                    # i3800--2025.pdf p. 9: use the first listed registration, not sorted order.
                    entries = facilities[line]
                    pages[page][10 * index + 2] = entries[0][0]
                    if len(entries) > 1:
                        pages[page][10 * index + 1] = len(entries)
    extra = _facility_pages(facilities)
    if extra:
        pages.extend([{}, {}, {}, *extra])
    unused = total["g"] - total["i"] - net
    return pages, sorted({f"Form {ROWS[line][1]}" for line in seen}), unused


def append_pdf(writer, root, identity, pages):
    source = (root / "f3800--2025.pdf").read_bytes()
    if sha256(source).hexdigest() != FORM_SOURCE["sha256"]:
        raise ValueError("Unexpected 2025 Form 3800 template.")
    document = PdfWriter(clone_from=PdfReader(BytesIO(source)))
    for number, fields in enumerate(pages[:8], 1):
        if not fields:
            continue
        values = {f"f{number}_{i}[0]": str(value) for i, value in fields.items()}
        if number == 1:
            values.update({"f1_1[0]": identity["name"], "f1_2[0]": identity["ein"],
                           "c1_1[1]": "/2", "c1_2[1]": "/2"})
        document.update_page_form_field_values(document.pages[number - 1], values, auto_regenerate=False)
    buffer = BytesIO()
    document.write(buffer)
    reader = PdfReader(buffer)
    reader.add_form_topname("Form3800")
    writer.append(reader)
    for index, fields in enumerate(pages[8:], 2):
        continuation = PdfWriter()
        continuation.append(PdfReader(BytesIO(source)), pages=[7])
        values = {f"f8_{i}[0]": str(value) for i, value in fields.items()}
        continuation.update_page_form_field_values(continuation.pages[0], values, auto_regenerate=False)
        buffer = BytesIO()
        continuation.write(buffer)
        reader = PdfReader(buffer)
        reader.add_form_topname(f"Form3800PartV{index}")
        writer.append(reader)
