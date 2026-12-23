import json
import facts
from facts import save_fact, write_facts_file
from tools import SaveFact

ANSWERS = ["My grandad Tom was a baker in Bristol for forty years.", "He loved fishing on Sundays."]

def test_save_fact_saves_fact_with_quote_in_answer(tmp_path, monkeypatch):
    path = tmp_path / "facts.json"
    monkeypatch.setattr(facts, "FACTS_PATH", path)
    saved = []
    args = SaveFact(fact="he was a baker in Bristol", quote="a baker in Bristol")
    result = save_fact(args, ANSWERS, saved)
    assert result.startswith("saved fact")
    assert saved == [{"fact": "he was a baker in Bristol", "quote": "a baker in Bristol"}]
    facts.write_facts_file(saved)
    assert json.loads(path.read_text()) == saved

def test_save_fact_rejects_quote_not_in_answers(tmp_path, monkeypatch):
    path = tmp_path / "facts.json"
    monkeypatch.setattr(facts, "FACTS_PATH", path)
    saved = []
    args = SaveFact(fact="he was a baker", quote="worked as a baker")
    result = save_fact(args, ANSWERS, saved)
    assert "incorrect" in result
    assert saved == []
    assert not path.exists()

def test_save_fact_rejects_empty_quote(tmp_path, monkeypatch):
    path = tmp_path / "facts.json"
    monkeypatch.setattr(facts, "FACTS_PATH", path)
    saved = []
    args = SaveFact(fact="he was a baker", quote="   ")
    result = save_fact(args, ANSWERS, saved)
    assert "empty" in result
    assert saved == []
    assert not path.exists()
