import React from 'react';
import {AbsoluteFill, interpolate, useCurrentFrame, Easing} from 'remotion';
import {evolvePath} from '@remotion/paths';

const clamp = {extrapolateLeft: 'clamp' as const, extrapolateRight: 'clamp' as const};

/* ------------------------------------------------------------------ *
 * FlatDesertScene — low-poly desert at golden hour, animated in 2D/SVG
 * ------------------------------------------------------------------ */
export const FlatDesertScene: React.FC = () => {
  const frame = useCurrentFrame();
  const t = frame / 30; // seconds-ish
  const sunY = interpolate(frame, [0, 900], [520, 360], clamp);
  const duneShift = interpolate(frame, [0, 900], [0, -60], clamp);
  const duneShift2 = interpolate(frame, [0, 900], [0, -110], clamp);

  return (
    <AbsoluteFill style={{backgroundColor: '#1a1630', overflow: 'hidden'}}>
      {/* sky */}
      <svg viewBox="0 0 1080 1920" preserveAspectRatio="xMidYMid slice" style={{position: 'absolute', inset: 0}}>
        <defs>
          <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#121032" />
            <stop offset="45%" stopColor="#3b2b5e" />
            <stop offset="72%" stopColor="#a85c6e" />
            <stop offset="100%" stopColor="#e8945a" />
          </linearGradient>
          <radialGradient id="sunGlow">
            <stop offset="0%" stopColor="#ffe6a8" stopOpacity="0.95" />
            <stop offset="35%" stopColor="#ffb45e" stopOpacity="0.55" />
            <stop offset="100%" stopColor="#ff7a3c" stopOpacity="0" />
          </radialGradient>
          <linearGradient id="dune1" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#d98a55" />
            <stop offset="100%" stopColor="#9c4f38" />
          </linearGradient>
          <linearGradient id="dune2" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#b86a45" />
            <stop offset="100%" stopColor="#6d352c" />
          </linearGradient>
          <linearGradient id="dune3" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#6e3a34" />
            <stop offset="100%" stopColor="#331c22" />
          </linearGradient>
        </defs>

        <rect width="1080" height="1920" fill="url(#sky)" />

        {/* stars */}
        {Array.from({length: 46}).map((_, i) => {
          const x = ((i * 137) % 1080) + 10;
          const y = ((i * 83) % 620) + 20;
          const tw = 0.35 + 0.35 * Math.sin(t * 2 + i);
          return <circle key={i} cx={x} cy={y} r={i % 5 === 0 ? 2.4 : 1.2} fill="#fff" opacity={tw} />;
        })}

        {/* sun + glow */}
        <circle cx="540" cy={sunY} r="320" fill="url(#sunGlow)" />
        <circle cx="540" cy={sunY} r="86" fill="#ffe1a0" opacity="0.96" />

        {/* far dune */}
        <path d={`M -120 ${1180 + duneShift} L 180 ${1040 + duneShift} L 420 ${1130 + duneShift} L 700 ${980 + duneShift} L 980 ${1100 + duneShift} L 1220 ${1020 + duneShift} L 1220 1920 L -120 1920 Z`} fill="url(#dune1)" />
        {/* facets on far dune */}
        <path d={`M 180 ${1040 + duneShift} L 420 ${1130 + duneShift} L 300 ${1210 + duneShift} Z`} fill="#f0a86a" opacity="0.35" />
        <path d={`M 700 ${980 + duneShift} L 980 ${1100 + duneShift} L 780 ${1140 + duneShift} Z`} fill="#ffcf8c" opacity="0.25" />

        {/* mid dune */}
        <path d={`M -120 ${1380 + duneShift2} L 240 ${1220 + duneShift2} L 520 ${1340 + duneShift2} L 860 ${1200 + duneShift2} L 1220 ${1320 + duneShift2} L 1220 1920 L -120 1920 Z`} fill="url(#dune2)" />
        <path d={`M 240 ${1220 + duneShift2} L 520 ${1340 + duneShift2} L 360 ${1420 + duneShift2} Z`} fill="#d98a58" opacity="0.25" />

        {/* near dune */}
        <path d={`M -120 1620 L 320 1500 L 700 1640 L 1080 1520 L 1220 1580 L 1220 1920 L -120 1920 Z`} fill="url(#dune3)" />
        <path d={`M 320 1500 L 700 1640 L 480 1700 Z`} fill="#8a4c3e" opacity="0.35" />

        {/* floating sand motes */}
        {Array.from({length: 18}).map((_, i) => {
          const bx = (i * 197) % 1080;
          const by = 700 + ((i * 131) % 1000) - ((frame * (0.25 + (i % 3) * 0.12)) % 400);
          return <circle key={`m${i}`} cx={bx} cy={by} r={i % 4 === 0 ? 2.5 : 1.4} fill="#ffd9a0" opacity={0.25 + 0.2 * Math.sin(t + i)} />;
        })}
      </svg>
    </AbsoluteFill>
  );
};

