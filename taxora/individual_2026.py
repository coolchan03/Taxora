"""Print the tax year 2026 Form 1040 filing copy.

Boxes and line numbers follow the pinned 2026 forms (f1040--2026.pdf); the page functions are the ones the 2026
review copy already uses. The 2026 Form 1040 instructions were not posted when this was written (2027-01-01);
tax comes from the Publication 1040 (2026) tax table.
"""
from __future__ import annotations

from decimal import Decimal
from io import BytesIO
from pathlib import Path

from pypdf import PdfReader, PdfWriter

from . import individual_additional_2026
from . import form1040_print_2026 as review
from . import individual_care_2026
from . import individual_claimed
from . import individual_early
from . import individual_filing_savings as savings
from . import individual_other_income as misc
from . import individual_head
from . import individual_home
from . import individual_farm, individual_farm_rental
from . import individual_k1_2026 as passthrough, individual_exchange, individual_installment, individual_uncollected, individual_unreported_tips
from . import individual_rental_2026 as rental
from . import individual_simple_business as individual_business
from . import print_2026
from .form1065_pdf import _append_statements, _statement_lines
from .pdf_fill import fill_form

STATUS_BOX = {"single": "cb8", "mfj": "cb9", "hoh": "cb11", "mfs": "cb10", "qss": "cb12"}
PERSON_BOXES = {"taxpayer": (("w14", "first"), ("w15", "last"), ("w16", "ssn")),
                "spouse": (("w17", "first"), ("w18", "last"), ("w19", "ssn"))}
ADDRESS_BOXES = (("w20", "street"), ("w21", "apt"), ("w22", "city"), ("w23", "state"), ("w24", "zip"))
WORK_BOXES = {"taxpayer": ("cb16", "cb17"), "spouse": ("cb18", "cb19")}
AGED_BOX, BLIND_BOX = {"taxpayer": "cb5", "spouse": "cb7"}, {"taxpayer": "cb6", "spouse": "cb8"}   # line 12d
# Keys this module and `individual_simple` write, as the 2026 maps for Schedules B and C name the same boxes.
RENAMED = {"1040sb": {"w1": "w_name", "w2": "w_ssn", "cb1": "7a.yes", "cb2": "7a.no", "cb3": "7a.fincen.yes", "cb4": "7a.fincen.no",
                      "cb5": "8.yes", "cb6": "8.no", "w61": "7b.1", "w62": "7b.2",
                      **{f"w{3 + 2 * n}": f"1.{n + 1}.payer" for n in range(14)},
                      **{f"w{4 + 2 * n}": f"1.{n + 1}.amount" for n in range(14)},
                      **{f"w{31 + 2 * n}": f"5.{n + 1}.payer" for n in range(15)},
                      **{f"w{32 + 2 * n}": f"5.{n + 1}.amount" for n in range(15) if n != 7}, "w63": "5.8.amount"},
           "1040sc": {"w1": "w_name", "w2": "w_ssn", "w3": "A", "w4": "B", "w5": "C", "w6": "D", "w7": "E.street", "w9": "E.city",
                      "w10": "E.state", "w11": "E.zip", "cb1": "F.cash", "cb4": "G.yes", "cb8": "I.no", "cb12": "32a"},
           "1040sd": {"w1": "w_name", "w2": "w_ssn"}, "1040sse": {"w1": "w_ssn", "w2": "w_name"},
           "8863": {(1, "w1"): "w_name"}}
ROWS = 4                                                   # dependents that fit on Form 1040
DETAIL = ("1a", "1c", "1g", "2a", "4a", "5a", "6a", "25a", "25b", "25c", "35a", "36")


