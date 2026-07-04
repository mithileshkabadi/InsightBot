function routeLabel(route) {
  if (route === "sql") return "SQL";
  if (route === "rag") return "RAG";
  if (route === "fallback") return "Fallback";
  return route || "Assistant";
}

function badgeClass(badge) {
  const normalized = badge.toLowerCase();
  if (normalized === "sql") return "badge-sql";
  if (normalized === "rag" || normalized === "rag used") return "badge-rag";
  if (normalized === "fallback" || normalized === "no rag") {
    return "badge-fallback";
  }
  if (normalized === "llm") return "badge-llm";
  return "badge-neutral";
}

export default function ChatMessage({ message, onSuggestion, disabled }) {
  const isUser = message.role === "user";
  const badges = [];

  if (!isUser) {
    badges.push(routeLabel(message.route));
    badges.push(message.llm_used ? "LLM" : "No LLM");
    if (message.rag_used !== undefined) {
      badges.push(message.rag_used ? "RAG Used" : "No RAG");
    }
    if (message.intent) {
      badges.push(message.intent);
    }
  }

  return (
    <article className={`message-row ${isUser ? "from-user" : "from-assistant"}`}>
      <div className="message-bubble">
        <p>{message.answer}</p>
        {message.error && <small className="message-error">{message.error}</small>}
        {badges.length > 0 && (
          <div className="message-meta">
            {badges.map((badge) => (
              <span className={badgeClass(badge)} key={badge}>
                {badge}
              </span>
            ))}
          </div>
        )}
        {!isUser && message.suggestions?.length > 0 && (
          <div className="suggestion-chips">
            {message.suggestions.map((suggestion) => (
              <button
                key={suggestion}
                type="button"
                onClick={() => onSuggestion(suggestion)}
                disabled={disabled}
              >
                {suggestion}
              </button>
            ))}
          </div>
        )}
      </div>
    </article>
  );
}
