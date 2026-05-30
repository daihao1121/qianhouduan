from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.api.dependencies.auth import require_admin
from backend.core.auth import role_label
from backend.database import get_db
from backend.models import DetectionRecord, Task, User

router = APIRouter()

PROTECTED_ADMIN_USERNAMES = {"admin"}


class UpdateUserStatusRequest(BaseModel):
    status: Literal["active", "disabled"]


class ResetPasswordRequest(BaseModel):
    new_password: str


@router.get("/users")
def list_users(
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    users = db.query(User).order_by(User.id.asc()).all()
    return {
        "users": [
            {
                "id": user.id,
                "username": user.username,
                "password": user.password,
                "role": role_label(user.role),
                "role_code": user.role,
                "status": user.status,
                "created_at": user.created_at.isoformat() if user.created_at else None,
            }
            for user in users
        ]
    }


@router.patch("/users/{id}/status")
def update_user_status(
    id: int,
    payload: UpdateUserStatusRequest,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    user = db.query(User).filter(User.id == id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.status = payload.status
    db.commit()
    db.refresh(user)

    return {
        "userInfo": {
            "id": user.id,
            "username": user.username,
            "role": role_label(user.role),
            "role_code": user.role,
            "status": user.status,
        }
    }


@router.patch("/users/{id}/reset-password")
def reset_user_password(
    id: int,
    payload: ResetPasswordRequest,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    if not payload.new_password:
        raise HTTPException(status_code=400, detail="new_password is required")

    user = db.query(User).filter(User.id == id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.password = payload.new_password
    db.commit()

    return {
        "message": "Password reset success",
        "userInfo": {
            "id": user.id,
            "username": user.username,
            "role": role_label(user.role),
            "role_code": user.role,
            "status": user.status,
        },
    }


@router.get("/users/{id}/history")
def get_user_detection_history(
    id: int,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    user = db.query(User).filter(User.id == id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    records = (
        db.query(DetectionRecord)
        .filter(DetectionRecord.user_id == id)
        .order_by(DetectionRecord.created_at.desc())
        .all()
    )

    return {
        "user": {
            "id": user.id,
            "username": user.username,
            "role": role_label(user.role),
            "role_code": user.role,
            "status": user.status,
        },
        "records": [
            {
                "id": record.id,
                "input_filename": record.input_filename,
                "image_url": record.input_url or record.highlight_url,
                "input_url": record.input_url or record.highlight_url,
                "mask_url": record.mask_url,
                "highlight_url": record.highlight_url,
                "detected_at": record.created_at.isoformat() if record.created_at else None,
            }
            for record in records
        ],
    }


@router.delete("/users/{id}")
def delete_user(
    id: int,
    current_admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    user = db.query(User).filter(User.id == id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if user.id == current_admin.id:
        raise HTTPException(status_code=400, detail="Cannot delete current login admin")

    if user.role == "admin" and user.username in PROTECTED_ADMIN_USERNAMES:
        raise HTTPException(status_code=400, detail="Default admin cannot be deleted")

    db.query(DetectionRecord).filter(DetectionRecord.user_id == user.id).delete(synchronize_session=False)
    db.query(Task).filter(Task.owner_id == user.id).delete(synchronize_session=False)
    db.delete(user)
    db.commit()

    return {
        "message": "User deleted",
        "deletedUser": {
            "id": user.id,
            "username": user.username,
            "role": role_label(user.role),
            "role_code": user.role,
        },
    }
