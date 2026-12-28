"""2025 issuer control totals and owner-only Schedule K-1 review statements."""
from decimal import Decimal
from io import BytesIO
from textwrap import wrap

from .diagnostics import refuse
from .money import money
from .partnership_workpapers import allocate
from .scorp_allocation import calculate
from .linked_k1 import _box


def check(ok, location, problem):
    if not ok:
        raise refuse("Schedule K-1", location, problem, "Reconcile issuer allocations and recipient records before continuing.")


def review_issuer(data, expected_digest):
    check(set(data) == {"form","tax_year","allocation"} and data["tax_year"] == 2025
          and type(data["tax_year"]) is int and data["form"] in ("1065","1120S"), "Scope",
          "Supply a 2025 partnership or S corporation allocation.")
    form, allocation = data["form"], data["allocation"]
    check(type(allocation) is dict and allocation.get("tax_year") == 2025 and expected_digest,
          "Review", "A reviewed 2025 allocation and its independent digest are required.")
    r = (allocate if form == "1065" else calculate)(allocation, expected_digest)
    check(r["component_reconciled"], "Schedule K", "Issuer controls differ from the allocation.")
    boxes = r["schedule_k_candidates"]
    owners, totals = {}, dict.fromkeys(boxes, Decimal("0.00"))
    for owner, record in r["owners"].items():
        check(record.get("box_candidates") is not None and set(record["box_candidates"]) == set(boxes),
              owner, "Incomplete owner box set.")
        lines = []
        for key, value in record["box_candidates"].items():
            totals[key] += money(value)
            lines.append({"box":_box(form,key), "amount":value, "source":allocation["schedule_k"][key]["source_id"]})
        owners[owner] = {"fraction":record["allocation_fraction"], "lines":lines}
    tie = {}
    for key, total in totals.items():
        control = money(boxes[key])
        check(total == control, key, "Owner amounts do not sum to Schedule K.")
        tie[_box(form,key)] = {"schedule_k":boxes[key], "owner_total":format(total,".2f"), "difference":"0.00"}
    return {"form":form, "tax_year":2025, "issuer":r["client_id"], "return_id":r["return_id"],
            "revision_id":r["revision_id"], "input_digest":r["input_digest"], "owners":owners,
            "box_controls":tie, "diagnostics":r["diagnostics"], "unhandled_items":r["unhandled_items"],
            "status":"blocked" if r["unhandled_items"] else "review",
            "can_finalize":False,"can_file":False,"can_efile":False}


def statement(data, expected_digest, owner):
    """Recompute rather than printing unchecked JSON. No roster or other owners' amounts."""
    from pypdf import PdfWriter
    from .print_set import text_page
    report = review_issuer(data, expected_digest)
    check(owner in report["owners"], "Owner", "Unknown owner.")
    item = report["owners"][owner]
    title = f'2025 {report["form"]} K-1 WORKPAPER - NOT FOR FILING'
    lines = [f'Issuer {report["issuer"]}', f'Owner {owner}', f'Revision {report["revision_id"]}',
             f'Allocation fraction {item["fraction"]}', "Review all limitations and separately stated items.",
             "Internal amounts only. This is not an official Schedule K-1."]
    if report["unhandled_items"]:
        lines.append("BLOCKED - additional issuer items require separate treatment.")
    for row in item["lines"]:
        lines.append(f'Box {row["box"]}    {row["amount"]}    Source {row["source"]}')
    chunks = [s for line in lines for s in wrap(line,67)]
    writer = PdfWriter()
    for i in range(0,len(chunks),31):
        writer.add_page(text_page([title, f'Page {1+i//31}', *chunks[i:i+31]]))
    buf = BytesIO()
    writer.write(buf)
    return buf.getvalue()
