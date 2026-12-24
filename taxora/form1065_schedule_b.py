"""Form 1065 (2025) Schedule B, Other Information: answers, required entries, text preview.

The printed wording was first read from the IRS Assurance Testing System copy of Form 1065
(2025), https://www.irs.gov/pub/irs-wi/ty25-f1065-ats-scenario-a.pdf, and checked 2026-12-14
against the final form, https://www.irs.gov/pub/irs-prior/f1065--2025.pdf (pages 2-4). The only
difference is question 13b: the ATS copy asks for Form 8964 counts, while the final form and the
2025 instructions (page 28, "Question 13b. Reserved for future use.") reserve it, so 13b is not
asked here.
Question 4 keeps its existing small-partnership test in taxora.form1065_schedules, and
question 10 comes from taxora.form1065_schedule_b10. This module checks only what the
printed form itself asks: an entry that a "Yes" calls for is required, and an entry that
belongs to a "Yes" is refused after a "No". It decides no answer.
"""
import re

from .individual_payroll import WorkpaperError, cents, usd, guided
from taxora import unsupported_forms

SOURCE = "Form 1065 (2025) Schedule B, irs.gov/pub/irs-prior/f1065--2025.pdf pages 2-4"

ENTITY_TYPES = {"a": "Domestic general partnership", "b": "Domestic limited partnership",
                "c": "Domestic limited liability company", "d": "Domestic limited liability partnership",
                "e": "Foreign partnership", "f": "Other"}

