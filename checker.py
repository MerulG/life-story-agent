import asyncio
import time
from typing import Literal

from pydantic import BaseModel, Field
from biography import format_facts, Sentence, load_facts, Draft, write_biography
from llm import call_llm
from pathlib import Path

JUDGE_MODEL = "gpt-6.1-terra"
JUDGE_PROMPT="""
Assess whether the given sentence is supported by the facts.
Gentle wording is fine, but new details are not.
Judge like a careful family member, not a lawyer. 
Normal storytelling words (enjoyed, liked, later, in his spare time, together) and common-sense readings (her husband is her children's father) are fine.
Mark unsupported only if a family member would say a detail is invented, wrong, or misleading.
The facts may call the person "she" or "he"; using their name instead is fine.
sentence={sentence}
facts={facts}
"""

facts_path = Path(__file__).parent/"sample_facts_large.json"

class SentenceVerdict(BaseModel):
    reason: str = Field(description="reason for the verdict")
    is_supported:Literal["supported","unsupported"] = Field(description="whether the sentence is supported by the facts")

def check_sentence(sentence,facts):
    relevant_facts = [fact for fact in facts if fact["id"] in sentence.fact_ids or fact["id"] == "F1"]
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
        if sentence_verdict is None or sentence_verdict.is_supported != "supported":
            return False
    return True

MAX_CONCURRENT = 5

async def check_sentence_async(semaphore,sentence,facts):
    async with semaphore:
        sentence_verdict = await asyncio.to_thread(check_sentence,sentence,facts)
    return sentence_verdict

async def check_draft_async(draft, facts):
    semaphore = asyncio.Semaphore(MAX_CONCURRENT)
    tasks=[]
    for sentence in draft.sentences:
        tasks.append(check_sentence_async(semaphore,sentence,facts))
    async_tasks = await asyncio.gather(*tasks)
    return async_tasks

def check_biography(draft, facts):
    checked_verdicts = asyncio.run(check_draft_async(draft, facts))
    passed = draft_passed(checked_verdicts)
    return passed, checked_verdicts



if __name__ == "__main__":
    test_facts = load_facts(facts_path)
    draft = write_biography(test_facts, 500)

    fake_award = Sentence(
        text="In 1985 she received a national award for her work with sick children.",
        fact_ids=["F9", "F10"])

    fake_detail = Sentence(
        text="She grew prize-winning roses that won the village show three years running.",
        fact_ids=["F17"])

    fake_number = Sentence(
        text="Eleanor and Thomas had three children together.",
        fact_ids=["F14"])

    draft.sentences.insert(2, fake_award)
    draft.sentences.insert(8, fake_detail)
    draft.sentences.insert(10, fake_number)
    start = time.perf_counter()
    passed, verdicts = check_biography(draft, test_facts)
    time_taken = time.perf_counter() - start
    for sentence,verdict in zip(draft.sentences,verdicts):
        if verdict is None:
            print(f"[ERROR] verdict is none: {sentence.text}")
            continue
        print(f"sentence: {sentence.text}, supported?: {verdict.is_supported}, reason:{verdict.reason}")

    print(f"\n passed?: {passed}")