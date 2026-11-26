import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env file
env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(dotenv_path=env_path)

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

# AI Models
GROQ_WHISPER_MODEL = "whisper-large-v3-turbo"
GROQ_LLM_MODEL = "qwen/qwen3.8-27b"

# Audio Settings
SAMPLE_RATE = 16000  # Groq whisper optimal rate
CHANNELS = 1
CHUNK_SECONDS = 0.5  # Audio reading slice
VAD_SILENCE_SECONDS = 1.0  # Pause duration to consider speaker finished
MIN_SPEECH_SECONDS = 1.2   # Ignore clicks / noise shorter than this
MAX_SPEECH_SECONDS = 30.0  # Force process if someone speaks continuously

# Stealth / Display Affinity Windows Constants
# WDA_NONE = 0x00000000
# WDA_MONITOR = 0x00000001
# WDA_EXCLUDEFROMCAPTURE = 0x00000011 (Windows 10 2004+; invisible to screen capture & sharing)
WDA_EXCLUDEFROMCAPTURE = 0x00000011
