from types import SimpleNamespace
from fastapi.testclient import TestClient
from openai.types.chat import ChatCompletionMessage
import api
import checker
import interview
from biography import Draft, Sentence
from checker import SentenceVerdict

client = TestClient(api.app)

FACTS = [{"fact": "she was born in Bristol", "quote": "born in Bristol"},
         {"fact": "she was a nurse", "quote": "worked as a nurse"}]

def fake_question(monkeypatch, question):
    def fake_call_llm(*args, **kwargs):
        message = ChatCompletionMessage(role="assistant", content=question)
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])
    monkeypatch.setattr(interview.llm, "call_llm", fake_call_llm)

def test_health_returns_ok():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_interview_turn_starts_new_interview(monkeypatch):
    fake_question(monkeypatch, "Hello, what was their name?")
    response = client.post("/interview/turn", json={})
    assert response.status_code == 200
    body = response.json()
    assert body["question"] == "Hello, what was their name?"
    assert len(body["state"]["messages"]) == 3

def test_interview_turn_continues_with_answer(monkeypatch):
    fake_question(monkeypatch, "Hello, what was their name?")
    state = client.post("/interview/turn", json={}).json()["state"]
    fake_question(monkeypatch, "Where was she born?")
    response = client.post("/interview/turn", json={"state": state, "answer": "Her name was Eleanor Marsh."})
    assert response.status_code == 200
    body = response.json()
    assert body["question"] == "Where was she born?"
    assert body["state"]["answers"] == ["Her name was Eleanor Marsh."]

def test_interview_turn_rejects_blank_answer():
    state = {"messages": [{"role": "system", "content": "interview"}]}
    response = client.post("/interview/turn", json={"state": state, "answer": "   "})
    assert response.status_code == 422

def test_interview_turn_rejects_finished_interview():
    state = {"messages": [{"role": "system", "content": "interview"}], "answers": ["hi"], "finished": True}
    response = client.post("/interview/turn", json={"state": state, "answer": "more"})
    assert response.status_code == 422

def test_biography_rejects_other_word_limits():
    response = client.post("/biography", json={"facts": FACTS, "word_limit": 120})
    assert response.status_code == 422

def test_biography_returns_draft_and_word_count(monkeypatch):
    draft = Draft(sentences=[Sentence(text="Eleanor Marsh was born in Bristol.", fact_ids=["F1"]),
                             Sentence(text="She worked as a nurse.", fact_ids=["F2"])])
    def fake_call_llm(*args, **kwargs):
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(parsed=draft))])
    monkeypatch.setattr(interview.llm, "call_llm", fake_call_llm)
    response = client.post("/biography", json={"facts": FACTS, "word_limit": 50})
    assert response.status_code == 200
    body = response.json()
    assert body["draft"] == draft.model_dump()
    assert body["word_count"] == 11

def test_biography_returns_502_when_write_biography_fails(monkeypatch):
    def fake_write_biography(facts, word_limit):
        raise ValueError("Could not create draft without problems: secret detail")
    monkeypatch.setattr(api, "write_biography", fake_write_biography)
    response = client.post("/biography", json={"facts": FACTS, "word_limit": 50})
    assert response.status_code == 502
    assert "secret detail" not in response.text

def test_check_returns_null_verdict_when_sentence_cannot_be_checked(monkeypatch):
    def fake_call_llm(**kwargs):
        if "sentence=Eleanor Marsh was born in Bristol." in kwargs["messages"][0]["content"]:
            verdict = SentenceVerdict(reason="matches F1", is_supported="supported")
            return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(parsed=verdict))])
        raise RuntimeError("connection lost")
    monkeypatch.setattr(checker, "call_llm", fake_call_llm)
    draft = {"sentences": [{"text": "Eleanor Marsh was born in Bristol.", "fact_ids": ["F1"]},
                           {"text": "She worked as a nurse.", "fact_ids": ["F2"]}]}
    response = client.post("/check", json={"facts": FACTS, "draft": draft})
    assert response.status_code == 200
    body = response.json()
    assert body["passed"] is False
    assert body["verdicts"][0]["is_supported"] == "supported"
    assert body["verdicts"][1] is None

def test_check_rejects_draft_with_no_sentences():
    response = client.post("/check", json={"facts": FACTS, "draft": {"sentences": []}})
    assert response.status_code == 422
