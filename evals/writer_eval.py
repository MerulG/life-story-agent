from pathlib import Path
from typing import Literal
from pydantic import BaseModel, Field
from biography import write_biography, load_facts, count_words
from checker import check_biography, JUDGE_MODEL
from llm import call_llm

PEOPLE_PATH = Path(__file__).parent / "people"
WORD_LIMITS = [50, 500]

class ToneVerdict(BaseModel):
    reason:str
    score:Literal[1,2,3,4,5] = Field(description="score to be given based on the tone of the biography draft")

TONE_JUDGE_PROMPT = """
Judge the tone of this biography draft with a score from 1-5:
5 = warm, respectful, simple, past tense, fits the person's life.
1 = cold, flippant, flowery or over-sentimental.
give a reason for your score before answering.
draft:
"""

def judge_tone(draft):
    full_draft = " ".join(sentence.text for sentence in draft.sentences)
    prompt = TONE_JUDGE_PROMPT+full_draft
    messages = [
        {"role":"user","content":prompt}
    ]
    try:
        response = call_llm(messages=messages,chosen_model=JUDGE_MODEL, llm_format=ToneVerdict)
        tone_verdict = response.choices[0].message.parsed
        if tone_verdict is None:
            print("[ERROR] parsed verdict is None")
            return None
    except Exception as e:
        print(f"[ERROR] {e}")
        return None
    return tone_verdict

if __name__ == "__main__":
    total_drafts = 0
    within_limit = 0
    supported_sentences = 0
    total_sentences = 0
    drafts_passed = 0
    tone_total = 0
    tones_counted = 0

    for file in sorted(PEOPLE_PATH.glob("*.json")):
        facts = load_facts(file)
        for word_limit in WORD_LIMITS:
            total_drafts += 1
            try:
                draft = write_biography(facts, word_limit)
            except ValueError as e:
                print(f"[FAIL] {file.stem} ({word_limit}): writer failed: {e}")
                continue

            words = count_words(draft)
            if words <= word_limit:
                within_limit += 1

            passed, verdicts = check_biography(draft, facts)
            total_sentences += len(verdicts)
            supported = 0
            for verdict in verdicts:
                if verdict is not None and verdict.is_supported == "supported":
                    supported += 1
            supported_sentences += supported
            if passed:
                drafts_passed += 1

            tone = judge_tone(draft)
            if tone is not None:
                tone_total += tone.score
                tones_counted += 1

            print(f"{file.stem} ({word_limit}): {words} words, {supported}/{len(verdicts)} supported, "
                  f"passed: {passed}, tone: {tone.score if tone is not None else None}")

    print()
    print(f"Within word limit: {within_limit}/{total_drafts}")
    print(f"Sentences supported: {supported_sentences}/{total_sentences}")
    print(f"Drafts fully passed: {drafts_passed}/{total_drafts}")
    if tones_counted > 0:
        print(f"Average tone: {tone_total/tones_counted:.1f}/5")
    else:
        print("Average tone: none scored")
