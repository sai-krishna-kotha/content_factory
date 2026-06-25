from fastapi import APIRouter
from pydantic import BaseModel
from app.services.animation_service import animation_service

router = APIRouter()

class AnimationRequest(BaseModel):
    image_path: str
    prompt: str

@router.post("/animate")
async def animate_image(request: AnimationRequest):
    """
    Independent Image-to-Video API.
    Takes a local image path and an animation prompt,
    and returns a rendered .mp4 animation via ComfyUI & AnimateDiff.
    """
    # CRITICAL FIX: Changed from animate_image to generate_animation
    video_path = await animation_service.generate_animation(
        image_path=request.image_path,
        prompt=request.prompt
    )
    
    return {
        "status": "success", 
        "message": "Animation rendered successfully!",
        "video_path": video_path
    }