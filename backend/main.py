import json
from io import BytesIO
from pathlib import Path
from typing import Any, Dict
from uuid import uuid4

import numpy as np
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from PIL import Image, UnidentifiedImageError
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

import integrated_inference
from backend.api.routes.admin import router as admin_router
from backend.api.routes.auth import router as auth_router
from backend.core.auth import parse_token
from backend.database import Base, SessionLocal, engine
from backend.models import DetectionRecord, Task, User

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
RESULTS_DIR = STATIC_DIR / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(
    title="Image Forgery Segmentation API",
    description="FastAPI backend for integrated ProFact + SAFIRE inference.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

app.include_router(auth_router, prefix="/api/auth", tags=["auth"])
app.include_router(admin_router, prefix="/api/admin", tags=["admin"])


@app.on_event("startup")
def on_startup() -> None:
    Base.metadata.create_all(bind=engine)

    # Keep demo schema usable when users table existed before auth fields were added.
    db = SessionLocal()
    try:
        rows = db.execute(
            text(
                "SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS "
                "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'users'"
            )
        )
        existing_columns = {row[0] for row in rows}

        if "password" not in existing_columns:
            db.execute(text("ALTER TABLE users ADD COLUMN password VARCHAR(255) NOT NULL DEFAULT ''"))
        if "role" not in existing_columns:
            db.execute(text("ALTER TABLE users ADD COLUMN role VARCHAR(50) NOT NULL DEFAULT 'user'"))
        if "status" not in existing_columns:
            db.execute(text("ALTER TABLE users ADD COLUMN status VARCHAR(50) NOT NULL DEFAULT 'active'"))
        db.commit()
    except Exception:
        db.rollback()
    finally:
        db.close()

    db = SessionLocal()
    try:
        rows = db.execute(
            text(
                "SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS "
                "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'detection_records'"
            )
        )
        existing_columns = {row[0] for row in rows}
        if "input_url" not in existing_columns:
            db.execute(text("ALTER TABLE detection_records ADD COLUMN input_url VARCHAR(1024) NOT NULL DEFAULT ''"))
            db.commit()
    except Exception:
        db.rollback()
    finally:
        db.close()

    # Remove legacy demo accounts from seeded data.
    db = SessionLocal()
    try:
        demo_names = ["demo_admin", "demo_disabled", "demo_user"]
        demo_users = db.query(User).filter(User.username.in_(demo_names)).all()
        if demo_users:
            demo_ids = [user.id for user in demo_users]
            db.query(Task).filter(Task.owner_id.in_(demo_ids)).delete(synchronize_session=False)
            for user in demo_users:
                db.delete(user)
            db.commit()
    except Exception:
        db.rollback()
    finally:
        db.close()


def _to_pil_image(image_obj: Any) -> Image.Image:
    if isinstance(image_obj, Image.Image):
        return image_obj

    if isinstance(image_obj, (bytes, bytearray)):
        with Image.open(BytesIO(image_obj)) as img:
            return img.convert("RGB")

    if isinstance(image_obj, np.ndarray):
        arr = image_obj
        if arr.dtype != np.uint8:
            arr = np.clip(arr, 0, 255).astype(np.uint8)

        if arr.ndim == 2:
            return Image.fromarray(arr, mode="L")
        if arr.ndim == 3 and arr.shape[2] in (3, 4):
            return Image.fromarray(arr)

    raise ValueError("Unsupported image type returned by model.")


def _parse_explanation(payload: Any) -> Dict[str, Any]:
    if isinstance(payload, dict):
        return payload
    if isinstance(payload, str):
        try:
            decoded = json.loads(payload)
            if isinstance(decoded, dict):
                return decoded
            return {"data": decoded}
        except json.JSONDecodeError:
            return {"raw_text": payload}
    return {"raw_text": str(payload)}


def _resolve_request_user(request: Request) -> User | None:
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        return None

    token = auth_header[7:].strip()
    if not token:
        return None

    try:
        payload = parse_token(token)
    except HTTPException:
        return None

    db = SessionLocal()
    try:
        return (
            db.query(User)
            .filter(
                User.id == payload["uid"],
                User.username == payload["usr"],
                User.status == "active",
            )
            .first()
        )
    finally:
        db.close()


@app.get("/health")
def health_check() -> dict:
    return {"status": "ok"}


@app.get("/debug/db-health")
def db_health_check() -> dict:
    db = SessionLocal()
    try:
        db.execute(text("SELECT 1"))
        return {"status": "connected"}
    except SQLAlchemyError as exc:
        return {"status": "disconnected", "error": str(exc)}
    except Exception as exc:
        return {"status": "disconnected", "error": str(exc)}
    finally:
        db.close()


@app.post("/detect")
async def detect(
    request: Request,
    image: UploadFile = File(...),
    params_json: str | None = Form(default=None),
) -> dict:
    runtime_params: Dict[str, Any] = {}
    if params_json:
        try:
            decoded = json.loads(params_json)
        except json.JSONDecodeError as exc:
            raise HTTPException(status_code=422, detail="params_json 不是合法 JSON。") from exc

        if not isinstance(decoded, dict):
            raise HTTPException(status_code=422, detail="params_json 必须是 JSON 对象。")
        runtime_params = decoded

    if not image.content_type or not image.content_type.startswith("image/"):
        raise HTTPException(status_code=415, detail="仅支持图片格式文件上传。")

    image_bytes = await image.read()
    if not image_bytes:
        raise HTTPException(status_code=400, detail="上传文件为空。")

    try:
        with Image.open(BytesIO(image_bytes)) as img:
            img.verify()
    except (UnidentifiedImageError, OSError) as exc:
        raise HTTPException(status_code=415, detail="上传文件不是有效图片。") from exc

    try:
        mask_img, highlight_img, explanation_text = integrated_inference.predict(
            image_bytes,
            runtime_params=runtime_params,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"模型推理失败: {exc}") from exc

    try:
        mask_pil = _to_pil_image(mask_img)
        highlight_pil = _to_pil_image(highlight_img)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"推理输出处理失败: {exc}") from exc

    result_id = uuid4().hex
    original_suffix = Path(image.filename or "uploaded.png").suffix or ".png"
    input_filename = f"{result_id}_input{original_suffix}"
    mask_filename = f"{result_id}_mask.png"
    highlight_filename = f"{result_id}_highlight.png"

    input_path = RESULTS_DIR / input_filename
    mask_path = RESULTS_DIR / mask_filename
    highlight_path = RESULTS_DIR / highlight_filename

    input_path.write_bytes(image_bytes)
    mask_pil.save(mask_path, format="PNG")
    highlight_pil.save(highlight_path, format="PNG")

    base_url = str(request.base_url).rstrip("/")

    input_url = f"{base_url}/static/results/{input_filename}"
    mask_url = f"{base_url}/static/results/{mask_filename}"
    highlight_url = f"{base_url}/static/results/{highlight_filename}"

    current_user = _resolve_request_user(request)
    if current_user:
        db = SessionLocal()
        try:
            record = DetectionRecord(
                user_id=current_user.id,
                input_filename=image.filename or "uploaded_image",
                input_url=input_url,
                mask_url=mask_url,
                highlight_url=highlight_url,
            )
            db.add(record)
            db.commit()
        except Exception:
            db.rollback()
        finally:
            db.close()

    return {
        "mask_url": mask_url,
        "highlight_url": highlight_url,
        "explanation": _parse_explanation(explanation_text),
        "applied_params": runtime_params,
    }
