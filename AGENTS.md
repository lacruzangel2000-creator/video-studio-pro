# AGENTS.md — Video Studio Pro (9:16, móvil, Windows/Linux, sin GPU)

Estudio de videos verticales 9:16 (1080x1920, 30 fps) en español, con 7 estilos visuales (presets), Director Inteligente basado en el catálogo HyperFrames, cuentas locales aisladas (registro gratis en el panel) y render en CPU (`--gl=swangle --concurrency=1`).
Funciona en **Windows** (ver `SETUP_WINDOWS.md`) y en Linux ARM64 sin GPU. No instala Wan 2.2, LTX ni modelos pesados de video.

> **Escenas:** el render usa escenas **2D/SVG animadas** (`video-studio/src/scenes/PresetScenes.tsx`) como motor activo, porque Chrome 144 en ARM64 sin GPU no puede crear contexto WebGL (`BindToCurrentSequence failed`). Las escenas 3D originales (R3F) se conservan como referencia pero no se renderizan. Los presets "3D" se representan con arte 2D/SVG low-poly (fallback 2D, reportado en QA).

## Reglas fijas
- Render siempre con `--gl=swangle --concurrency=1` (`NODE_OPTIONS=--max-old-space-size=1536`).
- Preview: `540x960` (`--scale=0.5`). Final: `1080x1920` H.264/AAC.
- Voz: `es-MX-JorgeNeural` (defecto) o `es-ES-AlvaroNeural` (edge-tts; nunca OpenAI TTS).
- Alineación: `stable-ts` en CPU, modelo por defecto `small`, idioma `es`.
- Captions: filtro estricto `currentMs >= startMs && currentMs < endMs` (nunca congelados ni en bucle); el highlight solo marca palabras clave, cifras o nombres propios reales (jamás artículos/conectores); la caja azul de 4 esquinas es EXCLUSIVA de `infografia_vector`.
- Duración: MP4 = voz + cola máxima 0.5 s (cero silencio muerto). Si la voz entra en el objetivo con cola ≤ 0.5 s, el video dura exactamente el objetivo (p. ej. 10.000 s = 300 frames).
- Escenas de 3–5 s. Overlays 100 % automáticos a partir de la frase real de la escena (dato/banner/cinta/recorte); nunca sellos, píldoras ni contadores inventados.
- Nada de rutas fijas: `ROOT = Path(__file__).resolve().parent.parent`; en Windows el venv es `audio-pipeline/.venv/Scripts/python.exe`.
- Cada usuario tiene espacio aislado en `data/users/<user_id>/` y en SQLite por `user_id`.
- No exponer claves de `.env` (`HASDATA_API_KEY`, `LLM_API_KEY`, etc.).

## Panel web (6 pestañas)
`http://localhost:8080` (o túnel público). Pestañas: **Proyectos, Crear, Escenas, Espía, Galería, Guía**.

1. **Proyectos** — tarjetas con miniatura del preset, estado y acciones (Abrir escenas / Crear guion / Galería / Borrar). `+ Nuevo` crea proyecto con nombre, tema y preset.
2. **Crear** — 7 presets con miniatura fija (`/static/presets/<id>.png`, nunca se regeneran por guion), modo Automático/Asistido (`fruti_novela` fuerza Asistido), tema, duración (10 demo, 16, 30, 60, 120, 180 s), guion manual opcional y **Generar guion**. La cantidad de escenas no es fija: el Director la recomienda y se puede ajustar. Los controles manuales finos quedan en "Opciones avanzadas".
3. **Escenas** — tarjetas por escena con técnica elegida + porqué, 2 botones de copia (texto de voz y prompt visual; más prompt de animación si existe), palabras clave/overlay, y carga de imagen o clip MP4 (máx 5 s) en Modo Asistido. Botones **Preview rápido** y **Render final**. "Opciones avanzadas" plegado: voz, rate, JSON del guion y logs en vivo.
4. **Espía** — YouTube y TikTok en sub-pestañas separadas; analizar canal/video, canales guardados, banco de títulos/hashtags, historial y botón **→ Enviar al creador** (prefija el tema en Crear).
5. **Galería** — reproductor 9:16, metadatos de duración (video/voz/cola), 3 fotogramas QA y descarga MP4.
6. **Guía** — flujo resumido; enlace a `/guia`.

## Arquitectura
- `web-studio/app.py` — FastAPI: auth por sesión, SQLite (`data/studio.db`), registro local con hash seguro, aislamiento por `user_id`, proyectos, Director, uploads, render en background, Galería, Espía, biblioteca, integración Flow opcional.
- `web-studio/studio_core.py` — motor: catálogo (`director_catalog.json`), biblioteca de guiones calibrados (`script_library.json`), motores de guion (LLM → Ollama → manual/biblioteca; **fruti_novela bloqueado a biblioteca/manual + prompts Flow, nunca LLM/Ollama**), recomendación de cantidad de escenas por IA/ritmo (3–5 s, ajustable), splitter, keywords sin stopwords, overlays literales, elección de técnica (máx 1 base + 1–2 apoyos), prompts, captions normalizados y límites.
- `director_catalog.json` — 12 técnicas HyperFrames + 7 presets (paleta, subtítulos, overlays, ritmo, sfx, modo, prioridades).
- `script_library.json` — ejemplos naturales en español por preset (10 s calibrados con TTS y 16 s), con `rate` y `highlights` curados.
- `video-studio/src/compositions/StudioComposition.tsx` — composición activa (props nuevo formato: `preset`, `palette`, `sfxEnabled`, `scenes[]`).
- `video-studio/src/components/Captions.tsx` — subtítulos palabra por palabra por preset; `SceneOverlays.tsx` — overlays automáticos; `video-studio/src/scenes/PresetScenes.tsx` — 7 presets con variantes; `FacelessScene.tsx`.
- `audio-pipeline/` — `generate_tts.py` (edge-tts con `--rate`), `normalize_audio.py` (-14 LUFS / -1 dBTP), `align_captions.py` (timings contiguos sin huecos), `run_pipeline.py`.
- `channel-analyzer/analyze_channel.py` — análisis YouTube/TikTok (yt-dlp, HasData).
- `tools/` — `setup_env.py`, `launch_studio.py`, `make_preset_thumbs.py`, `make_sfx.py`, `flow_mcp_client.py` (cliente MCP opcional).
- `integrations/repos/` — 21 repos/skills clonados en superficial (referencia y catálogo).

