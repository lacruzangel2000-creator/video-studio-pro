#!/usr/bin/env python3
"""Generate small, royalty-free procedural SFX (whoosh / pop / ding) into video-studio/public/sfx/."""
from __future__ import annotations

import math
import random
import struct
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "video-studio" / "public" / "sfx"
OUT.mkdir(parents=True, exist_ok=True)
SR = 48000


def write_wav(name: str, samples: list[float]) -> None:
    path = OUT / name
    with wave.open(str(path), "w") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        frames = b"".join(struct.pack("<h", int(max(-1.0, min(1.0, s)) * 32000)) for s in samples)
        w.writeframes(frames)
    print("sfx:", path)


def whoosh():
    random.seed(7)
    n = int(0.38 * SR)
    raw = [random.uniform(-1, 1) for _ in range(n)]
    # moving average low-pass with time-varying window for a soft swoosh
    out = []
    for i in range(n):
        win = int(4 + 26 * math.sin(math.pi * i / n))
        a = max(0, i - win)
        seg = raw[a : i + 1]
        env = math.sin(math.pi * i / n) ** 1.6
        out.append((sum(seg) / len(seg)) * env * 2.4)
    write_wav("whoosh.wav", out)


def pop():
    n = int(0.14 * SR)
    out = []
    phase = 0.0
    for i in range(n):
        t = i / n
        freq = 520 - 300 * t
        phase += 2 * math.pi * freq / SR
        env = math.exp(-6 * t) * min(1.0, i / (0.008 * SR))
        out.append(math.sin(phase) * env * 0.8)
    write_wav("pop.wav", out)


def ding():
    n = int(0.6 * SR)
    out = []
    for i in range(n):
        t = i / SR
        env = math.exp(-5.5 * t) * min(1.0, i / (0.004 * SR))
        s = 0.55 * math.sin(2 * math.pi * 1318.5 * t) + 0.3 * math.sin(2 * math.pi * 1975.5 * t) + 0.15 * math.sin(2 * math.pi * 2637 * t)
        out.append(s * env * 0.55)
    write_wav("ding.wav", out)


if __name__ == "__main__":
    whoosh()
    pop()
    ding()
