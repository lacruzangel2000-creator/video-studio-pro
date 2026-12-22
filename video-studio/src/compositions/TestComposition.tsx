import React from "react";
import {AbsoluteFill, Sequence, staticFile} from "remotion";
import {FlatDesertScene} from "../scenes/FlatScenes";
import {SelectionBoxCaptions, CaptionWord} from "../components/SelectionBoxCaptions";
import {StatusPill} from "../components/StatusPill";
import {RubberStamp} from "../components/RubberStamp";
import {AnimatedCounter} from "../components/AnimatedCounter";

type Props = {
  title?: string;
  subtitle?: string;
};

// Sample captions (ms) - compatible with @remotion/captions Caption shape + highlight
const sampleCaptions: CaptionWord[] = [
  {text: "En", startMs: 0, endMs: 250, timestampMs: 0, confidence: 0.99, highlight: false},
  {text: "el", startMs: 250, endMs: 450, timestampMs: 250, confidence: 0.99, highlight: false},
  {text: "desierto", startMs: 450, endMs: 950, timestampMs: 450, confidence: 0.99, highlight: true},
  {text: "nadie", startMs: 950, endMs: 1350, timestampMs: 950, confidence: 0.99, highlight: false},
  {text: "escucha", startMs: 1350, endMs: 1850, timestampMs: 1350, confidence: 0.99, highlight: false},
  {text: "este", startMs: 1850, endMs: 2150, timestampMs: 1850, confidence: 0.99, highlight: false},
  {text: "secreto", startMs: 2150, endMs: 2800, timestampMs: 2150, confidence: 0.99, highlight: true},
  {text: "antiguo", startMs: 2800, endMs: 3400, timestampMs: 2800, confidence: 0.98, highlight: false},
  {text: "que", startMs: 3600, endMs: 3850, timestampMs: 3600, confidence: 0.99, highlight: false},
  {text: "cambió", startMs: 3850, endMs: 4300, timestampMs: 3850, confidence: 0.99, highlight: false},
  {text: "la", startMs: 4300, endMs: 4450, timestampMs: 4300, confidence: 0.99, highlight: false},
  {text: "historia", startMs: 4450, endMs: 5200, timestampMs: 4450, confidence: 0.99, highlight: true},
  {text: "para", startMs: 5400, endMs: 5700, timestampMs: 5400, confidence: 0.99, highlight: false},
  {text: "siempre", startMs: 5700, endMs: 6400, timestampMs: 5700, confidence: 0.99, highlight: false},
];

export const TestComposition: React.FC<Props> = ({
  title = "Prueba de Video Studio",
  subtitle = "Low-poly 3D + captions + safe zones",
}) => {
  return (
    <AbsoluteFill style={{backgroundColor: "#000"}}>
      <FlatDesertScene />

      {/* Safe-zone debug guides are intentionally not rendered in final; kept out */}

      {/* Title block (within safe margins) */}
      <AbsoluteFill
        style={{
          justifyContent: "flex-start",
          alignItems: "center",
          paddingTop: 520,
          paddingLeft: 120,
          paddingRight: 120,
        }}
      >
        <div
          style={{
            fontFamily: "Inter, system-ui, -apple-system, Segoe UI, Roboto, sans-serif",
            color: "white",
            fontSize: 54,
            fontWeight: 800,
            textAlign: "center",
            lineHeight: 1.15,
            textShadow: "0 6px 24px rgba(0,0,0,0.45)",
          }}
        >
          {title}
          <div style={{fontSize: 30, fontWeight: 500, opacity: 0.9, marginTop: 16}}>
            {subtitle}
          </div>
        </div>
      </AbsoluteFill>

      <AnimatedCounter from={0} to={2026} startFrame={20} durationInFrames={90} prefix="" suffix="" />

      <SelectionBoxCaptions captions={sampleCaptions} maxWordsPerChunk={4} />

      <Sequence from={45}>
        <RubberStamp text="SECRETO" appearAtFrame={0} />
      </Sequence>

      <StatusPill text="Prueba de render en la nube (sin GPU)" tone="neutral" appearAtFrame={10} />

      {/* Bottom safe margin marker space (no UI) */}
    </AbsoluteFill>
  );
};
