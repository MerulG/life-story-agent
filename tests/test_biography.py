import json
from biography import count_words, check_draft, load_facts, Draft, Sentence

def test_count_words_adds_up_all_sentences():
    sentence_1 = Sentence(text="Eleanor Marsh was born in Bristol in 1931.", fact_ids=["F1"])
    sentence_2 = Sentence(text="She worked as a children's nurse for forty years.", fact_ids=["F2","F3"])
    draft = Draft(sentences=[sentence_1,sentence_2])
    assert count_words(draft) == 17



def test_check_draft_valid_draft_has_no_problems():
    facts = [{"id": "F1", "fact": "she was born in Bristol", "quote": "born in Bristol"}]
    draft = Draft(sentences=[Sentence(text="Eleanor Marsh was born in Bristol.", fact_ids=["F1"])])
    assert check_draft(draft, facts, 50) == []

def test_check_draft_flags_unknown_fact_id():
    facts = [{"id": "F1", "fact": "she was born in Bristol", "quote": "born in Bristol"}]
    draft = Draft(sentences=[Sentence(text="Eleanor Marsh was born in Bristol.", fact_ids=["F99"])])
    problems = check_draft(draft, facts, 50)
    assert len(problems) == 1
    assert "F99" in problems[0]

def test_check_draft_flags_draft_over_word_limit():
    facts = [{"id": "F1", "fact": "she was born in Bristol", "quote": "born in Bristol"}]
    draft = Draft(sentences=[Sentence(text="Eleanor Marsh was born in Bristol.", fact_ids=["F1"])])
    problems = check_draft(draft, facts, 3)
    assert len(problems) == 1
    assert "word limit" in problems[0]

def test_load_facts_numbers_facts_in_order(tmp_path):
    path = tmp_path / "facts.json"
    path.write_text(json.dumps([
        {"fact": "she was born in Bristol", "quote": "born in Bristol"},
        {"fact": "she was a nurse", "quote": "worked as a nurse"},
        {"fact": "she loved gardening", "quote": "loved her garden"},
    ]), encoding="utf-8")
    facts = load_facts(path)
    assert [fact["id"] for fact in facts] == ["F1", "F2", "F3"]
    assert facts[1]["fact"] == "she was a nurse"
