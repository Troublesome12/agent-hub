import time
from collections import defaultdict, deque
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_identity, require_agent_scope, ScopedIdentity
from app.llm import generate_reply
from app.models import ChatLog, SubAgent
from app.schemas import ChatRequest, ChatResponse

router = APIRouter(prefix="/agents/{profession_slug}", tags=["chat"])

# --- Minimal in-memory rate limiter (stretch goal) ---------------------
# Per user_id, max N requests per rolling window. Fine for a single
# process/free-tier deployment; swap for Redis if you scale horizontally.
_RATE_LIMIT = 10
_RATE_WINDOW_SECONDS = 60
_request_log: dict[int, deque] = defaultdict(deque)


def _check_rate_limit(user_id: int):
    now = time.time()
    q = _request_log[user_id]
    while q and now - q[0] > _RATE_WINDOW_SECONDS:
        q.popleft()
    if len(q) >= _RATE_LIMIT:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded, slow down",
        )
    q.append(now)


def resolve_system_prompt(
    db: Session, profession, sub_agent_slug: str | None
) -> tuple[str, str, int | None]:
    """
    THE config-resolution logic under test: same function, same code path,
    for every one of the ~100 professions and every one of their sub-agents
    -- only the DB row differs. This is what proves agent #101 is a config
    change, not a code change.
    """
    if sub_agent_slug is None:
        return profession.system_prompt, profession.name, None

    sub_agent = (
        db.query(SubAgent)
        .filter(
            SubAgent.profession_id == profession.id, SubAgent.slug == sub_agent_slug
        )
        .first()
    )
    if not sub_agent:
        raise HTTPException(
            status_code=404, detail="Sub-agent not found for this profession"
        )

    return sub_agent.system_prompt, sub_agent.name, sub_agent.id


@router.post("/chat", response_model=ChatResponse)
def chat(
    profession_slug: str,
    payload: ChatRequest,
    db: Session = Depends(get_db),
    identity: ScopedIdentity = Depends(get_current_identity),
):
    profession = require_agent_scope(profession_slug, db, identity)
    _check_rate_limit(identity.user_id)

    system_prompt, agent_name, sub_agent_id = resolve_system_prompt(
        db, profession, payload.sub_agent_slug
    )

    messages = [{"role": m.role, "content": m.content} for m in payload.messages]
    if not messages or messages[-1]["role"] != "user":
        raise HTTPException(
            status_code=400, detail="Last message must be from the user"
        )

    try:
        reply_text = generate_reply(system_prompt, messages)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=502, detail=f"LLM provider error: {exc}"
        ) from exc

    log = ChatLog(
        profession_id=profession.id,
        sub_agent_id=sub_agent_id,
        user_id=identity.user_id,
        prompt_chars=len(messages[-1]["content"]),
        response_chars=len(reply_text),
    )
    db.add(log)
    db.commit()

    return ChatResponse(
        content=reply_text,
        agent_name=agent_name,
        generated_at=datetime.now(timezone.utc),
    )
