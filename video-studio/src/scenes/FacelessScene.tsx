import React from 'react';
import {AbsoluteFill, Easing, interpolate, useCurrentFrame} from 'remotion';
import type {Palette, SceneOverlay} from '../types';

type Props = {variant: string; dur: number; overlay?: SceneOverlay; palette: Palette; uid: string; idx: number};
const clamp = {extrapolateLeft: 'clamp' as const, extrapolateRight: 'clamp' as const};

/** faceless — smart Faceless Explainer mixing illustrated / B-roll / code / Real-UI / 3D type. */
export const FacelessScene: React.FC<Props> = ({variant, dur, overlay, palette, uid}) => {
  const frame = useCurrentFrame();
  const p = Math.min(1, frame / Math.max(1, dur));
  const v = ['broll', 'codigo', 'real_ui', '3d_type', 'ilustracion'].includes(variant) ? variant : 'ilustracion';
  const A = palette.accent;
  const B = palette.accent2;
  const zoom = 1.02 + 0.05 * p;

  if (v === 'real_ui') {
    const headline = overlay?.recorte || overlay?.banner || overlay?.dato || '';
    const fs = headline.length > 50 ? 32 : headline.length > 36 ? 38 : headline.length > 24 ? 46 : 54;
    const rot = -2.4 + Math.sin(frame / 40) * 0.5;
    return (
      <AbsoluteFill style={{backgroundColor: '#0B1220', overflow: 'hidden'}}>
        <AbsoluteFill style={{background: 'radial-gradient(circle at 50% 30%, #1E3A5F 0%, #0B1220 62%)'}} />
        <AbsoluteFill style={{opacity: 0.16, backgroundImage: 'linear-gradient(rgba(255,255,255,0.35) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.35) 1px, transparent 1px)', backgroundSize: '70px 70px'}} />
        <div style={{position: 'absolute', inset: 0, transform: `scale(${zoom})`}}>
          <div
            style={{
              position: 'absolute',
              left: 96,
              right: 96,
              top: 400,
              background: '#F7F3EA',
              borderRadius: 18,
              padding: '38px 40px 34px',
              transform: `rotate(${rot}deg)`,
              boxShadow: '0 36px 80px rgba(0,0,0,0.55)',
              border: '1px solid rgba(17,24,39,0.12)',
            }}
          >
            <div style={{display: 'flex', alignItems: 'center', gap: 14, marginBottom: 22}}>
              <div style={{width: 18, height: 18, borderRadius: 999, background: '#DC2626'}} />
              <div style={{width: 150, height: 12, borderRadius: 999, background: 'rgba(17,24,39,0.22)'}} />
              <div style={{flex: 1, height: 2, background: 'rgba(17,24,39,0.12)'}} />
              <div style={{width: 74, height: 12, borderRadius: 999, background: `rgba(245,158,11,0.65)`}} />
            </div>
            {headline ? (
              <div
                style={{
                  fontFamily: "'DejaVu Serif', Georgia, serif",
                  fontWeight: 700,
                  fontSize: fs,
                  lineHeight: 1.16,
                  color: '#111827',
                  letterSpacing: '-0.01em',
                }}
              >
                <span style={{backgroundImage: 'linear-gradient(transparent 64%, rgba(245,158,11,0.55) 64%)'}}>{headline}</span>
              </div>
            ) : null}
            <div style={{display: 'flex', flexDirection: 'column', gap: 12, marginTop: 26}}>
              <div style={{width: '94%', height: 12, borderRadius: 999, background: 'rgba(17,24,39,0.16)'}} />
              <div style={{width: '82%', height: 12, borderRadius: 999, background: 'rgba(17,24,39,0.12)'}} />
              <div style={{width: '64%', height: 12, borderRadius: 999, background: 'rgba(17,24,39,0.10)'}} />
            </div>
            <div style={{display: 'flex', alignItems: 'flex-end', gap: 20, marginTop: 30, height: 190, borderTop: '2px solid rgba(17,24,39,0.10)', paddingTop: 22}}>
              <svg width="440" height="160" viewBox="0 0 440 160" style={{flex: '0 0 auto'}}>
                {[0.42, 0.6, 0.5, 0.78, 0.92].map((h, i) => {
                  const grow = interpolate(frame, [8 + i * 5, 30 + i * 5], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
                  return <rect key={i} x={i * 86 + 10} y={160 - 150 * h * grow} width="58" height={150 * h * grow} rx="8" fill={i % 2 === 0 ? '#0EA5E9' : '#F59E0B'} />;
                })}
              </svg>
              <div style={{flex: 1, display: 'flex', flexDirection: 'column', gap: 12, paddingBottom: 8}}>
                <div style={{height: 14, width: '80%', borderRadius: 999, background: '#111827', opacity: 0.75}} />
                <div style={{height: 10, width: '62%', borderRadius: 999, background: 'rgba(17,24,39,0.25)'}} />
                <div style={{height: 10, width: '48%', borderRadius: 999, background: 'rgba(17,24,39,0.18)'}} />
              </div>
            </div>
          </div>
          {/* magnifier ring */}
          <div style={{position: 'absolute', right: 70, top: 350, width: 150, height: 150, borderRadius: 999, border: `10px solid ${B}`, opacity: 0.85, transform: `scale(${interpolate(frame, [6, 26], [0.6, 1], clamp)})`}} />
          <div style={{position: 'absolute', right: 88, top: 490, width: 22, height: 86, borderRadius: 12, background: B, transform: 'rotate(-42deg)'}} />
        </div>
      </AbsoluteFill>
    );
  }

  if (v === '3d_type') {
    const text = overlay?.dato || overlay?.banner || '';
    const label = overlay?.dato_etiqueta || '';
    const fs = text.length > 6 ? 150 : text.length > 4 ? 190 : text.length > 3 ? 240 : 290;
    const pop = interpolate(frame, [0, 18], [0.62, 1], {...clamp, easing: Easing.out(Easing.back(1.25))});
    const layers: string[] = [];
    for (let i = 1; i <= 14; i++) layers.push(`${i}px ${i}px 0 ${i < 8 ? palette.accent2 : '#78350F'}`);
    layers.push('0 34px 70px rgba(0,0,0,0.6)');
    return (
      <AbsoluteFill style={{backgroundColor: '#0B1220', overflow: 'hidden'}}>
        <AbsoluteFill style={{background: `radial-gradient(circle at 50% 42%, ${B}33 0%, #0B1220 62%)`}} />
        <AbsoluteFill style={{opacity: 0.12, backgroundImage: 'linear-gradient(rgba(255,255,255,0.4) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.4) 1px, transparent 1px)', backgroundSize: '80px 80px'}} />
        <div style={{position: 'absolute', inset: 0, transform: `scale(${zoom})`}}>
          {text ? (
            <div style={{position: 'absolute', left: 70, right: 70, top: 420, height: 760, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', transform: `scale(${pop})`, opacity: interpolate(frame, [0, 8], [0, 1], clamp)}}>
              <div style={{fontFamily: "'DejaVu Sans', Arial, sans-serif", fontWeight: 900, fontSize: fs, lineHeight: 0.95, color: '#FFF6EA', letterSpacing: '-0.03em', textShadow: layers.join(', '), whiteSpace: 'nowrap'}}>
                {text}
              </div>
              {label ? (
                <div style={{marginTop: 56, fontFamily: "'DejaVu Sans', Arial, sans-serif", fontSize: 36, fontWeight: 700, letterSpacing: 5, color: '#CBD5E1', textTransform: 'uppercase', textAlign: 'center', maxWidth: 820, lineHeight: 1.25}}>
                  {label}
                </div>
              ) : null}
            </div>
          ) : (
            <div style={{position: 'absolute', left: 190, right: 190, top: 560, height: 560, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
              {[0, 1, 2].map((i) => (
                <div key={i} style={{position: 'absolute', width: 420 - i * 110, height: 420 - i * 110, borderRadius: 60, border: `8px solid ${i === 1 ? A : B}`, transform: `rotate(${frame * (i % 2 === 0 ? 0.4 : -0.5)}deg)`, opacity: 0.75}} />
              ))}
            </div>
          )}
        </div>
      </AbsoluteFill>
    );
  }

  if (v === 'codigo') {
    const rows = [
      [150, 0.9, A], [90, 0.45, '#93C5FD'], [220, 0.7, '#FFFFFF'], [130, 0.5, B], [260, 0.8, '#93C5FD'],
      [110, 0.5, '#34D399'], [190, 0.65, '#FFFFFF'], [80, 0.45, A], [230, 0.7, B],
    ];
    return (
      <AbsoluteFill style={{backgroundColor: '#0B1220', overflow: 'hidden'}}>
        <AbsoluteFill style={{background: 'radial-gradient(circle at 74% 24%, #1E3A5F 0%, #0B1220 62%)'}} />
        <div style={{position: 'absolute', inset: 0, transform: `scale(${zoom})`}}>
          <svg viewBox="0 0 1080 1920" preserveAspectRatio="xMidYMid slice" style={{position: 'absolute', inset: 0}}>
            <defs>
              <pattern id={`${uid}-dots`} width="46" height="46" patternUnits="userSpaceOnUse">
                <circle cx="8" cy="8" r="3.2" fill="#94A3B8" opacity="0.22" />
              </pattern>
            </defs>
            <rect width="1080" height="1920" fill={`url(#${uid}-dots)`} />
            <g transform={`translate(${Math.sin(frame / 30) * 10}, 0)`}>
              <rect x="0" y="0" width="880" height="820" rx="30" fill="#0F172A" stroke="#24324A" strokeWidth="5" transform="translate(100, 320)" />
              <path d="M 100 350 Q 100 320 130 320 L 950 320 Q 980 320 980 350 L 980 392 L 100 392 Z" fill="#131E33" />
              {['#F87171', '#FBBF24', '#34D399'].map((c, i) => (
                <circle key={c} cx={148 + i * 40} cy={356} r="10" fill={c} />
              ))}
              <rect x="700" y="345" width="230" height="22" rx="11" fill="#24324A" />
              {rows.map(([w, o, c], i) => {
                const t = interpolate(frame, [4 + i * 3, 12 + i * 3], [0, 1], clamp);
                const indent = i % 4 === 0 ? 0 : i % 3 === 0 ? 36 : 70;
                return (
                  <g key={i} opacity={t} transform={`translate(${(1 - t) * -16}, 0)`}>
                    <rect x={152 + indent} y={440 + i * 72} width="46" height="20" rx="8" fill="#475569" opacity="0.6" />
                    <rect x={216 + indent} y={440 + i * 72} width={Number(w)} height="20" rx="10" fill={String(c)} opacity={Number(o)} />
                    {i % 2 === 0 ? <rect x={228 + indent + Number(w)} y={440 + i * 72} width="64" height="20" rx="10" fill="#64748B" opacity="0.55" /> : null}
                  </g>
                );
              })}
              <rect x="152" y={440 + rows.length * 72 + 6} width="26" height="36" fill={A} opacity={0.6 + 0.4 * Math.sin(frame / 4)} />
            </g>
            {/* mini chart card */}
            <g transform="translate(190, 1230)">
              <rect x="0" y="0" width="700" height="250" rx="28" fill="#0F172A" stroke="#24324A" strokeWidth="4" />
              {[0.4, 0.62, 0.5, 0.8, 0.66, 0.94].map((h, i) => {
                const grow = interpolate(frame, [10 + i * 4, 32 + i * 4], [0, 1], clamp);
                return <rect key={i} x={70 + i * 100} y={210 - 150 * h * grow} width="54" height={150 * h * grow} rx="10" fill={i % 2 === 0 ? B : A} />;
              })}
            </g>
          </svg>
        </div>
      </AbsoluteFill>
    );
  }

  if (v === 'broll') {
    const tx = interpolate(p, [0, 1], [16, -22]);
    return (
      <AbsoluteFill style={{overflow: 'hidden', backgroundColor: '#0B2A3A'}}>
        <div style={{position: 'absolute', inset: 0, transform: `scale(${zoom}) translateX(${tx}px)`}}>
          <svg viewBox="0 0 1080 1920" preserveAspectRatio="xMidYMid slice" style={{position: 'absolute', inset: 0}}>
            <defs>
              <linearGradient id={`${uid}-sky`} x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#082032" />
                <stop offset="40%" stopColor="#1E5F6E" />
                <stop offset="68%" stopColor="#D98A5A" />
                <stop offset="100%" stopColor="#F2B36B" />
              </linearGradient>
              <radialGradient id={`${uid}-sun`}>
                <stop offset="0%" stopColor="#FFF1C9" stopOpacity="0.95" />
                <stop offset="40%" stopColor="#FFC978" stopOpacity="0.5" />
                <stop offset="100%" stopColor="#FFC978" stopOpacity="0" />
              </radialGradient>
              <linearGradient id={`${uid}-m1`} x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#16505E" />
                <stop offset="100%" stopColor="#0B2A3A" />
              </linearGradient>
              <linearGradient id={`${uid}-m2`} x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#0E3A48" />
                <stop offset="100%" stopColor="#061822" />
              </linearGradient>
            </defs>
            <rect width="1080" height="1920" fill={`url(#${uid}-sky)`} />
            <circle cx="700" cy="720" r="380" fill={`url(#${uid}-sun)`} />
            <circle cx="700" cy="720" r="92" fill="#FFE9BD" />
            {Array.from({length: 5}).map((_, i) => {
              const x = ((i * 270 + frame * (0.4 + i * 0.12)) % 1400) - 200;
              return (
                <g key={i} transform={`translate(${x}, ${420 + i * 70})`} opacity="0.35">
                  <rect x="0" y="0" width="240" height="26" rx="13" fill="#FFE1C2" />
                  <rect x="60" y="-20" width="120" height="30" rx="15" fill="#FFE1C2" />
                </g>
              );
            })}
            {/* birds */}
            {[0, 1, 2].map((i) => {
              const bx = 260 + i * 80 + Math.sin(frame / 12 + i) * 20;
              const by = 600 + i * 34 + Math.cos(frame / 14 + i) * 14;
              return <path key={i} d={`M ${bx} ${by} q 14 -14 28 0 q 14 -14 28 0`} fill="none" stroke="#082032" strokeWidth="5" strokeLinecap="round" />;
            })}
            <path d="M -80 1180 L 160 940 L 360 1080 L 600 860 L 860 1060 L 1160 900 L 1160 1920 L -80 1920 Z" fill={`url(#${uid}-m1)`} />
            <path d="M 160 940 L 360 1080 L 250 1060 Z" fill="#2B7A8A" opacity="0.45" />
            <path d="M 600 860 L 860 1060 L 700 1020 Z" fill="#2B7A8A" opacity="0.4" />
            <path d="M -80 1400 L 240 1240 L 520 1380 L 860 1200 L 1160 1360 L 1160 1920 L -80 1920 Z" fill={`url(#${uid}-m2)`} />
            {/* river / light path */}
            <polygon points="560,1180 660,1180 900,1920 300,1920" fill="#F2B36B" opacity="0.18" />
            {Array.from({length: 20}).map((_, i) => (
              <circle key={i} cx={(i * 181 + frame) % 1080} cy={900 + ((i * 89) % 700)} r={i % 5 === 0 ? 3 : 1.7} fill="#FFE9BD" opacity={0.2 + 0.18 * Math.sin(frame / 15 + i)} />
            ))}
          </svg>
          <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(0,0,0,0.05) 0%, rgba(0,0,0,0.0) 40%, rgba(0,0,0,0.5) 100%)'}} />
        </div>
      </AbsoluteFill>
    );
  }

  // ilustracion (ocean / planet atmosphere, illustrated explainer)
  const wave = (baseY: number, amp: number, speed: number, phase: number) => {
    const pts: string[] = [];
    for (let x = -60; x <= 1140; x += 60) {
      const y = baseY + Math.sin((x + frame * speed) / 140 + phase) * amp + Math.sin((x - frame * speed * 0.6) / 70 + phase) * amp * 0.35;
      pts.push(`${x},${y.toFixed(1)}`);
    }
    return `M -60 1960 L ${pts.join(' L ')} L 1140 1960 Z`;
  };
  return (
    <AbsoluteFill style={{overflow: 'hidden', backgroundColor: '#061424'}}>
      <div style={{position: 'absolute', inset: 0, transform: `scale(${zoom})`}}>
        <svg viewBox="0 0 1080 1920" preserveAspectRatio="xMidYMid slice" style={{position: 'absolute', inset: 0}}>
          <defs>
            <linearGradient id={`${uid}-sky`} x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#040D1A" />
              <stop offset="45%" stopColor="#0A2A45" />
              <stop offset="72%" stopColor="#0E4C6B" />
              <stop offset="100%" stopColor="#082033" />
            </linearGradient>
            <radialGradient id={`${uid}-glow`} cx="50%" cy="50%" r="50%">
              <stop offset="0%" stopColor="#FFE7A8" stopOpacity="0.9" />
              <stop offset="38%" stopColor="#FB923C" stopOpacity="0.42" />
              <stop offset="100%" stopColor="#FB923C" stopOpacity="0" />
            </radialGradient>
            <linearGradient id={`${uid}-w1`} x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#38BDF8" />
              <stop offset="100%" stopColor="#0C4A6E" />
            </linearGradient>
            <linearGradient id={`${uid}-w2`} x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#0EA5E9" />
              <stop offset="100%" stopColor="#082F49" />
            </linearGradient>
            <linearGradient id={`${uid}-w3`} x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#0B4F6C" />
              <stop offset="100%" stopColor="#041824" />
            </linearGradient>
          </defs>
          <rect width="1080" height="1920" fill={`url(#${uid}-sky)`} />
          {Array.from({length: 46}).map((_, i) => (
            <circle key={i} cx={(i * 151) % 1080} cy={(i * 89) % 900} r={i % 6 === 0 ? 2.6 : 1.4} fill="#E0F2FE" opacity={0.3 + 0.4 * Math.sin(frame / 20 + i)} />
          ))}
          {/* sun / horizon glow */}
          <circle cx="720" cy="880" r="420" fill={`url(#${uid}-glow)`} />
          <circle cx="720" cy="880" r="88" fill="#FFE9BD" opacity="0.95" />
          {/* light rays */}
          {[0, 1, 2, 3].map((i) => (
            <polygon key={i} points={`700,880 ${120 + i * 190},1500 ${230 + i * 190},1500`} fill="#FFE7A8" opacity={0.045} />
          ))}
          {/* ocean waves */}
          <path d={wave(1080, 22, 2.2, 0)} fill={`url(#${uid}-w1)`} opacity="0.92" />
          <path d={wave(1200, 26, 1.7, 1.4)} fill={`url(#${uid}-w2)`} />
          <path d={wave(1330, 30, 1.3, 2.6)} fill={`url(#${uid}-w3)`} />
          <path d={wave(1500, 26, 1.0, 3.4)} fill="#031320" />
          {[0, 1, 2, 3, 4].map((i) => (
            <path key={i} d={`M ${80 + i * 190} ${1150 + i * 26} q 30 -18 60 0`} fill="none" stroke="#E0F2FE" strokeWidth="5" strokeLinecap="round" opacity={0.4} />
          ))}
          {/* small air particles */}
          {Array.from({length: 12}).map((_, i) => (
            <circle key={i} cx={(i * 197 + frame * 0.6) % 1080} cy={700 + ((i * 113) % 620) - ((frame * 0.4) % 120)} r={i % 4 === 0 ? 4 : 2.2} fill="#BAE6FD" opacity={0.25 + 0.2 * Math.sin(frame / 12 + i)} />
          ))}
        </svg>
        <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(0,0,0,0.1) 0%, rgba(0,0,0,0.0) 35%, rgba(0,0,0,0.45) 100%)'}} />
      </div>
    </AbsoluteFill>
  );
};
