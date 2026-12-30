import { useState, useRef, useEffect } from "react";
import { api } from "../../services/api";

const LANGS = {
  en: ["English", "en-IN"],
  te: ["తెలుగు", "te-IN"],
  hi: ["हिन्दी", "hi-IN"]
};

export default function Assistant() {
  const [lang, setLang] = useState("en");
  const [text, setText] = useState("");
  const [msgs, setMsgs] = useState([
    {
      from: "bot",
      text: "Hi! Try: remind me to submit record tomorrow"
    }
  ]);
  const [loading, setLoading] = useState(false);
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [msgs]);

  async function sendMessage(e) {
    e.preventDefault();

    if (!text.trim() || loading) return;

    const message = text.trim();

    setMsgs(prev => [...prev, { from: "user", text: message }]);
    setText("");
    setLoading(true);

    try {
      const response = await api.chat(message, lang);

      setMsgs(prev => [
        ...prev,
        {
          from: "bot",
          text: response.reply || "I received your message."
        }
      ]);
    } catch (error) {
      setMsgs(prev => [
        ...prev,
        {
          from: "bot",
          text: error?.message || "Unable to reach the LIFEWEAVE server. Please try again."
        }
      ]);
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="card">
      <h2>AI Assistant</h2>

      <div>
        {Object.entries(LANGS).map(([key, value]) => (
          <button
            key={key}
            type="button"
            onClick={() => setLang(key)}
            disabled={lang === key}
          >
            {value[0]}
          </button>
        ))}
      </div>

      <div className="chat">
        {msgs.map((msg, index) => (
          <div key={index} className={`msg ${msg.from}`}>
            {msg.text}
          </div>
        ))}
        {loading && <p>Thinking...</p>}
        <div ref={bottomRef} />
      </div>

      <form onSubmit={sendMessage}>
        <input
          value={text}
          onChange={e => setText(e.target.value)}
          placeholder="Ask LIFEWEAVE anything..."
          maxLength={4000}
          aria-label="Message"
        />
        <button type="submit" disabled={loading}>
          Send
        </button>
      </form>
    </section>
  );
}