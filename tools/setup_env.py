#!/usr/bin/env python3
"""Crea .env a partir de .env.example en Windows/macOS/Linux sin sobrescribir datos.

Uso:  python tools/setup_env.py
- Si .env no existe: lo crea con contraseñas y SESSION_SECRET aleatorios.
- Si .env existe: no lo toca; solo muestra las cuentas configuradas.
- Comprueba herramientas (node, npm, ffmpeg, ffprobe) y detecta Ollama.
"""
from __future__ import annotations

import os
import secrets
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENV = ROOT / ".env"
EXAMPLE = ROOT / ".env.example"


def _replace_value(lines: list[str], key: str, value: str) -> list[str]:
    out: list[str] = []
    found = False
    for line in lines:
        if line.strip().startswith(f"{key}=") and not line.strip().startswith("#"):
            out.append(f"{key}={value}")
            found = True
        else:
            out.append(line)
    if not found:
        out.append(f"{key}={value}")
    return out


def create_env() -> None:
    if ENV.exists():
        print("[ok] .env ya existe; no se modifica.")
    else:
        if not EXAMPLE.exists():
            raw = "SESSION_SECRET=cambia_esta_clave_de_sesion\nTTS_VOICE=es-MX-JorgeNeural\nALIGN_MODEL=small\nFLOW_MCP_ENABLED=false\n"
        else:
            raw = EXAMPLE.read_text(encoding="utf-8")
        lines = raw.splitlines()
        sec = secrets.token_urlsafe(48)
        lines = _replace_value(lines, "SESSION_SECRET", sec)
        ENV.write_text("\n".join(lines).rstrip("\n") + "\n", encoding="utf-8")
        print("[ok] .env creado.")
        print("     No se crearon cuentas fijas. Al abrir el panel crea tu cuenta gratis con «Crear cuenta».")
    print("[info] Cuentas: registro local gratuito desde /register (sin correo, sin recuperación).")


def tool_version(name: str) -> str:
    exe = shutil.which(name) or shutil.which(name + ".cmd") or shutil.which(name + ".exe")
    if not exe:
        return ""
    try:
        r = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=20)
        out = (r.stdout or r.stderr or "").strip().splitlines()
        return out[0] if out else "instalado"
    except Exception:
        return "instalado"


def main() -> int:
    print("== Video Studio Pro · preparación ==")
    create_env()
    print("Python:", sys.version.split()[0])
    for t in ("node", "npm", "ffmpeg", "ffprobe", "git"):
        v = tool_version(t)
        print(f"  {t}: {v or 'NO ENCONTRADO'}")
    try:
        import urllib.request
        import json
        with urllib.request.urlopen("http://127.0.0.1:11434/api/tags", timeout=0.8) as r:
            data = json.loads(r.read().decode("utf-8", "ignore"))
        models = [m.get("name", "") for m in data.get("models", [])]
        print("Ollama: detectado" + (f" ({', '.join(models[:3])})" if models else " (sin modelos)"))
    except Exception:
        print("Ollama: no detectado (opcional)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
