#!/usr/bin/env python3
import argparse
import json
import re
import subprocess
from pathlib import Path


def run(cmd: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Convert to WAV PCM and loudness-normalize (-14 LUFS, -1.0 dBTP).")
    parser.add_argument("--in", dest="inp", required=True, help="Input audio (mp3/wav/etc)")
    parser.add_argument("--wav-out", default="output/voice.wav", help="Intermediate WAV PCM path")
    parser.add_argument("--out", default="output/voice_norm.wav", help="Normalized WAV output path")
    parser.add_argument("--sample-rate", type=int, default=48000)
    args = parser.parse_args()

    inp = Path(args.inp)
    wav_out = Path(args.wav_out)
    out = Path(args.out)
    wav_out.parent.mkdir(parents=True, exist_ok=True)
    out.parent.mkdir(parents=True, exist_ok=True)

    # 1) Convert to WAV PCM s16le mono 48k
    cmd1 = [
        "ffmpeg", "-y", "-i", str(inp),
        "-ac", "1", "-ar", str(args.sample_rate), "-c:a", "pcm_s16le",
        str(wav_out),
    ]
    p1 = run(cmd1)
    if p1.returncode != 0:
        print(p1.stdout)
        raise SystemExit("ffmpeg convert failed")

    # 2) Loudnorm pass 1
    cmd2 = [
        "ffmpeg", "-y", "-i", str(wav_out),
        "-af", "loudnorm=I=-14:TP=-1.0:LRA=11:print_format=json",
        "-f", "null", "-",
    ]
    p2 = run(cmd2)
    if p2.returncode != 0:
        print(p2.stdout)
        raise SystemExit("ffmpeg loudnorm pass 1 failed")

    # Extract JSON block from output
    m = re.search(r"\{[\s\S]*\}\s*$", p2.stdout)
    if not m:
        # try to find last json-like block
        blocks = re.findall(r"\{[^{}]*\}", p2.stdout, flags=re.S)
        if not blocks:
            print(p2.stdout)
            raise SystemExit("Could not parse loudnorm stats")
        stats = json.loads(blocks[-1])
    else:
        stats = json.loads(m.group(0))

    needed = ["input_i", "input_tp", "input_lra", "input_thresh", "target_offset"]
    filt = (
        "loudnorm=I=-14:TP=-1.0:LRA=11:"
        f"measured_I={stats['input_i']}:"
        f"measured_TP={stats['input_tp']}:"
        f"measured_LRA={stats['input_lra']}:"
        f"measured_thresh={stats['input_thresh']}:"
        f"offset={stats['target_offset']}:"
        "linear=true:print_format=summary"
    )

    # 3) Loudnorm pass 2
    cmd3 = [
        "ffmpeg", "-y", "-i", str(wav_out),
        "-af", filt,
        "-ac", "1", "-ar", str(args.sample_rate), "-c:a", "pcm_s16le",
        str(out),
    ]
    p3 = run(cmd3)
    if p3.returncode != 0:
        print(p3.stdout)
        raise SystemExit("ffmpeg loudnorm pass 2 failed")

    print(f"[normalize] wav={wav_out}")
    print(f"[normalize] normalized={out}")


if __name__ == "__main__":
    main()
