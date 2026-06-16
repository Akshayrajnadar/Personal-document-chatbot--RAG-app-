# Personal Document Chatbot (RAG App)

A local document question-answering app that lets you upload PDF files, index their text with Gemini embeddings, and ask questions through a FastAPI backend or a Next.js frontend.

## Features

- Upload and index text-based PDF documents
- Store document chunks in a local FAISS vector index
- Ask natural-language questions about indexed documents
- Choose Gemini embedding and chat models from the frontend
- Use either the built-in FastAPI HTML page or the Next.js UI

## Project Structure

```text
.
|-- main.py              # FastAPI app and API routes
|-- ingest.py            # PDF loading, chunking, embeddings, FAISS indexing
|-- retriever.py         # FAISS loading and RetrievalQA answering
|-- frontend/            # Next.js frontend
|-- uploads/             # Uploaded PDF files
`-- faiss_index/         # Generated FAISS index files
```

## Requirements

- Python 3.10+
- Node.js 18+
- A Gemini API key

## Backend Setup

Create and activate a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install Python dependencies:

```powershell
pip install fastapi uvicorn python-dotenv python-multipart pypdf faiss-cpu langchain-community langchain-google-genai langchain-text-splitters langchain-classic
```

Create a `.env` file in the project root:

```env
GOOGLE_API_KEY=your_gemini_api_key_here
GEMINI_EMBEDDING_MODEL=text-embedding-004
GEMINI_CHAT_MODEL=gemini-2.0-flash
MAX_EMBED_CHUNKS=80
```

Start the FastAPI backend:

```powershell
uvicorn main:app --reload
```

The backend runs at:

```text
http://127.0.0.1:8000
```

You can also use the simple built-in UI at:

```text
http://127.0.0.1:8000/app
```

## Frontend Setup

In a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open:

```text
http://localhost:3000
```

The frontend expects the backend to be running at `http://127.0.0.1:8000`.

## API Endpoints

### `POST /upload`

Uploads a PDF and builds a FAISS index using the default configured models.

Form field:

- `file`: PDF file

### `POST /upload-configured`

Uploads a PDF and builds a FAISS index with selected models.

Form fields:

- `file`: PDF file
- `embedding_model`: Gemini embedding model, for example `text-embedding-004`
- `chat_model`: Gemini chat model, for example `gemini-2.0-flash`

### `POST /ask`

Asks a question against the current FAISS index.

Example JSON body:

```json
{
  "question": "What is this document about?",
  "chat_model": "gemini-2.0-flash"
}
```

## Notes

- The app works best with text-based PDFs. Scanned or image-only PDFs need OCR first.
- `faiss_index/` and `uploads/` are generated local data folders.
- If embedding quota is exceeded, retry later or lower `MAX_EMBED_CHUNKS`.
- The current FAISS index is replaced each time a new PDF is uploaded and indexed.
