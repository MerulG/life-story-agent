from pathlib import Path
import json
from typing import List
from pydantic import BaseModel, Field
import llm

facts_path = Path(__file__).parent/"facts.json"

class Sentence(BaseModel):
    """a single sentence in the draft biography"""
    text:str = Field(description="text for the sentence")
    fact_ids:List[str] = Field(description="id of the fact for this sentence",min_length=1)

class Draft(BaseModel):
    """a draft of the biography"""
    sentences:List[Sentence] = Field(description="a list of sentences that make up the draft")

def load_facts(path):
    facts=[]
    retrieved_facts = json.loads(path.read_text(encoding="utf-8"))
    i=1
    for fact in retrieved_facts:
        facts.append({"id":"F"+str(i),"fact":fact["fact"],"quote":fact["quote"]})
        i+=1
    return facts

def format_facts(facts):
    formatted_facts = "\n\n".join(f"{fact["id"] } fact:{fact["fact"]} quote:'{fact["quote"]}'" for fact in facts)
    return formatted_facts

SYSTEM_PROMPT="""
create a draft for a biography by using the given facts.
write it as a short flowing story, open with their full name, combine related facts into one sentence, and don't repeat the quotes word for word
Use only the facts given. Never add details, even small ones.
Every sentence lists the fact IDs it used.
Stay under {limit} words.
Warm, simple, past tense.
"""

def write_draft(facts,word_limit):
    formatted_facts = format_facts(facts)
    draft_prompt = SYSTEM_PROMPT.format(limit=word_limit)
    messages = [
        {"role":"system","content":draft_prompt},
        {"role": "user", "content": formatted_facts}
    ]
    response = llm.call_llm(messages=messages,llm_format=Draft)
    draft = response.choices[0].message.parsed
    if draft is None:
        raise ValueError('draft creation failed')
    return draft


if __name__ == "__main__":
    new_facts = load_facts(facts_path)
    print(write_draft(new_facts,500))