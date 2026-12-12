from typing import Literal

from pydantic import BaseModel, Field
from biography import format_facts, Sentence, load_facts
from llm import call_llm
from pathlib import Path

JUDGE_MODEL = "gpt-6-luna"
JUDGE_PROMPT="""
Assess whether the given sentence is supported by the facts.
Every detail in the sentence must be stated in the facts.
Combining two facts into a bigger claim counts as unsupported. 
Gentle wording is fine, but new details are not.
sentence={sentence}
facts={facts}
"""

facts_path = Path(__file__).parent/"sample_facts_large.json"

class SentenceVerdict(BaseModel):
    reason: str = Field(description="reason for the verdict")
    verdict:Literal["supported","unsupported"] = Field(description="whether the sentence is supported by the facts")

def check_sentence(sentence,facts):
    relevant_facts = [fact for fact in facts if fact["id"] in sentence.fact_ids]
    formatted_relevant_facts=format_facts(relevant_facts)
    prompt = JUDGE_PROMPT.format(sentence=sentence.text, facts=formatted_relevant_facts)
    messages = [
        {"role":"user","content":prompt}
    ]
    try:
        response = call_llm(messages=messages,chosen_model=JUDGE_MODEL,llm_format=SentenceVerdict)
        sentence_verdict = response.choices[0].message.parsed
        if sentence_verdict is None:
            print("[ERROR] parsed verdict is None")
            return None
    except Exception as e:
        print(f"[ERROR] {e}")
        return None
    return sentence_verdict

def draft_passed(sentence_verdicts):
    for sentence_verdict in sentence_verdicts:
        if sentence_verdict is None or sentence_verdict.verdict != "supported":
            return False
    return True


if __name__ == "__main__":
    test_facts = load_facts(facts_path)
    good = Sentence(text="She worked as a nurse for over thirty years.", fact_ids=["F9"])
    bad = Sentence(text="She cared for children for over thirty years.", fact_ids=["F9", "F10"])
    good_check = check_sentence(good, test_facts)
    bad_check = check_sentence(bad, test_facts)
    print(good_check)
    print(bad_check)
    print(draft_passed([good_check,bad_check]))