def header(q, dependents, lines=None, untaxed=None):
    """{(page, map key): text} for the identity, status, question and dependent boxes."""
    out = {(1, STATUS_BOX[q["filing_status"]]): "X", (1, "cb14" if q["digital_assets"] else "cb15"): "X",
           (1, "cb5"): "X"}   # main home in the U.S. for more than half of 2026
    for who, slots in PERSON_BOXES.items():
        if who not in q:
            continue
        for key, name in slots:
            value = str(q[who][name]).strip()
            out[(1, key)] = value.replace("-", "") if name == "ssn" else value
        yes, no = WORK_BOXES[who]
        out[(1, yes if q["citizen_or_work_authorized"][who] else no)] = "X"
        if q[who].get("born_before_1962"):
            out[(2, AGED_BOX[who])] = "X"
        if q[who].get("blind"):
            out[(2, BLIND_BOX[who])] = "X"
    if q["filing_status"] == "mfs":
        out[(1, "w28")] = q["mfs"]["spouse_name"].strip()
        out[(1, PERSON_BOXES["spouse"][2][0])] = q["mfs"]["spouse_ssn"].replace("-", "")
    from .individual_simple import apart                       # that module imports this one
    out.update({(1, key): "X" for key, on in zip(("cb45", "cb55"), apart(q)) if on})
    released = individual_head.children(q)
    if q["filing_status"] == "hoh" and released and not any(d["lived_with_you_over_half_year"] or d["relationship"] == "Parent" for d, _ in dependents):
        out[(1, "w29")] = individual_head.name(released[0])
    for key, name in ADDRESS_BOXES:
        if str(q["address"].get(name, "")).strip():
            out[(1, key)] = str(q["address"][name]).strip()
    for who, key in (("taxpayer", "w8"), ("spouse", "w10")):
        if str(q.get(who, {}).get("occupation", "")).strip():
            out[(2, key)] = q[who]["occupation"].strip()
    out.update(misc.pin_values(q))
    out.update(individual_claimed.boxes(q))
    out.update(untaxed["boxes"] if untaxed else {})
    if "direct_deposit" in q:
        out.update(misc.direct_deposit(q, lines or {"35a": "1"}, 2026))
    if q.get("decline_earned_income_credit"):
        out[(2, "cb13")] = "X"
    if len(dependents) > ROWS:
        out[(1, "cb20")] = "X"
    for i, (d, is_ctc) in enumerate(dependents[:ROWS]):
        out[(1, f"w{31 + i}")], out[(1, f"w{35 + i}")] = d["first"].strip(), d["last"].strip()
        out[(1, f"w{39 + i}")] = d["ssn"].replace("-", "")
        out[(1, f"w{43 + i}")] = d["relationship"]
        if d["lived_with_you_over_half_year"]:
            out[(1, f"cb{21 + 2 * i}")] = "X"
            if d["lived_in_us"]:
                out[(1, f"cb{22 + 2 * i}")] = "X"
        if d["full_time_student"]:
            out[(1, f"cb{29 + 2 * i}")] = "X"
        if d["disabled"]:
            out[(1, f"cb{30 + 2 * i}")] = "X"
        if is_ctc:
            out[(1, f"cb{37 + 2 * i}")] = "X"
        elif d["us_citizen_or_resident"]:
            out[(1, f"cb{38 + 2 * i}")] = "X"
    return out


def _dependent_statement(dependents):
    """[(text, answer)] rows for the dependents past the fourth, asking what page 1 asks."""
    rows = []
    for n, (d, is_ctc) in enumerate(dependents[ROWS:], ROWS + 1):
        yes = lambda answer: "Yes" if answer else "No"
        home = d["lived_with_you_over_half_year"]
        rows += [(f"Dependent {n}: {d['first'].strip()} {d['last'].strip()}", ""), ("  (3) SSN", d["ssn"]),
                 (f"  (4) Relationship: {d['relationship']}", ""),
                 ("  (5)(a) Lived with you more than half of 2026", yes(home)),
                 ("  (5)(b) And in the U.S.", yes(home and d["lived_in_us"])),
                 ("  (6) Full-time student", yes(d["full_time_student"])),
                 ("  (6) Permanently and totally disabled", yes(d["disabled"])), ("  (7) Child tax credit", yes(is_ctc)),
                 ("  (7) Credit for other dependents", yes(not is_ctc and d["us_citizen_or_resident"])), ("", "")]
    return rows


def _schedule_c(q, schedule_c):
    """The 2025 page entries, with the 2026 form's separate city, state and ZIP boxes."""
    page = individual_business.printed(q, schedule_c, None, None, "")["1040sc"]
    address = q["address"]
    page.update({(1, "w9"): address["city"], (1, "w10"): address["state"], (1, "w11"): address["zip"]})
    page.pop((1, "w8"), None)
    extra = individual_business.extra_2026(q["business"], schedule_c)
    if (1, "I.yes") in extra:
        del page[1, "cb8"]
    page.update(extra)
    return page


