"""Form 8813, Partnership Withholding Tax Payment Voucher (Section 1446), for 2025 payments.

Source: Form 8813 (Rev. December 2008), irs.gov/pub/irs-prior/f8813--2008.pdf (sha256
6f803f18edc01170f03536c68b8073a6047d3e5b4d23e612e7afdc4245a1fb7f, read 2026-12-24). irs-prior has no
revision between December 2008 and the current Rev. December 2026 (tried 2009-2025), so the 2008 revision
is the voucher in use for 2025 tax years. The Rev. December 2026 voucher has the same entries (compared
2026-12-24): the tax year (calendar year, or beginning and ending dates), 1 the partnership's U.S. EIN,
2 the amount of this payment, 3 the partnership's name and address, and "If you have applied the provisions
of Regulations section 1.1446-6, attach all required Forms 8804-C and computations".

One voucher goes with each payment; the payments come from the installment schedule
(`taxora/form1446_installments.py`), one voucher for each installment with an amount paid.
"""
import calendar
import datetime
import re

from .individual_payroll import guided

SOURCE = "Form 8813 (Rev. December 2008), the revision in use for 2025"
EIN = re.compile(r"\d{2}-\d{7}\Z")


def _text(value, label):
    if type(value) is not str or not value.strip():
        raise guided("Form 8813", label, f"Form 8813 needs the partnership's {label}.", f"Enter the {label}.")
    return value.strip()


def vouchers(installments, *, ein, name, address, tax_year, year_start_month, applied_1446_6,
             forms_8804c_attached):
    """Return one Form 8813 voucher for each installment payment (installments: the calculate() result)."""
    if type(ein) is not str or not EIN.fullmatch(ein):
        raise guided("Form 8813", "1", "Line 1 is the partnership's U.S. EIN, like 12-3456789.",
                     "Enter the partnership's EIN as NN-NNNNNNN.")
    name, address = _text(name, "name"), _text(address, "address")
    if type(tax_year) is not int or type(year_start_month) is not int or not 1 <= year_start_month <= 12:
        raise guided("Form 8813", "Tax year", "Give the tax year and the month it starts.",
                     "Enter tax_year as a year and year_start_month as 1 to 12.")
    if type(applied_1446_6) is not bool or type(forms_8804c_attached) is not bool:
        raise guided("Form 8813", "1.1446-6", "Say whether Regulations section 1.1446-6 was applied and whether "
                     "the Forms 8804-C are attached.", "Set applied_1446_6 and forms_8804c_attached to true or false.")
    if applied_1446_6 and not forms_8804c_attached:
        raise guided("Form 8813", "1.1446-6",
            "Regulations section 1.1446-6 was applied, so the voucher needs all required Forms 8804-C and "
            "computations attached.", "Attach the Forms 8804-C and computations, then set forms_8804c_attached.")
    if year_start_month == 1:
        period = {"calendar_year": tax_year}
    else:
        end_year = tax_year + 1
        end_month = year_start_month - 1
        period = {"beginning": datetime.date(tax_year, year_start_month, 1).isoformat(),
                  "ending": datetime.date(end_year, end_month, calendar.monthrange(end_year, end_month)[1]).isoformat()}
    out = []
    for inst in installments["installments"]:
        if inst["paid"] in ("0.00", "0"):
            continue
        out.append({"installment": inst["number"], "due": inst["due"], "tax_year": period, "1": ein,
                    "2": inst["paid"], "3": {"name": name, "address": address},
                    "attach_8804c": applied_1446_6})
    if not out:
        raise guided("Form 8813", "2", "No installment payment was made, so there is no voucher to prepare.",
                     "Enter the payments in the installment workpaper.")
    return {"vouchers": out, "source": SOURCE}
