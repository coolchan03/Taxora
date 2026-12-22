"""Payment arithmetic for extension applications: Forms 8868, 8892 and 4768 (current revisions).

Sources (pinned, data/irs-niche-2025-pdf-sha256.json): f8868--2025.pdf (Rev. January 2025: return codes,
lines 3a-3c), f8892.pdf (Rev. December 2024: Part III payment of gift and GST tax) and f4768.pdf (Rev.
February 2020: Part IV lines 1-3).

Only the amounts and form-selection checks are built. Due dates, the Form 5330 Part III, extension
reasons and printing are not.
"""
from decimal import localcontext

from taxora.diagnostics import refuse
from taxora.money import arithmetic_context
from taxora.niche_inputs import ZERO, amount, require_reviewed

SOURCES = {
    "f8868--2025.pdf": "341d9be1d8a0d69ee343e0e818783d22859aa5a9502810ddcf5fecd7cac5a253",
    "f8892.pdf": "fd3d84130be3f9bf53e401ad57c341bc29594c8eb93cd386f6509e37af57a27c",
    "f4768.pdf": "0e6f3fc1d25c957cbd83deb2a3f265bcb25043c71df63590a994fd57a298b862",
}
RETURN_CODES = {"990": "01", "990-EZ": "01", "4720-individual": "03", "990-PF": "04",
                "990-T-401a": "05", "990-T-trust": "06", "990-T-corporation": "07", "1041-A": "08",
                "4720": "09", "5227": "10", "6069": "11", "8870": "12", "990-T-government": "15"}
TAX_CODES = ("990-PF", "990-T-401a", "990-T-trust", "990-T-corporation", "990-T-government", "4720",
             "4720-individual", "6069")
ESTATE_FORMS = ("706", "706-A", "706-NA", "706-QDT")


def form8868(*, return_type, tentative_tax="0", payments="0", reviewed):
    require_reviewed("Form 8868", "3a", reviewed)
    if return_type not in RETURN_CODES:
        raise refuse("Form 8868", "Return Code", "This return cannot be extended on Form 8868 here.",
                     "Use Form 7004 for corporation, partnership and trust income tax returns.")
    tax = amount("Form 8868", "3a", "tentative tax", tentative_tax)
    paid = amount("Form 8868", "3b", "payments and credits", payments)
    if return_type not in TAX_CODES and (tax or paid):
        raise refuse("Form 8868", "3a", "Lines 3a-3c are only for Forms 990-PF, 990-T, 4720 and 6069.",
                     "Remove the amounts.")
    with localcontext(arithmetic_context()):
        due = max(tax - paid, ZERO)
    return {"code": RETURN_CODES[return_type], "3a": tax, "3b": paid, "3c": due, "sources": dict(SOURCES)}


def form8892_payment(*, gift_tax_709="0", gift_tax_709na="0", gst_709="0", gst_709na="0", reviewed):
    require_reviewed("Form 8892", "III", reviewed)
    values = {"2": amount("Form 8892", "2", "gift tax (709)", gift_tax_709),
              "3": amount("Form 8892", "3", "gift tax (709-NA)", gift_tax_709na),
              "4": amount("Form 8892", "4", "GST tax (709)", gst_709),
              "5": amount("Form 8892", "5", "GST tax (709-NA)", gst_709na)}
    with localcontext(arithmetic_context()):
        total = sum(values.values(), ZERO)
    return {**values, "total_payment": total, "voucher_needed": total > ZERO, "sources": dict(SOURCES)}


def form4768_payment(*, form, estimated_tax, cash_shortage="0", reviewed):
    require_reviewed("Form 4768", "1", reviewed)
    if form not in ESTATE_FORMS:
        raise refuse("Form 4768", "Part II", "Form 4768 extends Forms 706, 706-A, 706-NA and 706-QDT only.",
                     "Choose one of those forms.")
    tax = amount("Form 4768", "1", "estimated tax", estimated_tax)
    short = amount("Form 4768", "2", "cash shortage", cash_shortage)
    if short > tax:
        raise refuse("Form 4768", "2", "The cash shortage is more than the estimated tax.", "Correct line 2.")
    with localcontext(arithmetic_context()):
        balance = tax - short
    return {"form": form, "1": tax, "2": short, "3": balance, "part_III_required": short > ZERO,
            "sources": dict(SOURCES)}
