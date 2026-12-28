"""Combine independently reviewed 2025 Form 1120 page 1 and book controls."""
from decimal import Decimal
from .corporate_workpapers import calculate
from .form1120_chain import PAGE_ROWS, compute, settle_page
from .individual_payroll import digest
from .money import money
from .diagnostics import refuse


def _error(message):
    return refuse("Form 1120", "Book review", message, "Reconcile the source data with the reviewed page and book controls.")

IDENTITY = ("client_id", "return_id", "revision_id")
FIELDS = {"1a":"gross_receipts", "1b":"returns_allowances", "2":"cost_of_goods_sold",
          **{str(line):name for line,name in PAGE_ROWS.items()}}
EXTRA = {"payments", "estimated_tax_penalty", "credit_to_next_year", "special_deductions", "nol_deduction", "nol_history",
         "pre2018_nol_carryover", "post2017_nol_carryover", "schedule_j_inputs",
         "schedule_c_inputs", "form8993_inputs", "section1062_installment"}


def _post(entries, page):
    """Reviewed tax-basis allocations only. An omitted line is never inferred to be zero."""
    if type(entries) is not list or not entries:
        raise _error("Supply reviewed tax allocations, including explicit zero lines.")
    seen, sums, trace = set(), {}, {}
    for row in entries:
        if type(row) is not dict or set(row) != {"id","source","line","amount","reviewed"}:
            raise _error("Each allocation needs id, source, line, amount and reviewed.")
        if any(type(row[k]) is not str or not row[k].strip() for k in ("id","source","line")):
            raise _error("Supply a source, allocation ID and line.")
        key, line = row["id"].strip(), row["line"]
        if row["reviewed"] is not True or key in seen or line not in FIELDS:
            raise _error(f"Unreviewed, duplicate or unsupported allocation {key}.")
        seen.add(key)
        amount = money(row["amount"])
        if amount < 0 and line not in ("6","7","9","10"):
            raise _error(f"Check the sign of allocation {key} on line {line}.")
        sums[line] = sums.get(line, Decimal("0.00")) + amount
        trace.setdefault(line, []).append({"id":key,"source":row["source"],"amount":amount})
    missing = FIELDS.keys() - sums.keys()
    if missing:
        raise _error("Missing page-one controls for " + ", ".join(sorted(missing)))
    for line, name in FIELDS.items():
        if name in page and money(page[name]) != sums[line]:
            raise _error(f"Reconcile {name} to the reviewed allocations on line {line}.")
        page[name] = format(sums[line], ".2f")
    return trace


def review_corporation(request, expected_digest):
    required = {"form","tax_year","page","books","books_digest",*IDENTITY}
    if (set(request) - {"allocations","form_2220"} != required or request["form"] != "1120"
            or type(request["tax_year"]) is not int or request["tax_year"] != 2025):
        raise _error("Expected one 2025 Form 1120 book and page-one review.")
    if not expected_digest or digest(request) != expected_digest:
        raise _error("Supply the independently recorded review digest for this exact corporate request.")
    books = request["books"]
    if type(books) is not dict or any(books.get(k) != request[k] for k in IDENTITY):
        raise _error("Books and return must match by client, return and revision.")
    result = calculate(books, request["books_digest"])
    data = request["page"]
    if type(data) is not dict or set(data) - EXTRA - set(FIELDS.values()):
        raise _error("Unknown page-one field. Check the Form 1120 inputs.")
    page = dict(data)
    trace = _post(request["allocations"], page) if "allocations" in request else {}
    if set(FIELDS.values()) - page.keys():
        raise _error("Supply each page-one amount, including zeros.")
    if "nol_history" not in page and not {"pre2018_nol_carryover","post2017_nol_carryover"} <= page.keys():
        raise _error("Supply reviewed NOL history or both reviewed opening balances.")
    if "nol_history" in page and page["nol_history"] is None:
        raise _error("NOL history cannot be null.")
    penalty_form = None
    if "form_2220" in request:
        from .form1120_return import _form_2220
        if "estimated_tax_penalty" in page:
            raise _error("Choose either Form 2220 or a manual penalty.")
        election = page.pop("credit_to_next_year", None)
        form = compute(tax_year=2025, **page)
        penalty_form = _form_2220(request["form_2220"], form)
        page["estimated_tax_penalty"] = format(penalty_form["penalty"], ".2f")
        form.update(settle_page(form["31"], form["32"], form["payments"],
                                page["estimated_tax_penalty"], election, 2025))
    else:
        form = compute(tax_year=2025, **page)
    diagnostics = list(result["diagnostics"])
    controls = {}
    def compare(code, field, actual, expected):
        difference = actual - expected
        controls[code] = {"field":field, "actual":actual, "expected":expected, "difference":difference}
        if difference:
            diagnostics.append({"code":code, "field":field, "severity":"critical",
                                "difference":difference, "message":"Reconcile both sources before approval."})
    compare("PAGE_BOOK", "1120.28 / book return control", form["28"], money(books["return_line_28"]["amount"]))
    compare("PAGE_M1", "1120.28 / M1.10", form["28"], money(result["schedule_m1"]["10"]))
    compare("NOL_SPLIT", "1120.29a / loss usage", form["29a"],
            form["nol"]["pre2018_used"] + form["nol"]["post2017_used"])
    compare("TAXABLE", "1120.30 / 28 less 29c", form["30"], form["28"] - form["29c"])
    compare("SETTLEMENT", "1120.35 less 36 / 31 plus 32 plus 34 less 33",
            form["35"] - form["36"], form["31"] + form["32"] + form["34"] - form["33"])
    if "37a" in form:
        compare("REFUND_SPLIT", "1120.36 / 37a plus 37b", form["36"], form["37a"] + form["37b"])
    elif form["36"]:
        diagnostics.append({"code":"ELECTION_REQUIRED", "field":"1120.37a", "severity":"critical",
                            "message":"Select the credit to next year, including zero for a full refund."})
    if page.get("estimated_tax_penalty") is None:
        diagnostics.append({"code":"PENALTY_REQUIRED", "field":"1120.34", "severity":"critical",
                            "message":"Review Form 2220 and supply the penalty or an explicit zero."})
    balanced = result["component_reconciled"] and all(not c["difference"] for c in controls.values())
    incomplete = any(d["code"] in ("ELECTION_REQUIRED","PENALTY_REQUIRED") for d in diagnostics)
    return {"form":"1120", "tax_year":2025, "status":"review" if balanced and not incomplete else "blocked",
            "controls_reconciled":balanced, "input_digest":expected_digest, "page":form,
            "books":result, "form_2220":penalty_form, "allocations":trace, "controls":controls, "diagnostics":diagnostics,
            "can_file":False, "can_finalize":False, "can_efile":False}
