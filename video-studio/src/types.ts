export type Palette = {
  bg: string;
  surface: string;
  accent: string;
  accent2: string;
  text: string;
  muted: string;
  highlight: string;
  chip_bg: string;
  chip_border: string;
};

export type SceneOverlay = {
  dato?: string;
  dato_etiqueta?: string;
  banner?: string;
  ribbon?: string;
  recorte?: string;
};

export type Scene = {
  id: number;
  durationSec: number;
  type: string;
  variant?: string;
  narration: string;
  texto_voz?: string;
  highlightWords: string[];
  technique?: string;
  why?: string;
  assetMode: 'auto_2d' | 'auto_3d' | 'image' | 'video' | string;
  assetSrc: string;
  assetDurationSec?: number;
  overlay?: SceneOverlay;
  sfx?: string | null;
};

export type StudioProps = {
  title: string;
  preset: string;
  palette: Palette;
  fps: number;
  width: number;
  height: number;
  totalDurationSec: number;
  durationInFrames: number;
  audioSrc: string;
  captionsSrc: string;
  sfxEnabled?: boolean;
  scenes: Scene[];
  safeZones: {top: number; sides: number; bottom: number};
};
