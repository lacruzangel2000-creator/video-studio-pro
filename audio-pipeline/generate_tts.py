#!/usr/bin/env python3
import argparse
import asyncio
import os
from pathlib import Path

import edge_tts

DEFAULT_VOICE = "es-MX-JorgeNeural"
ALLOWED_VOICES = {
    "es-MX-JorgeNeural",
    "es-ES-AlvaroNeural",
}


async def _generate(text: str, voice: str, out_path: Path, rate: str, pitch: str) -> None:
    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate, pitch=pitch)
    await communicate.save(str(out_path))


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Spanish TTS with edge-tts (no OpenAI TTS).")
    parser.add_argument("--script", required=True, help="Path to script/text file (UTF-8)")
    parser.add_argument("--out", default="output/voice.mp3", help="Output mp3 path")
    parser.add_argument("--voice", default=os.getenv("TTS_VOICE", DEFAULT_VOICE), help="Voice name")
    parser.add_argument("--rate", default=os.getenv("TTS_RATE", "+0%"), help="Speech rate, e.g. +5% or -5%")
    parser.add_argument("--pitch", default=os.getenv("TTS_PITCH", "+0Hz"), help="Pitch, e.g. +2Hz")
    args = parser.parse_args()

    script_path = Path(args.script)
    if not script_path.exists():
        raise SystemExit(f"Script not found: {script_path}")

    voice = args.voice.strip()
    if voice not in ALLOWED_VOICES:
        print(f"[warn] Voice '{voice}' not in known list {sorted(ALLOWED_VOICES)}; trying anyway.")

    text = script_path.read_text(encoding="utf-8").strip()
    if not text:
        raise SystemExit("Script is empty")

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    print(f"[tts] voice={voice} rate={args.rate} pitch={args.pitch}")
    asyncio.run(_generate(text, voice, out_path, args.rate, args.pitch))
    print(f"[tts] wrote {out_path}")


if __name__ == "__main__":
    main()
