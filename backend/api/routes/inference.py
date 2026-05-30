from fastapi import APIRouter, File, HTTPException, UploadFile

from backend.core.inference_service import run_integrated_inference

router = APIRouter()


@router.post("/inference")
async def inference_endpoint(image: UploadFile = File(...)) -> dict:
    if not image.content_type or not image.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Only image files are supported.")

    result = await run_integrated_inference(image)
    return result
