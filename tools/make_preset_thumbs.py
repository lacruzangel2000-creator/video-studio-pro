#!/usr/bin/env python3
"""Generate fixed preset thumbnails (540x960) into video-studio/public/presets/.

Thumbnails are created ONCE and never regenerated per script. Works on Linux/macOS/Windows:
uses Playwright if installed; otherwise writes the PNG with Pillow fallback.
"""
from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "video-studio" / "public" / "presets"
OUT.mkdir(parents=True, exist_ok=True)
CATALOG = json.loads((ROOT / "director_catalog.json").read_text(encoding="utf-8"))

VISUALS = {
    "docu_3d": """
    <defs>
      <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#06070f"/><stop offset=".45" stop-color="#241a30"/><stop offset=".72" stop-color="#8a4f2c"/><stop offset="1" stop-color="#d99a4e"/></linearGradient>
      <radialGradient id="glow"><stop offset="0" stop-color="#ffe2a0" stop-opacity=".95"/><stop offset="1" stop-color="#ffb45e" stop-opacity="0"/></radialGradient>
    </defs>
    <rect width="540" height="960" fill="url(#sky)"/>
    <circle cx="360" cy="300" r="190" fill="url(#glow)"/><circle cx="360" cy="300" r="44" fill="#ffe1a0"/>
    <polygon points="220,320 80,580 280,580" fill="#e0a458"/><polygon points="220,320 280,580 400,580" fill="#7c4a26"/>
    <polygon points="80,400 10,570 170,570" fill="#b97b41"/><polygon points="80,400 170,570 220,570" fill="#5c3520"/>
    <path d="M-20 600 L110 555 L240 600 L390 545 L560 600 L560 960 L-20 960Z" fill="#b9763f"/>
    <path d="M-20 700 L150 645 L320 705 L470 640 L560 690 L560 960 L-20 960Z" fill="#6b3a24"/>
    <path d="M-20 810 L190 760 L360 830 L560 770 L560 960 L-20 960Z" fill="#2c1714"/>
    <rect x="60" y="470" width="200" height="48" rx="14" fill="#0b0b10" stroke="#e8b44a" stroke-width="3"/>
    <text x="160" y="503" text-anchor="middle" fill="#ffd24a" font-size="26" font-weight="800">1922</text>
    """,
    "roblox_3d": """
    <defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1d9bf0"/><stop offset=".65" stop-color="#7dd3fc"/><stop offset="1" stop-color="#e0f2fe"/></linearGradient></defs>
    <rect width="540" height="960" fill="url(#sky)"/>
    <rect x="400" y="150" width="76" height="76" rx="8" fill="#fde047" stroke="#0b1220" stroke-width="6"/>
    <g fill="#fff" stroke="#0b1220" stroke-width="5"><rect x="40" y="200" width="150" height="46" rx="12"/><rect x="80" y="170" width="80" height="44" rx="12"/><rect x="300" y="260" width="130" height="40" rx="12"/></g>
    <path d="M-20 560 L-20 500 L110 500 L110 460 L250 460 L250 500 L360 500 L360 440 L490 440 L490 500 L560 500 L560 560Z" fill="#4ade80" stroke="#0b1220" stroke-width="6"/>
    <rect x="-20" y="560" width="580" height="420" fill="#22c55e" stroke="#0b1220" stroke-width="6"/>
    <g fill="#16a34a">""" + "".join(f'<circle cx="{40 + c*86}" cy="{620 + r*86}" r="11"/>' for r in range(4) for c in range(7)) + """</g>
    <g transform="translate(120 400) rotate(-8)"><rect width="86" height="86" rx="10" fill="#38bdf8" stroke="#0b1220" stroke-width="6"/><rect x="18" y="18" width="50" height="50" rx="7" fill="#0ea5e9" stroke="#0b1220" stroke-width="4"/></g>
    <g transform="translate(380 500) rotate(10)"><rect width="96" height="96" rx="10" fill="#f59e0b" stroke="#0b1220" stroke-width="6"/><rect x="20" y="20" width="56" height="56" rx="7" fill="#d97706" stroke="#0b1220" stroke-width="4"/></g>
    <g transform="translate(220 500)"><rect x="-52" y="-44" width="104" height="100" rx="12" fill="#fde047" stroke="#0b1220" stroke-width="6"/><rect x="-34" y="-20" width="18" height="24" rx="4" fill="#0b1220"/><rect x="16" y="-20" width="18" height="24" rx="4" fill="#0b1220"/><path d="M-20 22 Q0 40 20 22" stroke="#0b1220" stroke-width="6" fill="none" stroke-linecap="round"/></g>
    <rect x="90" y="70" width="360" height="56" rx="14" fill="#0b1220" stroke="#38bdf8" stroke-width="4"/>
    <text x="270" y="108" text-anchor="middle" fill="#fff" font-size="28" font-weight="900" letter-spacing="2">PONG 1972</text>
    """,
    "fruti_novela": """
    <defs>
      <linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#240b16"/><stop offset=".5" stop-color="#4a172c"/><stop offset="1" stop-color="#7a2e3f"/></linearGradient>
      <radialGradient id="apple" cx="35%" cy="30%" r="80%"><stop offset="0" stop-color="#ff8a8a"/><stop offset=".55" stop-color="#e11d48"/><stop offset="1" stop-color="#9f1239"/></radialGradient>
      <linearGradient id="nana" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fef08a"/><stop offset=".55" stop-color="#fde047"/><stop offset="1" stop-color="#f59e0b"/></linearGradient>
    </defs>
    <rect width="540" height="960" fill="url(#bg)"/>
    <rect x="330" y="130" width="170" height="250" rx="16" fill="#ffe7a8" stroke="#3a1426" stroke-width="10"/>
    <rect x="412" y="130" width="8" height="250" fill="#3a1426"/><rect x="330" y="250" width="170" height="8" fill="#3a1426"/>
    <polygon points="330,130 500,130 420,660 120,660" fill="#ffe7a8" opacity=".1"/>
    <rect x="-10" y="640" width="560" height="330" fill="#5a1f2e"/><rect x="-10" y="640" width="560" height="12" fill="#ffb4a2" opacity=".25"/>
    <g transform="translate(350 470) rotate(12)"><ellipse rx="92" ry="62" fill="url(#nana)" stroke="#b45309" stroke-width="5"/></g>
    <g transform="translate(240 470)">
      <circle r="118" fill="url(#apple)" stroke="#4a0d16" stroke-width="6"/>
      <path d="M-6 -108 Q-4 -144 16 -166" stroke="#5b2b12" stroke-width="12" fill="none" stroke-linecap="round"/>
      <ellipse cx="46" cy="-140" rx="44" ry="18" fill="#4ade80" stroke="#166534" stroke-width="5" transform="rotate(-24 46 -140)"/>
      <ellipse cx="-40" cy="-22" rx="24" ry="30" fill="#fff" stroke="#4a0d16" stroke-width="4"/><ellipse cx="40" cy="-22" rx="24" ry="30" fill="#fff" stroke="#4a0d16" stroke-width="4"/>
      <circle cx="-32" cy="-16" r="12" fill="#4a0d16"/><circle cx="48" cy="-16" r="12" fill="#4a0d16"/>
      <circle cx="-78" cy="38" r="16" fill="#ff8fa3" opacity=".55"/><circle cx="78" cy="38" r="16" fill="#ff8fa3" opacity=".55"/>
      <ellipse cx="4" cy="56" rx="13" ry="17" fill="#4a0d16"/>
    </g>
    """,
    "caricatura_2d": """
    <rect width="540" height="960" fill="#fff7e6"/>
    <rect x="36" y="130" width="468" height="430" rx="30" fill="#bae6fd" stroke="#111827" stroke-width="6"/>
    <g transform="translate(140 250)"><circle r="44" fill="#fbbf24" stroke="#111827" stroke-width="6"/>
      <g stroke="#f59e0b" stroke-width="7" stroke-linecap="round"><line y1="-62" y2="-84"/><line y1="-62" y2="-84" transform="rotate(45)"/><line y1="-62" y2="-84" transform="rotate(90)"/><line y1="-62" y2="-84" transform="rotate(135)"/><line y1="-62" y2="-84" transform="rotate(180)"/><line y1="-62" y2="-84" transform="rotate(225)"/><line y1="-62" y2="-84" transform="rotate(270)"/><line y1="-62" y2="-84" transform="rotate(315)"/></g></g>
    <g fill="#fff" stroke="#111827" stroke-width="5"><ellipse cx="360" cy="240" rx="58" ry="30"/><ellipse cx="320" cy="252" rx="36" ry="24"/><ellipse cx="402" cy="252" rx="38" ry="24"/><rect x="300" y="246" width="120" height="32" fill="#fff" stroke="none"/></g>
    <path d="M20 520 Q160 430 290 510 Q410 430 540 520 L540 570 L20 570Z" fill="#4ade80" stroke="#111827" stroke-width="6"/>
    <g transform="translate(380 470)"><rect x="-34" y="20" width="68" height="96" rx="18" fill="#2563eb" stroke="#111827" stroke-width="6"/><circle r="48" fill="#fdba74" stroke="#111827" stroke-width="6"/><circle cx="-16" cy="-4" r="6" fill="#111827"/><circle cx="16" cy="-4" r="6" fill="#111827"/><path d="M-16 16 Q0 30 16 16" stroke="#111827" stroke-width="6" fill="none" stroke-linecap="round"/></g>
    <g transform="translate(90 660)"><rect width="360" height="96" rx="18" fill="#fff" stroke="#111827" stroke-width="5"/><text x="180" y="62" text-anchor="middle" fill="#111827" font-size="38" font-weight="800">¿Por qué?</text></g>
    <rect x="46" y="64" width="300" height="50" rx="12" fill="#f97316" stroke="#111827" stroke-width="4"/>
    <text x="196" y="98" text-anchor="middle" fill="#fff" font-size="25" font-weight="900">EL CIELO AZUL</text>
    """,
    "infografia_vector": """
    <defs><pattern id="g" width="40" height="40" patternUnits="userSpaceOnUse"><path d="M40 0 L0 0 0 40" fill="none" stroke="#1e3a5f" stroke-width="1.4"/></pattern>
      <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#06101f"/><stop offset=".55" stop-color="#0b2138"/><stop offset="1" stop-color="#071426"/></linearGradient></defs>
    <rect width="540" height="960" fill="url(#bg)"/><rect width="540" height="960" fill="url(#g)"/>
    <line x1="70" y1="560" x2="480" y2="560" stroke="#a8c1dc" stroke-width="2" opacity=".5"/>
    <g><rect x="96" y="470" width="46" height="90" rx="7" fill="#38bdf8"/><rect x="164" y="400" width="46" height="160" rx="7" fill="#f59e0b"/><rect x="232" y="430" width="46" height="130" rx="7" fill="#38bdf8"/><rect x="300" y="330" width="46" height="230" rx="7" fill="#f59e0b"/><rect x="368" y="270" width="46" height="290" rx="7" fill="#38bdf8"/></g>
    <polyline points="119,440 187,370 255,400 323,300 391,240" fill="none" stroke="#fff" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>
    <g fill="#071426" stroke="#fff" stroke-width="3"><circle cx="119" cy="440" r="7"/><circle cx="187" cy="370" r="7"/><circle cx="255" cy="400" r="7"/><circle cx="323" cy="300" r="7"/><circle cx="391" cy="240" r="7"/></g>
    <g transform="translate(400 170)"><circle r="50" fill="none" stroke="#fff" stroke-width="12" opacity=".12"/><circle r="50" fill="none" stroke="#f59e0b" stroke-width="12" stroke-linecap="round" stroke-dasharray="314" stroke-dashoffset="88" transform="rotate(-90)"/><text y="12" text-anchor="middle" fill="#fff" font-size="24" font-weight="800">72%</text></g>
    <rect x="70" y="150" width="190" height="62" rx="12" fill="#0b1b30" stroke="#38bdf8" stroke-width="2"/>
    <text x="94" y="192" fill="#f59e0b" font-size="32" font-weight="900">90 %</text>
    <text x="166" y="190" fill="#fff" font-size="18" font-weight="700">calor</text>
    <g stroke="#2563eb" stroke-width="5" fill="none"><path d="M150 650 h26 v26"/><path d="M390 650 h-26 v26"/><path d="M150 720 h26 v-26"/><path d="M390 720 h-26 v-26"/></g>
    <g fill="#fff" stroke="#2563eb" stroke-width="3"><rect x="145" y="645" width="9" height="9"/><rect x="386" y="645" width="9" height="9"/><rect x="145" y="716" width="9" height="9"/><rect x="386" y="716" width="9" height="9"/></g>
    <text x="270" y="700" text-anchor="middle" fill="#fff" font-size="36" font-weight="800">océano</text>
    """,
    "ui_editorial": """
    <defs>
      <radialGradient id="a" cx="74%" cy="22%" r="60%"><stop offset="0" stop-color="#f6c177" stop-opacity=".28"/><stop offset="1" stop-color="#f6c177" stop-opacity="0"/></radialGradient>
      <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#241c17"/><stop offset=".55" stop-color="#1b1512"/><stop offset="1" stop-color="#2a211b"/></linearGradient>
    </defs>
    <rect width="540" height="960" fill="url(#bg)"/><rect width="540" height="960" fill="url(#a)"/>
    <g transform="translate(60 190)"><rect width="420" height="310" rx="26" fill="#fff6ea" fill-opacity=".07" stroke="#fff6ea" stroke-opacity=".2" stroke-width="1.5"/>
      <circle cx="56" cy="58" r="30" fill="#f6c177"/><rect x="102" y="40" width="140" height="12" rx="6" fill="#fff6ea" opacity=".7"/><rect x="102" y="64" width="90" height="9" rx="5" fill="#fff6ea" opacity=".35"/>
      <rect x="330" y="42" width="56" height="30" rx="15" fill="#f6c177"/><circle cx="372" cy="57" r="11" fill="#fff6ea"/>
      <polyline points="30,230 90,196 150,206 210,160 270,172 330,120 392,132" fill="none" stroke="#f6c177" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>
      <rect x="30" y="256" width="110" height="32" rx="10" fill="#fff6ea" opacity=".08"/><rect x="156" y="256" width="110" height="32" rx="10" fill="#fff6ea" opacity=".08"/><rect x="282" y="256" width="110" height="32" rx="10" fill="#e88b6a" opacity=".5"/>
    </g>
    <g transform="translate(100 540)"><rect width="360" height="150" rx="24" fill="#fff6ea" fill-opacity=".07" stroke="#fff6ea" stroke-opacity=".2" stroke-width="1.5"/>
      <circle cx="44" cy="46" r="16" fill="#f6c177"/><rect x="76" y="38" width="170" height="11" rx="5" fill="#fff6ea" opacity=".55"/><rect x="76" y="58" width="110" height="8" rx="4" fill="#fff6ea" opacity=".3"/>
      <circle cx="44" cy="106" r="16" fill="#fff6ea" opacity=".18"/><rect x="76" y="98" width="130" height="11" rx="5" fill="#fff6ea" opacity=".5"/><rect x="76" y="118" width="180" height="8" rx="4" fill="#fff6ea" opacity=".3"/>
    </g>
    <text x="270" y="770" text-anchor="middle" fill="#fff6ea" font-size="34" font-weight="600">producto</text>
    <text x="270" y="816" text-anchor="middle" fill="#f6c177" font-size="42" font-style="italic" font-family="Georgia, serif">con calma</text>
    """,
    "faceless": """
    <defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#082032"/><stop offset=".42" stop-color="#1e5f6e"/><stop offset=".7" stop-color="#d98a5a"/><stop offset="1" stop-color="#f2b36b"/></linearGradient>
      <radialGradient id="sun"><stop offset="0" stop-color="#fff1c9" stop-opacity=".95"/><stop offset="1" stop-color="#ffc978" stop-opacity="0"/></radialGradient>
      <linearGradient id="m" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#16505e"/><stop offset="1" stop-color="#0b2a3a"/></linearGradient></defs>
    <rect width="540" height="960" fill="url(#sky)"/>
    <circle cx="350" cy="370" r="190" fill="url(#sun)"/><circle cx="350" cy="370" r="46" fill="#ffe9bd"/>
    <path d="M-40 590 L80 470 L180 540 L300 430 L430 530 L580 450 L580 960 L-40 960Z" fill="url(#m)"/>
    <path d="M-40 700 L120 620 L260 690 L430 600 L580 680 L580 960 L-40 960Z" fill="#0e3a48"/>
    <path d="M-40 800 L160 720 L340 800 L580 720 L580 960 L-40 960Z" fill="#061822"/>
    <text x="270" y="450" text-anchor="middle" fill="#fff6ea" font-size="168" font-weight="900" style="text-shadow: 6px 6px 0 #b45309, 12px 12px 0 #78350f, 0 26px 40px rgba(0,0,0,.5)">2024</text>
    <text x="270" y="510" text-anchor="middle" fill="#cbd5e1" font-size="24" font-weight="700" letter-spacing="4">AÑO MÁS CALUROSO</text>
    <rect x="70" y="80" width="400" height="50" rx="12" fill="#0b1220" stroke="#f59e0b" stroke-width="2"/>
    <text x="270" y="113" text-anchor="middle" fill="#fdba74" font-size="20" font-weight="800">B-ROLL · REAL-UI · 3D TYPE</text>
    """,
}


