# web-studio

Panel web mobile-first (oscuro) para analizar canales, generar guion y renderizar videos.

## Run
```bash
cd /root/ver qlq/web-studio
../audio-pipeline/.venv/bin/python -m uvicorn app:app --host 0.0.0.0 --port 8080
```

Auth: HTTP Basic usando `STUDIO_USER` y `STUDIO_PASS` de `/root/ver qlq/.env`.
