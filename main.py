import threading
import warnings
from config import GROQ_API_KEY
from groq_engine import GroqEngine
from audio_capture import AudioLoopbackCapture
from stealth_ui import StealthUI

warnings.filterwarnings("ignore")


class MeetingAssistantApp:
    def __init__(self):
        self.groq_engine = GroqEngine(api_key=GROQ_API_KEY)
        self.audio_thread = None
        self.current_device_id = None
        self.is_processing = False
        self.is_meeting_active = False

        # Create Stealth Glass Tkinter UI with Black Text
        self.ui = StealthUI(
            on_start_meeting=self.on_start_meeting,
            on_ask_manual=self.on_manual_ask,
            on_device_selected=self.on_device_selected,
            on_clear_memory=self.on_clear_memory
        )

        # Handle window close
        self.ui.protocol("WM_DELETE_WINDOW", self.shutdown)

    def _ui_call(self, func, *args):
        """Thread-safe UI callback via Tkinter after()."""
        try:
            self.ui.after(0, func, *args)
        except Exception:
            pass

    def on_start_meeting(self, context_data: str, detected_software: str):
        """
        Triggered when user clicks 'Start Meeting':
        1. Feeds pre-meeting briefing data into AI memory.
        2. Logs detected meeting software.
        3. Starts audio loopback listener.
        """
        print(f"[Meeting Started] Software: {detected_software}")
        print(f"[Meeting Notes]: {context_data[:120]}...")

        # Feed ground truth notes into Groq engine memory
        self.groq_engine.set_pre_meeting_context(context_data)
        self.is_meeting_active = True

        # Start capturing speaker/headphone audio from call
        self._start_audio_capture()

    def _start_audio_capture(self):
        if self.audio_thread and self.audio_thread.is_alive():
            self.audio_thread.stop()

        self.audio_thread = AudioLoopbackCapture(
            on_speech_ready=self.on_speech_captured,
            on_status_change=lambda text: self._ui_call(self.ui.set_status, text),
            device_id=self.current_device_id
        )
        self.audio_thread.start()

    def on_device_selected(self, device_id: str):
        self.current_device_id = device_id if device_id else None
        if self.is_meeting_active:
            self._ui_call(self.ui.set_status, "Switching audio device...")
            threading.Thread(target=self._start_audio_capture, daemon=True).start()

    def on_clear_memory(self):
        self.groq_engine.memory.clear()

    def on_speech_captured(self, wav_bytes: bytes):
        """Triggered when loopback finishes capturing a question from call."""
        if self.is_processing or not self.is_meeting_active:
            return

        threading.Thread(
            target=self._process_speech_pipeline,
            args=(wav_bytes,),
            daemon=True
        ).start()

    def _process_speech_pipeline(self, wav_bytes: bytes):
        self.is_processing = True
        try:
            self._ui_call(self.ui.set_status, "Transcribing caller voice...", "#2563eb")
            
            # 1. Transcribe voice via Groq Whisper (~200ms)
            transcript = self.groq_engine.transcribe_audio_bytes(wav_bytes)

            cleaned = transcript.strip().strip(".").strip()
            # Filter noise, clicks, or Whisper hallucinations
            if not cleaned or len(cleaned) < 4 or cleaned.lower() in ["[music]", "[applause]", "you", "thank you"]:
                self._ui_call(self.ui.set_status, f"Live ({self.ui.detected_app_name})", "#16a34a")
                return

            print(f"[Caller Voice Heard]: {transcript}")
            self._ui_call(self.ui.show_raw_question, transcript)

            # 2. Stream single definitive professional answer from Groq LLM
            full_buffer = ""
            clean_question_found = False

            for chunk in self.groq_engine.generate_answer_stream(transcript):
                full_buffer += chunk

                if not clean_question_found and "\n" in full_buffer:
                    first_line = full_buffer.split("\n", 1)[0]
                    if "INTENDED QUESTION:" in first_line:
                        clean_q = first_line.split("INTENDED QUESTION:", 1)[1].strip().strip("*").strip()
                        self._ui_call(self.ui.update_clean_question, clean_q, transcript)
                        clean_question_found = True
                        remainder = full_buffer.split("\n", 1)[1].lstrip()
                        for prefix in ["💬 PROFESSIONAL ANSWER:", "PROFESSIONAL ANSWER:"]:
                            if remainder.startswith(prefix):
                                remainder = remainder.split(prefix, 1)[1].lstrip()
                        if remainder:
                            self._ui_call(self.ui.set_answer_text, remainder)
                        continue

                if clean_question_found:
                    # Clean any leading label artifact if it leaked into the first stream chunk
                    cleaned_chunk = chunk.replace("💬 PROFESSIONAL ANSWER:", "").replace("PROFESSIONAL ANSWER:", "")
                    self._ui_call(self.ui.append_answer_chunk, cleaned_chunk)

            if not clean_question_found:
                self._ui_call(self.ui.set_answer_text, full_buffer)

            self._ui_call(self.ui.finish_answer)

        except Exception as e:
            print(f"[Pipeline Error]: {e}")
            self._ui_call(self.ui.set_status, f"Error: {e}", "#dc2626")
        finally:
            self.is_processing = False

    def on_manual_ask(self, question: str):
        """User typed a question manually into the prompt box."""
        threading.Thread(
            target=self._process_manual_question,
            args=(question,),
            daemon=True
        ).start()

    def _process_manual_question(self, question: str):
        try:
            self._ui_call(self.ui.set_status, "Groq thinking...", "#2563eb")
            full_buffer = ""
            clean_question_found = False

            for chunk in self.groq_engine.generate_answer_stream(question):
                full_buffer += chunk

                if not clean_question_found and "\n" in full_buffer:
                    first_line = full_buffer.split("\n", 1)[0]
                    if "INTENDED QUESTION:" in first_line:
                        clean_q = first_line.split("INTENDED QUESTION:", 1)[1].strip().strip("*").strip()
                        self._ui_call(self.ui.update_clean_question, clean_q, question)
                        clean_question_found = True
                        remainder = full_buffer.split("\n", 1)[1].lstrip()
                        for prefix in ["💬 PROFESSIONAL ANSWER:", "PROFESSIONAL ANSWER:"]:
                            if remainder.startswith(prefix):
                                remainder = remainder.split(prefix, 1)[1].lstrip()
                        if remainder:
                            self._ui_call(self.ui.set_answer_text, remainder)
                        continue

                if clean_question_found:
                    cleaned_chunk = chunk.replace("💬 PROFESSIONAL ANSWER:", "").replace("PROFESSIONAL ANSWER:", "")
                    self._ui_call(self.ui.append_answer_chunk, cleaned_chunk)

            if not clean_question_found:
                self._ui_call(self.ui.set_answer_text, full_buffer)

            self._ui_call(self.ui.finish_answer)
        except Exception as e:
            print(f"[Manual Question Error]: {e}")
            self._ui_call(self.ui.set_status, f"Error: {e}", "#dc2626")

    def run(self):
        self.ui.mainloop()

    def shutdown(self):
        if self.audio_thread:
            self.audio_thread.stop()
        self.ui.destroy()


def main():
    app = MeetingAssistantApp()
    app.run()


if __name__ == "__main__":
    main()
