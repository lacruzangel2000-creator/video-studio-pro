import React, {useEffect, useMemo, useState} from 'react';
import {AbsoluteFill, continueRender, delayRender, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import type {Palette} from '../types';

/**
 * Captions — strictly time-filtered, word-by-word captions.
 *
 * Rules (hard-coded on purpose):
 *  - A word is active ONLY when currentMs >= startMs && currentMs < endMs.
 *  - When no word is active, nothing is rendered (no frozen/looped captions).
 *  - Highlight (colour, pop or the 4-corner blue box) is applied ONLY to real
 *    keywords / figures / proper nouns. Articles and connectors are never
 *    highlighted, even if a payload marks them.
 *  - The 4-corner blue box is exclusive to the `infografia_vector` preset.
 */

type CaptionItem = {
  text: string;
  startMs: number;
  endMs: number;
  highlight?: boolean;
};

const STOPWORDS = new Set(
  (
    'a al algo algun alguna algunas alguno algunos ante antes aqui asi aun aunque cada como con contra cual cuales cuando de del desde donde durante e el ella ellas ellos en entre era eran es esa esas ese eso esos esta estaba estaban estado estan estar estas este esto estos fue fueron ha habia habian han hasta hay la las le les lo los mas me mi mis mucho muchos muy no nos o os otra otras otro otros para pero poco por porque que quien quienes se sea sean segun ser si sin sobre solo son su sus tambien tan tanto te tiene tienen todo todos tras tu tus u un una unas uno unos y ya '
  ).split(/\s+/).filter(Boolean)
);

const fold = (s: string) =>
  String(s || '')
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()
    .replace(/[^a-z0-9%]+/g, '');

const hasContent = (s: string) => /[a-zA-Z0-9%áéíóúüñÁÉÍÓÚÜÑ]/.test(s);

type Cfg = {
  position: 'top' | 'bottom';
  block: number;
  size: number;
  weight: number;
  style: 'docu' | 'roblox' | 'fruti' | 'caricatura' | 'infografia' | 'editorial' | 'faceless';
};

const CFG: Record<string, Cfg> = {
  docu_3d: {position: 'bottom', block: 4, size: 48, weight: 800, style: 'docu'},
  roblox_3d: {position: 'bottom', block: 3, size: 58, weight: 900, style: 'roblox'},
  fruti_novela: {position: 'bottom', block: 4, size: 50, weight: 800, style: 'fruti'},
  caricatura_2d: {position: 'bottom', block: 3, size: 50, weight: 800, style: 'caricatura'},
  infografia_vector: {position: 'bottom', block: 4, size: 48, weight: 800, style: 'infografia'},
  ui_editorial: {position: 'top', block: 3, size: 46, weight: 600, style: 'editorial'},
  faceless: {position: 'bottom', block: 4, size: 50, weight: 800, style: 'faceless'},
};

function normalize(items: any[]): CaptionItem[] {
  const list = (items || [])
    .filter((x) => x && typeof x.text === 'string' && hasContent(x.text))
    .map((x) => ({
      text: String(x.text).trim(),
      startMs: Number(x.startMs ?? x.timestampMs ?? 0),
      endMs: Number(x.endMs ?? 0),
      highlight: Boolean(x.highlight),
    }))
    .filter((x) => Number.isFinite(x.startMs) && Number.isFinite(x.endMs))
    .sort((a, b) => a.startMs - b.startMs);

  for (let i = 0; i < list.length; i++) {
    if (list[i].endMs <= list[i].startMs) list[i].endMs = list[i].startMs + 90;
    const next = list[i + 1];
    if (next) {
      const gap = next.startMs - list[i].endMs;
      // Close tiny gaps so words stay continuous (never hold a word forever).
      if (gap > 0 && gap <= 320) list[i].endMs = next.startMs;
      // Never overlap the next word.
      if (list[i].endMs > next.startMs) list[i].endMs = next.startMs > list[i].startMs ? next.startMs : list[i].startMs + 1;
    }
  }
  return list;
}

export const Captions: React.FC<{
  captionsSrc?: string;
  preset: string;
  highlightWords?: string[];
  palette?: Palette;
}> = ({captionsSrc, preset, highlightWords = [], palette}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const [captions, setCaptions] = useState<CaptionItem[]>([]);
  const [ready, setReady] = useState(false);

  const cfg = CFG[preset] || CFG.docu_3d;

  useEffect(() => {
    let cancelled = false;
    const raw = captionsSrc || '';
    if (!raw) {
      setCaptions([]);
      setReady(true);
      return;
    }
    const src = raw.startsWith('http') ? raw : staticFile(raw.replace(/^\//, ''));
    const handle = delayRender('load-captions');
    fetch(src)
      .then((r) => (r.ok ? r.json() : []))
      .then((data) => {
        if (cancelled) return;
        const items = Array.isArray(data) ? data : data?.captions || [];
        setCaptions(normalize(items));
        setReady(true);
        continueRender(handle);
      })
      .catch(() => {
        if (!cancelled) {
          setCaptions([]);
          setReady(true);
        }
        continueRender(handle);
      });
    return () => {
      cancelled = true;
    };
  }, [captionsSrc]);

  const nowMs = (frame / fps) * 1000;

  // STRICT filter: currentMs >= startMs && currentMs < endMs.
  let activeIndex = -1;
  for (let i = 0; i < captions.length; i++) {
    const c = captions[i];
    if (nowMs >= c.startMs && nowMs < c.endMs) {
      activeIndex = i;
      break;
    }
  }

  const keywordSet = useMemo(() => {
    const s = new Set<string>();
    for (const w of highlightWords || []) {
      const f = fold(w);
      if (f && !STOPWORDS.has(f)) s.add(f);
    }
    return s;
  }, [highlightWords]);

  if (!ready || activeIndex === -1) return null;

  const isKeyword = (c: CaptionItem): boolean => {
    const f = fold(c.text);
    if (!f || STOPWORDS.has(f)) return false;
    if (/[0-9]/.test(f) || f.includes('%')) return true;
    if (keywordSet.has(f)) return true;
    return Boolean(c.highlight);
  };

  const n = cfg.block;
  const blockStart = Math.floor(activeIndex / n) * n;
  const words = captions.slice(blockStart, blockStart + n);
  const active = captions[activeIndex];
  const activeFrac = Math.max(0, Math.min(1, (nowMs - active.startMs) / Math.max(1, active.endMs - active.startMs)));
  const activePop = 1 + 0.07 * Math.sin(Math.PI * activeFrac);

  const accent = palette?.highlight || palette?.accent || '#FFD24A';
  const side = 110;
  const posStyle: React.CSSProperties =
    cfg.position === 'top' ? {top: 262, left: side, right: side} : {bottom: 328, left: side, right: side};

  // ---------------- caricatura: white plate + orange active pill ----------------
  if (cfg.style === 'caricatura') {
    return (
      <AbsoluteFill style={{pointerEvents: 'none'}}>
        <div style={{position: 'absolute', ...posStyle, display: 'flex', justifyContent: 'center'}}>
          <div
            style={{
              display: 'flex',
              flexWrap: 'wrap',
              gap: 8,
              justifyContent: 'center',
              alignItems: 'center',
              background: 'rgba(255,255,255,0.92)',
              border: '5px solid #111827',
              borderRadius: 26,
              padding: '14px 24px',
              boxShadow: '0 10px 0 rgba(17,24,39,0.85)',
              maxWidth: '100%',
              fontFamily: "'DejaVu Sans', Arial, sans-serif",
              textAlign: 'center',
            }}
          >
            {words.map((c, i) => {
              const idx = blockStart + i;
              const isActive = idx === activeIndex;
              const kw = isKeyword(c) && isActive;
              return (
                <span
                  key={`${c.startMs}-${i}`}
                  style={{
                    fontSize: cfg.size,
                    fontWeight: 800,
                    lineHeight: 1.05,
                    color: kw ? '#FFFFFF' : '#111827',
                    background: kw ? '#F97316' : 'transparent',
                    borderRadius: 14,
                    padding: kw ? '2px 12px' : '2px 2px',
                    transform: isActive ? `scale(${activePop})` : 'none',
                    display: 'inline-block',
                  }}
                >
                  {c.text}
                </span>
              );
            })}
          </div>
        </div>
      </AbsoluteFill>
    );
  }

  // ---------------- editorial: top, sans + italic serif keywords ---------------
  if (cfg.style === 'editorial') {
    return (
      <AbsoluteFill style={{pointerEvents: 'none'}}>
        <div style={{position: 'absolute', ...posStyle, display: 'flex', justifyContent: 'center'}}>
          <div
            style={{
              display: 'flex',
              flexWrap: 'wrap',
              gap: '6px 14px',
              justifyContent: 'center',
              alignItems: 'baseline',
              textAlign: 'center',
              maxWidth: '100%',
              fontFamily: "'DejaVu Sans', Arial, sans-serif",
            }}
          >
            {words.map((c, i) => {
              const idx = blockStart + i;
              const isActive = idx === activeIndex;
              const kw = isKeyword(c);
              const serif = kw;
              const token = c.text.trim();
              return (
                <span
                  key={`${c.startMs}-${i}`}
                  style={{
                    fontSize: serif ? cfg.size + 6 : cfg.size,
                    fontWeight: serif ? 500 : 600,
                    fontFamily: serif ? "'DejaVu Serif', Georgia, serif" : "'DejaVu Sans', Arial, sans-serif",
                    fontStyle: serif ? 'italic' : 'normal',
                    color: serif ? accent : '#FFF6EA',
                    lineHeight: 1.12,
                    letterSpacing: '-0.01em',
                    textShadow: '0 3px 16px rgba(0,0,0,0.65)',
                    opacity: isActive ? 1 : 0.9,
                    transform: isActive ? `scale(${1 + 0.05 * Math.sin(Math.PI * activeFrac)})` : 'none',
                    borderBottom: isActive ? `4px solid ${accent}` : '4px solid transparent',
                    paddingBottom: 2,
                    paddingLeft: 3,
                    paddingRight: 3,
                    display: 'inline-block',
                  }}
                >
                  {token}
                </span>
              );
            })}
          </div>
        </div>
      </AbsoluteFill>
    );
  }

  // ---------------- generic styles (docu, roblox, fruti, infografia, faceless) --
  const wordStyle = (c: CaptionItem, isActive: boolean): React.CSSProperties => {
    const kw = isKeyword(c);
    const base: React.CSSProperties = {
      fontSize: cfg.size,
      fontWeight: cfg.weight,
      lineHeight: 1.08,
      letterSpacing: '-0.01em',
      display: 'inline-block',
      transform: isActive ? `scale(${activePop})` : 'none',
    };
    if (cfg.style === 'roblox') {
      return {
        ...base,
        color: kw ? '#FDE047' : '#FFFFFF',
        WebkitTextStroke: '7px #0B1220',
        paintOrder: 'stroke fill',
        textShadow: '0 6px 0 rgba(11,18,32,0.85)',
      };
    }
    if (cfg.style === 'fruti') {
      return {
        ...base,
        color: kw ? '#FFE27A' : '#FFFFFF',
        textShadow: '0 3px 0 rgba(58,12,30,0.85), 0 0 22px rgba(255,122,154,0.55)',
      };
    }
    if (cfg.style === 'infografia') {
      return {
        ...base,
        color: '#FFFFFF',
        textShadow: '0 3px 14px rgba(0,0,0,0.65)',
      };
    }
    if (cfg.style === 'faceless') {
      return {
        ...base,
        color: kw ? '#FDBA74' : '#FFFFFF',
        textShadow: '0 4px 0 rgba(0,0,0,0.55), 0 0 20px rgba(0,0,0,0.45)',
      };
    }
    // docu_3d: white subtitles + yellow keyword
    return {
      ...base,
      color: kw ? '#FFD24A' : '#FFFFFF',
      textShadow: '0 3px 0 rgba(0,0,0,0.75), 0 0 18px rgba(0,0,0,0.5)',
    };
  };

  const showBlueBox = cfg.style === 'infografia' && isKeyword(active);

  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      <div
        style={{
          position: 'absolute',
          ...posStyle,
          display: 'flex',
          flexWrap: 'wrap',
          gap: '8px 16px',
          justifyContent: 'center',
          alignItems: 'center',
          textAlign: 'center',
          fontFamily: "'DejaVu Sans', Arial, sans-serif",
          maxWidth: `calc(100% - ${side * 2}px)`,
        }}
      >
        {words.map((c, i) => {
          const idx = blockStart + i;
          const isActive = idx === activeIndex;
          const token = c.text.trim();
          return (
            <span key={`${c.startMs}-${i}`} style={{position: 'relative', display: 'inline-block', padding: '0 2px'}}>
              <span style={wordStyle(c, isActive)}>{token}</span>
              {showBlueBox && isActive ? (
                <span
                  style={{
                    position: 'absolute',
                    inset: '-10px -12px',
                    border: '3px solid #38BDF8',
                    background: 'rgba(56,189,248,0.16)',
                    borderRadius: 6,
                    pointerEvents: 'none',
                  }}
                >
                  {[
                    {top: -7, left: -7},
                    {top: -7, right: -7},
                    {bottom: -7, left: -7},
                    {bottom: -7, right: -7},
                  ].map((p, k) => (
                    <span
                      key={k}
                      style={{
                        position: 'absolute',
                        width: 14,
                        height: 14,
                        background: '#FFFFFF',
                        border: '3px solid #2563EB',
                        ...p,
                      }}
                    />
                  ))}
                </span>
              ) : null}
            </span>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};
