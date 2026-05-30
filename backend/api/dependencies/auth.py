from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from backend.core.auth import parse_token
from backend.database import get_db
from backend.models import User

bearer_scheme = HTTPBearer(auto_error=True)


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    payload = parse_token(credentials.credentials)

    user = (
        db.query(User)
        .filter(
            User.id == payload["uid"],
            User.username == payload["usr"],
        )
        .first()
    )

    if not user:
        raise HTTPException(status_code=401, detail="User not found")

    if user.status == "disabled":
        raise HTTPException(status_code=403, detail="User is disabled")

    return user


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin role required")
    return current_user
