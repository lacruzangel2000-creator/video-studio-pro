import React from 'react';
import {AbsoluteFill, Easing, interpolate, useCurrentFrame} from 'remotion';
import type {Palette, SceneOverlay} from '../types';

type Props = {variant: string; dur: number; overlay?: SceneOverlay; palette: Palette; uid: string; idx: number};
const clamp = {extrapolateLeft: 'clamp' as const, extrapolateRight: 'clamp' as const};

/** infografia_vector — clean vector motion graphics (bars / donut / network). */
export const InfografiaScene: React.FC<Props> = ({variant, dur, palette, uid}) => {
  const frame = useCurrentFrame();
  const p = Math.min(1, frame / Math.max(1, dur));
  const v = variant === 'dona' || variant === 'red' ? variant : 'barras';
  const A = palette.accent;
  const B = palette.accent2;
  const ease = Easing.out(Easing.cubic);

  return (
    <AbsoluteFill style={{backgroundColor: '#071426', overflow: 'hidden'}}>
      <div style={{position: 'absolute', inset: 0, transform: `scale(${1.02 + 0.04 * p})`}}>
        <svg viewBox="0 0 1080 1920" preserveAspectRatio="xMidYMid slice" style={{position: 'absolute', inset: 0}}>
          <defs>
            <linearGradient id={`${uid}-bg`} x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stopColor="#06101F" />
              <stop offset="55%" stopColor="#0B2138" />
              <stop offset="100%" stopColor="#071426" />
            </linearGradient>
            <pattern id={`${uid}-grid`} width="60" height="60" patternUnits="userSpaceOnUse">
              <path d="M 60 0 L 0 0 0 60" fill="none" stroke="#1E3A5F" strokeWidth="1.5" opacity="0.55" />
            </pattern>
            <radialGradient id={`${uid}-halo`} cx="50%" cy="40%" r="55%">
              <stop offset="0%" stopColor="#38BDF8" stopOpacity="0.22" />
              <stop offset="100%" stopColor="#38BDF8" stopOpacity="0" />
            </radialGradient>
          </defs>
          <rect width="1080" height="1920" fill={`url(#${uid}-bg)`} />
          <rect width="1080" height="1920" fill={`url(#${uid}-grid)`} />
          <rect width="1080" height="1920" fill={`url(#${uid}-halo)`} />

          {v === 'barras' && (
            <g>
              {/* frame corners */}
              <path d="M 90 420 L 90 360 L 150 360 M 930 360 L 990 360 L 990 420 M 90 1180 L 90 1240 L 150 1240 M 930 1240 L 990 1240 L 990 1180" fill="none" stroke={A} strokeWidth="4" opacity="0.7" />
              {/* axes */}
              <line x1="150" y1="1160" x2="940" y2="1160" stroke="#A8C1DC" strokeWidth="3" opacity="0.55" />
              <line x1="150" y1="520" x2="150" y2="1160" stroke="#A8C1DC" strokeWidth="3" opacity="0.55" />
              {[0, 1, 2, 3, 4, 5].map((i) => (
                <line key={i} x1="150" y1={1160 - i * 106} x2="940" y2={1160 - i * 106} stroke="#A8C1DC" strokeWidth="1.5" opacity="0.14" />
              ))}
              {/* bars */}
              {[0.34, 0.52, 0.44, 0.72, 0.92].map((h, i) => {
                const grow = interpolate(frame, [i * 7, i * 7 + 24], [0, 1], {...clamp, easing: ease});
                const bh = 520 * h * grow;
                const x = 200 + i * 148;
                const col = i % 2 === 0 ? A : B;
                return (
                  <g key={i}>
                    <rect x={x} y={1160 - 520 * h} width="84" height={520 * h} rx="10" fill="#FFFFFF" opacity="0.05" />
                    <rect x={x} y={1160 - bh} width="84" height={bh} rx="10" fill={col} />
                    <rect x={x} y={1160 - bh} width="84" height="12" rx="6" fill="#FFFFFF" opacity="0.35" />
                  </g>
                );
              })}
              {/* trend line */}
              {(() => {
                const pts = [0.34, 0.52, 0.44, 0.72, 0.92].map((h, i) => [242 + i * 148, 1160 - 520 * h - 26] as const);
                const d = pts.map(([x, y], i) => `${i === 0 ? 'M' : 'L'} ${x} ${y}`).join(' ');
                const draw = interpolate(frame, [26, 60], [0, 1], clamp);
                return (
                  <g>
                    <path d={d} fill="none" stroke="#FFFFFF" strokeWidth="5" strokeLinecap="round" strokeLinejoin="round" strokeDasharray="700" strokeDashoffset={700 * (1 - draw)} />
                    {pts.map(([x, y], i) => (
                      <circle key={i} cx={x} cy={y} r={interpolate(frame, [40 + i * 5, 48 + i * 5], [0, 11], clamp)} fill="#071426" stroke="#FFFFFF" strokeWidth="4" />
                    ))}
                  </g>
                );
              })()}
              {/* small donut decoration */}
              <g transform="translate(830, 540)">
                <circle r="86" fill="none" stroke="#FFFFFF" strokeWidth="20" opacity="0.1" />
                <circle r="86" fill="none" stroke={B} strokeWidth="20" strokeLinecap="round" strokeDasharray="540" strokeDashoffset={540 * (1 - 0.72 * interpolate(frame, [8, 34], [0, 1], clamp))} transform="rotate(-90)" />
              </g>
              <text x="830" y="552" textAnchor="middle" fill="#FFFFFF" fontFamily="'DejaVu Sans', sans-serif" fontSize="40" fontWeight="800">
                {Math.round(72 * interpolate(frame, [8, 34], [0, 1], clamp))}%
              </text>
            </g>
          )}

          {v === 'dona' && (
            <g>
              <g transform="translate(540, 840)">
                <circle r="250" fill="none" stroke="#FFFFFF" strokeWidth="64" opacity="0.08" />
                <circle
                  r="250"
                  fill="none"
                  stroke={A}
                  strokeWidth="64"
                  strokeLinecap="round"
                  strokeDasharray={2 * Math.PI * 250}
                  strokeDashoffset={2 * Math.PI * 250 * (1 - 0.78 * interpolate(frame, [4, 38], [0, 1], {...clamp, easing: ease}))}
                  transform="rotate(-90)"
                />
                <circle
                  r="170"
                  fill="none"
                  stroke={B}
                  strokeWidth="18"
                  strokeLinecap="round"
                  strokeDasharray={2 * Math.PI * 170}
                  strokeDashoffset={2 * Math.PI * 170 * (1 - 0.62 * interpolate(frame, [16, 46], [0, 1], {...clamp, easing: ease}))}
                  transform="rotate(-90)"
                />
                <circle r="110" fill="#0B1B30" stroke="#FFFFFF" strokeOpacity="0.15" strokeWidth="3" />
                {[0, 1, 2].map((i) => (
                  <circle key={i} cx={-80 + i * 80} cy={0} r="12" fill={i === 1 ? B : A} opacity={interpolate(frame, [24 + i * 6, 32 + i * 6], [0, 1], clamp)} />
                ))}
              </g>
              {/* side mini bars */}
              {[0.4, 0.65, 0.85, 0.55].map((h, i) => {
                const grow = interpolate(frame, [10 + i * 6, 34 + i * 6], [0, 1], clamp);
                return (
                  <g key={i}>
                    <rect x={180 + i * 44} y={1330 - 170 * h} width="26" height={170 * h * grow} rx="6" fill={i % 2 ? B : A} />
                    <rect x={680 + i * 44} y={1330 - 170 * (1 - h) } width="26" height={170 * (1 - h) * grow} rx="6" fill={i % 2 ? A : B} />
                  </g>
                );
              })}
              <line x1="150" y1="1330" x2="930" y2="1330" stroke="#A8C1DC" strokeWidth="3" opacity="0.5" />
            </g>
          )}

          {v === 'red' && (
            <g>
              {(() => {
                const nodes: [number, number, number][] = [
                  [540, 850, 46],
                  [280, 620, 30],
                  [800, 600, 34],
                  [220, 1020, 28],
                  [860, 980, 32],
                  [410, 480, 24],
                  [700, 1090, 26],
                  [540, 1220, 22],
                  [620, 700, 20],
                ];
                const edges: [number, number][] = [
                  [0, 1], [0, 2], [0, 3], [0, 4], [0, 8], [8, 5], [8, 2], [8, 6], [0, 7], [1, 5], [4, 6], [3, 7],
                ];
                const pulse = 0.5 + 0.5 * Math.sin(frame / 10);
                return (
                  <g>
                    {edges.map(([a, b], i) => {
                      const t = interpolate(frame, [i * 3, i * 3 + 18], [0, 1], clamp);
                      const [x1, y1] = nodes[a];
                      const [x2, y2] = nodes[b];
                      return (
                        <line key={i} x1={x1} y1={y1} x2={x1 + (x2 - x1) * t} y2={y1 + (y2 - y1) * t} stroke={i % 3 === 0 ? B : A} strokeWidth="4" opacity="0.65" strokeLinecap="round" />
                      );
                    })}
                    {nodes.map(([x, y, r], i) => {
                      const o = interpolate(frame, [i * 4, i * 4 + 12], [0, 1], clamp);
                      return (
                        <g key={i} transform={`translate(${x}, ${y})`} opacity={o}>
                          <circle r={r + 10 + pulse * 14} fill="none" stroke={i === 0 ? B : A} strokeWidth="3" opacity={0.35 * (1 - pulse * 0.5)} />
                          <circle r={r} fill={i === 0 ? B : i % 2 === 0 ? A : '#0D2038'} stroke={i === 0 ? '#FFFFFF' : A} strokeWidth="4" />
                          <circle r={r * 0.32} fill="#FFFFFF" opacity="0.9" />
                        </g>
                      );
                    })}
                  </g>
                );
              })()}
              {Array.from({length: 6}).map((_, i) => (
                <rect key={i} x={110 + i * 150} y={430 + (i % 2) * 880} width="46" height="46" rx="8" fill="none" stroke={A} strokeWidth="3" opacity="0.35" transform={`rotate(${frame * 0.6 + i * 20} ${133 + i * 150} ${453 + (i % 2) * 880})`} />
              ))}
            </g>
          )}
        </svg>
      </div>
    </AbsoluteFill>
  );
};