/* ------------------------------------------------------------------ *
 * FlatGlobeScene — rotating wireframe globe with connection arcs (2D)
 * ------------------------------------------------------------------ */
export const FlatGlobeScene: React.FC = () => {
  const frame = useCurrentFrame();
  const rot = (frame * 0.4) % 360;
  const pulse = 0.5 + 0.5 * Math.sin(frame / 18);

  return (
    <AbsoluteFill style={{backgroundColor: '#050b1a', overflow: 'hidden'}}>
      <svg viewBox="0 0 1080 1920" preserveAspectRatio="xMidYMid slice" style={{position: 'absolute', inset: 0}}>
        <defs>
          <radialGradient id="space" cx="50%" cy="42%" r="70%">
            <stop offset="0%" stopColor="#10234d" />
            <stop offset="100%" stopColor="#040814" />
          </radialGradient>
          <radialGradient id="globeFill" cx="38%" cy="34%" r="70%">
            <stop offset="0%" stopColor="#2f6fd0" />
            <stop offset="60%" stopColor="#123a80" />
            <stop offset="100%" stopColor="#081d48" />
          </radialGradient>
          <clipPath id="globeClip">
            <circle cx="540" cy="820" r="340" />
          </clipPath>
          <filter id="glow"><feGaussianBlur stdDeviation="6" result="b" /><feMerge><feMergeNode in="b" /><feMergeNode in="SourceGraphic" /></feMerge></filter>
        </defs>

        <rect width="1080" height="1920" fill="url(#space)" />
        {Array.from({length: 70}).map((_, i) => {
          const x = (i * 149) % 1080;
          const y = (i * 97) % 1920;
          return <circle key={i} cx={x} cy={y} r={i % 7 === 0 ? 2 : 1} fill="#cfe0ff" opacity={0.25 + 0.35 * Math.sin(frame / 20 + i)} />;
        })}

        {/* globe body */}
        <circle cx="540" cy="820" r="340" fill="url(#globeFill)" stroke="#4f9bff" strokeWidth="3" filter="url(#glow)" />

        <g clipPath="url(#globeClip)">
          {/* latitude arcs */}
          {[-240, -160, -80, 0, 80, 160, 240].map((dy, i) => (
            <ellipse key={`lat${i}`} cx="540" cy={820 + dy} rx="340" ry={70 + Math.abs(dy) * 0.06} fill="none" stroke="#7fc4ff" strokeWidth="1.6" opacity="0.45" />
          ))}
          {/* longitude arcs, rotating */}
          {Array.from({length: 9}).map((_, i) => {
            const rx = 40 + ((i * 47 + rot) % 300);
            return <ellipse key={`lon${i}`} cx="540" cy="820" rx={rx} ry="340" fill="none" stroke="#7fc4ff" strokeWidth="1.6" opacity="0.40" />;
          })}
          {/* fake continents blobs */}
          <path d="M 340 700 Q 400 640 470 690 Q 500 760 450 820 Q 380 850 340 780 Z" fill="#3f8f6a" opacity="0.55" />
          <path d="M 600 660 Q 700 620 760 700 Q 780 780 700 820 Q 620 800 600 720 Z" fill="#3f8f6a" opacity="0.5" />
          <path d="M 520 940 Q 620 900 680 980 Q 640 1060 540 1040 Z" fill="#3f8f6a" opacity="0.45" />
        </g>

        {/* connection arcs between nodes */}
        {[
          [400, 720, 700, 780],
          [470, 900, 660, 700],
          [360, 860, 640, 960],
        ].map(([x1, y1, x2, y2], i) => {
          const path = `M ${x1} ${y1} Q ${(x1 + x2) / 2} ${Math.min(y1, y2) - 120 - i * 20} ${x2} ${y2}`;
          const evolved = evolvePath(Math.min(1, Math.max(0, (frame - i * 12) / 40)), path);
          return (
            <g key={`arc${i}`}>
              <path d={evolved.path} fill="none" stroke="#7ef0ff" strokeWidth="3" opacity="0.9" filter="url(#glow)" />
              <circle cx={x1} cy={y1} r="7" fill="#fff" filter="url(#glow)" />
              <circle cx={x2} cy={y2} r="7" fill="#fff" filter="url(#glow)" />
            </g>
          );
        })}

        {/* pulsing scan ring */}
        <circle cx="540" cy="820" r={340 + pulse * 40} fill="none" stroke="#3b82f6" strokeWidth="2" opacity={0.25 * (1 - pulse)} />
      </svg>
    </AbsoluteFill>
  );
};

