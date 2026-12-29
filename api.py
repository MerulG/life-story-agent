import os
import secrets
from typing import Annotated, Literal
from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from openai import OpenAIError
from pydantic import BaseModel, Field, StringConstraints, ValidationError
from biography import Draft, count_words, number_facts, write_biography
from checker import SentenceVerdict, check_biography
from document import extract_facts
from interview import InterviewState, take_turn

# read after the imports, because llm.py loads .env when it's imported
API_TOKEN = os.getenv("LIFE_STORY_AGENT_TOKEN", "").strip()
if API_TOKEN == "":
    raise RuntimeError("LIFE_STORY_AGENT_TOKEN is not set, the API can't start without it. See the README for how to make one")

app = FastAPI(title="Life Story Agent")
bearer = HTTPBearer()

def check_token(credentials:Annotated[HTTPAuthorizationCredentials, Depends(bearer)]):
    # compare bytes, because compare_digest raises an error on strings with non-English characters
    if not secrets.compare_digest(credentials.credentials.encode("utf-8"), API_TOKEN.encode("utf-8")):
        raise HTTPException(status_code=401, detail="Invalid token", headers={"WWW-Authenticate": "Bearer"})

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

@app.post("/interview/turn", dependencies=[Depends(check_token)])
def interview_turn(request:TurnRequest) -> TurnResponse:
    state = request.state
    if state.finished:
        raise HTTPException(status_code=422, detail="The interview has already finished")
    if len(state.messages) > 0 and (request.answer is None or request.answer.strip() == ""):
        raise HTTPException(status_code=422, detail="An answer is required once the interview has started")
    try:
        question = take_turn(state, request.answer)
    except (OpenAIError, RuntimeError) as e:
        print(f"[ERROR] {type(e).__name__}")
        raise HTTPException(status_code=502, detail="The interviewer could not reply, please try again")
    return TurnResponse(question=question, state=state)

@app.post("/extract-facts", dependencies=[Depends(check_token)])
def extract(request:ExtractRequest) -> ExtractResponse:
    try:
        facts = extract_facts(request.text)
    except (OpenAIError, ValidationError) as e:
        print(f"[ERROR] {type(e).__name__}")
        raise HTTPException(status_code=502, detail="Could not extract facts, please try again")
    return ExtractResponse(facts=facts)

@app.post("/biography", dependencies=[Depends(check_token)])
def biography(request:BiographyRequest) -> BiographyResponse:
    try:
        draft = write_biography(numbered(request.facts), request.word_limit)
    except (OpenAIError, ValueError) as e:
        print(f"[ERROR] {type(e).__name__}")
        raise HTTPException(status_code=502, detail="Could not write the biography, please try again")
    return BiographyResponse(draft=draft, word_count=count_words(draft))

@app.post("/check", dependencies=[Depends(check_token)])
def check(request:CheckRequest) -> CheckResponse:
    try:
        passed, verdicts = check_biography(request.draft, numbered(request.facts))
    except OpenAIError as e:
        print(f"[ERROR] {type(e).__name__}")
        raise HTTPException(status_code=502, detail="Could not check the biography, please try again")
    return CheckResponse(passed=passed, verdicts=verdicts)
