from pydantic import BaseModel, Field
from typing import List

# What the user sends to our API
class ScriptRequest(BaseModel):
    topic: str = Field(..., description="The main topic of the video")
    num_scenes: int = Field(default=3, ge=1, le=10, description="Number of scenes to generate")

# What the LLM must generate for a single scene
class Scene(BaseModel):
    scene_number: int
    narration: str = Field(..., description="The text Kokoro will speak")
    visual_prompt: str = Field(..., description="The prompt ComfyUI will use to generate the image")

# The final validated payload we return
class ScriptResponse(BaseModel):
    topic: str
    scenes: List[Scene]