#!/usr/bin/env python3
import argparse
import json
import math
import os
import re
import subprocess
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

# Optional deps imported lazily/softly
try:
    import yt_dlp  # type: ignore
except Exception:  # pragma: no cover
    yt_dlp = None


STOPWORDS = {
    "the","a","an","and","or","to","of","in","on","for","with","is","are","was","were","this","that","it","you","your",
    "el","la","los","las","un","una","unos","unas","y","o","de","del","en","para","con","por","que","qué","como","cómo",
    "su","sus","es","son","fue","fueron","este","esta","esto","estos","estas","al","lo","se","tu","tus","mi","mis","más",
    "ya","no","si","sí","video","shorts","short","oficial","canal"
}


def run(cmd: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)


def is_url(s: str) -> bool:
    try:
        p = urlparse(s)
        return p.scheme in {"http", "https"} and bool(p.netloc)
    except Exception:
        return False


def safe_int(v: Any, default: int = 0) -> int:
    try:
        if v is None:
            return default
        return int(v)
    except Exception:
        return default


def normalize_text(s: str) -> str:
    s = s.lower()
    s = re.sub(r"https?://\S+", " ", s)
    s = re.sub(r"[^0-9a-záéíóúüñ\s]", " ", s, flags=re.UNICODE)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def words(s: str) -> list[str]:
    out = []
    for w in normalize_text(s).split():
        if len(w) < 3 or w in STOPWORDS:
            continue
        out.append(w)
    return out


def extract_hashtags(text: str) -> list[str]:
    return [m.group(0).lower() for m in re.finditer(r"#[\wáéíóúüñ]+", text or "", flags=re.UNICODE)]


def fetch_with_ytdlp(target: str, max_videos: int = 20) -> dict[str, Any]:
    if yt_dlp is None:
        raise RuntimeError("yt-dlp is not installed in this Python environment")

    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "extract_flat": False,
        "dump_single_json": False,
        "ignoreerrors": True,
    }
    # If it's a channel URL, yt-dlp can extract entries; for single video also works.
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(target, download=False)

    entries: list[dict[str, Any]] = []
    if not info:
        return {"source": "yt-dlp", "target": target, "channel": {}, "videos": []}

    if isinstance(info, dict) and info.get("_type") == "playlist":
        raw_entries = info.get("entries") or []
        for e in raw_entries:
            if not e:
                continue
            if len(entries) >= max_videos:
                break
            entries.append(e)
        channel = {
            "id": info.get("id"),
            "title": info.get("title") or info.get("channel") or info.get("uploader"),
            "url": info.get("webpage_url") or target,
            "uploader": info.get("uploader"),
            "description": info.get("description") or "",
        }
    else:
        # single video
        entries = [info]
        channel = {
            "id": info.get("channel_id"),
            "title": info.get("channel") or info.get("uploader"),
            "url": info.get("channel_url") or info.get("uploader_url") or "",
            "uploader": info.get("uploader"),
            "description": "",
        }

    videos = []
    for e in entries:
        if not isinstance(e, dict):
            continue
        title = e.get("title") or ""
        desc = e.get("description") or ""
        duration = safe_int(e.get("duration"), 0)
        view_count = safe_int(e.get("view_count"), 0)
        like_count = safe_int(e.get("like_count"), 0)
        comment_count = safe_int(e.get("comment_count"), 0)
        upload_date = e.get("upload_date")
        url = e.get("webpage_url") or e.get("url") or ""
        vid = {
            "id": e.get("id"),
            "title": title,
            "url": url,
            "duration_sec": duration,
            "views": view_count,
            "likes": like_count,
            "comments": comment_count,
            "upload_date": upload_date,
            "description": desc[:1000],
            "hashtags": extract_hashtags((title + "\n" + desc)[:5000]),
        }
        videos.append(vid)

    # sort by views desc
    videos.sort(key=lambda x: x.get("views", 0), reverse=True)
    return {"source": "yt-dlp", "target": target, "channel": channel, "videos": videos}


def top_keywords(videos: list[dict[str, Any]], top_n: int = 12) -> list[dict[str, Any]]:
    c = Counter()
    for v in videos:
        for w in words(v.get("title", "")):
            c[w] += 2  # title weight
        for w in words(v.get("description", ""))[:80]:
            c[w] += 1
    return [{"keyword": k, "score": v} for k, v in c.most_common(top_n)]


