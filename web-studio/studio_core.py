#!/usr/bin/env python3
"""Núcleo del Director Inteligente del estudio (portable Linux / Windows).

Contiene:
 - rutas y utilidades independientes del sistema operativo
 - carga del catálogo (director_catalog.json) y de la biblioteca de guiones
 - motor de guion natural: texto manual -> LLM (API compatible OpenAI) -> Ollama -> biblioteca
 - divisor dinámico de escenas de 3 a 5 segundos (sin plantillas mad-libs)
 - selector de técnicas (máx. 1 base + 1-2 apoyos puntuales por video)
 - palabras clave reales, overlays SOLO con datos literales y prompts visuales
"""
from __future__ import annotations

import json
import math
import os
import re
import urllib.parse
import unicodedata
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
CATALOG_PATH = ROOT / "director_catalog.json"
LIBRARY_PATH = ROOT / "script_library.json"

# ---------------------------------------------------------------------------
# Stopwords: artículos, conectores y palabras vacías que NUNCA se resaltan
# ---------------------------------------------------------------------------
STOPWORDS = set(
    """
    a al algo algun alguna algunas alguno algunos ante antes aqui asi aun aunque cada como con contra cual cuales
    cuando de del desde donde durante e el ella ellas ellos en entre era eran es esa esas ese eso esos esta estaba
    estaban estado estan estar estas este esto estos fue fueron ha habia habian han hasta hay la las le les lo los
    mas me mi mis mucho muchos muy no nos o os otra otras otro otros para pero poco por porque que quien quienes se
    sea sean segun ser si sin sobre solo son su sus tambien tan tanto te tiene tienen todo todos tras tu tus u un
    una unas uno unos y ya fuera gran parte casi mientras luego entonces ademas asi como
    """.split()
)

VOWELS = "aeiou"

_PRESET_VISUALS: dict[str, dict[str, Any]] = {
    "docu_3d": {
        "variants": ["piramides", "templo", "noche"],
        "prompt": "escena 3D low-poly cinematográfica estilo documental, desierto oscuro con pirámides y polvo dorado en suspensión",
        "motion": "cámara push-in lento con leve deriva lateral y partículas de polvo flotando, ritmo cinematográfico",
    },
    "roblox_3d": {
        "variants": ["campo", "arena", "torre"],
        "prompt": "escena 3D en bloques estilo videojuego Roblox, cubos con studs, colores vivos, cielo celeste y contorno azul oscuro grueso",
        "motion": "cámara con leve zoom y rebote juguetón, bloques flotando, ritmo de promo gamer",
    },
    "fruti_novela": {
        "variants": ["manzana", "platano", "grupo"],
        "prompt": "personajes de frutas 3D estilo Pixar con ojos grandes y expresiones dramáticas, cocina cálida con luz de ventana, tonos vino y rosa",
        "motion": "cámara push-in suave con leve balanceo, parpadeo y respiración de los personajes, ambiente de novela",
    },
    "caricatura_2d": {
        "variants": ["cielo", "moleculas", "pasos"],
        "prompt": "explicador 2D plano con trazo grueso, colores vivos sobre fondo crema, gráficos simples y personajes amigables",
        "motion": "animación 2D sencilla con rebotes y elementos que aparecen paso a paso, cámara fija con leve zoom",
    },
    "infografia_vector": {
        "variants": ["barras", "dona", "red"],
        "prompt": "infografía vectorial limpia estilo motion graphics, fondo azul marino con rejilla sutil, gráficos y líneas precisas en cian y ámbar",
        "motion": "barras y líneas que crecen con easing suave, cámara fija con zoom mínimo",
    },
    "ui_editorial": {
        "variants": ["tarjetas", "metricas", "movil"],
        "prompt": "tarjetas glassmorphic oscuras y cálidas estilo SaaS editorial, tipografía limpia, luz ámbar suave y sombras profundas",
        "motion": "tarjetas flotando con paralaje suave, gráficos que se dibujan, cámara fija elegante",
    },
    "faceless": {
        "variants": ["ilustracion", "broll", "codigo", "real_ui", "3d_type"],
        "prompt": "explicador faceless atmosférico con ilustración digital, océano y cielo crepuscular, iluminación cálida, estilo HyperFrames",
        "motion": "oleaje y partículas en movimiento lento, cámara con push-in suave, ritmo de explicador moderno",
    },
}

_UI_SUPPORT_RE = re.compile(
    r"\b(estudio|informe|noticia|documento|fuente|seg[uú]n|confirm[oó]|registr[oó]|inform[oó]|datos|encuesta|investigaci[oó]n|cient[ií]ficos)\b",
    re.IGNORECASE,
)
_LAUNCH_RE = re.compile(r"\b(web|sitio|app|aplicaci[oó]n|plataforma|software|lanz[oó]|lanzamiento|producto)\b", re.IGNORECASE)
_WEB_RE = re.compile(r"\b(web|sitio|app|aplicaci[oó]n|plataforma)\b", re.IGNORECASE)
_CODE_RE = re.compile(r"\b(c[oó]digo|programa|algoritmo|software|datos|inteligencia artificial)\b", re.IGNORECASE)

# ---------------------------------------------------------------------------
# Utilidades de texto
# ---------------------------------------------------------------------------

def fold(s: str) -> str:
    s = unicodedata.normalize("NFD", str(s or ""))
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    s = s.lower()
    return re.sub(r"[^a-z0-9%]+", "", s)


def strip_accents(s: str) -> str:
    return "".join(ch for ch in unicodedata.normalize("NFD", str(s or "")) if unicodedata.category(ch) != "Mn")


def has_content(s: str) -> bool:
    return bool(re.search(r"[a-zA-Z0-9%áéíóúüñÁÉÍÓÚÜÑ]", str(s or "")))


def words_of(text: str) -> list[str]:
    return re.findall(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9]+(?:[.,][0-9]+)?%?", str(text or ""))


def spoken_weight(text: str) -> int:
    """Peso aproximado de pronunciación (los números hablados pesan más)."""
    total = 0
    for w in words_of(text):
        digits = re.sub(r"\D", "", w)
        if digits:
            total += 4 if len(digits) >= 3 else 2
        else:
            total += 1
    return max(1, total)


def safe_sentence_split(text: str) -> list[str]:
    """Divide en oraciones naturales conservando la puntuación."""
    t = " ".join(str(text or "").replace("\r", " ").split()).strip()
    if not t:
        return []
    parts = re.split(r"(?<=[.!?…])\s+", t)
    out: list[str] = []
    for p in parts:
        p = p.strip()
        if not p:
            continue
        # Si una "oración" es larguísima sin puntuación, dividir por comas o palabras.
        if len(words_of(p)) > 34:
            out.extend(_split_long_text(p))
        else:
            out.append(p)
    return out


def _split_long_text(text: str, max_words: int = 18) -> list[str]:
    words = str(text).split()
    if len(words) <= max_words:
        return [text.strip()]
    # Preferir cortes en comas o conectores
    chunks: list[str] = []
    cur: list[str] = []
    for w in words:
        cur.append(w)
        low = fold(w)
        if len(cur) >= 10 and (w.endswith(",") or low in {"pero", "porque", "cuando", "aunque", "mientras", "y", "entonces"}):
            chunks.append(" ".join(cur).strip())
            cur = []
        elif len(cur) >= max_words:
            chunks.append(" ".join(cur).strip())
            cur = []
    if cur:
        chunks.append(" ".join(cur).strip())
    # unir trozos demasiado cortos con el anterior
    merged: list[str] = []
    for c in chunks:
        if merged and len(words_of(c)) < 4:
            merged[-1] = merged[-1] + " " + c
        else:
            merged.append(c)
    return merged


def split_sentences_for_scenes(text: str) -> list[str]:
    """Oraciones listas para escena; parte oraciones que durarían más de ~5 s."""
    out: list[str] = []
    for s in safe_sentence_split(text):
        w = spoken_weight(s)
        if w > 17:
            pieces = _split_long_text(s, max_words=max(8, int(round(len(words_of(s)) / 2))))
            out.extend(pieces)
        else:
            out.append(s)
    return out


def normalize_text(s: str) -> str:
    return re.sub(r"\s+", " ", strip_accents(str(s or "")).lower()).strip()


def _significant_tokens(s: str) -> set[str]:
    return {fold(w) for w in words_of(s) if fold(w) and fold(w) not in STOPWORDS and len(fold(w)) >= 3}


def tema_matches(a: str, b: str) -> bool:
    na, nb = normalize_text(a), normalize_text(b)
    if not na or not nb:
        return False
    if na == nb or na in nb or nb in na:
        return True
    ta, tb = _significant_tokens(a), _significant_tokens(b)
    if not ta or not tb:
        return False
    return len(ta & tb) / max(1, min(len(ta), len(tb))) >= 0.5


# ---------------------------------------------------------------------------
# Catálogo y biblioteca
# ---------------------------------------------------------------------------

def load_catalog() -> dict[str, Any]:
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


def load_library() -> dict[str, Any]:
    if not LIBRARY_PATH.exists():
        return {"examples": {}}
    return json.loads(LIBRARY_PATH.read_text(encoding="utf-8"))


def preset_info(preset: str) -> dict[str, Any]:
    cat = load_catalog()
    presets = cat.get("presets", {})
    return presets.get(preset) or presets.get("docu_3d") or {}


def presets_payload() -> list[dict[str, Any]]:
    cat = load_catalog()
    out = []
    for pid, p in cat.get("presets", {}).items():
        item = dict(p)
        item["id"] = pid
        out.append(item)
    return out


