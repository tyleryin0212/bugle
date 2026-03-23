import { useState, useRef, useEffect } from "react";
import "./ChatWindow.css";

export default function ChatWindow({ messages, loading, isOver, onSubmit, onHint }) {
  const [input, setInput] = useState("");
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!input.trim() || loading || isOver) return;
    onSubmit(input.trim());
    setInput("");
  };

  const handleHint = () => {
    if (loading || isOver) return;
    onHint();
  };

  return (
    <div className="chat-window">
      <div className="chat-messages">
        {messages.map((msg, i) => (
          <div key={i} className={`chat-msg chat-msg--${msg.role} ${msg.type ? `chat-msg--${msg.type}` : ""}`}>
            <div className="chat-bubble">
              <p>{msg.text}</p>
              {msg.hintText && (
                <p className="chat-hint-inline">Hint: {msg.hintText}</p>
              )}
            </div>
          </div>
        ))}
        {loading && (
          <div className="chat-msg chat-msg--system">
            <div className="chat-bubble chat-bubble--loading">
              <span className="dot" /><span className="dot" /><span className="dot" />
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      <form className="chat-input-bar" onSubmit={handleSubmit}>
        <button
          type="button"
          className="chat-hint-btn"
          onClick={handleHint}
          disabled={loading || isOver}
        >
          Hint
        </button>
        <input
          type="text"
          className="chat-input"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder={isOver ? "Game over" : "Type your answer..."}
          disabled={loading || isOver}
        />
        <button
          type="submit"
          className="chat-submit-btn"
          disabled={!input.trim() || loading || isOver}
        >
          Submit
        </button>
      </form>
    </div>
  );
}
