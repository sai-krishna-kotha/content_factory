from fastapi import APIRouter
from pydantic import BaseModel
from app.services.factory_service import factory_service

router = APIRouter()

class FactoryRequest(BaseModel):
    topic: str
    num_scenes: int = 3

@router.post("/create")
async def create_content(request: FactoryRequest):
    """
    The Master Orchestrator Endpoint.
    Provide a topic, and it will write, draw, narrate, and edit the entire video automatically.
    """
    result = await factory_service.create_automated_video(
        topic=request.topic,
        num_scenes=request.num_scenes
    )
    
    return {
        "status": "success",
        "message": "Fully automated video generated successfully!",
        "data": result
    }