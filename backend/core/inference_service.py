from pathlib import Path
from typing import Dict

from fastapi import UploadFile


async def run_integrated_inference(image: UploadFile) -> Dict:
    """
    Placeholder service layer.

    Next step:
    1) Save UploadFile to backend/uploads.
    2) Lazy-load SAFIRE and ProFact models once and cache them.
    3) Call process_image from integrated_inference.py.
    4) Save output maps to backend/outputs and return metadata.
    """
    uploads_dir = Path(__file__).resolve().parents[1] / "uploads"
    uploads_dir.mkdir(parents=True, exist_ok=True)

    image_path = uploads_dir / image.filename
    file_bytes = await image.read()
    image_path.write_bytes(file_bytes)

    return {
        "message": "Service scaffold created. Implement model loading and real inference in core/inference_service.py.",
        "saved_input": str(image_path),
    }
