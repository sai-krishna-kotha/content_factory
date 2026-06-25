from pydantic import BaseModel, Field
from typing import List, Optional

class ScriptRequest(BaseModel):
    topic: str = Field(..., description="The title or topic of the video")
    target_words: Optional[int] = Field(500, description="Target word count for the complete script")
    target_duration_sec: Optional[int] = Field(None, description="Optional target duration in seconds (if provided, computes words at ~130 words per minute)")

class Scene(BaseModel):
    scene_number: int
    narration: str = Field(..., description="The natural sentences spoken during this exact scene")
    visual_prompt: str = Field(..., description="The highly specific Studio Ghibli visual description")

class ScriptResponse(BaseModel):
    topic: str
    full_transcript: str = Field(..., description="The complete integrated voiceover script for continuous reading")
    scenes: List[Scene]