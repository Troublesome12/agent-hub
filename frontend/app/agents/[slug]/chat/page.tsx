"use client";

import { useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { getAgent, getToken, clearToken, ProfessionDetail } from "@/lib/api";
import ChatWindow from "@/components/ChatWindow";

export default function ChatPage({ params }: { params: { slug: string } }) {
  const { slug } = params;
  const router = useRouter();
  const searchParams = useSearchParams();
  const subAgentSlug = searchParams.get("sub") || undefined;

  const [agent, setAgent] = useState<ProfessionDetail | null>(null);
  const [token, setToken] = useState<string | null>(null);

  useEffect(() => {
    const t = getToken(slug);
    if (!t) {
      router.replace(`/agents/${slug}`);
      return;
    }
    setToken(t);
    getAgent(slug).then(setAgent);
  }, [slug, router]);

  if (!agent || !token) return <p className="text-black/50">Loading…</p>;

  const activeSubAgent = agent.sub_agents.find((s) => s.slug === subAgentSlug);
  const agentName = activeSubAgent ? `${activeSubAgent.name} (${agent.name})` : agent.name;

  return (
    <div>
      <div className="flex items-center justify-between mb-4">
        <div>
          <p className="text-xs uppercase tracking-wide text-accent font-medium">{agent.industry}</p>
          <h1 className="text-xl font-semibold">{agent.name}</h1>
        </div>
        <button
          onClick={() => {
            clearToken(slug);
            router.push(`/agents/${slug}`);
          }}
          className="text-sm text-black/50 hover:text-black"
        >
          Log out of this agent
        </button>
      </div>

      {agent.sub_agents.length > 0 && (
        <div className="flex flex-wrap gap-2 mb-4">
          <a
            href={`/agents/${slug}/chat`}
            className={`text-sm rounded-full px-3 py-1 border ${
              !subAgentSlug ? "bg-accent text-white border-accent" : "border-black/15"
            }`}
          >
            {agent.name} (main)
          </a>
          {agent.sub_agents.map((sub) => (
            <a
              key={sub.slug}
              href={`/agents/${slug}/chat?sub=${sub.slug}`}
              className={`text-sm rounded-full px-3 py-1 border ${
                subAgentSlug === sub.slug ? "bg-accent text-white border-accent" : "border-black/15"
              }`}
            >
              {sub.name}
            </a>
          ))}
        </div>
      )}

      {/* Same ChatWindow component powers every agent and every sub-agent —
          only the slug/name props differ. */}
      <ChatWindow slug={slug} token={token} agentName={agentName} subAgentSlug={subAgentSlug} />
    </div>
  );
}
