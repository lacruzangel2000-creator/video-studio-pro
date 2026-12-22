import React from 'react';
import {
  AbsoluteFill,
  Audio,
  Easing,
  Img,
  OffthreadVideo,
  Sequence,
  interpolate,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import {Captions} from '../components/Captions';
import {SceneOverlay} from '../components/SceneOverlays';
import {PresetScene} from '../scenes/PresetScenes';
import type {Palette, Scene, StudioProps} from '../types';

const DEFAULT_PALETTE: Palette = {
  bg: '#08080c',
  surface: '#101017',
  accent: '#E8B44A',
  accent2: '#B8862F',
  text: '#FFFFFF',
  muted: '#B9B2A2',
  highlight: '#FFD24A',
  chip_bg: '#0B0B10',
  chip_border: '#E8B44A',
};

const resolveSrc = (src?: string) => {
  if (!src) return '';
  if (src.startsWith('http://') || src.startsWith('https://') || src.startsWith('data:')) return src;
  return staticFile(src.replace(/^\//, ''));
};

const KenBurnsImage: React.FC<{src: string; durationInFrames: number; idx: number}> = ({src, durationInFrames, idx}) => {
  const frame = useCurrentFrame();
  const t = interpolate(frame, [0, durationInFrames], [0, 1], {extrapolateRight: 'clamp', easing: Easing.inOut(Easing.sin)});
  const scale = 1.03 + 0.07 * t;
  const dir = idx % 2 === 0 ? 1 : -1;
  const tx = (t - 0.5) * 36 * dir;
  const ty = (t - 0.5) * 26;
  return (
    <AbsoluteFill style={{overflow: 'hidden', backgroundColor: '#000'}}>
      <Img
        src={resolveSrc(src)}
        style={{
          width: '100%',
          height: '100%',
          objectFit: 'cover',
          transform: `scale(${scale}) translate(${tx}px, ${ty}px)`,
        }}
      />
      <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(0,0,0,0.18) 0%, rgba(0,0,0,0.04) 35%, rgba(0,0,0,0.42) 100%)'}} />
    </AbsoluteFill>
  );
};

const SceneBackground: React.FC<{
  scene: Scene;
  durFrames: number;
  preset: string;
  palette: Palette;
  uid: string;
  idx: number;
}> = ({scene, durFrames, preset, palette, uid, idx}) => {
  const mode = scene.assetMode || 'auto_2d';
  if (mode === 'video' && scene.assetSrc) {
    const sceneDur = Math.max(0.5, scene.durationSec || 3);
    const clipDur = Number((scene as any).assetDurationSec || 0);
    const rate = clipDur > 0 && clipDur < sceneDur ? Math.max(0.45, clipDur / sceneDur) : 1;
    return (
      <AbsoluteFill style={{backgroundColor: '#000'}}>
        <OffthreadVideo src={resolveSrc(scene.assetSrc)} muted playbackRate={rate} style={{width: '100%', height: '100%', objectFit: 'cover'}} />
        <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(0,0,0,0.16) 0%, rgba(0,0,0,0.04) 35%, rgba(0,0,0,0.42) 100%)'}} />
      </AbsoluteFill>
    );
  }
  if (mode === 'image' && scene.assetSrc) {
    return <KenBurnsImage src={scene.assetSrc} durationInFrames={durFrames} idx={idx} />;
  }
  return (
    <PresetScene
      preset={preset}
      variant={scene.type || scene.variant || ''}
      dur={durFrames}
      overlay={scene.overlay}
      palette={palette}
      uid={uid}
      idx={idx}
    />
  );
};

const SceneSfx: React.FC<{scene: Scene; isFirst: boolean; enabled: boolean}> = ({scene, isFirst, enabled}) => {
  if (!enabled) return null;
  return (
    <>
      {!isFirst ? (
        <Sequence from={0} durationInFrames={24}>
          <Audio src={staticFile('sfx/whoosh.wav')} volume={0.16} />
        </Sequence>
      ) : null}
      {scene.overlay?.dato ? (
        <Sequence from={5} durationInFrames={30}>
          <Audio src={staticFile('sfx/ding.wav')} volume={0.16} />
        </Sequence>
      ) : null}
      {scene.technique === 'flat_cartoon_explainer' || scene.technique === '3d_type' ? (
        <Sequence from={Math.max(0, Math.round((scene.durationSec || 3) * 12))} durationInFrames={16}>
          <Audio src={staticFile('sfx/pop.wav')} volume={0.14} />
        </Sequence>
      ) : null}
    </>
  );
};

export const StudioComposition: React.FC<StudioProps> = (props) => {
  const {fps} = useVideoConfig();
  const {width, height} = useVideoConfig();
  const frame = useCurrentFrame();
  const palette = props.palette || DEFAULT_PALETTE;
  const preset = props.preset || 'docu_3d';
  const totalFrames =
    props.durationInFrames && props.durationInFrames > 0
      ? props.durationInFrames
      : Math.max(1, Math.ceil((props.totalDurationSec || 10) * fps));

  const scenes: Scene[] =
    props.scenes && props.scenes.length
      ? props.scenes
      : [
          {
            id: 1,
            durationSec: totalFrames / fps,
            type: 'piramides',
            narration: 'Escena de prueba',
            highlightWords: [],
            assetMode: 'auto_2d',
            assetSrc: '',
            overlay: {},
          },
        ];

  const sumDur = scenes.reduce((acc, s) => acc + Math.max(0.3, Number(s.durationSec) || 3), 0);
  let cum = 0;
  const blocks = scenes.map((scene, i) => {
    const d = Math.max(0.3, Number(scene.durationSec) || 3);
    const from = Math.round((cum / sumDur) * totalFrames);
    cum += d;
    const to = i === scenes.length - 1 ? totalFrames : Math.round((cum / sumDur) * totalFrames);
    return {scene, from, dur: Math.max(1, to - from), idx: i};
  });

  const active = blocks.find((b) => frame >= b.from && frame < b.from + b.dur) || blocks[blocks.length - 1];
  const safeSides = props.safeZones?.sides ?? 120;
  const isLight = preset === 'caricatura_2d';
  const hasOverlayGradient = ['docu_3d', 'roblox_3d', 'fruti_novela', 'infografia_vector', 'faceless'].includes(preset);

  const renderOverlay = active.scene.overlay || {};
  const is3dType = active.scene.technique === '3d_type' || active.scene.type === '3d_type';

  return (
    <AbsoluteFill style={{backgroundColor: palette.bg, color: palette.text, fontFamily: "'DejaVu Sans', Arial, sans-serif", width, height, overflow: 'hidden'}}>
      {blocks.map(({scene, from, dur, idx}) => {
        const uid = `s${scene.id || idx}-${idx}`;
        return (
          <Sequence key={`${scene.id}-${idx}-${from}`} from={from} durationInFrames={dur}>
            <SceneBackground scene={scene} durFrames={dur} preset={preset} palette={palette} uid={uid} idx={idx} />
            <SceneSfx scene={scene} isFirst={idx === 0} enabled={Boolean(props.sfxEnabled)} />
          </Sequence>
        );
      })}

      {/* readability gradients (kept inside safe presentation) */}
      {hasOverlayGradient ? (
        <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(0,0,0,0.10) 0%, rgba(0,0,0,0.0) 30%, rgba(0,0,0,0.0) 58%, rgba(0,0,0,0.52) 100%)'}} />
      ) : null}
      {preset === 'ui_editorial' ? (
        <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(20,14,11,0.72) 0%, rgba(20,14,11,0.0) 34%)'}} />
      ) : null}
      {isLight ? null : (
        <AbsoluteFill style={{background: 'radial-gradient(circle at 50% 42%, rgba(0,0,0,0) 55%, rgba(0,0,0,0.22) 100%)'}} />
      )}

      {/* automatic overlay derived ONLY from literal scene data */}
      <SceneOverlay preset={preset} overlay={renderOverlay} palette={palette} is3dType={is3dType} />

      {/* strictly time-filtered word-by-word captions */}
      <Captions
        captionsSrc={props.captionsSrc}
        preset={preset}
        highlightWords={active.scene.highlightWords || []}
        palette={palette}
      />

      {/* narration voice (padded with <=0.5s tail; MP4 duration matches it) */}
      {props.audioSrc ? <Audio src={resolveSrc(props.audioSrc)} /> : null}

      {/* keep safeSides referenced for lint clarity */}
      <span style={{display: 'none'}}>{safeSides}</span>
    </AbsoluteFill>
  );
};