/* ------------------------------------------------------------------ *
 * FlatBlueprintScene — animated technical blueprint with evolving paths
 * ------------------------------------------------------------------ */
export const FlatBlueprintScene: React.FC = () => {
  const frame = useCurrentFrame();
  const draw = Math.min(1, Math.max(0, frame / 120));

  const mainPath = 'M 200 700 L 400 700 L 400 520 L 680 520 L 680 760 L 880 760';
  const evolved = evolvePath(draw, mainPath);
  const dash = interpolate(frame, [0, 300], [0, -240], clamp);

  return (
    <AbsoluteFill style={{backgroundColor: '#08142a', overflow: 'hidden'}}>
      <svg viewBox="0 0 1080 1920" preserveAspectRatio="xMidYMid slice" style={{position: 'absolute', inset: 0}}>
        <defs>
          <linearGradient id="bp" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#0d2247" />
            <stop offset="100%" stopColor="#061026" />
          </linearGradient>
          <pattern id="grid" width="60" height="60" patternUnits="userSpaceOnUse">
            <path d="M 60 0 L 0 0 0 60" fill="none" stroke="#2a5a94" strokeWidth="1" opacity="0.35" />
          </pattern>
          <pattern id="gridBig" width="300" height="300" patternUnits="userSpaceOnUse">
            <path d="M 300 0 L 0 0 0 300" fill="none" stroke="#3a72b8" strokeWidth="2" opacity="0.3" />
          </pattern>
          <filter id="glow2"><feGaussianBlur stdDeviation="4" result="b" /><feMerge><feMergeNode in="b" /><feMergeNode in="SourceGraphic" /></feMerge></filter>
        </defs>

        <rect width="1080" height="1920" fill="url(#bp)" />
        <rect width="1080" height="1920" fill="url(#grid)" />
        <rect width="1080" height="1920" fill="url(#gridBig)" />

        {/* border frame */}
        <rect x="120" y="300" width="840" height="1320" fill="none" stroke="#4f9bff" strokeWidth="3" opacity="0.6" />
        <path d="M 120 360 L 120 300 L 180 300 M 900 300 L 960 300 L 960 360 M 120 1560 L 120 1620 L 180 1620 M 900 1620 L 960 1620 L 960 1560" fill="none" stroke="#7fc4ff" strokeWidth="4" opacity="0.8" />

        {/* title block */}
        <text x="160" y="360" fill="#7fc4ff" fontSize="34" fontFamily="monospace" letterSpacing="3">SCHEMA / 001</text>
        <line x1="160" y1="378" x2="560" y2="378" stroke="#4f9bff" strokeWidth="2" opacity="0.6" />

        {/* evolving main path */}
        <path d={evolved.path} fill="none" stroke="#5ee0ff" strokeWidth="6" strokeLinecap="round" strokeLinejoin="round" filter="url(#glow2)" />
        <path d={mainPath} fill="none" stroke="#2a6fa8" strokeWidth="2" strokeDasharray="10 14" strokeDashoffset={dash} opacity="0.7" />

        {/* nodes at path corners */}
        {[[200,700],[400,700],[400,520],[680,520],[680,760],[880,760]].map(([x,y],i)=>(
          <g key={i}>
            <circle cx={x} cy={y} r="10" fill="#061026" stroke="#5ee0ff" strokeWidth="3" />
            <circle cx={x} cy={y} r="3" fill="#fff" />
          </g>
        ))}

        {/* dimension lines */}
        <g stroke="#4f9bff" strokeWidth="1.5" opacity="0.7">
          <line x1="200" y1="880" x2="880" y2="880" />
          <path d="M 200 870 L 200 890 M 880 870 L 880 890" />
        </g>
        <text x="500" y="920" fill="#7fc4ff" fontSize="28" fontFamily="monospace" textAnchor="middle">680 px</text>

        {/* rotating crosshair */}
        <g transform={`translate(540,1420) rotate(${frame * 0.6})`}>
          <circle r="90" fill="none" stroke="#5ee0ff" strokeWidth="2" opacity="0.6" />
          <circle r="60" fill="none" stroke="#5ee0ff" strokeWidth="1" opacity="0.4" strokeDasharray="6 8" />
          <line x1="-120" y1="0" x2="120" y2="0" stroke="#5ee0ff" strokeWidth="2" opacity="0.5" />
          <line x1="0" y1="-120" x2="0" y2="120" stroke="#5ee0ff" strokeWidth="2" opacity="0.5" />
        </g>
      </svg>
    </AbsoluteFill>
  );
};

export const FlatSceneForType: React.FC<{type: string}> = ({type}) => {
  if (type === 'GlobeScene') return <FlatGlobeScene />;
  if (type === 'BlueprintScene') return <FlatBlueprintScene />;
  return <FlatDesertScene />;
};
