"""Write the coverage inventory for tax years 2025 and 2026 from the code, maps, pins and search log.

Usage: python scripts/coverage_inventory.py          rewrite docs/coverage_inventory.csv and docs/COVERAGE_INVENTORY.md
       python scripts/coverage_inventory.py --check  exit 1 when either file is out of date

One row is one form, schedule or worksheet for one year and jurisdiction. Nothing here is a filing-readiness claim:
no return has a recorded reviewer sign-off.
"""
import csv
import io
import json
import re
import sys
from collections import Counter
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TABLE = ROOT / "docs" / "coverage_inventory.csv"
SUMMARY = ROOT / "docs" / "COVERAGE_INVENTORY.md"
SEARCHES = ROOT / "docs" / "source_search_2026.csv"
MAPS = ROOT / "data" / "pdf_field_maps"
COLUMNS = ("tax_year", "jurisdiction", "level", "return_type", "form", "title", "source", "calculation", "entry_screen",
           "required_inputs", "what_it_figures", "print_map", "package", "tests", "safe_behavior_when_incomplete")

# 2026 forms figured inside form1040_from_data or with their own engine, beyond the calculators with a print map.
CORE_2026 = ("1040", "1040s1", "1040s2", "1040s3", "1040s8", "1040sd", "1040sse", "1040sei", "6251", "8863", "8995",
             "8396", "8859", "8960", "8962", "3800", "3468", "4972", "6781", "8813", "1065sk1", "1120ssk")
ENGINES = {"1040s1": ("form1040_from_data",), "1040s2": ("individual_schedules_2_3",),
           "1040s3": ("individual_schedules_2_3",), "1040sa": ("individual_schedule_a",), "1040sb": ("schedule_b",),
           "1040sc": ("schedule_c",), "1040sd": ("schedule_d_1040",), "1040se": ("schedule_e",), "1040sf": ("schedule_f",),
           "1040sse": ("schedule_se",), "1040s8": ("schedule8812_limits",), "6251": ("amt_6251",),
           "8995": ("individual_regular_tax",), "1120h": ("hoa_income_classification", "hoa_payments", "hoa_qualification")}
SCREEN_ALIAS = {"8606r": "8606", "4684a": "4684", "4684b": "4684", "2441b": "2441", "8839b": "8839"}


def federal_type(form):
    """The return a federal form belongs to, from its IRS file name."""
    if form.startswith(("1040nr", "8840", "8843", "8854")):
        return "Nonresident individual"
    if form.startswith("1040") or form in ("461", "172", "1045", "2210", "2441", "4137", "4684", "4868", "4952", "4970", "4972", "5329",
                                           "5695", "6251", "8283", "8396", "8582", "8606", "8615", "8801", "8814", "8829", "8839",
                                           "8859", "8863", "8880", "8888", "8889", "8919", "8959", "8960", "8962", "8995", "6198",
                                           "4835", "8582cr"):
        return "Individual"
    if form.startswith("1041"):
        return "Estate or trust income tax"
    if form.startswith(("706", "709")) or form in ("4768", "8892"):
        return "Estate, gift or skip tax"
    if form.startswith("990") or form in ("8868", "8282", "4720", "5227"):
        return "Exempt organization"
    if form.startswith("1065") or form in ("8804", "8804sa", "8805", "8813", "8082", "8978", "8308", "8825", "8825sa"):
        return "Partnership"
    if form.startswith("1120s") and form not in ("1120sn", "1120sf", "1120sd") or form == "7203":
        return "S corporation"
    if form.startswith("1120") or form in ("1139", "4626", "1118", "8993", "1125a", "1125e"):
        return "C or special corporation"
    if form.startswith(("94", "w2", "w3")):
        return "Employment tax"
    if form.startswith("109") or form == "1042":
        return "Information or withholding return"
    return "Used by several returns"


