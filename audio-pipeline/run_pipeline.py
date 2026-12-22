#!/usr/bin/env python3
import argparse
import os
import subprocess
import sys
from pathlib import Path

DEFAULT_VOICE = "es-MX-JorgeNeural"
DEFAULT_MODEL = "small"
DEFAULT_LANG = "es"


def run(cmd: list[str], cwd: Path | None = None) -> None:
    print("+", " ".join(cmd))
    p = subprocess.run(cmd, cwd=str(cwd) if cwd else None)
    if p.returncode != 0:
        raise SystemExit(p.returncode)


def main() -> None:
    parser = argparse.ArgumentParser(description="TTS + normalize + align captions pipeline (Spanish).")
    parser.add_argument("--script", required=True, help="Path to guion.txt")
    parser.add_argument("--voice", default=os.getenv("TTS_VOICE", DEFAULT_VOICE))
    parser.add_argument("--model", default=os.getenv("ALIGN_MODEL", DEFAULT_MODEL))
    parser.add_argument("--language", default=os.getenv("ALIGN_LANGUAGE", DEFAULT_LANG))
    parser.add_argument("--outdir", default="output")
    parser.add_argument("--rate", default=os.getenv("TTS_RATE", "+0%"))
    parser.add_argument("--pitch", default=os.getenv("TTS_PITCH", "+0Hz"))
    args = parser.parse_args()

    here = Path(__file__).resolve().parent
    outdir = (here / args.outdir).resolve()
    outdir.mkdir(parents=True, exist_ok=True)

    script = Path(args.script).resolve()
    voice_mp3 = outdir / "voice.mp3"
    voice_wav = outdir / "voice.wav"
    voice_norm = outdir / "voice_norm.wav"
    captions = outdir / "captions.json"

    py = sys.executable
    run([py, str(here / "generate_tts.py"), "--script", str(script), "--out", str(voice_mp3), "--voice", args.voice, "--rate", args.rate, "--pitch", args.pitch], cwd=here)
    run([py, str(here / "normalize_audio.py"), "--in", str(voice_mp3), "--wav-out", str(voice_wav), "--out", str(voice_norm)], cwd=here)
    run([py, str(here / "align_captions.py"), "--audio", str(voice_norm), "--script", str(script), "--out", str(captions), "--model", args.model, "--language", args.language, "--device", "cpu"], cwd=here)

    print("\nPipeline complete:")
    print(f"  voice:    {voice_mp3}")
    print(f"  wav:      {voice_wav}")
    print(f"  norm:     {voice_norm}")
    print(f"  captions: {captions}")


if __name__ == "__main__":
    main()
