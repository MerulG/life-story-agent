from pathlib import Path
from pypdf import PdfReader
from docx import Document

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

if __name__ == "__main__":
    for file in Path(__file__).parent.iterdir():
        try:
            file_text = read_document(file)
        except ValueError:
            continue
        print(len(file_text))
        print(file_text[:100])