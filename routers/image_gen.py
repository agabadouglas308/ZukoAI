from fastapi import APIRouter, HTTPException, status
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
import os
import glob

import image_generator

router = APIRouter()


class ImageGenerateRequest(BaseModel):
    prompt: str = Field(..., min_length=1, max_length=1000)
    style: str = Field(default="realistic", max_length=50)
    height: int = Field(default=512, ge=256, le=2048)
    width: int = Field(default=512, ge=256, le=2048)


def get_generated_files() -> list[str]:
    if not os.path.exists("generated"):
        return []
    return sorted(glob.glob("generated/*.png"))


@router.post("/generate", status_code=status.HTTP_200_OK)
def generate_image_endpoint(req: ImageGenerateRequest):
    try:
        success, result = image_generator.generate_image(
            prompt=req.prompt,
            style=req.style,
            height=req.height,
            width=req.width
        )
        if success:
            return {"success": True, "image_path": result}
        raise HTTPException(status_code=500, detail=result)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Image generation failed: {str(e)}")


@router.get("/list", response_model=list[str])
def list_images_endpoint():
    return get_generated_files()


@router.get("/download/{filename}")
def download_image_endpoint(filename: str):
    safe_name = os.path.basename(filename)
    file_path = os.path.join("generated", safe_name)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Image not found")
    return FileResponse(file_path, media_type="image/png")