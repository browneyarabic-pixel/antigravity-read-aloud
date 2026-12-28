"""Read Antigravity replies aloud on Windows using edge-tts."""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

STATE_DIR = Path(tempfile.gettempdir()) / "antigravity_tts"
PID_FILE = STATE_DIR / "player.pid"
AUDIO_FILE = STATE_DIR / "reply.mp3"
DEFAULT_AR_VOICE = "ar-SA-ZariyahNeural"
DEFAULT_EN_VOICE = "en-US-AriaNeural"
BRAIN_DIR = Path.home() / ".gemini" / "antigravity" / "brain"


def stop_playback() -> bool:
    """Stop any active background playback process."""
    if not PID_FILE.exists():
        return False
    try:
        pid = int(PID_FILE.read_text(encoding="utf-8").strip())
    except (ValueError, OSError):
        PID_FILE.unlink(missing_ok=True)
        return False

    PID_FILE.unlink(missing_ok=True)
    result = subprocess.run(
        ["taskkill", "/PID", str(pid), "/T", "/F"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )
    return result.returncode == 0


def find_latest_transcript() -> Path | None:
    """Locate the most recently updated Antigravity transcript.jsonl."""
    if not BRAIN_DIR.exists():
        return None
    candidates = list(BRAIN_DIR.glob("*/.system_generated/logs/transcript.jsonl"))
    if not candidates:
        return None
    return max(candidates, key=lambda p: p.stat().st_mtime)


def read_full_line(transcript_path: Path, line_index: int) -> str | None:
    """Read a specific 0-based line from transcript_full.jsonl if available."""
    full_path = transcript_path.with_name("transcript_full.jsonl")
    if not full_path.exists():
        return None
    try:
        with full_path.open("r", encoding="utf-8") as fh:
            for idx, line in enumerate(fh):
                if idx == line_index:
                    obj = json.loads(line)
                    content = obj.get("content")
                    return content if isinstance(content, str) else None
    except (OSError, json.JSONDecodeError):
        return None
    return None


def extract_last_reply(transcript_path: Path, skip: int = 0) -> str:
    """Extract the latest non-empty PLANNER_RESPONSE content."""
    entries: list[tuple[int, dict]] = []
    with transcript_path.open("r", encoding="utf-8") as fh:
        for idx, line in enumerate(fh):
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            if obj.get("type") == "PLANNER_RESPONSE" and isinstance(obj.get("content"), str):
                text = obj["content"].strip()
                if text:
                    entries.append((idx, obj))

    if len(entries) <= skip:
        return ""

    target_idx, target_obj = entries[-(skip + 1)]
    truncated = target_obj.get("truncated_fields") or []
    if "content" in truncated:
        full_content = read_full_line(transcript_path, target_idx)
        if full_content:
            return full_content.strip()
    return target_obj["content"].strip()


def clean_markdown(text: str) -> str:
    """Convert Markdown response text into natural speech-friendly plain text."""
    # Remove fenced code blocks so raw code symbols aren't read aloud
    text = re.sub(r"```[\s\S]*?```", " . ", text)
    # Remove HTML / custom tags
    text = re.sub(r"<[^>]+>", " ", text)
    # Replace markdown links [label](url) with label
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    # Remove bare URLs
    text = re.sub(r"https?://\S+|file:///\S+", " ", text)
    # Remove alert markers like [!NOTE]
    text = re.sub(r"\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]", "", text)
    # Remove table separator lines and pipe characters
    text = re.sub(r"^\s*\|?[\s:\-|]+\|?\s*$", " ", text, flags=re.MULTILINE)
    text = text.replace("|", " ")
    # Remove horizontal rules
    text = re.sub(r"^\s*[-*_]{3,}\s*$", " ", text, flags=re.MULTILINE)
    # Remove heading/blockquote/list prefixes
    text = re.sub(r"^\s*(#{1,6}|>+|\*|-|\+)\s+", "", text, flags=re.MULTILINE)
    # Remove inline markdown formatting symbols
    text = text.replace("**", "").replace("__", "").replace("`", "")
    text = re.sub(r"(?<!\w)[*_](?!\w)", "", text)
    # Collapse whitespace
    text = re.sub(r"\s+", " ", text).strip()
    return text


def detect_voice(text: str) -> str:
    """Choose an Arabic or English neural voice based on script composition."""
    arabic_chars = len(re.findall(r"[\u0600-\u06FF]", text))
    latin_chars = len(re.findall(r"[A-Za-z]", text))
    if arabic_chars >= max(5, int(latin_chars * 0.25)):
        return DEFAULT_AR_VOICE
    return DEFAULT_EN_VOICE


async def synthesize(text: str, voice: str, rate: str, output_path: Path) -> None:
    """Generate MP3 audio via edge-tts."""
    import edge_tts

    communicator = edge_tts.Communicate(text=text, voice=voice, rate=rate)
    await communicator.save(str(output_path))


def play_audio(audio_path: Path, foreground: bool = False) -> int:
    """Play an MP3 file on Windows using PresentationCore MediaPlayer."""
    escaped_path = str(audio_path).replace("'", "''")
    log_path = str(STATE_DIR / "play.log").replace("'", "''")
    ps_file = STATE_DIR / "play.ps1"
    ps_script = f"""$ErrorActionPreference = 'Stop'
try {{
    Add-Type -AssemblyName presentationCore
    $player = New-Object System.Windows.Media.MediaPlayer
    $player.Volume = 1.0
    $player.Open([Uri]::new('{escaped_path}'))
    $waited = 0
    while (-not $player.NaturalDuration.HasTimeSpan -and $waited -lt 100) {{
        Start-Sleep -Milliseconds 100
        $waited++
    }}
    if (-not $player.NaturalDuration.HasTimeSpan) {{
        throw 'Timed out waiting for MP3 duration.'
    }}
    $durationMs = [int]$player.NaturalDuration.TimeSpan.TotalMilliseconds
    "Started playback: ${{durationMs}}ms at $(Get-Date -Format o)" | Set-Content -Path '{log_path}' -Encoding UTF8
    $player.Play()
    Start-Sleep -Milliseconds ($durationMs + 500)
    $player.Stop()
    $player.Close()
    "Finished playback at $(Get-Date -Format o)" | Add-Content -Path '{log_path}' -Encoding UTF8
}} catch {{
    "ERROR: $_" | Set-Content -Path '{log_path}' -Encoding UTF8
    exit 1
}}
"""
    ps_file.write_text(ps_script, encoding="utf-8")

    creationflags = 0
    if not foreground and os.name == "nt":
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(
            subprocess, "CREATE_NEW_PROCESS_GROUP", 0
        )

    proc = subprocess.Popen(
        [
            "powershell.exe",
            "-NoProfile",
            "-STA",
            "-ExecutionPolicy",
            "Bypass",
            "-WindowStyle",
            "Hidden",
            "-File",
            str(ps_file),
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        stdin=subprocess.DEVNULL,
        creationflags=creationflags,
    )
    PID_FILE.write_text(str(proc.pid), encoding="utf-8")
    if foreground:
        proc.wait()
        PID_FILE.unlink(missing_ok=True)
    return proc.pid


def main() -> int:
    parser = argparse.ArgumentParser(description="Read text or latest Antigravity reply aloud via edge-tts.")
    parser.add_argument("--text", help="Direct text to speak.")
    parser.add_argument("--transcript", help="Path to transcript.jsonl.")
    parser.add_argument("--skip", type=int, default=0, help="Skip the last N assistant replies.")
    parser.add_argument("--voice", help="edge-tts voice name (auto-detected if omitted).")
    parser.add_argument("--rate", default="+0%", help="Speech rate, e.g. +10%% or -5%%.")
    parser.add_argument("--stop", action="store_true", help="Stop currently playing audio.")
    parser.add_argument("--no-play", action="store_true", help="Only synthesize MP3 without playing.")
    parser.add_argument("--foreground", action="store_true", help="Wait for playback to finish.")
    args = parser.parse_args()

    STATE_DIR.mkdir(parents=True, exist_ok=True)

    if args.stop:
        stopped = stop_playback()
        print("Stopped playback." if stopped else "No active playback found.")
        return 0

    raw_text = args.text
    if not raw_text:
        transcript = Path(args.transcript) if args.transcript else find_latest_transcript()
        if not transcript or not transcript.exists():
            print("Could not find transcript.jsonl.", file=sys.stderr)
            return 1
        raw_text = extract_last_reply(transcript, skip=args.skip)

    cleaned = clean_markdown(raw_text or "")
    if not cleaned:
        print("No readable text found.", file=sys.stderr)
        return 1

    voice = args.voice or detect_voice(cleaned)

    stop_playback()
    asyncio.run(synthesize(cleaned, voice=voice, rate=args.rate, output_path=AUDIO_FILE))

    if args.no_play:
        print(f"Synthesized with {voice} -> {AUDIO_FILE}")
        return 0

    pid = play_audio(AUDIO_FILE, foreground=args.foreground)
    print(f"Playing reply with {voice} (pid={pid}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
