# AgentHub

A config-driven "Play Store for AI agents." ~100 profession-based agents (each with
2–4 specialized sub-agents) generated from `agents_sample.csv`, with per-agent
authentication and real LLM-backed chat.

## Live deployment checklist

This repo is deploy-ready but **you must supply your own**:
- LLM API key (`GEMINI_API_KEY`)
- Hosting for backend (Render/Railway/Fly.io) and frontend (Vercel)

See **Deployment** below for exact steps. Fill in the two links below once deployed:

- **Live URL:** https://agent-hub-wheat-ten.vercel.app/
- **API Doc:** https://agent-hub-xnno.onrender.com/docs
- **Repo:** https://github.com/Troublesome12/agent-hub
- **Test account:** create one via the signup form on any agent page, or `POST /agents/{slug}/signup`

## What this is

- **Backend:** FastAPI + SQLAlchemy + SQLite (Postgres-ready via `DATABASE_URL`)
- **Frontend:** Next.js 14 (App Router) + Tailwind
- **LLM:** Google Gemini API with automatic model fallback (`GEMINI_MODEL=auto` in `backend/app/llm.py`)
- **Auth:** JWT, bcrypt-hashed passwords, per-agent scoping

## Architecture: agents are data, not code

The entire catalog lives in two tables:

- `professions` — one row per main agent (e.g. "Financial Controller"), holding a
  generated `system_prompt`
- `sub_agents` — one row per specialized child (e.g. "Reconciliation Agent"), each
  with its own generated `system_prompt`

**Adding agent #101, #500, or #10,000 is one CSV row + a re-run of the seed script —
zero new code.** Proof points in the repo:

- `backend/app/config_generator.py` — reads any CSV row and produces a usable
  system prompt via templating, for both the main agent and each of its sub-agents.
  No agent gets a hand-written prompt or a bespoke code path.
- `backend/app/routers/chat.py::resolve_system_prompt` — the *single* function every
  one of the ~100 agents and ~400 sub-agents flows through. Same function, different
  DB row.
- `backend/app/llm.py::generate_reply` — the *single* call site to the LLM API for
  every agent/sub-agent. Swapping providers means editing this one file.
- `frontend/components/ChatWindow.tsx` — the *single* chat UI component, reused for
  every agent and every sub-agent via props (`slug`, `agentName`, `subAgentSlug`).

If you diff any two agents' behavior, the only difference is the `system_prompt`
string pulled from the database — never a different code branch.

## Auth design: shared auth, agent-scoped tokens (not fully separate systems)

**Decision:** one `users` table with a `(profession_id, username)` uniqueness
constraint, and one JWT scheme whose payload carries a `profession_id` claim.

**Why not fully separate auth systems per agent?** That would mean duplicating
signup/login/hashing logic ~100 times — exactly the "100 copies of the same code"
anti-pattern this assignment is designed to catch. A single auth code path with a
scoping claim gives the same isolation guarantee with one implementation to secure,
test, and audit.

**How isolation is actually enforced (not just asserted):**
1. `POST /agents/{slug}/login` looks up the user filtered by `profession_id` — a
   username that exists under a different agent is invisible to this query, full stop.
2. Every JWT embeds the `profession_id`/`profession_slug` it was minted for.
3. `app/deps.py::require_agent_scope` checks the token's claim against the requested
   agent's slug on **every** protected request (including `/chat`) and returns `403`
   on mismatch — even for a validly signed, unexpired token.

This is directly tested in `backend/tests/test_auth.py`:
`test_same_username_isolated_across_agents` and
`test_token_from_one_agent_rejected_on_another_agents_chat` create an account under
one agent and prove it's rejected — both at login and with a live token — against a
different agent.

## Repo layout

