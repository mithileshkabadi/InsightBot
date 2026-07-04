import { useState } from "react";

export default function ChatInput({ onSend, disabled, icon }) {
  const [value, setValue] = useState("");

  function submit(event) {
    event.preventDefault();
    const message = value.trim();
    if (!message) return;
    onSend(message);
    setValue("");
  }

  return (
    <form className="chat-input" onSubmit={submit}>
      <input
        type="text"
        value={value}
        onChange={(event) => setValue(event.target.value)}
        placeholder="Ask about attendance data..."
        disabled={disabled}
      />
      <button type="submit" disabled={disabled || !value.trim()}>
        {icon}
        <span>Send</span>
      </button>
    </form>
  );
}
