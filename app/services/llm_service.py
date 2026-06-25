import httpx
import json
import re
from fastapi import HTTPException
from app.core.config import settings
from app.schemas.script import ScriptRequest, ScriptResponse, Scene

class LLMService:
    def __init__(self):
        self.base_url = f"{settings.OLLAMA_BASE_URL}/api/generate"
        self.model = settings.DEFAULT_LLM_MODEL

    async def generate_script(self, request: ScriptRequest) -> ScriptResponse:
        
        # We aggressively multiply the scenes to force the AI to generate rapid "Micro-Shots"
        target_shots = request.num_scenes * 4

        # Advanced Prompting for a Motivational English Learning Channel (Ghibli Style)
        prompt = f"""
        You are a master scriptwriter for a highly popular Motivational and English Learning channel. Write an inspiring script about: "{request.topic}".
        
        CRITICAL STORY ARC (The Struggle -> Mindset Shift -> Triumph):
        1. THE STRUGGLE: Start with a relatable human problem, doubt, or fear to grab attention.
        2. THE MINDSET SHIFT: Introduce discipline, hard work, or a empowering new perspective.
        3. THE TRIUMPH: End with a powerful, uplifting resolution and success.
        
        LANGUAGE RULES (FOR ENGLISH LEARNERS):
        Use simple, clear, and highly impactful English words. The grammar must be perfect. Avoid overly complex vocabulary or slang, but keep the emotional motivation extremely high.
        
        PACING & SHOTS (CRITICAL RULE):
        To keep viewer retention high, we change visuals rapidly. You MUST break the story into EXACTLY {target_shots} micro-scenes.
        The 'narration' for EACH scene MUST BE ONLY 3 TO 5 WORDS LONG. Match the words to a powerful visual.
        (Example Narration: "Every master was once a beginner.")
        
        VISUAL PROMPT RULES:
        Our channel uses a beautiful, cozy, and nostalgic anime aesthetic.
        Every 'visual_prompt' MUST use this EXACT base template, ONLY replacing the [INSERT EXACT SUBJECT/ACTION HERE] part to match the narration:
        "Studio Ghibli style, Hayao Miyazaki anime art, beautiful hand-drawn animation, lush scenery, soft warm lighting, highly detailed background, nostalgic, cozy atmosphere, [INSERT EXACT SUBJECT/ACTION HERE], 16:9 aspect ratio, masterpiece, highly detailed anime illustration."
        
        EXAMPLE VISUAL PROMPT:
        "Studio Ghibli style, Hayao Miyazaki anime art, beautiful hand-drawn animation, lush scenery, soft warm lighting, highly detailed background, nostalgic, cozy atmosphere, a young student studying at a wooden desk by a window while rain falls outside, 16:9 aspect ratio, masterpiece, highly detailed anime illustration."
        """

        output_schema = {
            "type": "object",
            "properties": {
                "scenes": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "scene_number": {"type": "integer"},
                            "narration": {"type": "string"},
                            "visual_prompt": {"type": "string"}
                        },
                        "required": ["scene_number", "narration", "visual_prompt"]
                    }
                }
            },
            "required": ["scenes"]
        }

        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "format": output_schema,
            "keep_alive": 0,
            "options": {
                "temperature": 0.6,
                "num_predict": 3000
            }
        }

        async with httpx.AsyncClient(timeout=180.0) as client:
            try:
                response = await client.post(self.base_url, json=payload)
                response.raise_for_status()
                data = response.json()
                
                raw_response = data.get("response", "[]")
                
                match = re.search(r'(\{.*\}|\[.*\])', raw_response.strip(), re.DOTALL)
                if match:
                    json_string = match.group(1)
                else:
                    json_string = raw_response.strip()
                    
                scenes_data = json.loads(json_string)
                
                if isinstance(scenes_data, dict):
                    for key, value in scenes_data.items():
                        if isinstance(value, list):
                            scenes_data = value
                            break
                    else:
                        scenes_data = [scenes_data]

                if not isinstance(scenes_data, list):
                    raise ValueError("Could not locate a valid array in the LLM response.")

                scenes = [Scene(**scene) for scene in scenes_data]
                
                return ScriptResponse(topic=request.topic, scenes=scenes)
                
            except json.JSONDecodeError as e:
                snippet = raw_response[:500] + "..." if len(raw_response) > 500 else raw_response
                raise HTTPException(status_code=500, detail=f"Invalid JSON from AI. Error: {str(e)}. Raw AI Output: {snippet}")
            except httpx.RequestError as e:
                raise HTTPException(status_code=503, detail=f"Could not connect to Ollama: {str(e)}")
            except Exception as e:
                raise HTTPException(status_code=500, detail=str(e))

llm_service = LLMService()