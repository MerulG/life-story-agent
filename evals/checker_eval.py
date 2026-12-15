from pathlib import Path
import json
from biography import Sentence
from checker import check_sentence

LABELS_PATH = Path(__file__).parent / "labels.json"

if __name__ == "__main__":
    labels = json.loads(LABELS_PATH.read_text(encoding="utf-8"))

    wrong_flags = 0
    missed_errors = 0
    correct = 0
    checked = 0
    unchecked = 0

    for item in labels:
        human = item["label"]
        sentence = Sentence(text=item["text"], fact_ids=item["fact_ids"])
        verdict = check_sentence(sentence, item["facts"])
        if verdict is None:
            unchecked += 1
            continue

        checked += 1
        checker = verdict.is_supported
        if checker == human:
            correct += 1
        else:
            print(f"incorrect checker: {checker}, human: {human}: {item['text']}")
            print(f"reason: {verdict.reason}")
            if checker == "unsupported":
                wrong_flags += 1
            else:
                missed_errors += 1

    print()
    print(f"Flags that were wrong: {wrong_flags}")
    print(f"Real errors missed: {missed_errors}")
    if checked > 0:
        print(f"Accuracy: {correct/checked:.2f}")
    else:
        print("Accuracy: nothing checked")
    print(f"Unchecked: {unchecked}")
