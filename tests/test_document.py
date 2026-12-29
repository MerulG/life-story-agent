from pathlib import Path
from types import SimpleNamespace
import pytest
import document
from document import read_document, extract_facts, ExtractedFacts
from tools import SaveFact

PROJECT_DIR = Path(__file__).parent.parent

def test_read_document_squashes_whitespace_in_txt(tmp_path):
    path = tmp_path / "notes.txt"
    path.write_text("Ruth loved   her garden.\n\nShe kept   bees.\n", encoding="utf-8")
    assert read_document(path) == "Ruth loved her garden. She kept bees."

def test_read_document_reads_pdf_and_docx():
    for name in ["eulogy.pdf", "eulogy.docx"]:
        assert "Ruth Ellison" in read_document(PROJECT_DIR / name)

def test_read_document_rejects_csv(tmp_path):
    path = tmp_path / "notes.csv"
    path.write_text("name,age\nRuth,80\n", encoding="utf-8")
    with pytest.raises(ValueError):
        read_document(path)

def test_extract_facts_drops_fact_with_quote_not_in_text(monkeypatch):
    text = "Ruth Ellison taught piano for thirty years and kept bees in her garden."
    parsed = ExtractedFacts(save_facts=[
        SaveFact(fact="she taught piano for thirty years", quote="taught piano for thirty years"),
        SaveFact(fact="she played the violin", quote="played the violin"),
    ])
    def fake_call_llm(**kwargs):
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(parsed=parsed))])
    monkeypatch.setattr(document, "call_llm", fake_call_llm)
    assert extract_facts(text) == [{"fact": "she taught piano for thirty years", "quote": "taught piano for thirty years"}]

def test_extract_facts_keeps_quote_across_line_break(monkeypatch):
    text = "Ruth Ellison worked as\na nurse."
    parsed = ExtractedFacts(save_facts=[SaveFact(fact="she was a nurse", quote="worked as a nurse")])
    def fake_call_llm(**kwargs):
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(parsed=parsed))])
    monkeypatch.setattr(document, "call_llm", fake_call_llm)
    assert extract_facts(text) == [{"fact": "she was a nurse", "quote": "worked as a nurse"}]

def test_extract_facts_logs_rejected_quote_without_its_words(monkeypatch, capsys):
    parsed = ExtractedFacts(save_facts=[SaveFact(fact="she played the violin", quote="played the violin")])
    def fake_call_llm(**kwargs):
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(parsed=parsed))])
    monkeypatch.setattr(document, "call_llm", fake_call_llm)
    assert extract_facts("Ruth Ellison taught piano.") == []
    assert capsys.readouterr().out == "[REJECTED] quote not found in the text\n"
