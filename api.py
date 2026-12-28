from typing import Annotated, Literal
from fastapi import FastAPI, HTTPException
from openai import OpenAIError
from pydantic import BaseModel, Field, StringConstraints
from biography import Draft, count_words, number_facts, write_biography
from checker import SentenceVerdict, check_biography
from document import extract_facts
from interview import InterviewState, take_turn

app = FastAPI(title="Life Story Agent")

class Fact(BaseModel):
    fact:str
    quote:str

class TurnRequest(BaseModel):
    state:InterviewState = Field(default_factory=InterviewState)
    answer:str | None = None

class TurnResponse(BaseModel):
    question:str | None
    state:InterviewState

class ExtractRequest(BaseModel):
    text:Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]

class ExtractResponse(BaseModel):
    facts:list[Fact]

class BiographyRequest(BaseModel):
    facts:list[Fact] = Field(min_length=1)
    word_limit:Literal[50, 500]

class BiographyResponse(BaseModel):
    draft:Draft
    word_count:int

class CheckRequest(BaseModel):
    facts:list[Fact] = Field(min_length=1)
    draft:Draft

class CheckResponse(BaseModel):
    passed:bool
    verdicts:list[SentenceVerdict | None]

def numbered(facts):
    return number_facts([fact.model_dump() for fact in facts])

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/interview/turn")
def interview_turn(request:TurnRequest) -> TurnResponse:
    state = request.state
    if state.finished:
        raise HTTPException(status_code=422, detail="The interview has already finished")
    if len(state.messages) > 0 and (request.answer is None or request.answer.strip() == ""):
        raise HTTPException(status_code=422, detail="An answer is required once the interview has started")
    try:
        question = take_turn(state, request.answer)
    except (OpenAIError, RuntimeError) as e:
        print(f"[ERROR] {e}")
        raise HTTPException(status_code=502, detail="The interviewer could not reply, please try again")
    return TurnResponse(question=question, state=state)

@app.post("/extract-facts")
def extract(request:ExtractRequest) -> ExtractResponse:
    try:
        facts = extract_facts(request.text)
    except OpenAIError as e:
        print(f"[ERROR] {e}")
        raise HTTPException(status_code=502, detail="Could not extract facts, please try again")
    return ExtractResponse(facts=facts)

@app.post("/biography")
def biography(request:BiographyRequest) -> BiographyResponse:
    try:
        draft = write_biography(numbered(request.facts), request.word_limit)
    except (OpenAIError, ValueError) as e:
        print(f"[ERROR] {e}")
        raise HTTPException(status_code=502, detail="Could not write the biography, please try again")
    return BiographyResponse(draft=draft, word_count=count_words(draft))

@app.post("/check")
def check(request:CheckRequest) -> CheckResponse:
    try:
        passed, verdicts = check_biography(request.draft, numbered(request.facts))
    except OpenAIError as e:
        print(f"[ERROR] {e}")
        raise HTTPException(status_code=502, detail="Could not check the biography, please try again")
    return CheckResponse(passed=passed, verdicts=verdicts)
