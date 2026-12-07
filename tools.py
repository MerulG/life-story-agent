import json
from pydantic import BaseModel, Field

class AskQuestion(BaseModel):
    """ask a question to the user, one gentle, open question at a time, about the person who has died."""
    question:str = Field(description="question to ask the user")

class SaveFact(BaseModel):
    """save a fact that the user has provided, one fact per call,
    only about the person who died, and only something the user actually said.
    Eg) He was a police officer."""
    fact:str = Field(description="the fact to be saved")
    quote:str = Field(description="the exact quote that the fact came from, copied word for word from the users answer, "
                                  "it must be copied exactly from the user's answers, with no paraphrasing, "
                                  "fixed typos or joined-up pieces")

class FinishInterview(BaseModel):
    """finish the current interview,
    do this when you have enough information to create a biography or the user says so"""
    reason:str = Field(description="the reason for ending the interview")

def make_tool(name, model_class):
    json = {
        "name": name,
        "description": model_class.__doc__,
        "parameters":  model_class.model_json_schema()
    }
    return {"type":"function","function":json}

TOOLS = [make_tool("ask_question", AskQuestion),
         make_tool("save_fact",SaveFact),
         make_tool("finish_interview",FinishInterview)]

if __name__ == "__main__":
    print(json.dumps(TOOLS, indent=2))
    print(SaveFact.model_validate_json('{"fact": "test fact", "quote": "test quote"}'))
    print(SaveFact.model_validate_json('{"fact": "test fact"}'))