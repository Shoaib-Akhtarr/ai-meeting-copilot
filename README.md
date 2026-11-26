# 🎙️ AI Meeting Copilot & Stealth Audio Teleprompter

[![Python](https://img.shields.io/badge/Python-3.11%2B-blue.svg?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![Groq](https://img.shields.io/badge/Groq-Whisper%20Large%20v3-f97316.svg?style=for-the-badge&logo=lightning&logoColor=white)](https://groq.com)
[![PyAudio](https://img.shields.io/badge/WASAPI-Loopback%20Audio%20Capture-0078d4.svg?style=for-the-badge&logo=windows&logoColor=white)](https://pypi.org/project/PyAudio/)
[![UI](https://img.shields.io/badge/UI-Stealth%20Always--On--Top%20Overlay-9333ea.svg?style=for-the-badge)](stealth_ui.py)
[![License](https://img.shields.io/badge/License-MIT-green.svg?style=for-the-badge)](LICENSE)

> **A low-latency, real-time audio copilot and stealth teleprompter designed for live executive video calls. Features hardware loopback audio capture, sub-second transcription with Groq Whisper Large v3, contextual LLM talking points, and an invisible click-through desktop overlay.**

---

## 🏛️ Executive Summary

During high-stakes enterprise negotiations, technical interviews, or client strategy calls, professionals frequently encounter complex questions requiring immediate factual precision:
- Standard meeting assistants require adding a bot (e.g., "Otter Bot has joined the call"), notifying everyone and destroying discretion.
- Looking away to browse notes or search documentation breaks eye contact and destroys executive presence.

**AI Meeting Copilot** operates entirely locally and silently:
1. **Zero-Bot Stealth**: Captures incoming meeting audio via Windows WASAPI loopback without ever joining the call as a bot.
2. **Real-Time Intelligence**: Streams audio chunks to **Groq Whisper Large v3** for sub-second transcription.
3. **Teleprompter Overlay**: Projects live architectural summaries, counter-arguments, and technical facts directly onto an undetectable, transparent, click-through desktop heads-up display (HUD).

---

## 🔬 System Architecture

```mermaid
flowchart TD
    SPEAKER[Incoming Call Audio: Zoom / Teams / Meet] --> WASAPI[WASAPI Loopback Capture: PyAudio]
    MIC[Local Microphone Input] --> WASAPI
    
    subgraph AUDIO_PIPELINE [Real-Time Audio Pipeline]
        WASAPI --> VAD[Voice Activity Detection: WebRTC VAD]
        VAD --> CHUNK[Dynamic Audio Chunking: 3s Window]
        CHUNK --> GROQ_WHISPER[Groq Whisper Large v3 API: < 450ms Latency]
    end
    
    subgraph COGNITIVE_ENGINE [Real-Time Cognitive Engine]
        GROQ_WHISPER --> TRANSCRIPT[Live Transcript Buffer]
        TRANSCRIPT --> GROQ_LLM[Groq Qwen-3.8-27b Fast Reasoning]
        GROQ_LLM --> TALKING_POINTS[Concise 3-Bullet Strategic Talking Points]
    end
    
    TALKING_POINTS --> STEALTH_HUD[Stealth Desktop Overlay: Transparent & Click-Through]
```

---

## 🚀 Quickstart & Execution

```bash
git clone https://github.com/Shoaib-Akhtarr/ai-meeting-copilot.git
cd "metting assistant"

# Install dependencies
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Configure Keys
Add your Groq API key in `.env`:
```env
GROQ_API_KEY=gsk_your_groq_api_key_here
```

### Launch Stealth Teleprompter
```bash
python main.py
```

---

## ⚖️ License
Distributed under the MIT License.
