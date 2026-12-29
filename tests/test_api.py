import runpy
from pathlib import Path
from types import SimpleNamespace
import pytest
from fastapi.testclient import TestClient
from openai.types.chat import ChatCompletionMessage
import api
import checker
import document
import interview
from biography import Draft, Sentence
from checker import SentenceVerdict

TOKEN = "test-token-not-real"
client = TestClient(api.app, headers={"Authorization": f"Bearer {TOKEN}"})
client_without_token = TestClient(api.app)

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

# valid requests, so that only the token can stop them reaching the AI
POST_REQUESTS = [
    ("/interview/turn", {}),
    ("/extract-facts", {"text": "She was born in Bristol."}),
    ("/biography", {"facts": FACTS, "word_limit": 50}),
    ("/check", {"facts": FACTS, "draft": {"sentences": [{"text": "She was born in Bristol.", "fact_ids": ["F1"]}]}}),
]

@pytest.mark.parametrize("path, body", POST_REQUESTS)
@pytest.mark.parametrize("headers", [
    {},
    {"Authorization": "Bearer wrong-token"},
    {"Authorization": "Bearer wröng-token".encode("utf-8")},
    {"Authorization": f"Basic {TOKEN}"},
])
def test_missing_or_wrong_token_returns_401_without_calling_ai(monkeypatch, capsys, path, body, headers):
    calls = []
    def fake_call_llm(*args, **kwargs):
        calls.append(kwargs)
        raise RuntimeError("the AI should not be called")
    # interview.py and biography.py use llm.call_llm, the other two import call_llm directly
    monkeypatch.setattr(interview.llm, "call_llm", fake_call_llm)
    monkeypatch.setattr(document, "call_llm", fake_call_llm)
    monkeypatch.setattr(checker, "call_llm", fake_call_llm)
    response = client_without_token.post(path, json=body, headers=headers)
    assert response.status_code == 401
    assert calls == []
    assert capsys.readouterr().out == ""

def test_correct_token_works(monkeypatch):
    fake_question(monkeypatch, "Hello, what was their name?")
    response = client_without_token.post("/interview/turn", json={}, headers={"Authorization": f"Bearer {TOKEN}"})
    assert response.status_code == 200
    assert response.json()["question"] == "Hello, what was their name?"

def test_health_works_without_token():
    response = client_without_token.get("/health")
    assert response.status_code == 200

@pytest.mark.parametrize("token", [None, "", "   "])
def test_api_refuses_to_start_without_token_setting(monkeypatch, token):
    if token is None:
        monkeypatch.delenv("LIFE_STORY_AGENT_TOKEN")
    else:
        monkeypatch.setenv("LIFE_STORY_AGENT_TOKEN", token)
    # runs a fresh copy of api.py, so the one the other tests use isn't changed
    with pytest.raises(RuntimeError, match="LIFE_STORY_AGENT_TOKEN is not set"):
        runpy.run_path(str(Path(__file__).parent.parent / "api.py"))

def test_extract_facts_returns_502_and_logs_no_text_when_ai_reply_is_badly_formed(monkeypatch, capsys):
    def fake_call_llm(**kwargs):
        document.ExtractedFacts.model_validate_json('{"save_facts": [{"fact": "she kept bees in Bristol"}]}')
    monkeypatch.setattr(document, "call_llm", fake_call_llm)
    response = client.post("/extract-facts", json={"text": "Ruth kept bees in Bristol."})
    assert response.status_code == 502
    assert response.json() == {"detail": "Could not extract facts, please try again"}
    captured = capsys.readouterr()
    assert captured.out == "[ERROR] ValidationError\n"
    assert captured.err == ""
