import React from 'react';
import {AbsoluteFill, Easing, interpolate, useCurrentFrame} from 'remotion';
import type {Palette, SceneOverlay} from '../types';

type Props = {variant: string; dur: number; overlay?: SceneOverlay; palette: Palette; uid: string; idx: number};
const clamp = {extrapolateLeft: 'clamp' as const, extrapolateRight: 'clamp' as const};
const INK = '#111827';

/** caricatura_2d — flat 2D explainer with simple animated graphics (light background). */
export const CaricaturaScene: React.FC<Props> = ({variant, dur, uid}) => {
  const frame = useCurrentFrame();
  const p = Math.min(1, frame / Math.max(1, dur));
  const v = variant === 'moleculas' || variant === 'pasos' ? variant : 'cielo';
  const scale = 1.01 + 0.035 * p;
  const g = (n: string) => `url(#${uid}-${n})`;

  return (
    <AbsoluteFill style={{backgroundColor: '#FFF7E6', overflow: 'hidden'}}>
      <div style={{position: 'absolute', inset: 0, transform: `scale(${scale})`}}>
        <svg viewBox="0 0 1080 1920" preserveAspectRatio="xMidYMid slice" style={{position: 'absolute', inset: 0}}>
          <defs>
            <linearGradient id={`${uid}-sky`} x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#38BDF8" />
              <stop offset="70%" stopColor="#BAE6FD" />
              <stop offset="100%" stopColor="#E0F2FE" />
            </linearGradient>
            <clipPath id={`${uid}-clip`}>
              <rect x="70" y="340" width="940" height="840" rx="46" />
            </clipPath>
            <pattern id={`${uid}-dots`} width="46" height="46" patternUnits="userSpaceOnUse">
              <circle cx="8" cy="8" r="4" fill="#111827" opacity="0.07" />
            </pattern>
          </defs>

          <rect width="1080" height="1920" fill="#FFF7E6" />
          <rect width="1080" height="1920" fill={`url(#${uid}-dots)`} />
          {/* little flat stars / doodles in background */}
          {Array.from({length: 9}).map((_, i) => (
            <circle key={i} cx={(i * 173 + 60) % 1020} cy={(i % 2 === 0 ? 190 : 1290) + Math.sin(frame / 18 + i) * 10} r={i % 3 === 0 ? 16 : 9} fill={i % 2 ? '#FDBB2D' : '#93C5FD'} opacity="0.7" />
          ))}

          {v === 'cielo' && (
            <g>
              <rect x="70" y="340" width="940" height="840" rx="46" fill={g('sky')} stroke={INK} strokeWidth="9" />
              <g clipPath={`url(#${uid}-clip)`}>
                {/* rotating sun */}
                <g transform={`translate(250, 560) rotate(${frame * 0.6})`}>
                  {Array.from({length: 10}).map((_, i) => (
                    <line key={i} x1="0" y1="-104" x2="0" y2="-146" stroke="#F59E0B" strokeWidth="12" strokeLinecap="round" transform={`rotate(${i * 36})`} />
                  ))}
                  <circle r="76" fill="#FBBF24" stroke={INK} strokeWidth="9" />
                </g>
                {/* drifting clouds */}
                {[
                  [160, 700, 0.9],
                  [520, 470, 0.55],
                  [300, 860, 0.4],
                ].map(([x, y, speed], i) => {
                  const cx = x + ((frame * speed) % 260);
                  return (
                    <g key={i} transform={`translate(${cx}, ${y})`}>
                      <ellipse cx="0" cy="0" rx="86" ry="46" fill="#FFFFFF" stroke={INK} strokeWidth="8" />
                      <ellipse cx="-58" cy="14" rx="52" ry="34" fill="#FFFFFF" stroke={INK} strokeWidth="8" />
                      <ellipse cx="60" cy="16" rx="58" ry="34" fill="#FFFFFF" stroke={INK} strokeWidth="8" />
                      <rect x="-100" y="8" width="200" height="42" fill="#FFFFFF" />
                    </g>
                  );
                })}
                {/* flat hills */}
                <path d="M 40 1180 Q 270 1010 520 1150 Q 760 1000 1040 1160 L 1040 1220 L 40 1220 Z" fill="#86EFAC" stroke={INK} strokeWidth="9" />
                <path d="M 40 1180 Q 300 1100 560 1190 Q 800 1100 1040 1190 L 1040 1220 L 40 1220 Z" fill="#4ADE80" stroke={INK} strokeWidth="9" />
                {/* flat kid character */}
                <g transform={`translate(730, ${930 + Math.sin(frame / 12) * 8})`}>
                  <rect x="-52" y="40" width="104" height="150" rx="26" fill="#2563EB" stroke={INK} strokeWidth="9" />
                  <circle cx="0" cy="-36" r="78" fill="#FDBA74" stroke={INK} strokeWidth="9" />
                  <path d="M -78 -60 Q -40 -128 74 -86 Q 30 -100 -6 -96 Q -46 -92 -78 -60 Z" fill="#1F2937" stroke={INK} strokeWidth="7" />
                  <circle cx="-26" cy="-38" r="9" fill={INK} />
                  <circle cx="26" cy="-38" r="9" fill={INK} />
                  <path d="M -26 4 Q 0 30 28 4" stroke={INK} strokeWidth="9" fill="none" strokeLinecap="round" />
                  {/* waving arm */}
                  <g transform={`rotate(${-28 + Math.sin(frame / 8) * 24} 52 54)`}>
                    <rect x="36" y="46" width="34" height="120" rx="17" fill="#FDBA74" stroke={INK} strokeWidth="9" />
                  </g>
                  <rect x="-48" y="176" width="38" height="78" rx="14" fill="#1F2937" stroke={INK} strokeWidth="9" />
                  <rect x="10" y="176" width="38" height="78" rx="14" fill="#1F2937" stroke={INK} strokeWidth="9" />
                </g>
              </g>
            </g>
          )}

          {v === 'moleculas' && (
            <g>
              {/* flat sun + rays */}
              <g transform="translate(840, 500)">
                <circle r="82" fill="#FBBF24" stroke={INK} strokeWidth="9" />
                {Array.from({length: 8}).map((_, i) => (
                  <line key={i} x1="0" y1="-108" x2="0" y2="-146" stroke="#F59E0B" strokeWidth="12" strokeLinecap="round" transform={`rotate(${i * 45 + frame * 0.4})`} />
                ))}
              </g>
              {/* light waves */}
              {[0, 1, 2, 3].map((i) => {
                const y = 720 + i * 86;
                const off = (frame * (3 + i)) % 120;
                return (
                  <path
                    key={i}
                    d={`M ${120 - off} ${y} q 30 -34 60 0 t 60 0 t 60 0 t 60 0 t 60 0 t 60 0 t 60 0 t 60 0 t 60 0 t 60 0 t 60 0 t 60 0 t 60 0 t 60 0 t 60 0`}
                    fill="none"
                    stroke={i % 2 === 0 ? '#3B82F6' : '#F59E0B'}
                    strokeWidth="12"
                    strokeLinecap="round"
                    opacity={0.85 - i * 0.1}
                  />
                );
              })}
              {/* molecule cluster */}
              {[
                {cx: 320, cy: 1080, r: 84, c: '#60A5FA'},
                {cx: 470, cy: 950, r: 58, c: '#F87171'},
                {cx: 540, cy: 1140, r: 64, c: '#FBBF24'},
              ].map((m, i) => (
                <g key={i} transform={`translate(${m.cx + Math.sin(frame / 15 + i * 2) * 22}, ${m.cy + Math.cos(frame / 17 + i) * 18})`}>
                  <circle r={m.r} fill={m.c} stroke={INK} strokeWidth="9" />
                  <circle cx={-m.r * 0.3} cy={-m.r * 0.32} r={m.r * 0.2} fill="#FFFFFF" opacity="0.55" />
                </g>
              ))}
              <line x1="320" y1="1080" x2="470" y2="950" stroke={INK} strokeWidth="9" strokeDasharray="16 12" />
              <line x1="470" y1="950" x2="540" y2="1140" stroke={INK} strokeWidth="9" strokeDasharray="16 12" />
              <line x1="320" y1="1080" x2="540" y2="1140" stroke={INK} strokeWidth="9" strokeDasharray="16 12" />
              {/* light beams leaving molecules */}
              {[0, 1, 2].map((i) => (
                <path
                  key={i}
                  d={`M ${360 + i * 90} ${1040 - i * 40} Q ${470 + i * 80} ${870 - i * 20} ${640 + i * 90} ${760 - i * 10}`}
                  fill="none"
                  stroke="#2563EB"
                  strokeWidth="10"
                  strokeLinecap="round"
                  strokeDasharray="24 26"
                  strokeDashoffset={-frame * (3 + i)}
                  opacity="0.7"
                />
              ))}
            </g>
          )}

          {v === 'pasos' && (
            <g>
              {[
                {x: 110, y: 1000, icon: 'sun', color: '#FDE68A'},
                {x: 400, y: 760, icon: 'mol', color: '#BFDBFE'},
                {x: 690, y: 520, icon: 'up', color: '#BBF7D0'},
              ].map((c, i) => {
                const start = i * 14;
                const s = interpolate(frame, [start, start + 16], [0.7, 1], {...clamp, easing: Easing.out(Easing.back(1.4))});
                const o = interpolate(frame, [start, start + 8], [0, 1], clamp);
                return (
                  <g key={i} transform={`translate(${c.x + 140}, ${c.y + 140}) scale(${s}) translate(-140, -140)`} opacity={o}>
                    <rect x="6" y="12" width="280" height="300" rx="30" fill={INK} opacity="0.9" />
                    <rect x="0" y="0" width="280" height="300" rx="30" fill={c.color} stroke={INK} strokeWidth="9" />
                    <circle cx="140" cy="150" r="88" fill="#FFFFFF" stroke={INK} strokeWidth="9" />
                    {c.icon === 'sun' && (
                      <g transform={`translate(140, 150) rotate(${frame})`}>
                        {Array.from({length: 8}).map((_, k) => (
                          <line key={k} x1="0" y1="-46" x2="0" y2="-66" stroke="#F59E0B" strokeWidth="9" strokeLinecap="round" transform={`rotate(${k * 45})`} />
                        ))}
                        <circle r="34" fill="#FBBF24" stroke={INK} strokeWidth="7" />
                      </g>
                    )}
                    {c.icon === 'mol' && (
                      <g>
                        <circle cx="-30" cy="-18" r="26" fill="#60A5FA" stroke={INK} strokeWidth="7" />
                        <circle cx="26" cy="-30" r="20" fill="#F87171" stroke={INK} strokeWidth="7" />
                        <circle cx="12" cy="28" r="22" fill="#FBBF24" stroke={INK} strokeWidth="7" />
                      </g>
                    )}
                    {c.icon === 'up' && (
                      <g transform={`translate(0, ${Math.sin(frame / 10) * 6})`}>
                        <path d="M 0 -52 L 52 8 L 22 8 L 22 54 L -22 54 L -22 8 L -52 8 Z" fill="#22C55E" stroke={INK} strokeWidth="8" strokeLinejoin="round" />
                      </g>
                    )}
                  </g>
                );
              })}
              {/* arrows between cards */}
              {[
                [410, 1030, 480, 800],
                [700, 790, 770, 560],
              ].map(([x1, y1, x2, y2], i) => {
                const t = interpolate(frame, [18 + i * 14, 34 + i * 14], [0, 1], clamp);
                return (
                  <g key={i} opacity={t}>
                    <line x1={x1} y1={y1} x2={x2} y2={y2} stroke={INK} strokeWidth="10" strokeLinecap="round" strokeDasharray="18 14" />
                    <path d={`M ${x2 - 10} ${y2 + 22} L ${x2 + 8} ${y2 - 6} L ${x2 + 28} ${y2 + 20}`} fill="none" stroke={INK} strokeWidth="10" strokeLinecap="round" strokeLinejoin="round" />
                  </g>
                );
              })}
            </g>
          )}
        </svg>
      </div>
    </AbsoluteFill>
  );
};