```
agenthub/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app, CORS, router wiring
│   │   ├── config.py            # env-driven settings
│   │   ├── database.py          # SQLAlchemy engine/session
│   │   ├── models.py            # Profession, SubAgent, User, ChatLog
│   │   ├── schemas.py           # Pydantic request/response models
│   │   ├── security.py          # password hashing, JWT encode/decode
│   │   ├── deps.py              # auth deps + per-agent scope enforcement
│   │   ├── llm.py               # single LLM call site
│   │   ├── config_generator.py  # CSV -> agent config pipeline
│   │   └── routers/
│   │       ├── auth.py          # signup/login (scoped per agent)
│   │       ├── agents.py        # catalog + agent detail
│   │       └── chat.py          # config resolution + chat + rate limiting
│   ├── data/agents_sample.csv
│   ├── tests/
│   │   ├── test_auth.py         # signup/login + isolation proofs
│   │   └── test_chat_config.py  # config-resolution logic + CSV pipeline
│   ├── requirements.txt
│   ├── .env.example
│   ├── Dockerfile
│   └── render.yaml
├── frontend/
│   ├── app/
│   │   ├── page.tsx                     # catalog (all ~100 agents, searchable)
│   │   ├── agents/[slug]/page.tsx       # agent detail + scoped login/signup
│   │   └── agents/[slug]/chat/page.tsx  # chat (main agent + sub-agent tabs)
│   ├── components/ChatWindow.tsx        # one component, every agent/sub-agent
│   ├── lib/api.ts                       # typed fetch client, per-agent token storage
│   └── package.json
└── .github/workflows/tests.yml          # CI: pytest on every push
```

## Local setup

### Backend

```bash
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then edit GEMINI_API_KEY and JWT_SECRET
python -m app.config_generator   # seeds ~100 agents + ~400 sub-agents from the CSV
uvicorn app.main:app --reload
```

API docs at `http://localhost:8000/docs`.

### Frontend

```bash
cd frontend
npm install
cp .env.local.example .env.local   # points at your backend URL
npm run dev
```

App at `http://localhost:3000`.

### Tests

```bash
cd backend
pytest -v
```

Covers: signup/login happy paths, password hashing (no plaintext), duplicate-signup
rejection, the per-agent isolation guarantee (both at login and at chat time), and
the config-resolution logic (main agent vs. sub-agent, and that two sub-agents under
different professions resolve to genuinely different prompts) plus an end-to-end run
of the real CSV through the seed pipeline.

## Deployment

**Backend (Render, free tier):**
1. Push this repo to GitHub.
2. New Web Service on Render → point at `backend/` → it picks up `render.yaml`.
3. Set `GEMINI_API_KEY` and `DATABASE_URL` (a free Render/Neon Postgres works;
   omit to fall back to SQLite, fine for a demo but not for multiple instances).
4. Set `CORS_ORIGINS` to your deployed frontend URL.

**Frontend (Vercel, free tier):**
1. Import the repo, set root directory to `frontend/`.
2. Env var `NEXT_PUBLIC_API_BASE_URL` = your Render backend URL.
3. Deploy.

**Docker (alternative, any host):**
```bash
cd backend
docker build -t agenthub-api .
docker run -p 8000:8000 --env-file .env agenthub-api
```

## What I'd do differently with more time

- Move rate limiting from in-process memory to Redis so it survives restarts and
  works across multiple backend instances.
- Add Alembic migrations instead of `create_all` for real schema evolution.
- Persist chat history server-side (currently the client holds conversation state
  and resends it each turn) so conversations survive a page refresh.
- Build the admin path explicitly called out as a stretch goal: a small authenticated
  UI over `config_generator.py` so non-engineers can add/edit agents without touching
  the CSV or redeploying.
- Streaming responses (SSE) instead of a single blocking LLM call per turn, for a
  more natural chat feel.
- Expand automated tests to the frontend (currently only the backend has a test
  suite) and add integration tests that hit a running server rather than only the
  in-process TestClient.

## Known limitations

- SQLite is the default DB for simplicity; under concurrent write load you'll want
  Postgres (already supported — just set `DATABASE_URL`).
- The in-memory rate limiter resets on process restart and doesn't share state
  across multiple backend instances.
- Conversation history is client-held and resent each request rather than persisted
  server-side.
- Only the backend has automated tests, per the assignment's minimum bar; frontend
  testing was left as a next step.

## AI-assisted development disclosure

This project was built with the help of **Claude** (Anthropic), used for scaffolding
the FastAPI backend, the Next.js frontend, the CSV-to-config pipeline, the test
suite, and this README. All code was reviewed, run, and tested (`pytest`, `npm run
build`) before being included here.
