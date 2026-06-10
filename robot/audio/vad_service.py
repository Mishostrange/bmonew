import asyncio
import numpy as np
import torch
from robot.core.config import SAMPLE_RATE
from robot.core.event_bus import bus, Events

class SileroVAD:
    def __init__(self, threshold=0.5):
        self.threshold = threshold
        # Load the Silero VAD model
        print("Loading Silero VAD model...")
        self.model, utils = torch.hub.load(repo_or_dir='snakers4/silero-vad',
                                          model='silero_vad',
                                          force_reload=False,
                                          trust_repo=True,
                                          onnx=True) # Use ONNX for faster inference
        (self.get_speech_timestamps,
         self.save_audio,
         self.read_audio,
         self.VADIterator,
         self.collect_chunks) = utils
        
        self.vad_iterator = self.VADIterator(self.model)
        self.is_speaking = False
        
        # Subscribe to audio frames
        bus.subscribe(Events.AUDIO_FRAME, self.process_frame)
        
    async def process_frame(self, audio_data: np.ndarray):
        """
        Process a single audio frame from the microphone.
        audio_data is expected to be int16 numpy array.
        """
        # Silero VAD expects float32 tensors in range [-1, 1]
        # audio_data comes as int16
        float_audio = audio_data.flatten().astype(np.float32) / 32768.0
        tensor_audio = torch.from_numpy(float_audio)
        
        # VAD inference
        # The iterator returns a dict if state changes, else None
        speech_dict = self.vad_iterator(tensor_audio, return_seconds=True)
        
        if speech_dict:
            if 'start' in speech_dict and not self.is_speaking:
                self.is_speaking = True
                print("Speech started")
                await bus.publish(Events.SPEECH_STARTED, None)
            elif 'end' in speech_dict and self.is_speaking:
                self.is_speaking = False
                print("Speech ended")
                await bus.publish(Events.SPEECH_ENDED, None)

# Initialize
# vad_service = SileroVAD()
