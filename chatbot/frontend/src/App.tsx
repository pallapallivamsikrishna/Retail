import { FormEvent, useEffect, useState } from "react";

const API_URL = "http://127.0.0.1:8010";

type Message = { role: "user" | "assistant"; text: string; sources?: string[] };

function App() {
  const [sessionId] = useState(() => {
    const saved = window.localStorage.getItem("retail-chat-session");
    if (saved) return saved;
    const created = crypto.randomUUID();
    window.localStorage.setItem("retail-chat-session", created);
    return created;
  });
  const [messages, setMessages] = useState<Message[]>([
    { role: "assistant", text: "Hello. Ask me about the knowledge stored in MongoDB." },
  ]);
  const [question, setQuestion] = useState("");
  const [title, setTitle] = useState("");
  const [content, setContent] = useState("");
  const [status, setStatus] = useState("Checking MongoDB connection...");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    fetch(`${API_URL}/health`)
      .then((response) => response.json())
      .then((data) => setStatus(data.ready ? "MongoDB connected" : "MongoDB disconnected"))
      .catch(() => setStatus("Chatbot backend unavailable"));

    fetch(`${API_URL}/history/${sessionId}`)
      .then((response) => response.json())
      .then((data) => {
        if (data.messages?.length) {
          setMessages(data.messages.map((item: { role: "user" | "assistant"; message: string }) => ({ role: item.role, text: item.message })));
        }
      })
      .catch(() => undefined);
  }, [sessionId]);

  async function sendMessage(event: FormEvent) {
    event.preventDefault();
    if (!question.trim() || busy) return;
    const text = question.trim();
    setQuestion("");
    setMessages((current) => [...current, { role: "user", text }]);
    setBusy(true);
    try {
      const response = await fetch(`${API_URL}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text, session_id: sessionId }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Chat request failed");
      setMessages((current) => [...current, { role: "assistant", text: data.answer, sources: data.sources }]);
    } catch (error) {
      setMessages((current) => [...current, { role: "assistant", text: error instanceof Error ? error.message : "Chat request failed" }]);
    } finally {
      setBusy(false);
    }
  }

  async function addDocument(event: FormEvent) {
    event.preventDefault();
    if (!title.trim() || !content.trim()) return;
    const response = await fetch(`${API_URL}/documents`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title, content, category: "retail" }),
    });
    if (response.ok) {
      setTitle("");
      setContent("");
      setStatus("Knowledge document added to MongoDB");
    } else {
      const data = await response.json();
      setStatus(data.detail || "Could not add document");
    }
  }

  return (
    <div className="shell">
      <header>
        <div>
          <span className="eyebrow">RETAIL INTELLIGENCE / MONGODB</span>
          <h1>Knowledge Chatbot</h1>
          <p>Standalone assistant backed by your MongoDB knowledge base.</p>
        </div>
        <span className={`status ${status.includes("connected") ? "online" : ""}`}>{status}</span>
      </header>
      <nav className="connected-nav">
        <a href="http://127.0.0.1:5173/digital-twin">Open PostgreSQL Digital Twin</a>
        <a href="http://127.0.0.1:5173/">Open Retail Dashboard</a>
      </nav>
      <main>
        <section className="chat-panel">
          <div className="messages">
            {messages.map((message, index) => (
              <article className={`message ${message.role}`} key={`${message.role}-${index}`}>
                <span>{message.role === "assistant" ? "BOT" : "YOU"}</span>
                <p>{message.text}</p>
                {message.sources && message.sources.length > 0 && <small>Sources: {message.sources.join(", ")}</small>}
              </article>
            ))}
          </div>
          <form className="ask" onSubmit={sendMessage}>
            <input value={question} onChange={(event) => setQuestion(event.target.value)} placeholder="Ask about products, policies, or operations..." />
            <button disabled={busy}>{busy ? "..." : "Send"}</button>
          </form>
        </section>
        <aside>
          <span className="eyebrow">MONGO KNOWLEDGE BASE</span>
          <h2>Add context</h2>
          <p>Store a document in MongoDB, then ask the chatbot about it.</p>
          <form className="document-form" onSubmit={addDocument}>
            <input value={title} onChange={(event) => setTitle(event.target.value)} placeholder="Document title" />
            <textarea value={content} onChange={(event) => setContent(event.target.value)} placeholder="Knowledge or policy content" rows={7} />
            <button>Add document</button>
          </form>
          <div className="architecture"><strong>Separate service</strong><span>Frontend :5174</span><span>Backend :8010</span><span>MongoDB :27017</span></div>
        </aside>
      </main>
    </div>
  );
}

export default App;
