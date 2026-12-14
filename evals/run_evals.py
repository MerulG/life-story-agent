from pathlib import Path
import json
from biography import write_biography, load_facts, count_words, Draft
from checker import check_biography

DRAFTS_PATH = Path(__file__).parent / "drafts.json"

def load_people():
    people=[]
    people_path = Path(__file__).parent/"people"
    for file in sorted(people_path.glob("*.json")):
        people.append({"name":file.stem,"facts":load_facts(file)})
    return people

def generate_drafts(people):
    drafts=[]
    for person in people:
        for word_limit in [50,500]:
            try:
                draft = write_biography(person["facts"],word_limit)
            except ValueError:
                print(f"[ERROR] could not create valid draft")
                draft = None
            name = person["name"]
            if draft is None:
                draft_data = None
            else:
                draft_data = draft.model_dump()
            drafts.append({"name":name,"word_limit":word_limit,"facts": person["facts"], "content":draft_data})

    with open(DRAFTS_PATH, "w", encoding="utf-8") as f:
        json.dump(drafts, f, indent=2)

def score_drafts(drafts):
    results=[]
    i=1
    for entry in drafts:
        if entry["content"] is None:
            results.append({"name": entry["name"],
                            "word_limit":entry["word_limit"],
                            "words": 0,
                            "within_limit": False,
                            "sentences": 0,
                            "supported": 0,
                            "unsupported": 0,
                            "unchecked": 0,
                            "passed": False
                            })
            continue
        facts = entry["facts"]
        draft_object = Draft.model_validate(entry["content"])
        passed,verdicts = check_biography(draft_object,facts)
        words = count_words(draft_object)
        if words <= entry["word_limit"]:
            within_limit=True
        else:
            within_limit=False
        supported=0
        unsupported=0
        unchecked=0
        for verdict in verdicts:
            if verdict is None:
                unchecked+=1
                continue
            if verdict.verdict == "supported":
                supported+=1
            elif verdict.verdict == "unsupported":
                unsupported+=1
        results.append({"name":entry["name"],
                        "word_limit":entry["word_limit"],
                        "words":words,
                        "within_limit":within_limit,
                        "sentences":len(draft_object.sentences),
                        "supported":supported,
                        "unsupported":unsupported,
                        "unchecked":unchecked,
                        "passed":passed
                        })
        print(f"draft {i}/{len(drafts)}: name:{entry["name"]} ({entry["word_limit"]}): {words} words OK?:{within_limit}, {supported}/{len(verdicts)} supported")
        i += 1
    return results


if __name__ == "__main__":
    ppl = load_people()
    if not DRAFTS_PATH.exists():
        generate_drafts(ppl)
    drafts = json.loads(DRAFTS_PATH.read_text(encoding="utf-8"))
    results = score_drafts(drafts)