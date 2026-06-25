from fastapi import APIRouter
from pydantic import BaseModel
from app.services.audio_service import audio_service

router = APIRouter()

class FullAudioRequest(BaseModel):
    transcript: str
    voice: str = "af_bella" # Defaulting to American Female voice

@router.post("/generate-full")
async def generate_master_audio(request: FullAudioRequest):
    """
    Generate a complete, continuous TTS voiceover for an entire video transcript.
    Provide a long string of text, and it returns a single master .wav file.
    """
    audio_path = await audio_service.generate_full_audio(
        transcript=request.transcript, 
        voice=request.voice
    )
    
    return {
        "status": "success", 
        "message": "Master voiceover generated successfully!",
        "voice": request.voice,
        "audio_path": audio_path
    }