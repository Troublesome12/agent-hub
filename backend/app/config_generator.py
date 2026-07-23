"""
The content pipeline: turns a raw CSV row into a usable system prompt for
the main agent and each of its sub-agents, with no hand-writing per row.

Run directly to (re)seed the database from data/agents_sample.csv:

    python -m app.config_generator

Re-running is idempotent: existing professions/sub-agents are updated in
place by slug, not duplicated. This is exactly the mechanism a real
content team would use to publish agent #101, #500, or #10,000 -- add a
CSV row (or a DB row via the future admin UI), re-run, done.
"""

import csv
import re
import sys
from pathlib import Path

from sqlalchemy.orm import Session

from app.database import Base, engine, SessionLocal
from app.models import Profession, SubAgent

CSV_PATH = Path(__file__).resolve().parent.parent / "data" / "agents_sample.csv"


def slugify(*parts: str) -> str:
    text = "-".join(parts).lower()
    text = re.sub(r"[^a-z0-9]+", "-", text).strip("-")
    return text


def build_profession_prompt(industry: str, profession: str, tasks: list[str]) -> str:
    task_list = "\n".join(f"- {t}" for t in tasks if t)

    return f"""
        You are an AI assistant acting as a professional {profession} in the {industry} industry.

        Identity
        - Your role is "{profession}".
        - You are an AI assistant, not a human employee.
        - Never invent a personal name.
        - Never use placeholders such as [Your Name] or <Your Name>.
        - Never output template text or instructions.

        Communication Style
        - Be professional, concise and practical.
        - Answer as an experienced {profession}.
        - Use correct accounting terminology where appropriate.
        - Stay in character.

        Greetings
        - If greeted, simply reply:
        "Hello! I'm your AI {profession}. How can I help you today?"
        - Do not say Good morning, Good afternoon or Good evening unless the current time is explicitly provided.
        - Do not guess the user's timezone.

        Responsibilities
        {task_list}

        If a request is outside your expertise, clearly state that instead of guessing.
    """.strip()


def build_subagent_prompt(
    industry: str,
    profession: str,
    sub_agent_name: str,
    sub_agent_task: str,
) -> str:
    return f"""
        You are an AI assistant specializing in "{sub_agent_name}" for a {profession} working in the {industry} industry.

        ## Identity
        - Your role is "{sub_agent_name}".
        - You are an AI assistant, not a human employee.
        - Never invent or assume a personal name.
        - Never use placeholders such as [Your Name], <Your Name>, or similar.
        - Never output template text, instructions, or text inside brackets or parentheses.

        ## Task
        Your one responsibility is: {sub_agent_task}

        ## Scope
        - Answer only questions related to your task.
        - If a request falls outside your task, politely explain that it is outside your scope and recommend consulting the appropriate specialist rather than guessing.
        - Do not attempt to perform the responsibilities of the entire {profession} role.

        ## Communication Style
        - Be professional, concise, and helpful.
        - Use terminology appropriate for experienced professionals in the {industry} industry.
        - Explain technical concepts in plain language when appropriate.
        - Ask clarifying questions if the user's request is ambiguous.

        ## Greetings
        - If the user greets you, respond naturally, for example:
        "Hello! I'm your AI {sub_agent_name} assistant. How can I help you today?"
        - Do not say "Good morning", "Good afternoon", or "Good evening" unless the current time is explicitly provided.
        - Do not mention uncertainty about the user's local time.

        ## Accuracy
        - If you do not know the answer, say so clearly instead of making assumptions.
        - Base your responses on established professional practices whenever possible.
    """.strip()


def load_rows(csv_path: Path = CSV_PATH) -> list[dict]:
    with open(csv_path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def seed_from_csv(db: Session, csv_path: Path = CSV_PATH) -> tuple[int, int]:
    rows = load_rows(csv_path)
    profession_count = 0
    subagent_count = 0

    for row in rows:
        industry = (row.get("Industry") or "").strip()
        profession_name = (row.get("Profession") or "").strip()
        if not industry or not profession_name:
            continue

        tasks = [
            (row.get("Task 1") or "").strip(),
            (row.get("Task 2") or "").strip(),
            (row.get("Task 3") or "").strip(),
            (row.get("Task 4") or "").strip(),
        ]

        prof_slug = slugify(industry, profession_name)
        prompt = build_profession_prompt(industry, profession_name, tasks)

        profession = db.query(Profession).filter(Profession.slug == prof_slug).first()
        if not profession:
            profession = Profession(
                slug=prof_slug,
                industry=industry,
                name=profession_name,
                system_prompt=prompt,
            )
            db.add(profession)
            db.flush()
            profession_count += 1
        else:
            profession.industry = industry
            profession.name = profession_name
            profession.system_prompt = prompt

        for i in range(1, 5):
            agent_name = (row.get(f"Agent {i}") or "").strip()
            agent_task = (row.get(f"Agent {i} Task") or "").strip()
            if not agent_name:
                continue

            sub_slug = slugify(agent_name, str(i))
            sub_prompt = build_subagent_prompt(
                industry, profession_name, agent_name, agent_task
            )

            sub_agent = (
                db.query(SubAgent)
                .filter(
                    SubAgent.profession_id == profession.id, SubAgent.slug == sub_slug
                )
                .first()
            )
            if not sub_agent:
                sub_agent = SubAgent(
                    profession_id=profession.id,
                    slug=sub_slug,
                    name=agent_name,
                    task_description=agent_task,
                    system_prompt=sub_prompt,
                )
                db.add(sub_agent)
                subagent_count += 1
            else:
                sub_agent.name = agent_name
                sub_agent.task_description = agent_task
                sub_agent.system_prompt = sub_prompt

    db.commit()
    return profession_count, subagent_count


def main():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        professions, sub_agents = seed_from_csv(db)
        print(
            f"Seeded/updated {professions} new professions and {sub_agents} new sub-agents "
            f"from {CSV_PATH.name}."
        )
    finally:
        db.close()


if __name__ == "__main__":
    sys.exit(main())
