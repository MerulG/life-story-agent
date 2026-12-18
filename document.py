from pathlib import Path
from pypdf import PdfReader
from docx import Document
from llm import EMBED_MODEL, CLIENT
import numpy as np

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

def chunk_text(text, chunk_size=500, overlap=100):
    chunks=[]
    step=0
    while step< len(text):
        chunks.append(text[step:step+chunk_size])
        if step+chunk_size>= len(text):
            break
        step += chunk_size-overlap
    return chunks

def embed(texts):
    embeddings=[]
    response = CLIENT.embeddings.create(model=EMBED_MODEL, input=texts)
    for item in response.data:
        embeddings.append(item.embedding)
    return np.array(embeddings)

def search(question, file_chunks, file_embeddings, k=2):
    query = embed([question])[0]
    cosine_similarity=[]
    for embedding in file_embeddings:
        similarity = np.dot(query, embedding) / (np.linalg.norm(query) * np.linalg.norm(embedding))
        cosine_similarity.append(similarity)
    sorted_positions = np.argsort(cosine_similarity)[::-1][:k]
    return [file_chunks[i] for i in sorted_positions]


if __name__ == "__main__":
    for file in Path(__file__).parent.iterdir():
        try:
            file_text = read_document(file)
            file_chunks = chunk_text(file_text)
            file_embeddings = embed(file_chunks)
        except ValueError:
            continue
        print(f"file:{file.name}")
        print(search("What did she do for work?",file_chunks,file_embeddings))