def _form8995(q, qbi, names, share=None, *, income):
    values = qbi["line_candidates"]
    page = {(1, "w1"): names, (1, "w2"): q["taxpayer"]["ssn"]}
    own = individual_business.qualified(income)
    for n, (name, number, amount) in enumerate(own):
        page.update({(1, f"w{3 + 3 * n}"): name, (1, f"w{4 + 3 * n}"): number, (1, f"w{5 + 3 * n}"): f"{amount:.2f}"})
    if share:
        page.update(passthrough.shared.form_8995_rows(share, len(own)))
    if income["grown"]:
        page.update(passthrough.shared.form_8995_rows(income["grown"], 0))
    # Lines 3, 7, 18 and 19 have printed parentheses.
    page.update({(1, k): v.lstrip("-") if k in ("3", "7", "18", "19") else v
                 for k, v in values.items() if Decimal(v) or k in ("4", "17")})
    return page


def _form8880(q, saver):
    page = {key: text for key, text in savings.saver_values(q, saver).items() if key not in ((1, "w1"), (1, "w2"))}
    page[1, "9"] = page.pop((1, "w9"))
    return page


def _form8889(q, owner, done):
    """One owner's Form 8889, with the 2026 map's box names."""
    boxes = {"w1": "w_name", "w2": "w_ssn", "cb1": "1.self", "cb2": "1.family", "cb3": "17a"}
    return {(page, boxes.get(key, key)): text for (page, key), text in savings.hsa_values(q, owner, done).items()}


def _form8959(lines):
    """A line that doesn't apply stays blank, as the form asks."""
    shown = ["1", "4", "5", "6", "7", "12", "19", "20", "21", "22", "24"]
    if Decimal(lines["13"]):
        shown += ["13", "14", "15", "16", "17", "18"]
    return {(1, line): lines[line] for line in shown}


