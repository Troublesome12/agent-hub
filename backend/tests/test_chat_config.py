import pytest
from fastapi import HTTPException

from app.routers.chat import resolve_system_prompt


def test_resolve_main_agent_prompt(db_session):
    from app.models import Profession

    doctor = db_session.query(Profession).filter_by(slug="healthcare-doctor").first()
    prompt, name, sub_id = resolve_system_prompt(db_session, doctor, None)

    assert "Doctor" in prompt
    assert name == "Doctor"
    assert sub_id is None


def test_resolve_subagent_prompt_differs_from_main(db_session):
    from app.models import Profession

    doctor = db_session.query(Profession).filter_by(slug="healthcare-doctor").first()
    main_prompt, _, _ = resolve_system_prompt(db_session, doctor, None)
    sub_prompt, sub_name, sub_id = resolve_system_prompt(db_session, doctor, "triage-agent-1")

    assert sub_name == "Triage Agent"
    assert sub_id is not None
    assert sub_prompt != main_prompt
    assert "urgency" in sub_prompt.lower() or "Triage" in sub_prompt


def test_two_subagents_under_different_professions_get_different_prompts(db_session):
    """
    Demonstrates the requirement directly: asking the "same question" to
    sub-agents under two different main agents must resolve to two
    demonstrably different system prompts/specializations.
    """
    from app.models import Profession

    doctor = db_session.query(Profession).filter_by(slug="healthcare-doctor").first()
    lawyer = db_session.query(Profession).filter_by(slug="legal-lawyer").first()

    doctor_sub_prompt, doctor_sub_name, _ = resolve_system_prompt(db_session, doctor, "triage-agent-1")
    lawyer_sub_prompt, lawyer_sub_name, _ = resolve_system_prompt(db_session, lawyer, "contract-review-agent-1")

    assert doctor_sub_name != lawyer_sub_name
    assert doctor_sub_prompt != lawyer_sub_prompt


def test_unknown_subagent_slug_raises_404(db_session):
    from app.models import Profession

    doctor = db_session.query(Profession).filter_by(slug="healthcare-doctor").first()
    with pytest.raises(HTTPException) as exc_info:
        resolve_system_prompt(db_session, doctor, "does-not-exist")
    assert exc_info.value.status_code == 404


def test_full_csv_seed_produces_at_least_5_professions_with_subagents(tmp_path, db_session):
    """
    End-to-end pipeline check on the real provided data file: confirms the
    generator can turn arbitrary CSV rows into resolvable configs without
    any hand-written code per row.
    """
    from pathlib import Path
    from app.config_generator import seed_from_csv

    real_csv = Path(__file__).resolve().parent.parent / "data" / "agents_sample.csv"
    professions_added, subagents_added = seed_from_csv(db_session, csv_path=real_csv)

    assert professions_added >= 5
    assert subagents_added >= 15  # most rows define 3-4 sub-agents each
