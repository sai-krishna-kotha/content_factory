from fastapi import APIRouter
from app.schemas.script import ScriptRequest, ScriptResponse
from app.services.llm_service import llm_service

router = APIRouter()

@router.post("/generate", response_model=ScriptResponse)
async def generate_video_script(request: ScriptRequest):
    """
    Generate a complete video script and visual prompts based on a topic.
    This endpoint calls the local Ollama instance and immediately unloads 
    the model from VRAM upon completion.
    """
    # The router delegates the heavy lifting to the service layer
    return await llm_service.generate_script(request)