import asyncio
from typing import Callable, Dict, List, Any

class EventBus:
    """
    A simple asynchronous event bus for decoupling robot components.
    """
    def __init__(self):
        self._subscribers: Dict[str, List[Callable]] = {}

    def subscribe(self, event_type: str, callback: Callable):
        """
        Subscribe to an event. Callback should be an async function.
        """
        if event_type not in self._subscribers:
            self._subscribers[event_type] = []
        self._subscribers[event_type].append(callback)

    async def publish(self, event_type: str, data: Any = None):
        """
        Publish an event to all subscribers asynchronously.
        """
        if event_type in self._subscribers:
            tasks = []
            for callback in self._subscribers[event_type]:
                # Schedule the callbacks to run concurrently
                tasks.append(asyncio.create_task(callback(data)))
            
            if tasks:
                await asyncio.gather(*tasks)

# Global event bus instance
bus = EventBus()

# Event Types Constants
class Events:
    # Audio & VAD
    AUDIO_FRAME = "audio_frame"
    SPEECH_STARTED = "speech_started"
    SPEECH_ENDED = "speech_ended"
    
    # STT
    TRANSCRIPT_PARTIAL = "transcript_partial"
    TRANSCRIPT_FINAL = "transcript_final"
    
    # LLM & TTS
    LLM_RESPONSE_CHUNK = "llm_response_chunk"
    LLM_RESPONSE_DONE = "llm_response_done"
    TTS_AUDIO_CHUNK = "tts_audio_chunk"
    
    # System & Interruption
    BARGE_IN = "barge_in"  # User started speaking while robot was speaking
    
    # Vision
    EMOTION_DETECTED = "emotion_detected"
    FACE_DETECTED = "face_detected"
    
    # UI
    UI_STATE_CHANGE = "ui_state_change" # data: {state: 'idle'|'listening'|'thinking'|'speaking'}
