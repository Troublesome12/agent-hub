"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { getAgent, login, signup, saveToken, getToken, ProfessionDetail } from "@/lib/api";

export default function AgentDetailPage({ params }: { params: { slug: string } }) {
  const { slug } = params;
  const router = useRouter();

  const [agent, setAgent] = useState<ProfessionDetail | null>(null);
  const [mode, setMode] = useState<"login" | "signup">("login");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [alreadyLoggedIn, setAlreadyLoggedIn] = useState(false);

  useEffect(() => {
    getAgent(slug).then(setAgent).catch((e) => setError(e.message));
    setAlreadyLoggedIn(Boolean(getToken(slug)));
  }, [slug]);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const fn = mode === "login" ? login : signup;
      const res = await fn(slug, username, password);
      saveToken(slug, res.access_token);
      router.push(`/agents/${slug}/chat`);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  if (error && !agent) {
    return <p className="text-red-600">Couldn&apos;t load this agent: {error}</p>;
  }
  if (!agent) return <p className="text-black/50">Loading…</p>;

  return (
    <div className="grid md:grid-cols-2 gap-8">
      <div>
        <p className="text-xs uppercase tracking-wide text-accent font-medium">{agent.industry}</p>
        <h1 className="text-2xl font-semibold mt-1">{agent.name}</h1>
        <p className="text-black/60 mt-2">
          Chat with the {agent.name} agent, or dive into one of its specialized sub-agents below.
        </p>

        <h2 className="text-sm font-semibold uppercase tracking-wide text-black/50 mt-6 mb-2">
          Specialized sub-agents
        </h2>
        <ul className="space-y-2">
          {agent.sub_agents.map((sub) => (
            <li key={sub.slug} className="rounded-lg border border-black/10 bg-white p-3">
              <p className="font-medium">{sub.name}</p>
              <p className="text-sm text-black/50">{sub.task_description}</p>
            </li>
          ))}
        </ul>

        {alreadyLoggedIn && (
          <button
            onClick={() => router.push(`/agents/${slug}/chat`)}
            className="mt-6 rounded-lg bg-accent text-white px-4 py-2 font-medium"
          >
            Continue to chat →
          </button>
        )}
      </div>

      <div className="rounded-xl border border-black/10 bg-white p-6 h-fit">
        <div className="flex gap-4 mb-4 text-sm font-medium">
          <button
            className={mode === "login" ? "text-accent border-b-2 border-accent pb-1" : "text-black/40 pb-1"}
            onClick={() => setMode("login")}
          >
            Log in
          </button>
          <button
            className={mode === "signup" ? "text-accent border-b-2 border-accent pb-1" : "text-black/40 pb-1"}
            onClick={() => setMode("signup")}
          >
            Sign up
          </button>
        </div>

        <p className="text-xs text-black/50 mb-4">
          This account is scoped only to the {agent.name} agent — it won&apos;t work for any other agent.
        </p>

        <form onSubmit={handleSubmit} className="space-y-3">
          <input
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            placeholder="Username"
            required
            minLength={3}
            className="w-full rounded-lg border border-black/15 px-3 py-2"
          />
          <input
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            type="password"
            placeholder="Password"
            required
            minLength={8}
            className="w-full rounded-lg border border-black/15 px-3 py-2"
          />
          {error && <p className="text-sm text-red-600">{error}</p>}
          <button
            type="submit"
            disabled={submitting}
            className="w-full rounded-lg bg-accent text-white px-4 py-2 font-medium disabled:opacity-50"
          >
            {submitting ? "Please wait…" : mode === "login" ? "Log in" : "Create account"}
          </button>
        </form>
      </div>
    </div>
  );
}
