"""Section G, allocation K-1s and prior-year screens: the desktop modules' own entry points, described as fields for the page."""
import json

from taxora import form6765_section_g as sg
from taxora import form_screens, k1_prompt
from taxora.diagnostics import refuse
from taxora.form1040_print import LINE_CAPTIONS as CAPTIONS_2025
from taxora.form1040_print_2024 import LINE_CAPTIONS as CAPTIONS_2024
from taxora.prior_years import engine, printing_2010_2017, screens
from pathlib import Path
from taxora import hoa_qualification
from taxora_web import method
from web_clients import _current, ws

_field = screens._field
PAYEES = (("other", "56. Contract research: other (65%)"), ("consortium", "56. Contract research: consortium (75%)"),
          ("energy", "56. Contract research: energy (100%)"))
AMOUNTS = (("wages_research", "50. Wages, direct research"), ("wages_supervision", "51. Wages, direct supervision"),
           ("wages_support", "52. Wages, direct support"), ("supplies", "54. Supplies"), ("computers", "55. Rental of computers"))
SOFTWARE = (("", "Not software"), *((c, c) for c in sg.SOFTWARE))


@method
def section_g():
    _current()
    data = ws().section_g_inputs()
    components = [{**{k: v for k, v in c.items() if isinstance(v, str)},
                   **{"pay_" + x["payee"]: x["amount"] for x in c.get("contract", [])},
                   "net": "X" if c.get("computers_net_confirmed") else ""} for c in data.get("components", [])]
    fields = [_field("name", "49(c). Name of business component", "text"), _field("ein", "49(a). EIN", "text"),
              _field("pba", "49(b). Principal business activity code", "text"),
              _field("type", "49(d). Type", "choice", [(t, t) for t in sg.TYPES]),
              _field("software", "49(e). Software type", "choice", SOFTWARE), *(_field(k, t) for k, t in AMOUNTS),
              *(_field("pay_" + k, t) for k, t in PAYEES),
              _field("net", "Column 55 is already reduced by amounts received for the use of similar property", "check")]
    return {"values": {"components": components, "totals": {k: data.get(k, "") for k in ("basic_research_payments", "base_period_amount")}},
            "sections": [{"key": "components", "title": "Business components", "fields": fields, "item": "component"},
                         {"key": "totals", "title": "Basic research", "item": None, "fields": [
                             _field("basic_research_payments", "Basic research payments"), _field("base_period_amount", "Base period amount")]}]}


@method
def save_section_g(values, reviewed):
    _current()
    if values is None:
        ws().set_section_g(None)
        ws().save()
        return None
    components = []
    for row in values["components"]:
        row = {k: v.strip() for k, v in row.items() if v.strip()}
        if not row:
            continue
        contract = [{"payee": p, "amount": row.pop("pay_" + p)} for p, _t in PAYEES if "pay_" + p in row]
        components.append({**row, "type": row.get("type", ""), "contract": contract, "computers_net_confirmed": row.pop("net", "") == "X"})
        components[-1].pop("net", None)
    totals = values["totals"]
    result = ws().set_section_g({"components": components, "reviewed": reviewed is True,
                                 "basic_research_payments": totals.get("basic_research_payments", "").strip() or "0",
                                 "base_period_amount": totals.get("base_period_amount", "").strip() or "0"})
    ws().save()
    return {"lines": [[k, str(v)] for k, v in result["lines"].items()], "excluded": result["excluded_zero_qre"],
            "attachment": result["attachment_sheet_required"]}


@method
def k1_read(text):
    """Owners in a partnership or S-corporation allocation workpaper. Nothing is stored."""
    _current()
    try:
        result = json.loads(text)
        owners = sorted(result["owners"])
        scorp = str(result.get("schema", "")).startswith("taxora/scorp-allocation")
        boxes = {o: sorted((k, str(v)) for k, v in result["owners"][o]["box_candidates"].items()) for o in owners}
    except (ValueError, AttributeError, KeyError, TypeError):
        raise refuse("Allocation K-1", "File",
                     "That file is not a partnership or S-corporation allocation workpaper.",
                     "Choose an allocation workpaper file from Taxora.") from None
    return {"owners": owners, "scorp": scorp, "boxes": boxes, "help": k1_prompt.prompt_help("1120ssk" if scorp else "1065sk1")}


@method
def k1_load(text, ein, entity, owners, reviewed):
    read = k1_read(text)
    form, name = ("1120ssk", "F1") if read["scorp"] else ("1065sk1", "F")
    if not ein.strip() or not entity.strip():
        raise refuse("Allocation K-1", "Entity", "Enter the entity's identification number and its name and address.",
                     "Type the entity EIN and name and address, then load the K-1s again.")
    headers = {}
    for owner in read["owners"]:
        given = owners.get(owner, {})
        if not given.get("tin", "").strip() or not given.get("name", "").strip():
            raise refuse("Allocation K-1", str(owner),
                         f"Enter the identification number and the name and address of {owner}.",
                         f"Type the identification number and name and address for {owner}.")
        headers[owner] = {"A": ein.strip(), "B": entity.strip(), "E": given["tin"].strip(), name: given["name"].strip(),
                          **k1_prompt.parse_header_answers(given.get("extra", ""), form)}
    load = ws().set_scorp_k1_from_allocation if read["scorp"] else ws().set_k1_from_allocation
    count = load(json.loads(text), reviewed=reviewed is True, headers=headers)
    ws().save()
    return {"count": count, "form": form}


