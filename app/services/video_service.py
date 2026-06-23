import os
import uuid
import ffmpeg
import random
import soundfile as sf
from fastapi import HTTPException

class VideoService:
    def __init__(self):
        self.output_dir = "./data/videos"
        os.makedirs(self.output_dir, exist_ok=True)
        self.fps = 24
        self.width = 1024
        self.height = 576

    async def generate_video(self, scenes_data: list[dict]) -> str:
        try:
            # Short, snappy transition speed (0.5 seconds)
            overlap_sec = 0.5  
            
            v_streams = []
            a_streams = []
            v_durations = []
            
            current_audio_start_sec = 0.0

            # 1. Prepare all tracks independently
            for i, scene in enumerate(scenes_data):
                img_path = os.path.abspath(scene["image_path"])
                aud_path = os.path.abspath(scene["audio_path"])

                audio_info = sf.SoundFile(aud_path)
                a_dur_sec = len(audio_info) / audio_info.samplerate

                # Pad the video duration so it has enough time to fade into the next clip
                if i < len(scenes_data) - 1:
                    v_dur_sec = a_dur_sec + overlap_sec
                else:
                    v_dur_sec = a_dur_sec # Last clip doesn't fade out

                v_durations.append(v_dur_sec)

                # Generate 100% STATIC video stream (No zoompan!). 
                # Scale and crop locks it perfectly to 16:9 so it never squishes.
                v_node = (
                    ffmpeg
                    .input(img_path, loop=1, framerate=self.fps, t=v_dur_sec)
                    .filter('scale', w=self.width, h=self.height, force_original_aspect_ratio='increase')
                    .filter('crop', w=self.width, h=self.height)
                    .filter('setpts', 'PTS-STARTPTS')
                )
                v_streams.append(v_node)

                # Offset audio so it plays sequentially
                a_delay_ms = int(current_audio_start_sec * 1000)
                a_node = (
                    ffmpeg
                    .input(aud_path)
                    .filter('adelay', f"{a_delay_ms}|{a_delay_ms}")
                )
                a_streams.append(a_node)

                current_audio_start_sec += a_dur_sec

            # 2. Stitch Videos together with Random Transitions
            if len(v_streams) > 1:
                merged_v = v_streams[0]
                current_offset = v_durations[0] - overlap_sec
                
                # List of highly reliable, clean transitions
                transition_types = [
                    'fade', 'wipeleft', 'wiperight', 'slideleft', 
                    'slideright', 'circlecrop', 'rectcrop', 'distance'
                ]
                
                for i in range(1, len(v_streams)):
                    trans = random.choice(transition_types)
                    merged_v = ffmpeg.filter(
                        [merged_v, v_streams[i]],
                        'xfade',
                        transition=trans,
                        duration=overlap_sec,
                        offset=current_offset
                    )
                    current_offset += (v_durations[i] - overlap_sec)
            else:
                merged_v = v_streams[0]

            # 3. Combine Audio
            merged_a = ffmpeg.filter(a_streams, 'amix', inputs=len(a_streams)).filter('volume', str(len(a_streams)))

            client_id = str(uuid.uuid4())[:8]
            output_path = os.path.abspath(os.path.join(self.output_dir, f"final_video_{client_id}.mp4"))

            # 4. Final Render
            out = ffmpeg.output(
                merged_v, merged_a, output_path,
                vcodec='libx264',   
                acodec='aac',       
                pix_fmt='yuv420p',  
                r=self.fps,
                ar=44100,           
                t=current_audio_start_sec, # Stop exactly when the audio finishes
                shortest=None
            )

            out.run(overwrite_output=True, quiet=True)
            return output_path

        except ffmpeg.Error as e:
            err_msg = e.stderr.decode('utf8') if e.stderr else str(e)
            raise HTTPException(status_code=500, detail=f"FFmpeg Error: {err_msg}")
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Video assembly failed: {str(e)}")

video_service = VideoService()