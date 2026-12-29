from types import SimpleNamespace
import pytest
from openai.types.chat import ChatCompletionMessage
import interview
from interview import InterviewState, take_turn

def fake_response(content=None, tool_calls=None):
    message = ChatCompletionMessage.model_validate({"role": "assistant", "content": content, "tool_calls": tool_calls})
    return SimpleNamespace(choices=[SimpleNamespace(message=message)])

def tool_call(name, arguments, call_id="call_1"):
    return {"id": call_id, "type": "function", "function": {"name": name, "arguments": arguments}}

def fake_llm(monkeypatch, responses):
    calls = []
    def fake_call_llm(*args, **kwargs):
        calls.append(args)
        return responses[min(len(calls), len(responses)) - 1]
    monkeypatch.setattr(interview.llm, "call_llm", fake_call_llm)
    return calls

def test_take_turn_saves_fact_then_returns_next_question(monkeypatch):
    fake_llm(monkeypatch, [
        fake_response(tool_calls=[tool_call("save_fact", '{"fact": "she was a nurse in Bristol", "quote": "a nurse in Bristol"}')]),
        fake_response(content="What did she enjoy doing?"),
    ])
    state = InterviewState(messages=[{"role": "system", "content": "interview"}])
    question = take_turn(state, "My mum Eleanor was a nurse in Bristol.")
    assert question == "What did she enjoy doing?"
    assert state.facts == [{"fact": "she was a nurse in Bristol", "quote": "a nurse in Bristol"}]
    assert state.answers == ["My mum Eleanor was a nurse in Bristol."]

def test_take_turn_refuses_finish_with_no_answers(monkeypatch):
    fake_llm(monkeypatch, [
        fake_response(tool_calls=[tool_call("finish_interview", '{"reason": "done"}')]),
        fake_response(content="What was their name?"),
    ])
    state = InterviewState()
    question = take_turn(state)
    assert question == "What was their name?"
    assert state.finished is False
    tool_messages = [message for message in state.messages if message["role"] == "tool"]
    assert tool_messages[0]["content"] == "Ask a question before finishing the interview"

def test_take_turn_raises_after_ten_calls_with_no_question(monkeypatch):
    calls = fake_llm(monkeypatch, [
        fake_response(tool_calls=[tool_call("save_fact", '{"fact": "she was a pilot", "quote": "flew planes"}')]),
    ])
    state = InterviewState(messages=[{"role": "system", "content": "interview"}])
    with pytest.raises(RuntimeError):
        take_turn(state, "She was a nurse.")
    assert len(calls) == 10

def test_take_turn_logs_saved_fact_without_family_words(monkeypatch, capsys):
    fake_llm(monkeypatch, [
        fake_response(tool_calls=[tool_call("save_fact", '{"fact": "she was a nurse in Bristol", "quote": "a nurse in Bristol"}')]),
        fake_response(content="What did Eleanor enjoy doing?"),
    ])
    state = InterviewState(messages=[{"role": "system", "content": "interview"}])
    take_turn(state, "My mum Eleanor was a nurse in Bristol.")
    assert len(state.facts) == 1
    captured = capsys.readouterr()
    assert captured.out == "[TOOL] save_fact: saved\n"
    assert captured.err == ""

def test_take_turn_logs_rejected_quote_without_family_words(monkeypatch, capsys):
    fake_llm(monkeypatch, [
        fake_response(tool_calls=[tool_call("save_fact", '{"fact": "she was a pilot", "quote": "flew planes"}')]),
        fake_response(content="What did Eleanor enjoy doing?"),
    ])
    state = InterviewState(messages=[{"role": "system", "content": "interview"}])
    take_turn(state, "My mum Eleanor was a nurse in Bristol.")
    assert state.facts == []
    captured = capsys.readouterr()
    assert captured.out == "[TOOL] save_fact: rejected\n"
    assert captured.err == ""

def test_take_turn_logs_finish_and_unknown_tool_without_family_words(monkeypatch, capsys):
    fake_llm(monkeypatch, [
        fake_response(tool_calls=[tool_call("eleanor_was_a_nurse", "{}", "call_1"),
                                  tool_call("finish_interview", '{"reason": "Eleanor was a nurse"}', "call_2")]),
    ])
    state = InterviewState(messages=[{"role": "system", "content": "interview"}])
    assert take_turn(state, "Eleanor was a nurse, please stop.") is None
    assert state.finished is True
    output = capsys.readouterr().out
    assert "[TOOL] unknown tool: rejected" in output
    assert "[TOOL] finish_interview: finished" in output
    assert "nurse" not in output.lower()
    assert "eleanor" not in output.lower()

def test_take_turn_only_offers_tools_after_the_opening_turn(monkeypatch):
    offered = []
    def fake_call_llm(messages, tools=None):
        offered.append(tools)
        return fake_response(content="What was their name?")
    monkeypatch.setattr(interview.llm, "call_llm", fake_call_llm)
    state = InterviewState()
    take_turn(state)
    take_turn(state, "Her name was Eleanor.")
    assert offered == [None, interview.tools.TOOLS]

@pytest.mark.parametrize("blank", ["", "  \n", None])
def test_take_turn_asks_again_when_reply_is_blank(monkeypatch, blank):
    calls = fake_llm(monkeypatch, [fake_response(content=blank), fake_response(content="What was their name?")])
    state = InterviewState()
    assert take_turn(state) == "What was their name?"
    assert len(calls) == 2
    replies = [message["content"] for message in state.messages if message["role"] == "assistant"]
    assert replies == ["What was their name?"]

def test_take_turn_raises_when_every_reply_is_blank(monkeypatch):
    calls = fake_llm(monkeypatch, [fake_response(content="")])
    with pytest.raises(RuntimeError):
        take_turn(InterviewState())
    assert len(calls) == 10