def build(q, lines, result, dependents, schedule_b, sales, senior, *, income, names, template_dir,
          education=None, care=None, saver=None, high=None, rent=None, basis=(), early=None, untaxed=None, energy=None):
    """The unstamped PDF: Form 1040, then Schedules 1, B, D and 8812 as the return needs them."""
    folder = Path(template_dir)
    data = result["form1040"]
    detail = {key: lines[key] for key in DETAIL if key in lines}
    primary = header(q, dependents, lines, untaxed)
    primary.update(review._page_values("1040", review.form1040_lines(data, detail)))
    # Schedules 1 and 8812 name their header boxes w_name and w_ssn in the 2026 maps; B and D use w1 and w2.
    named = {(1, "w_name"): names, (1, "w_ssn"): q["taxpayer"]["ssn"]}
    owner = {(1, "w1"): names, (1, "w2"): q["taxpayer"]["ssn"]}
    parts = [("1040", primary)]                                  # then in attachment sequence order
    if review._nonzero(data, "8") or review._nonzero(data, "10"):
        page = review._page_values("1040s1", review._schedule1(result, data))
        parts.append(("1040s1", {**page, **named}))
    if senior and Decimal(senior["44"]):
        parts.append(("1040s1a", {**individual_additional_2026.print_values(senior), **owner}))
    if review._nonzero(data, "23"):
        page = review._page_values("1040s2", review._schedule2(result, data))
        if early and early["direct"] and early["tax"]:
            page[1, "cb12"] = "X"                             # line 5, Form 5329 not required
        parts.append(("1040s2", {**page, **named}))
    if review._nonzero(data, "20") or review._nonzero(data, "31"):
        third = result["schedule3"]
        parts.append(("1040s3", {**named, **{(1, n): f"{Decimal(third[n]):.2f}" for n in ("1", "2", "3", "4", "5a", "8", "10", "11", "15") if Decimal(third.get(n) or "0")}}))
    if schedule_b:
        parts.append(("1040sb", schedule_b))
    if income["schedule_c"]:
        parts += [("1040sc", _schedule_c(one, c)) for one, c, _half in income["trades"]["parts"]]
    if "schedule_d" in result["trace"]:
        values, checks = review._schedule_d(result, data)
        page = review._page_values("1040sd", values, checks)
        # ``sales`` holds columns (d) and (e); no opportunity fund disposal.
        parts.append(("1040sd", {**page, **sales, **owner, (1, "cb2"): "X"}))
    crops = rent if individual_farm_rental.ENTRY in q else None
    rentals = {"1040se": individual_farm_rental.schedule_e(q, crops, 2026)} if crops else rental.print_values(q, rent) if rent else {}
    share = income["k1_share"]
    if rent or share:
        page = {**rentals.get("1040se", {}), **(passthrough.schedule_e(share, income["rental"]) if share else {})}
        parts.append(("1040se", {**page, **named, **({(3, key[1]): text for key, text in named.items()} if share or crops else {})}))
    if income["grown"]:
        parts.append(("1040sf", individual_farm.schedule_f(q, income["grown"], 2026)))
    if income["schedule_se"]:
        for who, se in income["trades"]["sheets"] if income["trades"] else [((income["grown"] or (share or {}).get("work"))["owner"], income["schedule_se"])]:
            page = review._page_values("1040sse", review.schedule_se_lines(se))
            parts.append(("1040sse", {**page, (1, "w1"): q[who]["ssn"], (1, "w2"): f"{q[who]['first']} {q[who]['last']}"}))
    if income["told"]:
        parts += [("4137", page) for page in individual_unreported_tips.print_values(q, income["told"], 2026)]
    if care:
        parts.append(("2441", {**individual_care_2026.print_values(q, care), **named}))
    for who, page in zip(early["people"] if early else (), individual_early.values_2026(early)):
        parts.append(("5329", {**page, (1, "w_name"): f"{q[who]['first']} {q[who]['last']}", (1, "w_ssn"): q[who]["ssn"]}))
    if review._nonzero(data, "19"):
        values, checks = review._schedule8812(result, data)
        if not Decimal(values.get("16a") or "0"):           # line 16a says stop: Part II stays blank
            values = {k: v for k, v in values.items() if not k.startswith(("16b", "17", "18", "19", "2"))}
            checks = [c for c in checks if c[0] == 1]
        parts.append(("1040s8", {**review._page_values("1040s8", values, checks), **named}))
    parts += [("8606", page) for page in basis]
    parts += [("8863", page) for page in education or ()]
    parts += [("8889", _form8889(q, who, done)) for who, done in savings.hsas(q)]
    if saver:
        parts.append(("8880", {**_form8880(q, saver), **named}))
    if "qbi" in result["trace"] and (review._nonzero(data, "13a")
                                 or any(Decimal(result["trace"]["qbi"]["line_candidates"].get(k) or "0") for k in ("2", "6", "18"))):
        parts.append(("8995", _form8995(q, result["trace"]["qbi"], names, share, income=income)))
    if income["bare"]:
        parts += [("8919", page) for page in individual_uncollected.print_values(q, income["bare"], 2026)]
    if income["notes"] and income["notes"]["forms"]:
        parts += [("6252", page) for page in individual_installment.print_values(q, income["notes"], 2026)]
    if crops:
        parts.append(("4835", individual_farm_rental.form_4835(q, crops, 2026)))
    if high:
        parts.append(("8959", {**_form8959(high), **named}))
    if energy:
        parts.append(("5695", {**{(1, line): f"{energy['line' + line]:.2f}" for line in "1234"}, **named}))
    if income["home"]:
        person = q[q["business"]["who"]]
        parts.append(("8829", {**individual_home.form_8829_2026(income["home"]), (1, "w_name"): f"{person['first']} {person['last']}",
                               (1, "w_ssn"): person["ssn"]}))
    parts += [("7203", page) for page in (passthrough.shared.form_7203(q, share) if share else ())]
    if "8582" in rentals:
        parts.append(("8582", {**rentals["8582"], **named}))
    if income["swap"]:
        parts.append(("8824", individual_exchange.print_values(q, income["swap"], 2026)))
    writer = PdfWriter()
    seen = set()
    for form, values in parts:
        print_2026.require_printable(form, folder)
        names_2026 = RENAMED.get(form, {})
        values = {(page, names_2026.get((page, key), names_2026.get(key, key))): text for (page, key), text in values.items()}
        template = folder / print_2026.PRINT_FORMS_2026[form]
        filled = PdfReader(BytesIO(fill_form(form, 2026, template, values)))
        # A further student takes only page 2 of Form 8863. Pages 2 to 4 of Form 6252 are its instructions.
        writer.append(filled, pages=[0] if form == "6252" else [1] if form == "8863" and form in seen else None)
        seen.add(form)
    if len(dependents) > ROWS:
        _append_statements(writer, f"{names}   SSN {q['taxpayer']['ssn']}",
                           [("Form 1040, page 1, Dependents", _statement_lines(_dependent_statement(dependents)))],
                           filing=True, heading="2026 Form 1040 statement")
    out = BytesIO()
    writer.write(out)
    return out.getvalue()
