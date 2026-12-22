import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import type {Palette, SceneOverlay} from '../types';

type Props = {variant: string; dur: number; overlay?: SceneOverlay; palette: Palette; uid: string; idx: number};

const INK = '#4A0D16';

const Eyes: React.FC<{x1: number; x2: number; y: number; look: number; blink: boolean; ink?: string}> = ({x1, x2, y, look, blink, ink = INK}) => (
  <g>
    {blink ? (
      <>
        <path d={`M ${x1 - 30} ${y} Q ${x1} ${y + 16} ${x1 + 30} ${y}`} stroke={ink} strokeWidth="10" fill="none" strokeLinecap="round" />
        <path d={`M ${x2 - 30} ${y} Q ${x2} ${y + 16} ${x2 + 30} ${y}`} stroke={ink} strokeWidth="10" fill="none" strokeLinecap="round" />
      </>
    ) : (
      <>
        <ellipse cx={x1} cy={y} rx="34" ry="42" fill="#FFFFFF" stroke={ink} strokeWidth="6" />
        <ellipse cx={x2} cy={y} rx="34" ry="42" fill="#FFFFFF" stroke={ink} strokeWidth="6" />
        <circle cx={x1 + look * 12} cy={y + 6} r="17" fill={ink} />
        <circle cx={x2 + look * 12} cy={y + 6} r="17" fill={ink} />
        <circle cx={x1 + look * 12 - 6} cy={y} r="5" fill="#FFFFFF" />
        <circle cx={x2 + look * 12 - 6} cy={y} r="5" fill="#FFFFFF" />
      </>
    )}
  </g>
);