def html_for(pid: str, preset: dict) -> str:
    vis = VISUALS.get(pid, "")
    name = preset.get("nombre", pid)
    lema = preset.get("lema", "")
    pal = preset.get("paleta", {})
    is_light = pid == "caricatura_2d"
    ink = "#111827" if is_light else "#ffffff"
    sub = "rgba(17,24,39,.72)" if is_light else "rgba(255,255,255,.78)"
    plate = "rgba(255,247,230,.92)" if is_light else "rgba(6,8,14,.68)"
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
      html,body{{margin:0;padding:0;width:540px;height:960px;overflow:hidden;font-family:'DejaVu Sans',Arial,sans-serif;background:{pal.get('bg','#000')}}}
      svg{{position:absolute;inset:0;width:540px;height:960px}}
      .shade{{position:absolute;left:0;right:0;bottom:0;height:260px;background:linear-gradient(180deg,rgba(0,0,0,0),rgba(0,0,0,.55));display:none}}
      .label{{position:absolute;left:24px;right:24px;bottom:34px;padding:16px 20px;border-radius:20px;background:{plate};border:1.5px solid {pal.get('accent','#fff')}66;backdrop-filter:blur(6px)}}
      .name{{font-size:30px;font-weight:900;color:{ink};letter-spacing:-.01em;display:flex;align-items:center;gap:10px}}
      .dot{{width:14px;height:14px;border-radius:99px;background:{pal.get('accent','#fff')};display:inline-block}}
      .lema{{font-size:17px;font-weight:600;color:{sub};margin-top:4px}}
    </style></head><body>
      <svg viewBox="0 0 540 960">{vis}</svg>
      <div class="label"><div class="name"><span class="dot"></span>{name}</div><div class="lema">{lema}</div></div>
    </body></html>"""


async def render_playwright(jobs):
    from playwright.async_api import async_playwright

    chrome = None
    for pat in [
        "node_modules/.remotion/chrome-headless-shell/linux-arm64/chrome-headless-shell-linux-arm64/headless_shell",
        "node_modules/.remotion/chrome-headless-shell/linux64/chrome-headless-shell-linux64/chrome-headless-shell",
        "node_modules/.remotion/chrome-headless-shell/mac-arm64/chrome-headless-shell-mac-arm64/headless_shell",
    ]:
        p = ROOT / "video-studio" / pat
        if p.exists():
            chrome = str(p)
            break
    async with async_playwright() as pw:
        kwargs = {"headless": True, "args": ["--no-sandbox", "--disable-gpu"]}
        if chrome:
            kwargs["executable_path"] = chrome
        browser = await pw.chromium.launch(**kwargs)
        ctx = await browser.new_context(viewport={"width": 540, "height": 960}, device_scale_factor=1)
        page = await ctx.new_page()
        for pid, html in jobs:
            await page.set_content(html, wait_until="load")
            await page.wait_for_timeout(120)
            path = OUT / f"{pid}.png"
            await page.screenshot(path=str(path))
            print("thumb:", path)
        await browser.close()


def render_pillow(jobs):
    # Minimal fallback if Playwright is unavailable.
    try:
        from PIL import Image, ImageDraw
    except Exception as e:  # pragma: no cover
        raise SystemExit(f"No Playwright/Pillow available: {e}")
    presets = CATALOG["presets"]
    for pid, _ in jobs:
        p = presets[pid]
        pal = p["paleta"]
        img = Image.new("RGB", (540, 960), pal["bg"])
        d = ImageDraw.Draw(img)
        d.rectangle([40, 760, 500, 900], fill=pal["surface"], outline=pal["accent"], width=3)
        d.text((64, 790), p["nombre"], fill=pal["text"])
        d.text((64, 830), p["lema"][:38], fill=pal["muted"])
        d.ellipse([170, 250, 370, 450], fill=pal["accent"])
        img.save(OUT / f"{pid}.png")
        print("thumb (pillow):", OUT / f"{pid}.png")


def main():
    presets = CATALOG["presets"]
    jobs = [(pid, html_for(pid, p)) for pid, p in presets.items()]
    try:
        asyncio.run(render_playwright(jobs))
    except Exception as e:
        print("Playwright failed, using Pillow fallback:", e, file=sys.stderr)
        render_pillow(jobs)


if __name__ == "__main__":
    main()
