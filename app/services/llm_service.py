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
        # Determine the voiceover word length target
        word_count = request.target_words
        if request.target_duration_sec:
            # Paced narration runs at roughly 2 to 2.5 words per second (~130-150 words per minute)
            word_count = int(request.target_duration_sec * 2.2)

        # Build an advanced prompt focusing on a clean, natural storytelling flow
        prompt = f"""
        You are a master cinematic scriptwriter for an inspirational YouTube Channel.
        Write a complete, emotionally resonant, and fluid voiceover script about the topic: "{request.topic}".
        
        TOTAL VOLUME TARGET:
        The total combined word count of the entire script must be approximately {word_count} words.

        STORY STRUCTURE RULES:
        - Write a single, unbroken narrative voiceover with a fluid, human-like structure. 
        - Do NOT write disjointed 3-word fragments. Use naturally structured sentences and paragraphs.
        - Ensure perfect grammar, clear pacing for listeners, and deep motivational value.
        
        VISUAL BREAKDOWN PATTERN:
        After mapping the full narrative, chunk the text logically into visual scenes. Each scene transition must occur when a fresh visual concept is required to accompany the spoken words.
        
        VISUAL PROMPT RULES:
        Our channel has a strict visual identity. Every 'visual_prompt' you generate must explicitly match the matching narration fragment while staying aligned with these specifications:
        - STYLE: Studio Ghibli inspired hand-painted anime illustration, cozy nostalgic atmosphere, dreamlike feeling, soft pastel palette, warm golden lighting, 16:9 cinematic frame.
        - CHARACTERS: Young students, teenagers, young professionals, expressing realistic emotions.
        - ENVIRONMENTS: Cozy bedrooms, study desks, libraries, schools, quiet forest paths, rainy windows, sunrise fields.
        
        CRITICAL RULES FOR VISUAL DESCRIPTION:
        1. Describe exactly ONE specific action or element happening in the scene. Avoid multiple unrelated steps.
        2. Every single 'visual_prompt' must conclude with this exact suffix string:
        "Studio Ghibli inspired animated illustration, beautiful hand-painted anime artwork, warm golden lighting, soft pastel colors, lush detailed environment, cinematic composition, emotional storytelling, cozy nostalgic atmosphere, expressive characters, ultra detailed, masterpiece, 16:9."

        EXAMPLE OUTPUT EXPECTATION STRUCTURE:
        Scene 1 Narration: "Sometimes, the hardest step is simply deciding to start."
        Scene 1 Visual Prompt: "Studio Ghibli style, a young student sitting at a cluttered wooden study desk, staring thoughtfully at a blank notebook, soft early morning sunlight streaming through the window, Studio Ghibli inspired animated illustration, beautiful hand-painted anime artwork, warm golden lighting, soft pastel colors, lush detailed environment, cinematic composition, emotional storytelling, cozy nostalgic atmosphere, expressive characters, ultra detailed, masterpiece, 16:9."
        """

        # Structuring JSON schema response expectations via Ollama API
        output_schema = {
            "type": "object",
            "properties": {
                "full_transcript": {"type": "string"},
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
            "required": ["full_transcript", "scenes"]
        }

        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "format": output_schema,
            "keep_alive": 0,
            "options": {
                "temperature": 0.65,
                "num_predict": 4000 # Increased limit to ensure full scripts do not get cut off mid-sentence
            }
        }

        async with httpx.AsyncClient(timeout=240.0) as client:
            try:
                response = await client.post(self.base_url, json=payload)
                response.raise_for_status()
                data = response.json()
                
                raw_response = data.get("response", "{}")
                
                # Use regex to clean up potential conversational text surrounding the structured JSON container
                match = re.search(r'(\{.*\})', raw_response.strip(), re.DOTALL)
                json_string = match.group(1) if match else raw_response.strip()
                    
                parsed_json = json.loads(json_string)
                
                full_transcript = parsed_json.get("full_transcript", "")
                scenes_list = parsed_json.get("scenes", [])
                
                # If transcript is empty, dynamically piece it together using individual narration strings as a backup
                if not full_transcript and scenes_list:
                    full_transcript = " ".join([s.get("narration", "") for s in scenes_list])

                scenes = [Scene(**scene) for scene in scenes_list]
                
                return ScriptResponse(
                    topic=request.topic, 
                    full_transcript=full_transcript, 
                    scenes=scenes
                )
                
            except json.JSONDecodeError as e:
                snippet = raw_response[:500] + "..." if len(raw_response) > 500 else raw_response
                raise HTTPException(status_code=500, detail=f"LLM JSON Decode Failure: {str(e)}. Sample: {snippet}")
            except httpx.RequestError as e:
                raise HTTPException(status_code=503, detail=f"Failed connecting to Ollama core loop: {str(e)}")
            except Exception as e:
                raise HTTPException(status_code=500, detail=f"Script Generation Crash: {str(e)}")

llm_service = LLMService()