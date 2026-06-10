import os

# Paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FACES_DIR = os.path.abspath(os.path.join(BASE_DIR, "..", "faces"))
MODELS_DIR = os.path.abspath(os.path.join(BASE_DIR, "..")) # where bmo.onnx is

# Audio Config
SAMPLE_RATE = 16000
CHUNK_SIZE = 512

# API Keys
from dotenv import load_dotenv
load_dotenv(os.path.join(BASE_DIR, ".env"))

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
DEEPGRAM_API_KEY = os.getenv("DEEPGRAM_API_KEY", "")

# TTS Config
PIPER_MODEL_PATH = os.path.join(MODELS_DIR, "bmo.onnx")

# UI Config
UI_PORT = 8000
