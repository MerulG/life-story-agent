from pathlib import Path
import json
from typing import List
from pydantic import BaseModel, Field
import llm

facts_path = Path(__file__).parent/"sample_facts_large.json"

class Sentence(BaseModel):
    """a single sentence in the draft biography"""
    text:str = Field(description="text for the sentence")
    fact_ids:List[str] = Field(description="ids of the facts for this sentence",min_length=1)

class Draft(BaseModel):
    """a draft of the biography"""
    sentences:List[Sentence] = Field(description="a list of sentences that make up the draft",min_length=1)

def number_facts(raw_facts):
    facts=[]
    i=1
    for fact in raw_facts:
        facts.append({"id":"F"+str(i),"fact":fact["fact"],"quote":fact["quote"]})
        i+=1
    return facts

def load_facts(path):
    retrieved_facts = json.loads(path.read_text(encoding="utf-8"))
    return number_facts(retrieved_facts)

def format_facts(facts):
    formatted_facts = "\n\n".join(f"{fact["id"] } fact:{fact["fact"]} quote:'{fact["quote"]}'" for fact in facts)
    return formatted_facts

SYSTEM_PROMPT="""
Write a short biography of someone who has died, for their family to read on a memorial.
Tell their story the way a thoughtful relative would, not as a list of facts.

How to write it:
- Use their full name naturally in the first sentence, alongside something that says who they were. Never write a sentence that only gives their name.
- Group what belongs together, such as family, work, and what they loved, and let each sentence lead into the next.
- Keep each sentence to one or two connected ideas. Vary how sentences begin and how long they are.
- Prefer specific details to general praise. "He loved teasing his children" says more than "he was a loving father".
- Say each thing once. You can leave out facts that add little.
- The quotes show how the family talks about them. Let that guide the tone, but don't copy whole quotes.
- End on a detail that feels personal, not a summary.
- Warm, simple, past tense. Avoid stock phrases such as "was remembered for" or "touched many lives".

Staying true:
- Use only the facts and quotes given. You can link facts with simple joining words, but never invent reasons, feelings, scenes, dates or connections. If they loved walking and loved dogs, don't say they walked their dogs.
- In fact_ids, list every fact a sentence relies on, including any already used earlier.
- Never put fact IDs in the text.
- Stay under {limit} words. This is a limit, not a target: with only a few facts, write something shorter. If the limit is under 50, write 2 or 3 short sentences.
"""

def write_draft(messages):
    response = llm.call_llm(messages=messages,llm_format=Draft)
    draft = response.choices[0].message.parsed
    if draft is None:
        raise ValueError('draft creation failed')
    return draft

def count_words(draft):
    num_words=0
    for sentence in draft.sentences:
        num_words+= len(sentence.text.split())
    return num_words

def check_draft(draft, facts, word_limit):
    problems=[]
    valid_ids = [fact["id"] for fact in facts]
    sentence_num=1
    for sentence in draft.sentences:
        for fact_id in sentence.fact_ids:
            if fact_id not in valid_ids:
                problems.append(f"Unknown fact ID:{fact_id} in sentence {sentence_num}")
        sentence_num+=1

    num_words = count_words(draft)
    print(f"[LOG] draft word count: {num_words}")
    if num_words > word_limit:
        problems.append(f"The draft has {num_words} words, but the word limit is {word_limit}")

    return problems

def write_biography(facts, word_limit, max_attempt=3):
    formatted_facts = format_facts(facts)
    draft_prompt = SYSTEM_PROMPT.format(limit=int(word_limit*0.8))
    messages = [
        {"role": "system", "content": draft_prompt},
        {"role": "user", "content": formatted_facts}
    ]
    print("[LOG] attempt:1")
    draft = write_draft(messages)
    messages.append({"role":"assistant","content":draft.model_dump_json()})
    problems = check_draft(draft,facts,word_limit)
    step = 0
    while len(problems) > 0 and step<max_attempt:
        print(f"[LOG] attempt:{step+2}")
        step+=1
        string_problems = "\n".join(problems)
        messages.append(({"role": "user", "content": "Rewrite the whole draft to fix these. If it's too long, "
                                                     "drop the least important details. Issues: "+string_problems}))
        draft = write_draft(messages)
        messages.append({"role": "assistant", "content": draft.model_dump_json()})
        problems = check_draft(draft, facts, word_limit)

    if len(problems) > 0:
        string_problems = "\n".join(problems)
        raise ValueError(f"Could not create draft without problems: {string_problems}")
    return draft

if __name__ == "__main__":
    test_facts = load_facts(facts_path)
    print("50 word limit:")
    print(write_biography(test_facts, 50))
    print("500 word limit:")
    print(write_biography(test_facts, 500))