/** fruti_novela — Pixar-style fruit drama, clean 2D fallback when no external clip is uploaded. */
export const FrutiScene: React.FC<Props> = ({variant, dur, uid}) => {
  const frame = useCurrentFrame();
  const p = Math.min(1, frame / Math.max(1, dur));
  const scale = 1.02 + 0.07 * p;
  const look = Math.sin(frame / 22);
  const blinkOn = Math.sin(frame / 16 + 1.2) > 0.965;
  const v = variant === 'platano' || variant === 'grupo' ? variant : 'manzana';
  const bob = Math.sin(frame / 16) * 8;

  const g = (n: string) => `url(#${uid}-${n})`;

  const Apple: React.FC<{x: number; y: number; s: number; rot?: number}> = ({x, y, s, rot = 0}) => (
    <g transform={`translate(${x}, ${y + bob}) scale(${s}) rotate(${rot})`}>
      <ellipse cx="0" cy="210" rx="190" ry="30" fill="#000" opacity="0.3" />
      <circle cx="0" cy="0" r="165" fill={g('apple')} stroke={INK} strokeWidth="8" />
      <path d="M -8 -150 Q -4 -200 22 -232" stroke="#5B2B12" strokeWidth="18" fill="none" strokeLinecap="round" />
      <ellipse cx="62" cy="-196" rx="62" ry="26" fill="#4ADE80" stroke="#166534" strokeWidth="7" transform="rotate(-24 62 -196)" />
      <ellipse cx="-78" cy="-84" rx="40" ry="64" fill="#FFFFFF" opacity="0.26" transform="rotate(22 -78 -84)" />
      <Eyes x1={-56} x2={56} y={-24} look={look} blink={blinkOn} />
      <path d="M -100 -78 L -40 -64" stroke={INK} strokeWidth="11" strokeLinecap="round" />
      <path d="M 100 -78 L 40 -64" stroke={INK} strokeWidth="11" strokeLinecap="round" />
      <circle cx="-108" cy="46" r="24" fill="#FF8FA3" opacity="0.55" />
      <circle cx="108" cy="46" r="24" fill="#FF8FA3" opacity="0.55" />
      <ellipse cx="0" cy="78" rx="18" ry="24" fill={INK} />
    </g>
  );

  const Banana: React.FC<{x: number; y: number; s: number; rot?: number}> = ({x, y, s, rot = -18}) => (
    <g transform={`translate(${x}, ${y + bob * 0.7}) scale(${s}) rotate(${rot})`}>
      <ellipse cx="10" cy="170" rx="210" ry="28" fill="#000" opacity="0.28" />
      {/* cuerpo curvo real de banana */}
      <path d="M -210 70 C -170 -40, -60 -150, 120 -170 C 190 -178, 235 -140, 220 -105 C 170 -145, 80 -130, -20 -40 C -95 30, -120 95, -95 145 C -160 150, -235 130, -210 70 Z" fill={g('banana')} stroke="#A16207" strokeWidth="9" />
      {/* punta y tallo */}
      <path d="M 214 -126 C 250 -150, 270 -132, 252 -102 C 238 -118, 228 -122, 214 -126 Z" fill="#92400E" stroke="#78350F" strokeWidth="5" />
      <path d="M -210 72 C -238 96, -252 128, -228 150 C -214 126, -200 108, -178 96 Z" fill="#A16207" stroke="#78350F" strokeWidth="5" />
      {/* líneas de la cáscara */}
      <path d="M -150 72 C -70 -30, 60 -120, 185 -132" stroke="#D97706" strokeWidth="6" fill="none" opacity="0.55" />
      <path d="M -120 100 C -30 -10, 70 -92, 175 -110" stroke="#FEF9C3" strokeWidth="10" fill="none" opacity="0.35" strokeLinecap="round" />
      <Eyes x1={-40} x2={56} y={-18} look={look} blink={blinkOn} />
      <path d="M -82 -66 L -18 -54" stroke={INK} strokeWidth="10" strokeLinecap="round" />
      <path d="M 96 -66 L 34 -54" stroke={INK} strokeWidth="10" strokeLinecap="round" />
      <path d="M -16 44 Q 8 72 36 44" stroke={INK} strokeWidth="10" fill="none" strokeLinecap="round" />
    </g>
  );

  const Lemon: React.FC<{x: number; y: number; s: number; rot?: number}> = ({x, y, s, rot = 0}) => (
    <g transform={`translate(${x}, ${y + bob * 0.85}) scale(${s}) rotate(${rot})`}>
      <ellipse cx="0" cy="120" rx="150" ry="24" fill="#000" opacity="0.28" />
      <ellipse cx="0" cy="0" rx="138" ry="104" fill={g('lemon')} stroke="#A16207" strokeWidth="9" />
      <circle cx="-140" cy="0" r="17" fill="#FDE047" stroke="#A16207" strokeWidth="8" />
      <circle cx="140" cy="0" r="17" fill="#FDE047" stroke="#A16207" strokeWidth="8" />
      <ellipse cx="-44" cy="-52" rx="34" ry="18" fill="#FFFFFF" opacity="0.4" transform="rotate(-18 -44 -52)" />
      <Eyes x1={-44} x2={44} y={-14} look={look} blink={blinkOn} />
      <path d="M -76 -56 L -22 -46" stroke={INK} strokeWidth="10" strokeLinecap="round" />
      <path d="M 76 -56 L 22 -46" stroke={INK} strokeWidth="10" strokeLinecap="round" />
      <path d="M -18 40 Q 0 62 18 40" stroke={INK} strokeWidth="10" fill="none" strokeLinecap="round" />
    </g>
  );

  return (
    <AbsoluteFill style={{backgroundColor: '#2A0E1B', overflow: 'hidden'}}>
      <div style={{position: 'absolute', inset: 0, transform: `scale(${scale})`}}>
        <svg viewBox="0 0 1080 1920" preserveAspectRatio="xMidYMid slice" style={{position: 'absolute', inset: 0}}>
          <defs>
            <linearGradient id={`${uid}-kitchen`} x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#240B16" />
              <stop offset="45%" stopColor="#4A172C" />
              <stop offset="100%" stopColor="#7A2E3F" />
            </linearGradient>
            <linearGradient id={`${uid}-win`} x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#FFF1C9" />
              <stop offset="100%" stopColor="#FFB86B" />
            </linearGradient>
            <linearGradient id={`${uid}-table`} x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#6B2536" />
              <stop offset="100%" stopColor="#2A0D17" />
            </linearGradient>
            <radialGradient id={`${uid}-apple`} cx="35%" cy="30%" r="80%">
              <stop offset="0%" stopColor="#FF8A8A" />
              <stop offset="55%" stopColor="#E11D48" />
              <stop offset="100%" stopColor="#9F1239" />
            </radialGradient>
            <linearGradient id={`${uid}-banana`} x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stopColor="#FEF08A" />
              <stop offset="55%" stopColor="#FDE047" />
              <stop offset="100%" stopColor="#F59E0B" />
            </linearGradient>
            <radialGradient id={`${uid}-lemon`} cx="35%" cy="30%" r="80%">
              <stop offset="0%" stopColor="#FEF9C3" />
              <stop offset="60%" stopColor="#FDE047" />
              <stop offset="100%" stopColor="#EAB308" />
            </radialGradient>
          </defs>

          <rect width="1080" height="1920" fill={`url(#${uid}-kitchen)`} />
          {/* window + warm light */}
          <g>
            <rect x="640" y="300" width="340" height="520" rx="24" fill={`url(#${uid}-win)`} stroke="#3A1426" strokeWidth="16" />
            <rect x="804" y="300" width="14" height="520" fill="#3A1426" />
            <rect x="640" y="552" width="340" height="14" fill="#3A1426" />
            <polygon points="640,300 980,300 800,1300 220,1300" fill="#FFE7A8" opacity="0.10" />
          </g>
          {/* curtain */}
          <path d="M -20 280 Q 160 320 220 620 Q 120 780 -20 860 Z" fill="#3B0F1F" />
          <path d="M 40 300 Q 120 460 110 760" stroke="#FF8FA3" strokeWidth="6" fill="none" opacity="0.25" />
          {/* shelves & jars silhouettes */}
          <rect x="60" y="980" width="360" height="20" rx="8" fill="#2A0D17" />
          <rect x="110" y="880" width="70" height="100" rx="14" fill="#B45309" opacity="0.55" />
          <rect x="210" y="910" width="58" height="70" rx="12" fill="#F472B6" opacity="0.45" />
          <rect x="300" y="850" width="76" height="130" rx="16" fill="#FDE047" opacity="0.4" />
          {/* table */}
          <rect x="-20" y="1210" width="1120" height="760" fill={`url(#${uid}-table)`} />
          <rect x="-20" y="1210" width="1120" height="26" fill="#FFB4A2" opacity="0.22" />
          <ellipse cx="540" cy="1240" rx="430" ry="56" fill="#1A0610" opacity="0.35" />

          {/* fruits */}
          {v === 'manzana' && (
            <>
              <Lemon x={190} y={1030} s={0.62} rot={-6} />
              <Banana x={790} y={960} s={0.86} rot={14} />
              <Apple x={500} y={860} s={1.22} />
            </>
          )}
          {v === 'platano' && (
            <>
              <Apple x={170} y={1030} s={0.62} />
              <Lemon x={900} y={1010} s={0.7} rot={8} />
              <Banana x={560} y={820} s={1.42} rot={-10} />
            </>
          )}
          {v === 'grupo' && (
            <>
              <Apple x={290} y={900} s={0.95} />
              <Lemon x={580} y={960} s={0.82} />
              <Banana x={820} y={860} s={0.95} rot={6} />
            </>
          )}

          {/* floating little hearts */}
          {Array.from({length: 6}).map((_, i) => {
            const x = 140 + i * 150 + Math.sin(frame / 20 + i) * 24;
            const y = 500 - ((frame * (0.8 + (i % 3) * 0.3) + i * 90) % 340);
            const o = 0.16 + 0.14 * Math.sin(frame / 12 + i);
            return (
              <path
                key={i}
                transform={`translate(${x}, ${y}) scale(${0.8 + (i % 3) * 0.25})`}
                d="M 0 14 C -26 -8 -18 -34 0 -18 C 18 -34 26 -8 0 14 Z"
                fill="#FF9FB2"
                opacity={o}
              />
            );
          })}
        </svg>

        <AbsoluteFill style={{background: 'radial-gradient(circle at 50% 42%, rgba(0,0,0,0) 42%, rgba(20,4,10,0.55) 100%)'}} />
      </div>
    </AbsoluteFill>
  );
};
