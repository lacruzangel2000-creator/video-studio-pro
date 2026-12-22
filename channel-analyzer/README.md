# channel-analyzer

Herramientas para analizar canales/videos de YouTube y TikTok y extraer patrones virales.

## Incluye
- `analyze_channel.py`: analiza un canal/URL y genera `output/report.json` + `output/report.md`.
- `yt-dlp` (en venv) para metadatos públicos (títulos, vistas, duración, etc.).
- Referencias de conectores MCP opcionales (TikTok) en `connectors.md`.

## Uso
```bash
cd /root/ver qlq/channel-analyzer
../audio-pipeline/.venv/bin/python analyze_channel.py "https://www.youtube.com/@canal" --max-videos 20
```

## Variables opcionales
- `HASDATA_API_KEY` (HasData TikTok MCP, 1000 créditos gratis/mes)
- `APIFY_TOKEN` (Apify TikTok scraper)
