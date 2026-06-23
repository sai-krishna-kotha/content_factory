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

        # Advanced Prompting: Story Arc, 3-5 Word Pacing, and Exact Visual Style
        prompt = f"""
        You are a master documentary filmmaker. Write an engaging script about: "{request.topic}".
        
        CRITICAL STORY ARC (The Setup -> Conflict -> Resolution Technique):
        1. THE HOOK: Start the very first shot with a massive conflict, mystery, or shocking fact to grab attention.
        2. THE ESCALATION: Throughout the middle shots, introduce small conflicts, challenges, and resolve them to keep the audience hooked.
        3. THE RESOLUTION: Resolve the main big conflict in the final shots.
        
        PACING & SHOTS (CRITICAL RULE):
        To keep viewer retention high, we change visuals rapidly. You MUST break the story into EXACTLY {target_shots} micro-scenes.
        The 'narration' for EACH scene MUST BE ONLY 3 TO 5 WORDS LONG. Match the words to a powerful visual.
        (Example Narration: "But Yahoo made a massive mistake.")
        
        VISUAL PROMPT RULES:
        Every 'visual_prompt' MUST use this EXACT base template, ONLY replacing the [INSERT EXACT SUBJECT/ACTION HERE] part to match the narration:
        "Modern flat vector technology documentary illustration, clean geometric shapes, professional infographic design, simple but premium visual storytelling, vibrant colors, crisp outlines, [INSERT EXACT SUBJECT/ACTION HERE], no gradients, no shadows, no textures, no photorealism, no anime, no 3D render, clean infographic style, 16:9 aspect ratio, technology documentary visual."
        
        EXAMPLE VISUAL PROMPT:
        "Modern flat vector technology documentary illustration, clean geometric shapes, professional infographic design, simple but premium visual storytelling, vibrant colors, crisp outlines, a single large architectural blueprint unrolling across the frame showing competitor logos confused, no gradients, no shadows, no textures, no photorealism, no anime, no 3D render, clean infographic style, 16:9 aspect ratio, technology documentary visual."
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