"use client";

import { useMemo, useState } from "react";
import React from "react";

type Message = {
  role: "user" | "assistant";
  content: string;
};

const EMBEDDING_MODELS = [
  "text-embedding-004",
  "gemini-embedding-001",
  "embedding-001"
];

const CHAT_MODELS = [
  "gemini-2.5-flash",
  "gemini-2.0-flash",
  "gemini-1.5-flash"
];

export default function Page() {
  const [file, setFile] = useState<File | null>(null);
  const [embeddingModel, setEmbeddingModel] = useState("text-embedding-004");
  const [chatModel, setChatModel] = useState("gemini-2.0-flash");
  const [uploadStatus, setUploadStatus] = useState("");
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState<Message[]>([]);
  const [isUploading, setIsUploading] = useState(false);
  const [isAsking, setIsAsking] = useState(false);

  const canAsk = useMemo(() => question.trim().length > 0 && !isAsking, [question, isAsking]);

  async function onUpload() {
    if (!file) {
      setUploadStatus("Choose or drop a PDF first.");
      return;
    }
    setIsUploading(true);
    setUploadStatus("Uploading and building index...");
    try {
      const fd = new FormData();
      fd.append("file", file);
      fd.append("embedding_model", embeddingModel);
      fd.append("chat_model", chatModel);
      const res = await fetch("http://127.0.0.1:8000/upload-configured", { method: "POST", body: fd });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Upload failed");
      setUploadStatus(`Indexed ${data.filename} using ${embeddingModel}`);
    } catch (e) {
      setUploadStatus(`Error: ${(e as Error).message}`);
    } finally {
      setIsUploading(false);
    }
  }

  async function onAsk() {
    if (!question.trim()) return;
    const q = question.trim();
    setMessages((m) => [...m, { role: "user", content: q }]);
    setQuestion("");
    setIsAsking(true);
    try {
      const res = await fetch("http://127.0.0.1:8000/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: q, chat_model: chatModel })
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Ask failed");
      setMessages((m) => [...m, { role: "assistant", content: data.answer || "No answer returned." }]);
    } catch (e) {
      setMessages((m) => [...m, { role: "assistant", content: `Error: ${(e as Error).message}` }]);
    } finally {
      setIsAsking(false);
    }
  }

  return (
    <main className="page">
      <aside className="sidebar">
        <h1>Doc Chat</h1>
        <p className="muted">Upload and choose models</p>

        <label className="label">Embedding model</label>
        <select value={embeddingModel} onChange={(e) => setEmbeddingModel(e.target.value)}>
          {EMBEDDING_MODELS.map((m) => (
            <option key={m} value={m}>{m}</option>
          ))}
        </select>

        <label className="label">Chat model</label>
        <select value={chatModel} onChange={(e) => setChatModel(e.target.value)}>
          {CHAT_MODELS.map((m) => (
            <option key={m} value={m}>{m}</option>
          ))}
        </select>

        <div
          className="dropzone"
          onDragOver={(e) => e.preventDefault()}
          onDrop={(e) => {
            e.preventDefault();
            const f = e.dataTransfer.files?.[0];
            if (f && f.type === "application/pdf") setFile(f);
          }}
        >
          <p>{file ? file.name : "Drag and drop PDF here"}</p>
          <input
            type="file"
            accept=".pdf,application/pdf"
            onChange={(e) => setFile(e.target.files?.[0] ?? null)}
          />
        </div>

        <button onClick={onUpload} disabled={isUploading}>
          {isUploading ? "Indexing..." : "Upload & Index"}
        </button>
        <p className="muted">{uploadStatus}</p>
      </aside>

      <section className="chat">
        <div className="messages">
          {messages.length === 0 && <p className="muted">Ask a question after indexing your PDF.</p>}
          {messages.map((msg, i) => (
            <div key={i} className={`bubble ${msg.role}`}>
              <span className="role">{msg.role === "user" ? "You" : "AI"}</span>
              <p>{msg.content}</p>
            </div>
          ))}
        </div>

        <div className="composer">
          <textarea
            rows={3}
            placeholder="Ask anything about your document..."
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
          />
          <button onClick={onAsk} disabled={!canAsk}>
            {isAsking ? "Thinking..." : "Send"}
          </button>
        </div>
      </section>
    </main>
  );
}
