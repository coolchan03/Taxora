import pytest

from taxora.clients import new_client_id
from taxora.documents import DocStatus, DocumentError, DocumentStore, ExtractedField, FieldDecision, validate_extraction
from taxora.graph import ComputedNode, Graph, InputNode
from taxora.money import Money
from taxora.store import StaticKeyProvider, TaxoraFile

# Entirely synthetic "document" text.
PAGE1 = "Synthetic Wage Statement 2023\nEmployee SSN XXX-XX-6789\nBox 1 Wages 52,345.67\nBox 2 Withheld 4,100.00"
FIELDS = [
    ExtractedField("year", "2023", 1, "header", "year", "0.99"),
    ExtractedField("tin", "6789", 1, "a", "tin_last4", "0.99"),
    ExtractedField("wages", "52345.67", 1, "1", "money", "0.97"),
    ExtractedField("withheld", "4100", 1, "2", "money", "0.95"),
]


@pytest.fixture
def docs(tmp_path):
    f = TaxoraFile.create(tmp_path / "S.taxora", client_id=new_client_id(), client_code="S",
                          entity_type="individual", key_provider=StaticKeyProvider(b"k" * 32))
    yield DocumentStore(f)
    f.close()


def test_validation_passes_on_grounded_fields():
    r = validate_extraction(FIELDS, {1: PAGE1}, expected_year=2023, tin_last4="6789")
    assert r.diagnostics == []


def test_invented_values_wrong_year_and_taxpayer_caught():
    bad = [ExtractedField("wages", "99999.00", 1, "1", "money"),
           ExtractedField("year", "2023", 1, "h", "year"),
           ExtractedField("tin", "6789", 1, "a", "tin_last4"),
           ExtractedField("nobox", "2023", 3, "", "text")]
    codes = {d.code for d in validate_extraction(bad, {1: PAGE1}, expected_year=2022, tin_last4="1111").diagnostics}
    assert {"EXTRACT_NOT_IN_SOURCE", "EXTRACT_WRONG_YEAR", "EXTRACT_WRONG_TAXPAYER", "EXTRACT_NO_EVIDENCE"} <= codes


def test_duplicate_documents(docs):
    a, d1 = docs.add(b"%PDF synthetic", filename="w2.pdf", media_type="application/pdf", doc_type="W-2", tax_year=2023, author="p")
    b, d2 = docs.add(b"%PDF synthetic", filename="w2-copy.pdf", media_type="application/pdf", doc_type="W-2", tax_year=2023, author="p")
    assert d1 == [] and a.doc_id == b.doc_id and d2[0].code == "DOC_DUPLICATE"
    assert docs.content(a.doc_id) == b"%PDF synthetic"
    assert len(docs.list()) == 1


def test_review_before_post_and_graph_sources(docs):
    info, _ = docs.add(b"synthetic", filename="w2.pdf", media_type="application/pdf", doc_type="W-2", tax_year=2023, author="p")
    docs.record_extraction(info.doc_id, {1: PAGE1}, FIELDS, author="p", tin_last4="6789")
    with pytest.raises(DocumentError):
        docs.post(info.doc_id, {"wages": "w2.wages"}, author="p")
    docs.review(info.doc_id, [FieldDecision("year", "accept", "rev"), FieldDecision("tin", "accept", "rev"),
                              FieldDecision("wages", "accept", "rev")], author="rev")
    assert docs.list()[0].status == DocStatus.EXTRACTED.value  # withheld not reviewed yet
    docs.review(info.doc_id, [FieldDecision("withheld", "correct", "rev", "4100.50", "box shows cents")], author="rev")
    inputs = docs.post(info.doc_id, {"wages": "w2.wages", "withheld": "w2.withheld"}, author="rev")
    assert inputs["w2.wages"][0] == Money("52345.67")
    assert inputs["w2.withheld"][0] == Money("4100.50")
    g = Graph([InputNode("w2.wages"), InputNode("w2.withheld"),
               ComputedNode("total", ("w2.wages", "w2.withheld"), lambda a, b: a + b, "synthetic")])
    ev = g.evaluate(inputs)
    assert ev.trace("total")["inputs"][0]["source"] == f"document:{info.doc_id} p1 box 1"
    assert docs.list()[0].status == DocStatus.POSTED.value


def test_critical_field_cannot_be_accepted_as_read(docs):
    info, _ = docs.add(b"synthetic2", filename="x.pdf", media_type="application/pdf", doc_type="W-2", tax_year=2023, author="p")
    fields = [ExtractedField("wages", "99999.00", 1, "1", "money")]
    docs.record_extraction(info.doc_id, {1: PAGE1}, fields, author="p")
    docs.review(info.doc_id, [FieldDecision("wages", "accept", "rev")], author="rev")
    with pytest.raises(DocumentError):
        docs.post(info.doc_id, {"wages": "w2.wages"}, author="rev")
    docs.review(info.doc_id, [FieldDecision("wages", "correct", "rev", "52345.67", "read from box 1")], author="rev")
    assert docs.post(info.doc_id, {"wages": "w2.wages"}, author="rev")["w2.wages"][0] == Money("52345.67")


def test_decision_rules():
    with pytest.raises(DocumentError):
        FieldDecision("x", "maybe", "rev")
    with pytest.raises(DocumentError):
        FieldDecision("x", "correct", "rev", "1")