TEXT = {
    "1": "What type of entity is filing this return?",
    "2a": "Did any foreign or domestic corporation, partnership (including any entity treated as a partnership), "
          "trust, or tax-exempt organization, or any foreign government own, directly or indirectly, an interest of "
          "50% or more in the profit, loss, or capital of the partnership?",
    "2b": "Did any individual or estate own, directly or indirectly, an interest of 50% or more in the profit, loss, "
          "or capital of the partnership?",
    "3a": "Own directly 20% or more, or own, directly or indirectly, 50% or more, of the total voting power of all "
          "classes of stock entitled to vote of any foreign or domestic corporation?",
    "3b": "Own directly an interest of 20% or more, or own, directly or indirectly, an interest of 50% or more, in "
          "the profit, loss, or capital in any foreign or domestic partnership (including an entity treated as a "
          "partnership) or in the beneficial interest of a trust?",
    "4": "Does the partnership satisfy all four of the following conditions?",
    "5": "Is this partnership a publicly traded partnership, as defined in section 469(k)(2)?",
    "6": "During the tax year, did the partnership have any debt that was canceled, was forgiven, or had the terms "
         "modified so as to reduce the principal amount of the debt?",
    "7": "Has this partnership filed, or is it required to file, Form 8918, Material Advisor Disclosure Statement, "
         "to provide information on any reportable transaction?",
    "8": "At any time during calendar year 2025, did the partnership have an interest in or a signature or other "
         "authority over a financial account in a foreign country (such as a bank account, securities account, or "
         "other financial account)?",
    "9": "At any time during the tax year, did the partnership receive a distribution from, or was it the grantor "
         "of, or transferor to, a foreign trust?",
    "11": "Check this box if, during the current or prior tax year, the partnership distributed any property "
          "received in a like-kind exchange or contributed such property to another entity (other than disregarded "
          "entities wholly owned by the partnership throughout the tax year)",
    "12": "At any time during the tax year, did the partnership distribute to any partner a tenancy-in-common or "
          "other undivided interest in partnership property?",
    "13a": "If the partnership is required to file Form 8858, Information Return of U.S. Persons With Respect to "
           "Foreign Disregarded Entities (FDEs) and Foreign Branches (FBs), enter the number of Forms 8858 attached.",
    "13b": "Reserved for future use",
    "14": "Does the partnership have any foreign partners?",
    "15": "Enter the number of Forms 8865, Return of U.S. Persons With Respect to Certain Foreign Partnerships, "
          "attached to this return",
    "16a": "Did you make any payments in 2025 that would require you to file Form(s) 1099?",
    "16b": "If \"Yes,\" did you or will you file required Form(s) 1099?",
    "17": "Enter the number of Forms 5471, Information Return of U.S. Persons With Respect to Certain Foreign "
          "Corporations, attached to this return.",
    "18": "Enter the number of partners that are foreign governments under section 892",
    "19": "During the partnership's tax year, did the partnership make any payments, or receive any payments "
          "allocable to foreign partners, that would require it to file Forms 1042 and 1042-S under chapter 3 "
          "(sections 1441 through 1464) or chapter 4 (sections 1471 through 1474)?",
    "20": "Was the partnership a specified domestic entity required to file Form 8938 for the tax year?",
    "21": "Is the partnership a section 721(c) partnership, as defined in Regulations section 1.721(c)-1(b)(14)?",
    "22": "During the tax year, did the partnership pay or accrue any interest or royalty for which one or more "
          "partners are not allowed a deduction under section 267A?",
    "23": "Did the partnership have an election under section 163(j) for any real property trade or business or "
          "any farming business in effect during the tax year?",
    "24a": "The partnership owns a pass-through entity with current, or prior year carryover, excess business "
           "interest expense.",
    "24b": "The partnership's aggregate average annual gross receipts (determined under section 448(c)) for the 3 "
           "tax years preceding the current tax year are more than $31 million and the partnership has business "
           "interest expense.",
    "24c": "The partnership is a tax shelter (see instructions) and the partnership has business interest expense.",
    "25": "Does the partnership intend to self-certify as a qualified opportunity fund?",
    "26": "Enter the number of foreign partners subject to section 864(c)(8) as a result of transferring all or a "
          "portion of an interest in the partnership or of receiving a distribution from the partnership",
    "27": "At any time during the tax year, were there any transfers between the partnership and its partners "
          "subject to the disclosure requirements of Regulations section 1.707-8?",
    "28": "Since December 22, 2017, did a foreign corporation directly or indirectly acquire substantially all of "
          "the properties constituting a trade or business of your partnership, and was the ownership percentage "
          "(by vote or value) for purposes of section 7874 greater than 50%?",
    "29a": "Is the partnership required to file Form 7208 under the applicable foreign corporation rules?",
    "29b": "Is the partnership required to file Form 7208 under the covered surrogate foreign corporation rules?",
    "30": "At any time during this tax year, did the partnership (a) receive (as a reward, award, or payment for "
          "property or services); or (b) sell, exchange, or otherwise dispose of a digital asset (or financial "
          "interest in a digital asset)?",
    "31": "Reserved for future use",
    "32": "Check this box if an election out of subchapter K under section 761 is being made.",
    "33": "Is the partnership electing out of the centralized partnership audit regime under section 6221(b)?",
}

YES_NO = ("2a", "2b", "3a", "3b", "4", "5", "6", "7", "8", "9", "12", "14", "16a", "19", "20", "21", "22", "23",
          "24a", "24b", "24c", "25", "27", "28", "29a", "29b", "30", "33")
BOXES = ("11", "32")
COUNTS = ("13a", "15", "17", "18", "26")
KEYS = ("1", "1_other", *YES_NO, "16b", *BOXES, *COUNTS, "3a_rows", "3b_rows", "8_country",
        "14_forms_8805", "22_amount", "25_amount", "28_percent", "33_schedule_b2_total")
PCT = re.compile(r"(?:100|[0-9]{1,2})(?:\.[0-9]{1,4})?")


def _yn(answers, k):
    v = answers[k]
    if type(v) is not bool:
        raise guided("Schedule B (Form 1065)", f"question {k}",
            f"Schedule B question {k} needs Yes or No.",
            f"Set answers[\"{k}\"] to true (Yes) or false (No).")
    return v


def _count(v, label):
    if type(v) is not int or isinstance(v, bool) or not 0 <= v <= 100000:
        raise guided("Schedule B (Form 1065)", label,
            f"Schedule B {label} needs a whole number.",
            f"Enter a whole number from 0 to 100,000 for {label}.")
    return v


