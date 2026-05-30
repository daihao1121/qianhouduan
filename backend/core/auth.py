import base64
import hashlib
import hmac
import json
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import HTTPException

ENV_PATH = Path(__file__).resolve().parents[1] / ".env"
load_dotenv(ENV_PATH)

APP_SECRET = os.getenv("APP_SECRET")
if not APP_SECRET:
    raise RuntimeError("APP_SECRET is not set in backend/.env")


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("utf-8").rstrip("=")


def _b64url_decode(data: str) -> bytes:
    padding = "=" * ((4 - len(data) % 4) % 4)
    return base64.urlsafe_b64decode((data + padding).encode("utf-8"))


def create_token(user_id: int, username: str) -> str:
    payload = {"uid": user_id, "usr": username}
    payload_bytes = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    sig = hmac.new(APP_SECRET.encode("utf-8"), payload_bytes, hashlib.sha256).digest()
    return f"{_b64url_encode(payload_bytes)}.{_b64url_encode(sig)}"


def parse_token(token: str) -> dict:
    try:
        payload_part, sig_part = token.split(".", 1)
        payload_bytes = _b64url_decode(payload_part)
        sig_bytes = _b64url_decode(sig_part)

        expected_sig = hmac.new(APP_SECRET.encode("utf-8"), payload_bytes, hashlib.sha256).digest()
        if not hmac.compare_digest(sig_bytes, expected_sig):
            raise ValueError("invalid signature")

        payload = json.loads(payload_bytes.decode("utf-8"))
        if not isinstance(payload, dict) or "uid" not in payload or "usr" not in payload:
            raise ValueError("invalid payload")
        return payload
    except Exception as exc:
        raise HTTPException(status_code=401, detail="Invalid token") from exc


def role_label(role: str) -> str:
    if role == "admin":
        return "管理员"
    if role == "user":
        return "用户"
    return role


def user_info(user) -> dict:
    return {
        "id": user.id,
        "username": user.username,
        "role": role_label(user.role),
        "role_code": user.role,
        "status": user.status,
    }
