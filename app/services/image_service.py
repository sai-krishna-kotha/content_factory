import httpx
import json
import uuid
import websockets
import os
import asyncio
import random
from fastapi import HTTPException
from app.core.config import settings

class ImageService:
    def __init__(self):
        self.server_address = settings.COMFYUI_BASE_URL
        self.output_dir = settings.OUTPUT_DIR
        
        # Ensure the output directory exists
        os.makedirs(self.output_dir, exist_ok=True)

    def _get_flux_workflow(self, prompt: str, filename_prefix: str) -> dict:
        """
        Standard Component Workflow for Flux FP8.
        Loads the UNet, Dual CLIPs, and VAE separately for maximum memory efficiency.
        """
        return {
            "3": {
                "class_type": "KSampler",
                "inputs": {
                    "seed": random.randint(1, 1125899906842624), 
                    "steps": 20,
                    "cfg": 1.0, # CRITICAL: Flux requires CFG 1.0
                    "sampler_name": "euler",
                    "scheduler": "simple",
                    "denoise": 1,
                    "model": ["20", 0],    # The UNet Brain
                    "positive": ["6", 0],  # The Text Prompt
                    "negative": ["7", 0],  # Empty Negative Prompt
                    "latent_image": ["5", 0]
                }
            },
            "5": {
                "class_type": "EmptyLatentImage",
                "inputs": {
                    "width": 1024,
                    "height": 576, # 16:9 Aspect Ratio
                    "batch_size": 1
                }
            },
            "6": {
                "class_type": "CLIPTextEncode",
                "inputs": {
                    "text": prompt,
                    "clip": ["11", 0] # Linked to the DualCLIPLoader
                }
            },
            "7": {
                "class_type": "CLIPTextEncode",
                "inputs": {
                    "text": "", # Flux does not use negative prompts
                    "clip": ["11", 0]
                }
            },
            "8": {
                "class_type": "VAEDecode",
                "inputs": {
                    "samples": ["3", 0],
                    "vae": ["12", 0] # Linked to the VAELoader
                }
            },
            "9": {
                "class_type": "SaveImage",
                "inputs": {
                    "filename_prefix": filename_prefix,
                    "images": ["8", 0]
                }
            },
            "11": {
                "class_type": "DualCLIPLoader",
                "inputs": {
                    "clip_name1": "t5xxl_fp8_e4m3fn.safetensors",
                    "clip_name2": "clip_l.safetensors",
                    "type": "flux"
                }
            },
            "12": {
                "class_type": "VAELoader",
                "inputs": {
                    "vae_name": "ae.safetensors"
                }
            },
            "20": {
                "class_type": "CheckpointLoaderSimple",
                "inputs": {
                    "ckpt_name": "flux1-dev-fp8.safetensors"
                }
            }
        }

    async def generate_image(self, prompt: str, scene_number: int) -> str:
        client_id = str(uuid.uuid4())
        filename_prefix = f"scene_{scene_number}_{client_id[:8]}"
        
        prompt_workflow = self._get_flux_workflow(prompt, filename_prefix)
        
        payload = {"prompt": prompt_workflow, "client_id": client_id}
        async with httpx.AsyncClient(timeout=60.0) as client:
            try:
                res = await client.post(f"http://{self.server_address}/prompt", json=payload)
                res.raise_for_status()
                prompt_id = res.json()["prompt_id"]
            except Exception as e:
                raise HTTPException(status_code=500, detail=f"Failed to reach ComfyUI: {str(e)}")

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

        async with httpx.AsyncClient(timeout=60.0) as client:
            history_res = await client.get(f"http://{self.server_address}/history/{prompt_id}")
            history = history_res.json()[prompt_id]
            
            images_output = []
            for node_id in history["outputs"]:
                if "images" in history["outputs"][node_id]:
                    images_output.extend(history["outputs"][node_id]["images"])
                    
            if not images_output:
                raise HTTPException(status_code=500, detail="ComfyUI finished, but no image was found.")
                
            image_info = images_output[0] 
            
            image_res = await client.get(
                f"http://{self.server_address}/view", 
                params={"filename": image_info["filename"], "subfolder": image_info["subfolder"], "type": image_info["type"]}
            )
            
            save_path = os.path.join(self.output_dir, image_info["filename"])
            with open(save_path, "wb") as f:
                f.write(image_res.content)
                
            return save_path

image_service = ImageService()