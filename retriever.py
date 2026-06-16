from langchain_community.vectorstores import FAISS
from langchain_google_genai import GoogleGenerativeAIEmbeddings, ChatGoogleGenerativeAI
import os
import json
try:
    # Older / monolithic LangChain
    from langchain.chains import RetrievalQA
except ImportError:
    # Newer LangChain split package
    from langchain_classic.chains import RetrievalQA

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

def _build_llm(api_key: str, selected_model: str | None = None) -> ChatGoogleGenerativeAI:
    preferred = selected_model or os.getenv("GEMINI_CHAT_MODEL")
    candidates = [
        preferred,
        "gemini-2.5-flash",
        "models/gemini-2.5-flash",
        "gemini-2.5-flash-lite",
        "models/gemini-2.5-flash-lite",
        "gemini-2.0-flash",
        "models/gemini-2.0-flash",
        "gemini-2.0-flash-lite",
        "models/gemini-2.0-flash-lite",
        "gemini-1.5-flash",
        "models/gemini-1.5-flash",
        "gemini-1.5-flash-8b",
        "models/gemini-1.5-flash-8b",
        "gemini-1.5-pro",
        "models/gemini-1.5-pro",
    ]
    last_err = None
    for model_name in [m for m in candidates if m]:
        try:
            llm = ChatGoogleGenerativeAI(
                model=model_name,
                temperature=0,
                api_key=api_key
            )
            llm.invoke("health-check")
            return llm
        except Exception as e:
            last_err = e
    raise ValueError(
        "No supported Gemini chat model found for this API key/project. "
        "Set GEMINI_CHAT_MODEL in .env to an available model."
    ) from last_err

def _read_index_metadata() -> dict:
    try:
        with open("faiss_index/metadata.json", "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}

def get_answer(question: str, chat_model: str | None = None) -> dict:
    api_key = _get_gemini_api_key()
    meta = _read_index_metadata()
    embeddings, _ = _build_embeddings(meta.get("embedding_model"))
    db = FAISS.load_local(
        "faiss_index",
        embeddings,
        allow_dangerous_deserialization=True
    )
    retriever = db.as_retriever(search_kwargs={"k": 4})

    llm = _build_llm(api_key, chat_model or meta.get("chat_model"))
    chain = RetrievalQA.from_chain_type(llm, retriever=retriever, return_source_documents=True)

    result = chain.invoke({"query": question})
    return {"answer": result["result"], "sources": result["source_documents"]}
