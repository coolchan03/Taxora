"""The 2026 Form 1065 and 1120-S screens rebuild the same return set that the example input files describe."""
import json
from io import BytesIO
from pathlib import Path

import pytest
from pypdf import PdfReader

from taxora import business_return_2026 as br
from taxora import business_screens_2026 as bs
from taxora import print_2026
from taxora import screens_2026 as s

ROOT = Path(__file__).resolve().parent.parent
FORMS = ("1065", "1120s")
needs_pdfs = pytest.mark.skipif(not all(print_2026.pdf_state(f) == "verified" for f in FORMS),
                                reason="pinned 2026 PDFs not in references/")


def example(form):
    return json.loads((ROOT / "examples" / f"{form}-return-2026-synthetic.json").read_text(encoding="utf-8"))


def typed(form, q):
    """{screen key: entries} a person would type for an example input."""
    def text(v):
        return {True: "yes", False: "no"}.get(v, v) if type(v) is bool else v

    info = {f"h_{k}": v if type(v) is str else text(v) for k, v in q["header"].items() if k not in ("accrual", "electing")}
    if form == "1065":
        info |= {"method": "accrual", "entity": next(c for c in bs.ENTITY if c.startswith("1c"))}
        info |= {f"pr_{k}": v for k, v in q["representative"]["pr"].items()}
    else:
        info |= {"method": "accrual", "h_electing": "no"}
    for k, v in q["schedule_b"].items():
        if k in ("1b", "1c"):
            continue
        for sub, item in (v.items() if type(v) is dict else [("", v)]):
            info["b_" + k + ("" if sub in ("", "yes") else "_" + sub)] = item
    k = {("x_" if k in (("16a", "16b") if form == "1065" else ("14a", "14b")) else "l") + k: v for k, v in q["schedule_k"].items()}
    k |= {f"a_{line}_{c}": v for line, row in q.get("analysis", {}).items() for c, v in row.items()}
    sheet = {p[0] + line: v for p in ("beginning", "ending") for line, v in q["schedule_l"][p].items()}
    books = {"m1_" + line: v for line, v in q["schedule_m1"].items()}
    m2 = q["schedule_m2"]
    books |= ({"m2_" + line: v for line, v in m2.items()} if form == "1065" else
              {f"m2_{line}_{c}": v for c, lines in m2.items() for line, v in lines.items()
               if c in br.M2_COLUMNS.get(line, "abcd")})
    out = {form: {"l" + line: v for line, v in q["page1"].items()}, form + "info": info, form + "k": k,
           form + "l": sheet, form + "m": books,
           form + "st": {"s_" + key: "; ".join(f"{d} = {a}" for d, a in rows) for key, rows in q["statements"].items()}}
    for n, owner in enumerate(q["k1s"].values(), 1):
        boxes = {"b" + b: v if type(v) is str else "; ".join(f"{c} {a}" for c, a in v.items())
                 for b, v in owner["boxes"].items()}
        out[f"{form}o{n}"] = {"name": owner["name"], **boxes, **{"cap_" + x: v for x, v in owner.get("item_l", {}).items()}}
    return {key: {**entries, **({} if key.endswith("info") else {"reviewed": "X"})} for key, entries in out.items()}


@pytest.mark.parametrize("form", FORMS)
def test_typed_screens_give_the_same_return_as_the_file(form):
    want, entries = br.compute(form, example(form)), typed(form, example(form))
    for key, values in entries.items():
        s.entered(key, values)                          # every box exists on its screen
    got = br.compute(form, bs.package(form, entries.get))
    for part in ("page1", "schedule_b", "schedule_k", "schedule_l", "schedule_m1", "schedule_m2"):
        assert got["parts"][part]["lines"] == want["parts"][part]["lines"], part
    assert [k["lines"] for k in got["parts"]["k1s"].values()] == [k["lines"] for k in want["parts"]["k1s"].values()]
    assert (got["statements"], got["omitted"], got["open_items"]) == (want["statements"], want["omitted"], want["open_items"])


@needs_pdfs
@pytest.mark.parametrize("form,name", [("1065", "Sample Partners LLC"), ("1120s", "Sample Hardware Inc")])
def test_page_1_screen_prints_the_whole_set_once_the_details_are_saved(form, name):
    entries = typed(form, example(form))
    pdf, manifest = s.client_pdf(form, entries[form], entries.get)
    assert [d["document"] for d in manifest["included"]][0] == br.TITLES[form]
    assert name in " ".join(p.extract_text() for p in PdfReader(BytesIO(pdf)).pages)
    alone, page_manifest = s.client_pdf(form, entries[form], lambda _key: {})
    assert len(PdfReader(BytesIO(alone)).pages) < manifest["pages"]
    assert "included" not in page_manifest


def test_a_saved_set_names_the_screen_that_is_missing_or_not_reviewed():
    entries = typed("1065", example("1065"))
    with pytest.raises(ValueError, match="Schedule K"):
        bs.package("1065", {**entries, "1065k": {}}.get)
    with pytest.raises(ValueError, match="reviewed"):
        bs.package("1065", {**entries, "1065l": {**entries["1065l"], "reviewed": ""}}.get)
    with pytest.raises(ValueError, match="Schedule L is missing"):
        br.compute("1065", bs.package("1065", {**entries, "1065l": {}}.get))


def test_unanswered_questions_stay_open_instead_of_becoming_no():
    entries = typed("1120s", example("1120s"))
    del entries["1120sinfo"]["b_16"]
    out = br.compute("1120s", bs.package("1120s", entries.get))
    assert "Schedule B question 16 is not answered" in out["open_items"]


@pytest.mark.parametrize("text", ["A 100; A 50", "A ten", "100; 50", "A"])
def test_unclear_k1_codes_are_refused(text):
    entries = typed("1065", example("1065"))
    entries["1065o1"]["b13"] = text
    with pytest.raises(ValueError, match="(?i)box 13"):
        bs.package("1065", entries.get)


@pytest.mark.parametrize("text", ["Penalties", "Penalties = x", "= 5"])
def test_unclear_statement_rows_are_refused(text):
    entries = typed("1065", example("1065"))
    entries["1065st"]["s_M1.4"] = text
    with pytest.raises(ValueError, match="M-1 line 4"):
        bs.package("1065", entries.get)


def test_every_business_screen_calculates_on_its_own():
    for form in FORMS:
        for key, values in typed(form, example(form)).items():
            assert s.calculate(key, values)["tax_year"] == 2026, key


def test_1120s_section_1231_loss_is_accepted():
    from taxora import business_2026 as b
    q = example("1120s")
    q["schedule_k"]["9"] = "-100"
    page1 = b.form1120s_page1(q["page1"], reviewed=True)
    assert str(b.form1120s_schedule_k(q["schedule_k"], reviewed=True, page1=page1)["lines"]["9"]) == "-100.00"
