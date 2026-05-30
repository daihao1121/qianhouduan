from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.api.dependencies.auth import get_current_user
from backend.core.auth import create_token, user_info
from backend.database import get_db
from backend.models import User

router = APIRouter()


class LoginRequest(BaseModel):
    username: str
    password: str


class RegisterRequest(BaseModel):
    username: str
    password: str


@router.post("/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> dict:
    user = db.query(User).filter(User.username == payload.username).first()
    if not user or user.password != payload.password:
        raise HTTPException(status_code=401, detail="Invalid username or password")

    if user.status == "disabled":
        raise HTTPException(status_code=403, detail="User is disabled")

    token = create_token(user.id, user.username)
    return {"token": token, "userInfo": user_info(user)}


@router.post("/register")
def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> dict:
    username = payload.username.strip()
    password = payload.password

    if not username:
        raise HTTPException(status_code=422, detail="username is required")
    if not password:
        raise HTTPException(status_code=422, detail="password is required")

    exists = db.query(User).filter(User.username == username).first()
    if exists:
        raise HTTPException(status_code=409, detail="Username already exists")

    user = User(
        username=username,
        password=password,
        role="user",
        status="active",
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    return {
        "message": "Register success",
        "userInfo": user_info(user),
    }


@router.get("/me")
def me(current_user: User = Depends(get_current_user)) -> dict:
    return {"userInfo": user_info(current_user)}