def _pct(v, label):
    if type(v) is not str or not PCT.fullmatch(v) or float(v) > 100:
        raise guided("Schedule B (Form 1065)", label,
            f"Schedule B {label} needs a percentage from 0 to 100.",
            f"Enter {label} as a percentage string from 0 to 100 with at most four decimals.")
    return v


def _text(v, label, required=True):
    if v is None and not required:
        return None
    if type(v) is not str or not v.strip() or len(v) > 200:
        raise guided("Schedule B (Form 1065)", label,
            f"Schedule B {label} needs an entry.",
            f"Enter {label} as 1 to 200 characters.")
    return v.strip()


def _only_if(flag, value, label):
    if not flag and value is not None:
        raise guided("Schedule B (Form 1065)", label,
            f"Schedule B {label} is entered only after a Yes.",
            f"Set {label} to null, or change its question's answer to Yes if that is the fact.")
    if flag and value is None:
        raise guided("Schedule B (Form 1065)", label,
            f"Schedule B {label} is required after a Yes.",
            f"Enter {label}; the question it belongs to is answered Yes.")


def _text_for(tax_year):
    if type(tax_year) is not int or tax_year not in (2024, 2025):
        raise guided("Schedule B (Form 1065)", "tax year",
            "Form 1065 Schedule B supports tax years 2024 and 2025.",
            "Set tax_year to 2024 or 2025.")
    if tax_year == 2025:
        return TEXT
    out = dict(TEXT)
    out["8"] = out["8"].replace("calendar year 2025", "calendar year 2024")
    out["16a"] = out["16a"].replace("in 2025", "in 2024")
    out["24b"] = out["24b"].replace("more than $31 million", "more than $30 million")
    out["25"] = "Is the partnership attaching Form 8996 to certify as a Qualified Opportunity Fund?"
    return out


