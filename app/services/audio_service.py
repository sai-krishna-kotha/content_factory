import os
import uuid
import soundfile as sf
import numpy as np
import ffmpeg
from fastapi import HTTPException
from kokoro import KPipeline

class AudioService:
    def __init__(self):
        self.output_dir = "./data/audio"
        os.makedirs(self.output_dir, exist_ok=True)
        
        # Initialize the pipeline once when the server starts
        print("Loading Kokoro TTS model into memory...")
        try:
            self.pipeline = KPipeline(lang_code='a') # 'a' stands for American English
        except Exception as e:
            print(f"Failed to initialize Kokoro: {e}. Is espeak-ng installed?")
            self.pipeline = None

    async def generate_full_audio(self, transcript: str, voice: str = "af_bella") -> str:
        """
        Takes a full, long video transcript, generates speech chunk by chunk to save memory, 
        and stitches it all into one massive local MP3 file.
        """
        if not self.pipeline:
            raise HTTPException(status_code=500, detail="Kokoro TTS pipeline failed to load.")
            
        client_id = str(uuid.uuid4())[:8]
        filename = f"master_voiceover_{client_id}.mp3"
        save_path = os.path.join(self.output_dir, filename)
        temp_wav = save_path.replace(".mp3", ".wav")
        
        try:
            # Kokoro automatically splits the long transcript by punctuation/newlines
            generator = self.pipeline(
                transcript, voice=voice, speed=1.0, split_pattern=r'\n+'
            )
            
            audio_chunks = []
            for i, (gs, ps, audio) in enumerate(generator):
                audio_chunks.append(audio)
                
            if not audio_chunks:
                raise ValueError("The AI generated empty audio.")
                
            # Stitch all the generated sentences together
            final_audio = np.concatenate(audio_chunks)
            
            # 1. Save as a temporary WAV file first (Kokoro natively outputs at 24000Hz)
            sf.write(temp_wav, final_audio, 24000)
            
            # 2. Use FFmpeg to convert the WAV to a high-quality MP3 (192k bitrate)
            try:
                (
                    ffmpeg
                    .input(temp_wav)
                    .output(save_path, audio_bitrate='192k')
                    .run(overwrite_output=True, quiet=True)
                )
                # Clean up the temporary WAV file
                os.remove(temp_wav)
            except ffmpeg.Error as e:
                err_msg = e.stderr.decode('utf8') if e.stderr else str(e)
                raise HTTPException(status_code=500, detail=f"MP3 Conversion failed: {err_msg}")

            return save_path
            
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Audio generation failed: {str(e)}")

audio_service = AudioService()