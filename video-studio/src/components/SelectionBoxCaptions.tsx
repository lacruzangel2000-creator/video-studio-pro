import React, {useEffect, useMemo, useState} from 'react';
import {AbsoluteFill, continueRender, delayRender, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';

type CaptionItem = {
  text: string;
  startMs: number;
  endMs: number;
  timestampMs?: number | null;
  confidence?: number | null;
  highlight?: boolean;
};

function normalize(items: any[]): CaptionItem[] {
  return (items || [])
    .filter((x) => x && typeof x.text === 'string')
    .map((x) => ({
      text: String(x.text),
      startMs: Number(x.startMs ?? 0),
      endMs: Number(x.endMs ?? 0),
      timestampMs: x.timestampMs ?? null,
      confidence: x.confidence ?? null,
      highlight: Boolean(x.highlight),
    }))
    .filter((x) => Number.isFinite(x.startMs) && Number.isFinite(x.endMs) && x.endMs >= x.startMs);
}

export const SelectionBoxCaptions: React.FC<{
  captionsSrc?: string;
  highlightWords?: string[];
  maxVisible?: number;
}> = ({captionsSrc = '/audio/captions.json', highlightWords = [], maxVisible = 6}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const [captions, setCaptions] = useState<CaptionItem[]>([]);

  useEffect(() => {
    let cancelled = false;
    const raw = captionsSrc || '';
    if (!raw) { setCaptions([]); return; }
    const src = raw.startsWith('http') ? raw : staticFile(raw.replace(/^\//,''));
    const handle = delayRender('load-captions');
    fetch(src)
      .then((r) => (r.ok ? r.json() : []))
      .then((data) => {
        if (cancelled) return;
        const items = Array.isArray(data) ? data : (data?.captions || []);
        setCaptions(normalize(items));
        continueRender(handle);
      })
      .catch(() => {
        if (!cancelled) setCaptions([]);
        continueRender(handle);
      });
    return () => {
      cancelled = true;
    };
  }, [captionsSrc]);

  const nowMs = (frame / fps) * 1000;
  const activeIndex = captions.findIndex((c) => nowMs >= c.startMs && nowMs <= c.endMs);
  const windowStart = Math.max(0, (activeIndex === -1 ? 0 : activeIndex) - 2);
  const visible = captions.slice(windowStart, windowStart + maxVisible);

  const highlightSet = useMemo(() => new Set(highlightWords.map((w) => w.toLowerCase().trim()).filter(Boolean)), [highlightWords]);

  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      <div
        style={{
          position: 'absolute',
          left: 120,
          right: 120,
          bottom: 320,
          display: 'flex',
          flexWrap: 'wrap',
          gap: 14,
          justifyContent: 'center',
          alignItems: 'center',
          textAlign: 'center',
          fontFamily: 'Inter, Arial, sans-serif',
        }}
      >
        {visible.map((c, i) => {
          const active = nowMs >= c.startMs && nowMs <= c.endMs;
          const highlighted = c.highlight || highlightSet.has(c.text.toLowerCase().trim());
          return (
            <div
              key={`${c.startMs}-${i}-${c.text}`}
              style={{
                position: 'relative',
                padding: '10px 14px',
                color: 'white',
                fontSize: 52,
                fontWeight: 800,
                lineHeight: 1.05,
                letterSpacing: '-0.02em',
                textShadow: '0 2px 10px rgba(0,0,0,0.45)',
                opacity: active ? 1 : 0.55,
                transform: active ? 'scale(1)' : 'scale(0.98)',
              }}
            >
              {highlighted ? (
                <div
                  style={{
                    position: 'absolute',
                    inset: -6,
                    background: 'rgba(37,99,235,0.25)',
                    border: '2px solid #3B82F6',
                    borderRadius: 4,
                  }}
                >
                  {[
                    {top: -5, left: -5},
                    {top: -5, right: -5},
                    {bottom: -5, left: -5},
                    {bottom: -5, right: -5},
                  ].map((pos, idx) => (
                    <div
                      key={idx}
                      style={{
                        position: 'absolute',
                        width: 10,
                        height: 10,
                        background: 'white',
                        border: '1px solid #2563EB',
                        ...pos,
                      }}
                    />
                  ))}
                </div>
              ) : null}
              <span style={{position: 'relative', zIndex: 2}}>{c.text}</span>
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};