def schedule_b(answers, question_10, tax_year=2025):
    """Validate the answers and return the Schedule B model with its required attachments.

    The 2024 Form 1065 Schedule B (f1065--2024.pdf pages 2-4) has the same
    question numbers 1-33 as 2025. Questions 24b, 25, 8 and 16a differ only in
    the printed text (2024: $30 million, attaching Form 8996, calendar year 2024,
    payments in 2024); the Yes/No rules and required entries are the same.
    """
    _text_for(tax_year)
    if type(answers) is dict and {"4a", "4b", "4a_rows", "4b_rows"} & set(answers):
        raise guided("Schedule B (Form 1065)", "4",
            "Schedule B has no question 4a or 4b on the 2025 Form 1065 (f1065--2025.pdf, "
            "page 2). Question 4 is one Yes or No on whether the partnership meets all four "
            "conditions (a-d); enter question 4 only. There is no 4a/4b statement to attach.",
            "Remove 4a, 4b and their rows, and answer question 4 once with true or false.")
    if type(answers) is not dict or set(answers) != set(KEYS):
        raise guided("Schedule B (Form 1065)", "answers",
            "Schedule B needs every question's answer field.",
            f"Give answers with exactly these keys, using null where an entry does not apply: {', '.join(KEYS)}.")
    if type(question_10) is not dict or not {"10a", "10b", "10c", "10d"} <= set(question_10):
        raise guided("Schedule B (Form 1065)", "10",
            "Schedule B question 10 comes from the question 10 workpaper.",
            "Pass the result of the question 10 workpaper (question_10) with its 10a-10d answers.")
    out, attach = {}, []
    if answers["1"] not in ENTITY_TYPES:
        raise guided("Schedule B (Form 1065)", "1",
            "Schedule B question 1 needs one entity type box (a-f).",
            "Set question 1 to one letter, \"a\" through \"f\".")
    out["1"] = answers["1"]
    _only_if(answers["1"] == "f", answers["1_other"], "question 1 'Other' description")
    if answers["1"] == "f":
        out["1_other"] = _text(answers["1_other"], "question 1 'Other' description")
    for k in YES_NO:
        out[k] = _yn(answers, k)
    for k in BOXES:
        if type(answers[k]) is not bool:
            raise guided("Schedule B (Form 1065)", f"question {k}",
                f"Schedule B question {k} is a checkbox (true or false).",
                f"Set answers[\"{k}\"] to true if the box is checked, otherwise false.")
        out[k] = answers[k]
    for k in COUNTS:
        out[k] = _count(answers[k], f"question {k}")
    if out["2a"] or out["2b"]:
        attach.append("Schedule B-1, Information on Partners Owning 50% or More of the Partnership")
    for k, cols in (("3a", ("name", "ein", "country", "percent_voting_stock")),
                    ("3b", ("name", "ein", "entity_type", "country", "max_percent_profit_loss_capital"))):
        rows = answers[f"{k}_rows"]
        if type(rows) is not list or len(rows) > 500:
            raise guided("Schedule B (Form 1065)", f"question {k} table",
                f"Schedule B question {k} table must be a list.",
                f"Give answers[\"{k}_rows\"] as a list of no more than 500 rows.")
        _only_if(out[k], rows if rows else None, f"question {k} table")
        out[f"{k}_rows"] = []
        for r in rows or []:
            if type(r) is not dict or set(r) != set(cols):
                raise guided("Schedule B (Form 1065)", f"question {k} table",
                    f"Schedule B question {k} rows need columns {', '.join(cols)}.",
                    f"Give each question {k} row exactly the columns {', '.join(cols)}.")
            row = {c: _text(r[c], f"question {k} {c}", required=c != "ein") for c in cols[:-1]}
            if row["ein"] is not None and not re.fullmatch(r"[0-9]{2}-[0-9]{7}", row["ein"]):
                raise guided("Schedule B (Form 1065)", f"question {k} EIN",
                    f"Schedule B question {k} EIN must be NN-NNNNNNN.",
                    f"Enter the question {k} row EIN as NN-NNNNNNN, or null.")
            row[cols[-1]] = _pct(r[cols[-1]], f"question {k} percentage")
            out[f"{k}_rows"].append(row)
    _only_if(out["8"], answers["8_country"], "question 8 foreign country")
    out["8_country"] = _text(answers["8_country"], "question 8 foreign country", required=False)
    _only_if(out["14"], answers["14_forms_8805"], "question 14 number of Forms 8805")
    out["14_forms_8805"] = None if answers["14_forms_8805"] is None else _count(answers["14_forms_8805"], "question 14")
    if out["16a"]:
        if type(answers["16b"]) is not bool:
            raise guided("Schedule B (Form 1065)", "16b",
                "Schedule B question 16b needs Yes or No after a Yes on 16a.",
                "Set question 16b to true or false.")
    elif answers["16b"] is not None:
        raise guided("Schedule B (Form 1065)", "16b",
            "Schedule B question 16b is answered only after a Yes on 16a.",
            "Set question 16b to null, or change 16a to Yes if that is the fact.")
    out["16b"] = answers["16b"]
    _only_if(out["22"], answers["22_amount"], "question 22 disallowed deductions")
    out["22_amount"] = None if answers["22_amount"] is None else usd(cents(answers["22_amount"]))
    if not out["25"] and answers["25_amount"] is not None:
        raise guided("Schedule B (Form 1065)", "25",
            "Schedule B question 25 amount is entered only after a Yes.",
            "Set 25_amount to null, or change question 25 to Yes if that is the fact.")
    out["25_amount"] = None if answers["25_amount"] is None else usd(cents(answers["25_amount"]))
    if out["25"]:
        attach.append("Form 8996, Qualified Opportunity Fund")
    p = answers["28_percent"]
    _only_if(out["28"], p, "question 28 ownership percentages")
    if p is not None and (type(p) is not dict or set(p) != {"by_vote", "by_value"}):
        raise guided("Schedule B (Form 1065)", "28",
            "Schedule B question 28 needs by_vote and by_value.",
            "Give 28_percent with exactly by_vote and by_value.")
    out["28_percent"] = None if p is None else {
        "by_vote": _pct(p["by_vote"], "question 28 by vote"),
        "by_value": _pct(p["by_value"], "question 28 by value")}
    if out["24a"] or out["24b"] or out["24c"]:
        attach.append("Form 8990")
    if out["29a"] or out["29b"]:
        attach.append("Form 7208")
    _only_if(out["33"], answers["33_schedule_b2_total"], "question 33 Schedule B-2 Part III line 3 total")
    out["33_schedule_b2_total"] = (None if answers["33_schedule_b2_total"] is None
                                   else _count(answers["33_schedule_b2_total"], "question 33 Schedule B-2 total"))
    if out["33"]:
        attach.append("Schedule B-2 (Form 1065)")
    out["10"] = question_10
    for k in ("10b", "10c", "10d"):
        if question_10[k]["answer"]:
            attach.append(f"Statement for question {k}: computation and allocation of each basis adjustment")
    source = (SOURCE if tax_year == 2025 else
              "Form 1065 (2024) Schedule B, irs.gov/pub/irs-prior/f1065--2024.pdf pages 2-4")
    model = {"answers": out, "attachments": attach,
             "partnership_representative_required": not out["33"], "source": source}
    unverified = []
    if unsupported_forms.is_unverified_2025(tax_year, "8858") and type(answers["13a"]) is int and answers["13a"] > 0:
        unverified.append(unsupported_forms.warning("8858", "Schedule B line 13a"))
    if unsupported_forms.is_unverified_2025(tax_year, "8938") and answers["20"] is True:
        unverified.append(unsupported_forms.warning("8938", "Schedule B line 20"))
    if unverified:
        model["unverified_forms"] = unverified
    return model


