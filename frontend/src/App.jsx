import { useEffect, useMemo, useRef, useState } from "react";
import { Bot, RefreshCw, Send, Trash2 } from "lucide-react";
import { getHealth, sendChatMessage } from "./api.js";
import ChatInput from "./components/ChatInput.jsx";
import ChatMessage from "./components/ChatMessage.jsx";
import ExamplePrompts from "./components/ExamplePrompts.jsx";
import StatusBadge from "./components/StatusBadge.jsx";
import assistantLogo from "./assets/assistant-logo.png";

const welcomeMessage = {
  id: "welcome",
  role: "assistant",
  answer:
    "Welcome. Ask about attendance totals, grade and program performance, specific dates, or trend summaries.",
  route: "fallback",
  llm_used: false,
};

export default function App() {
  const [messages, setMessages] = useState([welcomeMessage]);
  const [health, setHealth] = useState(null);
  const [healthError, setHealthError] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState("");
  const messageEndRef = useRef(null);

  const apiStatus = useMemo(() => {
    if (healthError) return "offline";
    if (health?.status === "ok") return "online";
    return "checking";
  }, [health, healthError]);

  async function refreshHealth() {
    setHealthError("");
    try {
      const response = await getHealth();
      setHealth(response);
    } catch (err) {
      setHealth(null);
      setHealthError(err.message);
    }
  }

  async function handleSend(message) {
    const text = message.trim();
    if (!text || isLoading) return;

    setError("");
    setMessages((current) => [
      ...current,
      { id: crypto.randomUUID(), role: "user", answer: text },
    ]);
    setIsLoading(true);

    try {
      const response = await sendChatMessage(text);
      setMessages((current) => [
        ...current,
        { id: crypto.randomUUID(), role: "assistant", ...response },
      ]);
    } catch (err) {
      setError("Backend unavailable. Check Docker and FastAPI, then try again.");
      setMessages((current) => [
        ...current,
        {
          id: crypto.randomUUID(),
          role: "assistant",
          answer: "I could not reach the backend API.",
          route: "fallback",
          llm_used: false,
          error: err.message,
        },
      ]);
    } finally {
      setIsLoading(false);
    }
  }

  function clearChat() {
    setMessages([welcomeMessage]);
    setError("");
  }

  useEffect(() => {
    refreshHealth();
  }, []);

  useEffect(() => {
    messageEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isLoading]);

  return (
    <main className="app-shell">
      <header className="top-header">
        <div className="brand-block">
          <div className="logo-mark">
            <img
              src={assistantLogo}
              alt=""
              onError={(event) => event.currentTarget.remove()}
            />
          </div>
          <div>
            <h1>InsightBot</h1>
          </div>
        </div>
        <StatusBadge status={apiStatus} health={health} />
      </header>

      <section className="hero-section">
        <div className="chat-panel">
          <div className="panel-toolbar">
            <div className="panel-identity">
              <div className="ai-mark">
                <Bot size={22} />
              </div>
              <div>
                <h2>How can I help you today?</h2>
                <p>Ask about attendance totals, grades, programs, timings, or trends.</p>
              </div>
            </div>
            <div className="panel-actions">
              <button
                className="icon-button"
                type="button"
                onClick={refreshHealth}
                aria-label="Refresh API health"
              >
                <RefreshCw size={18} />
              </button>
              <button
                className="icon-button"
                type="button"
                onClick={clearChat}
                aria-label="Clear chat"
              >
                <Trash2 size={18} />
              </button>
            </div>
          </div>

          <ExamplePrompts onSelect={handleSend} disabled={isLoading} />

          <section className="message-area" aria-live="polite">
            {messages.map((message) => (
              <ChatMessage
                key={message.id}
                message={message}
                onSuggestion={handleSend}
                disabled={isLoading}
              />
            ))}
            {isLoading && (
              <div className="loading-row">
                <span />
                <span />
                <span />
                <strong>Thinking...</strong>
              </div>
            )}
            <div ref={messageEndRef} />
          </section>

          {error && <div className="error-banner">{error}</div>}

          <ChatInput
            onSend={handleSend}
            disabled={isLoading}
            icon={<Send size={18} />}
          />
        </div>
      </section>
    </main>
  );
}
