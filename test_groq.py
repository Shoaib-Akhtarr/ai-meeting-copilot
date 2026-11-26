import io
import wave
import numpy as np
from config import GROQ_API_KEY
from groq_engine import GroqEngine

def test_api():
    print("[1] Testing Groq API connection...")
    engine = GroqEngine(api_key=GROQ_API_KEY)
    
    # 1. Test LLM response
    print("[2] Testing Llama 3.3 70B response generation...")
    test_question = "What is the difference between TCP and UDP?"
    reply = []
    for chunk in engine.generate_answer_stream(test_question):
        reply.append(chunk)
    print("Response generated successfully:")
    print("".join(reply)[:250] + "...\n")

    # 2. Test Conversation Memory
    print("[3] Testing memory buffer...")
    assert len(engine.memory.history) == 2, "Memory should have 1 question and 1 reply"
    print("Memory working perfectly!")

    # 3. Test Whisper STT with synthetic tone
    print("[4] Testing Groq Whisper API with a short audio wav...")
    # Generate 1.5 seconds of silence/tone
    sr = 16000
    duration = 1.5
    t = np.linspace(0, duration, int(sr * duration), False)
    tone = (np.sin(2 * np.pi * 440 * t) * 32767 * 0.1).astype(np.int16)
    
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(tone.tobytes())
    
    transcript = engine.transcribe_audio_bytes(buf.getvalue())
    print(f"Whisper transcription result (tone): '{transcript}'")
    print("ALL GROQ ENGINE TESTS PASSED!")

if __name__ == "__main__":
    test_api()
