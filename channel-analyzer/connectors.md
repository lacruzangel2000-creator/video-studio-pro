# Conectores opcionales (TikTok / YouTube)

## YouTube MCP (sin API key)
- Repo: https://github.com/jkawamoto/mcp-youtube-transcript
- Instalar vía Smithery (Claude/Cursor/etc.) o ejecutar localmente.
- Uso local (stdio) ejemplo:
  - `uvx --from git+https://github.com/jkawamoto/mcp-youtube-transcript mcp-youtube-transcript`

## TikTok HasData MCP (opcional, requiere HASDATA_API_KEY)
- Repo: https://github.com/HasData/tiktok-mcp
- Env: `HASDATA_API_KEY`
- Endpoint MCP (cloud): `https://mcp.hasdata.com/mcp/tiktok?apiKey=TU_API_KEY`
- Plan gratuito: 1,000 créditos/mes (según repo).

## TikTok Apify scraper (opcional, requiere APIFY_TOKEN)
- Repo: https://github.com/harshmaur/apify-tiktok-scraper
- Env: `APIFY_TOKEN`

## Nota
El estudio funciona sin estas claves. Solo se usan si las configuras en `/root/ver qlq/.env`.
