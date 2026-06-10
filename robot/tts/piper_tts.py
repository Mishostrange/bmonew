import asyncio
import io
import subprocess
import wave
from robot.core.config import PIPER_MODEL_PATH
from robot.core.event_bus import bus, Events

class PiperTTS:
    def __init__(self, model_path=PIPER_MODEL_PATH):
        self.model_path = model_path
        self._tts_process = None
        self._is_playing = False
        
        # Subscribe to LLM chunks and barge-in
        bus.subscribe(Events.LLM_RESPONSE_DONE, self.synthesize_text)
        bus.subscribe(Events.BARGE_IN, self.handle_barge_in)

    async def synthesize_text(self, text: str):
        if not text.strip():
            return
            
        self._is_playing = True
        
        # Inform UI that we are speaking
        await bus.publish(Events.UI_STATE_CHANGE, {"state": "speaking"})

        # Run Piper TTS via subprocess. It's fast enough to generate the whole file
        # or we can stream the stdout. 
        # For simplicity and given Piper's speed on Pi, we capture raw audio.
        cmd = [
            "piper",
            "--model", self.model_path,
            "--output_raw",  # Output raw PCM so we can stream it directly to PyAudio
            "--output_sample_rate", "22050"  # Piper typically outputs at 22050Hz
        ]
        
        try:
            # Create a subprocess
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.DEVNULL
            )
            
            # Send text to stdin
            process.stdin.write((text + "\n").encode("utf-8"))
            await process.stdin.drain()
            process.stdin.close()
            
            # Read chunks and publish to audio manager
            chunk_size = 4096
            while self._is_playing:
                chunk = await process.stdout.read(chunk_size)
                if not chunk:
                    break
                # Publish raw PCM chunk
                await bus.publish(Events.TTS_AUDIO_CHUNK, chunk)
                
            await process.wait()
            
        except Exception as e:
            print(f"TTS Error: {e}")
        
        # Back to idle
        if self._is_playing:
            self._is_playing = False
            await bus.publish(Events.UI_STATE_CHANGE, {"state": "idle"})

    async def handle_barge_in(self, _):
        self._is_playing = False
        await bus.publish(Events.UI_STATE_CHANGE, {"state": "listening"})
