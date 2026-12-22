import React from "react";
import {AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig} from "remotion";
import {evolvePath} from "@remotion/paths";

type LineDef = {d: string; color: string; width: number; delay: number; speed: number};

const lines: LineDef[] = [
  // Outer frame
  {d: "M 140 420 L 940 420 L 940 1500 L 140 1500 Z", color: "#7fd3ff", width: 4, delay: 0, speed: 1.2},
  // Inner grid verticals
  {d: "M 340 420 L 340 1500", color: "rgba(127,211,255,0.35)", width: 2, delay: 10, speed: 1},
  {d: "M 540 420 L 540 1500", color: "rgba(127,211,255,0.35)", width: 2, delay: 14, speed: 1},
  {d: "M 740 420 L 740 1500", color: "rgba(127,211,255,0.35)", width: 2, delay: 18, speed: 1},
  // Inner grid horizontals
  {d: "M 140 690 L 940 690", color: "rgba(127,211,255,0.35)", width: 2, delay: 12, speed: 1},
  {d: "M 140 960 L 940 960", color: "rgba(127,211,255,0.35)", width: 2, delay: 16, speed: 1},
  {d: "M 140 1230 L 940 1230", color: "rgba(127,211,255,0.35)", width: 2, delay: 20, speed: 1},
  // A "structure" (house-like)
  {d: "M 300 1230 L 300 860 L 540 700 L 780 860 L 780 1230 Z", color: "#ffffff", width: 4, delay: 35, speed: 1.1},
  {d: "M 300 860 L 780 860", color: "#ffffff", width: 3, delay: 55, speed: 1},
  {d: "M 480 1230 L 480 1000 L 600 1000 L 600 1230", color: "#7fd3ff", width: 3, delay: 65, speed: 1},
  // Dimension lines
  {d: "M 300 1320 L 780 1320", color: "#ffd166", width: 2, delay: 85, speed: 1.2},
  {d: "M 300 1295 L 300 1345", color: "#ffd166", width: 2, delay: 90, speed: 2},
  {d: "M 780 1295 L 780 1345", color: "#ffd166", width: 2, delay: 92, speed: 2},
  // Circle marker
  {d: "M 540 560 m -70 0 a 70 70 0 1 0 140 0 a 70 70 0 1 0 -140 0", color: "#7fd3ff", width: 3, delay: 50, speed: 0.9},
  // Diagonal detail
  {d: "M 140 420 L 340 690 M 940 420 L 740 690", color: "rgba(255,255,255,0.35)", width: 2, delay: 75, speed: 1},
];

export const BlueprintScene: React.FC = () => {
  const frame = useCurrentFrame();
  const {durationInFrames} = useVideoConfig();
  const opacity = interpolate(frame, [0, 15, durationInFrames - 20, durationInFrames], [0, 1, 1, 0]);

  // Subtle camera drift
  const driftX = interpolate(frame, [0, durationInFrames], [0, -20]);
  const driftY = interpolate(frame, [0, durationInFrames], [0, -10]);

  return (
    <AbsoluteFill style={{backgroundColor: "#0a2340", opacity}}>
      {/* Blueprint grid background */}
      <AbsoluteFill
        style={{
          backgroundImage:
            "linear-gradient(rgba(127,211,255,0.08) 1px, transparent 1px), linear-gradient(90deg, rgba(127,211,255,0.08) 1px, transparent 1px)",
          backgroundSize: "60px 60px",
        }}
      />
      <AbsoluteFill
        style={{
          backgroundImage:
            "linear-gradient(rgba(127,211,255,0.14) 1px, transparent 1px), linear-gradient(90deg, rgba(127,211,255,0.14) 1px, transparent 1px)",
          backgroundSize: "300px 300px",
        }}
      />

      <svg
        width={1080}
        height={1920}
        viewBox="0 0 1080 1920"
        style={{position: "absolute", inset: 0, transform: `translate(${driftX}px, ${driftY}px)`}}
      >
        {/* Title block */}
        <g opacity={interpolate(frame, [10, 30], [0, 1], {extrapolateLeft: "clamp", extrapolateRight: "clamp"})}>
          <text x="140" y="330" fill="#7fd3ff" fontSize="28" fontFamily="monospace" letterSpacing="6">
            BLUEPRINT // SCHEMA-01
          </text>
          <text x="140" y="370" fill="rgba(255,255,255,0.6)" fontSize="18" fontFamily="monospace">
            ESCALA 1:100  |  REV A  |  DOC-VERTICAL
          </text>
        </g>

        {lines.map((line, i) => {
          const progress = interpolate(
            frame,
            [line.delay, line.delay + 60 / line.speed],
            [0, 1],
            {extrapolateLeft: "clamp", extrapolateRight: "clamp"}
          );
          const evolved = evolvePath(progress, line.d);
          return (
            <path
              key={i}
              d={line.d}
              fill="none"
              stroke={line.color}
              strokeWidth={line.width}
              strokeDasharray={evolved.strokeDasharray}
              strokeDashoffset={evolved.strokeDashoffset}
              strokeLinecap="square"
            />
          );
        })}

        {/* Dimension label */}
        <g opacity={interpolate(frame, [100, 120], [0, 1], {extrapolateLeft: "clamp", extrapolateRight: "clamp"})}>
          <rect x="470" y="1300" width="140" height="44" fill="#0a2340" />
          <text x="540" y="1330" fill="#ffd166" fontSize="24" fontFamily="monospace" textAnchor="middle">
            12.0 m
          </text>
        </g>

        {/* Callout */}
        <g opacity={interpolate(frame, [110, 130], [0, 1], {extrapolateLeft: "clamp", extrapolateRight: "clamp"})}>
          <path d="M 620 560 L 760 500 L 900 500" fill="none" stroke="#ffffff" strokeWidth="2" />
          <circle cx="620" cy="560" r="4" fill="#ffffff" />
          <text x="770" y="490" fill="#ffffff" fontSize="20" fontFamily="monospace">NÚCLEO</text>
        </g>
      </svg>

      {/* Vignette */}
      <AbsoluteFill
        style={{
          background:
            "radial-gradient(ellipse at center, rgba(0,0,0,0) 40%, rgba(0,0,0,0.45) 100%)",
        }}
      />
    </AbsoluteFill>
  );
};
