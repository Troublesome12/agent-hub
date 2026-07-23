from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Profession, User
from app.security import decode_access_token

bearer_scheme = HTTPBearer()


class ScopedIdentity:
    def __init__(self, user_id: int, profession_id: int, profession_slug: str, username: str):
        self.user_id = user_id
        self.profession_id = profession_id
        self.profession_slug = profession_slug
        self.username = username


def get_current_identity(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
) -> ScopedIdentity:
    try:
        payload = decode_access_token(credentials.credentials)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")

    return ScopedIdentity(
        user_id=int(payload["sub"]),
        profession_id=payload["profession_id"],
        profession_slug=payload["profession_slug"],
        username=payload["username"],
    )


def require_agent_scope(profession_slug: str, db: Session, identity: ScopedIdentity) -> Profession:
    """
    THE isolation check: a token minted while logged into agent A is
    rejected here if it's presented against agent B's endpoints, even
    though it's a perfectly valid, unexpired JWT.
    """
    profession = db.query(Profession).filter(Profession.slug == profession_slug).first()
    if not profession:
        raise HTTPException(status_code=404, detail="Agent not found")

    if identity.profession_slug != profession_slug or identity.profession_id != profession.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account is not authorized for this agent",
        )
    return profession


def get_user_or_403(db: Session, identity: ScopedIdentity) -> User:
    user = db.query(User).filter(User.id == identity.user_id).first()
    if not user:
        raise HTTPException(status_code=401, detail="User no longer exists")
    return user
