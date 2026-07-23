import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

os.environ.setdefault("JWT_SECRET", "test-secret")
os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")

from app.database import Base, get_db  # noqa: E402
from app.models import Profession, SubAgent  # noqa: E402
import app.main as main_module  # noqa: E402

TEST_DB_URL = "sqlite:///./test_agenthub.db"


@pytest.fixture()
def db_session():
    engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = TestingSessionLocal()

    # Seed two distinct professions so isolation tests have something to
    # cross-check against, plus sub-agents for config-resolution tests.
    doctor = Profession(slug="healthcare-doctor", industry="Healthcare", name="Doctor",
                         system_prompt="You are a Doctor. Give medical guidance in character.")
    lawyer = Profession(slug="legal-lawyer", industry="Legal", name="Lawyer",
                         system_prompt="You are a Lawyer. Give legal guidance in character.")
    session.add_all([doctor, lawyer])
    session.flush()

    session.add_all([
        SubAgent(profession_id=doctor.id, slug="triage-agent-1", name="Triage Agent",
                  task_description="Assess urgency of symptoms",
                  system_prompt="You are the Triage Agent for a Doctor. Focus only on assessing urgency."),
        SubAgent(profession_id=lawyer.id, slug="contract-review-agent-1", name="Contract Review Agent",
                  task_description="Review contract clauses",
                  system_prompt="You are the Contract Review Agent for a Lawyer. Focus only on reviewing contracts."),
    ])
    session.commit()

    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client(db_session):
    def _override_get_db():
        try:
            yield db_session
        finally:
            pass

    main_module.app.dependency_overrides[get_db] = _override_get_db
    with TestClient(main_module.app) as c:
        yield c
    main_module.app.dependency_overrides.clear()
