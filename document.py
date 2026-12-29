import json
from pathlib import Path
from pydantic import BaseModel
from pypdf import PdfReader
from docx import Document
from llm import call_llm
from tools import SaveFact

def read_document(path):
    path_suffix = Path(path).suffix
    if path_suffix == ".txt":
        text = Path(path).read_text(encoding="utf-8")
    elif path_suffix == ".pdf":
        text = "\n".join(page.extract_text() for page in PdfReader(path).pages)
    elif path_suffix == ".docx":
        text = "\n".join(doc.text for doc in Document(path).paragraphs)
    else:
        raise ValueError("document not recognised: .txt/pdf/docx required")
    text = " ".join(text.split())
    return text

class ExtractedFacts(BaseModel):
    save_facts:list[SaveFact]

prompt="""
Extract facts about the person who has died from this content, one fact per item, with the quote copied word for word from the text.
Make sure the facts include enough information to make sense on their own.
Only save facts about the person who died. If a fact involves someone else, write it in relation to the person who has died.
Write them in the third person about the person who had died, eg) 'he/she/they had a dog', 'he/she/they loved to go on walks with the dog'
One detail per fact, keep each fact short, and include every detail about the person in the text.
Content:
"""

def extract_facts(text):
    text = " ".join(text.split())
    facts=[]
    messages = [
        {"role":"user","content":prompt+text},
    ]
    response = call_llm(messages=messages,llm_format=ExtractedFacts)
    response_facts = response.choices[0].message.parsed
    if response_facts is None:
        return facts

    for fact in response_facts.save_facts:
        if fact.quote.strip() in text:
            facts.append({"fact":fact.fact,"quote":fact.quote.strip()})
        else:
            print("[REJECTED] quote not found in the text")
    return facts

if __name__ == "__main__":
    DOCUMENT_FACTS_PATH = Path(__file__).parent / "document_facts.json"
    test_path=Path(__file__).parent/"eulogy.pdf"
    print(test_path)
    file_text = read_document(test_path)
    facts = extract_facts(file_text)

    print(len(facts))
    with open(DOCUMENT_FACTS_PATH, "w",encoding="utf-8") as f:
        json.dump(facts, f, indent=2, ensure_ascii=False)