def technique_name(tid: str) -> str:
    cat = load_catalog()
    for t in cat.get("tecnicas", []):
        if t.get("id") == tid:
            return t.get("nombre", tid)
    return tid


def engine_status() -> dict[str, Any]:
    """Estado de los motores de guion disponibles (sin exponer claves)."""
    llm_key = _llm_key()
    llm_model = os.getenv("LLM_MODEL") or os.getenv("OPENAI_MODEL") or "gpt-4o-mini"
    ollama_model = os.getenv("OLLAMA_MODEL") or ""
    ollama_ok = False
    try:
        base = (os.getenv("OLLAMA_URL") or "http://127.0.0.1:11434").rstrip("/")
        with urllib.request.urlopen(base + "/api/tags", timeout=0.6) as r:
            data = json.loads(r.read().decode("utf-8", "ignore"))
        models = [m.get("name", "") for m in data.get("models", [])]
        if models:
            ollama_ok = True
            if not ollama_model:
                ollama_model = models[0]
    except Exception:
        ollama_ok = False
    return {
        "llm": bool(llm_key),
        "llm_model": llm_model if llm_key else None,
        "ollama": ollama_ok,
        "ollama_model": ollama_model if ollama_ok else None,
        "manual": True,
        "recomendado": "llm" if llm_key else ("ollama" if ollama_ok else "manual"),
    }


def _llm_key() -> str:
    for k in ("LLM_API_KEY", "OPENAI_API_KEY", "GROQ_API_KEY", "ANTHROPIC_API_KEY"):
        v = (os.getenv(k) or "").strip()
        if v:
            return v
    return ""


def _llm_endpoint() -> tuple[str, str]:
    """Devuelve (url_chat, modelo) para API compatible OpenAI."""
    if (os.getenv("LLM_API_KEY") or "").strip():
        base = (os.getenv("LLM_BASE_URL") or os.getenv("OPENAI_BASE_URL") or "https://api.openai.com/v1").rstrip("/")
        model = os.getenv("LLM_MODEL") or "gpt-4o-mini"
        return base + "/chat/completions", model
    if (os.getenv("OPENAI_API_KEY") or "").strip():
        base = (os.getenv("OPENAI_BASE_URL") or "https://api.openai.com/v1").rstrip("/")
        model = os.getenv("OPENAI_MODEL") or "gpt-4o-mini"
        return base + "/chat/completions", model
    if (os.getenv("GROQ_API_KEY") or "").strip():
        base = (os.getenv("GROQ_BASE_URL") or "https://api.groq.com/openai/v1").rstrip("/")
        model = os.getenv("GROQ_MODEL") or "llama-3.3-70b-versatile"
        return base + "/chat/completions", model
    return "", ""


class ScriptEngineError(Exception):
    pass


def _target_words(duracion: int) -> tuple[int, int]:
    """Rango de palabras para la duración objetivo (voz ~2.2-2.5 palabras/s)."""
    lo = int(round(duracion * 2.05))
    hi = int(round(duracion * 2.65))
    return max(8, lo), max(12, hi)


def _build_llm_prompt(tema: str, duracion: int, preset: str, p: dict[str, Any]) -> str:
    lo, hi = _target_words(duracion)
    min_n, max_n = scene_count_bounds(duracion)
    return (
        "Eres guionista y director de videos verticales en español neutro (México). Escribe un guion NATURAL, claro y correcto, "
        "sin plantillas, sin frases rotas y sin palabras de relleno. Reglas obligatorias:\n"
        f"- Tema: {tema or p.get('nombre', preset)}.\n"
        f"- Estilo visual: {p.get('descripcion', '')}\n"
        f"- Duración objetivo: {duracion} segundos narrados. Usa entre {lo} y {hi} palabras en total.\n"
        "- Estructura: gancho claro en la primera oración, luego desarrollo con datos concretos y cierre con sentido.\n"
        "- Cada oración debe poder decirse en 3 a 5 segundos (máximo ~16 palabras por oración).\n"
        f"- Analiza el tema, el contenido y el ritmo del video y decide TÚ cuántas escenas necesita: cada escena dura entre 3 y 5 segundos. "
        f"Para {duracion} s el rango posible es de {min_n} a {max_n} escenas; elige el número según el tema (no uses una cantidad fija por duración).\n"
        "- Español natural: evita 'el quien', 'cambiaron la ganando', 'el carrera' y cualquier frase agramatical.\n"
        "- No inventes sellos ni etiquetas como HOOK VIRAL, CONTEXTO, EXPLICACIÓN o CIERRE.\n"
        "- Devuelve SOLO un JSON válido con esta forma: "
        '{"titulo": "título corto", "guion": "texto completo corrido en español", "highlights": ["palabra o cifra clave", "..."], '
        '"escenas_recomendadas": 7, "motivo_escenas": "por qué ese número según el tema y el ritmo"}\n'
        "Los highlights solo pueden ser palabras clave reales, cifras o nombres propios del guion (nunca artículos ni conectores)."
    )


def _extract_json(text: str) -> dict[str, Any] | None:
    t = str(text or "").strip()
    if not t:
        return None
    t = re.sub(r"^```(?:json)?\s*", "", t)
    t = re.sub(r"\s*```$", "", t)
    try:
        obj = json.loads(t)
        return obj if isinstance(obj, dict) else None
    except Exception:
        pass
    m = re.search(r"\{[\s\S]*\}", t)
    if m:
        try:
            obj = json.loads(m.group(0))
            return obj if isinstance(obj, dict) else None
        except Exception:
            return None
    return None


def _llm_generate(tema: str, duracion: int, preset: str, p: dict[str, Any]) -> dict[str, Any] | None:
    url, model = _llm_endpoint()
    key = _llm_key()
    if not url or not key:
        return None
    prompt = _build_llm_prompt(tema, duracion, preset, p)
    # Anthropic nativo si la clave es de Anthropic y no hay base OpenAI
    if key.startswith("sk-ant-") and not (os.getenv("LLM_BASE_URL") or os.getenv("OPENAI_BASE_URL")):
        payload = {
            "model": os.getenv("LLM_MODEL") or "claude-3-5-haiku-latest",
            "max_tokens": 1200,
            "messages": [{"role": "user", "content": prompt}],
        }
        req = urllib.request.Request(
            "https://api.anthropic.com/v1/messages",
            data=json.dumps(payload).encode("utf-8"),
            headers={"content-type": "application/json", "x-api-key": key, "anthropic-version": "2023-06-01"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=45) as r:
                data = json.loads(r.read().decode("utf-8", "ignore"))
            text = "".join(b.get("text", "") for b in data.get("content", []) if isinstance(b, dict))
            obj = _extract_json(text)
            return obj if obj and obj.get("guion") else None
        except Exception:
            return None

    auth = f"Bearer {key}"
    payload = {
        "model": model,
        "temperature": 0.7,
        "messages": [
            {"role": "system", "content": "Escribes guiones naturales en español y respondes solo con JSON válido."},
            {"role": "user", "content": prompt},
        ],
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"content-type": "application/json", "authorization": auth},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=45) as r:
            data = json.loads(r.read().decode("utf-8", "ignore"))
        text = (((data.get("choices") or [{}])[0].get("message") or {}).get("content")) or ""
        obj = _extract_json(text)
        return obj if obj and obj.get("guion") else None
    except Exception:
        return None


