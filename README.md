# Video Studio Pro (9:16)

Estudio local de videos verticales 1080x1920 (30 fps) en español, con 7 presets, voz edge-tts, subtítulos alineados, render Remotion en CPU (`--gl=swangle --concurrency=1`) y panel web multiusuario local.

## Instalación en Windows (orden para agente)

Ejecutar desde la raíz del repo (PowerShell o CMD), con **Node 18+**, **Python 3.10+** y **FFmpeg/ffprobe** ya en PATH:

```bat
INSTALAR_WINDOWS_AGENT.bat
```

Alternativa PowerShell directa (no interactiva):

```powershell
powershell -ExecutionPolicy Bypass -File tools\windows_agent_install.ps1
```

Esto instala:
- `audio-pipeline/.venv` + dependencias Python (edge-tts, faster-whisper/stable-ts, FastAPI, etc.)
- dependencias Node de `video-studio/` + browser de Remotion
- `.env` local con `SESSION_SECRET` aleatorio (no sobrescribe si ya existe)
- (opcional) conector Google Flow solo si `FLOW_INSTALL=S`

## Iniciar

```bat
INICIAR_ESTUDIO.bat
```

Luego abrir `http://localhost:8080` y crear cuenta local en `/register`.

## Notas
- Sin Wan 2.2 / LTX / modelos pesados de video.
- Render CPU: `--gl=swangle --concurrency=1`.
- Cuentas locales aisladas por `user_id` (SQLite + bcrypt).
- Google Flow MCP es opcional y queda desactivado por defecto.
- Ver `SETUP_WINDOWS.md` y `AGENTS.md` para reglas completas.
