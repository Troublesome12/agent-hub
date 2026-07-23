"use client";

import { useState } from "react";
import { ChatMessage, sendChat } from "@/lib/api";

export default function ChatWindow({
  slug,
  token,
  agentName,
  subAgentSlug,
}: {
  slug: string;
  token: string;
  agentName: string;
  subAgentSlug?: string;
}) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSend(e: React.FormEvent) {
    e.preventDefault();
    const text = input.trim();
    if (!text || sending) return;

    const nextMessages: ChatMessage[] = [...messages, { role: "user", content: text }];
    setMessages(nextMessages);
    setInput("");
    setError(null);
    setSending(true);

    try {
      const res = await sendChat(slug, token, nextMessages, subAgentSlug);
      setMessages([...nextMessages, { role: "assistant", content: res.content }]);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setSending(false);
    }
  }

  return (
    <div className="flex flex-col h-[70vh] rounded-xl border border-black/10 bg-white">
      <div className="border-b border-black/10 px-4 py-3">
        <p className="font-medium">{agentName}</p>
      </div>

      <div className="flex-1 overflow-y-auto px-4 py-3 space-y-3">
        {messages.length === 0 && (
          <p className="text-black/40 text-sm">Say hello to {agentName} to get started.</p>
        )}
        {messages.map((m, i) => (
          <div
            key={i}
            className={`max-w-[80%] rounded-lg px-3 py-2 text-sm ${
              m.role === "user" ? "ml-auto bg-accent text-white" : "bg-black/5 text-ink"
            }`}
          >
            {m.content}
          </div>
        ))}
        {sending && <p className="text-black/40 text-sm">{agentName} is typing…</p>}
      </div>

      {error && <p className="px-4 text-sm text-red-600">{error}</p>}

      <form onSubmit={handleSend} className="border-t border-black/10 p-3 flex gap-2">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder={`Message ${agentName}…`}
          className="flex-1 rounded-lg border border-black/15 px-3 py-2"
        />
        <button
          type="submit"
          disabled={sending}
          className="rounded-lg bg-accent text-white px-4 py-2 font-medium disabled:opacity-50"
        >
          Send
        </button>
      </form>
    </div>
  );
}
