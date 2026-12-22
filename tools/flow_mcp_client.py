#!/usr/bin/env python3
"""Cliente MCP mínimo (stdio, JSON-RPC 2.0) para enviar un prompt a Google Flow.

Lo usa el botón opcional «Enviar a Flow» del panel cuando FLOW_MCP_ENABLED=true
y el conector (google-flow-browser-mcp o flow-mcp) está instalado. No usa
dependencias externas: habla con el servidor MCP por stdin/stdout.

Uso:
  python tools/flow_mcp_client.py --connector RUTA --entry src/index.js \
      --prompt "..." --project MiVideo --scene 1 --type video

Imprime en la última línea un JSON: {"ok": bool, "tool": "...", "result": ...}
"""
from __future__ import annotations

import argparse
import json
import os
import queue
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path


def _extract_text(result: dict) -> str:
    parts: list[str] = []
    for item in result.get("content") or []:
        if isinstance(item, dict) and item.get("type") == "text":
            parts.append(str(item.get("text") or ""))
    structured = result.get("structuredContent")
    if not parts and structured is not None:
        parts.append(json.dumps(structured, ensure_ascii=False))
    return "\n".join(parts).strip()


def _parse_text(text: str):
    try:
        return json.loads(text)
    except Exception:
        return text


class McpStdioClient:
    def __init__(self, cmd: list[str], cwd: Path, timeout: float = 75.0):
        self.cmd = cmd
        self.cwd = cwd
        self.timeout = timeout
        self.proc: subprocess.Popen[str] | None = None
        self.lines: queue.Queue[str | None] = queue.Queue()
        self._next_id = 0

    def start(self) -> None:
        self.proc = subprocess.Popen(
            self.cmd,
            cwd=str(self.cwd),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
            env={**os.environ, "NO_COLOR": "1"},
        )

        def reader() -> None:
            assert self.proc and self.proc.stdout
            for line in self.proc.stdout:
                self.lines.put(line.rstrip("\r\n"))
            self.lines.put(None)

        threading.Thread(target=reader, daemon=True).start()

    def send(self, obj: dict) -> None:
        assert self.proc and self.proc.stdin
        self.proc.stdin.write(json.dumps(obj, ensure_ascii=False) + "\n")
        self.proc.stdin.flush()

    def request(self, method: str, params: dict | None = None, wait: bool = True) -> dict:
        self._next_id += 1
        rid = self._next_id
        msg: dict = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            msg["params"] = params
        if wait:
            msg["id"] = rid
        self.send(msg)
        if not wait:
            return {"ok": True}
        deadline = time.time() + self.timeout
        while time.time() < deadline:
            remaining = max(0.1, deadline - time.time())
            try:
                line = self.lines.get(timeout=min(remaining, 1.0))
            except queue.Empty:
                if self.proc and self.proc.poll() is not None and self.lines.empty():
                    err = ""
                    try:
                        err = (self.proc.stderr.read() or "")[-500:] if self.proc.stderr else ""
                    except Exception:
                        pass
                    raise RuntimeError(f"El conector terminó antes de responder ({method}). {err}".strip())
                continue
            if line is None:
                raise RuntimeError(f"El conector cerró la salida antes de responder ({method}).")
            raw = line.strip()
            if not raw:
                continue
            if raw.lower().startswith("content-length:"):
                # Framing LSP: leer la línea en blanco y el cuerpo JSON.
                continue
            if raw.startswith("{"):
                try:
                    data = json.loads(raw)
                except Exception:
                    continue
                if isinstance(data, dict) and data.get("id") == rid:
                    if "error" in data:
                        err = data.get("error") or {}
                        raise RuntimeError(str(err.get("message") or err))
                    return data.get("result") or {}
            # Ignora logs o notificaciones que no correspondan a esta petición.
        raise TimeoutError(f"Tiempo de espera agotado esperando respuesta de {method}.")

    def close(self) -> None:
        if not self.proc:
            return
        try:
            if self.proc.stdin:
                self.proc.stdin.close()
        except Exception:
            pass
        try:
            self.proc.terminate()
            self.proc.wait(timeout=2)
        except Exception:
            try:
                self.proc.kill()
            except Exception:
                pass


def send_to_flow(
    connector: Path,
    entry: str,
    prompt: str,
    project: str,
    scene: int,
    flow_type: str = "video",
    timeout: float = 75.0,
) -> dict:
    entry_path = connector / entry
    if not entry_path.exists():
        return {"ok": False, "error": f"No se encontró el entrypoint del conector: {entry_path}"}
    node = shutil.which("node") or shutil.which("node.exe")
    if not node:
        return {"ok": False, "error": "Node.js no está instalado o no está en el PATH."}
    client = McpStdioClient([node, str(entry_path)], connector, timeout=timeout)
    try:
        client.start()
        init = client.request(
            "initialize",
            {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "video-studio-pro", "version": "1.0"},
            },
        )
        client.request("notifications/initialized", wait=False)
        tools_res = client.request("tools/list", {})
        tool_names = [str(t.get("name")) for t in (tools_res.get("tools") or []) if isinstance(t, dict)]
        tool = ""
        args: dict = {}
        ftype = "image" if flow_type == "image" else "video"
        max_credits = int(os.getenv("FLOW_MCP_MAX_CREDITS", "25") or "25")
        if "flow_generate" in tool_names:
            # Conector GTAI-1/flow-mcp: genera una lista de escenas (video o imagen).
            tool = "flow_generate"
            scene_payload: dict = {"prompt": prompt, "type": ftype, "aspect_ratio": "9:16"}
            if ftype == "video":
                scene_payload["duration"] = 5
            args = {"project": project, "scenes": [scene_payload], "max_credits": max_credits}
        elif ftype == "video" and "flow_generate_video" in tool_names:
            # Conector TMSSS05/google-flow-browser-mcp: prepara el video en Flow.
            tool = "flow_generate_video"
            args = {"prompt": prompt, "ratio": "9:16", "duration": 5, "project_name": project}
        elif "flow_generate_image" in tool_names:
            tool = "flow_generate_image"
            auto_confirm = (os.getenv("FLOW_MCP_AUTO_CONFIRM") or "").strip().lower() in {"1", "true", "yes", "on"}
            args = {"prompt": prompt, "ratio": "9:16", "auto_confirm": auto_confirm, "project_name": project}
        else:
            return {
                "ok": False,
                "error": "El conector no expone una herramienta de generación compatible (flow_generate / flow_generate_video / flow_generate_image).",
                "tools": tool_names[:30],
            }
        call_res = client.request("tools/call", {"name": tool, "arguments": args})
        text = _extract_text(call_res)
        if call_res.get("isError"):
            return {"ok": False, "tool": tool, "error": text or "El conector devolvió un error.", "connector": str(connector)}
        return {
            "ok": True,
            "tool": tool,
            "connector": str(connector),
            "protocol": (init or {}).get("protocolVersion"),
            "result": _parse_text(text) if text else {},
        }
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc)}
    finally:
        client.close()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--connector", required=True)
    ap.add_argument("--entry", required=True)
    ap.add_argument("--prompt", required=True)
    ap.add_argument("--project", default="VideoStudioPro")
    ap.add_argument("--scene", type=int, default=1)
    ap.add_argument("--type", default="video", choices=["video", "image"])
    ap.add_argument("--timeout", type=float, default=float(os.getenv("FLOW_MCP_TIMEOUT", "75") or "75"))
    ns = ap.parse_args()
    result = send_to_flow(Path(ns.connector), ns.entry, ns.prompt, ns.project, ns.scene, ns.type, ns.timeout)
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