def state_type(form):
    """(return type, level) for a state screen, from its module and title. A schedule takes its return's type."""
    module, title = form.module.rsplit(".", 1)[-1], form.title
    individual = form.code == "OH" and ("Schedule of" in title or title.startswith("IT NRC"))   # parts of the IT 1040
    words = f"{module} {title} {form.function}"
    local = re.search(r"_(local|city|cities|philadelphia|phila|denver|oh_city|rita|cca|e1cr)|nyc_|Yonkers|Y-203", words)
    level = "local" if local else "state"
    if re.search(r"fiduciary|1041|_d407|_d41\b|form501|form770|it205|form2\b.*wi|wi_form2|mn_m2|ky_741|fid_ben", words):
        kind = "Estate or trust"
    elif not individual and re.search(r"BIRT|net profits|business|corpor|cit1|cbt|f1120|fae170|franchise|tx_report|600|700|500_502|it4708|it204|_pte|pte_|720"
                   r"|cat\b|entity_returns|nj_1065|partnership|nyc_2", words):
        kind = "Business entity"
    else:
        kind = "Individual"
    return kind, level


@lru_cache(maxsize=None)
def test_names():
    """{name or quoted text: test files that use it}."""
    out = {}
    for path in sorted((ROOT / "tests").glob("test_*.py")):
        text = path.read_text(encoding="utf-8")
        for word in set(re.findall(r"\w+", text)) | {a or b for a, b in re.findall(r"\"([^\"\n]+)\"|'([^'\n]+)'", text)}:
            out.setdefault(word, set()).add(path.name)
    return out


def tests_for(*names, year=None):
    """How many test files name this form's engine, map key or screen. Counting a file is not a claim of full coverage."""
    files = set().union(*(test_names().get(name, ()) for name in names))
    return len([f for f in files if year is None or "2026" in f])


def engines(form):
    """Engine modules for a form whose screen has no Calculate button."""
    found = sorted(p.stem for p in (ROOT / "taxora").glob(f"form{form}*.py")
                   if re.fullmatch(rf"form{form}(_\w+)?", p.stem) and not re.search("_pdf|_print|_cli", p.stem))
    return found + [m for m in ENGINES.get(form, ()) if (ROOT / "taxora" / f"{m}.py").is_file()]


def map_status(form, year):
    path = MAPS / f"{form}-{year}.json"
    if not path.is_file():
        return "no map"
    data = json.loads(path.read_text(encoding="utf-8"))
    return f"{data['review']['status'].replace('_', ' ')}, {len(data['mapped'])} boxes"


def _inputs(calc):
    return "; ".join([f"lines {', '.join(map(str, calc.entry))}"] * bool(calc.entry) + [q.label for q in calc.questions])


def federal_2025():
    from taxora import form_calcs, form_capabilities, form_screens
    for form in form_screens.available_forms():
        calc = form_calcs.CALCS.get(form)
        engine = engines(form)
        yield {"tax_year": 2025, "jurisdiction": "US", "level": "federal", "return_type": federal_type(form), "form": form,
               "title": form_screens.TITLES[form],
               "source": "official PDF, hash-pinned",
               "calculation": ("calculates this form" if calc else
                               "calculates outside this screen: " + ", ".join(engine) if engine else "enter and print only"),
               "entry_screen": "yes", "required_inputs": _inputs(calc) if calc else "every printed line",
               "what_it_figures": calc.scope if calc else form_capabilities.LABELS["enters_and_prints"],
               "print_map": map_status(form, 2025), "package": "can be attached to a print set",
               "tests": tests_for(form, f"form{form}", *engine),
               "safe_behavior_when_incomplete": "Blank lines stay blank and a missing required attachment stops the set."}


def searched():
    with SEARCHES.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    return {row["file"]: row["outcome"] for row in rows}


