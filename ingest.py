import os
import json
import re
import time
from langchain_community.document_loaders import PyPDFLoader
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_community.vectorstores import FAISS

try:
    # Newer LangChain versions
    from langchain_text_splitters import RecursiveCharacterTextSplitter
except ImportError:
    # Backward compatibility for older LangChain versions
    from langchain.text_splitter import RecursiveCharacterTextSplitter

class QuotaExceededError(ValueError):
    pass

def _get_gemini_api_key() -> str:
    # Preferred env vars for Gemini SDKs; fallback kept for local compatibility.
    key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY") or os.getenv("OPENAI_API_KEY")
    if not key:
        raise ValueError(
            "Missing API key. Set GOOGLE_API_KEY (preferred) or GEMINI_API_KEY in .env."
        )
    return key

def _build_embeddings(selected_model: str | None = None) -> tuple[GoogleGenerativeAIEmbeddings, str]:
    api_key = _get_gemini_api_key()
    preferred = selected_model or os.getenv("GEMINI_EMBEDDING_MODEL")
    candidates = [
        preferred,
        "text-embedding-004",
        "models/text-embedding-004",
        "embedding-001",
        "models/embedding-001",
        "gemini-embedding-001",
        "models/gemini-embedding-001",
    ]
    last_err = None
    for model_name in [m for m in candidates if m]:
        try:
            emb = GoogleGenerativeAIEmbeddings(model=model_name, api_key=api_key)
            emb.embed_query("health-check")
            return emb, model_name
        except Exception as e:
            last_err = e
    raise ValueError(
        "No supported Gemini embedding model found for this API key/project. "
        "Set GEMINI_EMBEDDING_MODEL in .env (or pass embedding_model from UI) to a model available in your account."
    ) from last_err

def build_index(pdf_path: str, embedding_model: str | None = None, chat_model: str | None = None):
    loader = PyPDFLoader(pdf_path)
    docs = loader.load()
    if not docs:
        raise ValueError("No pages were read from the PDF.")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50
    )
    chunks = splitter.split_documents(docs)
    # Filter chunks with no extractable text (common with image-only/scanned PDFs).
    chunks = [c for c in chunks if c.page_content and c.page_content.strip()]
    if not chunks:
        raise ValueError(
            "No extractable text found in this PDF. Upload a text-based PDF (or OCR the scanned file first)."
        )
    max_chunks = int(os.getenv("MAX_EMBED_CHUNKS", "80"))
    if len(chunks) > max_chunks:
        chunks = chunks[:max_chunks]

    embeddings, resolved_embedding_model = _build_embeddings(embedding_model)
    max_attempts = 3
    last_err = None
    db = None
    for attempt in range(1, max_attempts + 1):
        try:
            db = FAISS.from_documents(chunks, embeddings)
            break
        except Exception as e:
            msg = str(e)
            last_err = e
            if "RESOURCE_EXHAUSTED" not in msg and "429" not in msg:
                raise
            retry_seconds = 20
            m = re.search(r"retry in ([0-9]+(?:\.[0-9]+)?)s", msg, re.IGNORECASE)
            if m:
                retry_seconds = int(float(m.group(1))) + 1
            if attempt < max_attempts:
                time.sleep(retry_seconds)
            else:
                raise QuotaExceededError(
                    f"Embedding quota exceeded. Please retry in about {retry_seconds}s "
                    "or reduce document size. You can also wait for rate-limit reset."
                ) from e
    if db is None:
        raise last_err if last_err else RuntimeError("Index creation failed.")
    db.save_local("faiss_index")
    with open("faiss_index/metadata.json", "w", encoding="utf-8") as f:
        json.dump(
            {
                "embedding_model": resolved_embedding_model,
                "chat_model": chat_model or os.getenv("GEMINI_CHAT_MODEL", "")
            },
            f
        )
    return db
