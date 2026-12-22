import React from 'react';
import {AbsoluteFill, interpolate, useCurrentFrame} from 'remotion';
import type {Palette, SceneOverlay} from '../types';

const clamp = {extrapolateLeft: 'clamp' as const, extrapolateRight: 'clamp' as const};

type Props = {variant: string; dur: number; overlay?: SceneOverlay; palette: Palette; uid: string; idx: number};

/** docu_3d — dark low-poly documentary look (2D/SVG fallback, no WebGL). */
export const DocuScene: React.FC<Props> = ({variant, dur, uid}) => {
  const frame = useCurrentFrame();
  const p = Math.min(1, frame / Math.max(1, dur));
  const scale = 1.03 + 0.07 * p;
  const tx = interpolate(p, [0, 1], [8, -14]);
  const ty = interpolate(p, [0, 1], [0, -16]);
  const v = variant === 'templo' || variant === 'noche' ? variant : 'piramides';
  const dust = Array.from({length: 16}).map((_, i) => {
    const x = (i * 197 + frame * (0.25 + (i % 3) * 0.1)) % 1080;
    const y = 700 + ((i * 131) % 900) - ((frame * (0.3 + (i % 4) * 0.1)) % 320);
    return {x, y, r: i % 4 === 0 ? 3 : 1.8, o: 0.25 + 0.2 * Math.sin(frame / 14 + i)};
  });

  return (
    <AbsoluteFill style={{backgroundColor: '#07070c', overflow: 'hidden'}}>
      <div style={{position: 'absolute', inset: 0, transform: `scale(${scale}) translate(${tx}px, ${ty}px)`}}>
        {v === 'piramides' && (
          <svg viewBox="0 0 1080 1920" preserveAspectRatio="xMidYMid slice" style={{position: 'absolute', inset: 0}}>
            <defs>
              <linearGradient id={`${uid}-sky`} x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#06070f" />
                <stop offset="38%" stopColor="#1d1730" />
                <stop offset="66%" stopColor="#6e4029" />
                <stop offset="84%" stopColor="#c9863f" />
                <stop offset="100%" stopColor="#3a2418" />
              </linearGradient>
              <radialGradient id={`${uid}-glow`}>
                <stop offset="0%" stopColor="#ffe2a0" stopOpacity="0.95" />
                <stop offset="35%" stopColor="#ffb45e" stopOpacity="0.5" />
                <stop offset="100%" stopColor="#ff7a3c" stopOpacity="0" />
              </radialGradient>
              <linearGradient id={`${uid}-d1`} x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#b9763f" />
                <stop offset="100%" stopColor="#5a2f20" />
              </linearGradient>
              <linearGradient id={`${uid}-d2`} x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#7a4429" />
                <stop offset="100%" stopColor="#2c1714" />
              </linearGradient>
              <linearGradient id={`${uid}-d3`} x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#3a2019" />
                <stop offset="100%" stopColor="#120b0c" />
              </linearGradient>
            </defs>
            <rect width="1080" height="1920" fill={`url(#${uid}-sky)`} />
            {Array.from({length: 34}).map((_, i) => (
              <circle key={i} cx={(i * 137) % 1080} cy={(i * 83) % 560 + 10} r={i % 5 === 0 ? 2.6 : 1.3} fill="#fff" opacity={0.3 + 0.3 * Math.sin(frame / 18 + i)} />
            ))}
            <circle cx="690" cy="560" r="380" fill={`url(#${uid}-glow)`} />
            <circle cx="690" cy="560" r="78" fill="#ffe1a0" />
            {/* pyramids */}
            <polygon points="430,620 170,1120 540,1120" fill="#e0a458" />
            <polygon points="430,620 540,1120 790,1120" fill="#7c4a26" />
            <polygon points="430,620 170,1120 300,1120" fill="#f2bd6d" opacity="0.35" />
            <polygon points="150,760 20,1100 330,1100" fill="#b97b41" />
            <polygon points="150,760 330,1100 420,1100" fill="#5c3520" />
            <polygon points="860,820 740,1110 1060,1110" fill="#c98b4c" />
            <polygon points="860,820 1060,1110 1130,1110" fill="#6b3d23" />
            {/* dunes */}
            <path d="M -60 1160 L 220 1080 L 470 1150 L 760 1060 L 1140 1160 L 1140 1920 L -60 1920 Z" fill={`url(#${uid}-d1)`} />
            <path d="M -60 1340 L 260 1240 L 560 1340 L 880 1230 L 1140 1330 L 1140 1920 L -60 1920 Z" fill={`url(#${uid}-d2)`} />
            <path d="M -60 1580 L 320 1470 L 700 1600 L 1140 1490 L 1140 1920 L -60 1920 Z" fill={`url(#${uid}-d3)`} />
            <path d="M 470 1150 L 760 1060 L 640 1200 Z" fill="#ffcf8c" opacity="0.18" />
          </svg>
        )}

        {v === 'templo' && (
          <svg viewBox="0 0 1080 1920" preserveAspectRatio="xMidYMid slice" style={{position: 'absolute', inset: 0}}>
            <defs>
              <linearGradient id={`${uid}-bg`} x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#06060b" />
                <stop offset="55%" stopColor="#1a120b" />
                <stop offset="100%" stopColor="#2e1d0e" />
              </linearGradient>
              <radialGradient id={`${uid}-door`}>
                <stop offset="0%" stopColor="#ffd98a" stopOpacity="0.95" />
                <stop offset="45%" stopColor="#e09a3e" stopOpacity="0.45" />
                <stop offset="100%" stopColor="#e09a3e" stopOpacity="0" />
              </radialGradient>
            </defs>
            <rect width="1080" height="1920" fill={`url(#${uid}-bg)`} />
            <rect x="0" y="0" width="1080" height="1920" fill="#000" opacity="0.25" />
            <ellipse cx="540" cy="960" rx="360" ry="460" fill={`url(#${uid}-door)`} />
            {/* floor */}
            <polygon points="540,1000 300,1920 780,1920" fill="#120c08" />
            <polygon points="540,1000 420,1920 660,1920" fill="#2a1a0e" opacity="0.7" />
            {/* light beam */}
            <polygon points="500,300 580,300 700,1300 380,1300" fill="#ffcf7a" opacity="0.10" />
            {/* columns (perspective) */}
            {[
              [20, 150, 230],
              [190, 110, 330],
              [330, 78, 430],
              [440, 52, 520],
            ].map(([x, w, top], i) => (
              <React.Fragment key={`l${i}`}>
                <rect x={x} y={top} width={w} height={1160 - top} fill="#17110b" />
                <rect x={x + w - 10} y={top} width={10} height={1160 - top} fill="#c8903f" opacity="0.55" />
                <rect x={x - 8} y={top - 20} width={w + 16} height={22} fill="#241a10" />
              </React.Fragment>
            ))}
            {[
              [910, 150, 230],
              [780, 110, 330],
              [672, 78, 430],
              [588, 52, 520],
            ].map(([x, w, top], i) => (
              <React.Fragment key={`r${i}`}>
                <rect x={x} y={top} width={w} height={1160 - top} fill="#17110b" />
                <rect x={x} y={top} width={10} height={1160 - top} fill="#c8903f" opacity="0.4" />
                <rect x={x - 8} y={top - 20} width={w + 16} height={22} fill="#241a10" />
              </React.Fragment>
            ))}
            <rect x="0" y="236" width="1080" height="44" fill="#241a10" />
            <rect x="470" y="1010" width="140" height="170" fill="#0a0705" stroke="#c8903f" strokeWidth="4" />
            <polygon points="540,700 470,1180 610,1180" fill="#e0a458" opacity="0.35" />
          </svg>
        )}

        {v === 'noche' && (
          <svg viewBox="0 0 1080 1920" preserveAspectRatio="xMidYMid slice" style={{position: 'absolute', inset: 0}}>
            <defs>
              <linearGradient id={`${uid}-sky2`} x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#04050c" />
                <stop offset="45%" stopColor="#0e142a" />
                <stop offset="78%" stopColor="#2a2444" />
                <stop offset="100%" stopColor="#14121f" />
              </linearGradient>
              <radialGradient id={`${uid}-moon`}>
                <stop offset="0%" stopColor="#fff3cf" stopOpacity="0.7" />
                <stop offset="100%" stopColor="#fff3cf" stopOpacity="0" />
              </radialGradient>
            </defs>
            <rect width="1080" height="1920" fill={`url(#${uid}-sky2)`} />
            {Array.from({length: 70}).map((_, i) => (
              <circle key={i} cx={(i * 149) % 1080} cy={(i * 97) % 1100} r={i % 7 === 0 ? 2.6 : 1.3} fill="#dfe8ff" opacity={0.3 + 0.4 * Math.sin(frame / 22 + i)} />
            ))}
            <circle cx="730" cy="560" r="320" fill={`url(#${uid}-moon)`} />
            <circle cx="730" cy="560" r="104" fill="#f1e2b6" />
            <circle cx="700" cy="530" r="22" fill="#d9c38c" opacity="0.7" />
            <circle cx="765" cy="590" r="30" fill="#d9c38c" opacity="0.55" />
            <circle cx="750" cy="515" r="12" fill="#d9c38c" opacity="0.6" />
            {/* mesa + monolith */}
            <polygon points="-40,1300 180,1210 420,1260 640,1190 900,1270 1120,1210 1120,1920 -40,1920" fill="#0c0d18" />
            <polyline points="-40,1300 180,1210 420,1260 640,1190 900,1270 1120,1210" fill="none" stroke="#e8b44a" strokeWidth="5" opacity="0.7" />
            <rect x="470" y="900" width="120" height="330" fill="#111222" stroke="#e8b44a" strokeWidth="3" />
            <polygon points="470,900 530,860 590,900" fill="#1a1b30" stroke="#e8b44a" strokeWidth="3" />
            <path d="M -40 1480 L 300 1380 L 620 1490 L 920 1390 L 1120 1460 L 1120 1920 L -40 1920 Z" fill="#07080f" />
          </svg>
        )}

        {/* dust motes + warm vignette */}
        <svg viewBox="0 0 1080 1920" style={{position: 'absolute', inset: 0}}>
          {dust.map((d, i) => (
            <circle key={i} cx={d.x} cy={d.y} r={d.r} fill="#ffd9a0" opacity={d.o} />
          ))}
        </svg>
        <AbsoluteFill style={{background: 'radial-gradient(circle at 50% 38%, rgba(0,0,0,0) 30%, rgba(0,0,0,0.35) 72%, rgba(0,0,0,0.72) 100%)'}} />
      </div>
    </AbsoluteFill>
  );
};
