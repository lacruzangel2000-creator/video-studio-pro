#!/usr/bin/env python3
import argparse
import json
import re
from pathlib import Path
from typing import Any

# Captions export format compatible with @remotion/captions Caption[]:
# { text, startMs, endMs, timestampMs, confidence } + highlight:boolean (extra field)

DEFAULT_MODEL = "small"
DEFAULT_LANGUAGE = "es"


def ms(value_seconds: float | int | None) -> int | None:
    if value_seconds is None:
        return None
    return int(round(float(value_seconds) * 1000))


def load_script_text(script_path: Path) -> str:
    text = script_path.read_text(encoding="utf-8")
    # Normalize whitespace but keep words/punctuation
    return " ".join(text.replace("\r", "\n").split()).strip()


def normalize_token(token: str) -> str:
    # Lowercase and strip punctuation for highlight matching
    return re.sub(r"[^\wáéíóúüñÁÉÍÓÚÜÑ]+", "", token, flags=re.UNICODE).lower()


def collect_highlight_words(script_text: str) -> set[str]:
    """
    Optional markup support:
    - [[palabra]]  -> highlight
    - **palabra**  -> highlight
    If no markup is present, returns empty set (all highlight=false).
    """
    marked = set()
    for m in re.finditer(r"\[\[([^\]]+)\]\]|\*\*([^*]+)\*\*", script_text):
        raw = (m.group(1) or m.group(2) or "").strip()
        for tok in raw.split():
            n = normalize_token(tok)
            if n:
                marked.add(n)
    return marked


def extract_words(result: Any) -> list[dict]:
    """Extract word dicts from stable-ts result across versions."""
    words: list[dict] = []

    # stable_whisper WhisperResult object
    if hasattr(result, "segments"):
        segments = getattr(result, "segments")
        for seg in segments:
            seg_words = getattr(seg, "words", None)
            if seg_words is None and isinstance(seg, dict):
                seg_words = seg.get("words")
            if not seg_words:
                # fallback to segment-level timing
                text = getattr(seg, "text", None) if not isinstance(seg, dict) else seg.get("text")
                start = getattr(seg, "start", None) if not isinstance(seg, dict) else seg.get("start")
                end = getattr(seg, "end", None) if not isinstance(seg, dict) else seg.get("end")
                if text:
                    words.append({"word": str(text).strip(), "start": start, "end": end, "probability": None})
                continue
            for w in seg_words:
                if isinstance(w, dict):
                    words.append({
                        "word": w.get("word", w.get("text", "")),
                        "start": w.get("start"),
                        "end": w.get("end"),
                        "probability": w.get("probability", w.get("confidence")),
                    })
                else:
                    words.append({
                        "word": getattr(w, "word", getattr(w, "text", "")),
                        "start": getattr(w, "start", None),
                        "end": getattr(w, "end", None),
                        "probability": getattr(w, "probability", getattr(w, "confidence", None)),
                    })
        return words

    # dict result
    if isinstance(result, dict):
        for seg in result.get("segments", []):
            seg_words = seg.get("words") or []
            if not seg_words:
                txt = (seg.get("text") or "").strip()
                if txt:
                    words.append({"word": txt, "start": seg.get("start"), "end": seg.get("end"), "probability": None})
                continue
            for w in seg_words:
                words.append({
                    "word": w.get("word", w.get("text", "")),
                    "start": w.get("start"),
                    "end": w.get("end"),
                    "probability": w.get("probability", w.get("confidence")),
                })
        return words

    # list fallback
    if isinstance(result, list):
        for item in result:
            if isinstance(item, dict):
                words.append({
                    "word": item.get("word", item.get("text", "")),
                    "start": item.get("start"),
                    "end": item.get("end"),
                    "probability": item.get("probability", item.get("confidence")),
                })
    return words


