from fastapi import APIRouter
from pydantic import BaseModel
from app.services.audio_service import audio_service

router = APIRouter()

class AudioRequest(BaseModel):
    text: str
    scene_number: int
    voice: str = "af_bella" # Defaulting to an American Female voice

@router.post("/generate")
async def generate_scene_audio(request: AudioRequest):
    """
    Generate professional TTS voiceover for a given script text using Kokoro-82M.
    Returns the local file path to the generated .wav file.
    """
    audio_path = await audio_service.generate_audio(
        text=request.text, 
        scene_number=request.scene_number,
        voice=request.voice
    )
    
    return {
        "status": "success", 
        "scene_number": request.scene_number,
        "voice": request.voice,
        "audio_path": audio_path
    }