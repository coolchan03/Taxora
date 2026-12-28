"""Partial single-property review print. Never submit a marked draft."""
from io import BytesIO
from .expanded_review import check
from .reference_files import reference_path
from .money import money, amount


def render(report):
    from pypdf import PdfReader, PdfWriter, Transformation
    from .print_set import text_page
    from .pdf_fill import fill_form
    check(report.get("status") == "review" and "federal" in report, "Unblocked individual review")
    trace = report["federal"]["trace"].get("schedule_e", {})
    inputs = trace.get("property_inputs", [])
    check(len(inputs) == 1, "Exactly one rental property for the reviewed map")
    row = inputs[0]
    expenses = row["expenses"]
    check(not money(expenses.get("19",0)), "Line 19 requires a description")
    part = trace["part1"]
    totals = part["properties"][0]
    values = {(1,"3"):amount(money(row["rents"]))}
    for line, value in expenses.items():
        if money(value):
            values[1,line] = amount(money(value))
    for line in ("20","21","22"):
        if totals["line"+line] is not None:
            values[1,line] = totals["line"+line]
    for line in ("23a","23b","24","25","26"):
        values[1,line] = part["line"+line]
    for dest, source in (("23c","12"),("23d","18"),("23e","20")):
        values[1,dest] = values.get((1,source),"0.00")
    for key,value in trace["summary"].items():
        values[2,key[4:]] = value
    check(all(len(value)<=12 for value in values.values()), "Amount width")
    path = reference_path("federal","irs","2025","f1040se--2025.pdf")
    data = fill_form("1040se",2025,path,values)
    writer = PdfWriter()
    writer.add_page(text_page(["DRAFT - NOT FOR FILING", "2025 Schedule E amounts for one property",
        "Review property A, expense amounts, allowed losses and totals.",
        "Identity, activity details, checkboxes and pass-through rows are omitted.",
        "Consult the source workpapers before using any amount."]))
    for page in PdfReader(BytesIO(data)).pages:
        page = writer.add_page(page)
        stamp = text_page(["DRAFT - NOT FOR FILING / PARTIAL AMOUNTS"])
        page.merge_transformed_page(stamp, Transformation().translate(0,55))
    buf = BytesIO()
    writer.write(buf)
    return buf.getvalue()