@method
def prior_year_opening():
    """The kept prior-year opening record for the open client, or None. Nothing is posted to the return."""
    _current()
    return ws().prior_year_opening()


@method
def import_prior_year(prior, replace):
    """Keep a validated prior-year return package as an unposted opening record."""
    _current()
    return ws().import_prior_year(prior, replace=replace is True)


@method
def prior_year_screen(year):
    return {"sections": screens.sections(year)}


@method
def prior_year_run(year, status, values):
    result = screens.run(year, status, values)
    captions = screens.captions().get(str(year), {})
    order = lambda key: (key.startswith("s"), *screens._order(key.split("_")[-1]))
    form = lambda lines, name: [[k, captions.get(name, {}).get(k, ""), str(v)]
                                for k, v in sorted(lines.items(), key=lambda x: order(x[0])) if not k.startswith("s")]
    tables = [{"title": f"Form 1040 ({year})", "rows": form(result["lines"], "1040")}]
    for n, lines in sorted(result.get("schedules", {}).items()):
        rows = [r for r in form(lines, f"s{n}") if r[2] not in ("0", "0.00")]
        if rows:
            tables.append({"title": f"Schedule {n}: lines with an amount", "rows": rows})
    return {"tables": tables, "scope": result["scope"]}


@method
def prior_year_pdf(year, status, values, copy="client"):
    """Review-copy PDF for the 2010-2017 engine through the pinned official-form printer."""
    if type(year) is not int or not 2010 <= year <= 2017:
        raise refuse("Prior-year print", "Tax year", "Review-copy PDF printing is wired for the 2010-2017 core only.",
                     "Choose a tax year from 2010 through 2017.")
    result = screens.run(year, status, values)
    schedule_b = result.get("schedule_b")
    if schedule_b:
        schedule_b = {k: v for k, v in schedule_b.items() if k in ("2", "3", "4", "6")}
    refs = Path(__file__).resolve().parents[2] / "references" / "federal" / "irs" / str(year)
    pdf, manifest = printing_2010_2017.build_pdf(
        result, refs, schedule_b=schedule_b, schedule_c=result.get("schedule_c", ()),
        schedule_se=result.get("schedule_se", ()), copy=copy)
    out = Path("/tmp/out")
    out.mkdir(parents=True, exist_ok=True)
    target = out / f"prior-{year}-review.pdf"
    target.write_bytes(pdf)
    return {"path": str(target), "manifest": manifest}


@method
def form1040_screen(year):
    """Entry lines of the 2024, 2025 and 2026 calculation with that year's captions, and Schedules 1 to 3 where the engine takes them."""
    from taxora import form1040_from_data as f
    if year == 2024:          # no Schedule 1-A and no refundable line 30 on the 2024 form, so those two inputs are zero
        printed = {"12e": "12", "7a": "7"}
        captions = screens.name_taxable_amounts(dict(CAPTIONS_2024))
        entered = [[k, printed.get(k, k), captions[printed.get(k, k)]] for k in f.ENTERED + f.OPTIONAL if k not in ("13b", "30")]
        parts = lambda name: screens.line_fields(2024, name)
    else:
        captions = screens.name_taxable_amounts(dict(CAPTIONS_2025))
        entered = [[k, k, captions.get(k, "")] for k in f.ENTERED + f.OPTIONAL]

        def parts(name):
            shown = {x.line: x.caption for s in form_screens.sections_for("1040" + name) for x in s.fields}
            label = lambda k: shown[k] if shown[k].lower().startswith(f"line {k} ") else f"{k}. {shown[k]}"
            return [_field(k, label(k)) for k in screens.entry_lines(2024)[name] if (name, k) != ("s2", "10")]
    if year == 2026:          # the caption table is the 2025 one; line 26 names two years
        entered = [[k, line, text.replace("2025", "2026").replace("2024", "2025") if k == "26" else text] for k, line, text in entered]
    names = ("s1", "s2", "s3") if year != 2026 else ("s1",)
    return {"entered": entered, "zero": ["13b", "30"] if year == 2024 else [], "captions": captions,
            "sections": [{"key": n, "title": f"Schedule {n[1]}", "fields": parts(n), "item": None} for n in names],
            "part1": list(screens.PART1),
            "advanced": ["schedule_a_line7", "schedule_a", "schedule1", "schedule2", "schedule3", "capital", "hsa", "qbi",
                         "amt", "education", "child_credits", "eic", "overrides", "schedule_c", "schedule_se", "schedule3a"]}


@method
def hoa_qualify(gross_income, exempt_function_income, expenditures, qualifying_expenditures):
    """The section 528 tests on Form 1120-H Items B and C. Nothing is stored."""
    result = hoa_qualification.evaluate(
        gross_income=gross_income or None, exempt_function_income=exempt_function_income or None,
        expenditures=expenditures or None, qualifying_expenditures=qualifying_expenditures or None)
    ratio = lambda value: "" if value is None else str(value)
    return {"qualifies": result.qualifies, "gross_income_test_met": result.gross_income_test_met,
            "expenditure_test_met": result.expenditure_test_met,
            "gross_income_ratio": ratio(result.gross_income_ratio),
            "expenditure_ratio": ratio(result.expenditure_ratio)}
