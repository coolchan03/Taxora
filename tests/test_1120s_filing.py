"""Form 1120-S return files saved by versions 1.0.15 to 1.0.22, which kept the mailing details in other places."""
import json

import pytest

from taxora import filing_copy
from taxora.diagnostics import DiagnosticError
from taxora.form1120s_filing import from_released
from test_1120s_filing_copy import mail_case, needs_templates, printed

ANSWERS = ("electing", "item_h", "gross_receipts_448c", "credited_to_2026")


def released():
    """`mail_case` as those versions saved it; they never asked for ANSWERS."""
    q = mail_case()
    filing = q.pop("filing")
    row = filing["section_199a"]["businesses"][0]
    q["mailing"]["irs_center"] = "Kansas City, MO"
    q["shareholder_addresses"] = filing["shareholder_addresses"]
    q["section_199a"] = {"trade": row["name"], **{key: row[key] for key in ("sstb", "qbi", "w2_wages", "ubia")}}
    return q


def answered():
    q, filing = released(), mail_case()["filing"]
    q["filing"] = {key: filing[key] for key in ANSWERS}
    return q


def test_a_released_file_prints_the_same_schedules_k1():
    q = mail_case()
    q["filing"]["irs_center"] = "Kansas City, MO"
    assert printed(from_released(answered())) == printed(q)


def test_translating_leaves_the_file_and_current_returns_alone():
    q = released()
    before = json.dumps(q)
    from_released(q)
    assert json.dumps(q) == before and from_released(mail_case()) == mail_case()


@needs_templates
def test_a_released_file_drafts_and_says_what_approval_still_needs(tmp_path):
    source, target = tmp_path / "in.json", tmp_path / "out.pdf"
    source.write_text(json.dumps(released()), encoding="utf-8")
    draft = filing_copy.make("1120s", source, target)
    with pytest.raises(DiagnosticError) as caught:
        filing_copy.make("1120s", source, target, reviewer="R", digest=draft["digest"])
    assert all(name in str(caught.value) for name in ANSWERS)
    source.write_text(json.dumps(answered()), encoding="utf-8")
    draft = filing_copy.make("1120s", source, target)
    assert filing_copy.make("1120s", source, target, reviewer="R", digest=draft["digest"])["path"]


def test_no_section_199a_business_and_damaged_parts_are_not_guessed():
    q = released()
    q["section_199a"] = {"none": True}
    assert from_released(q)["filing"]["section_199a"]["businesses"] == []
    q["section_199a"] = {"trade": "X", "other": "1"}
    with pytest.raises(DiagnosticError, match="section_199a"):
        from_released(q)
