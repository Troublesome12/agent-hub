from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Profession, User
from app.schemas import SignupRequest, LoginRequest, TokenResponse
from app.security import hash_password, verify_password, create_access_token

router = APIRouter(prefix="/agents/{profession_slug}", tags=["auth"])


def _get_profession_or_404(db: Session, profession_slug: str) -> Profession:
    profession = db.query(Profession).filter(Profession.slug == profession_slug).first()
    if not profession:
        raise HTTPException(status_code=404, detail="Agent not found")
    return profession


@router.post("/signup", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def signup(profession_slug: str, payload: SignupRequest, db: Session = Depends(get_db)):
    profession = _get_profession_or_404(db, profession_slug)

    user = User(
        profession_id=profession.id,
        username=payload.username,
        hashed_password=hash_password(payload.password),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="That username is already taken for this agent",
        )
    db.refresh(user)

    token = create_access_token(
        user_id=user.id, profession_id=profession.id, profession_slug=profession.slug, username=user.username
    )
    return TokenResponse(access_token=token, profession_slug=profession.slug, username=user.username)


@router.post("/login", response_model=TokenResponse)
def login(profession_slug: str, payload: LoginRequest, db: Session = Depends(get_db)):
    profession = _get_profession_or_404(db, profession_slug)

    # THE isolation proof: the lookup is filtered by profession_id, so a
    # username that exists under a different agent simply isn't found here.
    user = (
        db.query(User)
        .filter(User.profession_id == profession.id, User.username == payload.username)
        .first()
    )
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials for this agent")

    token = create_access_token(
        user_id=user.id, profession_id=profession.id, profession_slug=profession.slug, username=user.username
    )
    return TokenResponse(access_token=token, profession_slug=profession.slug, username=user.username)
