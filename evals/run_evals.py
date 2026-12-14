from pathlib import Path
import json

def load_people():
    people=[]
    people_path = Path(__file__).parent/"people"
    for file in sorted(people_path.glob("*.json")):
        person = json.loads(file.read_text(encoding="utf-8"))
        facts=[]
        for line in person:
            facts.append(line)
        people.append({"name":file.stem,"facts":facts})
    return people

if __name__ == "__main__":
    ppl = load_people()
    print(ppl)