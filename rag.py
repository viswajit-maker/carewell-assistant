import os
import re
import sys
import httpx
from dotenv import load_dotenv
from pypdf import PdfReader
import chromadb

load_dotenv(override=True)  # values in .env win over old Windows environment variables

# NOTE: the MCP server talks over stdout, so never print() to stdout here. Logs go to stderr.
folder = os.path.dirname(os.path.abspath(__file__))
pdf_file = os.path.join(folder, "clinic_knowledge.pdf")
db_folder = os.path.join(folder, "chroma_db")

# EMBEDDINGS = gemini (free key) | openai (paid) | local (free, but downloads a model from AWS S3)
mode = os.getenv("EMBEDDINGS", "gemini").lower()

print("Embedding provider:", mode, file=sys.stderr)

if mode not in ("gemini", "openai", "local"):
    sys.exit("ERROR: EMBEDDINGS must be gemini, openai or local")
if mode == "gemini" and not os.getenv("GEMINI_API_KEY"):
    sys.exit("ERROR: GEMINI_API_KEY not found in .env (get one at https://aistudio.google.com/apikey)")
if mode == "openai" and not os.getenv("OPENAI_API_KEY"):
    sys.exit("ERROR: OPENAI_API_KEY not found in .env")
if not os.path.exists(pdf_file):
    sys.exit("ERROR: clinic_knowledge.pdf not found. Run: python generate_kb.py")


def embed(texts, is_query=False):
    """Turn a list of texts into a list of vectors, using the provider chosen in .env."""
    if mode == "openai":
        from openai import OpenAI
        client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        resp = client.embeddings.create(model="text-embedding-3-small", input=texts)
        return [d.embedding for d in resp.data]

    if mode == "gemini":
        model = os.getenv("GEMINI_EMBED_MODEL", "gemini-embedding-001")
        task = "RETRIEVAL_QUERY" if is_query else "RETRIEVAL_DOCUMENT"
        body = {"requests": [
            {"model": "models/" + model, "content": {"parts": [{"text": t}]}, "taskType": task}
            for t in texts
        ]}
        url = "https://generativelanguage.googleapis.com/v1beta/models/" + model + ":batchEmbedContents"
        r = httpx.post(url, json=body, headers={"x-goog-api-key": os.getenv("GEMINI_API_KEY")}, timeout=60)
        if r.status_code != 200:
            sys.exit("ERROR: Gemini embedding call failed (" + str(r.status_code) + "): " + r.text[:300])
        return [e["values"] for e in r.json()["embeddings"]]

    from chromadb.utils.embedding_functions import DefaultEmbeddingFunction
    return [[float(x) for x in v] for v in DefaultEmbeddingFunction()(texts)]


chroma_client = chromadb.PersistentClient(path=db_folder)

# One collection per provider, because vectors from different providers cannot be mixed.
# We always pass our own embeddings, so Chroma never tries to download anything.
collection = chroma_client.get_or_create_collection(name="clinic_" + mode)

# Index the PDF only the first time. If you change the PDF, delete the chroma_db folder.
if collection.count() == 0:
    reader = PdfReader(pdf_file)
    full_text = ""
    for page in reader.pages:
        full_text = full_text + (page.extract_text() or "") + "\n"

    # One chunk per "Entry:" (doctor / service / policy); text before the first entry is the intro chunk
    parts = re.split(r"(?=Entry:)", full_text)
    chunks = [p.strip() for p in parts if p.strip() != ""]
    ids = ["chunk_" + str(i) for i in range(len(chunks))]

    collection.add(documents=chunks, ids=ids, embeddings=embed(chunks))
    print("Indexed", len(chunks), "chunks using", mode, file=sys.stderr)


def search(question, n_results=3):
    """Return the most relevant chunks of the PDF as one text block."""
    results = collection.query(query_embeddings=embed([question], is_query=True), n_results=n_results)
    return "\n\n".join(results["documents"][0])
