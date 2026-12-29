import checker
from checker import check_sentence, draft_passed, SentenceVerdict
from biography import Sentence

def test_draft_passed_when_all_supported():
    verdicts = [SentenceVerdict(reason="matches F1", is_supported="supported"),
                SentenceVerdict(reason="matches F2", is_supported="supported")]
    assert draft_passed(verdicts) is True

def test_draft_failed_when_one_unsupported():
    verdicts = [SentenceVerdict(reason="matches F1", is_supported="supported"),
                SentenceVerdict(reason="invented award", is_supported="unsupported")]
    assert draft_passed(verdicts) is False

def test_draft_failed_when_verdict_is_none():
    verdicts = [SentenceVerdict(reason="matches F1", is_supported="supported"), None]
    assert draft_passed(verdicts) is False

def test_check_sentence_returns_none_when_llm_fails(monkeypatch):
    def fake_call_llm(**kwargs):
        raise RuntimeError("connection lost")
    monkeypatch.setattr(checker, "call_llm", fake_call_llm)
    facts = [{"id": "F1", "fact": "she was born in Bristol", "quote": "born in Bristol"}]
    sentence = Sentence(text="Eleanor Marsh was born in Bristol.", fact_ids=["F1"])
    assert check_sentence(sentence, facts) is None

def test_check_sentence_logs_only_error_type(monkeypatch, capsys):
    def fake_call_llm(**kwargs):
        SentenceVerdict.model_validate_json('{"reason": "Eleanor was born in Bristol"}')
    monkeypatch.setattr(checker, "call_llm", fake_call_llm)
    facts = [{"id": "F1", "fact": "she was born in Bristol", "quote": "born in Bristol"}]
    sentence = Sentence(text="Eleanor Marsh was born in Bristol.", fact_ids=["F1"])
    assert check_sentence(sentence, facts) is None
    assert capsys.readouterr().out == "[ERROR] ValidationError\n"
