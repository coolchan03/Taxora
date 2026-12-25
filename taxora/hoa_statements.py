"""2025 i1120h--2025.pdf pp. 6-7, lines 7 and 15. Amounts are reviewed tax amounts."""
from decimal import Decimal
from textwrap import wrap

from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from .money import money
from .diagnostics import refuse


LINES = {"7": ("other_income", "Other income"), "15": ("other_deductions", "Other deductions")}


def reconcile(inputs, statements):
    if statements is None:
        statements = {}
    if not isinstance(statements, dict) or statements.keys() - LINES.keys():
        raise refuse('Hoa Statements', 'n/a', "Expected HOA statements keyed by 7 or 15.", "Expected HOA statements keyed by 7 or 15.")
    checked = {}
    for line, (key, _) in LINES.items():
        expected = money(inputs[key])
        if line not in statements and not expected:
            continue
        rows = statements.get(line)
        if not isinstance(rows, list) or not rows:
            raise refuse('Hoa Statements', 'see message', f"Provide the line {line} statement by type and amount.", f"Provide the line {line} statement by type and amount.")
        entries = []
        for row in rows:
            if not isinstance(row, dict) or set(row) != {"type", "amount"}:
                raise refuse('Hoa Statements', 'see message', f"Each line {line} entry requires type and amount.", f"Each line {line} entry requires type and amount.")
            label = row["type"]
            value = money(row["amount"])
            if not isinstance(label, str) or not label.strip() or not label.isprintable() or value < 0:
                raise refuse('Hoa Statements', 'see message', f"Invalid line {line} description or amount.", f"Invalid line {line} description or amount.")
            entries.append((label.strip(), value))
        if sum((v for _, v in entries), Decimal(0)) != expected:
            raise refuse('Hoa Statements', 'see message', f"Statement total does not match line {line}.", f"Statement total does not match line {line}.")
        checked[key] = entries
    return checked


def append_statements(writer, identity, checked):
    for line, (key, title) in LINES.items():
        if key not in checked:
            continue
        body = []
        total = Decimal(0)
        for label, value in checked[key]:
            parts = wrap(label, 62)
            body.extend(parts[:-1])
            body.append(f"{parts[-1]:62} {value:>21.2f}")
            total += value
        if len(f"{total:.2f}") > 21:
            raise refuse('Hoa Statements', 'n/a', "Statement total exceeds printable width.", "Statement total exceeds printable width.")
        body.append(f"{'Total':62} {total:>21.2f}")
        append_table(writer, identity, f"Line {line} - {title}", f"{'Type':62} {'Amount':>21}", body)


def append_table(writer, identity, title, columns, body):
    font = DictionaryObject({NameObject(k): NameObject(v) for k, v in
                             [("/Type", "/Font"), ("/Subtype", "/Type1"), ("/BaseFont", "/Courier"),
                              ("/Encoding", "/WinAnsiEncoding")]})
    header = wrap(f"{identity['name']}   EIN {identity['ein']}", 84)
    capacity = 44 - len(header)
    if capacity < 2:
        raise refuse('Hoa Statements', 'n/a', "Association identity exceeds printable space.", "Association identity exceeds printable space.")
    for start in range(0, len(body), capacity):
        page = writer.add_blank_page(width=612, height=792)
        page[NameObject("/Resources")] = DictionaryObject({
            NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})})
        rows = ["DRAFT - NOT FOR FILING    2025 Form 1120-H", *header,
                f"{title}    Statement page {start // capacity + 1}",
                columns, "-" * 84, *body[start:start + capacity]]
        # Hex strings keep user descriptions separate from PDF operators.
        commands = ["BT /F1 10 Tf 14 TL 50 742 Td"]
        for text in rows:
            commands.append(f"<{text.encode('cp1252').hex()}> Tj T*")
        stream = DecodedStreamObject()
        stream.set_data(("\n".join(commands) + "\nET").encode("ascii"))
        page.replace_contents(stream)
