import React from 'react';
import {AbsoluteFill, interpolate, useCurrentFrame} from 'remotion';
import type {Palette, SceneOverlay} from '../types';

type Props = {variant: string; dur: number; overlay?: SceneOverlay; palette: Palette; uid: string; idx: number};

const OUT = '#0B1220';

const studs = (x: number, y: number, cols: number, rows: number, gap: number, color: string, r = 9) => {
  const out: React.ReactNode[] = [];
  for (let i = 0; i < cols; i++) {
    for (let j = 0; j < rows; j++) {
      out.push(<circle key={`${i}-${j}`} cx={x + i * gap} cy={y + j * gap} r={r} fill={color} />);
    }
  }
  return out;
};

/** roblox_3d — blocky game/promo look (2D/SVG fallback, no WebGL). */
export const RobloxScene: React.FC<Props> = ({variant, dur, uid}) => {
  const frame = useCurrentFrame();
  const p = Math.min(1, frame / Math.max(1, dur));
  const v = variant === 'arena' || variant === 'torre' ? variant : 'campo';
  const scale = 1.03 + 0.05 * p;
  const bob = Math.sin(frame / 14) * 10;

  return (
    <AbsoluteFill style={{backgroundColor: '#0E1626', overflow: 'hidden'}}>
      <div style={{position: 'absolute', inset: 0, transform: `scale(${scale})`}}>
        {v === 'campo' && (
          <svg viewBox="0 0 1080 1920" preserveAspectRatio="xMidYMid slice" style={{position: 'absolute', inset: 0}}>
            <defs>
              <linearGradient id={`${uid}-sky`} x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#1D9BF0" />
                <stop offset="60%" stopColor="#7DD3FC" />
                <stop offset="100%" stopColor="#E0F2FE" />
              </linearGradient>
            </defs>
            <rect width="1080" height="1920" fill={`url(#${uid}-sky)`} />
            {/* blocky sun */}
            <g transform="translate(790, 470)">
              <rect x="-72" y="-72" width="144" height="144" rx="10" fill="#FDE047" stroke={OUT} strokeWidth="9" />
              {studs(-36, -36, 3, 3, 36, '#FACC15', 8)}
            </g>
            {/* blocky clouds */}
            {[
              [120, 520, 0.5, 1],
              [620, 650, 0.35, 2],
              [300, 380, 0.25, 3],
            ].map(([x, y, speed, k], i) => {
              const cx = ((x + frame * (0.3 + (i % 2) * 0.2)) % 1400) - 160;
              return (
                <g key={i} transform={`translate(${cx}, ${y})`} opacity="0.96">
                  <rect x="0" y="0" width="230" height="76" rx="18" fill="#FFFFFF" stroke={OUT} strokeWidth="7" />
                  <rect x="50" y="-44" width="130" height="70" rx="18" fill="#FFFFFF" stroke={OUT} strokeWidth="7" />
                  <rect x="72" y="-14" width="86" height="18" fill="#FFFFFF" />
                </g>
              );
            })}
            {/* blocky hills */}
            <path d="M -40 1140 L -40 980 L 190 980 L 190 900 L 440 900 L 440 980 L 660 980 L 660 860 L 930 860 L 930 980 L 1120 980 L 1120 1140 Z" fill="#4ADE80" stroke={OUT} strokeWidth="9" />
            {studs(60, 1030, 5, 2, 74, '#22C55E', 12)}
            {studs(680, 910, 4, 2, 74, '#22C55E', 12)}
            {/* green blocks */}
            <rect x="-20" y="1140" width="1120" height="820" fill="#22C55E" stroke={OUT} strokeWidth="9" />
            {studs(40, 1210, 9, 7, 118, '#16A34A', 16)}
            {/* floating blocks */}
            <g transform={`translate(150, ${840 + bob}) rotate(-8)`}>
              <rect width="130" height="130" rx="12" fill="#38BDF8" stroke={OUT} strokeWidth="9" />
              <rect x="26" y="26" width="78" height="78" rx="8" fill="#0EA5E9" stroke={OUT} strokeWidth="6" />
            </g>
            <g transform={`translate(800, ${1030 - bob}) rotate(10)`}>
              <rect width="150" height="150" rx="12" fill="#F59E0B" stroke={OUT} strokeWidth="9" />
              <rect x="32" y="32" width="86" height="86" rx="8" fill="#D97706" stroke={OUT} strokeWidth="6" />
            </g>
            {/* blocky player */}
            <g transform={`translate(470, ${1010 + Math.sin(frame / 9) * 8})`}>
              <rect x="-78" y="-64" width="156" height="150" rx="16" fill="#FDE047" stroke={OUT} strokeWidth="9" />
              <rect x="-52" y="-30" width="26" height="36" rx="6" fill={OUT} />
              <rect x="26" y="-30" width="26" height="36" rx="6" fill={OUT} />
              <path d="M -30 34 Q 0 58 30 34" stroke={OUT} strokeWidth="9" fill="none" strokeLinecap="round" />
              <rect x="-52" y="86" width="44" height="80" rx="8" fill="#2563EB" stroke={OUT} strokeWidth="9" />
              <rect x="8" y="86" width="44" height="80" rx="8" fill="#2563EB" stroke={OUT} strokeWidth="9" />
            </g>
          </svg>
        )}

        {v === 'arena' && (
          <svg viewBox="0 0 1080 1920" preserveAspectRatio="xMidYMid slice" style={{position: 'absolute', inset: 0}}>
            <defs>
              <linearGradient id={`${uid}-bg`} x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#0A1020" />
                <stop offset="55%" stopColor="#16243D" />
                <stop offset="100%" stopColor="#0B1220" />
              </linearGradient>
              <radialGradient id={`${uid}-glow`} cx="50%" cy="30%" r="60%">
                <stop offset="0%" stopColor="#38BDF8" stopOpacity="0.35" />
                <stop offset="100%" stopColor="#38BDF8" stopOpacity="0" />
              </radialGradient>
            </defs>
            <rect width="1080" height="1920" fill={`url(#${uid}-bg)`} />
            <rect width="1080" height="1920" fill={`url(#${uid}-glow)`} />
            {/* Pong / arcade: dos paletas y una pelota */}
            <rect x="80" y="520" width="920" height="980" rx="28" fill="#0F1A2E" stroke="#38BDF8" strokeWidth="8" />
            <line x1="540" y1="560" x2="540" y2="1460" stroke="#38BDF8" strokeWidth="6" strokeDasharray="18 18" opacity="0.6" />
            {(() => {
              const t = frame;
              const ballX = 540 + Math.sin(t / 18) * 300;
              const ballY = 980 + Math.sin(t / 12) * 320;
              const leftY = 980 + Math.sin(t / 16) * 220;
              const rightY = 980 + Math.sin(t / 14 + 1.2) * 220;
              return (
                <g>
                  {/* left paddle */}
                  <rect x="140" y={leftY - 110} width="36" height="220" rx="10" fill="#22C55E" stroke={OUT} strokeWidth="7" />
                  {/* right paddle */}
                  <rect x="904" y={rightY - 110} width="36" height="220" rx="10" fill="#F59E0B" stroke={OUT} strokeWidth="7" />
                  {/* ball */}
                  <rect x={ballX - 28} y={ballY - 28} width="56" height="56" rx="10" fill="#FDE047" stroke={OUT} strokeWidth="7" />
                  <rect x={ballX - 12} y={ballY - 12} width="24" height="24" rx="4" fill="#FFFFFF" opacity="0.7" />
                  {/* score blocks */}
                  <text x="420" y="700" fontSize="96" fontWeight="900" fill="#E5E7EB" fontFamily="DejaVu Sans, Arial, sans-serif">1</text>
                  <text x="620" y="700" fontSize="96" fontWeight="900" fill="#E5E7EB" fontFamily="DejaVu Sans, Arial, sans-serif">0</text>
                </g>
              );
            })()}
            {/* blocky floor accent */}
            {Array.from({length: 6}).map((_, i) => (
              <rect key={i} x={120 + i * 150} y={1580} width="110" height="54" rx="10" fill={i % 2 ? '#1E3A5F' : '#12233C'} stroke={OUT} strokeWidth="6" />
            ))}
            {/* small blocky character */}
            <g transform={`translate(540, ${1685 + Math.sin(frame / 10) * 6})`}>
              <rect x="-52" y="-52" width="104" height="104" rx="12" fill="#FDE047" stroke={OUT} strokeWidth="8" />
              <rect x="-30" y="-22" width="18" height="24" rx="4" fill={OUT} />
              <rect x="12" y="-22" width="18" height="24" rx="4" fill={OUT} />
            </g>
          </svg>
        )}

        {v === 'torre' && (
          <svg viewBox="0 0 1080 1920" preserveAspectRatio="xMidYMid slice" style={{position: 'absolute', inset: 0}}>
            <defs>
              <linearGradient id={`${uid}-sky3`} x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#0E1626" />
                <stop offset="55%" stopColor="#1E3A5F" />
                <stop offset="100%" stopColor="#38BDF8" />
              </linearGradient>
            </defs>
            <rect width="1080" height="1920" fill={`url(#${uid}-sky3)`} />
            {Array.from({length: 40}).map((_, i) => (
              <rect key={i} x={(i * 173) % 1080} y={(i * 71) % 700} width={i % 4 === 0 ? 6 : 3} height={i % 4 === 0 ? 6 : 3} fill="#FFFFFF" opacity={0.35 + 0.3 * Math.sin(frame / 20 + i)} />
            ))}
            {/* ground */}
            <rect x="-20" y="1500" width="1120" height="460" fill="#22C55E" stroke={OUT} strokeWidth="9" />
            {studs(40, 1570, 9, 3, 118, '#16A34A', 16)}
            {/* tower */}
            {[
              {y: 1300, c: '#EF4444', d: '#B91C1C'},
              {y: 1150, c: '#F59E0B', d: '#B45309'},
              {y: 1000, c: '#22C55E', d: '#15803D'},
              {y: 850, c: '#38BDF8', d: '#0369A1'},
              {y: 700, c: '#A855F7', d: '#6D28D9'},
            ].map((b, i) => (
              <g key={i} transform={`translate(${430 + Math.sin(frame / 18 + i) * (i * 3)}, ${b.y})`}>
                <rect x="0" y="0" width="220" height="150" rx="14" fill={b.c} stroke={OUT} strokeWidth="9" />
                <rect x="0" y="0" width="220" height="34" rx="12" fill="#FFFFFF" opacity="0.18" />
                {studs(30, 46, 4, 3, 52, b.d, 11)}
                <rect x="28" y="24" width="34" height="38" rx="6" fill={OUT} />
                <rect x="158" y="24" width="34" height="38" rx="6" fill={OUT} />
                <path d="M 78 96 Q 110 122 142 96" stroke={OUT} strokeWidth="9" fill="none" strokeLinecap="round" />
              </g>
            ))}
            {/* coins */}
            {[
              [170, 940, 0.0],
              [870, 1080, 1.7],
              [220, 640, 2.6],
              [840, 600, 0.8],
            ].map(([x, y, ph], i) => {
              const w = 34 + Math.abs(Math.cos(frame / 12 + ph)) * 52;
              return (
                <g key={i} transform={`translate(${x}, ${y + Math.sin(frame / 15 + ph) * 14})`}>
                  <ellipse rx={w} ry="52" fill="#FDE047" stroke={OUT} strokeWidth="8" />
                  <rect x="-18" y="-18" width="36" height="36" rx="5" fill="#F59E0B" stroke={OUT} strokeWidth="6" />
                </g>
              );
            })}
          </svg>
        )}
      </div>
    </AbsoluteFill>
  );
};
