import io
from typing import Generator, List, Dict
from groq import Groq
from config import GROQ_API_KEY, GROQ_WHISPER_MODEL, GROQ_LLM_MODEL


class ConversationMemory:
    """Lightweight sliding-window conversation memory with pre-meeting briefing context."""
    def __init__(self, max_turns: int = 6):
        self.max_turns = max_turns
        self.pre_meeting_context: str = ""
        self.history: List[Dict[str, str]] = []

    def set_pre_meeting_context(self, context_text: str):
        self.pre_meeting_context = (context_text or "").strip()

    def add(self, role: str, content: str):
        self.history.append({"role": role, "content": content})
        if len(self.history) > self.max_turns * 2:
            self.history = self.history[-(self.max_turns * 2):]

    def get_messages(self, current_question: str) -> List[Dict[str, str]]:
        context_block = ""
        if self.pre_meeting_context:
            context_block = (
                "\n--- PRE-MEETING GROUND TRUTH & CANDIDATE NOTES ---\n"
                f"{self.pre_meeting_context}\n"
                "--------------------------------------------------\n"
            )

        system_prompt = {
            "role": "system",
            "content": (
                "You are an elite, confidential real-time meeting and technical interview co-pilot.\n"
                "The user is in a live call/interview. The caller just spoke or asked the question below.\n"
                f"{context_block}\n"
                "CRITICAL RULES - STRICT ENFORCEMENT:\n"
                "1. RELATE AND DEDUCE THE QUESTION:\n"
                "   The raw speech input may contain echo, reverb, accents, or phonetic errors (e.g. 'cash' instead of 'cache', 'sequel' instead of 'SQL').\n"
                "   Deduce the true, professional question the interviewer intended to ask.\n\n"
                "2. PROVIDE EXACTLY ONE SINGLE DEFINITIVE ANSWER (NEVER MULTIPLE):\n"
                "   - Do NOT provide multiple options, alternatives, lists, or conflicting bullets.\n"
                "   - Provide ONE unified, polished, articulate, professional answer spoken in the first person ('I' / 'In my experience').\n"
                "   - Speak directly as the candidate/professional with executive-level authority, ready to recite word-for-word.\n"
                "   - The answer must be 2 to 4 concise, high-impact sentences covering the direct solution, the technical rationale/best practice, and the reliability/business impact.\n"
                "   - Never output meta chatter like 'Here is your answer', 'Option 1', or 'As an AI'.\n\n"
                "REQUIRED OUTPUT FORMAT:\n"
                "Line 1 MUST ALWAYS BE:\n"
                "🎯 INTENDED QUESTION: [Clean, coherent question deduced from the voice input]\n\n"
                "Line 2 MUST ALWAYS BE:\n"
                "💬 PROFESSIONAL ANSWER: [The single definitive answer to recite word-for-word]"
            )
        }
        messages = [system_prompt]
        messages.extend(self.history)
        messages.append({"role": "user", "content": f"Voice heard from call: {current_question}"})
        return messages

    def clear(self):
        self.history.clear()


class GroqEngine:
    def __init__(self, api_key: str = GROQ_API_KEY):
        self.api_key = api_key
        self.client = Groq(api_key=self.api_key) if self.api_key else None
        self.memory = ConversationMemory(max_turns=6)

    def set_api_key(self, api_key: str):
        self.api_key = api_key
        self.client = Groq(api_key=self.api_key)

    def set_pre_meeting_context(self, context_text: str):
        self.memory.set_pre_meeting_context(context_text)

    def _get_whisper_prompt(self) -> str:
        """Condition Whisper on domain keywords to prevent phonetic scattering."""
        base_prompt = (
            "Technical interview, system design, software engineering meeting. "
            "Keywords: API, microservices, architecture, database, cache, query, "
            "indexing, latency, throughput, scale, deployment, framework, pipeline, "
            "PostgreSQL, Redis, Docker, Kubernetes, AWS, Python, frontend, backend. "
        )
        if self.memory.pre_meeting_context:
            base_prompt += f"Context: {self.memory.pre_meeting_context[:250]}"
        return base_prompt

    def transcribe_audio_bytes(self, wav_bytes: bytes) -> str:
        """Transcribe in-memory WAV audio bytes using Groq Whisper with prompt conditioning."""
        if not self.client:
            raise ValueError("Groq API key not set.")
        
        file_obj = ("audio.wav", wav_bytes, "audio/wav")
        response = self.client.audio.transcriptions.create(
            file=file_obj,
            model=GROQ_WHISPER_MODEL,
            prompt=self._get_whisper_prompt(),
            response_format="text",
            temperature=0.0
        )
        return response.strip() if isinstance(response, str) else response.text.strip()

    def generate_answer_stream(self, question: str) -> Generator[str, None, None]:
        """Stream single definitive answer tokens from Groq LLM."""
        if not self.client:
            raise ValueError("Groq API key not set.")
        
        messages = self.memory.get_messages(question)
        response_stream = self.client.chat.completions.create(
            model=GROQ_LLM_MODEL,
            messages=messages,
            temperature=0.2,  # Low temperature guarantees a single, decisive, authoritative answer
            max_tokens=450,
            stream=True
        )

        full_reply = []
        for chunk in response_stream:
            content = chunk.choices[0].delta.content or ""
            if content:
                full_reply.append(content)
                yield content

        # Save the single definitive answer to memory
        complete_text = "".join(full_reply).strip()
        if complete_text:
            self.memory.add("user", question)
            self.memory.add("assistant", complete_text)
