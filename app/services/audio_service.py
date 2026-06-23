import os
import uuid
import soundfile as sf
import numpy as np
from fastapi import HTTPException
from kokoro import KPipeline

class AudioService:
    def __init__(self):
        self.output_dir = "./data/audio"
        os.makedirs(self.output_dir, exist_ok=True)
        
        # Initialize the pipeline once when the server starts
        # 'a' stands for American English
        print("Loading Kokoro TTS model into memory...")
        try:
            self.pipeline = KPipeline(lang_code='a')
        except Exception as e:
            print(f"Failed to initialize Kokoro: {e}. Is espeak-ng installed?")
            self.pipeline = None

    async def generate_audio(self, text: str, scene_number: int, voice: str = "af_bella") -> str:
        """
        Takes the script narration, generates speech, and saves it to a local WAV file.
        Built-in American voices include: af_bella, af_sarah, am_adam, am_michael
        """
        if not self.pipeline:
            raise HTTPException(status_code=500, detail="Kokoro TTS pipeline failed to load.")
            
        client_id = str(uuid.uuid4())[:8]
        filename = f"scene_{scene_number}_audio_{client_id}.wav"
        save_path = os.path.join(self.output_dir, filename)
        
        try:
            # Generate the audio chunks
            generator = self.pipeline(
                text, voice=voice, speed=1.0, split_pattern=r'\n+'
            )
            
            audio_chunks = []
            for i, (gs, ps, audio) in enumerate(generator):
                audio_chunks.append(audio)
                
            if not audio_chunks:
                raise ValueError("The AI generated empty audio.")
                
            # Stitch chunks together into one seamless file
            final_audio = np.concatenate(audio_chunks)
            
            # Kokoro natively outputs at 24000Hz (24kHz)
            sf.write(save_path, final_audio, 24000)
            return save_path
            
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Audio generation failed: {str(e)}")

audio_service = AudioService()