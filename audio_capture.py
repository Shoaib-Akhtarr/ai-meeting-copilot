import wave
import io
import time
import threading
import numpy as np
from typing import Callable, Optional, List, Dict
import soundcard as sc
from config import (
    SAMPLE_RATE,
    CHANNELS,
    CHUNK_SECONDS,
    VAD_SILENCE_SECONDS,
    MIN_SPEECH_SECONDS,
    MAX_SPEECH_SECONDS,
)


def get_available_output_devices() -> List[Dict[str, str]]:
    """List all available audio output devices (Speakers, Headphones)."""
    devices = []
    try:
        speakers = sc.all_speakers()
        for s in speakers:
            devices.append({"name": s.name, "id": s.id})
    except Exception as e:
        print(f"Error enumerating speakers: {e}")
    return devices


class AudioLoopbackCapture(threading.Thread):
    """
    Captures speaker/headphone output using Windows WASAPI Loopback.
    Segments audio via Voice Activity Detection (VAD) and emits complete speech WAV bytes.
    """
    def __init__(
        self,
        on_speech_ready: Callable[[bytes], None],
        on_status_change: Optional[Callable[[str], None]] = None,
        device_id: Optional[str] = None,
        energy_threshold: float = 0.015
    ):
        super().__init__(daemon=True)
        self.on_speech_ready = on_speech_ready
        self.on_status_change = on_status_change
        self.device_id = device_id
        self.energy_threshold = energy_threshold
        self.running = False
        self.paused = False

    def set_threshold(self, threshold: float):
        self.energy_threshold = max(0.002, threshold)

    def set_device(self, device_id: Optional[str]):
        self.device_id = device_id

    def stop(self):
        self.running = False

    def pause(self):
        self.paused = True
        if self.on_status_change:
            self.on_status_change("Paused")

    def resume(self):
        self.paused = False
        if self.on_status_change:
            self.on_status_change("Listening...")

    def _get_loopback_mic(self):
        try:
            if self.device_id:
                speaker = sc.get_speaker(self.device_id)
            else:
                speaker = sc.default_speaker()
            
            # Request loopback microphone for this speaker/headphone
            loopback_mic = sc.get_microphone(id=str(speaker.name), include_loopback=True)
            return loopback_mic, speaker.name
        except Exception:
            # Fallback to default loopback search
            mics = sc.all_microphones(include_loopback=True)
            for m in mics:
                if m.isloopback:
                    return m, m.name
            return sc.default_microphone(), "Default Mic"

    def run(self):
        self.running = True
        loopback_mic, dev_name = self._get_loopback_mic()
        if self.on_status_change:
            self.on_status_change(f"Listening to: {dev_name}")

        chunk_frames = int(SAMPLE_RATE * CHUNK_SECONDS)
        speech_frames = []
        is_speaking = False
        silence_start_time = None
        speech_start_time = None

        try:
            with loopback_mic.recorder(samplerate=SAMPLE_RATE, channels=CHANNELS) as rec:
                while self.running:
                    if self.paused:
                        time.sleep(0.1)
                        continue

                    # Record a small audio slice
                    data = rec.record(numframes=chunk_frames)
                    # Downmix if stereo
                    if data.ndim > 1:
                        data = data.mean(axis=1)

                    # Compute RMS volume energy
                    rms = float(np.sqrt(np.mean(data**2)))

                    now = time.time()
                    if rms > self.energy_threshold:
                        # Voice/sound detected
                        if not is_speaking:
                            is_speaking = True
                            speech_start_time = now
                            speech_frames = []
                            if self.on_status_change:
                                self.on_status_change("Speaker talking...")

                        speech_frames.append(data)
                        silence_start_time = None
                    else:
                        # Below threshold (silence/quiet)
                        if is_speaking:
                            speech_frames.append(data)
                            if silence_start_time is None:
                                silence_start_time = now
                            elif (now - silence_start_time) >= VAD_SILENCE_SECONDS:
                                # Speaker stopped talking
                                duration = now - speech_start_time
                                if duration >= MIN_SPEECH_SECONDS:
                                    # Process segment
                                    self._emit_audio(speech_frames)
                                
                                # Reset state
                                is_speaking = False
                                silence_start_time = None
                                speech_frames = []
                                if self.on_status_change:
                                    self.on_status_change("Listening...")

                    # Max duration safety net
                    if is_speaking and (now - speech_start_time) >= MAX_SPEECH_SECONDS:
                        self._emit_audio(speech_frames)
                        is_speaking = False
                        silence_start_time = None
                        speech_frames = []
                        if self.on_status_change:
                            self.on_status_change("Listening...")

        except Exception as e:
            if self.on_status_change:
                self.on_status_change(f"Audio Error: {e}")
            print(f"Audio loopback error: {e}")

    def _emit_audio(self, frames_list):
        if not frames_list:
            return
        try:
            full_audio = np.concatenate(frames_list, axis=0)

            # Audio gain normalization: boost low volume & normalize echo-scattered audio
            max_val = float(np.max(np.abs(full_audio)))
            if max_val > 0.005:
                # Normalize peak to 0.92 to give Whisper crisp, clear input
                full_audio = (full_audio / max_val) * 0.92

            # Clip and convert float32 [-1.0, 1.0] to int16
            audio_int16 = (np.clip(full_audio, -1.0, 1.0) * 32767).astype(np.int16)
            
            # Encode as standard 16-bit mono PCM WAV in memory
            buffer = io.BytesIO()
            with wave.open(buffer, 'wb') as wf:
                wf.setnchannels(CHANNELS)
                wf.setsampwidth(2)  # 2 bytes = 16-bit
                wf.setframerate(SAMPLE_RATE)
                wf.writeframes(audio_int16.tobytes())
            
            wav_bytes = buffer.getvalue()
            self.on_speech_ready(wav_bytes)
        except Exception as e:
            print(f"Error encoding WAV: {e}")
