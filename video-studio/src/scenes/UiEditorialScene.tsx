import React from 'react';
import {AbsoluteFill, Easing, interpolate, useCurrentFrame} from 'remotion';
import type {Palette, SceneOverlay} from '../types';

type Props = {variant: string; dur: number; overlay?: SceneOverlay; palette: Palette; uid: string; idx: number};
const clamp = {extrapolateLeft: 'clamp' as const, extrapolateRight: 'clamp' as const};

/** ui_editorial — warm dark glassmorphic SaaS/editorial cards. Zero stamps, zero blue box. */
export const UiEditorialScene: React.FC<Props> = ({variant, dur, palette, uid, overlay}) => {
  const frame = useCurrentFrame();
  const p = Math.min(1, frame / Math.max(1, dur));
  const v = variant === 'metricas' || variant === 'movil' ? variant : 'tarjetas';
  const A = palette.accent;
  const B = palette.accent2;
  const floatA = Math.sin(frame / 26) * 10;
  const floatB = Math.sin(frame / 26 + 1.6) * 9;
  const labels = (() => {
    const raw = (overlay?.banner || overlay?.dato_etiqueta || '').split(/[·•|]/).map((x) => x.trim()).filter(Boolean);
    const fallback = ['Claridad', 'Ritmo', 'Mensaje'];
    return [0,1,2].map((i) => raw[i] || fallback[i]);
  })();
  const metricLabel = overlay?.dato || '90 %';
  const metricName = labels[0] || 'Claridad';

  const glass: React.CSSProperties = {
    position: 'absolute',
    background: 'rgba(255,246,234,0.07)',
    border: '1.5px solid rgba(255,246,234,0.20)',
    borderRadius: 34,
    boxShadow: '0 34px 70px rgba(0,0,0,0.42), inset 0 1px 0 rgba(255,255,255,0.10)',
    overflow: 'hidden',
  };

  const Line: React.FC<{w: number | string; h?: number; color?: string; opacity?: number; style?: React.CSSProperties}> = ({
    w,
    h = 16,
    color = '#FFF6EA',
    opacity = 0.35,
    style,
  }) => <div style={{width: w, height: h, borderRadius: 999, background: color, opacity, ...style}} />;

  const Toggle: React.FC<{on?: boolean; x?: number; y?: number}> = ({on = true, x = 0, y = 0}) => (
    <div style={{position: 'absolute', right: x, top: y, width: 96, height: 50, borderRadius: 999, background: on ? A : 'rgba(255,246,234,0.25)', padding: 5}}>
      <div style={{width: 40, height: 40, borderRadius: 999, background: '#FFF6EA', transform: `translateX(${on ? 46 : 0}px)`, boxShadow: '0 4px 10px rgba(0,0,0,0.35)'}} />
    </div>
  );

  const Spark: React.FC<{w: number; h: number; draw: number}> = ({w, h, draw}) => {
    const pts = '0,150 90,120 180,132 270,78 360,96 450,40 540,62 630,18';
    return (
      <svg width={w} height={h} viewBox="0 0 700 180" style={{width: '100%', height: h}}>
        <defs>
          <linearGradient id={`${uid}-area`} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={A} stopOpacity="0.42" />
            <stop offset="100%" stopColor={A} stopOpacity="0" />
          </linearGradient>
        </defs>
        {[40, 90, 140].map((y) => (
          <line key={y} x1="0" y1={y} x2="700" y2={y} stroke="#FFF6EA" strokeWidth="1.5" opacity="0.07" />
        ))}
        <polygon points={`${pts} 700,180 0,180`} fill={`url(#${uid}-area)`} opacity={draw} />
        <polyline points={pts} fill="none" stroke={A} strokeWidth="8" strokeLinecap="round" strokeLinejoin="round" strokeDasharray="900" strokeDashoffset={900 * (1 - draw)} />
        <polyline points="0,160 90,148 180,150 270,120 360,128 450,96 540,104 630,86 700,90" fill="none" stroke={B} strokeWidth="5" strokeLinecap="round" opacity={0.7 * draw} />
      </svg>
    );
  };

  return (
    <AbsoluteFill style={{overflow: 'hidden', backgroundColor: '#1B1512'}}>
      <AbsoluteFill
        style={{
          background: `radial-gradient(circle at 74% 22%, ${A}38 0%, transparent 52%), radial-gradient(circle at 18% 78%, ${B}2e 0%, transparent 50%), linear-gradient(160deg, #241C17 0%, #1B1512 55%, #2A211B 100%)`,
        }}
      />
      {/* soft editorial grid */}
      <AbsoluteFill style={{opacity: 0.08, backgroundImage: 'linear-gradient(rgba(255,246,234,0.5) 1px, transparent 1px), linear-gradient(90deg, rgba(255,246,234,0.5) 1px, transparent 1px)', backgroundSize: '90px 90px'}} />

      <div style={{position: 'absolute', inset: 0, transform: `scale(${1.03 + 0.03 * p})`}}>
        {v === 'tarjetas' && (
          <>
            <div style={{...glass, left: 120, top: 430, width: 840, height: 560, padding: 44, transform: `translateY(${floatA}px)`}}>
              <div style={{display: 'flex', alignItems: 'center', gap: 22}}>
                <div style={{width: 76, height: 76, borderRadius: 999, background: `linear-gradient(135deg, ${A}, ${B})`}} />
                <div style={{display: 'flex', flexDirection: 'column', gap: 12}}>
                  <Line w={250} h={20} opacity={0.75} />
                  <Line w={160} h={14} opacity={0.35} />
                </div>
                <Toggle x={0} y={10} />
              </div>
              <div style={{marginTop: 34}}>
                <Spark w={720} h={220} draw={interpolate(frame, [4, 34], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)})} />
              </div>
              <div style={{display: 'flex', gap: 16, marginTop: 26}}>
                {[{o:0.9,label:labels[0]||'Claridad'},{o:0.65,label:labels[1]||'Ritmo'},{o:0.45,label:labels[2]||'Mensaje'}].map((item, i) => (
                  <div key={i} style={{flex: 1, height: 62, borderRadius: 18, background: 'rgba(255,246,234,0.08)', border: '1px solid rgba(255,246,234,0.14)', display: 'flex', alignItems: 'center', padding: '0 18px', gap: 12}}>
                    <div style={{width: 22, height: 22, borderRadius: 8, background: i === 0 ? A : B, opacity: item.o}} />
                    <div style={{fontSize: 18, fontWeight: 700, color: '#FFF6EA', opacity: 0.82, fontFamily: "'DejaVu Sans', Arial, sans-serif", whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis'}}>{item.label}</div>
                  </div>
                ))}
              </div>
            </div>

            <div style={{...glass, left: 190, top: 1040, width: 760, height: 320, padding: 38, transform: `translateY(${floatB}px)`}}>
              {[
                {label: labels[0] || 'Claridad', pct: 84, tag: 'Paso 1'},
                {label: labels[1] || 'Ritmo', pct: 66, tag: 'Paso 2'},
                {label: labels[2] || 'Mensaje', pct: 48, tag: 'Paso 3'},
              ].map((row, i) => (
                <div key={i} style={{display: 'flex', alignItems: 'center', gap: 18, marginBottom: i === 2 ? 0 : 22}}>
                  <div style={{width: 44, height: 44, borderRadius: 14, background: i === 0 ? A : 'rgba(255,246,234,0.16)', display:'flex', alignItems:'center', justifyContent:'center', color:'#1B1512', fontWeight:800, fontSize:18, fontFamily:"'DejaVu Sans', Arial, sans-serif"}}>{i+1}</div>
                  <div style={{flex: 1, display: 'flex', flexDirection: 'column', gap: 10}}>
                    <div style={{fontSize: 18, fontWeight: 700, color: '#FFF6EA', opacity: 0.78, fontFamily:"'DejaVu Sans', Arial, sans-serif"}}>{row.label}</div>
                    <div style={{width: '100%', height: 8, borderRadius: 999, background: 'rgba(255,246,234,0.10)'}}>
                      <div style={{width: `${interpolate(frame, [8 + i * 5, 34 + i * 5], [0, row.pct], clamp)}%`, height: 8, borderRadius: 999, background: i === 0 ? A : B}} />
                    </div>
                  </div>
                  <div style={{minWidth: 88, height: 30, borderRadius: 999, background: 'rgba(255,246,234,0.10)', display:'flex', alignItems:'center', justifyContent:'center', fontSize:13, fontWeight:700, color:'#FFF6EA', opacity:0.72, fontFamily:"'DejaVu Sans', Arial, sans-serif"}}>{row.tag}</div>
                </div>
              ))}
            </div>
          </>
        )}

        {v === 'metricas' && (
          <>
            <div style={{...glass, left: 110, top: 420, width: 860, height: 670, padding: 46, transform: `translateY(${floatA}px)`}}>
              <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center'}}>
                <div style={{display: 'flex', flexDirection: 'column', gap: 12}}>
                  <Line w={300} h={22} opacity={0.75} />
                  <Line w={190} h={14} opacity={0.35} />
                </div>
                <div style={{width: 130, height: 54, borderRadius: 999, background: `${A}26`, border: `1.5px solid ${A}77`}} />
              </div>
              <div style={{marginTop: 30}}>
                <Spark w={760} h={260} draw={interpolate(frame, [4, 36], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)})} />
              </div>
              <div style={{display: 'flex', gap: 20, marginTop: 32}}>
                {[
                  {h:0.9, label: labels[0] || 'Claridad', val: metricLabel},
                  {h:0.66, label: labels[1] || 'Ritmo', val: '3 pasos'},
                  {h:0.48, label: labels[2] || 'Retención', val: '+ foco'},
                ].map((item, i) => (
                  <div key={i} style={{flex: 1, height: 170, borderRadius: 24, background: 'rgba(255,246,234,0.06)', border: '1px solid rgba(255,246,234,0.12)', padding: 20}}>
                    <div style={{fontSize:14, fontWeight:700, color:'#FFF6EA', opacity:0.55, fontFamily:"'DejaVu Sans', Arial, sans-serif"}}>{item.label}</div>
                    <div style={{marginTop: 14, fontSize: 30, fontWeight: 800, color: i === 1 ? A : '#FFF6EA', fontFamily:"'DejaVu Sans', Arial, sans-serif"}}>{item.val}</div>
                    <div style={{marginTop: 18, width: '100%', height: 10, borderRadius: 999, background: 'rgba(255,246,234,0.10)'}}>
                      <div style={{width: `${item.h * 100 * interpolate(frame, [12 + i * 6, 40 + i * 6], [0, 1], clamp)}%`, height: 10, borderRadius: 999, background: i === 1 ? A : B}} />
                    </div>
                  </div>
                ))}
              </div>
            </div>
            <div style={{...glass, left: 110, top: 1140, width: 400, height: 280, padding: 34, transform: `translateY(${floatB}px)`}}>
              <Line w={150} h={14} opacity={0.4} />
              <div style={{display: 'flex', alignItems: 'center', gap: 24, marginTop: 26}}>
                <svg width="150" height="150" viewBox="0 0 150 150">
                  <circle cx="75" cy="75" r="56" fill="none" stroke="rgba(255,246,234,0.12)" strokeWidth="16" />
                  <circle
                    cx="75"
                    cy="75"
                    r="56"
                    fill="none"
                    stroke={A}
                    strokeWidth="16"
                    strokeLinecap="round"
                    strokeDasharray={2 * Math.PI * 56}
                    strokeDashoffset={2 * Math.PI * 56 * (1 - 0.74 * interpolate(frame, [6, 36], [0, 1], clamp))}
                    transform="rotate(-90 75 75)"
                  />
                </svg>
                <div style={{display: 'flex', flexDirection: 'column', gap: 10}}>
                  <div style={{fontSize:28, fontWeight:800, color:'#FFF6EA', fontFamily:"'DejaVu Sans', Arial, sans-serif"}}>{metricLabel}</div>
                  <div style={{fontSize:14, fontWeight:700, color:'#FFF6EA', opacity:0.55, fontFamily:"'DejaVu Sans', Arial, sans-serif"}}>{metricName}</div>
                  <div style={{fontSize:13, fontWeight:700, color:A, opacity:0.9, fontFamily:"'DejaVu Sans', Arial, sans-serif"}}>+ enfoque</div>
                </div>
              </div>
            </div>
            <div style={{...glass, left: 550, top: 1140, width: 420, height: 280, padding: 34, transform: `translateY(${-floatB}px)`}}>
              <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center'}}>
                <Line w={170} h={16} opacity={0.55} />
                <Toggle on x={0} y={-12} />
              </div>
              {[
                labels[0] || 'Claridad',
                labels[1] || 'Ritmo',
                labels[2] || 'Mensaje',
              ].map((txt, i) => (
                <div key={i} style={{display: 'flex', alignItems: 'center', gap: 14, marginTop: 26}}>
                  <div style={{width: 34, height: 34, borderRadius: 12, background: i === 0 ? A : 'rgba(255,246,234,0.15)', display:'flex', alignItems:'center', justifyContent:'center', color:'#1B1512', fontWeight:800, fontSize:14}}>{i+1}</div>
                  <div style={{fontSize:16, fontWeight:700, color:'#FFF6EA', opacity:0.72, fontFamily:"'DejaVu Sans', Arial, sans-serif"}}>{txt}</div>
                </div>
              ))}
            </div>
          </>
        )}

        {v === 'movil' && (
          <>
            <div style={{...glass, left: 290, top: 380, width: 500, height: 980, borderRadius: 78, padding: 32, transform: `translateY(${floatA}px)`, background: 'rgba(18,13,11,0.74)', border: '4px solid rgba(255,246,234,0.22)'}}>
              <div style={{width: 150, height: 22, borderRadius: 999, background: 'rgba(255,246,234,0.22)', margin: '6px auto 26px'}} />
              <div style={{display: 'flex', alignItems: 'center', gap: 16}}>
                <div style={{width: 58, height: 58, borderRadius: 999, background: `linear-gradient(135deg, ${A}, ${B})`}} />
                <div style={{display: 'flex', flexDirection: 'column', gap: 9}}>
                  <Line w={160} h={15} opacity={0.7} />
                  <Line w={100} h={11} opacity={0.35} />
                </div>
              </div>
              <div style={{marginTop: 26, height: 250, borderRadius: 30, background: `linear-gradient(140deg, ${A}cc, ${B}99)`, padding: 26, position: 'relative', overflow: 'hidden'}}>
                <Line w={160} h={16} color="#1B1512" opacity={0.55} />
                <Line w={220} h={30} color="#1B1512" opacity={0.75} style={{marginTop: 14}} />
                <svg width="100%" height="100" viewBox="0 0 420 100" style={{position: 'absolute', left: 26, bottom: 18, width: 'calc(100% - 52px)'}}>
                  <polyline points="0,80 60,62 120,68 180,42 240,50 300,24 360,32 420,8" fill="none" stroke="#1B1512" strokeWidth="7" strokeLinecap="round" strokeLinejoin="round" strokeDasharray="600" strokeDashoffset={600 * (1 - interpolate(frame, [6, 34], [0, 1], clamp))} opacity="0.75" />
                </svg>
              </div>
              {[0, 1, 2].map((i) => (
                <div key={i} style={{display: 'flex', alignItems: 'center', gap: 16, marginTop: 24, padding: '0 4px'}}>
                  <div style={{width: 50, height: 50, borderRadius: 16, background: 'rgba(255,246,234,0.10)'}} />
                  <div style={{flex: 1, display: 'flex', flexDirection: 'column', gap: 9}}>
                    <Line w={`${70 - i * 10}%`} h={13} opacity={0.55} />
                    <Line w={`${46 - i * 6}%`} h={10} opacity={0.3} />
                  </div>
                  {i === 0 ? (
                    <div style={{width: 70, height: 26, borderRadius: 999, background: A, opacity: 0.85}} />
                  ) : (
                    <div style={{width: 26, height: 26, borderRadius: 999, border: '3px solid rgba(255,246,234,0.35)'}} />
                  )}
                </div>
              ))}
              <div style={{position: 'absolute', left: 32, right: 32, bottom: 30, height: 78, borderRadius: 28, background: 'rgba(255,246,234,0.08)', display: 'flex', alignItems: 'center', justifyContent: 'space-around'}}>
                {[0, 1, 2, 3].map((i) => (
                  <div key={i} style={{width: 26, height: 26, borderRadius: 10, background: i === 0 ? A : 'rgba(255,246,234,0.28)'}} />
                ))}
              </div>
            </div>
            {/* floating glass chips */}
            <div style={{...glass, left: 70, top: 560 + floatB, width: 220, height: 150, padding: 22, borderRadius: 28}}>
              <Line w={80} h={12} opacity={0.4} />
              <Line w={130} h={26} opacity={0.8} color={A} style={{marginTop: 14}} />
              <div style={{width: '100%', height: 8, borderRadius: 999, background: 'rgba(255,246,234,0.12)', marginTop: 18}}>
                <div style={{width: `${70 * interpolate(frame, [8, 32], [0, 1], clamp)}%`, height: 8, borderRadius: 999, background: A}} />
              </div>
            </div>
            <div style={{...glass, left: 790, top: 860 - floatB, width: 220, height: 180, padding: 22, borderRadius: 28}}>
              <div style={{width: 54, height: 54, borderRadius: 999, background: `${B}44`, border: `2px solid ${B}`}} />
              <Line w={120} h={14} opacity={0.6} style={{marginTop: 18}} />
              <Line w={90} h={11} opacity={0.32} style={{marginTop: 10}} />
            </div>
            <div style={{...glass, left: 100, top: 1150 + floatA, width: 190, height: 110, padding: 20, borderRadius: 26}}>
              <Line w={70} h={11} opacity={0.35} />
              <Line w={120} h={20} opacity={0.75} style={{marginTop: 14}} />
            </div>
          </>
        )}
      </div>
    </AbsoluteFill>
  );
};
