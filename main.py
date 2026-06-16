from fastapi import FastAPI, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi import HTTPException
from ingest import build_index, QuotaExceededError
from retriever import get_answer
import shutil, os
from dotenv import load_dotenv

load_dotenv()

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

os.makedirs("uploads", exist_ok=True)

@app.post("/upload")
async def upload_pdf(file: UploadFile = File(...)):
    path = f"uploads/{file.filename}"
    with open(path, "wb") as f:
        shutil.copyfileobj(file.file, f)
    try:
        build_index(path)
    except QuotaExceededError as e:
        raise HTTPException(status_code=429, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to index PDF: {type(e).__name__}: {e}"
        )
    return {"status": "indexed", "filename": file.filename}

@app.post("/upload-configured")
async def upload_pdf_configured(
    file: UploadFile = File(...),
    embedding_model: str = Form("text-embedding-004"),
    chat_model: str = Form("gemini-2.0-flash")
):
    path = f"uploads/{file.filename}"
    with open(path, "wb") as f:
        shutil.copyfileobj(file.file, f)
    try:
        build_index(path, embedding_model=embedding_model, chat_model=chat_model)
    except QuotaExceededError as e:
        raise HTTPException(status_code=429, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to index PDF: {type(e).__name__}: {e}"
        )
    return {"status": "indexed", "filename": file.filename, "embedding_model": embedding_model, "chat_model": chat_model}

@app.post("/ask")
async def ask(payload: dict):
    try:
        result = get_answer(payload["question"], payload.get("chat_model"))
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to answer question: {type(e).__name__}: {e}"
        )

@app.get("/")
async def root():
    return {"message": "RAG chatbot is running!"}

@app.get("/app", response_class=HTMLResponse)
async def app_ui():
    return """
<!doctype html>
<html>
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>RAG Chatbot</title>
  <style>
    body { font-family: Arial, sans-serif; margin: 2rem; max-width: 760px; }
    h1 { margin-bottom: 1rem; }
    .card { border: 1px solid #ddd; border-radius: 10px; padding: 1rem; margin-bottom: 1rem; }
    input, textarea, button { width: 100%; margin-top: 0.5rem; padding: 0.65rem; }
    button { cursor: pointer; }
    pre { background: #f8f8f8; padding: 0.75rem; border-radius: 8px; white-space: pre-wrap; }
    .muted { color: #666; font-size: 0.92rem; }
  </style>
</head>
<body>
  <h1>Personal Document Chatbot</h1>
  <p class="muted">1) Upload a PDF. 2) Ask questions from that document.</p>

  <div class="card">
    <h3>Upload PDF</h3>
    <input id="pdfFile" type="file" accept=".pdf" />
    <button onclick="uploadPdf()">Upload & Index</button>
    <p id="uploadStatus" class="muted"></p>
  </div>

  <div class="card">
    <h3>Ask Question</h3>
    <textarea id="question" rows="4" placeholder="Ask something about your uploaded PDF..."></textarea>
    <button onclick="askQuestion()">Get Answer</button>
    <h4>Answer</h4>
    <pre id="answer"></pre>
  </div>

  <script>
    async function uploadPdf() {
      const fileInput = document.getElementById("pdfFile");
      const status = document.getElementById("uploadStatus");
      if (!fileInput.files.length) {
        status.textContent = "Please choose a PDF file first.";
        return;
      }

      const formData = new FormData();
      formData.append("file", fileInput.files[0]);
      status.textContent = "Uploading and indexing...";

      try {
        const res = await fetch("/upload", { method: "POST", body: formData });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Upload failed");
        status.textContent = `Indexed: ${data.filename}`;
      } catch (err) {
        status.textContent = `Error: ${err.message}`;
      }
    }

    async function askQuestion() {
      const question = document.getElementById("question").value.trim();
      const answerEl = document.getElementById("answer");
      if (!question) {
        answerEl.textContent = "Please enter a question.";
        return;
      }

      answerEl.textContent = "Thinking...";
      try {
        const res = await fetch("/ask", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ question })
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Ask failed");
        answerEl.textContent = data.answer || "No answer returned.";
      } catch (err) {
        answerEl.textContent = `Error: ${err.message}`;
      }
    }
  </script>
</body>
</html>
"""
# uvicorn main:app --reload