def _ollama_generate(tema: str, duracion: int, preset: str, p: dict[str, Any]) -> dict[str, Any] | None:
    st = engine_status()
    if not st.get("ollama"):
        return None
    base = (os.getenv("OLLAMA_URL") or "http://127.0.0.1:11434").rstrip("/")
    model = os.getenv("OLLAMA_MODEL") or st.get("ollama_model") or ""
    if not model:
        return None
    prompt = _build_llm_prompt(tema, duracion, preset, p)
    payload = {"model": model, "prompt": prompt, "stream": False, "format": "json", "options": {"temperature": 0.7}}
    req = urllib.request.Request(
        base + "/api/generate",
        data=json.dumps(payload).encode("utf-8"),
        headers={"content-type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            data = json.loads(r.read().decode("utf-8", "ignore"))
        obj = _extract_json(data.get("response", ""))
        return obj if obj and obj.get("guion") else None
    except Exception:
        return None


def _load_library_example(preset: str, duracion: int) -> dict[str, Any] | None:
    lib = load_library()
    ex = ((lib.get("examples") or {}).get(preset) or {})
    entry = ex.get(str(duracion)) or ex.get(duracion)
    if isinstance(entry, list):
        entry = entry[0] if entry else None
    if not isinstance(entry, dict):
        return None
    return entry


def _lint_manual_text(text: str) -> None:
    bad = re.search(r"\b(el quien|cambiaron la ganando|el carrera|la quien)\b", text, re.IGNORECASE)
    if bad:
        raise ScriptEngineError(
            f"El texto contiene una frase rota («{bad.group(0)}»). Corrígela antes de generar el guion."
        )


def _parse_ai_scene_count(obj: dict[str, Any]) -> int | None:
    for key in ("escenas_recomendadas", "numero_escenas", "cantidad_escenas", "scene_count"):
        val = obj.get(key)
        if isinstance(val, bool):
            continue
        if isinstance(val, (int, float)):
            try:
                n = int(round(float(val)))
                if n > 0:
                    return n
            except Exception:
                pass
        elif isinstance(val, str) and val.strip().isdigit():
            n = int(val.strip())
            if n > 0:
                return n
    return None


def generate_script(
    tema: str,
    duracion: int,
    preset: str,
    *,
    texto_manual: str = "",
    usar_reporte: str | None = None,
    rate_override: str | None = None,
    escenas_objetivo: int | None = None,
) -> dict[str, Any]:
    """Devuelve un guion natural completo listo para el Director/Estudio.

    El Director decide/recomienda cuántas escenas (3-5 s) necesita el video
    según el tema, el guion y el ritmo; `escenas_objetivo` permite un ajuste
    manual opcional. En `fruti_novela` NUNCA se usa LLM ni Ollama (bloqueado):
    solo guion base de biblioteca/manual + prompts para Google Flow.
    """
    preset = preset if preset in load_catalog().get("presets", {}) else "docu_3d"
    p = preset_info(preset)
    tema = (tema or "").strip()
    try:
        duracion = int(duracion)
    except Exception:
        duracion = 10
    duracion = max(5, min(240, duracion))

    texto = ""
    rate = rate_override or "+0%"
    motor = "manual"
    highlights: list[str] = []
    titulo = tema
    ai_count: int | None = None
    ai_reason = ""

    manual = (texto_manual or "").strip()
    if manual:
        _lint_manual_text(manual)
        texto = " ".join(manual.replace("\r", "\n").split())
        motor = "manual"
    else:
        # Fruti Novela: Auto / Ollama bloqueado con candado (también en backend).
        if preset != "fruti_novela":
            obj = _llm_generate(tema, duracion, preset, p)
            if obj and obj.get("guion"):
                texto = " ".join(str(obj["guion"]).split())
                highlights = [str(x) for x in (obj.get("highlights") or []) if str(x).strip()]
                titulo = str(obj.get("titulo") or tema or p.get("nombre", preset))
                motor = "llm"
                ai_count = _parse_ai_scene_count(obj)
                ai_reason = str(obj.get("motivo_escenas") or "").strip()
            else:
                obj = _ollama_generate(tema, duracion, preset, p)
                if obj and obj.get("guion"):
                    texto = " ".join(str(obj["guion"]).split())
                    highlights = [str(x) for x in (obj.get("highlights") or []) if str(x).strip()]
                    titulo = str(obj.get("titulo") or tema or p.get("nombre", preset))
                    motor = "ollama"
                    ai_count = _parse_ai_scene_count(obj)
                    ai_reason = str(obj.get("motivo_escenas") or "").strip()
        if not texto:
            ex = _load_library_example(preset, duracion)
            if ex:
                if tema and not tema_matches(tema, ex.get("tema", "")):
                    if preset == "fruti_novela":
                        raise ScriptEngineError(
                            "Fruti Novela usa «Director Prompt → Flow» (Auto / Ollama bloqueado): "
                            "pega tu guion en «Tu guion (opcional)». Si dejas el tema vacío se usa el ejemplo calibrado del preset."
                        )
                    raise ScriptEngineError(
                        f"No hay IA configurada para escribir un guion nuevo sobre «{tema}». "
                        "Pega tu guion en el campo «Tu guion (opcional)» o configura una clave de IA / Ollama. "
                        f"También puedes dejar el tema vacío para usar el ejemplo de {duracion} s de este preset."
                    )
                texto = " ".join(str(ex.get("texto", "")).split())
                highlights = [str(x) for x in (ex.get("highlights") or [])]
                titulo = str(ex.get("tema") or tema or p.get("nombre", preset))
                rate = rate_override or str(ex.get("rate") or "+0%")
                motor = "libreria"
            else:
                if preset == "fruti_novela":
                    raise ScriptEngineError(
                        "Fruti Novela usa «Director Prompt → Flow» (Auto / Ollama bloqueado) y no tiene ejemplo "
                        f"para {duracion} s. Pega tu guion en «Tu guion (opcional)»: el Director lo dividirá en escenas "
                        "de 3–5 s y creará los prompts para Google Flow."
                    )
                raise ScriptEngineError(
                    "No hay IA configurada (LLM/Ollama) y este preset no tiene ejemplo para "
                    f"{duracion} s. Pega tu guion en «Tu guion (opcional)» o configura OPENAI_API_KEY/LLM_API_KEY u Ollama."
                )

    if not texto:
        raise ScriptEngineError("El guion quedó vacío.")
    _lint_manual_text(texto)

    min_n, max_n = scene_count_bounds(duracion)
    if escenas_objetivo is not None:
        try:
            n_user = int(escenas_objetivo)
        except Exception:
            n_user = 0
        if n_user < min_n or n_user > max_n:
            raise ScriptEngineError(
                f"Para {duracion} s con escenas de 3–5 s puedes elegir entre {min_n} y {max_n} escenas."
            )
        n_rec = n_user
        rec: dict[str, Any] = {
            "cantidad": n_rec,
            "minimo": min_n,
            "maximo": max_n,
            "origen": "ajuste_usuario",
            "solicitadas_por_usuario": True,
            "motivo": f"Elegiste {n_rec} escenas manualmente (rango válido para {duracion} s: {min_n}–{max_n}).",
        }
    else:
        heur_n, heur_reason = _recommend_scene_count(texto, float(duracion))
        if ai_count is not None:
            n_rec = max(min_n, min(max_n, int(ai_count)))
            rec = {
                "cantidad": n_rec,
                "minimo": min_n,
                "maximo": max_n,
                "origen": "ia",
                "solicitadas_por_usuario": False,
                "motivo": ai_reason or f"La IA analizó el guion y el ritmo y recomendó {n_rec} escenas de 3–5 s.",
                "cantidad_ia": int(ai_count),
            }
        else:
            n_rec = heur_n
            rec = {
                "cantidad": n_rec,
                "minimo": min_n,
                "maximo": max_n,
                "origen": "automatico",
                "solicitadas_por_usuario": False,
                "motivo": heur_reason,
            }

    scenes = plan_scenes(texto, duracion, preset, titulo, global_highlights=highlights, target_n=n_rec)
    if len(scenes) != n_rec:
        rec["cantidad_solicitada"] = n_rec
        rec["cantidad"] = len(scenes)
        rec["motivo"] = (
            str(rec.get("motivo") or "")
            + f" Se ajustó a {len(scenes)} escenas porque el texto no se puede dividir más sin romper frases."
        ).strip()
    # Ajustar a la duración objetivo exacta (suma de duracion_seg)
    _retime_scenes_to_target(scenes, float(duracion))
    narr = " ".join(s["texto_voz"] for s in scenes).strip()
    return {
        "meta": {
            "tema": titulo or p.get("nombre", preset),
            "tema_usuario": tema,
            "duracion_objetivo_seg": duracion,
            "idioma": "es",
            "voz_default": os.getenv("TTS_VOICE", "es-MX-JorgeNeural"),
            "preset": preset,
            "preset_nombre": p.get("nombre", preset),
            "modo": p.get("modo_sugerido", "auto"),
            "rate": rate,
            "motor_guion": motor,
            "escenas_recomendadas": rec.get("cantidad"),
            "recomendacion_escenas": rec,
            "flujo": "director_prompt_flow" if preset == "fruti_novela" else "",
            "flujo_nombre": "Director Prompt → Flow" if preset == "fruti_novela" else "",
            "llm_bloqueado": preset == "fruti_novela",
            "engine_note": {
                "llm": "clave de IA configurada en .env" if engine_status().get("llm") else "sin clave de IA",
                "manual": "modo manual limpio siempre disponible",
                "fruti_novela": "Auto / Ollama bloqueado: solo guion base + Director Prompt → Flow" if preset == "fruti_novela" else "",
            },
            "referencia_analisis": usar_reporte or None,
        },
        "escenas": scenes,
        "narracion_completa": narr,
        "palabras_destacadas_global": _unique([w for s in scenes for w in s.get("palabras_destacadas", [])]),
    }


def resplit_script(guion: dict[str, Any], target_n: int) -> dict[str, Any]:
    """Redivide un guion existente en la cantidad de escenas elegida por el usuario.

    Conserva tema, duración, rate, highlights, notas y los archivos subidos de las
    escenas cuyo texto de voz no cambió. Siempre respeta escenas de 3-5 s.
    """
    if not isinstance(guion, dict) or not guion.get("escenas"):
        raise ScriptEngineError("El guion no tiene escenas para redividir.")
    meta_old = dict(guion.get("meta") or {})
    preset = meta_old.get("preset") if meta_old.get("preset") in load_catalog().get("presets", {}) else "docu_3d"
    p = preset_info(preset)
    tema = str(meta_old.get("tema") or p.get("nombre", preset)).strip()
    narr = " ".join(str(s.get("texto_voz") or "") for s in guion.get("escenas") or []).strip()
    narr = " ".join(narr.split())
    if not narr:
        raise ScriptEngineError("El guion no tiene texto de voz.")
    try:
        target = float(meta_old.get("duracion_objetivo_seg") or sum(float(s.get("duracion_seg") or 0) for s in guion["escenas"]))
    except Exception:
        target = float(len(guion["escenas"]) * 3.5)
    target = max(5.0, min(240.0, target))
    min_n, max_n = scene_count_bounds(target)
    try:
        n_req = int(target_n)
    except Exception:
        raise ScriptEngineError("La cantidad de escenas debe ser un número entero.")
    if n_req < min_n or n_req > max_n:
        raise ScriptEngineError(
            f"Para {int(round(target))} s con escenas de 3–5 s puedes elegir entre {min_n} y {max_n} escenas."
        )
    highlights = [str(x) for x in (guion.get("palabras_destacadas_global") or []) if str(x).strip()]
    scenes = plan_scenes(narr, target, preset, tema, global_highlights=highlights, target_n=n_req)
    _retime_scenes_to_target(scenes, target)
    for s in scenes:
        s["tecnica_nombre"] = technique_name(s.get("tecnica_elegida", ""))

    old_by_text: dict[str, dict[str, Any]] = {}
    for old in guion.get("escenas") or []:
        if old.get("asset_file"):
            key = " ".join(str(old.get("texto_voz") or "").split()).lower()
            if key:
                old_by_text.setdefault(key, old)
    for s in scenes:
        key = " ".join(str(s.get("texto_voz") or "").split()).lower()
        old = old_by_text.get(key)
        if old:
            for field in ("asset_file", "asset_kind", "asset_mode", "asset_duration_sec"):
                s[field] = old.get(field, s.get(field))

    new_meta = dict(meta_old)
    new_meta["preset"] = preset
    new_meta["preset_nombre"] = p.get("nombre", preset)
    new_meta["duracion_objetivo_seg"] = int(round(target)) if abs(target - round(target)) < 1e-6 else round(target, 2)
    rec = dict(meta_old.get("recomendacion_escenas") or {})
    motivo = f"Elegiste {len(scenes)} escenas manualmente (rango válido para {int(round(target))} s: {min_n}–{max_n})."
    if len(scenes) != n_req:
        motivo += f" Se ajustó a {len(scenes)} escenas porque el texto no se puede dividir más sin romper frases."
    rec.update({
        "cantidad": len(scenes),
        "minimo": min_n,
        "maximo": max_n,
        "origen": "ajuste_usuario",
        "solicitadas_por_usuario": True,
        "motivo": motivo,
    })
    new_meta["recomendacion_escenas"] = rec
    new_meta["escenas_recomendadas"] = len(scenes)
    if preset == "fruti_novela":
        new_meta["modo"] = "asistido"
        new_meta["flujo"] = "director_prompt_flow"
        new_meta["flujo_nombre"] = "Director Prompt → Flow"
        new_meta["llm_bloqueado"] = True
    return {
        "meta": new_meta,
        "escenas": scenes,
        "narracion_completa": " ".join(s["texto_voz"] for s in scenes).strip(),
        "palabras_destacadas_global": _unique([w for s in scenes for w in s.get("palabras_destacadas", [])]),
    }


# ---------------------------------------------------------------------------
# Análisis de texto: palabras clave reales, datos literales, variantes
# ---------------------------------------------------------------------------

def _unique(seq: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for x in seq:
        k = fold(x)
        if k and k not in seen:
            seen.add(k)
            out.append(x)
    return out


VERB_HINTS = {
    "necesita", "explica", "mide", "construye", "guarda", "gana", "vigilan", "absorben", "dispersan",
    "confirma", "muestra", "cambia", "ayuda", "hace", "tiene", "puede", "debe", "empieza", "termina",
    "llega", "pasa", "queda", "sigue", "vive", "mira", "habla", "dice", "cuenta", "envia", "envian",
    "hallar", "abrir", "lanzar", "conquistar", "escribir", "cambiar", "seguir", "estar", "tener",
    "gana", "ganan", "calienta", "calientan", "grita", "gritar", "construir", "medir", "explicar",
    "necesitar", "halló", "lanzó", "conquistó", "escribió", "cambió", "siguió", "confirmó", "envía",
    "tenía", "seguía", "llegó", "vigila", "vigilan", "dispersa", "dispersan", "absorbe", "absorben",
}
_NOUN_EXCEPTIONS = {"mar", "lugar", "hogar", "azucar", "collar", "radar", "dolar", "mujer", "poder", "taller"}
_VERBS_FOLD = {fold(x) for x in VERB_HINTS} | {
    "lanz", "tenia", "seguia", "lleg", "hall", "cambi", "escribi", "confirm", "conquist", "envia",
    "calienta", "calientan", "gana", "ganan", "vigila", "vigilan", "dispersa", "dispersan",
    "absorbe", "absorben", "explica", "explican", "construye", "construyen", "mide", "miden",
    "necesita", "necesitan", "grita", "gritan", "guarda", "guardan", "empieza", "empiezan",
    "termina", "terminan", "muestra", "muestran", "cambia", "cambian", "ayuda", "ayudan",
}


def _is_verb(raw: str) -> bool:
    f = fold(raw)
    if f in _VERBS_FOLD:
        return True
    if re.search(r"(ando|iendo|aron|ieron|aban|ian|aba|ado|ido)$", f):
        return True
    if re.search(r"(ar|er|ir)$", f):
        return True
    return False
_GENERIC_WORDS = {
    "dentro", "fuera", "gran", "parte", "casi", "entero", "buen", "buena", "buenos", "buenas", "todo",
    "toda", "todos", "todas", "nada", "algo", "alguien", "nadie", "mismo", "misma", "otro", "otra",
    "aqui", "alli", "ahora", "despues", "antes", "siempre", "nunca", "tambien", "solo", "sola",
}


def _noun_like(raw: str) -> bool:
    f = fold(raw)
    if not f or f in STOPWORDS or f in _GENERIC_WORDS or len(f) < 4:
        return False
    if f in _NOUN_EXCEPTIONS:
        return True
    if _is_verb(raw):
        return False
    if len(f) >= 7 and re.search(r"(an|en)$", f):
        return False
    return True


def _normalize_highlight_tokens(highlights: list[str] | None) -> list[str]:
    out: list[str] = []
    for h in highlights or []:
        h = str(h).strip()
        if not h:
            continue
        if re.search(r"\d", h):
            for m in re.finditer(r"\d+(?:[.,]\d+)?\s?%?", h):
                raw = re.sub(r"\s*%", " %", m.group(0).strip())
                out.append(raw)
        else:
            for w in re.findall(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]{2,}", h):
                if fold(w) and fold(w) not in STOPWORDS:
                    out.append(w)
    return _unique(out)


def find_keywords(text: str, limit: int = 4, prefer: list[str] | None = None) -> list[str]:
    """Palabras clave reales: cifras, nombres propios y sustantivos con contenido.

    Nunca devuelve artículos ni conectores (filtro STOPWORDS). Prioriza las
    palabras clave curadas (biblioteca/LLM) que aparecen literalmente en la escena.
    """
    out: list[str] = []
    text_fold = fold(text)
    text_nospace_fold = re.sub(r"\s+", "", fold(text))
    # 0) highlights curados que aparecen literalmente en la escena
    for h in _normalize_highlight_tokens(prefer):
        fh = fold(h)
        if not fh or fh in STOPWORDS:
            continue
        if fh in text_fold or fh in text_nospace_fold:
            # conservar la forma tal como aparece en el texto si es una palabra
            if re.search(r"\d", h):
                out.append(re.sub(r"\s*%", " %", h) if "%" in h else h)
            else:
                m = re.search(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9]+", h)
                if m:
                    out.append(m.group(0))
    # 1) cifras / porcentajes / años (tal como aparecen)
    for m in re.finditer(r"\b\d+(?:[.,]\d+)?\s?%?", text):
        raw = re.sub(r"\s*%", " %", m.group(0).strip()) if "%" in m.group(0) else m.group(0).strip()
        if raw and has_content(raw):
            out.append(raw)
        if re.fullmatch(r"\d+", raw):
            # si luego aparece "90 %", no duplicar el "90" suelto
            rest = text[m.end():m.end()+2]
            if rest.startswith(" %") or rest.startswith("%"):
                out.pop()
    # 2) nombres propios (mayúscula que no abre oración o siglas)
    sentence_start = True
    for raw in re.findall(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9]+", text):
        f = fold(raw)
        if not f:
            continue
        is_cap = raw[:1].isupper()
        is_acronym = len(raw) >= 2 and raw.isupper()
        if (is_cap and not sentence_start) or is_acronym:
            if f not in STOPWORDS and f not in _GENERIC_WORDS and len(f) >= 2:
                out.append(raw)
        sentence_start = raw.endswith(".") or raw.endswith("?") or raw.endswith("!")
    # 3) sustantivos/adjetivos con contenido, sin verbos ni vacías
    scored: list[tuple[float, str]] = []
    for raw in re.findall(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]{4,}", text):
        f = fold(raw)
        if not _noun_like(raw):
            continue
        if any(f == fold(x) or (len(f) >= 4 and f in fold(x)) for x in out):
            continue
        score = len(f) + (1.5 if raw[:1].isupper() else 0)
        scored.append((score, raw))
    scored.sort(key=lambda t: -t[0])
    # limitar palabras de relleno: si ya hay >= 2 claves fuertes, añadir como máximo 1 sustantivo
    strong = len(_unique([w for w in out]))
    room = max(0, limit - strong)
    if strong < 2:
        room = max(room, 2 - strong)
    for _, raw in scored[:room]:
        out.append(raw)

    # limpiar y limitar
    clean: list[str] = []
    for w in out:
        w = w.strip(".,;:¡!¿?()\"'")
        if not w or not has_content(w):
            continue
        if fold(w) in STOPWORDS:
            continue
        clean.append(w)
    return _unique(clean)[:limit]


def literal_data(text: str) -> dict[str, str] | None:
    """Extrae SOLO datos literales presentes en la escena: año, %, cifra o cantidad escrita."""
    t = str(text or "")
    # porcentaje
    m = re.search(r"\b(\d+(?:[.,]\d+)?)\s?%", t)
    if m:
        raw = m.group(0).strip()
        raw = re.sub(r"\s+%", " %", raw)
        return {"dato": raw}
    # año
    m = re.search(r"\b(1[0-9]{3}|20[0-9]{2})\b", t)
    if m:
        return {"dato": m.group(1)}
    # cantidad escrita (cinco mil, dos mil, cien, mil, millones)
    m = re.search(
        r"\b(?:dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|once|doce|quince|veinte|treinta|cincuenta|cien|ciento)\s+mil\b"
        r"|\b(?:mil|cien|ciento)\s+(?:millones?\s+)?\w+",
        t,
        re.IGNORECASE,
    )
    if m:
        return {"dato": " ".join(m.group(0).split()[:2])}
    # cifra suelta (no años)
    m = re.search(r"\b\d+(?:[.,]\d+)?\b", t)
    if m:
        return {"dato": m.group(0)}
    return None


def _variant_for(preset: str, text: str, technique: str, prev_variant: str | None) -> str:
    v = _PRESET_VISUALS.get(preset, _PRESET_VISUALS["docu_3d"])
    variants = v["variants"]
    low = strip_accents(text).lower()

    if preset == "faceless":
        if technique == "3d_type":
            return "3d_type"
        if technique == "real_ui_motion_graphics":
            return "real_ui"
    if preset == "docu_3d":
        if re.search(r"tumba|templo|faraon|momia|oro|carter|tutankamon|interior|dentro", low):
            pick = "templo"
        elif re.search(r"noche|luna|misterio|secreto|desierto|estrella|planeta|espacio", low):
            pick = "noche"
        else:
            pick = "piramides"
    elif preset == "roblox_3d":
        if re.search(r"pong|atari|arcade|moneda|paleta|pelota|juego|videojuego|consola", low):
            pick = "arena"
        elif re.search(r"torre|construir|altura|bloque|nivel|premio|moneda", low):
            pick = "torre"
        else:
            pick = "campo"
    elif preset == "fruti_novela":
        if re.search(r"platano|banana|carta|escribio|nota", low):
            pick = "platano"
        elif re.search(r"manzana|roja|secreto|llego", low):
            pick = "manzana"
        else:
            pick = "grupo"
    elif preset == "caricatura_2d":
        if re.search(r"molecula|aire|dispersa|luz azul|gas|atomo", low):
            pick = "moleculas"
        elif re.search(r"cielo|sol|azul|arcoiris|color|nube", low):
            pick = "cielo"
        else:
            pick = "pasos"
    elif preset == "infografia_vector":
        if re.search(r"\d+\s?%|dato|cifra|estadistica|porcentaje|calor|guarda", low):
            pick = "dona"
        elif re.search(r"oceano|mar|planeta|red|conecta|carbono|atmosfera", low):
            pick = "red"
        else:
            pick = "barras"
    elif preset == "ui_editorial":
        if re.search(r"mide|midiendo|metrica|paso|dato|resultado|grafico|crece", low):
            pick = "metricas"
        elif re.search(r"app|movil|telefono|producto|pantalla|interfaz|diseno", low):
            pick = "movil"
        else:
            pick = "tarjetas"
    else:  # faceless
        if _CODE_RE.search(text):
            pick = "codigo"
        elif re.search(r"oceano|mar|agua|ola|planeta|tierra|calor|clima|cientifico|atmosfera", low):
            pick = "ilustracion"
        elif re.search(r"nasa|espacio|cielo|sol|montana|paisaje|naturaleza|viaje", low):
            pick = "broll"
        else:
            pick = "ilustracion"

    if pick not in variants:
        pick = variants[0]
    # evitar repetir la misma variante en escenas consecutivas (cambio visual real)
    if pick == prev_variant and len(variants) > 1:
        idx = variants.index(pick)
        nxt = variants[(idx + 1) % len(variants)]
        if preset == "faceless" and nxt in {"real_ui", "3d_type"}:
            nxt = "ilustracion" if prev_variant != "ilustracion" else "broll"
        pick = nxt
    return pick


def _scene_prompt(preset: str, variant: str, text: str, tema: str, technique: str) -> str:
    info = _PRESET_VISUALS.get(preset, _PRESET_VISUALS["docu_3d"])
    p = preset_info(preset)
    pal = p.get("paleta", {})
    base = info["prompt"]
    extra = {
        "docu_3d": {
            "piramides": "pirámides de piedra y dunas al atardecer, cielo estrellado y polvo dorado",
            "templo": "interior de un templo antiguo con columnas en perspectiva y haz de luz cálido",
            "noche": "noche despejada con luna, meseta desértica y monolito solitario",
        },
        "roblox_3d": {
            "campo": "colina de bloques verdes, sol cuadrado, nubes cúbicas y personaje bloque",
            "arena": "arena de juego con piso de cuadros, plataformas estilo obby y personaje saltando",
            "torre": "torre de bloques de colores apilados, monedas giratorias y cielo celeste",
        },
        "fruti_novela": {
            "manzana": "manzana roja protagonista con ojos grandes en una cocina cálida, plátano y limón al fondo",
            "platano": "plátano escritor en primer plano con carta, manzana al fondo, luz de ventana dramática",
            "grupo": "manzana, limón y plátano juntos sobre la mesa de la cocina, expresión de sorpresa",
        },
        "caricatura_2d": {
            "cielo": "niño señalando el cielo azul con sol animado, nubes y colinas planas",
            "moleculas": "moléculas de aire que dispersan ondas de luz azul y amarilla, sol y átomos de colores",
            "pasos": "tres tarjetas paso a paso con íconos de sol, molécula y flecha hacia arriba",
        },
        "infografia_vector": {
            "barras": "gráfico de barras creciente con línea de tendencia y dona de porcentaje",
            "dona": "gráfico de dona grande con dos anillos y mini barras laterales",
            "red": "red de nodos conectados en cian y ámbar sobre rejilla azul marino",
        },
        "ui_editorial": {
            "tarjetas": "tarjetas glass apiladas con gráfico de área, toggle y barras de progreso",
            "metricas": "panel glass con gráfico de línea, tres métricas y dona de progreso",
            "movil": "maqueta de móvil con tarjeta degradada y chips glass flotantes",
        },
        "faceless": {
            "ilustracion": "océano en capas con olas animadas, sol bajo en el horizonte y partículas en el aire",
            "broll": "paisaje cinematográfico de montañas al amanecer, aves y río de luz",
            "codigo": "ventana de código oscura con líneas animadas y tarjeta de gráfico de barras",
            "real_ui": "recorte estilo documento/noticia real sobre fondo oscuro con resaltado y lupa",
            "3d_type": "tipografía 3D dramatizada con extrusión y sombra dura del dato literal",
        },
    }.get(preset, {}).get(variant, "")
    tech_note = ""
    if technique == "3d_type":
        tech_note = " Apoyo puntual: tipografía 3D con el dato literal de la escena (sin inventar cifras)."
    elif technique == "real_ui_motion_graphics":
        tech_note = " Apoyo puntual: recorte Real-UI de la fuente mencionada."
    elif technique == "launch_video_from_your_website":
        tech_note = " Apoyo puntual: captura de UI real de la web/app."
    elif technique == "edit_your_own_footage":
        tech_note = " Escena con material propio subido por el usuario."
    lead = "Prompt para Google Flow (imagen o video vertical 9:16). " if preset == "fruti_novela" else ""
    return (
        f"{lead}Escena vertical 9:16 para «{tema}». {base}. Composición: {extra}. {tech_note} "
        f"Paleta: fondo {pal.get('bg', '#111')}, acento {pal.get('accent', '#fff')}, secundario {pal.get('accent2', '#888')}. "
        f"Texto de la escena (referencia de ambiente, NO escribir texto en la imagen): «{text}». "
        "Encuadre cinematográfico, iluminación suave, alto contraste, sin texto, sin logos, sin marcas de agua, "
        "deja libres los 240 px superiores y los 320 px inferiores."
    ).strip()



# ---------------------------------------------------------------------------
# Faceless: descarga real de medios libres (fallback automático a gráficos)
# ---------------------------------------------------------------------------

def _http_json(url: str, headers: dict[str, str] | None = None, timeout: float = 12.0) -> dict[str, Any] | None:
    try:
        import urllib.request
        req = urllib.request.Request(url, headers=headers or {"User-Agent": "video-studio/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8", errors="ignore"))
    except Exception:
        return None


def _download_file(url: str, dest: Path, headers: dict[str, str] | None = None, timeout: float = 20.0) -> bool:
    try:
        import urllib.request
        req = urllib.request.Request(url, headers=headers or {"User-Agent": "video-studio/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = r.read()
        if len(data) < 2048:
            return False
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        return True
    except Exception:
        return False


def _wikimedia_search_image(query: str) -> str | None:
    q = urllib.parse.quote(query[:120])
    url = (
        "https://commons.wikimedia.org/w/api.php?action=query&generator=search&gsrsearch="
        + q
        + "&gsrlimit=1&prop=imageinfo&iiprop=url|mime&iiurlwidth=1080&format=json&origin=*"
    )
    data = _http_json(url, timeout=12.0)
    try:
        pages = ((data or {}).get("query") or {}).get("pages") or {}
        for page in pages.values():
            infos = page.get("imageinfo") or []
            for info in infos:
                mime = str(info.get("mime") or "")
                if not mime.startswith("image/"):
                    continue
                return str(info.get("thumburl") or info.get("url") or "") or None
    except Exception:
        return None
    return None


def _nasa_search_image(query: str) -> str | None:
    q = urllib.parse.quote(query[:120])
    url = f"https://images-api.nasa.gov/search?q={q}&media_type=image&page_size=1"
    data = _http_json(url, timeout=12.0)
    try:
        items = (((data or {}).get("collection") or {}).get("items") or [])
        if not items:
            return None
        links = items[0].get("links") or []
        for l in links:
            href = str(l.get("href") or "")
            if href.startswith("http"):
                return href
    except Exception:
        return None
    return None


def _pexels_search_image(query: str, api_key: str) -> str | None:
    q = urllib.parse.quote(query[:120])
    url = f"https://api.pexels.com/v1/search?query={q}&per_page=1&orientation=portrait"
    data = _http_json(url, headers={"Authorization": api_key, "User-Agent": "video-studio/1.0"}, timeout=12.0)
    try:
        photos = (data or {}).get("photos") or []
        if photos:
            src = photos[0].get("src") or {}
            return str(src.get("large2x") or src.get("large") or src.get("portrait") or "") or None
    except Exception:
        return None
    return None


def _pixabay_search_image(query: str, api_key: str) -> str | None:
    q = urllib.parse.quote(query[:120])
    url = f"https://pixabay.com/api/?key={urllib.parse.quote(api_key)}&q={q}&image_type=photo&orientation=vertical&per_page=3&safesearch=true"
    data = _http_json(url, timeout=12.0)
    try:
        hits = (data or {}).get("hits") or []
        if hits:
            h = hits[0]
            return str(h.get("largeImageURL") or h.get("webformatURL") or "") or None
    except Exception:
        return None
    return None


def fetch_faceless_scene_media(scene: dict[str, Any], media_dir: Path, scene_idx: int) -> dict[str, Any] | None:
    """Descarga una imagen libre para una escena faceless. Devuelve dict con asset_* o None."""
    text = str(scene.get("texto_voz") or scene.get("overlay", {}).get("dato") or "").strip()
    kws = [str(k) for k in (scene.get("palabras_destacadas") or []) if str(k).strip()]
    query = " ".join(kws[:4]) or " ".join(text.split()[:6]) or "science nature"
    query = re.sub(r"[^\w\sáéíóúüñÁÉÍÓÚÜÑ%.-]", " ", query).strip()

    pexels_key = os.getenv("PEXELS_API_KEY", "").strip()
    pixabay_key = os.getenv("PIXABAY_API_KEY", "").strip()

    candidates: list[tuple[str, str | None]] = []
    candidates.append(("wikimedia", _wikimedia_search_image(query)))
    if any(w in fold(query) for w in ["mar", "ocean", "nasa", "espacio", "tierra", "planeta", "luna", "sol"]):
        candidates.insert(0, ("nasa", _nasa_search_image(query)))
    if pexels_key:
        candidates.insert(0, ("pexels", _pexels_search_image(query, pexels_key)))
    if pixabay_key:
        candidates.insert(0, ("pixabay", _pixabay_search_image(query, pixabay_key)))

    headers = {"User-Agent": "video-studio/1.0 (faceless free media fetch)"}
    for source, url in candidates:
        if not url:
            continue
        ext = ".jpg"
        low = url.lower().split("?")[0]
        for e in (".jpg", ".jpeg", ".png", ".webp"):
            if low.endswith(e):
                ext = ".jpg" if e == ".jpeg" else e
                break
        name = f"faceless_s{scene_idx+1}_{source}{ext}"
        dest = media_dir / name
        if dest.exists() and dest.stat().st_size > 2048:
            return {"asset_file": name, "asset_mode": "image", "asset_kind": "image", "asset_source": source, "asset_query": query}
        if _download_file(url, dest, headers=headers, timeout=20.0):
            return {"asset_file": name, "asset_mode": "image", "asset_kind": "image", "asset_source": source, "asset_query": query}
    return None

def _scene_motion_prompt(preset: str, variant: str, dur: float, text: str) -> str:
    info = _PRESET_VISUELS_GET(preset)
    return (
        f"Animar esta imagen en Google Flow (image-to-video) durante {dur:.1f} segundos. "
        f"Movimiento: {info['motion']}. Mantén el estilo, la paleta y los personajes; sin cambios bruscos, "
        f"sin texto nuevo, sin logos ni marcas de agua. Ambiente de la escena: «{text[:140]}»."
    )


def _PRESET_VISUELS_GET(preset: str) -> dict[str, Any]:
    return _PRESET_VISUALS.get(preset, _PRESET_VISUALS["docu_3d"])


def _choose_supports(scenes: list[dict[str, Any]], preset: str) -> None:
    """Asigna como máximo 1-2 técnicas de apoyo puntuales por video (nunca todas)."""
    p = preset_info(preset)
    base = p.get("base_tecnica", "3d_one_take_trailer")
    apoyos = list(p.get("apoyos", []))
    supports_used: list[str] = []
    max_supports = 2
    for s in scenes:
        text = s["texto_voz"]
        tech = base
        why = f"Estilo base del preset «{p.get('nombre', preset)}»: {technique_name(base).lower()}."
        chose_support = False
        # prioridad: 3d_type (dato literal) -> real_ui -> launch -> resto
        if not chose_support and "3d_type" in apoyos and "3d_type" not in supports_used:
            data = literal_data(text)
            if data and re.search(r"\d", data["dato"]):
                tech = "3d_type"
                why = (
                    f"Apoyo puntual de tipografía 3D porque la escena contiene el dato literal "
                    f"«{data['dato']}»; solo se usa una vez en el video."
                )
                chose_support = True
        if not chose_support and "real_ui_motion_graphics" in apoyos and "real_ui_motion_graphics" not in supports_used:
            if _UI_SUPPORT_RE.search(text):
                tech = "real_ui_motion_graphics"
                why = "Apoyo puntual Real-UI porque la escena cita una fuente, estudio o confirmación verificable."
                chose_support = True
        if not chose_support and "launch_video_from_your_website" in apoyos and "launch_video_from_your_website" not in supports_used:
            if _LAUNCH_RE.search(text) and _WEB_RE.search(text):
                tech = "launch_video_from_your_website"
                why = "Apoyo puntual de UI real porque la escena habla de una web, app o lanzamiento."
                chose_support = True
        if chose_support and len(supports_used) < max_supports:
            supports_used.append(tech)
        elif chose_support and len(supports_used) >= max_supports:
            tech = base
            why = f"Estilo base del preset «{p.get('nombre', preset)}»: {technique_name(base).lower()}."
        s["tecnica_base"] = base
        s["tecnica_elegida"] = tech
        s["por_que"] = why


def _overlay_for(preset: str, text: str, technique: str, variant: str, keywords: list[str]) -> dict[str, Any]:
    """Overlays 100% automáticos y SOLO con datos literales de la escena."""
    p = preset_info(preset)
    ov_cfg = p.get("overlays", {})
    overlay: dict[str, Any] = {}
    data = literal_data(text)
    dato = (data or {}).get("dato", "")
    non_num = [k for k in keywords if not re.search(r"\d", k) and fold(k) not in fold(dato) and k.lower() not in dato.lower()]
    label_kw = [k for k in non_num if k[:1].isupper() or _noun_like(k)]
    label = " · ".join(label_kw[:2]) if label_kw else ""
    banner_kw = [k for k in keywords if not re.fullmatch(r"\d+(?:[.,]\d+)?\s?%?", k) and (k[:1].isupper() or _noun_like(k))]
    if not banner_kw:
        banner_kw = non_num
    banner_txt = " · ".join(banner_kw[:2]).upper() if banner_kw else ""

    if preset in {"fruti_novela", "ui_editorial"}:
        return overlay
    if preset == "faceless":
        if technique == "3d_type":
            if data:
                overlay["dato"] = data["dato"]
                if label:
                    overlay["dato_etiqueta"] = label
        elif technique == "real_ui_motion_graphics":
            headline = re.sub(r"\s+", " ", text).strip()
            overlay["recorte"] = headline[:90]
            if data:
                overlay["dato"] = data["dato"]
                if label:
                    overlay["dato_etiqueta"] = label
        elif variant == "3d_type" and data:
            overlay["dato"] = data["dato"]
            if label:
                overlay["dato_etiqueta"] = label
        elif ov_cfg.get("tarjeta_dato") and data and re.search(r"\d", data["dato"]):
            overlay["dato"] = data["dato"]
            if label:
                overlay["dato_etiqueta"] = label
        return overlay

    if preset == "docu_3d":
        if ov_cfg.get("tarjeta_dato") and data:
            overlay["dato"] = data["dato"]
            # nombre completo para personas conocidas (reporte: Howard -> Howard Carter)
            low = strip_accents(text).lower()
            if "howard" in low:
                label = "Howard Carter"
            elif "tutankamon" in low and "faraon" in low:
                label = "Tutankamón · faraón"
            if label:
                overlay["dato_etiqueta"] = label
        return overlay

    if preset == "infografia_vector":
        if data and re.search(r"\d", data["dato"]):
            overlay["dato"] = data["dato"]
            if label:
                overlay["dato_etiqueta"] = label
        return overlay

    if preset == "roblox_3d":
        # evitar pills genéricas tipo MUNDO; usar palabras concretas del guion
        banned = {"MUNDO", "ENTERO", "TODO", "HISTORIA", "VIDEO"}
        banner_parts = [b for b in banner_kw if b.upper() not in banned]
        banner_txt2 = " · ".join(banner_parts[:2]).upper() if banner_parts else ""
        if ov_cfg.get("banner_superior") and banner_txt2:
            overlay["banner"] = banner_txt2
        if data and re.search(r"\d", data["dato"]):
            overlay["dato"] = data["dato"]
        return overlay

    if preset == "caricatura_2d":
        if ov_cfg.get("banner_superior") and banner_txt:
            overlay["ribbon"] = banner_txt
        if data and re.search(r"\d", data["dato"]):
            overlay["dato"] = data["dato"]
        return overlay
    return overlay


def _choose_sfx(preset: str, idx: int, technique: str, overlay: dict[str, Any]) -> str | None:
    p = preset_info(preset)
    if not p.get("sfx"):
        return None
    # Automático y puntual (quien hace de /suggest-sfx): ding para dato, whoosh al cambiar, pop en apariciones
    if overlay.get("dato"):
        return "ding"
    if idx == 0:
        return "pop"
    return "whoosh"


def scene_count_bounds(duracion: float) -> tuple[int, int]:
    """Rango válido de escenas para una duración dada con escenas de 3 a 5 s."""
    dur = float(max(0.1, duracion))
    min_n = max(1, int(math.ceil((dur - 1e-9) / 5.0)))
    max_n = max(min_n, int(math.floor((dur + 1e-9) / 3.0)))
    return min_n, max_n


def _recommend_scene_count(text: str, duracion: float) -> tuple[int, str]:
    """Recomendación automática sin IA: analiza las frases reales y su ritmo.

    No usa una cantidad fija por duración: frases cortas/ágiles dan más escenas
    y frases densas dan menos, siempre dentro del rango 3-5 s por escena.
    """
    min_n, max_n = scene_count_bounds(duracion)
    sentences = split_sentences_for_scenes(text) or [text]
    n_sent = max(1, len(sentences))
    total_w = sum(spoken_weight(s) for s in sentences) or 1
    avg_w = total_w / n_sent
    # Ritmo estimado: frases de ~5.5 palabras -> ~3.15 s; frases densas -> más segundos por escena.
    ideal_avg = 3.15 + max(0.0, min(1.8, (avg_w - 5.5) * 0.085))
    natural = int(round(float(duracion) / ideal_avg))
    if n_sent >= min_n:
        n = min(natural, n_sent)
    else:
        n = natural
    n = max(min_n, min(max_n, n))
    mid = (min_n + max_n) / 2.0
    ritmo = "ágil" if n >= mid else "pausado"
    reason = (
        f"Análisis automático del texto y el ritmo (sin IA configurada): {n_sent} frases, "
        f"~{avg_w:.0f} palabras por frase, ritmo {ritmo}. Para {int(round(float(duracion)))} s "
        f"recomienda {n} escenas de 3–5 s."
    )
    return n, reason


def _split_sentence_by_clause(sentence: str) -> tuple[str, str] | None:
    """Parte una oración larga por pausa natural (coma, dos puntos o conector) sin romper la gramática."""
    s = " ".join(str(sentence).split())
    if len(words_of(s)) < 6:
        return None
    candidates: list[tuple[int, str, str]] = []
    patterns = [r",\s+", r";\s+", r":\s+", r"\s+(?=(?:pero|porque|cuando|aunque|mientras|sino)\s)"]
    for pat in patterns:
        for m in re.finditer(pat, s, re.IGNORECASE):
            if pat.startswith(r"\s+"):
                left, right = s[: m.start()].strip(), s[m.start() :].strip()
            elif pat.startswith(r"[,;:]"):
                # coincidencia directa de signo + espacio (no lookahead)
                left, right = s[: m.start()].strip(), s[m.end() :].strip()
            else:
                left, right = s[: m.start()].strip(), s[m.end() :].strip()
            lw, rw = words_of(left), words_of(right)
            if len(lw) >= 3 and len(rw) >= 3:
                candidates.append((abs(len(lw) - len(rw)), left, right))
    if not candidates:
        return None
    _, left, right = min(candidates, key=lambda x: x[0])
    left = re.sub(r"[\s,;:]+$", "", left)
    if left and left[-1] not in ".!?…":
        left += "."
    if right:
        right = right[0].upper() + right[1:]
    return left, right


def _split_sentences_to_count(sentences: list[str], target_n: int) -> list[str]:
    out = list(sentences)
    guard = 0
    while len(out) < target_n and guard < max(1, target_n) * 3:
        guard += 1
        best_i: int | None = None
        best_w = -1
        best_pair: tuple[str, str] | None = None
        for i, s in enumerate(out):
            w = spoken_weight(s)
            if w < 6:
                continue
            pair = _split_sentence_by_clause(s)
            if pair and w > best_w:
                best_w = w
                best_i = i
                best_pair = pair
        if best_i is None or best_pair is None:
            break
        out[best_i : best_i + 1] = [best_pair[0], best_pair[1]]
    return out


def _partition_sentences(weights: list[float], n_groups: int) -> list[list[int]]:
    """Reparte oraciones contiguas en exactamente n_groups grupos de peso equilibrado."""
    n = len(weights)
    if n == 0:
        return []
    n_groups = max(1, min(int(n_groups), n))
    if n_groups == 1:
        return [list(range(n))]
    prefix = [0.0]
    for w in weights:
        prefix.append(prefix[-1] + max(0.1, float(w)))
    total = prefix[-1] or 1.0
    groups: list[list[int]] = []
    start = 0
    for j in range(1, n_groups):
        ideal = total * j / n_groups
        lo = start + 1
        hi = n - (n_groups - j)
        if lo > hi:
            break
        best = min(range(lo, hi + 1), key=lambda end: abs(prefix[end] - ideal))
        groups.append(list(range(start, best)))
        start = best
    groups.append(list(range(start, n)))
    return [g for g in groups if g]


def plan_scenes(
    text: str,
    duracion: float,
    preset: str,
    tema: str,
    global_highlights: list[str] | None = None,
    target_n: int | None = None,
) -> list[dict[str, Any]]:
    """Divide el guion en escenas de 3 a 5 segundos.

    Si `target_n` no se indica, el Director recomienda el número según el
    texto y el ritmo (sin cantidad fija por duración). Si es un ajuste manual,
    se respeta `target_n` (partiendo oraciones largas por pausas naturales si
    hace falta, sin romper frases).
    """
    sentences = split_sentences_for_scenes(text)
    if not sentences:
        raise ScriptEngineError("El guion no tiene oraciones válidas.")

    target = float(max(3.0, duracion))
    min_n, max_n = scene_count_bounds(target)
    if target_n is None:
        target_n = _recommend_scene_count(text, target)[0]
    else:
        target_n = int(target_n)
        if target_n < min_n or target_n > max_n:
            raise ScriptEngineError(
                f"Para {int(round(target))} s con escenas de 3–5 s puedes elegir entre {min_n} y {max_n} escenas."
            )
    target_n = max(1, target_n)
    if target_n > len(sentences):
        sentences = _split_sentences_to_count(sentences, target_n)

    weights = [spoken_weight(s) for s in sentences]
    n_groups = max(1, min(target_n, len(sentences)))
    groups = _partition_sentences(weights, n_groups)
    final_groups: list[list[int]] = [g for g in groups if g]

    scenes: list[dict[str, Any]] = []
    prev_variant: str | None = None
    global_h = _normalize_highlight_tokens(global_highlights)
    for idx, g in enumerate(final_groups):
        s_text = " ".join(sentences[i] for i in g).strip()
        kws = find_keywords(s_text, limit=4, prefer=global_h)
        kws = _unique([k for k in kws if fold(k) and fold(k) not in STOPWORDS])[:4]
        scenes.append({
            "id": idx + 1,
            "duracion_seg": 3.4,
            "texto_voz": s_text,
            "narracion": s_text,
            "palabras_destacadas": kws,
            "tecnica_elegida": "",
            "tecnica_base": "",
            "por_que": "",
            "prompt_visual": "",
            "video_motion_prompt": "",
            "tipo_escena": "",
            "variant": "",
            "overlay": {},
            "sfx": None,
            "asset_mode": "auto_2d",
            "asset_file": "",
            "asset_kind": "",
            "asset_duration_sec": 0,
        })

    _choose_supports(scenes, preset)
    for s in scenes:
        s["tecnica_nombre"] = technique_name(s["tecnica_elegida"])
    used_variants: list[str] = []
    for idx, s in enumerate(scenes):
        tech = s["tecnica_elegida"]
        variant = _variant_for(preset, s["texto_voz"], tech, prev_variant)
        if len(scenes) >= 3 and idx == len(scenes) - 1 and used_variants and variant == used_variants[0]:
            variants = _PRESET_VISUALS.get(preset, _PRESET_VISUALS["docu_3d"]) ["variants"]
            for v in variants:
                if v != prev_variant and v != used_variants[0]:
                    variant = v; break
            if variant == used_variants[0]:
                for v in variants:
                    if v != used_variants[0]:
                        variant = v; break
        prev_variant = variant
        used_variants.append(variant)
        s["variant"] = variant
        s["tipo_escena"] = variant
        s["overlay"] = _overlay_for(preset, s["texto_voz"], tech, variant, s["palabras_destacadas"])
        s["sfx"] = _choose_sfx(preset, idx, tech, s["overlay"])
        s["prompt_visual"] = _scene_prompt(preset, variant, s["texto_voz"], tema or preset_info(preset).get("nombre", preset), tech)
        s["video_motion_prompt"] = _scene_motion_prompt(preset, variant, 3.4, s["texto_voz"])

    # duraciones proporcionales al peso hablado
    dur_list = _waterfill_durations([sum(weights[i] for i in g) for g in groups], target, lo=3.0, hi=5.0)
    for s, d in zip(scenes, dur_list):
        s["duracion_seg"] = round(d, 2)
        s["video_motion_prompt"] = _scene_motion_prompt(preset, s["variant"], d, s["texto_voz"])
    return scenes


def _waterfill_durations(weights: list[float], target: float, lo: float = 3.0, hi: float = 5.0) -> list[float]:
    """Reparte target entre escenas según pesos, respetando [lo, hi] si es posible."""
    n = len(weights)
    if n == 0:
        return []
    if n == 1:
        return [target]
    if target < n * lo:
        lo = max(0.5, target / n * 0.8)
        hi = max(lo, target - lo * (n - 1))
    w = [max(0.1, float(x)) for x in weights]
    durs = [0.0] * n
    free = list(range(n))
    remaining = target
    # water-filling iterativo
    for _ in range(n + 1):
        if not free:
            break
        tw = sum(w[i] for i in free)
        assigned_any = False
        for i in list(free):
            d = remaining * (w[i] / tw)
            if d < lo:
                durs[i] = lo
                remaining -= lo
                free.remove(i)
                assigned_any = True
            elif d > hi:
                durs[i] = hi
                remaining -= hi
                free.remove(i)
                assigned_any = True
        if not assigned_any:
            for i in free:
                durs[i] = remaining * (w[i] / sum(w[j] for j in free))
            free = []
            break
    # normalizar suma exacta
    total = sum(durs) or 1.0
    durs = [d * target / total for d in durs]
    # redondeo a 2 decimales ajustando la última
    out = [round(d, 2) for d in durs]
    diff = round(target - sum(out), 2)
    out[-1] = round(out[-1] + diff, 2)
    return out


def _retime_scenes_to_target(scenes: list[dict[str, Any]], target: float) -> None:
    weights = [spoken_weight(s["texto_voz"]) for s in scenes]
    durs = _waterfill_durations(weights, target, lo=3.0, hi=5.0)
    for s, d in zip(scenes, durs):
        s["duracion_seg"] = round(d, 2)


# ---------------------------------------------------------------------------
# Utilidades para el render (captions, assets, prompts)
# ---------------------------------------------------------------------------

def is_highlight_word(token: str, keyword_set: set[str] | None = None) -> bool:
    f = fold(token)
    if not f or not re.search(r"[a-z0-9]", f):
        return False
    if f in STOPWORDS:
        return False
    if re.search(r"\d", f) or "%" in f:
        return True
    if keyword_set and f in keyword_set:
        return True
    return False


def normalize_caption_items(
    items: list[dict[str, Any]],
    total_ms: int | None = None,
    keywords: list[str] | None = None,
) -> list[dict[str, Any]]:
    """Devuelve captions ordenados, contiguos y con highlight solo en palabras reales.

    - Inicio estrictamente creciente y sin solapes con la palabra siguiente.
    - Huecos pequenos cerrados (la palabra queda activa hasta la siguiente).
    - `highlight` jamas se marca en articulos/conectores (STOPWORDS).
    - Preserva símbolos numéricos como "%" (no se eliminan por fusión).
    - Une números compuestos comunes (ej. "cinco mil").
    - La última palabra queda visible >= 400 ms (sin salirse del total).
    """
    kw = {fold(k) for k in (keywords or []) if fold(k) and fold(k) not in STOPWORDS}
    clean: list[tuple[int, int, str, Any]] = []
    last_start = -1
    for c in items or []:
        if not isinstance(c, dict):
            continue
        text = str(c.get("text", "")).strip()
        if not has_content(text):
            continue
        try:
            st = int(float(c.get("startMs", c.get("timestampMs", 0)) or 0))
        except Exception:
            st = max(0, last_start + 80)
        try:
            en = int(float(c.get("endMs", 0) or 0))
        except Exception:
            en = 0
        if total_ms is not None:
            st = min(st, max(0, total_ms - 40))
        st = max(0, st)
        if st <= last_start:
            st = last_start + 30
        if total_ms is not None and st >= total_ms:
            continue
        if en <= st:
            en = st + max(80, min(420, 55 * max(1, len(text))))
        clean.append((st, en, text, c.get("confidence")))
        last_start = st

    # Merge: unir tokens sueltos muy cortos, pero NUNCA perder '%'
    merged: list[list[Any]] = []
    for st, en, text, conf in clean:
        token = fold(text)
        is_percent = token == '%' or text.strip() == '%'
        short = (en - st) < 70 or ((en - st) < 120 and len(token) <= 2)
        connector = token in STOPWORDS and (en - st) < 160
        if merged and is_percent:
            pst, pen, ptext, pconf = merged[-1]
            if re.search(r"\d", fold(ptext)):
                merged[-1] = [pst, max(pen, en), ptext.rstrip() + " %", pconf]
            else:
                merged.append([st, en, text, conf])
            continue
        if merged and (short or connector) and not is_percent:
            pst, pen, ptext, pconf = merged[-1]
            merged[-1] = [pst, max(pen, en), (ptext + " " + text).strip(), pconf]
        else:
            merged.append([st, en, text, conf])

    # Unir números compuestos comunes ("cinco mil")
    number_words = {"dos","tres","cuatro","cinco","seis","siete","ocho","nueve","diez","once","doce","trece","catorce","quince","veinte","treinta","cuarenta","cincuenta","sesenta","setenta","ochenta","noventa","cien","ciento","cientos","mil","millones","millon"}
    joined: list[list[Any]] = []
    i = 0
    while i < len(merged):
        st, en, text, conf = merged[i]
        if i + 1 < len(merged):
            a = fold(text); b = fold(merged[i+1][2])
            if a in number_words and b in {"mil","millones","millon","cientos"}:
                nst, nen, ntext, nconf = merged[i+1]
                joined.append([st, max(en, nen), (text + " " + ntext).strip(), conf])
                i += 2
                continue
        joined.append([st, en, text, conf]); i += 1
    clean2 = [(st,en,text,conf) for st,en,text,conf in joined]

    out: list[dict[str, Any]] = []
    for i, (st, en, text, conf) in enumerate(clean2):
        if i + 1 < len(clean2):
            ns = clean2[i + 1][0]
            if en > ns:
                en = ns if ns > st else st + 1
            elif ns - en <= 650:
                en = ns
        else:
            min_end = st + 400
            if total_ms is not None:
                en = min(int(total_ms), max(en, min_end))
                if en - st < 400:
                    st = max(0, min(st, int(total_ms) - 400))
                    en = min(int(total_ms), st + 400)
            else:
                en = max(en, min_end)
        if total_ms is not None:
            en = min(en, total_ms)
        if en <= st:
            en = st + 1
        f = fold(text)
        out.append(
            {
                "text": text,
                "startMs": int(st),
                "endMs": int(en),
                "timestampMs": int(st),
                "confidence": conf,
                "highlight": bool(is_highlight_word(f, kw)),
            }
        )
    if len(out) >= 2 and (out[-1]["endMs"] - out[-1]["startMs"] < 400):
        need = 400 - (out[-1]["endMs"] - out[-1]["startMs"])
        take = min(need, max(0, (out[-2]["endMs"] - out[-2]["startMs"]) - 120))
        out[-2]["endMs"] -= take
        out[-1]["startMs"] = out[-2]["endMs"]
    return out


def filter_caption_highlights(
    captions_path: Path,
    keywords: list[str] | None = None,
    total_ms: int | None = None,
    out_path: Path | None = None,
) -> list[dict[str, Any]]:
    """Reescribe captions.json marcando highlight SOLO en palabras reales (nunca conectores)."""
    if not captions_path.exists():
        return []
    try:
        payload = json.loads(captions_path.read_text(encoding="utf-8"))
    except Exception:
        return []
    raw_items = payload if isinstance(payload, list) else payload.get("captions", [])
    items = normalize_caption_items(raw_items, total_ms=total_ms, keywords=keywords)
    target = out_path or captions_path
    if isinstance(payload, list):
        out: Any = items
    else:
        payload["captions"] = items
        payload["count"] = len(items)
        out = payload
    target.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    return items


def scene_boundaries_from_captions(scenes: list[dict[str, Any]], captions: list[dict[str, Any]], total_sec: float) -> list[float]:
    """Calcula límites reales de escena (seg) usando los tiempos de las palabras."""
    n = len(scenes)
    if n == 0:
        return [0.0, total_sec]
    if n == 1:
        return [0.0, round(total_sec, 3)]
    caps = [c for c in (captions or []) if isinstance(c, dict)]
    if not caps:
        # reparto proporcional por caracteres
        lens = [max(4, len(re.sub(r"\s+", "", s.get("texto_voz", "")))) for s in scenes]
        tot = sum(lens)
        acc = 0.0
        bounds = [0.0]
        for i, l in enumerate(lens):
            acc += total_sec * l / tot
            bounds.append(round(acc if i < n - 1 else total_sec, 3))
        return bounds
    caps.sort(key=lambda c: float(c.get("startMs") or 0))
    # número de palabras por escena
    counts = [max(1, len(words_of(s.get("texto_voz", "")))) for s in scenes]
    total_words = len(caps)
    scale = total_words / max(1, sum(counts))
    counts = [max(1, int(round(c * scale))) for c in counts]
    while sum(counts) > total_words and max(counts) > 1:
        idx = counts.index(max(counts))
        counts[idx] -= 1
    while sum(counts) < total_words:
        idx = counts.index(min(counts))
        counts[idx] += 1
    bounds = [0.0]
    pos = 0
    for i, c in enumerate(counts):
        pos += c
        if i == n - 1:
            bounds.append(round(total_sec, 3))
        else:
            nxt = caps[min(pos, total_words - 1)]
            t = float(nxt.get("startMs") or 0) / 1000.0
            remaining = n - 1 - i
            lo = bounds[-1] + 0.35
            hi = max(lo, total_sec - 0.20 * remaining)
            bounds.append(round(max(lo, min(hi, t)), 3))
    return bounds


def asset_prompt_short(preset: str) -> str:
    return preset_info(preset).get("descripcion", "")
