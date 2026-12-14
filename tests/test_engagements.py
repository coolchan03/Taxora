from datetime import date

import pytest

from taxora.clients import new_client_id
from taxora.documents import DocumentInfo
from taxora.engagements import EngagementError, EngagementLetter, ItemStatus, LetterStatus, build_organizer, render_template
from taxora.money import Money
from taxora.rollover import CarryItem, ClientYear, Dependent, Owner

TEMPLATE = "Dear {{client_name}},\nWe will prepare your {{year}} {{services}} return.\n"


def test_render_requires_every_value():
    text = render_template(TEMPLATE, {"client_name": "Synthetic Co", "year": "2023", "services": "1065"})
    assert "Synthetic Co" in text and "{{" not in text
    with pytest.raises(EngagementError):
        render_template(TEMPLATE, {"client_name": "Synthetic Co", "year": "", "services": "1065"})
    with pytest.raises(EngagementError):
        render_template(TEMPLATE, {"client_name": "X", "year": "2023", "services": "1065", "fee": "1"})


def test_letter_lifecycle():
    letter = EngagementLetter(new_client_id(), 2023, ("US 1065",), "synthetic body")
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
        EngagementLetter(new_client_id(), 2023, (), "x")


def test_organizer_from_prior_year():
    cid = new_client_id()
    docs = [DocumentInfo("D1", "h1", "w2.pdf", "application/pdf", 1, "W-2", 2022, "t"),
            DocumentInfo("D2", "h2", "ret.pdf", "application/pdf", 1, "prior_return", 2022, "t"),
            DocumentInfo("D3", "h3", "old.pdf", "application/pdf", 1, "1099-INT", 2020, "t")]
    prior = ClientYear(cid, 2022, "Synthetic", dependents=[Dependent("Kid", "child")],
                       owners=[Owner("O1", "A", "100", date(2020, 1, 1))],
                       carryforwards=[CarryItem("capital_loss", "US", 2021, ending=Money(500))])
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
