"""
Everything that makes an "agent" is a ROW in these tables, never a code
branch. Profession = a main agent (e.g. "Financial Controller"). SubAgent =
one of its 2-5 specialized children (e.g. "Reconciliation Agent"). Adding
agent #101 means inserting rows via app/config_generator.py -- see README.
"""

from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    ForeignKey,
    DateTime,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.database import Base


class Profession(Base):
    __tablename__ = "professions"

    id = Column(Integer, primary_key=True, index=True)
    slug = Column(String(140), unique=True, index=True, nullable=False)
    industry = Column(String(200), nullable=False)
    name = Column(String(200), nullable=False)  # e.g. "Financial Controller"
    system_prompt = Column(Text, nullable=False)  # generated, see config_generator.py

    sub_agents = relationship(
        "SubAgent", back_populates="profession", cascade="all, delete-orphan"
    )
    users = relationship(
        "User", back_populates="profession", cascade="all, delete-orphan"
    )


class SubAgent(Base):
    __tablename__ = "sub_agents"

    id = Column(Integer, primary_key=True, index=True)
    profession_id = Column(Integer, ForeignKey("professions.id"), nullable=False)
    slug = Column(String(160), index=True, nullable=False)
    name = Column(String(200), nullable=False)  # e.g. "Reconciliation Agent"
    task_description = Column(Text, nullable=False)
    system_prompt = Column(Text, nullable=False)  # generated, see config_generator.py

    profession = relationship("Profession", back_populates="sub_agents")

    __table_args__ = (
        UniqueConstraint("profession_id", "slug", name="uq_subagent_per_profession"),
    )


class User(Base):
    """
    A user account is scoped to exactly one Profession (agent). The same
    username can exist under two different professions as two totally
    separate rows/accounts -- that's the isolation mechanism. See
    app/routers/auth.py and tests/test_auth.py for the isolation proof.
    """

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    profession_id = Column(Integer, ForeignKey("professions.id"), nullable=False)
    username = Column(String(100), nullable=False)
    hashed_password = Column(String(200), nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    profession = relationship("Profession", back_populates="users")

    __table_args__ = (
        UniqueConstraint(
            "profession_id", "username", name="uq_username_per_profession"
        ),
    )


class ChatLog(Base):
    """Minimal usage observability (stretch goal) -- which agents get used."""

    __tablename__ = "chat_logs"

    id = Column(Integer, primary_key=True, index=True)
    profession_id = Column(Integer, ForeignKey("professions.id"), nullable=False)
    sub_agent_id = Column(Integer, ForeignKey("sub_agents.id"), nullable=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    prompt_chars = Column(Integer, default=0)
    response_chars = Column(Integer, default=0)