def render_text(model, tax_year=2025):
    """Plain-text preview of Schedule B in printed order."""
    text = _text_for(tax_year)
    a = model["answers"]
    yn = lambda v: "Yes" if v else "No"
    lines = [f"Schedule B  Other Information (Form 1065, {tax_year}) - preview, not a filing copy"]
    if model.get("unverified_forms"):
        lines.append(unsupported_forms.HEADER_WARNING.upper())
    lines += [
             f"1  {text['1']}  {a['1']}. {ENTITY_TYPES[a['1']]}" + (f": {a['1_other']}" if a.get("1_other") else "")]
    order = ["2a", "2b", "3a", "3b", "4", "5", "6", "7", "8", "9", "10", "11", "12", "13a", "13b", "14", "15", "16a",
             "16b", "17", "18", "19", "20", "21", "22", "23", "24a", "24b", "24c", "25", "26", "27", "28", "29a", "29b",
             "30", "31", "32", "33"]
    for k in order:
        if k == "10":
            q = a["10"]
            lines.append(f"10a  Section 754 election  {yn(q['10a']['answer'])}"
                         + (f"  effective {q['10a']['effective_date']}" if q["10a"]["answer"] else ""))
            for s in ("10b", "10c"):
                lines.append(f"{s}  {yn(q[s]['answer'])}" + (f"  ${q[s]['net_positive']}  (${q[s]['net_negative']})"
                                                             if q[s]["answer"] else ""))
            lines.append(f"10d  {yn(q['10d']['answer'])}" + (f"  ${q['10d']['total']}" if q["10d"]["answer"] else ""))
            lines.append("10e  Reserved for future use")
            continue
        if k == "31":
            lines.append("31  Reserved for future use")
            continue
        if k == "13b":
            lines.append("13b  Reserved for future use")
            continue
        v = a[k]
        shown = ("[X]" if v else "[ ]") if k in BOXES else (str(v) if k in COUNTS else
                                                            ("" if v is None else yn(v)))
        extra = {"8": a["8_country"], "14": a["14_forms_8805"], "22": a["22_amount"] and f"${a['22_amount']}",
                 "25": a["25_amount"] and f"${a['25_amount']}",
                 "28": a["28_percent"] and f"vote {a['28_percent']['by_vote']}%, value {a['28_percent']['by_value']}%",
                 "33": a["33_schedule_b2_total"]}.get(k)
        lines.append(f"{k}  {text[k]}  {shown}" + (f"  {extra}" if extra not in (None, "") else ""))
        for r in a.get(f"{k}_rows", []) if k in ("3a", "3b") else []:
            lines.append("     " + " | ".join("" if v is None else str(v) for v in r.values()))
    if model["attachments"]:
        lines.append("Attachments: " + "; ".join(model["attachments"]))
    if model["partnership_representative_required"]:
        lines.append("Complete the Designation of Partnership Representative.")
    return "\n".join(lines)


