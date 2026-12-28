# Antigravity Read Aloud (`edge-tts`)

An on-demand **Google Antigravity** skill that reads the latest assistant reply aloud on **Windows** using natural neural voices via [`edge-tts`](https://github.com/rany2/edge-tts) — with automatic **Arabic & English** voice detection.

> **مهارة (Skill) لبرنامج Google Antigravity** لقراءة آخر رد صوتياً عند الطلب فقط على نظام **Windows** باستخدام أصوات عصبية طبيعية عبر `edge-tts`، مع اكتشاف تلقائي للغة العربية والإنجليزية.

## Features

- **On-demand playback** — only speaks when you ask (e.g. `"اقرأ آخر رد"`, `"اقرأ الجواب"`, `"read aloud"`).
- **Arabic & English auto-detection** — defaults to `ar-SA-ZariyahNeural` for Arabic and `en-US-AriaNeural` for English.
- **Markdown-aware cleanup** — strips fenced code blocks, URLs, HTML tags, and Markdown symbols for natural speech.
- **Full reply support** — automatically reads from `transcript_full.jsonl` when a message is truncated in `transcript.jsonl`.
- **Easy stop & custom voices** — supports `--stop`, `--voice`, and `--rate`.
- **No API key required** — uses free `edge-tts` neural voices.

## Requirements

- Windows 10 / 11 (uses built-in `PresentationCore` `MediaPlayer`)
- Python 3.9+
- Internet connection (for `edge-tts`)

## Installation

1. **Clone into your global Antigravity skills directory:**

   ```powershell
   git clone https://github.com/browneyarabic-pixel/antigravity-read-aloud.git "$env:USERPROFILE\.gemini\config\skills\read-aloud"
   ```

2. **Install the Python dependency:**

   ```powershell
   python -m pip install -r "$env:USERPROFILE\.gemini\config\skills\read-aloud\requirements.txt"
   ```

## Usage

In any Antigravity chat, simply ask:
- `اقرأ آخر رد` / `اقرأ الجواب` / `Read aloud`
- `اقرأ الرد بصوت رجالي` (e.g. `ar-SA-HamedNeural`)
- `أوقف القراءة` / `Stop reading`

Or run the script directly from PowerShell:

```powershell
# Speak custom text
python "$env:USERPROFILE\.gemini\config\skills\read-aloud\scripts\speak.py" --text "مرحباً بك في انتجرافيتي" --foreground

# Speak the most recent Antigravity reply
python "$env:USERPROFILE\.gemini\config\skills\read-aloud\scripts\speak.py" --foreground

# Stop active playback
python "$env:USERPROFILE\.gemini\config\skills\read-aloud\scripts\speak.py" --stop
```

## License

MIT
