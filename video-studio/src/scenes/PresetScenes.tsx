import React from 'react';
import type {Palette, SceneOverlay} from '../types';
import {DocuScene} from './DocuScene';
import {RobloxScene} from './RobloxScene';
import {FrutiScene} from './FrutiScene';
import {CaricaturaScene} from './CaricaturaScene';
import {InfografiaScene} from './InfografiaScene';
import {UiEditorialScene} from './UiEditorialScene';
import {FacelessScene} from './FacelessScene';

export type PresetSceneProps = {
  preset: string;
  variant: string;
  dur: number;
  overlay?: SceneOverlay;
  palette: Palette;
  uid: string;
  idx: number;
};

/**
 * PresetScene — 7 visual presets, rendered with the clean 2D/SVG fallback
 * (no WebGL on this ARM64/no-GPU environment). The whole scene family is
 * deterministic and palette-driven from director_catalog.json.
 */
export const PresetScene: React.FC<PresetSceneProps> = (props) => {
  switch (props.preset) {
    case 'roblox_3d':
      return <RobloxScene {...props} />;
    case 'fruti_novela':
      return <FrutiScene {...props} />;
    case 'caricatura_2d':
      return <CaricaturaScene {...props} />;
    case 'infografia_vector':
      return <InfografiaScene {...props} />;
    case 'ui_editorial':
      return <UiEditorialScene {...props} />;
    case 'faceless':
      return <FacelessScene {...props} />;
    case 'docu_3d':
    default:
      return <DocuScene {...props} />;
  }
};
