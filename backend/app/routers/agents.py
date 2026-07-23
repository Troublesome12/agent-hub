from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import Profession
from app.schemas import ProfessionSummary, ProfessionDetail

router = APIRouter(prefix="/agents", tags=["catalog"])


@router.get("", response_model=list[ProfessionSummary])
def list_agents(industry: str | None = None, q: str | None = None, db: Session = Depends(get_db)):
    """Browsable catalog covering all ~100 agents. Supports optional filters."""
    query = db.query(Profession)
    if industry:
        query = query.filter(Profession.industry.ilike(f"%{industry}%"))
    if q:
        query = query.filter(Profession.name.ilike(f"%{q}%"))

    professions = query.order_by(Profession.industry, Profession.name).all()
    return [
        ProfessionSummary(
            id=p.id, slug=p.slug, industry=p.industry, name=p.name, sub_agent_count=len(p.sub_agents)
        )
        for p in professions
    ]


@router.get("/{profession_slug}", response_model=ProfessionDetail)
def get_agent(profession_slug: str, db: Session = Depends(get_db)):
    profession = (
        db.query(Profession)
        .options(joinedload(Profession.sub_agents))
        .filter(Profession.slug == profession_slug)
        .first()
    )
    if not profession:
        raise HTTPException(status_code=404, detail="Agent not found")
    return profession
