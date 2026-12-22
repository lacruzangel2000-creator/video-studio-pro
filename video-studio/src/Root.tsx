import {Composition, CalculateMetadataFunction} from 'remotion';
import {StudioComposition} from './compositions/StudioComposition';
import {TestComposition} from './compositions/TestComposition';
import type {StudioProps} from './types';

const defaultProps: StudioProps = {
  title: 'Proyecto Demo',
  preset: 'docu_3d',
  palette: {
    bg: '#08080c',
    surface: '#101017',
    accent: '#E8B44A',
    accent2: '#B8862F',
    text: '#FFFFFF',
    muted: '#B9B2A2',
    highlight: '#FFD24A',
    chip_bg: '#0B0B10',
    chip_border: '#E8B44A',
  },
  fps: 30,
  width: 1080,
  height: 1920,
  totalDurationSec: 10,
  durationInFrames: 300,
  audioSrc: '',
  captionsSrc: '',
  sfxEnabled: false,
  safeZones: {top: 240, sides: 120, bottom: 320},
  scenes: [
    {
      id: 1,
      durationSec: 10,
      type: 'piramides',
      narration: 'Escena de demostración del estudio vertical.',
      highlightWords: [],
      technique: '3d_one_take_trailer',
      assetMode: 'auto_2d',
      assetSrc: '',
      overlay: {},
    },
  ],
};

const calcStudioMetadata: CalculateMetadataFunction<StudioProps> = async ({props}) => {
  const fps = props.fps || 30;
  const computed = Math.max(1, Math.ceil((props.totalDurationSec || 10) * fps));
  const durationInFrames = props.durationInFrames && props.durationInFrames > 0 ? props.durationInFrames : computed;
  return {
    durationInFrames,
    fps,
    width: props.width || 1080,
    height: props.height || 1920,
    props,
  };
};

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="StudioComposition"
        component={StudioComposition}
        durationInFrames={defaultProps.durationInFrames}
        fps={30}
        width={1080}
        height={1920}
        defaultProps={defaultProps}
        calculateMetadata={calcStudioMetadata}
      />
      <Composition id="TestComposition" component={TestComposition} durationInFrames={300} fps={30} width={1080} height={1920} />
    </>
  );
};