# Designation of Partnership Representative (Form 1065 (2025) page 4; 2025 i1065 p. 29,
# "Designated Partnership Representative (PR)"): unless the partnership elects out of the
# centralized audit regime (question 33 Yes), give the PR's name, U.S. address and U.S. phone.
# "If an entity is designated as the PR, the partnership must also appoint an individual to act
# on the entity's behalf (a DI)." Substantial presence in the United States is the preparer's
# call; this only checks that each printed entry is present.
PERSON = ("first_name", "last_name", "street", "city", "state", "zip", "phone")
STATE = re.compile(r"[A-Z]{2}")
ZIP = re.compile(r"[0-9]{5}(?:-[0-9]{4})?")
PHONE = re.compile(r"[0-9]{3}-[0-9]{3}-[0-9]{4}")


def _person(row, label, entity=False):
    if type(row) is not dict or set(row) != set(PERSON):
        raise guided("Schedule B (Form 1065)", f"Designation of Partnership Representative, {label}",
            f"The {label} needs {', '.join(PERSON)}.",
            f"Give the {label} exactly these keys: {', '.join(PERSON)}.")
    out = {}
    for k in PERSON:
        if k == "last_name" and entity:
            if row[k] is not None:
                raise guided("Schedule B (Form 1065)", f"Designation of Partnership Representative, {label}",
                    f"The {label} is an entity; its name goes in first_name and last_name is left empty.",
                    "Put the entity's name in first_name and set last_name to null.")
            out[k] = None
            continue
        out[k] = _text(row[k], f"{label} {k.replace('_', ' ')}")
    for k, pattern, what in (("state", STATE, "a two-letter state code"), ("zip", ZIP, "a ZIP code"),
                             ("phone", PHONE, "a U.S. phone number as NNN-NNN-NNNN")):
        if not pattern.fullmatch(out[k]):
            raise guided("Schedule B (Form 1065)", f"Designation of Partnership Representative, {label}",
                f"The {label} {k} needs {what}.",
                f"Correct the {label} {k} to {what}.")
    return out


def partnership_representative(given, model):
    """Validate the PR designation against Schedule B question 33.

    given: None or {"entity": bool, "representative": person, "designated_individual": person or None}.
    Returns None when nothing is given; the caller leaves an open item if one is required.
    """
    required = model["partnership_representative_required"]
    if given is None:
        return None
    if not required:
        raise guided("Schedule B (Form 1065)", "33",
            "The partnership representative is designated only when question 33 is No.",
            "Remove partnership_representative, or change question 33 to No if the partnership does not elect out.")
    if type(given) is not dict or set(given) != {"entity", "representative", "designated_individual"}:
        raise guided("Schedule B (Form 1065)", "Designation of Partnership Representative",
            "partnership_representative needs entity, representative and designated_individual.",
            "Give partnership_representative with exactly entity, representative and designated_individual.")
    if type(given["entity"]) is not bool:
        raise guided("Schedule B (Form 1065)", "Designation of Partnership Representative",
            "Say whether the partnership representative is an entity (true or false).",
            "Set entity to true or false.")
    pr = _person(given["representative"], "partnership representative", entity=given["entity"])
    di = given["designated_individual"]
    if given["entity"] and di is None:
        raise guided("Schedule B (Form 1065)", "Designation of Partnership Representative, designated individual",
            "An entity partnership representative needs a designated individual (DI).",
            "Enter designated_individual with the individual's name, U.S. address and phone.")
    if not given["entity"] and di is not None:
        raise guided("Schedule B (Form 1065)", "Designation of Partnership Representative, designated individual",
            "A designated individual is named only when the partnership representative is an entity.",
            "Set designated_individual to null, or set entity to true if the representative is an entity.")
    return {"entity": given["entity"], "representative": pr,
            "designated_individual": None if di is None else _person(di, "designated individual")}
