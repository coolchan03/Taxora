"""Official 2025 Schedule K-2 page 9 and Schedule K-3 page 10 (Part IV) filled from k2_part4 results.

Only the Part IV page is returned: the other pages of Schedules K-2/K-3 are not filled here, so a full
schedule with blank parts is never produced. The field maps (data/pdf_field_maps/1065sk2-2025.json and
1065sk3-2025.json) were checked on rendered output. Amounts print as entered or figured, two decimals.
"""
from io import BytesIO
from pathlib import Path

from pypdf import PdfReader, PdfWriter

from .individual_payroll import WorkpaperError, guided
from .pdf_fill import fill_form

SECTION1 = ("1", "2a", "2b", "2c", "3a", "3b", "4", "5", "6", "7", "8")


def _values(page, part):
    """{(page, key): text} for one K-2 Part IV result or one partner's K-3 share."""
    s1 = part.get("section1", part)
    s2 = part.get("section2", part)
    s3 = part.get("section3", part)
    out = {(page, line): f"{s1[line]:.2f}" for line in SECTION1}
    for line in ("9", "10", "11", "12"):
        out.update({(page, f"{line}.{c}"): f"{v:.2f}" for c, v in s2[line].items()})
    for line in ("13A", "13B", "13C", "14A", "14B", "14C", "14D", "14E", "14F"):
        out.update({(page, f"{line[:2]}.{line[2]}.{c}"): f"{v:.2f}" for c, v in s3[line].items()})
    for line in ("15A", "15B", "15C"):
        stem = f"{line[:2]}.{line[2]}"
        out[(page, f"{stem}.sic")] = s3[line]["sic"]
        out.update({(page, f"{stem}.{c}"): f"{s3[line][c]:.2f}" for c in "abc"})
    for line in ("16A", "16B", "16C"):
        stem = f"{line[:2]}.{line[2]}"
        out[(page, f"{stem}.sic")] = s3[line]["sic"]
        out[(page, stem)] = f"{s3[line]['amount']:.2f}"
    return out


def _page(form, template_dir, page, values):
    filled = fill_form(form, 2025, Path(template_dir) / f"f{form}--2025.pdf", values)
    writer = PdfWriter()
    writer.add_page(PdfReader(BytesIO(filled)).pages[page - 1])
    out = BytesIO()
    writer.write(out)
    return out.getvalue()


def _identity(**fields):
    for label, value in fields.items():
        if type(value) is not str or not value.strip():
            raise guided("Schedules K-2 and K-3 (Form 1065)", "Part IV print",
                f"Schedule K-2/K-3 Part IV needs the {label.replace('_', ' ')}.",
                'Enter the value named in the message before printing Part IV.')


def k2_page(k2, template_dir, *, name, ein):
    """k2: the "k2" result of k2_part4.schedules_k3 (or k2_part4.build). Returns PDF bytes (page 9)."""
    _identity(partnership_name=name, partnership_EIN=ein)
    return _page("1065sk2", template_dir, 9, {**_values(9, k2), (9, "name"): name, (9, "ein"): ein})


def k3_page(partner, template_dir, *, name, ein, partner_name, partner_tin):
    """partner: one entry of the "k3" result of k2_part4.schedules_k3. Returns PDF bytes (page 10)."""
    _identity(partnership_name=name, partnership_EIN=ein, partner_name=partner_name, partner_TIN=partner_tin)
    values = {**_values(10, partner), (10, "name"): name, (10, "ein"): ein,
              (10, "name.partner"): partner_name, (10, "ssn"): partner_tin}
    return _page("1065sk3", template_dir, 10, values)
