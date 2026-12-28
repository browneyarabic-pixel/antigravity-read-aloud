---
name: read-aloud
description: Read the latest Antigravity reply (or any specified text) aloud on demand using edge-tts with natural Arabic/English neural voices. Use when the user asks to read an answer aloud (e.g., "اقرأ الجواب", "اقرأ آخر رد", "اقرأ الرد صوتياً", "read aloud", "speak this") or stop reading ("أوقف القراءة", "stop reading").
---

# Read Aloud (`edge-tts`)

Reads Antigravity's latest assistant response aloud on Windows using `edge-tts` (`ar-SA-ZariyahNeural` for Arabic, `en-US-AriaNeural` for English).

## Script Location

`%USERPROFILE%\.gemini\config\skills\read-aloud\scripts\speak.py`

## Usage

1. **Read the latest reply in the current conversation:**
   Pass the current conversation's `transcript.jsonl` path (`<appDataDir>\brain\<conversation-id>\.system_generated\logs\transcript.jsonl`). Always pass `--foreground` when running via `run_command` so Antigravity keeps playback alive as a background task instead of terminating a detached child process when the command returns.

   ```powershell
   python "$env:USERPROFILE\.gemini\config\skills\read-aloud\scripts\speak.py" --transcript "<transcript_path>" --foreground
   ```

2. **Read specific text directly:**

   ```powershell
   python "$env:USERPROFILE\.gemini\config\skills\read-aloud\scripts\speak.py" --text "النص المراد قراءته" --foreground
   ```

3. **Choose a different voice or speed (optional):**
   - Arabic female (default): `ar-SA-ZariyahNeural` or `ar-EG-SalmaNeural`
   - Arabic male: `ar-SA-HamedNeural` or `ar-EG-ShakirNeural`
   - English female (default): `en-US-AriaNeural`

   ```powershell
   python "$env:USERPROFILE\.gemini\config\skills\read-aloud\scripts\speak.py" --transcript "<transcript_path>" --voice ar-SA-HamedNeural --rate "+10%" --foreground
   ```

4. **Stop playback:**

   ```powershell
   python "$env:USERPROFILE\.gemini\config\skills\read-aloud\scripts\speak.py" --stop
   ```

## Behavior

- Stops any previously playing reply before starting a new one.
- Strips Markdown formatting, URLs, HTML tags, and fenced code blocks before synthesizing speech.
- Plays audio via Windows `PresentationCore` (`MediaPlayer`) at full volume (`1.0`).
- Logs playback status and errors to `%TEMP%\antigravity_tts\play.log`.
