import asyncio
import uvicorn
from robot.core.event_bus import bus
from robot.audio.audio_manager import audio_manager
from robot.audio.vad_service import SileroVAD
from robot.stt.deepgram_client import DeepgramSTTService
from robot.llm.groq_client import GroqLLMService
from robot.tts.piper_tts import PiperTTS
from robot.core.dialog_manager import DialogManager
from robot.vision.emotion_service import vision_service
from robot.ui.server import app

async def main():
    print("Starting Autism Companion Robot...")
    
    # 1. Initialize all asynchronous services
    vad = SileroVAD()
    stt = DeepgramSTTService()
    llm = GroqLLMService()
    tts = PiperTTS()
    dialog = DialogManager()
    
    # 2. Connect to external APIs
    await stt.connect()
    
    # 3. Start hardware inputs
    await audio_manager.start_recording()
    await vision_service.start()
    
    print("Robot is ready and listening.")
    
    # Run the UI server concurrently
    config = uvicorn.Config(app=app, host="0.0.0.0", port=8000, loop="asyncio")
    server = uvicorn.Server(config)
    await server.serve()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nShutting down...")
        audio_manager.stop_recording()
        vision_service.stop()
