const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

export type ProfessionSummary = {
  id: number;
  slug: string;
  industry: string;
  name: string;
  sub_agent_count: number;
};

export type SubAgent = {
  id: number;
  slug: string;
  name: string;
  task_description: string;
};

export type ProfessionDetail = {
  id: number;
  slug: string;
  industry: string;
  name: string;
  sub_agents: SubAgent[];
};

export type ChatMessage = { role: "user" | "assistant"; content: string };

// Tokens are stored per-agent-slug, never globally -- this mirrors the
// backend's scoping model: a login for one agent should never appear to
// apply to another agent in the UI either.
const tokenKey = (slug: string) => `agenthub:token:${slug}`;

export function saveToken(slug: string, token: string) {
  if (typeof window !== "undefined") localStorage.setItem(tokenKey(slug), token);
}

export function getToken(slug: string): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem(tokenKey(slug));
}

export function clearToken(slug: string) {
  if (typeof window !== "undefined") localStorage.removeItem(tokenKey(slug));
}

async function apiFetch(path: string, options: RequestInit = {}) {
  const res = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
  });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail || detail;
    } catch {
      /* ignore parse errors */
    }
    throw new Error(detail);
  }
  return res.json();
}

export function listAgents(): Promise<ProfessionSummary[]> {
  return apiFetch("/agents");
}

export function getAgent(slug: string): Promise<ProfessionDetail> {
  return apiFetch(`/agents/${slug}`);
}

export function signup(slug: string, username: string, password: string) {
  return apiFetch(`/agents/${slug}/signup`, {
    method: "POST",
    body: JSON.stringify({ username, password }),
  });
}

export function login(slug: string, username: string, password: string) {
  return apiFetch(`/agents/${slug}/login`, {
    method: "POST",
    body: JSON.stringify({ username, password }),
  });
}

export function sendChat(
  slug: string,
  token: string,
  messages: ChatMessage[],
  subAgentSlug?: string
) {
  return apiFetch(`/agents/${slug}/chat`, {
    method: "POST",
    headers: { Authorization: `Bearer ${token}` },
    body: JSON.stringify({ messages, sub_agent_slug: subAgentSlug ?? null }),
  });
}