def detect_niche(keywords: list[dict[str, Any]]) -> str:
    if not keywords:
        return "general"
    top = [k["keyword"] for k in keywords[:5]]
    return ", ".join(top[:3])


def hook_patterns(videos: list[dict[str, Any]]) -> list[dict[str, Any]]:
    patterns = Counter()
    examples: dict[str, str] = {}
    for v in videos[:15]:
        t = (v.get("title") or "").strip()
        tl = t.lower()
        label = None
        if re.search(r"\b(what happens|qué pasa|que pasa)\b", tl):
            label = "Pregunta/hipótesis (what if / qué pasa si)"
        elif re.search(r"\b(how to|cómo|como)\b", tl):
            label = "Tutorial / cómo hacer"
        elif re.search(r"\b(secret|secreto|nadie|nunca)\b", tl):
            label = "Secreto / revelación"
        elif re.search(r"^\d+|^\btop\b", tl):
            label = "Lista / ranking"
        elif "?" in t:
            label = "Pregunta directa"
        elif re.search(r"\b(vs|versus)\b", tl):
            label = "Comparación / versus"
        else:
            label = "Afirmación fuerte / dato curioso"
        patterns[label] += 1
        examples.setdefault(label, t)
    return [{"pattern": k, "count": v, "example": examples.get(k, "")} for k, v in patterns.most_common()]


def duration_stats(videos: list[dict[str, Any]]) -> dict[str, Any]:
    durs = [safe_int(v.get("duration_sec"), 0) for v in videos if safe_int(v.get("duration_sec"), 0) > 0]
    if not durs:
        return {"count": 0}
    durs_sorted = sorted(durs)
    mid = len(durs_sorted) // 2
    median = durs_sorted[mid] if len(durs_sorted) % 2 else (durs_sorted[mid - 1] + durs_sorted[mid]) / 2
    avg = sum(durs) / len(durs)
    # best by views (top 5)
    top = sorted([v for v in videos if safe_int(v.get("duration_sec"), 0) > 0], key=lambda x: x.get("views", 0), reverse=True)[:5]
    top_avg = (sum(safe_int(v.get("duration_sec"), 0) for v in top) / len(top)) if top else avg
    return {
        "count": len(durs),
        "min_sec": min(durs),
        "max_sec": max(durs),
        "avg_sec": round(avg, 1),
        "median_sec": round(median, 1),
        "top_videos_avg_sec": round(top_avg, 1),
        "recommended_target_sec": int(round(top_avg if top_avg > 0 else median)),
    }


def estimate_wpm_from_hook(title: str) -> float:
    # Heuristic proxy: short punchy hooks tend to map to 150-180 wpm delivery.
    wc = len(words(title)) + 1
    if wc <= 6:
        return 165.0
    if wc <= 10:
        return 150.0
    return 135.0


def build_recommendations(niche: str, keywords: list[dict[str, Any]], videos: list[dict[str, Any]], hook_pats: list[dict[str, Any]]) -> list[dict[str, Any]]:
    top = [k["keyword"] for k in keywords[:8]] or ["historia", "misterio", "secreto"]
    best_pattern = hook_pats[0]["pattern"] if hook_pats else "Pregunta directa"
    base_angles = [
        "El secreto oculto de {k}",
        "Qué pasaría si {k} desapareciera mañana",
        "La verdad sobre {k} en 40 segundos",
        "3 errores que nadie te cuenta sobre {k}",
        "{k}: el dato que cambia todo"
    ]
    ideas = []
    for i, k in enumerate(top[:5]):
        angle = base_angles[i % len(base_angles)].format(k=k)
        ideas.append({
            "rank": i + 1,
            "idea": angle,
            "hook_sugerido": f"¿Sabías esto sobre {k}? ({best_pattern.lower()})",
            "formato": "vertical 9:16, 30-45s, ritmo rápido",
            "por_que_puede_funcionar": f"Usa el tema fuerte '{k}' detectado en el canal y un hook tipo {best_pattern.lower()}.",
        })
    return ideas


def maybe_fetch_transcript_text(video_url: str) -> str | None:
    """Optional: use mcp-youtube-transcript server module logic not required; fallback to yt-dlp subtitles."""
    # Minimal fallback: try yt-dlp auto captions metadata presence (not full transcript parsing).
    return None


