# Stealth Meeting & Interview AI Copilot 🛡️

A real-time AI assistant that listens to incoming audio from your video calls (Zoom, Google Meet, Microsoft Teams, Discord, etc.), transcribes the interviewer's question using Groq Whisper, and generates real-time teleprompter answers using Groq LLM — all while remaining **100% invisible to screen-sharing and screen recordings**.

---

## What's New

1. **Frosted Glass UI & Crisp Black Text**:
   - Modern semi-transparent frosted acrylic glass container (`alpha = 0.94` adjustable).
   - High-contrast **crisp black typography (`#000000`)** for instant readability.

2. **Pre-Meeting Ground Truth Data Feed**:
   - On startup, the assistant asks for your meeting briefing text.
   - Paste your resume summary, job description, client details, or key talking points.
   - Includes one-click quick presets (`Tech Interview`, `Business / Client Call`).
   - Groq embeds this ground truth into every answer, making every talking point accurately reflect your real experience.

3. **"Start Meeting" Button & Automatic Software Detection**:
   - Press **"🚀 START MEETING"** to lock in your notes and start listening.
   - Automatically detects which call software is running on your system (e.g. `Zoom`, `Microsoft Teams`, `Google Meet (Chrome / Edge / Firefox)`, `Discord`, or `System Audio`).
   - Displays the detected active software in a live status badge.
   - Allows switching back anytime via `📝 Edit Notes` during breaks.

---

## Quick Launch

Double-click **`run.bat`** or run:

```bash
python main.py
```
