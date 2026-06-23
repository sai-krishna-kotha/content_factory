import os
from fastapi import HTTPException
from app.schemas.script import ScriptRequest
from app.services.llm_service import llm_service
from app.services.image_service import image_service
from app.services.audio_service import audio_service
from app.services.video_service import video_service

class FactoryService:
    async def create_automated_video(self, topic: str, num_scenes: int):
        try:
            # --- PHASE 1: THE WRITER ---
            print(f"\n[FACTORY] Phase 1: Writing Script for '{topic}'...")
            script_req = ScriptRequest(topic=topic, num_scenes=num_scenes)
            script_res = await llm_service.generate_script(script_req)
            
            scenes_data = []
            
            # --- PHASE 2 & 3: THE ARTIST & VOICE ACTOR ---
            print(f"\n[FACTORY] Phase 2 & 3: Generating Media for {len(script_res.scenes)} scenes...")
            for scene in script_res.scenes:
                print(f"  -> Processing Scene {scene.scene_number}...")
                
                # 1. Generate Image (waits for ComfyUI to finish)
                img_path = await image_service.generate_image(
                    prompt=scene.visual_prompt, 
                    scene_number=scene.scene_number
                )
                
                # 2. Generate Audio (waits for Kokoro to finish)
                aud_path = await audio_service.generate_audio(
                    text=scene.narration, 
                    scene_number=scene.scene_number,
                    voice="am_adam" # Hardcoding the documentary voice!
                )
                
                # 3. Store the file paths for the Video Editor
                scenes_data.append({
                    "image_path": img_path,
                    "audio_path": aud_path
                })

            # --- PHASE 4: THE VIDEO EDITOR ---
            print("\n[FACTORY] Phase 4: Assembling final video in FFmpeg...")
            final_video_path = await video_service.generate_video(scenes_data)
            
            print(f"\n[FACTORY] SUCCESS! Video saved to: {final_video_path}")
            
            return {
                "topic": topic,
                "script": script_res.model_dump(),
                "final_video_path": final_video_path
            }
            
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Factory Pipeline Failed: {str(e)}")

factory_service = FactoryService()