def to_caption_items(words: list[dict], highlight_words: set[str]) -> list[dict]:
    """Convert aligned words into strictly ordered, contiguous caption items.

    Rules:
      - start times are strictly increasing
      - endMs never overlaps the next word
      - small gaps are closed so word-by-word captions never blink/freeze
      - the renderer still applies `currentMs >= startMs && currentMs < endMs`
      - keep "%" attached to its number and keep compound numbers together
      - last word stays visible >= 400ms
    """
    captions: list[dict] = []
    last_start = -1
    for w in words:
        raw_text = str(w.get("word", "")).strip()
        if not raw_text:
            continue
        start = ms(w.get("start"))
        end = ms(w.get("end"))
        if start is None:
            start = max(0, last_start + 80)
        start = int(max(0, start))
        if start <= last_start:
            start = last_start + 30
        if end is None:
            end = start + max(120, min(420, 60 * max(1, len(raw_text))))
        end = int(max(end, start + 40))
        token_norm = normalize_token(raw_text)
        highlight = token_norm in highlight_words if highlight_words else False
        conf = w.get("probability")
        captions.append({
            "text": raw_text,
            "startMs": start,
            "endMs": end,
            "timestampMs": start,  # @remotion/captions accepts timestampMs or startMs; include both
            "confidence": float(conf) if conf is not None else None,
            "highlight": bool(highlight),
        })
        last_start = start

    # Merge percent symbol into previous number token, and merge compound numbers.
    number_words = {"dos","tres","cuatro","cinco","seis","siete","ocho","nueve","diez","once","doce","trece","catorce","quince","veinte","treinta","cuarenta","cincuenta","sesenta","setenta","ochenta","noventa","cien","ciento","cientos","mil","millones","millon"}
    merged: list[dict] = []
    i = 0
    while i < len(captions):
        c = captions[i]
        txt = c["text"].strip()
        norm = normalize_token(txt)
        if merged and (txt == "%" or norm == "%"):
            prev = merged[-1]
            if re.search(r"\d", normalize_token(prev["text"])):
                prev["text"] = prev["text"].rstrip() + " %"
                prev["endMs"] = max(prev["endMs"], c["endMs"])
                i += 1
                continue
        if merged:
            a = normalize_token(merged[-1]["text"])
            b = norm
            if a in number_words and b in {"mil","millones","millon","cientos"}:
                merged[-1]["text"] = merged[-1]["text"].rstrip() + " " + txt
                merged[-1]["endMs"] = max(merged[-1]["endMs"], c["endMs"])
                i += 1
                continue
        merged.append(c)
        i += 1
    captions = merged

    # Close gaps / clamp overlaps so every caption lives until the next word starts.
    for i, c in enumerate(captions):
        st = int(c["startMs"])
        en = int(c["endMs"])
        if i + 1 < len(captions):
            nxt_start = int(captions[i + 1]["startMs"])
            if en > nxt_start:
                en = nxt_start if nxt_start > st else st + 1
            elif nxt_start - en <= 650:
                en = nxt_start
        else:
            en = max(en, st + 400)
        if en <= st:
            en = st + 40
        c["startMs"] = st
        c["endMs"] = en
        c["timestampMs"] = st

    # Last word visible at least 400ms (pull previous end back a bit if needed).
    if len(captions) >= 2:
        last = captions[-1]
        if last["endMs"] - last["startMs"] < 400:
            need = 400 - (last["endMs"] - last["startMs"])
            prev = captions[-2]
            take = min(need, max(0, (prev["endMs"] - prev["startMs"]) - 120))
            prev["endMs"] -= take
            last["startMs"] = prev["endMs"]
            if last["endMs"] - last["startMs"] < 400:
                last["endMs"] = last["startMs"] + 400

    if captions:
        captions[0]["text"] = captions[0]["text"].lstrip()
    return captions


def main() -> None:
    parser = argparse.ArgumentParser(description="Align script to audio with stable-ts and export Remotion Caption[] JSON.")
    parser.add_argument("--audio", required=True, help="Input audio path (wav/mp3)")
    parser.add_argument("--script", required=True, help="Script text file to align (Spanish)")
    parser.add_argument("--out", default="output/captions.json", help="Output captions JSON path")
    parser.add_argument("--model", default=DEFAULT_MODEL, help="Whisper model for stable-ts (default: small)")
    parser.add_argument("--language", default=DEFAULT_LANGUAGE, help="Language code (default: es)")
    parser.add_argument("--device", default="cpu", help="Device for inference (default: cpu)")
    args = parser.parse_args()

    audio_path = Path(args.audio)
    script_path = Path(args.script)
    out_path = Path(args.out)
    if not audio_path.exists():
        raise SystemExit(f"Audio not found: {audio_path}")
    if not script_path.exists():
        raise SystemExit(f"Script not found: {script_path}")

    script_text = load_script_text(script_path)
    if not script_text:
        raise SystemExit("Script is empty")
    highlight_words = collect_highlight_words(script_text)

    print(f"[align] loading stable-ts model={args.model} device={args.device}")
    import stable_whisper

    model = stable_whisper.load_model(args.model, device=args.device)
    # Force alignment to the provided script (word-level timestamps)
    result = model.align(str(audio_path), script_text, language=args.language, original_split=True)

    # Prefer JSON with word timestamps if available
    words: list[dict] = []
    if hasattr(result, "to_dict"):
        try:
            words = extract_words(result.to_dict())
        except Exception:
            words = []
    if not words:
        words = extract_words(result)

    captions = to_caption_items(words, highlight_words)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "format": "remotion-captions-caption-array-v1",
        "language": args.language,
        "model": args.model,
        "audio": str(audio_path),
        "script": str(script_path),
        "count": len(captions),
        "captions": captions,
    }
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[align] wrote {out_path} ({len(captions)} words)")
    if captions:
        print(f"[align] first={captions[0]['startMs']}ms last_end={captions[-1]['endMs']}ms")


if __name__ == "__main__":
    main()