## 7 presets visuales
| id | nombre | base HyperFrames | notas |
|---|---|---|---|
| `docu_3d` | Documental 3D | `3d_one_take_trailer` | low-poly oscuro/dorado, tarjetas negras/doradas sin recorte, subs blancos + keyword amarilla |
| `roblox_3d` | Roblox 3D | `3d_one_take_trailer` | bloques juego/promo, banner superior limpio, subs grandes con borde grueso |
| `fruti_novela` | Fruti Novela | `edit_your_own_footage` | drama de frutas; SIEMPRE Director Prompt → Flow (Auto/Ollama bloqueado), clips externos ≤ 5 s, fallback 2D limpio |
| `caricatura_2d` | Caricatura 2D | `flat_cartoon_explainer` | explicador plano, cintas arriba, gráficos animados, subs abajo palabra por palabra, SFX |
| `infografia_vector` | Infografía Vector | `remotion_project_ported` | motion graphics vectorial; ÚNICO con caja azul 4 esquinas; solo keywords/números reales |
| `ui_editorial` | UI Editorial | `remotion_project_ported` | tarjetas glass SaaS oscuro cálido, subs arriba sans + itálica serif, sin sellos ni caja azul |
| `faceless` | Faceless | `faceless_explainer` | ilustración/código/B-roll/Real-UI/3D type para fechas y cifras, SFX automáticos, subs sincronizados |

## Flujo por terminal (Linux; en Windows usar los .bat)
```bash
# 1) Voz + captions (rate opcional)
cd "/root/ver qlq/audio-pipeline" && . .venv/bin/activate
python run_pipeline.py --script ../guion.txt --voice es-MX-JorgeNeural --rate "+0%" --model small

# 2) Servidor
cd "/root/ver qlq" && audio-pipeline/.venv/bin/python tools/launch_studio.py --no-browser
# o: audio-pipeline/.venv/bin/python -m uvicorn app:app --host 0.0.0.0 --port 8080 --app-dir web-studio

# 3) Túnel público (Linux)
/root/ver\ qlq/web-studio/start_tunnel.sh
```

## Windows
- `INSTALAR_EN_WINDOWS.bat` — comprueba Node/Python/FFmpeg, crea venv, instala dependencias (sin Wan/LTX), instala Remotion, crea `.env` (sin cuentas fijas), detecta Ollama y ofrece (opcional, desactivado por defecto) el conector Google Flow Chrome MCP (TMSSS05 o GTAI-1 manual).
- `INICIAR_ESTUDIO.bat` — lanza servidor local + abre navegador; opcional túnel Cloudflare para el celular.
- `SETUP_WINDOWS.md` — guía corta en español (repo privado, registro local, Flow MCP opcional).
- `tools/setup_env.py`, `tools/launch_studio.py`, `tools/flow_mcp_client.py` — helpers portables.

## Pruebas de aceptación
- **7 renders de 10 s** (1080x1920), uno por preset, con 3 fotogramas QA cada uno: `data/tests_10s/<preset>/<preset>-final-1080x1920.mp4` + `qa_01_inicio.png`, `qa_02_medio.png`, `qa_03_final.png`; reporte en `data/tests_10s/report.json`.
- Aislamiento entre cuentas: registro libre local; cuentas nuevas aisladas por `user_id` (403/404 cruzado).
- QA visual: revisar los 3 fotogramas por render (sin frames negros; texto dentro de zonas seguras: top ≥ 240 px, lados ≥ 120 px a 1080x1920).

## Notas de entorno (Linux ARM64 sin GPU)
- Render 1080x1920 de 10 s: ~2–3 min por video (TTS+align ~50 s, Remotion ~60–100 s, QA ~5 s).
- Playwright/headless shell de Remotion en `video-studio/node_modules/.remotion/...`; `npx tsc --noEmit` puede agotar memoria (no es necesario).
- Fuentes disponibles en el render: DejaVu Sans / DejaVu Serif / DejaVu Sans Mono.


## Cuentas y privacidad
- Registro local gratuito desde `/register` (sin correo, sin recuperación). Contraseñas con hash bcrypt en SQLite.
- No hay cuentas fijas sembradas por el instalador. Cada usuario crea la suya.
- Contenido 100% aislado por `user_id` (proyectos, guiones, medios, análisis, renders, jobs).
- Mantener el repositorio privado (ver `LICENSE` — Todos los derechos reservados).

## Google Flow MCP (opcional)
- Desactivado por defecto (`FLOW_MCP_ENABLED=false`).
- Conector soportado: `TMSSS05/google-flow-browser-mcp` (src/index.js) o `GTAI-1/flow-mcp` (dist/index.js).
- El botón "Enviar a Flow" aparece solo en Escenas de `fruti_novela` cuando está activo y listo; si no, el usuario copia el prompt manualmente.
