import httpx
import json
import uuid
import websockets
import os
import random
from fastapi import HTTPException
from app.core.config import settings

class AnimationService:
    def __init__(self):
        self.server_address = settings.COMFYUI_BASE_URL
        self.output_dir = "./data/videos/animations"
        
        # Ensure output directory exists
        os.makedirs(self.output_dir, exist_ok=True)

    async def _upload_image_to_comfy(self, image_path: str) -> str:
        """Uploads a local image to ComfyUI so the LoadImage node can access it."""
        if not os.path.exists(image_path):
            raise HTTPException(status_code=404, detail=f"Image not found at {image_path}")
            
        filename = os.path.basename(image_path)
        upload_url = f"http://{self.server_address}/upload/image"
        
        async with httpx.AsyncClient() as client:
            with open(image_path, "rb") as f:
                files = {"image": (filename, f, "image/png")}
                res = await client.post(upload_url, files=files)
                res.raise_for_status()
                return res.json()["name"]

    def _get_animatediff_workflow(self, prompt: str, uploaded_image_name: str, filename_prefix: str, ad_model_name: str) -> dict:
        """
        Standard Image-to-Video Workflow using AnimateDiff Evolved and VideoHelperSuite.
        """
        return {
            "1": {
                "class_type": "CheckpointLoaderSimple",
                "inputs": { "ckpt_name": "v1-5-pruned-emaonly.safetensors" }
            },
            "2": { 
                "class_type": "ADE_AnimateDiffLoaderWithContext",
                "inputs": {
                    "model": ["1", 0],
                    "model_name": ad_model_name, 
                    "beta_schedule": "sqrt_linear (AnimateDiff)",
                    "motion_scale": 1.2 # CRITICAL FIX: Bumped to 1.2 to force stronger motion!
                }
            },
            "4": {
                "class_type": "LoadImage",
                "inputs": { "image": uploaded_image_name }
            },
            "12": { 
                "class_type": "ImageScale",
                "inputs": {
                    "upscale_method": "bilinear",
                    "width": 768,   
                    "height": 432,  
                    "crop": "disabled",
                    "image": ["4", 0]
                }
            },
            "5": {
                "class_type": "CLIPTextEncode",
                "inputs": {
                    "text": prompt,
                    "clip": ["1", 1]
                }
            },
            "6": {
                "class_type": "CLIPTextEncode",
                "inputs": {
                    "text": "watermark, text, bad quality, deformed, glitch, static, deep fried, oversaturated",
                    "clip": ["1", 1]
                }
            },
            "7": {
                "class_type": "VAEEncode",
                "inputs": {
                    "pixels": ["12", 0],
                    "vae": ["1", 2]
                }
            },
            "8": {
                "class_type": "RepeatLatentBatch",
                "inputs": {
                    "samples": ["7", 0],
                    "amount": 16 
                }
            },
            "9": {
                "class_type": "KSampler",
                "inputs": {
                    "seed": random.randint(1, 1125899906842624),
                    "steps": 25,
                    "cfg": 4.5, 
                    "sampler_name": "dpmpp_2m", 
                    "scheduler": "karras",      
                    "denoise": 0.50, # CRITICAL FIX: Lowered to 0.50 to guarantee exact clarity of the original image!
                    "model": ["2", 0], 
                    "positive": ["5", 0],
                    "negative": ["6", 0],
                    "latent_image": ["8", 0]
                }
            },
            "10": {
                "class_type": "VAEDecode",
                "inputs": {
                    "samples": ["9", 0],
                    "vae": ["1", 2]
                }
            },
            "11": {
                "class_type": "VHS_VideoCombine",
                "inputs": {
                    "frame_rate": 8,
                    "loop_count": 0,
                    "filename_prefix": filename_prefix,
                    "format": "video/h264-mp4",
                    "pingpong": False,
                    "save_output": True,
                    "images": ["10", 0]
                }
            }
        }

    async def generate_animation(self, image_path: str, prompt: str) -> str:
        client_id = str(uuid.uuid4())
        filename_prefix = f"anim_{client_id[:8]}"
        
        async with httpx.AsyncClient(timeout=10.0) as client:
            try:
                info_res = await client.get(f"http://{self.server_address}/object_info/ADE_AnimateDiffLoaderWithContext")
                info_res.raise_for_status()
                node_info = info_res.json()
                valid_models = node_info["ADE_AnimateDiffLoaderWithContext"]["input"]["required"]["model_name"][0]
                
                if not valid_models:
                    raise HTTPException(status_code=500, detail="No AnimateDiff motion module found in ComfyUI!")
                actual_model_name = valid_models[0] 
            except Exception:
                actual_model_name = "mm_sd_v15_v2.safetensors"

        uploaded_image_name = await self._upload_image_to_comfy(image_path)
        prompt_workflow = self._get_animatediff_workflow(prompt, uploaded_image_name, filename_prefix, actual_model_name)
        payload = {"prompt": prompt_workflow, "client_id": client_id}
        
        # Increased timeout for Video Processing
        async with httpx.AsyncClient(timeout=180.0) as client:
            res = await client.post(f"http://{self.server_address}/prompt", json=payload)
            if res.status_code != 200:
                try:
                    error_data = res.json()
                    exact_error = error_data.get("error", {}).get("message", "Unknown Error")
                    node_errors = error_data.get("node_errors", {})
                    raise HTTPException(status_code=500, detail=f"ComfyUI Rejected Workflow: {exact_error} | Details: {node_errors}")
                except json.JSONDecodeError:
                    raise HTTPException(status_code=500, detail=f"ComfyUI Error {res.status_code}: {res.text}")
                    
            prompt_id = res.json()["prompt_id"]

        ws_url = f"ws://{self.server_address}/ws?clientId={client_id}"
        try:
            async with websockets.connect(ws_url) as websocket:
                while True:
                    out = await websocket.recv()
                    if isinstance(out, str):
                        message = json.loads(out)
                        if message["type"] == "executing":
                            data = message["data"]
                            if data["node"] is None and data["prompt_id"] == prompt_id:
                                break 
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"WebSocket connection lost: {str(e)}")

        async with httpx.AsyncClient(timeout=180.0) as client:
            history_res = await client.get(f"http://{self.server_address}/history/{prompt_id}")
            history_data = history_res.json()
            
            if prompt_id not in history_data:
                raise HTTPException(status_code=500, detail="Generation failed mid-way.")
                
            history = history_data[prompt_id]
            video_output = []
            for node_id in history["outputs"]:
                if "gifs" in history["outputs"][node_id]: 
                    video_output.extend(history["outputs"][node_id]["gifs"])
                    
            if not video_output:
                raise HTTPException(status_code=500, detail="ComfyUI finished, but no MP4 was found in the output.")
                
            video_info = video_output[0] 
            
            view_url = f"http://{self.server_address}/view"
            params = {
                "filename": video_info["filename"], 
                "subfolder": video_info.get("subfolder", ""), 
                "type": video_info.get("type", "output")
            }
            
            save_path = os.path.abspath(os.path.join(self.output_dir, video_info["filename"]))
            
            # CRITICAL FIX: Asynchronous streaming download prevents memory crashes on large MP4 files!
            async with client.stream("GET", view_url, params=params) as response:
                response.raise_for_status()
                with open(save_path, "wb") as f:
                    async for chunk in response.aiter_bytes(chunk_size=8192):
                        f.write(chunk)
                
            if not os.path.exists(save_path) or os.path.getsize(save_path) == 0:
                 raise HTTPException(status_code=500, detail=f"Failed to stream video to {save_path}.")
                
            return save_path

animation_service = AnimationService()