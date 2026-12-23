import tools
from pathlib import Path
import json

FACTS_PATH = Path(__file__).parent / "facts.json"

def write_facts_file(facts):
    with open(FACTS_PATH, "w", encoding="utf-8") as f:
        json.dump(facts, f, indent=2, ensure_ascii=False)
    return f"saved facts file"

def save_fact(args, answers, facts):
    if args.quote.strip() == "":
        return "quote is empty, only save a fact if the quote exists in the user's answers"

    for answer in answers:
        if args.quote.strip() in answer:
            facts.append({"fact": args.fact, "quote": args.quote.strip()})
            return f"saved fact: {args.fact}"
    return "quote is incorrect - not found in user answers, copy the exact words and call save_fact again."

if __name__ == "__main__":
    answers = ["My grandad Tom was a baker in Bristol for forty years.", "he loved fishing on sundays"]
    facts = []
    savefact1 = tools.SaveFact(fact="grandad was a baker in bristol for 40 years",quote="a baker in Bristol for forty years")
    savefact2 = tools.SaveFact(fact="grandad was a baker in bristol", quote="worked as a baker")
    savefact3 = tools.SaveFact(fact="grandad was a baker in bristol", quote="")
    savefact4 = tools.SaveFact(fact="he loved fishing on Sundays", quote="loved fishing on sundays")
    print(save_fact(savefact1,answers,facts))
    print(save_fact(savefact2, answers, facts))
    print(save_fact(savefact3, answers, facts))
    print(save_fact(savefact4, answers, facts))