from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


# ---- Catalog ----


class SubAgentOut(BaseModel):
    id: int
    slug: str
    name: str
    task_description: str

    model_config = ConfigDict(from_attributes=True)


class ProfessionSummary(BaseModel):
    id: int
    slug: str
    industry: str
    name: str
    sub_agent_count: int

    model_config = ConfigDict(from_attributes=True)


class ProfessionDetail(BaseModel):
    id: int
    slug: str
    industry: str
    name: str
    sub_agents: list[SubAgentOut]

    model_config = ConfigDict(from_attributes=True)


# ---- Auth ----


class SignupRequest(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    profession_slug: str
    username: str


# ---- Chat ----


class ChatMessage(BaseModel):
    role: str  # "user" | "assistant"
    content: str


class ChatRequest(BaseModel):
    messages: list[ChatMessage]
    sub_agent_slug: str | None = None  # None => talk to the main profession agent


class ChatResponse(BaseModel):
    role: str = "assistant"
    content: str
    agent_name: str
    generated_at: datetime
