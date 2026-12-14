import json

import pytest

from taxora.extraction import ExtractionError, FieldSpec, OllamaClient, build_prompt, extract, parse_model_output

SPECS = [FieldSpec("wages", "Box 1", "money"), FieldSpec("year", "Tax year", "year")]
PAGES = {1: "Synthetic statement 2023\nBox 1 12,000.00"}


class FakeOcr:
    name = "fake-ocr"

    def read(self, data, media_type):
        return PAGES


class FakeLlm:
    name = "fake-llm"

    def __init__(self, answer):
        self.answer = answer
        self.prompts = []

    def generate(self, prompt):
        self.prompts.append(prompt)
        return self.answer


def answer(*fields):
    return json.dumps({"fields": [dict(zip(("name", "value", "page", "box"), f)) for f in fields]})


def test_happy_path():
    llm = FakeLlm(answer(("wages", "12000.00", 1, "1"), ("year", "2023", 1, "header")))
    pages, fields, report = extract(b"x", "application/pdf", "synthetic statement", SPECS, ocr=FakeOcr(), llm=llm,
                                    expected_year=2023)
    assert [f.name for f in fields] == ["wages", "year"] and report.diagnostics == []
    assert fields[0].extractor == "fake-ocr+fake-llm"
    assert "do not calculate, guess" in llm.prompts[0]


def test_hallucinated_value_flagged():
    llm = FakeLlm(answer(("wages", "13000.00", 1, "1")))
    _, _, report = extract(b"x", "application/pdf", "s", SPECS, ocr=FakeOcr(), llm=llm)
    assert {d.code for d in report.blockers()} == {"EXTRACT_NOT_IN_SOURCE"}


@pytest.mark.parametrize("raw", [
    "not json",
    json.dumps({"fields": [], "extra": 1}),
    json.dumps({"fields": [{"name": "other", "value": "1", "page": 1, "box": "1"}]}),
    '{"fields": [{"name": "wages", "value": 12000.5, "page": 1, "box": "1"}]}',
    json.dumps({"fields": [{"name": "wages", "value": "1", "page": "1", "box": "1"}]}),
])
def test_strict_parsing(raw):
    with pytest.raises(ExtractionError):
        parse_model_output(raw, SPECS, extractor="x")
    _, fields, report = extract(b"x", "a", "s", SPECS, ocr=FakeOcr(), llm=FakeLlm(raw))
    assert fields == [] and "EXTRACT_BAD_OUTPUT" in {d.code for d in report.diagnostics}


def test_ai_is_optional():
    _, fields, report = extract(b"x", "a", "s", SPECS, ocr=None, llm=None)
    assert fields == [] and report.is_fileable()
    pages, fields, _ = extract(b"x", "a", "s", SPECS, ocr=FakeOcr(), llm=None)
    assert pages == PAGES and fields == []


def test_only_local_ollama():
    OllamaClient("small-model")
    OllamaClient("small-model", "http://localhost:11434")
    with pytest.raises(ExtractionError):
        OllamaClient("small-model", "https://example.com")
    with pytest.raises(ExtractionError):
        FieldSpec("x", "y", "float")


def test_prompt_contains_pages_in_order():
    p = build_prompt("s", SPECS, {2: "second", 1: "first"})
    assert p.index("PAGE 1") < p.index("PAGE 2")
