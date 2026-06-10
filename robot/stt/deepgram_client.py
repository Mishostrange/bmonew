import asyncio
from deepgram import (
    DeepgramClient,
    LiveTranscriptionEvents,
    LiveOptions,
)
from robot.core.config import DEEPGRAM_API_KEY, SAMPLE_RATE
from robot.core.event_bus import bus, Events
import numpy as np

class DeepgramSTTService:
    def __init__(self):
        self.client = DeepgramClient(DEEPGRAM_API_KEY)
        self.dg_connection = None
        self.is_connected = False
        self.loop = None
        self.speech_active = False
        
        bus.subscribe(Events.SPEECH_STARTED, self._on_speech_started)
        bus.subscribe(Events.SPEECH_ENDED, self._on_speech_ended)
        bus.subscribe(Events.AUDIO_FRAME, self._on_audio_frame)

    async def connect(self):
        try:
            self.loop = asyncio.get_event_loop()
            self.dg_connection = self.client.listen.live.v("1")
            
            # Register event handlers
            self.dg_connection.on(LiveTranscriptionEvents.Transcript, self._on_message)
            self.dg_connection.on(LiveTranscriptionEvents.Error, self._on_error)
            self.dg_connection.on(LiveTranscriptionEvents.Close, self._on_close)
            
            options = LiveOptions(
                model="nova-2",
                language="en-US",
                encoding="linear16",
                channels=1,
                sample_rate=SAMPLE_RATE,
                interim_results=True,
                utterance_end_ms="1000",
                vad_events=True,
                endpointing=300,
            )
            
            if self.dg_connection.start(options) is False:
                print("Failed to connect to Deepgram")
                return
            
            self.is_connected = True
            print("Connected to Deepgram STT")
            
        except Exception as e:
            print(f"Deepgram connection error: {e}")

    async def _on_audio_frame(self, audio_data: np.ndarray):
        # Send audio continuously to keep connection alive
        # The audio_data is int16 numpy array. Convert to bytes.
        if self.is_connected and self.dg_connection:
            # Flatten the audio from (512, 1) to (512,)
            audio_data = audio_data.flatten()
            
            # Check audio levels
            if len(audio_data) > 0:
                max_val = np.max(np.abs(audio_data))
                if max_val > 10:  # Lower threshold to see any audio
                    print(f"Audio level: max={max_val}, shape={audio_data.shape}")
            
            audio_bytes = audio_data.tobytes()
            self.dg_connection.send(audio_bytes)

    async def _on_speech_started(self, _):
        # Mark that speech is active so we send audio to Deepgram
        self.speech_active = True
        print("Speech active - sending audio to Deepgram")

    async def _on_speech_ended(self, _):
        # Stop sending audio to Deepgram
        self.speech_active = False
        print("Speech ended - stopping audio to Deepgram")

    def _on_message(self, *args, **kwargs):
        # Deepgram Python SDK v3 callback signature can vary, usually (self, result)
        # We extract the transcript from the result
        result = kwargs.get('result')
        if not result and len(args) > 1:
             result = args[1]
             
        if result is None:
            return

        sentence = result.channel.alternatives[0].transcript
        print(f"Deepgram transcript: '{sentence}', is_final: {result.is_final}")
        
        if not sentence:
            return
            
        is_final = result.is_final
        
        # We need to dispatch this back to our async event loop
        if is_final:
            print(f"STT Final: {sentence}")
            if self.loop:
                asyncio.run_coroutine_threadsafe(
                    bus.publish(Events.TRANSCRIPT_FINAL, sentence), 
                    self.loop
                )
        else:
            if self.loop:
                asyncio.run_coroutine_threadsafe(
                    bus.publish(Events.TRANSCRIPT_PARTIAL, sentence),
                    self.loop
                )

    def _on_error(self, *args, **kwargs):
        error = kwargs.get('error') or (args[1] if len(args) > 1 else "Unknown Error")
        print(f"Deepgram Error: {error}")

    def _on_close(self, *args, **kwargs):
        print("Deepgram Connection Closed")
        self.is_connected = False
