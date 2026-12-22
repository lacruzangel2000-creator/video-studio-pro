#!/usr/bin/env python3
"""Video Studio Pro — backend portable (Linux / macOS / Windows).

Panel móvil multiusuario (registro local gratuito, cuentas 100% aisladas) para crear
videos verticales 9:16:
- Director Inteligente (catálogo HyperFrames, 7 presets visuales, guion natural)
- Escenas 3–5 s: la IA recomienda cuántas según el guion y el ritmo (ajustable)
- Fruti Novela bloqueado a «Director Prompt → Flow» (sin LLM/Ollama)
- Integración opcional Google Flow MCP («Enviar a Flow» solo si está lista)
- Render con Remotion (2D/SVG fallback sin GPU) + voz edge-tts + captions stable-ts
- 3 fotogramas QA por render (inicio, medio, final)
"""
from __future__ import annotations

import json
import math
import mimetypes
import os
import re
import secrets
import shutil
import signal
import sqlite3
import subprocess
import sys
import threading
import time
import wave
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from passlib.context import CryptContext
from starlette.middleware.sessions import SessionMiddleware

ROOT = Path(__file__).resolve().parent.parent
APP_DIR = Path(__file__).resolve().parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))
import studio_core as sc  # noqa: E402

ENV_PATH = ROOT / ".env"
load_dotenv(ENV_PATH)

DATA_DIR = ROOT / "data"
DB_PATH = DATA_DIR / "studio.db"
USERS_DIR = DATA_DIR / "users"
USERS_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH.parent.mkdir(parents=True, exist_ok=True)
(APP_DIR / "static" / "presets").mkdir(parents=True, exist_ok=True)

VALID_PRESETS = list(sc.load_catalog().get("presets", {}).keys())
VALID_VOICES = {"es-MX-JorgeNeural", "es-ES-AlvaroNeural"}
VALID_PRESET_MODES = {"auto", "asistido"}


def _set_env_values(updates: dict[str, str]) -> None:
    """Actualiza/agrega claves en .env conservando el resto del archivo."""
    lines = ENV_PATH.read_text(encoding="utf-8").splitlines() if ENV_PATH.exists() else []
    done: set[str] = set()
    out: list[str] = []
    for line in lines:
        s = line.strip()
        if s and not s.startswith("#") and "=" in line:
            k = line.split("=", 1)[0].strip()
            if k in updates:
                out.append(f"{k}={updates[k]}")
                done.add(k)
                continue
        out.append(line)
    for k, v in updates.items():
        if k not in done:
            out.append(f"{k}={v}")
    ENV_PATH.write_text("\n".join(out).rstrip("\n") + "\n", encoding="utf-8")


# Persistir SESSION_SECRET para que las sesiones sobrevivan reinicios
if not (os.getenv("SESSION_SECRET") or "").strip():
    SESSION_SECRET = secrets.token_urlsafe(48)
    os.environ["SESSION_SECRET"] = SESSION_SECRET
    try:
        _set_env_values({"SESSION_SECRET": SESSION_SECRET})
    except Exception:
        pass
else:
    SESSION_SECRET = os.getenv("SESSION_SECRET", "")

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
app = FastAPI(title="Video Studio Pro", docs_url=None, redoc_url=None)
app.add_middleware(
    SessionMiddleware,
    secret_key=SESSION_SECRET,
    same_site="lax",
    https_only=False,
    max_age=60 * 60 * 24 * 14,
)
templates = Jinja2Templates(directory=str(APP_DIR / "templates"))
app.mount("/static", StaticFiles(directory=str(APP_DIR / "static")), name="static")


# ---------------------------------------------------------------------------
# Base de datos
# ---------------------------------------------------------------------------

def db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


def _table_columns(conn: sqlite3.Connection, table: str) -> set[str]:
    try:
        return {r["name"] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()}
    except Exception:
        return set()


def _add_column(conn: sqlite3.Connection, table: str, col: str, ddl: str) -> bool:
    if col in _table_columns(conn, table):
        return False
    conn.execute(f"ALTER TABLE {table} ADD COLUMN {col} {ddl}")
    return True


