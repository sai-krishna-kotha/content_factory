from fastapi import APIRouter
from pydantic import BaseModel
from app.services.image_service import image_service

router = APIRouter()

class ImageRequest(BaseModel):
    prompt: str
    scene_number: int

@router.post("/generate")
async def generate_scene_image(request: ImageRequest):
    """
    Generate an image using ComfyUI and Flux FP8 based on a visual prompt.
    Returns the local file path to the generated image.
    """
    # Calls ComfyUI via WebSocket and waits for the image to finish saving
    image_path = await image_service.generate_image(request.prompt, request.scene_number)
    
    return {
        "status": "success", 
        "scene_number": request.scene_number,
        "image_path": image_path
    }