def federal_2026():
    from taxora import form_screens, individual_attachments_2026, print_2026, provisional_2026, screens_2026
    pins = json.loads((ROOT / "data" / "irs-2026-pdf-sha256.json").read_text(encoding="utf-8"))
    name = lambda row: re.sub(r"^f|(--2026)?\.pdf$", "", row["file"])
    pinned = {name(r) for r in pins["files"] if r["file"].startswith("f")}
    current = {name(r) for r in pins.get("current_revisions", ())}
    old = {name(r) for r in pins["not_2026"] if r["file"].startswith("f")}
    log = searched()
    screens = {SCREEN_ALIAS.get(k, k): s for k, s in screens_2026.SCREENS.items()}
    provisional = {key[1:] for key in provisional_2026.CHANGE_LATER if key.startswith("f")}
    built = set(CORE_2026) | set(print_2026.CALCULATOR_FORMS) | provisional
    in_set = set(individual_attachments_2026.SEQUENCE)
    for form in sorted(set(form_screens.available_forms()) | pinned | old | built):
        if form in pinned:
            source = "official 2026 PDF, hash-pinned"
        elif form in current:
            source = "older revision, still current on irs.gov when last checked, hash-pinned"
        elif log.get("f" + form) == "found":
            source = "final on irs.gov, read but not downloaded or pinned"
        elif form in old:
            source = "2026 revision not posted when last checked"
        else:
            source = "no 2026 revision pinned; may be a form that is not revised each year"
        if form in provisional:
            calculation = "provisional, uses 2025 rules where the 2026 source is missing"
        else:
            calculation = "calculates" if form in built else "refused for 2026"
        mapped = map_status(form, 2026)
        if form in ("1065", "1120s"):
            package = "whole-return review set"
        elif form in in_set:
            package = "in the 2026 Form 1040 review set"
        else:
            package = "single form review copy" if mapped != "no map" else "not printed; named as left out when a return needs it"
        screen = screens.get(form)
        yield {"tax_year": 2026, "jurisdiction": "US", "level": "federal", "return_type": federal_type(form), "form": form,
               "title": form_screens.TITLES.get(form, f"IRS file f{form}"), "source": source, "calculation": calculation,
               "entry_screen": "yes" if screen else "no",
               "required_inputs": "; ".join(f[1] for f in screen.fields if f[0] != "reviewed") if screen else "",
               "what_it_figures": "", "print_map": mapped, "package": package, "tests": tests_for(form, f"form{form}", *engines(form), year=2026),
               "safe_behavior_when_incomplete": ("Review copy only, filing blocked." if form in built
                                                 else "A 2026 request is refused; 2025 rules are never used silently.")}


def states_2025():
    from taxora import entry_states, print_states
    for key, form in entry_states.FORMS.items():
        kind, level = state_type(form)
        parts = print_states.parts(key)
        module = form.module.rsplit(".", 1)[-1]
        fields = entry_states.fields(key)
        yield {"tax_year": 2025, "jurisdiction": form.code, "level": level, "return_type": kind, "form": key,
               "title": form.title,
               "source": "unverified, no pinned official copy" if form.label == entry_states.UNVERIFIED_LABEL else "official, hash-pinned",
               "calculation": "calculates, partial review workpaper", "entry_screen": "yes",
               "required_inputs": "; ".join(f.caption for f in fields if f.required), "what_it_figures": "",
               "print_map": f"official form, {sum(len(p['lines']) for p in parts)} lines" if parts else "no map",
               "package": "official form review copy" if parts else "text workpaper only",
               "tests": tests_for(module, key),
               "safe_behavior_when_incomplete": "Review copy only, filing blocked."}


def states_2026():
    from taxora.state_2026 import status_rows_2026
    for row in status_rows_2026():
        yield {"tax_year": 2026, "jurisdiction": row["code"], "level": "state", "return_type": "All", "form": "All state and local forms",
               "title": "All state and local forms", "source": row["blocker"], "calculation": "refused for 2026",
               "entry_screen": "no", "required_inputs": "", "what_it_figures": "", "print_map": "no map", "package": "none",
               "tests": tests_for("state_2026"), "safe_behavior_when_incomplete": "Refused; the 2025 package is not reused."}


