import React from 'react';
import {interpolate, useCurrentFrame} from 'remotion';
import type {Palette, SceneOverlay} from '../types';

const clamp = {extrapolateLeft: 'clamp' as const, extrapolateRight: 'clamp' as const};

/**
 * SceneOverlays — automatic, data-driven overlays.
 * Only literal data extracted from the scene's own script is ever shown
 * (dato / banner / ribbon / recorte). No invented stamps, counters or labels.
 */
export const SceneOverlay: React.FC<{
  preset: string;
  overlay?: SceneOverlay;
  palette: Palette;
  is3dType?: boolean;
}> = ({preset, overlay, palette, is3dType}) => {
  const frame = useCurrentFrame();
  const enter = interpolate(frame, [0, 12], [0, 1], clamp);
  const y = (1 - enter) * -18;
  if (!overlay) return null;

  const {dato, dato_etiqueta, banner, ribbon} = overlay;
  if (!dato && !banner && !ribbon) return null;

  const safe: React.CSSProperties = {position: 'absolute', left: 120, right: 120, pointerEvents: 'none'};

  if (preset === 'docu_3d') {
    if (!dato) return null;
    return (
      <div style={{...safe, top: 300, display: 'flex', justifyContent: 'center', opacity: enter, transform: `translateY(${y}px)`}}>
        <div
          style={{
            background: 'rgba(8,8,12,0.92)',
            border: `3px solid ${palette.accent}`,
            borderRadius: 22,
            padding: '22px 40px',
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            maxWidth: 760,
            boxShadow: '0 18px 40px rgba(0,0,0,0.45)',
          }}
        >
          <div style={{fontSize: 84, fontWeight: 900, color: palette.accent, lineHeight: 1, letterSpacing: '-0.02em'}}>{dato}</div>
          {dato_etiqueta ? (
            <div style={{marginTop: 8, fontSize: 28, fontWeight: 600, color: palette.muted, textAlign: 'center', maxWidth: 660}}>
              {dato_etiqueta}
            </div>
          ) : null}
        </div>
      </div>
    );
  }

  if (preset === 'roblox_3d') {
    return (
      <>
        {banner ? (
          <div style={{...safe, top: 262, display: 'flex', justifyContent: 'center', opacity: enter, transform: `translateY(${y}px)`}}>
            <div
              style={{
                background: palette.chip_bg,
                border: `4px solid ${palette.accent2}`,
                borderRadius: 18,
                padding: '14px 30px',
                color: '#FFFFFF',
                fontSize: 42,
                fontWeight: 900,
                letterSpacing: 1,
                textTransform: 'uppercase',
                textAlign: 'center',
                maxWidth: 840,
                boxShadow: '0 8px 0 rgba(11,18,32,0.85)',
              }}
            >
              {banner}
            </div>
          </div>
        ) : null}
        {dato ? (
          <div style={{...safe, top: banner ? 374 : 262, display: 'flex', justifyContent: 'center', opacity: enter}}>
            <div
              style={{
                background: '#FDE047',
                border: '4px solid #0B1220',
                borderRadius: 14,
                padding: '8px 24px',
                color: '#0B1220',
                fontSize: 38,
                fontWeight: 900,
              }}
            >
              {dato}
            </div>
          </div>
        ) : null}
      </>
    );
  }

  if (preset === 'caricatura_2d') {
    const txt = ribbon || banner;
    return (
      <>
        {txt ? (
          <div style={{...safe, top: 268, display: 'flex', justifyContent: 'center', opacity: enter, transform: `translateY(${y}px)`}}>
            <div
              style={{
                background: palette.accent,
                border: '5px solid #111827',
                borderRadius: 16,
                padding: '12px 34px',
                color: '#FFFFFF',
                fontSize: 40,
                fontWeight: 900,
                letterSpacing: 1,
                textTransform: 'uppercase',
                textAlign: 'center',
                maxWidth: 800,
                boxShadow: '0 7px 0 #111827',
              }}
            >
              {txt}
            </div>
          </div>
        ) : null}
        {dato ? (
          <div style={{...safe, top: txt ? 372 : 268, display: 'flex', justifyContent: 'center', opacity: enter}}>
            <div
              style={{
                background: '#FDE047',
                border: '5px solid #111827',
                borderRadius: 14,
                padding: '8px 24px',
                color: '#111827',
                fontSize: 36,
                fontWeight: 900,
              }}
            >
              {dato}
            </div>
          </div>
        ) : null}
      </>
    );
  }

  if (preset === 'infografia_vector') {
    if (!dato) return null;
    return (
      <div style={{...safe, top: 300, display: 'flex', justifyContent: 'center', opacity: enter, transform: `translateY(${y}px)`}}>
        <div
          style={{
            background: 'rgba(11,27,48,0.94)',
            border: `2px solid ${palette.accent}`,
            borderLeft: `10px solid ${palette.accent2}`,
            borderRadius: 18,
            padding: '18px 34px',
            display: 'flex',
            alignItems: 'center',
            gap: 24,
            maxWidth: 780,
            boxShadow: '0 16px 36px rgba(0,0,0,0.4)',
          }}
        >
          <div style={{fontSize: 72, fontWeight: 900, color: palette.accent2, lineHeight: 1}}>{dato}</div>
          {dato_etiqueta ? (
            <div style={{fontSize: 28, fontWeight: 600, color: palette.text, maxWidth: 460, lineHeight: 1.2}}>{dato_etiqueta}</div>
          ) : null}
        </div>
      </div>
    );
  }

  if (preset === 'faceless') {
    if (!dato || is3dType) return null;
    return (
      <div style={{...safe, top: 300, display: 'flex', justifyContent: 'center', opacity: enter, transform: `translateY(${y}px)`}}>
        <div
          style={{
            background: 'rgba(11,18,32,0.93)',
            border: `2px solid ${palette.accent}`,
            borderRadius: 20,
            padding: '20px 36px',
            display: 'flex',
            alignItems: 'center',
            gap: 26,
            maxWidth: 780,
            boxShadow: '0 16px 36px rgba(0,0,0,0.45)',
          }}
        >
          <div style={{fontSize: 76, fontWeight: 900, color: palette.highlight, lineHeight: 1}}>{dato}</div>
          {dato_etiqueta ? (
            <div style={{fontSize: 28, fontWeight: 600, color: '#DCE7F7', maxWidth: 460, lineHeight: 1.2}}>{dato_etiqueta}</div>
          ) : null}
        </div>
      </div>
    );
  }

  // fruti_novela and ui_editorial intentionally have ZERO overlays.
  return null;
};
