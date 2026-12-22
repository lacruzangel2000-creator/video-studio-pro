#!/usr/bin/env python3
"""Lanzador portable del panel Video Studio Pro (Windows / macOS / Linux).

- Arranca el servidor web local (uvicorn) en http://localhost:8080
- Abre el navegador automáticamente
- Opcional: crea un túnel público con cloudflared (--share) para usarlo desde el celular

Uso:
  python tools/launch_studio.py                # local + navegador
  python tools/launch_studio.py --share        # local + túnel público (si hay cloudflared)
  python tools/launch_studio.py --no-browser --port 8080
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB_DIR = ROOT / "web-studio"
ENV = ROOT / ".env"


def load_env() -> None:
    if not ENV.exists():
        return
    try:
        for line in ENV.read_text(encoding="utf-8").splitlines():
            s = line.strip()
            if not s or s.startswith("#") or "=" not in s:
                continue
            k, v = s.split("=", 1)
            k = k.strip()
            if k and k not in os.environ:
                os.environ[k] = v.strip()
    except Exception:
        pass


def port_open(host: str, port: int) -> bool:
    try:
        with socket.create_connection((host, port), timeout=0.6):
            return True
    except Exception:
        return False


def health_ok(port: int) -> bool:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health", timeout=1.2) as r:
            return r.status == 200
    except Exception:
        return False


def lan_ips() -> list[str]:
    ips: set[str] = set()
    try:
        hostname = socket.gethostname()
        for info in socket.getaddrinfo(hostname, None, socket.AF_INET):
            ip = info[4][0]
            if ip and not ip.startswith("127."):
                ips.add(ip)
    except Exception:
        pass
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ips.add(s.getsockname()[0])
        s.close()
    except Exception:
        pass
    return sorted(ips)


def find_cloudflared() -> str:
    exe = shutil.which("cloudflared") or shutil.which("cloudflared.exe")
    if exe:
        return exe
    for cand in (ROOT / "tools" / "cloudflared.exe", ROOT / "tools" / "cloudflared", ROOT / "cloudflared.exe"):
        if cand.exists():
            return str(cand)
    return ""


def main() -> int:
    ap = argparse.ArgumentParser(description="Inicia el panel Video Studio Pro")
    ap.add_argument("--host", default="0.0.0.0")
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--no-browser", action="store_true")
    ap.add_argument("--share", action="store_true", help="Abrir túnel público con cloudflared")
    args = ap.parse_args()
    load_env()

    port = args.port
    url_local = f"http://localhost:{port}"
    procs: list[subprocess.Popen] = []

    if health_ok(port):
        print(f"[ok] El estudio ya está corriendo en {url_local}")
        if not args.no_browser:
            webbrowser.open(url_local)
        return 0
    if port_open("127.0.0.1", port):
        print(f"[error] El puerto {port} está ocupado por otro programa. Usa --port 8081.")
        return 1

    print("== Video Studio Pro ==")
    print("Iniciando servidor...")
    env = os.environ.copy()
    env.setdefault("PYTHONUTF8", "1")
    cmd = [
        sys.executable, "-m", "uvicorn", "app:app",
        "--host", args.host, "--port", str(port),
        "--app-dir", str(WEB_DIR),
    ]
    creationflags = 0
    if os.name == "nt":
        creationflags = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    server = subprocess.Popen(cmd, cwd=str(ROOT), env=env, creationflags=creationflags)
    procs.append(server)

    ok = False
    for _ in range(80):
        if health_ok(port):
            ok = True
            break
        if server.poll() is not None:
            break
        time.sleep(0.5)
    if not ok:
        print("[error] El servidor no respondió. Revisa que hayas ejecutado INSTALAR_EN_WINDOWS.bat y que el puerto esté libre.")
        try:
            server.terminate()
        except Exception:
            pass
        return 1

    print("")
    print("  Estudio listo en esta PC:   " + url_local)
    for ip in lan_ips():
        print(f"  Desde tu celular (misma WiFi): http://{ip}:{port}")
    print("")
    if not args.no_browser:
        try:
            webbrowser.open(url_local)
        except Exception:
            pass
    print("Deja esta ventana abierta mientras usas el estudio. Para salir: Ctrl+C o cierra la ventana.")

    cf = None
    if args.share:
        cf_path = find_cloudflared()
        if not cf_path:
            print("[aviso] No se encontró cloudflared. Descárgalo en https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/ y agrégalo al PATH (o copia cloudflared.exe a la carpeta tools\\).")
        else:
            cf = subprocess.Popen(
                [cf_path, "tunnel", "--no-autoupdate", "--url", f"http://localhost:{port}"],
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace",
            )
            procs.append(cf)

            def read_cf() -> None:
                assert cf is not None and cf.stdout is not None
                shown = False
                for line in cf.stdout:
                    m = re.search(r"https://[a-zA-Z0-9-]+\.trycloudflare\.com", line)
                    if m and not shown:
                        shown = True
                        print("")
                        print("  URL PÚBLICA (cámbiala al reiniciar): " + m.group(0))
                        print("  Ábrela desde el celular (datos/WiFi) e inicia sesión.")
                        print("")

            threading.Thread(target=read_cf, daemon=True).start()

    try:
        while True:
            rc = server.poll()
            if rc is not None:
                print(f"[aviso] El servidor terminó (código {rc}).")
                break
            time.sleep(1.0)
    except KeyboardInterrupt:
        print("\nCerrando estudio...")
    finally:
        for p in procs:
            try:
                if p.poll() is None:
                    p.terminate()
            except Exception:
                pass
        time.sleep(0.5)
        for p in procs:
            try:
                if p.poll() is None:
                    p.kill()
            except Exception:
                pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
