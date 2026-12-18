from datetime import date

import pytest

from types import SimpleNamespace as NS

from taxora.engagements import EngagementError, EngagementLetter, ItemStatus, LetterStatus, build_organizer, render_template

CLIENT = "client-synthetic-0001"


def doc(doc_id, filename, doc_type, tax_year):
    return NS(doc_id=doc_id, filename=filename, doc_type=doc_type, tax_year=tax_year)

TEMPLATE = "Dear {{client_name}},\nWe will prepare your {{year}} {{services}} return.\n"


def test_render_requires_every_value():
    text = render_template(TEMPLATE, {"client_name": "Synthetic Co", "year": "2023", "services": "1065"})
    assert "Synthetic Co" in text and "{{" not in text
    with pytest.raises(EngagementError):
        render_template(TEMPLATE, {"client_name": "Synthetic Co", "year": "", "services": "1065"})
    with pytest.raises(EngagementError):
        render_template(TEMPLATE, {"client_name": "X", "year": "2023", "services": "1065", "fee": "1"})


def test_letter_lifecycle():
    letter = EngagementLetter(CLIENT, 2023, ("US 1065",), "synthetic body")
    assert not letter.active
    with pytest.raises(EngagementError):
        letter.record_signature("prep", evidence_doc_id="d", signed_by="x", signed_on=date(2024, 1, 2))
    letter.mark_sent("prep")
    with pytest.raises(EngagementError):
        letter.record_signature("prep", evidence_doc_id="", signed_by="x", signed_on=date(2024, 1, 2))
    letter.record_signature("prep", evidence_doc_id="doc-1", signed_by="Synthetic Partner", signed_on=date(2024, 1, 2))
    assert letter.active and [h[2] for h in letter.history] == ["sent", "signed"]
    letter.withdraw("prep")
    assert letter.status is LetterStatus.WITHDRAWN
    with pytest.raises(EngagementError):
        EngagementLetter(CLIENT, 2023, (), "x")


def test_organizer_from_prior_year():
    cid = CLIENT
    docs = [doc("D1", "w2.pdf", "W-2", 2022),
            doc("D2", "ret.pdf", "prior_return", 2022),
            doc("D3", "old.pdf", "1099-INT", 2020)]
    prior = NS(dependents=[NS(name="Kid")],
               owners=[NS(owner_id="O1")],
               carryforwards=[NS(kind="capital_loss", jurisdiction="US", origin_year=2021, key="")])
    org = build_organizer(cid, 2023, prior_documents=docs, prior_year=prior)
    ids = [i.item_id for i in org.items]
    assert ids == ["doc-D1", "carry-capital_loss/US/2021", "dep-Kid", "ownership", "new-items"]
    assert [i.item_id for i in org.outstanding_documents()] == ["doc-D1", "ownership", "new-items"]
    org.item("doc-D1").answer("attached", documents=["D9"])
    org.item("dep-Kid").mark_not_applicable("moved out")
    assert org.progress() == (2, 5)
    assert org.item("doc-D1").status is ItemStatus.ANSWERED
    with pytest.raises(EngagementError):
        org.item("ownership").answer("")
    with pytest.raises(EngagementError):
        org.item("ownership").mark_not_applicable("")
