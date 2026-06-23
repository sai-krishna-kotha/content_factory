from fastapi import APIRouter
from pydantic import BaseModel
from typing import List
from app.services.video_service import video_service

router = APIRouter()

# Schema for what a single scene's media looks like
class SceneMedia(BaseModel):
    image_path: str
    audio_path: str

# Schema for the full list of scenes
class VideoRequest(BaseModel):
    scenes: List[SceneMedia]

@router.post("/assemble")
async def assemble_video(request: VideoRequest):
    """
    Takes a list of images and corresponding audio files,
    stitches them together, and outputs a final MP4 video.
    """
    # Convert the Pydantic request list into a standard Python list of dictionaries
    scenes_data = [scene.model_dump() for scene in request.scenes]

    # Generate the video
    video_path = await video_service.generate_video(scenes_data)

    return {
        "status": "success",
        "message": "Video rendered successfully!",
        "video_path": video_path
    }