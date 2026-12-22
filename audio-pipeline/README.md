# audio-pipeline

Pipeline de voz + captions para videos verticales (español).

## Uso (1 comando)
```bash
cd /root/ver qlq/audio-pipeline
. .venv/bin/activate
python run_pipeline.py --script ../guion.txt --voice es-MX-JorgeNeural
```

Voces soportadas:
- `es-MX-JorgeNeural` (default)
- `es-ES-AlvaroNeural`

Salida:
- `output/voice.mp3` (edge-tts)
- `output/voice.wav` (PCM 48kHz mono)
- `output/voice_norm.wav` (normalizado -14 LUFS / -1.0 dBTP)
- `output/captions.json` (formato compatible con `Caption[]` de `@remotion/captions`, en ms)

## Notas
- No usa OpenAI TTS (`tts-1`, `tts-1-hd`, `gpt-4o-mini-tts` prohibidos).
- `align_captions.py` usa `stable-ts` en CPU con modelo por defecto `small`.
- `--align guion.txt --language es` para forzar alineación al guion.
