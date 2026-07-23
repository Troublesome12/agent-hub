from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import Base, engine
from app.routers import agents, auth, chat

settings = get_settings()

# For a take-home/demo, create tables on boot if they don't exist. For a
# real production system, replace with Alembic migrations.
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="AgentHub API",
    description="A config-driven catalog of AI agents (and their sub-agents), each backed by a real LLM.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(agents.router)
app.include_router(auth.router)
app.include_router(chat.router)


@app.get("/health")
def health():
    return {"status": "ok"}