def build_report(data: dict[str, Any]) -> dict[str, Any]:
    videos = data.get("videos", [])
    keywords = top_keywords(videos)
    niche = detect_niche(keywords)
    hooks = hook_patterns(videos)
    durations = duration_stats(videos)
    # aggregate hashtags
    tag_counter = Counter()
    for v in videos:
        for t in v.get("hashtags", []):
            tag_counter[t] += 1
    titles = [v.get("title", "") for v in videos[:10] if v.get("title")]
    hook_examples = titles[:5]
    avg_wpm_proxy = round(sum(estimate_wpm_from_hook(t) for t in titles[:5]) / max(1, min(5, len(titles))), 1) if titles else 150.0

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source": data.get("source"),
        "target": data.get("target"),
        "channel": data.get("channel", {}),
        "summary": {
            "videos_analyzed": len(videos),
            "nicho_principal": niche,
            "temas_que_mas_vistas_sacan": keywords[:10],
            "ganchos_detectados": hooks,
            "duracion_optima": durations,
            "ritmo_palabras_por_minuto_estimado": {
                "wpm": avg_wpm_proxy,
                "metodo": "heurística basada en longitud de hooks/títulos top (proxy). Para precisión real, medir contra narración/trascripción.",
            },
            "top_videos": [
                {
                    "title": v.get("title"),
                    "views": v.get("views"),
                    "duration_sec": v.get("duration_sec"),
                    "url": v.get("url"),
                }
                for v in videos[:10]
            ],
            "hashtags_frecuentes": [{"tag": k, "count": v} for k, v in tag_counter.most_common(10)],
            "hooks_ejemplo": hook_examples,
        },
        "ideas_recomendadas_alto_potencial": build_recommendations(niche, keywords, videos, hooks),
        "notes": [
            "Análisis basado en metadatos públicos (yt-dlp).",
            "Para TikTok con enriquecimiento por API, configurar HASDATA_API_KEY o APIFY_TOKEN en .env.",
        ],
    }
    return report


def render_markdown(report: dict[str, Any]) -> str:
    s = report["summary"]
    lines = []
    ch = report.get("channel", {})
    lines.append(f"# Reporte de canal/video")
    lines.append("")
    lines.append(f"- Target: {report.get('target')}")
    lines.append(f"- Canal: {ch.get('title') or ch.get('uploader') or 'N/D'}")
    lines.append(f"- Videos analizados: {s.get('videos_analyzed', 0)}")
    lines.append(f"- Nicho principal (proxy): **{s.get('nicho_principal','N/D')}**")
    d = s.get("duracion_optima", {})
    if d:
        lines.append(f"- Duración óptima recomendada: **{d.get('recommended_target_sec','N/D')} s** (top avg {d.get('top_videos_avg_sec','N/D')} s)")
    lines.append(f"- Ritmo estimado: **{s.get('ritmo_palabras_por_minuto_estimado',{}).get('wpm','N/D')} wpm**")
    lines.append("")
    lines.append("## Temas que más traccionan (keywords)")
    for k in s.get("temas_que_mas_vistas_sacan", [])[:10]:
        lines.append(f"- {k['keyword']} ({k['score']})")
    lines.append("")
    lines.append("## Ganchos detectados")
    for h in s.get("ganchos_detectados", [])[:8]:
        ex = (h.get('example') or '').replace('\n',' ')[:100]
        lines.append(f"- {h['pattern']}: {h['count']} (ej: {ex})")
    lines.append("")
    lines.append("## 5 ideas recomendadas")
    for idea in report.get("ideas_recomendadas_alto_potencial", []):
        lines.append(f"- {idea['rank']}. {idea['idea']} — Hook: {idea['hook_sugerido']}")
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze a YouTube/TikTok channel or video URL and generate a viral-content report.")
    parser.add_argument("target", help="Channel/video URL (or URL).")
    parser.add_argument("--max-videos", type=int, default=20)
    parser.add_argument("--out", default="output/report.json")
    parser.add_argument("--md-out", default="output/report.md")
    args = parser.parse_args()

    target = args.target.strip()
    if not is_url(target):
        raise SystemExit("Provide a valid URL (YouTube or TikTok channel/video).")

    data = fetch_with_ytdlp(target, max_videos=args.max_videos)
    report = build_report(data)

    out = Path(args.out)
    md_out = Path(args.md_out)
    out.parent.mkdir(parents=True, exist_ok=True)
    md_out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    md_out.write_text(render_markdown(report), encoding="utf-8")
    print(f"[analyzer] wrote {out}")
    print(f"[analyzer] wrote {md_out}")
    print(json.dumps({"nicho_principal": report["summary"]["nicho_principal"], "videos_analyzed": report["summary"]["videos_analyzed"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
