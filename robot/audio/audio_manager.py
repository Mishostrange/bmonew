import asyncio
import numpy as np
import sounddevice as sd
import queue
from robot.core.config import SAMPLE_RATE, CHUNK_SIZE
from robot.core.event_bus import bus, Events

class AudioManager:
    def __init__(self):
        self.sample_rate = SAMPLE_RATE  # Input sample rate (16000Hz for STT)
        self.output_sample_rate = 22050  # Output sample rate (22050Hz for TTS)
        self.chunk_size = CHUNK_SIZE
        self.audio_queue = queue.Queue()
        self.is_recording = False
        self.is_playing = False
        self.input_stream = None
        self.input_device = self._resolve_input_device()
        self.output_device = sd.default.device[1]
        self.output_stream = sd.OutputStream(
            device=self.output_device,
            samplerate=self.output_sample_rate,
            channels=1,
            dtype='int16'
        )
        self.output_stream.start()

    def _resolve_input_device(self):
        if sd.default.device[0] != -1:
            return sd.default.device[0]

        devices = list(sd.query_devices())
        preferred = [
            d for d in devices
            if d['max_input_channels'] > 0
            and 'microphone' in d['name'].lower()
            and 'pc speaker' not in d['name'].lower()
            and 'stereo mix' not in d['name'].lower()
        ]
        chosen = preferred[0] if preferred else next(
            (d for d in devices if d['max_input_channels'] > 0), None
        )
        if chosen:
            print(f"Using microphone: {chosen['name']}")
            return chosen['index']

        return None
        
    def _audio_callback(self, indata, frames, time, status):
        """This is called (from a separate thread) for each audio block."""
        if status:
            print(status, flush=True)
        # Put audio chunks into the queue for the async loop to pick up
        if self.is_recording:
            # Flatten and convert to float32 or int16 as needed by VAD/STT
            # Usually int16 is good for WebRTC/Silero
            audio_data = indata.copy()
            self.audio_queue.put(audio_data)

    async def start_recording(self):
        if self.input_device is None:
            print("No microphone found. UI will run without voice input.")
            return

        self.is_recording = True
        try:
            self.input_stream = sd.InputStream(
                device=self.input_device,
                samplerate=self.sample_rate,
                channels=1,
                dtype='int16',
                blocksize=self.chunk_size,
                callback=self._audio_callback
            )
            self.input_stream.start()
        except sd.PortAudioError as exc:
            self.is_recording = False
            self.input_stream = None
            print(f"Could not open microphone ({exc}). UI will run without voice input.")
            return
        
        # Start a background task to process the queue
        asyncio.create_task(self._process_audio_queue())

    def stop_recording(self):
        self.is_recording = False
        if self.input_stream:
            self.input_stream.stop()
            self.input_stream.close()

    async def _process_audio_queue(self):
        while self.is_recording:
            try:
                # Use nowait to avoid blocking the async event loop
                audio_data = self.audio_queue.get_nowait()
                # Publish the raw audio frame to the event bus
                await bus.publish(Events.AUDIO_FRAME, audio_data)
            except queue.Empty:
                await asyncio.sleep(0.01) # Small sleep to yield control

    async def play_audio_chunk(self, audio_chunk: bytes):
        """
        Play an audio chunk (usually 16-bit PCM bytes).
        """
        # If the user barges in, we might want to drop the chunk.
        # This will be handled by the dialog manager telling the TTS to stop, 
        # but we can also set a flag here.
        if not self.is_playing:
            return
            
        # Convert bytes to numpy array
        np_audio = np.frombuffer(audio_chunk, dtype=np.int16)
        try:
            self.output_stream.write(np_audio)
        except Exception as e:
            print(f"Audio playback error: {e}")
        
    async def handle_tts_chunk(self, audio_chunk: bytes):
        await self.play_audio_chunk(audio_chunk)

    async def handle_barge_in(self, _):
        self.is_playing = False # Stop current playback
        # In a more advanced implementation, we might need to flush the output_stream.

# Global instance
audio_manager = AudioManager()

# Subscribe to TTS chunks
bus.subscribe(Events.TTS_AUDIO_CHUNK, audio_manager.handle_tts_chunk)
bus.subscribe(Events.BARGE_IN, audio_manager.handle_barge_in)
