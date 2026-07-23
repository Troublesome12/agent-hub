"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { listAgents, ProfessionSummary } from "@/lib/api";

export default function CatalogPage() {
  const [agents, setAgents] = useState<ProfessionSummary[]>([]);
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    listAgents()
      .then(setAgents)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return agents;
    return agents.filter(
      (a) => a.name.toLowerCase().includes(q) || a.industry.toLowerCase().includes(q)
    );
  }, [agents, query]);

  return (
    <div>
      <h1 className="text-2xl font-semibold mb-1">Browse AI agents</h1>
      <p className="text-black/60 mb-6">
        Pick a profession below, sign up for that agent, and start chatting.
      </p>

      <input
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        placeholder="Search by profession or industry…"
        className="w-full rounded-lg border border-black/15 px-4 py-2 mb-6 focus:outline-none focus:ring-2 focus:ring-accent"
      />

      {loading && <p className="text-black/50">Loading catalog…</p>}
      {error && (
        <p className="text-red-600">
          Couldn&apos;t reach the API ({error}). Is NEXT_PUBLIC_API_BASE_URL set correctly?
        </p>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {filtered.map((agent) => (
          <Link
            key={agent.slug}
            href={`/agents/${agent.slug}`}
            className="rounded-xl border border-black/10 bg-white p-4 hover:border-accent hover:shadow-sm transition"
          >
            <p className="text-xs uppercase tracking-wide text-accent font-medium">{agent.industry}</p>
            <h2 className="text-lg font-semibold mt-1">{agent.name}</h2>
            <p className="text-sm text-black/50 mt-2">{agent.sub_agent_count} specialized sub-agents</p>
          </Link>
        ))}
      </div>

      {!loading && !error && filtered.length === 0 && (
        <p className="text-black/50">No agents match &quot;{query}&quot;.</p>
      )}
    </div>
  );
}
