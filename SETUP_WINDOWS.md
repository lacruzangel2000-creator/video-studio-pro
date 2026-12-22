# Video Studio Pro en Windows (guía corta)

Estudio de videos verticales 9:16 (1080×1920) que funciona **sin GPU** y sin modelos pesados de video (no instala Wan 2.2 ni LTX). Usa Remotion con escenas 2D/SVG animadas, voz `edge-tts`, subtítulos `stable-ts` y render `--gl=swangle --concurrency=1`.

## 1. Instala estos 4 programas (una sola vez)

| Programa | Descarga | Nota |
|---|---|---|
| **Node.js 18 o superior** | https://nodejs.org | Instala la versión LTS |
| **Python 3.10 o superior** | https://www.python.org/downloads/ | Marca **"Add Python to PATH"** al instalar |
| **FFmpeg** (incluye ffprobe) | https://www.gyan.dev/ffmpeg/builds/ | Descomprime y agrega la carpeta `bin` al PATH de Windows |
| **Git** (opcional) | https://git-scm.com | Solo si quieres instalar el conector Google Flow |

> Para comprobar que FFmpeg quedó bien: abre **CMD** y escribe `ffmpeg -version` y `ffprobe -version`.

## 2. Instalar el estudio

Haz doble clic en:

```
INSTALAR_EN_WINDOWS.bat
```

El instalador:
1. Comprueba Node, Python, FFmpeg y ffprobe.
2. Crea el entorno Python `audio-pipeline\.venv` e instala las librerías (voz, subtítulos y panel web).
3. Instala Remotion en `video-studio` y su navegador interno.
4. Crea `.env` con `SESSION_SECRET` seguro (sin cuentas fijas).
5. Detecta **Ollama** si lo tienes (opcional).
6. Pregunta si quieres instalar el conector **Google Flow Chrome MCP** (opcional, por defecto **No**).

Si te falta algún programa, el instalador te dice cuál y no continúa hasta que lo tengas.

> **Repo privado:** mantén este proyecto en un repositorio **privado** de GitHub. No lo publiques como público: contiene el producto completo.

## 3. Abrir el estudio

Haz doble clic en:

```
INICIAR_ESTUDIO.bat
```

- Se abrirá el navegador en `http://localhost:8080`.
- Si respondes **S** a la pregunta del túnel, también creará una URL pública `https://....trycloudflare.com` para usarlo desde el celular (esa URL cambia cada vez que reinicias; requiere `cloudflared` instalado y en el PATH).
- Deja la ventana abierta mientras trabajas. Para cerrar: `Ctrl + C` o cierra la ventana.

En la pantalla de entrada toca **Crear cuenta** (gratis, local, sin correo). Cada usuario crea su propio usuario y contraseña permanente (hash seguro en SQLite). **No hay cuentas fijas** y **no hay recuperación de contraseña**: guarda tu contraseña. Todas las cuentas quedan 100% aisladas (proyectos, videos, análisis, descargas e historial).

## 4. Flujo en el panel (6 pestañas)

**Proyectos → Crear → Escenas → Galería** (y **Espía** + **Guía**).

1. **Proyectos:** toca **+ Nuevo** y ponle nombre.
2. **Crear:** elige uno de los **7 estilos visuales**. Para 6 presets el modo puede ser **Automático** o **Asistido**. Para **Fruti Novela** el modo queda bloqueado en **Director Prompt → Flow** (Auto/Ollama bloqueado): pegas el guion base (o usas el ejemplo) y el Director genera los prompts para Google Flow. Escribe el tema, elige la duración (16 s, 30 s, 60 s, 1 min, 2 min, 3 min; 10 s para probar) y toca **Generar guion**.
   - La **cantidad de escenas no es fija**: el Director (IA/Ollama, o análisis de ritmo si no hay IA) recomienda cuántas escenas de 3–5 s necesita según el guion/ritmo. Puedes ajustarla si quieres.
   - Si quieres tu propio texto, pégalo en **"Tu guion (opcional)"**.
   - Sin clave de IA y sin Ollama, el motor usa el modo manual / ejemplo del preset (y en Fruti Novela siempre se usa este flujo, nunca LLM/Ollama).