def init_db() -> None:
    conn = db()
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          username TEXT UNIQUE NOT NULL,
          password_hash TEXT NOT NULL,
          created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS projects (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          user_id INTEGER NOT NULL,
          name TEXT NOT NULL,
          status TEXT NOT NULL DEFAULT 'Idea',
          topic TEXT DEFAULT '',
          script_json TEXT DEFAULT '{}',
          voice TEXT DEFAULT 'es-MX-JorgeNeural',
          preset TEXT DEFAULT 'docu_3d',
          mode TEXT DEFAULT 'auto',
          created_at TEXT NOT NULL,
          updated_at TEXT NOT NULL,
          FOREIGN KEY(user_id) REFERENCES users(id)
        );
        CREATE TABLE IF NOT EXISTS analyses (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          user_id INTEGER NOT NULL,
          platform TEXT DEFAULT 'youtube',
          target TEXT NOT NULL,
          report_json TEXT NOT NULL,
          created_at TEXT NOT NULL,
          FOREIGN KEY(user_id) REFERENCES users(id)
        );
        CREATE TABLE IF NOT EXISTS title_library (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          user_id INTEGER NOT NULL,
          niche TEXT DEFAULT '',
          title TEXT NOT NULL,
          hashtags TEXT DEFAULT '',
          notes TEXT DEFAULT '',
          created_at TEXT NOT NULL,
          FOREIGN KEY(user_id) REFERENCES users(id)
        );
        CREATE TABLE IF NOT EXISTS renders (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          user_id INTEGER NOT NULL,
          project_id INTEGER,
          mode TEXT NOT NULL,
          status TEXT NOT NULL,
          output_path TEXT DEFAULT '',
          log_path TEXT DEFAULT '',
          qa_json TEXT DEFAULT '{}',
          preset TEXT DEFAULT '',
          video_duration REAL DEFAULT 0,
          voice_duration REAL DEFAULT 0,
          created_at TEXT NOT NULL,
          finished_at TEXT DEFAULT '',
          FOREIGN KEY(user_id) REFERENCES users(id)
        );
        CREATE TABLE IF NOT EXISTS saved_channels (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          user_id INTEGER NOT NULL,
          platform TEXT NOT NULL,
          name TEXT NOT NULL,
          url TEXT NOT NULL,
          notes TEXT DEFAULT '',
          created_at TEXT NOT NULL,
          FOREIGN KEY(user_id) REFERENCES users(id)
        );
        """
    )
    # Migraciones suaves para bases de datos ya existentes
    _add_column(conn, "projects", "preset", "TEXT DEFAULT 'docu_3d'")
    _add_column(conn, "projects", "mode", "TEXT DEFAULT 'auto'")
    _add_column(conn, "renders", "preset", "TEXT DEFAULT ''")
    _add_column(conn, "renders", "video_duration", "REAL DEFAULT 0")
    _add_column(conn, "renders", "voice_duration", "REAL DEFAULT 0")
    added_platform = _add_column(conn, "analyses", "platform", "TEXT DEFAULT 'youtube'")
    if added_platform:
        conn.execute(
            "UPDATE analyses SET platform='tiktok' WHERE lower(target) LIKE '%tiktok.com%'"
        )
    # Limpiar valores nulos heredados
    conn.execute("UPDATE projects SET preset='docu_3d' WHERE preset IS NULL OR preset=''")
    conn.execute("UPDATE projects SET mode='auto' WHERE mode IS NULL OR mode=''")
    conn.commit()
    conn.close()


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


USERNAME_RE = re.compile(r"^[A-Za-z0-9._-]{3,32}$")
MIN_PASSWORD_LEN = 8


def _ensure_user_dirs(uid: int, username: str) -> None:
    base = USERS_DIR / str(uid)
    for sub in ["proyectos", "analisis", "titulos_hashtags", "audios", "media_flow", "renders", "frames_qa"]:
        (base / sub).mkdir(parents=True, exist_ok=True)
    (base / "username.txt").write_text(username, encoding="utf-8")


def create_user_account(username: str, password: str) -> tuple[int | None, str | None]:
    """Registro local gratuito. Devuelve (uid, error). Nunca crea cuentas fijas."""
    uname = (username or "").strip()
    if not USERNAME_RE.fullmatch(uname):
        return None, "Usuario inválido: usa de 3 a 32 caracteres (letras sin acentos, números, punto, guion o guion bajo)."
    if len(password or "") < MIN_PASSWORD_LEN:
        return None, f"La contraseña debe tener al menos {MIN_PASSWORD_LEN} caracteres."
    conn = db()
    try:
        exists = conn.execute("SELECT id FROM users WHERE lower(username)=lower(?)", (uname,)).fetchone()
        if exists:
            conn.close()
            return None, "Ese usuario ya existe. Elige otro nombre."
        cur = conn.execute(
            "INSERT INTO users(username,password_hash,created_at) VALUES(?,?,?)",
            (uname, pwd_context.hash(password), now_iso()),
        )
        conn.commit()
        uid = int(cur.lastrowid)
    except sqlite3.IntegrityError:
        conn.close()
        return None, "Ese usuario ya existe. Elige otro nombre."
    conn.close()
    _ensure_user_dirs(uid, uname)
    return uid, None


init_db()


def current_user(request: Request) -> dict[str, Any]:
    uid = request.session.get("uid")
    if not uid:
        raise HTTPException(status_code=401, detail="No autenticado")
    conn = db()
    row = conn.execute("SELECT id, username FROM users WHERE id=?", (int(uid),)).fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=401, detail="Sesión inválida")
    return {"id": int(row["id"]), "username": row["username"]}


def user_dir(uid: int) -> Path:
    p = USERS_DIR / str(uid)
    p.mkdir(parents=True, exist_ok=True)
    return p


def get_owned_project(conn: sqlite3.Connection, uid: int, project_id: int) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM projects WHERE id=? AND user_id=?", (project_id, uid)).fetchone()


def _project_dir(uid: int, project_id: int) -> Path:
    return user_dir(uid) / "proyectos" / str(project_id)


def _ensure_project_dirs(uid: int, project_id: int) -> Path:
    base = _project_dir(uid, project_id)
    for sub in ["media", "renders", "frames_qa", "audio"]:
        (base / sub).mkdir(parents=True, exist_ok=True)
    return base


# ---------------------------------------------------------------------------
# Trabajos en segundo plano
# ---------------------------------------------------------------------------

_state_lock = threading.Lock()
_jobs: dict[str, dict[str, Any]] = {}
_active_by_user: dict[int, str] = {}
_logs_by_job: dict[str, list[str]] = {}
MAX_LOG = 1500


def _append_log(job_id: str, msg: str) -> None:
    ts = time.strftime("%H:%M:%S")
    line = f"[{ts}] {msg}"
    with _state_lock:
        _logs_by_job.setdefault(job_id, []).append(line)
        if len(_logs_by_job[job_id]) > MAX_LOG:
            del _logs_by_job[job_id][: len(_logs_by_job[job_id]) - MAX_LOG]


def _set_job(job_id: str, **updates: Any) -> None:
    with _state_lock:
        _jobs.setdefault(job_id, {"id": job_id, "status": "queued", "created_at": time.time()})
        _jobs[job_id].update(updates)


def _get_job(job_id: str) -> dict[str, Any] | None:
    with _state_lock:
        j = _jobs.get(job_id)
        return dict(j) if j else None


def _start_job(uid: int, kind: str, fn) -> dict[str, Any]:
    with _state_lock:
        cur = _active_by_user.get(uid)
        if cur and _jobs.get(cur, {}).get("status") == "running":
            raise HTTPException(status_code=409, detail="Ya tienes un proceso en curso")
        job_id = f"{kind}-u{uid}-{int(time.time())}"
        _jobs[job_id] = {"id": job_id, "uid": uid, "kind": kind, "status": "queued", "created_at": time.time()}
        _logs_by_job[job_id] = []
        _active_by_user[uid] = job_id

    def wrapper():
        try:
            _set_job(job_id, status="running", started_at=time.time())
            fn(job_id)
            if _get_job(job_id).get("status") == "running":
                _set_job(job_id, status="done", finished_at=time.time())
        except Exception as e:  # noqa: BLE001
            _append_log(job_id, f"ERROR: {e}")
            _set_job(job_id, status="error", error=str(e), finished_at=time.time())
        finally:
            with _state_lock:
                if _active_by_user.get(uid) == job_id:
                    _active_by_user.pop(uid, None)

    threading.Thread(target=wrapper, daemon=True).start()
    return {"job_id": job_id}


def _run_cmd(job_id: str, cmd: list[str], cwd: Path, env: dict[str, str] | None = None) -> int:
    _append_log(job_id, "$ " + " ".join(str(c) for c in cmd))
    kwargs: dict[str, Any] = {}
    if os.name == "nt":
        kwargs["creationflags"] = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    else:
        kwargs["preexec_fn"] = os.setsid
    proc = subprocess.Popen(
        cmd,
        cwd=str(cwd),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
        encoding="utf-8",
        errors="replace",
        env=env or os.environ.copy(),
        **kwargs,
    )
    _set_job(job_id, pid=proc.pid)
    assert proc.stdout is not None
    for line in proc.stdout:
        line = line.rstrip("\n")
        if line:
            _append_log(job_id, line)
    rc = proc.wait()
    _append_log(job_id, f"exit code: {rc}")
    return rc


def _tool(name: str) -> str:
    if name == "npx":
        if os.name == "nt":
            return "npx.cmd"
        return shutil.which("npx") or "npx"
    return shutil.which(name) or name


def _npx_prefix() -> list[str]:
    if os.name == "nt":
        return ["cmd", "/c", "npx"]
    return [shutil.which("npx") or "npx"]


def venv_python() -> str:
    """Intérprete del venv de audio-pipeline (portable Linux / Windows)."""
    vd = ROOT / "audio-pipeline" / ".venv"
    cands: list[Path]
    if os.name == "nt":
        cands = [vd / "Scripts" / "python.exe"]
    else:
        cands = [vd / "bin" / "python", vd / "bin" / "python3"]
    for c in cands:
        try:
            if os.path.lexists(c) or c.exists():
                return str(c)
        except Exception:
            pass
    if os.name != "nt" and (vd / "pyvenv.cfg").exists():
        return str(vd / "bin" / "python")
    return sys.executable or ("python" if os.name == "nt" else "python3")


# ---------------------------------------------------------------------------
# Utilidades de medios
# ---------------------------------------------------------------------------

def ffprobe_duration(path: Path) -> float:
    try:
        r = subprocess.run(
            [_tool("ffprobe"), "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(path)],
            capture_output=True,
            text=True,
            timeout=60,
        )
        return max(0.0, float((r.stdout or "").strip().splitlines()[0]))
    except Exception:
        return 0.0


def probe_video(path: Path) -> dict[str, Any]:
    info: dict[str, Any] = {"format_duration": 0.0, "video_duration": 0.0, "audio_duration": 0.0, "nb_frames": 0}
    try:
        r = subprocess.run(
            [_tool("ffprobe"), "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)],
            capture_output=True,
            text=True,
            timeout=60,
        )
        data = json.loads(r.stdout or "{}")
        info["format_duration"] = round(float((data.get("format") or {}).get("duration") or 0), 3)
        for st in data.get("streams") or []:
            if st.get("codec_type") == "video" and not info["video_duration"]:
                info["video_duration"] = round(float(st.get("duration") or 0), 3)
                try:
                    info["nb_frames"] = int(st.get("nb_frames") or 0)
                except Exception:
                    info["nb_frames"] = 0
            elif st.get("codec_type") == "audio" and not info["audio_duration"]:
                info["audio_duration"] = round(float(st.get("duration") or 0), 3)
    except Exception:
        pass
    if not info["format_duration"]:
        info["format_duration"] = round(ffprobe_duration(path), 3)
    return info


def wav_duration(path: Path) -> float:
    try:
        with wave.open(str(path), "rb") as w:
            sr = w.getframerate()
            if sr > 0:
                return w.getnframes() / float(sr)
    except Exception:
        pass
    return ffprobe_duration(path)


def pad_wav_exact(src: Path, dst: Path, tail_sec: float) -> float:
    """Copia src a dst agregando exactamente tail_sec de silencio (PCM). Devuelve duración final."""
    tail_sec = max(0.0, float(tail_sec))
    dst.parent.mkdir(parents=True, exist_ok=True)
    try:
        with wave.open(str(src), "rb") as r:
            params = r.getparams()
            frames = r.readframes(r.getnframes())
        n_silence = int(round(tail_sec * params.framerate))
        silence = b"\x00" * (n_silence * params.nchannels * params.sampwidth)
        with wave.open(str(dst), "wb") as w:
            w.setnchannels(params.nchannels)
            w.setsampwidth(params.sampwidth)
            w.setframerate(params.framerate)
            w.writeframes(frames + silence)
        return wav_duration(dst)
    except Exception:
        # Fallback: ffmpeg apad
        total = wav_duration(src) + tail_sec
        cmd = [_tool("ffmpeg"), "-y", "-i", str(src), "-af", f"apad=pad_dur={tail_sec:.4f}", "-t", f"{total:.4f}", "-c:a", "pcm_s16le", str(dst)]
        try:
            subprocess.run(cmd, capture_output=True, timeout=120)
        except Exception:
            shutil.copyfile(src, dst)
        return wav_duration(dst)


def compute_timing(voice_d: float, target: float | None, fps: int = 30) -> dict[str, Any]:
    """Regla: MP4 = voz + cola máxima 0.5 s (cero silencio muerto).

    Si la voz cabe en la duración objetivo con una cola de 0 a 0.5 s, el video
    dura exactamente el objetivo (p. ej. 10.000 s). Si no, voz + 0.25 s.
    """
    exact = False
    if target and voice_d <= target + 1e-6 and (target - voice_d) <= 0.5001:
        total = float(target)
        exact = True
    else:
        total = float(voice_d) + 0.25
    frames = max(1, int(math.ceil(total * fps - 1e-6)))
    total_sec = frames / float(fps)
    tail = max(0.0, total_sec - voice_d)
    return {"total_sec": round(total_sec, 4), "frames": frames, "tail_sec": round(tail, 4), "exact": exact}


# ---------------------------------------------------------------------------
# Google Flow MCP (opcional, desactivado por defecto)
# ---------------------------------------------------------------------------

FLOW_REPO_CANDIDATES = [
    ("google-flow-browser-mcp", Path("integrations") / "repos" / "google-flow-browser-mcp", Path("src") / "index.js"),
    ("flow-mcp", Path("integrations") / "repos" / "flow-mcp", Path("dist") / "index.js"),
]


def flow_status() -> dict[str, Any]:
    enabled = (os.getenv("FLOW_MCP_ENABLED") or "").strip().lower() in {"1", "true", "yes", "on"}
    connector = ""
    rel_path = ""
    entry_rel = ""
    has_repo = False
    has_deps = False
    for name, rel, entry in FLOW_REPO_CANDIDATES:
        folder = ROOT / rel
        if (folder / "package.json").exists():
            connector = name
            rel_path = str(rel).replace("\\", "/")
            has_repo = True
            entry_file = folder / entry
            alt = folder / "src" / "index.js"
            chosen = entry_file if entry_file.exists() else (alt if alt.exists() else entry)
            entry_rel = str(chosen.relative_to(folder)).replace("\\", "/") if (folder / chosen).exists() else ""
            has_deps = (folder / "node_modules").exists() or bool(entry_rel and entry_rel.startswith("dist/") and (folder / chosen).exists())
            break
    ready = bool(enabled and has_repo and has_deps and entry_rel)
    if not enabled:
        message = "Integración Google Flow MCP desactivada (FLOW_MCP_ENABLED=false en .env)."
    elif not has_repo:
        message = "Activada, pero falta instalar el conector (ejecuta INSTALAR_EN_WINDOWS.bat o clona integrations/repos/google-flow-browser-mcp)."
    elif not has_deps or not entry_rel:
        message = "Conector encontrado, pero faltan dependencias o compilación (npm install / npm run build en el conector)."
    else:
        message = f"Conector listo ({connector}). El botón «Enviar a Flow» está disponible en Escenas."
    return {
        "enabled": enabled,
        "ready": ready,
        "connector": connector,
        "path": rel_path,
        "entry": entry_rel,
        "has_repo": has_repo,
        "has_deps": has_deps,
        "message": message,
        "docs": "SETUP_WINDOWS.md",
    }


def _flow_send_scene(connector_dir: Path, entry: str, prompt: str, project_name: str, scene_id: int, flow_type: str = "video") -> dict[str, Any]:
    """Invoca el conector MCP por stdio mediante tools/flow_mcp_client.py."""
    helper = ROOT / "tools" / "flow_mcp_client.py"
    cmd = [
        sys.executable,
        str(helper),
        "--connector",
        str(connector_dir),
        "--entry",
        entry,
        "--prompt",
        prompt,
        "--project",
        project_name,
        "--scene",
        str(scene_id),
        "--type",
        flow_type,
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
    out = (proc.stdout or "").strip()
    try:
        data = json.loads(out.splitlines()[-1]) if out else {}
    except Exception:
        data = {"ok": False, "error": (out or proc.stderr or "Respuesta inválida del conector")[-600:]}
    if proc.returncode != 0 and data.get("ok"):
        data["ok"] = False
    return data


# ---------------------------------------------------------------------------
# Autenticación y páginas
# ---------------------------------------------------------------------------

@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    if request.session.get("uid"):
        return HTMLResponse('<meta http-equiv="refresh" content="0;url=/" />')
    return templates.TemplateResponse(request, "login.html", {"error": None, "mode": "login", "form_username": ""})


@app.post("/login", response_class=HTMLResponse)
def login_submit(request: Request, username: str = Form(...), password: str = Form(...)):
    uname = (username or "").strip()
    conn = db()
    row = conn.execute("SELECT id, username, password_hash FROM users WHERE username=?", (uname,)).fetchone()
    if not row:
        row = conn.execute("SELECT id, username, password_hash FROM users WHERE lower(username)=lower(?)", (uname,)).fetchone()
    conn.close()
    if not row or not pwd_context.verify(password, row["password_hash"]):
        return templates.TemplateResponse(
            request,
            "login.html",
            {"error": "Usuario o contraseña incorrectos", "mode": "login", "form_username": uname},
            status_code=401,
        )
    request.session["uid"] = int(row["id"])
    request.session["username"] = row["username"]
    return HTMLResponse('<meta http-equiv="refresh" content="0;url=/" />')


@app.get("/register", response_class=HTMLResponse)
def register_page(request: Request):
    if request.session.get("uid"):
        return HTMLResponse('<meta http-equiv="refresh" content="0;url=/" />')
    return templates.TemplateResponse(request, "login.html", {"error": None, "mode": "register", "form_username": ""})


@app.post("/register", response_class=HTMLResponse)
def register_submit(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    password2: str = Form(""),
):
    uname = (username or "").strip()
    if password != (password2 or ""):
        return templates.TemplateResponse(
            request,
            "login.html",
            {"error": "Las contraseñas no coinciden.", "mode": "register", "form_username": uname},
            status_code=400,
        )
    uid, err = create_user_account(uname, password or "")
    if err or uid is None:
        return templates.TemplateResponse(
            request,
            "login.html",
            {"error": err or "No se pudo crear la cuenta.", "mode": "register", "form_username": uname},
            status_code=400,
        )
    request.session["uid"] = int(uid)
    request.session["username"] = uname
    return HTMLResponse('<meta http-equiv="refresh" content="0;url=/" />')


@app.post("/logout")
def logout(request: Request):
    request.session.clear()
    return HTMLResponse('<meta http-equiv="refresh" content="0;url=/login" />')


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    try:
        user = current_user(request)
    except HTTPException:
        return HTMLResponse('<meta http-equiv="refresh" content="0;url=/login" />')
    return templates.TemplateResponse(request, "index.html", {"username": user["username"], "uid": user["id"]})


@app.get("/api/me")
def me(request: Request):
    return current_user(request)


@app.get("/api/presets")
def api_presets(request: Request):
    current_user(request)
    cat = sc.load_catalog()
    presets = []
    for pid, p in (cat.get("presets") or {}).items():
        item = dict(p)
        item["id"] = pid
        item["thumbnail"] = f"/static/presets/{pid}.png"
        item["sfx"] = bool(p.get("sfx"))
        presets.append(item)
    for item in presets:
        item["bloquea_ia"] = item["id"] == "fruti_novela"
        item["flujo"] = "director_prompt_flow" if item["id"] == "fruti_novela" else ""
        item["flujo_nombre"] = "Director Prompt → Flow" if item["id"] == "fruti_novela" else ""
    techs = {t["id"]: t.get("nombre", t["id"]) for t in cat.get("tecnicas", [])}
    return {
        "ok": True,
        "presets": presets,
        "tecnicas": techs,
        "engines": sc.engine_status(),
        "flow": flow_status(),
        "voces": [
            {"id": "es-MX-JorgeNeural", "nombre": "Jorge (México) — recomendado"},
            {"id": "es-ES-AlvaroNeural", "nombre": "Álvaro (España)"},
        ],
        "duraciones": [16, 30, 60, 120, 180],
        "recomendacion_escenas": {
            "automatica": True,
            "regla": "La IA o el análisis de ritmo recomienda cuántas escenas de 3–5 s necesita el guion; el usuario puede ajustarlo.",
        },
    }


# ---------------------------------------------------------------------------
# Proyectos
# ---------------------------------------------------------------------------

def _valid_preset(preset: str | None) -> str:
    p = (preset or "").strip()
    return p if p in VALID_PRESETS else "docu_3d"


def _default_mode_for(preset: str, mode: str | None = None) -> str:
    # Fruti Novela trabaja SIEMPRE en Modo Asistido (clips externos por escena).
    if preset == "fruti_novela":
        return "asistido"
    m = (mode or "").strip().lower()
    if m in VALID_PRESET_MODES:
        return m
    return "auto"


@app.get("/api/projects")
def list_projects(request: Request):
    user = current_user(request)
    conn = db()
    rows = conn.execute("SELECT * FROM projects WHERE user_id=? ORDER BY updated_at DESC, id DESC", (user["id"],)).fetchall()
    conn.close()
    projects = []
    for r in rows:
        d = dict(r)
        d.pop("script_json", None)
        try:
            script = json.loads(r["script_json"] or "{}")
            d["scene_count"] = len(script.get("escenas") or [])
            d["has_script"] = bool(script.get("escenas"))
        except Exception:
            d["scene_count"] = 0
            d["has_script"] = False
        d["thumbnail"] = f"/static/presets/{_valid_preset(d.get('preset'))}.png"
        projects.append(d)
    return {"ok": True, "projects": projects}


@app.post("/api/projects")
def create_project(
    request: Request,
    name: str = Form(...),
    topic: str = Form(""),
    preset: str = Form("docu_3d"),
    mode: str = Form(""),
):
    user = current_user(request)
    name = name.strip() or f"Proyecto {int(time.time())}"
    preset = _valid_preset(preset)
    mode_val = _default_mode_for(preset, mode)
    conn = db()
    cur = conn.execute(
        "INSERT INTO projects(user_id,name,status,topic,script_json,voice,preset,mode,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
        (user["id"], name, "Idea", topic.strip(), "{}", os.getenv("TTS_VOICE", "es-MX-JorgeNeural"), preset, mode_val, now_iso(), now_iso()),
    )
    conn.commit()
    pid = cur.lastrowid
    row = conn.execute("SELECT * FROM projects WHERE id=? AND user_id=?", (pid, user["id"])).fetchone()
    conn.close()
    _ensure_project_dirs(user["id"], int(pid))
    return {"ok": True, "project": dict(row)}


@app.get("/api/projects/{project_id}")
def get_project(project_id: int, request: Request):
    user = current_user(request)
    conn = db()
    row = get_owned_project(conn, user["id"], project_id)
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Proyecto no encontrado")
    proj = dict(row)
    try:
        proj["script"] = json.loads(proj.get("script_json") or "{}")
    except Exception:
        proj["script"] = {}
    proj["thumbnail"] = f"/static/presets/{_valid_preset(proj.get('preset'))}.png"
    return {"ok": True, "project": proj}


@app.patch("/api/projects/{project_id}")
async def update_project(project_id: int, request: Request):
    user = current_user(request)
    body = await request.json()
    conn = db()
    row = get_owned_project(conn, user["id"], project_id)
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Proyecto no encontrado")
    fields: dict[str, Any] = {}
    for k in ["name", "status", "topic", "voice"]:
        if k in body and isinstance(body[k], str):
            fields[k] = body[k].strip()
    if "preset" in body and isinstance(body["preset"], str):
        new_preset = _valid_preset(body["preset"])
        fields["preset"] = new_preset
        if "mode" not in body:
            if new_preset == "fruti_novela":
                fields["mode"] = "asistido"
            elif (row["mode"] or "auto") not in VALID_PRESET_MODES:
                fields["mode"] = "auto"
    if "mode" in body and isinstance(body["mode"], str):
        m = body["mode"].strip().lower()
        if m in VALID_PRESET_MODES:
            target_preset = fields.get("preset") or row["preset"] or "docu_3d"
            fields["mode"] = "asistido" if target_preset == "fruti_novela" else m
    if "script" in body and isinstance(body["script"], dict):
        fields["script_json"] = json.dumps(_normalize_script(body["script"]), ensure_ascii=False)
    if not fields:
        conn.close()
        return {"ok": True}
    sets = ",".join([f"{k}=?" for k in fields.keys()]) + ",updated_at=?"
    vals = list(fields.values()) + [now_iso(), project_id, user["id"]]
    conn.execute(f"UPDATE projects SET {sets} WHERE id=? AND user_id=?", vals)
    conn.commit()
    row = get_owned_project(conn, user["id"], project_id)
    conn.close()
    if "script_json" in fields:
        pdir = _ensure_project_dirs(user["id"], project_id)
        (pdir / "guion.json").write_text(fields["script_json"], encoding="utf-8")
        try:
            script = json.loads(fields["script_json"])
            (pdir / "narracion.txt").write_text(str(script.get("narracion_completa") or "").strip() + "\n", encoding="utf-8")
        except Exception:
            pass
    return {"ok": True, "project": dict(row)}


@app.delete("/api/projects/{project_id}")
def delete_project(project_id: int, request: Request):
    user = current_user(request)
    conn = db()
    row = get_owned_project(conn, user["id"], project_id)
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Proyecto no encontrado")
    conn.execute("DELETE FROM renders WHERE project_id=? AND user_id=?", (project_id, user["id"]))
    conn.execute("DELETE FROM projects WHERE id=? AND user_id=?", (project_id, user["id"]))
    conn.commit()
    conn.close()
    pdir = _project_dir(user["id"], project_id)
    if pdir.exists():
        shutil.rmtree(pdir, ignore_errors=True)
    pub = ROOT / "video-studio" / "public" / "runtime" / f"u{user['id']}" / f"p{project_id}"
    if pub.exists():
        shutil.rmtree(pub, ignore_errors=True)
    return {"ok": True}


# ---------------------------------------------------------------------------
# Espía (YouTube / TikTok) + biblioteca
# ---------------------------------------------------------------------------

def _analyzer_script() -> Path:
    return ROOT / "channel-analyzer" / "analyze_channel.py"


def _platform_from_url(url: str) -> str:
    return "tiktok" if "tiktok.com" in (url or "").lower() else "youtube"


@app.post("/api/analyze")
def analyze(request: Request, url: str = Form(...), max_videos: int = Form(20), platform: str = Form("")):
    user = current_user(request)
    url = url.strip()
    if not url:
        raise HTTPException(status_code=400, detail="URL requerida")
    plat = (platform or "").strip().lower()
    if plat not in {"youtube", "tiktok"}:
        plat = _platform_from_url(url)
    out_dir = user_dir(user["id"]) / "analisis"
    out_dir.mkdir(parents=True, exist_ok=True)
    ts = int(time.time())
    out_json = out_dir / f"report-{ts}.json"
    out_md = out_dir / f"report-{ts}.md"

    def task(job_id: str):
        _set_job(job_id, platform=plat)
        cmd = [
            venv_python(),
            str(_analyzer_script()),
            url,
            "--max-videos",
            str(max(1, min(50, int(max_videos)))),
            "--out",
            str(out_json),
            "--md-out",
            str(out_md),
        ]
        rc = _run_cmd(job_id, cmd, cwd=ROOT)
        if rc == 0 and out_json.exists():
            report = json.loads(out_json.read_text(encoding="utf-8"))
            conn = db()
            conn.execute(
                "INSERT INTO analyses(user_id,platform,target,report_json,created_at) VALUES(?,?,?,?,?)",
                (user["id"], plat, url, json.dumps(report, ensure_ascii=False), now_iso()),
            )
            conn.commit()
            conn.close()
            _set_job(job_id, result={"report_path": str(out_json), "videos_analyzed": report.get("summary", {}).get("videos_analyzed", 0)})
        else:
            raise RuntimeError("El analizador no pudo completar el reporte. Revisa el enlace o los logs.")

    return _start_job(user["id"], "analyze", task)


@app.get("/api/analyses")
def list_analyses(request: Request, platform: str = ""):
    user = current_user(request)
    conn = db()
    plat = (platform or "").strip().lower()
    if plat in {"youtube", "tiktok"}:
        rows = conn.execute(
            "SELECT id,platform,target,created_at,report_json FROM analyses WHERE user_id=? AND platform=? ORDER BY id DESC LIMIT 30",
            (user["id"], plat),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT id,platform,target,created_at,report_json FROM analyses WHERE user_id=? ORDER BY id DESC LIMIT 30",
            (user["id"],),
        ).fetchall()
    conn.close()
    items = []
    for r in rows:
        item = {"id": r["id"], "platform": r["platform"] or _platform_from_url(r["target"]), "target": r["target"], "created_at": r["created_at"]}
        try:
            rep = json.loads(r["report_json"])
            item["nicho"] = rep.get("summary", {}).get("nicho_principal")
            item["videos_analyzed"] = rep.get("summary", {}).get("videos_analyzed")
            ideas = rep.get("ideas_recomendadas_alto_potencial") or []
            if ideas:
                item["idea"] = str(ideas[0].get("idea") or "")[:220]
        except Exception:
            pass
        items.append(item)
    return {"ok": True, "analyses": items}


@app.get("/api/analyses/{analysis_id}")
def get_analysis(analysis_id: int, request: Request):
    user = current_user(request)
    conn = db()
    row = conn.execute("SELECT * FROM analyses WHERE id=? AND user_id=?", (analysis_id, user["id"])).fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Análisis no encontrado")
    d = dict(row)
    d["platform"] = d.get("platform") or _platform_from_url(d.get("target", ""))
    d["report"] = json.loads(d.pop("report_json"))
    return {"ok": True, "analysis": d}


@app.get("/api/analyses/{analysis_id}/to-creator")
def analysis_to_creator(analysis_id: int, request: Request):
    """Devuelve un tema sugerido listo para la pestaña Crear."""
    user = current_user(request)
    conn = db()
    row = conn.execute("SELECT * FROM analyses WHERE id=? AND user_id=?", (analysis_id, user["id"])).fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Análisis no encontrado")
    rep = json.loads(row["report_json"] or "{}")
    s = rep.get("summary") or {}
    ideas = rep.get("ideas_recomendadas_alto_potencial") or []
    idea = ""
    if ideas and isinstance(ideas[0], dict):
        idea = str(ideas[0].get("idea") or "")
    tema = (idea or s.get("nicho_principal") or "").strip()
    hashtags = " ".join([str(x.get("keyword") or "") for x in (s.get("temas_que_mas_vistas_sacan") or [])[:5] if isinstance(x, dict)])
    return {"ok": True, "tema": tema[:250], "nicho": s.get("nicho_principal") or "", "hashtags": hashtags}


# -------------------- Biblioteca de títulos / hashtags --------------------

@app.get("/api/library")
def list_library(request: Request, q: str = ""):
    user = current_user(request)
    conn = db()
    if q.strip():
        like = f"%{q.strip()}%"
        rows = conn.execute(
            "SELECT * FROM title_library WHERE user_id=? AND (niche LIKE ? OR title LIKE ? OR hashtags LIKE ?) ORDER BY id DESC LIMIT 200",
            (user["id"], like, like, like),
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM title_library WHERE user_id=? ORDER BY id DESC LIMIT 200", (user["id"],)).fetchall()
    conn.close()
    return {"ok": True, "items": [dict(r) for r in rows]}


@app.post("/api/library")
async def add_library(request: Request):
    user = current_user(request)
    body = await request.json()
    title = str(body.get("title", "")).strip()
    if not title:
        raise HTTPException(status_code=400, detail="Título requerido")
    niche = str(body.get("niche", "")).strip()
    hashtags = body.get("hashtags", "")
    if isinstance(hashtags, list):
        hashtags = " ".join(hashtags)
    hashtags = str(hashtags).strip()
    notes = str(body.get("notes", "")).strip()
    conn = db()
    cur = conn.execute(
        "INSERT INTO title_library(user_id,niche,title,hashtags,notes,created_at) VALUES(?,?,?,?,?,?)",
        (user["id"], niche, title, hashtags, notes, now_iso()),
    )
    conn.commit()
    item_id = cur.lastrowid
    row = conn.execute("SELECT * FROM title_library WHERE id=? AND user_id=?", (item_id, user["id"])).fetchone()
    conn.close()
    safe_niche = re.sub(r"[^a-zA-Z0-9áéíóúüñÁÉÍÓÚÜÑ_-]+", "_", niche)[:40] or "general"
    p = user_dir(user["id"]) / "titulos_hashtags" / f"{safe_niche}.jsonl"
    with p.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"title": title, "hashtags": hashtags, "notes": notes, "created_at": now_iso()}, ensure_ascii=False) + "\n")
    return {"ok": True, "item": dict(row)}


@app.delete("/api/library/{item_id}")
def delete_library(item_id: int, request: Request):
    user = current_user(request)
    conn = db()
    row = conn.execute("SELECT id FROM title_library WHERE id=? AND user_id=?", (item_id, user["id"])).fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="No encontrado")
    conn.execute("DELETE FROM title_library WHERE id=? AND user_id=?", (item_id, user["id"]))
    conn.commit()
    conn.close()
    return {"ok": True}


# ---------------------------------------------------------------------------
# Director Inteligente
# ---------------------------------------------------------------------------

def _safe_name(name: str) -> str:
    name = os.path.basename(name or "file")
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", name)
    return name[:120] or "file"


def _normalize_script(script: dict[str, Any] | None) -> dict[str, Any]:
    out: dict[str, Any] = json.loads(json.dumps(script or {}, ensure_ascii=False))
    scenes = out.get("escenas") or []
    if not isinstance(scenes, list):
        scenes = []
    clean_scenes: list[dict[str, Any]] = []
    for i, s in enumerate(scenes):
        if not isinstance(s, dict):
            continue
        s["id"] = int(s.get("id") or (i + 1))
        txt = " ".join(str(s.get("texto_voz") or s.get("narracion") or "").split())
        s["texto_voz"] = txt
        s["narracion"] = txt
        kws = []
        for k in s.get("palabras_destacadas") or s.get("highlightWords") or []:
            k = str(k).strip()
            f = sc.fold(k)
            if k and f and f not in sc.STOPWORDS and not sc._is_verb(k):
                if k not in kws:
                    kws.append(k)
        s["palabras_destacadas"] = kws[:4]
        pv = str(s.get("prompt_visual") or s.get("image_prompt") or "").strip()
        s["prompt_visual"] = pv
        s["image_prompt"] = pv
        if not s.get("video_motion_prompt"):
            s["video_motion_prompt"] = ""
        try:
            s["duracion_seg"] = float(s.get("duracion_seg") or 3.0)
        except Exception:
            s["duracion_seg"] = 3.0
        kind = s.get("asset_kind") or ""
        mode = s.get("asset_mode") or ""
        if s.get("asset_file") and (kind in {"image", "video"} or mode in {"image", "video"}):
            s["asset_mode"] = "video" if (kind == "video" or mode == "video") else "image"
        elif not s.get("asset_file"):
            s["asset_mode"] = "auto_2d"
            s["asset_file"] = ""
            s["asset_kind"] = ""
        clean_scenes.append(s)
    out["escenas"] = clean_scenes
    out["narracion_completa"] = " ".join(s["texto_voz"] for s in clean_scenes).strip()
    if not isinstance(out.get("meta"), dict):
        out["meta"] = {}
    return out


def _persist_script_for_project(uid: int, project_id: int, script: dict[str, Any], *, status: str | None = None) -> None:
    pdir = _ensure_project_dirs(uid, project_id)
    (pdir / "guion.json").write_text(json.dumps(script, ensure_ascii=False, indent=2), encoding="utf-8")
    (pdir / "narracion.txt").write_text(str(script.get("narracion_completa") or "").strip() + "\n", encoding="utf-8")


@app.post("/api/director/generate")
def director_generate(
    request: Request,
    tema: str = Form(""),
    duracion_objetivo: str = Form("30"),
    preset: str = Form("docu_3d"),
    modo: str = Form(""),
    texto_manual: str = Form(""),
    usar_reporte: str = Form("false"),
    project_id: int = Form(0),
    voz: str = Form(""),
    escenas_objetivo: str = Form(""),
):
    user = current_user(request)
    tema = (tema or "").strip()
    preset = _valid_preset(preset)
    try:
        dur = int(float(str(duracion_objetivo).strip() or "30"))
    except Exception:
        dur = 30
    dur = max(5, min(240, dur))
    modo_val = _default_mode_for(preset, modo)

    report_ref = None
    if str(usar_reporte).lower() == "true":
        conn = db()
        row = conn.execute("SELECT target, report_json FROM analyses WHERE user_id=? ORDER BY id DESC LIMIT 1", (user["id"],)).fetchone()
        conn.close()
        if row:
            report_ref = row["target"]
            if not tema:
                try:
                    rep = json.loads(row["report_json"])
                    ideas = rep.get("ideas_recomendadas_alto_potencial") or []
                    tema = (str(ideas[0].get("idea")) if ideas else (rep.get("summary") or {}).get("nicho_principal") or "").strip()
                except Exception:
                    tema = ""
    if not tema and not (texto_manual or "").strip():
        # Permitir usar el ejemplo de la biblioteca si el tema queda vacío
        tema = ""

    n_obj: int | None = None
    raw_n = (str(escenas_objetivo or "")).strip()
    if raw_n and raw_n.lower() not in {"auto", "0", "none"}:
        try:
            n_obj = int(float(raw_n))
        except Exception:
            raise HTTPException(status_code=400, detail="La cantidad de escenas debe ser un número entero (o déjala vacía para que la IA recomiende).")

    try:
        script = sc.generate_script(
            tema, dur, preset, texto_manual=texto_manual, usar_reporte=report_ref, escenas_objetivo=n_obj
        )
    except sc.ScriptEngineError as e:
        raise HTTPException(status_code=400, detail=str(e))

    script["meta"]["modo"] = modo_val
    script["meta"]["preset"] = preset
    if preset == "fruti_novela":
        script["meta"]["flujo"] = "director_prompt_flow"
        script["meta"]["flujo_nombre"] = "Director Prompt → Flow"
        script["meta"]["llm_bloqueado"] = True
    for s in script.get("escenas", []):
        s["tecnica_nombre"] = sc.technique_name(s.get("tecnica_elegida", ""))
    script = _normalize_script(script)
    # Guardar como último guion del usuario
    base = user_dir(user["id"]) / "proyectos"
    base.mkdir(parents=True, exist_ok=True)
    (base / "latest_guion.json").write_text(json.dumps(script, ensure_ascii=False, indent=2), encoding="utf-8")
    (base / "latest_narracion.txt").write_text(script["narracion_completa"] + "\n", encoding="utf-8")

    if project_id:
        conn = db()
        row = get_owned_project(conn, user["id"], project_id)
        if not row:
            conn.close()
            raise HTTPException(status_code=404, detail="Proyecto no encontrado")
        voice_val = voz if voz in VALID_VOICES else (row["voice"] or os.getenv("TTS_VOICE", "es-MX-JorgeNeural"))
        conn.execute(
            "UPDATE projects SET script_json=?, topic=?, status=?, preset=?, mode=?, voice=?, updated_at=? WHERE id=? AND user_id=?",
            (
                json.dumps(script, ensure_ascii=False),
                tema or (script.get("meta") or {}).get("tema") or row["topic"] or "",
                "Guion",
                preset,
                modo_val,
                voice_val,
                now_iso(),
                project_id,
                user["id"],
            ),
        )
        conn.commit()
        conn.close()
        _persist_script_for_project(user["id"], project_id, script)

    return {"ok": True, "guion": script}


@app.get("/api/director/current")
def director_current(request: Request, project_id: int = 0):
    user = current_user(request)
    if project_id:
        conn = db()
        row = get_owned_project(conn, user["id"], project_id)
        conn.close()
        if not row:
            raise HTTPException(status_code=404, detail="Proyecto no encontrado")
        script = json.loads(row["script_json"] or "{}")
        return {"ok": True, "guion": script, "project_id": project_id}
    p = user_dir(user["id"]) / "proyectos" / "latest_guion.json"
    if not p.exists():
        raise HTTPException(status_code=404, detail="No hay guion")
    return {"ok": True, "guion": json.loads(p.read_text(encoding="utf-8"))}


@app.post("/api/director/save")
async def director_save(request: Request):
    user = current_user(request)
    body = await request.json()
    guion = body.get("guion")
    project_id = int(body.get("project_id") or 0)
    if not isinstance(guion, dict):
        raise HTTPException(status_code=400, detail="guion inválido")
    guion = _normalize_script(guion)
    if not guion.get("escenas"):
        raise HTTPException(status_code=400, detail="El guion no tiene escenas.")
    meta = guion.setdefault("meta", {})
    meta["preset"] = _valid_preset(meta.get("preset"))
    base = user_dir(user["id"]) / "proyectos"
    base.mkdir(parents=True, exist_ok=True)
    (base / "latest_guion.json").write_text(json.dumps(guion, ensure_ascii=False, indent=2), encoding="utf-8")
    (base / "latest_narracion.txt").write_text(guion["narracion_completa"] + "\n", encoding="utf-8")
    if project_id:
        conn = db()
        row = get_owned_project(conn, user["id"], project_id)
        if not row:
            conn.close()
            raise HTTPException(status_code=404, detail="Proyecto no encontrado")
        modo = (meta.get("modo") or row["mode"] or "auto").strip().lower()
        if modo not in VALID_PRESET_MODES:
            modo = "auto"
        if meta["preset"] == "fruti_novela":
            modo = "asistido"
            meta["flujo"] = "director_prompt_flow"
            meta["flujo_nombre"] = "Director Prompt → Flow"
            meta["llm_bloqueado"] = True
            guion["meta"] = meta
        conn.execute(
            "UPDATE projects SET script_json=?, status=?, preset=?, mode=?, updated_at=? WHERE id=? AND user_id=?",
            (
                json.dumps(guion, ensure_ascii=False),
                "Guion",
                meta["preset"],
                modo,
                now_iso(),
                project_id,
                user["id"],
            ),
        )
        conn.commit()
        conn.close()
        _persist_script_for_project(user["id"], project_id, guion)
    return {"ok": True, "guion": guion}


@app.post("/api/director/resplit")
async def director_resplit(request: Request):
    """Redivide el guion actual en la cantidad de escenas elegida (3-5 s por escena)."""
    user = current_user(request)
    body = await request.json()
    project_id = int(body.get("project_id") or 0)
    if not project_id:
        raise HTTPException(status_code=400, detail="project_id requerido")
    try:
        target_n = int(body.get("escenas_objetivo"))
    except Exception:
        raise HTTPException(status_code=400, detail="Indica cuántas escenas quieres (número entero).")
    conn = db()
    row = get_owned_project(conn, user["id"], project_id)
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Proyecto no encontrado")
    script = json.loads(row["script_json"] or "{}")
    if not script.get("escenas"):
        conn.close()
        raise HTTPException(status_code=400, detail="Este proyecto aún no tiene guion.")
    try:
        new_script = sc.resplit_script(script, target_n)
    except sc.ScriptEngineError as e:
        conn.close()
        raise HTTPException(status_code=400, detail=str(e))
    preset = _valid_preset(row["preset"] or (new_script.get("meta") or {}).get("preset"))
    modo_val = _default_mode_for(preset, row["mode"])
    new_script.setdefault("meta", {})["preset"] = preset
    new_script["meta"]["modo"] = modo_val
    if preset == "fruti_novela":
        new_script["meta"]["flujo"] = "director_prompt_flow"
        new_script["meta"]["flujo_nombre"] = "Director Prompt → Flow"
        new_script["meta"]["llm_bloqueado"] = True
    for s in new_script.get("escenas", []):
        s["tecnica_nombre"] = sc.technique_name(s.get("tecnica_elegida", ""))
    new_script = _normalize_script(new_script)
    conn.execute(
        "UPDATE projects SET script_json=?, status=?, updated_at=? WHERE id=? AND user_id=?",
        (json.dumps(new_script, ensure_ascii=False), "Guion", now_iso(), project_id, user["id"]),
    )
    conn.commit()
    conn.close()
    _persist_script_for_project(user["id"], project_id, new_script)
    base = user_dir(user["id"]) / "proyectos"
    (base / "latest_guion.json").write_text(json.dumps(new_script, ensure_ascii=False, indent=2), encoding="utf-8")
    (base / "latest_narracion.txt").write_text(new_script["narracion_completa"] + "\n", encoding="utf-8")
    return {"ok": True, "guion": new_script}


@app.get("/api/flow/status")
def api_flow_status(request: Request):
    current_user(request)
    return {"ok": True, **flow_status()}


@app.post("/api/projects/{project_id}/scenes/{scene_id}/send-flow")
async def send_scene_to_flow(project_id: int, scene_id: int, request: Request):
    """Envía el prompt de una escena al conector Google Flow MCP (solo si está activo y listo)."""
    user = current_user(request)
    conn = db()
    row = get_owned_project(conn, user["id"], project_id)
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Proyecto no encontrado")
    st = flow_status()
    if not st.get("enabled"):
        raise HTTPException(status_code=400, detail="La integración Google Flow MCP está desactivada. Actívala con FLOW_MCP_ENABLED=true en .env (ver SETUP_WINDOWS.md).")
    if not st.get("ready"):
        raise HTTPException(status_code=400, detail=st.get("message") or "El conector Google Flow MCP no está listo.")
    try:
        body = await request.json() if (request.headers.get("content-length") or "0") not in {"", "0"} else {}
    except Exception:
        body = {}
    flow_type = str(body.get("tipo") or "video").strip().lower()
    if flow_type not in {"video", "image"}:
        flow_type = "video"
    script = json.loads(row["script_json"] or "{}")
    scene = next((s for s in script.get("escenas") or [] if int(s.get("id", -1)) == int(scene_id)), None)
    if not scene:
        raise HTTPException(status_code=404, detail="Escena no encontrada")
    prompt = str(body.get("prompt") or scene.get("prompt_visual") or scene.get("image_prompt") or "").strip()
    if not prompt:
        raise HTTPException(status_code=400, detail="La escena no tiene prompt visual.")
    if flow_type == "video" and scene.get("video_motion_prompt"):
        prompt = prompt + "\n\nAnimación: " + str(scene.get("video_motion_prompt"))
    connector_dir = ROOT / str(st.get("path") or "")
    project_name = re.sub(r"[^A-Za-z0-9_-]+", "_", str(row["name"] or f"proyecto_{project_id}")).strip("_")[:40] or f"proyecto_{project_id}"
    result = _flow_send_scene(connector_dir, str(st.get("entry") or ""), prompt, project_name, int(scene_id), flow_type)
    flow_dir = user_dir(user["id"]) / "media_flow"
    flow_dir.mkdir(parents=True, exist_ok=True)
    log_item = {
        "created_at": now_iso(),
        "project_id": project_id,
        "scene_id": int(scene_id),
        "connector": st.get("connector"),
        "tipo": flow_type,
        "ok": bool(result.get("ok")),
        "result": result,
    }
    with (flow_dir / "envios.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(log_item, ensure_ascii=False) + "\n")
    if not result.get("ok"):
        raise HTTPException(status_code=502, detail=result.get("error") or "El conector Google Flow no respondió correctamente.")
    return {"ok": True, "sent": True, "connector": st.get("connector"), "scene_id": int(scene_id), "result": result}


# ---------------------------------------------------------------------------
# Carga de clips / imágenes por escena (Modo Asistido)
# ---------------------------------------------------------------------------

ALLOWED_IMAGE = {".png", ".jpg", ".jpeg", ".webp"}
ALLOWED_VIDEO = {".mp4", ".mov", ".webm"}
MAX_UPLOAD_MB = 80
MAX_CLIP_SEC = 5.0


@app.post("/api/projects/{project_id}/scenes/{scene_id}/upload")
async def upload_scene_asset(project_id: int, scene_id: int, request: Request, file: UploadFile = File(...)):
    user = current_user(request)
    conn = db()
    row = get_owned_project(conn, user["id"], project_id)
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Proyecto no encontrado")
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_IMAGE | ALLOWED_VIDEO:
        raise HTTPException(status_code=400, detail="Formato no permitido. Usa PNG/JPG/WEBP o MP4/MOV/WEBM.")
    kind = "video" if ext in ALLOWED_VIDEO else "image"
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Archivo vacío.")
    if len(content) > MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(status_code=400, detail=f"Archivo demasiado grande (máx {MAX_UPLOAD_MB} MB).")
    pdir = _ensure_project_dirs(user["id"], project_id) / "media"
    safe = _safe_name(f"scene-{scene_id}-{int(time.time())}{ext}")
    dest = pdir / safe
    dest.write_bytes(content)

    clip_duration = 0.0
    if kind == "video":
        clip_duration = ffprobe_duration(dest)
        if clip_duration <= 0.05:
            try:
                dest.unlink()
            except Exception:
                pass
            raise HTTPException(status_code=400, detail="No se pudo leer el video. Prueba con MP4 (H.264).")
        if clip_duration > MAX_CLIP_SEC + 0.06:
            try:
                dest.unlink()
            except Exception:
                pass
            raise HTTPException(
                status_code=400,
                detail=f"El clip dura {clip_duration:.1f} s y el máximo es {MAX_CLIP_SEC:.0f} s. Recórtalo o usa otro clip.",
            )

    conn = db()
    row = get_owned_project(conn, user["id"], project_id)
    script = json.loads(row["script_json"] or "{}")
    scenes = script.get("escenas", [])
    found = False
    old_file = ""
    for s in scenes:
        if int(s.get("id", -1)) == int(scene_id):
            old_file = str(s.get("asset_file") or "")
            s["asset_file"] = safe
            s["asset_kind"] = kind
            s["asset_mode"] = "video" if kind == "video" else "image"
            s["asset_duration_sec"] = round(clip_duration, 3) if kind == "video" else 0
            found = True
            break
    if not found:
        conn.close()
        try:
            dest.unlink()
        except Exception:
            pass
        raise HTTPException(status_code=404, detail="Escena no encontrada")
    script["escenas"] = scenes
    conn.execute(
        "UPDATE projects SET script_json=?, updated_at=? WHERE id=? AND user_id=?",
        (json.dumps(script, ensure_ascii=False), now_iso(), project_id, user["id"]),
    )
    conn.commit()
    conn.close()
    if old_file and old_file != safe:
        oldp = pdir / _safe_name(old_file)
        if oldp.exists():
            try:
                oldp.unlink()
            except Exception:
                pass
    _persist_script_for_project(user["id"], project_id, script)
    return {
        "ok": True,
        "file": safe,
        "kind": kind,
        "asset_mode": script_scene_mode(kind),
        "asset_duration_sec": round(clip_duration, 3),
    }


def script_scene_mode(kind: str) -> str:
    return "video" if kind == "video" else "image"


@app.post("/api/projects/{project_id}/scenes/{scene_id}/clear-asset")
def clear_scene_asset(project_id: int, scene_id: int, request: Request):
    user = current_user(request)
    conn = db()
    row = get_owned_project(conn, user["id"], project_id)
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Proyecto no encontrado")
    script = json.loads(row["script_json"] or "{}")
    old = ""
    for s in script.get("escenas", []):
        if int(s.get("id", -1)) == int(scene_id):
            old = str(s.get("asset_file") or "")
            s["asset_file"] = ""
            s["asset_kind"] = ""
            s["asset_mode"] = "auto_2d"
            s["asset_duration_sec"] = 0
            break
    conn.execute(
        "UPDATE projects SET script_json=?, updated_at=? WHERE id=? AND user_id=?",
        (json.dumps(script, ensure_ascii=False), now_iso(), project_id, user["id"]),
    )
    conn.commit()
    conn.close()
    if old:
        p = _project_dir(user["id"], project_id) / "media" / _safe_name(old)
        if p.exists():
            try:
                p.unlink()
            except Exception:
                pass
    _persist_script_for_project(user["id"], project_id, script)
    return {"ok": True}


# ---------------------------------------------------------------------------
# Jobs / logs
# ---------------------------------------------------------------------------

@app.get("/api/jobs/active")
def active_job(request: Request):
    user = current_user(request)
    with _state_lock:
        jid = _active_by_user.get(user["id"])
        job = dict(_jobs[jid]) if jid and jid in _jobs else None
        log = list(_logs_by_job.get(jid, [])[-250:]) if jid else []
    return {"ok": True, "job": job, "log": log}


@app.get("/api/jobs/latest")
def latest_job(request: Request):
    """Último trabajo del usuario (aunque ya haya terminado), para mostrar resultado."""
    user = current_user(request)
    with _state_lock:
        mine = [j for j in _jobs.values() if j.get("uid") == user["id"]]
        mine.sort(key=lambda j: j.get("created_at") or 0, reverse=True)
        job = dict(mine[0]) if mine else None
        log = list(_logs_by_job.get(job["id"], [])[-250:]) if job else []
    return {"ok": True, "job": job, "log": log}


@app.get("/api/jobs/{job_id}")
def get_job(job_id: str, request: Request):
    user = current_user(request)
    job = _get_job(job_id)
    if not job or job.get("uid") != user["id"]:
        raise HTTPException(status_code=404, detail="Job no encontrado")
    with _state_lock:
        log = list(_logs_by_job.get(job_id, [])[-400:])
    return {"ok": True, "job": job, "log": log}


@app.post("/api/jobs/{job_id}/cancel")
def cancel_job(job_id: str, request: Request):
    user = current_user(request)
    job = _get_job(job_id)
    if not job or job.get("uid") != user["id"]:
        raise HTTPException(status_code=404, detail="Job no encontrado")
    pid = job.get("pid")
    if not pid:
        raise HTTPException(status_code=400, detail="Job sin PID")
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(int(pid)), "/T", "/F"], capture_output=True)
        else:
            os.killpg(int(pid), signal.SIGTERM)
        _append_log(job_id, "Cancelado por usuario")
        _set_job(job_id, status="cancelled", finished_at=time.time())
        return {"ok": True}
    except ProcessLookupError:
        return {"ok": False, "error": "Proceso no existe"}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": str(e)}


# ---------------------------------------------------------------------------
# Pipeline de render
# ---------------------------------------------------------------------------

def _palette_for(preset: str) -> dict[str, str]:
    p = sc.preset_info(preset)
    pal = dict(p.get("paleta") or {})
    defaults = {
        "bg": "#08080c",
        "surface": "#101017",
        "accent": "#E8B44A",
        "accent2": "#B8862F",
        "text": "#FFFFFF",
        "muted": "#B9B2A2",
        "highlight": "#FFD24A",
        "chip_bg": "#0B0B10",
        "chip_border": "#E8B44A",
    }
    for k, v in defaults.items():
        pal.setdefault(k, v)
    return pal


def _qa_luma(path: Path) -> float | None:
    try:
        from PIL import Image  # type: ignore

        with Image.open(path) as im:
            g = im.convert("L").resize((24, 24))
            px = list(g.getdata())
            return round(sum(px) / max(1, len(px)), 2)
    except Exception:
        return None


def _build_render_props(
    uid: int,
    project_id: int,
    script: dict[str, Any],
    preset: str,
    voice: str,
    total_sec: float,
    frames: int,
    *,
    audio_dir: Path,
    public_runtime: Path,
    media_dir: Path,
) -> dict[str, Any]:
    fps = 30
    p_info = sc.preset_info(preset)
    meta = script.get("meta") or {}
    scenes = script.get("escenas") or []

    # 1) Copiar assets de escena al runtime público de Remotion
    for i, s in enumerate(scenes):
        fname = str(s.get("asset_file") or "")
        # Faceless: descarga automática de medios libres si no hay asset cargado
        if (not fname) and preset == "faceless" and str(s.get("asset_mode") or "auto_2d") == "auto_2d":
            try:
                fetched = sc.fetch_faceless_scene_media(s, media_dir, i)
            except Exception:
                fetched = None
            if fetched:
                s.update({k: v for k, v in fetched.items() if v})
                fname = str(s.get("asset_file") or "")
        if fname:
            src = media_dir / _safe_name(fname)
            if src.exists():
                (public_runtime / "media").mkdir(parents=True, exist_ok=True)
                (public_runtime / "media" / _safe_name(fname)).write_bytes(src.read_bytes())
                s["asset_src"] = f"/runtime/u{uid}/p{project_id}/media/{_safe_name(fname)}"
            else:
                s["asset_src"] = ""
                s["asset_mode"] = "auto_2d"
        else:
            s["asset_src"] = ""
            if s.get("asset_mode") in {"video", "image"}:
                s["asset_mode"] = "auto_2d"

    # 2) Captions: resaltar solo palabras reales y ajustar al audio total
    captions_raw = audio_dir / "captions.json"
    pub_audio = public_runtime / "audio"
    pub_audio.mkdir(parents=True, exist_ok=True)
    all_keywords: list[str] = []
    for s in scenes:
        all_keywords.extend([str(k) for k in (s.get("palabras_destacadas") or [])])
    captions = sc.filter_caption_highlights(
        captions_raw,
        keywords=all_keywords,
        total_ms=int(round(total_sec * 1000)),
        out_path=pub_audio / "captions.json",
    )
    if not captions:
        (pub_audio / "captions.json").write_text(json.dumps({"captions": [], "count": 0}, ensure_ascii=False), encoding="utf-8")

    # 3) Límites reales de escena desde las palabras
    bounds = sc.scene_boundaries_from_captions(scenes, captions, total_sec)
    scenes_props = []
    for i, s in enumerate(scenes):
        start = float(bounds[i]) if i < len(bounds) else 0.0
        end = float(bounds[i + 1]) if i + 1 < len(bounds) else total_sec
        dur = max(0.4, round(end - start, 3))
        mode = s.get("asset_mode") or "auto_2d"
        fname = s.get("asset_file") or ""
        if mode == "video" and fname:
            asset_mode = "video"
        elif mode == "image" and fname:
            asset_mode = "image"
        else:
            asset_mode = "auto_2d"
        scenes_props.append(
            {
                "id": int(s.get("id") or (i + 1)),
                "durationSec": dur,
                "type": s.get("variant") or s.get("tipo_escena") or "piramides",
                "variant": s.get("variant") or "",
                "narration": s.get("texto_voz") or s.get("narracion") or "",
                "highlightWords": [str(k) for k in (s.get("palabras_destacadas") or [])],
                "technique": s.get("tecnica_elegida") or "",
                "why": s.get("por_que") or "",
                "assetMode": asset_mode,
                "assetSrc": s.get("asset_src") or "",
                "assetDurationSec": float(s.get("asset_duration_sec") or 0),
                "overlay": s.get("overlay") or {},
                "sfx": s.get("sfx"),
            }
        )
        s["duracion_seg"] = dur
        s["start_sec"] = round(start, 3)
        script.setdefault("meta", {})["preset"] = preset

    props = {
        "title": meta.get("tema") or "Proyecto",
        "preset": preset,
        "palette": _palette_for(preset),
        "fps": fps,
        "width": 1080,
        "height": 1920,
        "totalDurationSec": total_sec,
        "durationInFrames": frames,
        "audioSrc": f"/runtime/u{uid}/p{project_id}/audio/voice.wav",
        "captionsSrc": f"/runtime/u{uid}/p{project_id}/audio/captions.json",
        "sfxEnabled": bool(p_info.get("sfx")),
        "scenes": scenes_props,
        "safeZones": {"top": 240, "sides": 120, "bottom": 320},
    }
    return props


@app.post("/api/render")
def render_project(
    request: Request,
    project_id: int = Form(...),
    mode: str = Form("preview"),
    voice: str = Form("es-MX-JorgeNeural"),
):
    user = current_user(request)
    mode = "final" if mode == "final" else "preview"
    if voice not in VALID_VOICES:
        raise HTTPException(status_code=400, detail="Voz inválida")
    conn = db()
    row = get_owned_project(conn, user["id"], int(project_id))
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Proyecto no encontrado")
    script0 = json.loads(row["script_json"] or "{}")
    if not script0.get("escenas"):
        raise HTTPException(status_code=400, detail="El proyecto no tiene guion. Genera uno en Crear.")

    uid = user["id"]
    pid = int(project_id)

    def task(job_id: str):
        _set_job(job_id, project_id=pid, mode=mode, preset=row["preset"] or "docu_3d")
        conn_local = db()
        prow = get_owned_project(conn_local, uid, pid)
        conn_local.close()
        if not prow:
            raise RuntimeError("Proyecto no encontrado")
        script = _normalize_script(json.loads(prow["script_json"] or "{}"))
        if not script.get("escenas"):
            raise RuntimeError("El proyecto no tiene escenas.")
        preset = _valid_preset(prow["preset"] or (script.get("meta") or {}).get("preset"))
        meta = script.setdefault("meta", {})
        meta["preset"] = preset
        meta["modo"] = prow["mode"] or meta.get("modo") or "auto"
        rate = str(meta.get("rate") or "+0%")
        if not re.fullmatch(r"[+-]?\d+%", rate):
            rate = "+0%"
        try:
            target = float(meta.get("duracion_objetivo_seg")) if meta.get("duracion_objetivo_seg") else None
        except Exception:
            target = None

        base = _ensure_project_dirs(uid, pid)
        audio_dir = base / "audio"
        media_dir = base / "media"
        public_runtime = ROOT / "video-studio" / "public" / "runtime" / f"u{uid}" / f"p{pid}"
        if public_runtime.exists():
            shutil.rmtree(public_runtime, ignore_errors=True)
        (public_runtime / "media").mkdir(parents=True, exist_ok=True)
        (public_runtime / "audio").mkdir(parents=True, exist_ok=True)

        narr = script["narracion_completa"]
        (base / "guion.json").write_text(json.dumps(script, ensure_ascii=False, indent=2), encoding="utf-8")
        (base / "narracion.txt").write_text(narr + "\n", encoding="utf-8")

        # 1) Voz + normalización + alineación
        py = venv_python()
        _append_log(job_id, f"Proyecto {pid} · preset={preset} · modo={meta.get('modo')} · rate={rate} · voz={voice}")
        cmd_audio = [
            py,
            str(ROOT / "audio-pipeline" / "run_pipeline.py"),
            "--script",
            str(base / "narracion.txt"),
            "--voice",
            voice,
            "--model",
            os.getenv("ALIGN_MODEL", "small"),
            "--outdir",
            str(audio_dir),
            "--rate",
            rate,
        ]
        rc = _run_cmd(job_id, cmd_audio, cwd=ROOT / "audio-pipeline")
        if rc != 0:
            raise RuntimeError("Falló el pipeline de voz/alineación. Revisa los logs.")
        voice_norm = audio_dir / "voice_norm.wav"
        if not voice_norm.exists():
            raise RuntimeError("No se generó voice_norm.wav")

        voice_d = wav_duration(voice_norm)
        timing = compute_timing(voice_d, target, 30)
        total_sec = timing["total_sec"]
        frames = timing["frames"]
        tail = timing["tail_sec"]
        _append_log(
            job_id,
            f"Voz: {voice_d:.3f}s · objetivo: {target if target else 'libre'} · cola: {tail:.3f}s · video: {total_sec:.3f}s ({frames} frames)",
        )

        # 2) Voz con cola exacta de silencio (<= 0.5 s)
        padded = audio_dir / "voice_padded.wav"
        final_d = pad_wav_exact(voice_norm, padded, tail)
        shutil.copyfile(padded, public_runtime / "audio" / "voice.wav")

        # 3) Props (captions, escenas, paleta, sfx)
        props = _build_render_props(
            uid,
            pid,
            script,
            preset,
            voice,
            total_sec,
            frames,
            audio_dir=audio_dir,
            public_runtime=public_runtime,
            media_dir=media_dir,
        )
        props_path = base / "render_props.json"
        props_path.write_text(json.dumps(props, ensure_ascii=False, indent=2), encoding="utf-8")
        (base / "guion.json").write_text(json.dumps(script, ensure_ascii=False, indent=2), encoding="utf-8")

        # 4) Render Remotion (2D/SVG fallback, sin GPU)
        out_name = f"{mode}-{int(time.time())}.mp4"
        out_path = base / "renders" / out_name
        cmd = _npx_prefix() + [
            "remotion",
            "render",
            "StudioComposition",
            str(out_path),
            "--props",
            str(props_path),
            "--gl=swangle",
            "--concurrency=1",
            "--log=error",
        ]
        if mode == "preview":
            cmd.append("--scale=0.5")
        else:
            cmd += ["--codec=h264", "--audio-codec=aac"]
        env = os.environ.copy()
        if "--max-old-space-size" not in (env.get("NODE_OPTIONS") or ""):
            env["NODE_OPTIONS"] = ((env.get("NODE_OPTIONS") or "") + " --max-old-space-size=1536").strip()
        rc = _run_cmd(job_id, cmd, cwd=ROOT / "video-studio", env=env)
        if rc != 0 or not out_path.exists():
            raise RuntimeError("Falló el render de Remotion. Revisa los logs.")

        # 5) 3 fotogramas QA: inicio, medio, final
        frames_dir = base / "frames_qa"
        for old in list(frames_dir.glob("qa_*.png")) + list(frames_dir.glob("frame_*.png")):
            try:
                old.unlink()
            except Exception:
                pass
        frame_specs = [
            ("qa_01_inicio.png", min(1.0, max(0.2, total_sec * 0.10))),
            ("qa_02_medio.png", total_sec * 0.5),
            ("qa_03_final.png", max(0.3, total_sec - min(1.2, total_sec * 0.12))),
        ]
        scale_vf = "scale=540:960:flags=lanczos" if mode == "preview" else "scale=1080:1920:flags=lanczos"
        for fname, ts in frame_specs:
            cmd_fr = [
                _tool("ffmpeg"),
                "-hide_banner",
                "-loglevel", "error",
                "-y",
                "-ss",
                f"{ts:.3f}",
                "-i",
                str(out_path),
                "-frames:v",
                "1",
                "-vf",
                scale_vf,
                str(frames_dir / fname),
            ]
            _run_cmd(job_id, cmd_fr, cwd=ROOT / "video-studio")

        qa_frames = [p.name for p in sorted(frames_dir.glob("qa_*.png"))]
        lumas = {p.name: _qa_luma(p) for p in sorted(frames_dir.glob("qa_*.png"))}
        probe = probe_video(out_path)
        black = [name for name, val in lumas.items() if val is not None and val < 5.0]
        used_assets = sum(1 for s in script["escenas"] if (s.get("asset_mode") in {"video", "image"} and s.get("asset_src")))
        qa = {
            "frames": qa_frames,
            "frame_times_sec": {name: round(ts, 3) for name, ts in frame_specs},
            "luma": lumas,
            "black_frames": black,
            "safe_zones": {"top_px_min": 240, "sides_px_min": 120},
            "render_mode": mode,
            "preset": preset,
            "project_mode": meta.get("modo"),
            "voice_duration": round(voice_d, 3),
            "padded_voice_duration": round(final_d, 3),
            "tail_duration": round(tail, 3),
            "expected_video_duration": round(total_sec, 3),
            "duration_in_frames": frames,
            "video": probe,
            "exact_10s": bool(abs(probe.get("format_duration", 0) - 10.0) <= 0.05 and frames == 300),
            "target_duration": target,
            "assets_uploaded_scenes": used_assets,
            "visual_engine": "2D/SVG fallback (sin GPU)",
            "ok": len(qa_frames) == 3 and not black,
        }
        _append_log(
            job_id,
            f"QA: video={probe.get('format_duration')}s · audio={probe.get('audio_duration')}s · frames={probe.get('nb_frames')} · luma={lumas}",
        )

        # 6) Estado y registro
        conn2 = db()
        conn2.execute(
            "UPDATE projects SET status=?, voice=?, updated_at=? WHERE id=? AND user_id=?",
            ("Listo" if mode == "final" else "Render", voice, now_iso(), pid, uid),
        )
        conn2.execute(
            "INSERT INTO renders(user_id,project_id,mode,status,output_path,qa_json,preset,video_duration,voice_duration,created_at,finished_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            (
                uid,
                pid,
                mode,
                "done",
                str(out_path),
                json.dumps(qa, ensure_ascii=False),
                preset,
                float(probe.get("format_duration") or total_sec),
                round(voice_d, 3),
                now_iso(),
                now_iso(),
            ),
        )
        conn2.commit()
        conn2.close()
        _set_job(job_id, status="done", output=str(out_path), output_name=out_name, qa=qa, finished_at=time.time())

    return _start_job(uid, f"render-{mode}", task)


# ---------------------------------------------------------------------------
# Servir medios (estrictamente por usuario)
# ---------------------------------------------------------------------------

@app.get("/media/user/{user_id}/project/{project_id}/asset/{filename}")
def media_asset(user_id: int, project_id: int, filename: str, request: Request):
    user = current_user(request)
    if user["id"] != user_id:
        raise HTTPException(status_code=403, detail="Acceso denegado")
    conn = db()
    row = get_owned_project(conn, user["id"], project_id)
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="No encontrado")
    p = _project_dir(user["id"], project_id) / "media" / _safe_name(filename)
    if not p.exists():
        raise HTTPException(status_code=404, detail="Archivo no encontrado")
    suf = p.suffix.lower()
    mt = mimetypes.guess_type(p.name)[0] or ("video/mp4" if suf in {".mp4", ".mov", ".webm"} else "image/png")
    return FileResponse(str(p), media_type=mt)


@app.get("/media/user/{user_id}/project/{project_id}/render/{filename}")
def media_render(user_id: int, project_id: int, filename: str, request: Request, download: int = 0):
    user = current_user(request)
    if user["id"] != user_id:
        raise HTTPException(status_code=403, detail="Acceso denegado")
    conn = db()
    row = get_owned_project(conn, user["id"], project_id)
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="No encontrado")
    p = _project_dir(user["id"], project_id) / "renders" / _safe_name(filename)
    if not p.exists():
        raise HTTPException(status_code=404, detail="Render no encontrado")
    headers = {"Content-Disposition": f'attachment; filename="{p.name}"'} if download else {"Accept-Ranges": "bytes"}
    return FileResponse(str(p), media_type="video/mp4", filename=p.name, headers=headers)


@app.get("/media/user/{user_id}/project/{project_id}/frame/{filename}")
def media_frame(user_id: int, project_id: int, filename: str, request: Request):
    user = current_user(request)
    if user["id"] != user_id:
        raise HTTPException(status_code=403, detail="Acceso denegado")
    conn = db()
    row = get_owned_project(conn, user["id"], project_id)
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="No encontrado")
    p = _project_dir(user["id"], project_id) / "frames_qa" / _safe_name(filename)
    if not p.exists():
        raise HTTPException(status_code=404, detail="Frame no encontrado")
    return FileResponse(str(p), media_type="image/png")


@app.get("/api/projects/{project_id}/gallery")
def project_gallery(project_id: int, request: Request):
    user = current_user(request)
    conn = db()
    row = get_owned_project(conn, user["id"], project_id)
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Proyecto no encontrado")
    meta_by_name: dict[str, dict[str, Any]] = {}
    try:
        for r in conn.execute(
            "SELECT output_path, mode, preset, video_duration, voice_duration, qa_json, created_at FROM renders WHERE user_id=? AND project_id=? ORDER BY id DESC",
            (user["id"], project_id),
        ).fetchall():
            nm = Path(str(r["output_path"] or "")).name
            if nm and nm not in meta_by_name:
                try:
                    qa = json.loads(r["qa_json"] or "{}")
                except Exception:
                    qa = {}
                meta_by_name[nm] = {
                    "mode": r["mode"],
                    "preset": r["preset"],
                    "video_duration": r["video_duration"],
                    "voice_duration": r["voice_duration"],
                    "qa": qa,
                }
    except Exception:
        pass
    conn.close()
    base = _project_dir(user["id"], project_id)
    renders = []
    rdir = base / "renders"
    if rdir.exists():
        for p in sorted(rdir.glob("*.mp4"), key=lambda x: x.stat().st_mtime, reverse=True):
            meta = meta_by_name.get(p.name, {})
            probe = probe_video(p)
            renders.append(
                {
                    "name": p.name,
                    "size_mb": round(p.stat().st_size / 1024 / 1024, 2),
                    "url": f'/media/user/{user["id"]}/project/{project_id}/render/{p.name}',
                    "download_url": f'/media/user/{user["id"]}/project/{project_id}/render/{p.name}?download=1',
                    "mtime": int(p.stat().st_mtime),
                    "created_at": meta.get("created_at") or "",
                    "mode": meta.get("mode") or ("final" if p.name.startswith("final") else "preview"),
                    "preset": meta.get("preset") or row["preset"],
                    "video_duration": probe.get("format_duration") or meta.get("video_duration") or 0,
                    "audio_duration": probe.get("audio_duration") or 0,
                    "voice_duration": meta.get("voice_duration") or 0,
                    "qa": meta.get("qa") or {},
                }
            )
    frames = []
    fdir = base / "frames_qa"
    if fdir.exists():
        for p in sorted(fdir.glob("qa_*.png")) + sorted(fdir.glob("frame_*.png")):
            frames.append({"name": p.name, "url": f'/media/user/{user["id"]}/project/{project_id}/frame/{p.name}'})
    return {"ok": True, "renders": renders, "frames": frames, "preset": row["preset"], "mode": row["mode"]}


@app.get("/api/projects/{project_id}/audio-status")
def project_audio_status(project_id: int, request: Request):
    user = current_user(request)
    conn = db()
    row = get_owned_project(conn, user["id"], project_id)
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Proyecto no encontrado")
    base = _project_dir(user["id"], project_id)
    voice = base / "audio" / "voice_norm.wav"
    caps = base / "audio" / "captions.json"
    return {
        "ok": True,
        "has_audio": voice.exists(),
        "has_captions": caps.exists(),
        "voice_duration": round(wav_duration(voice), 3) if voice.exists() else 0,
    }


@app.get("/api/projects/{project_id}/media")
def project_media(project_id: int, request: Request):
    """Lista los archivos de media del proyecto (para vista previa en Escenas)."""
    user = current_user(request)
    conn = db()
    row = get_owned_project(conn, user["id"], project_id)
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Proyecto no encontrado")
    media_dir = _project_dir(user["id"], project_id) / "media"
    items = []
    if media_dir.exists():
        for p in sorted(media_dir.iterdir()):
            if p.is_file():
                items.append(
                    {
                        "name": p.name,
                        "url": f'/media/user/{user["id"]}/project/{project_id}/asset/{p.name}',
                        "kind": "video" if p.suffix.lower() in ALLOWED_VIDEO else "image",
                    }
                )
    return {"ok": True, "media": items}


# ---------------------------------------------------------------------------
# Canales guardados (Espía)
# ---------------------------------------------------------------------------

@app.get("/api/channels")
def list_channels(request: Request, platform: str = ""):
    user = current_user(request)
    conn = db()
    if platform:
        rows = conn.execute(
            "SELECT * FROM saved_channels WHERE user_id=? AND platform=? ORDER BY id DESC", (user["id"], platform)
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM saved_channels WHERE user_id=? ORDER BY id DESC", (user["id"],)).fetchall()
    conn.close()
    return {"ok": True, "channels": [dict(r) for r in rows]}


@app.post("/api/channels")
async def add_channel(request: Request):
    user = current_user(request)
    body = await request.json()
    platform = str(body.get("platform", "youtube")).strip().lower()
    if platform not in {"youtube", "tiktok"}:
        platform = "youtube"
    name = str(body.get("name", "")).strip() or ("Canal YouTube" if platform == "youtube" else "Cuenta TikTok")
    url = str(body.get("url", "")).strip()
    if not url:
        raise HTTPException(status_code=400, detail="URL requerida")
    notes = str(body.get("notes", "")).strip()
    conn = db()
    cur = conn.execute(
        "INSERT INTO saved_channels(user_id,platform,name,url,notes,created_at) VALUES(?,?,?,?,?,?)",
        (user["id"], platform, name, url, notes, now_iso()),
    )
    conn.commit()
    row = conn.execute("SELECT * FROM saved_channels WHERE id=? AND user_id=?", (cur.lastrowid, user["id"])).fetchone()
    conn.close()
    return {"ok": True, "channel": dict(row)}


@app.delete("/api/channels/{channel_id}")
def delete_channel(channel_id: int, request: Request):
    user = current_user(request)
    conn = db()
    row = conn.execute("SELECT id FROM saved_channels WHERE id=? AND user_id=?", (channel_id, user["id"])).fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="No encontrado")
    conn.execute("DELETE FROM saved_channels WHERE id=? AND user_id=?", (channel_id, user["id"]))
    conn.commit()
    conn.close()
    return {"ok": True}


# ---------------------------------------------------------------------------
# Guía y salud
# ---------------------------------------------------------------------------

@app.get("/guia", response_class=HTMLResponse)
def guia(request: Request):
    return templates.TemplateResponse(request, "guia.html", {})


@app.get("/api/health")
def health():
    return {"ok": True, "app": "Video Studio Pro", "version": "3.0", "presets": len(VALID_PRESETS)}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app:app", host="0.0.0.0", port=8080, reload=False)