def rows():
    sys.path.insert(0, str(ROOT))
    return [*federal_2025(), *states_2025(), *federal_2026(), *states_2026()]


def table(data):
    out = io.StringIO()
    writer = csv.DictWriter(out, COLUMNS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(data)
    return out.getvalue()


def _count(data, label):
    total = Counter((r["return_type"]) for r in data)
    calc = Counter(r["return_type"] for r in data if r["calculation"].startswith(("calculates", "provisional")))
    mapped = Counter(r["return_type"] for r in data if r["print_map"] != "no map")
    screen = Counter(r["return_type"] for r in data if r["entry_screen"] == "yes")
    lines = [f"## {label}", "", "| Return type | Forms | Entry screen | Calculates | Official form map |", "|---|---|---|---|---|"]
    lines += [f"| {kind} | {n} | {screen[kind]} | {calc[kind]} | {mapped[kind]} |" for kind, n in sorted(total.items())]
    return lines + [f"| **Total** | {len(data)} | {sum(screen.values())} | {sum(calc.values())} | {sum(mapped.values())} |", ""]


def summary(data):
    pick = lambda year, federal: [r for r in data if r["tax_year"] == year and (r["level"] == "federal") == federal]
    state25, fed26 = pick(2025, False), pick(2026, True)
    lines = ["# Coverage inventory, tax years 2025 and 2026", "",
             "Generated by `python scripts/coverage_inventory.py`. Do not edit by hand. Every form is a row in",
             "[coverage_inventory.csv](coverage_inventory.csv), with its source, inputs, print map, package and tests.", "",
             "No return is filing-ready and no reviewer sign-off is recorded. Taxora does not e-file.", "",
             "Return types come from form numbers and module names. \"Tests\" counts test files that name the form, which shows",
             "where to look and does not prove full coverage.", ""]
    lines += _count(pick(2025, True), "Federal, 2025")
    lines += _count(state25, "State and local, 2025")
    lines += _count(fed26, "Federal, 2026")
    lines += ["## State and local, 2026", "", f"{len(pick(2026, False))} jurisdictions, all refused: no official 2026 state source is pinned.", "",
              "## Gaps to work on", "", "### 2025 federal forms that only enter and print", ""]
    lines += [", ".join(r["title"] for r in data if r["calculation"] == "enter and print only") + ".", "",
              "### 2025 state and local forms with no official form map", ""]
    by_state = {}
    for r in state25:
        if r["print_map"] == "no map":
            by_state.setdefault(r["jurisdiction"], []).append(r["title"])
    lines += [f"- {code}: {', '.join(titles)}." for code, titles in sorted(by_state.items())]
    lines += ["", "### 2026 federal forms that calculate but have no official form map", "",
              ", ".join(r["title"] for r in fed26 if r["calculation"] != "refused for 2026" and r["print_map"] == "no map") + ".", "",
              "### 2026 federal forms with a pinned official PDF that are not built", "",
              ", ".join(r["title"] for r in fed26 if r["calculation"] == "refused for 2026" and "pinned" in r["source"]
                        and not r["source"].startswith("no")) + ".", "",
              "Missing 2026 sources and every search made for them are in [source_search_2026.csv](source_search_2026.csv).", ""]
    return "\n".join(lines)


def main(argv):
    data = rows()
    files = {TABLE: table(data), SUMMARY: summary(data)}
    if "--check" in argv:
        stale = [p.name for p, text in files.items() if not p.is_file() or p.read_text(encoding="utf-8") != text]
        print("stale: " + ", ".join(stale) if stale else "coverage inventory is current")
        return 1 if stale else 0
    for path, text in files.items():
        path.write_text(text, encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