3. **Escenas:** revisa la técnica elegida y el porqué. Copia el **prompt visual** (para Google Flow u otra IA) o el **texto de voz**. En **Modo Asistido** sube una imagen o un clip MP4 de **máximo 5 segundos** por escena. Luego **Preview rápido (540×960)** o **Render final (1080×1920)**.
   - Las **Opciones avanzadas** (voz, velocidad, JSON del guion, progreso) están plegadas por defecto.
   - En Fruti Novela, si Google Flow MCP está activado y listo, aparece **Enviar a Flow**; si no, solo copias el prompt y lo pegas manualmente.
4. **Galería:** mira el video, revisa los **3 fotogramas QA** (inicio, medio, final) y toca **Descargar MP4**.
5. **Espía:** analiza canales de YouTube o cuentas de TikTok (clave HasData en `.env`) y envía la idea a **Crear**.

## 5. Opcional: IA para escribir guiones

Edita `.env` (se abre con el Bloc de notas) y agrega una de estas opciones:

- **Clave de IA compatible con OpenAI** (OpenAI, Groq, DeepSeek…):
  ```
  LLM_API_KEY=tu_clave
  LLM_MODEL=gpt-4o-mini
  ```
- **Ollama local** (https://ollama.com): instálalo, descarga un modelo (`ollama pull llama3.2`) y el Director lo detecta solo en `http://127.0.0.1:11434`.

Sin ninguna de las dos, todo funciona igual pegando tu guion o usando los ejemplos incluidos.

## 6. Opcional: Google Flow Chrome MCP (desactivado por defecto)

El conector permite que un agente use **tu propio Chrome** con tu sesión de Google Flow. Opciones compatibles:
- `TMSSS05/google-flow-browser-mcp` (recomendado por el instalador; entry: `src/index.js`)
- `GTAI-1/flow-mcp` (alternativa; requiere `npm run build` y entry `dist/index.js`)

**No se activa solo** y el estudio funciona sin él.

Si respondiste **S** en el instalador, el conector TMSSS05 queda clonado en `integrations\repos\google-flow-browser-mcp` con sus dependencias. Para usarlo:

1. Inicia sesión en Google Flow dentro de tu Chrome normal.
2. Configura el conector según su README (Chrome/CDP, cuenta esperada, etc.).
3. En `.env` pon `FLOW_MCP_ENABLED=true` solo cuando quieras usarlo.
4. Reinicia el estudio. En **Escenas** (Fruti Novela) aparecerá **Enviar a Flow** solo cuando el conector esté activo y listo. Si no está listo, el botón queda desactivado y siempre puedes copiar el prompt manualmente.

Para `GTAI-1/flow-mcp`: clónalo en `integrations\repos\flow-mcp`, ejecuta `npm install && npm run build && npm run login`, y deja `FLOW_MCP_ENABLED=true`.

El panel **no necesita** este conector: puedes copiar los prompts visuales de cada escena y pegarlos manualmente en Google Flow, y luego subir la imagen o el clip en **Escenas**.

## 7. Privacidad y cuentas

- Registro local gratuito dentro del panel (**Crear cuenta**).
- Contraseñas guardadas con hash seguro (bcrypt) en SQLite local (`data/studio.db`).
- Sin correo, sin recuperación de contraseña, sin envío de datos a servidores externos por el login.
- Cada cuenta ve solo sus proyectos, guiones, análisis, medios y renders.
- Mantén el repositorio **PRIVADO**.

## 8. Si algo falla

- **"Falta FFmpeg"**: instálalo y agrega `C:\ffmpeg\bin` al PATH; cierra y abre CMD.
- **El render tarda**: es normal en CPU sin GPU. Usa **Preview** para revisar y **Final** solo para publicar.
- **Puerto 8080 ocupado**: ejecuta `"audio-pipeline\.venv\Scripts\python.exe" tools\launch_studio.py --port 8081`.
- **No hay túnel para el celular**: instala `cloudflared` (https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/) o copia `cloudflared.exe` a la carpeta `tools\`.
- **Olvidé mi contraseña**: no hay recuperación. Crea una cuenta nueva desde «Crear cuenta» (los datos quedan aislados por cuenta).
