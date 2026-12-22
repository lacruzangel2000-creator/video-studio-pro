import React from "react";
import {interpolate, useCurrentFrame} from "remotion";

type Props = {
  from?: number;
  to: number;
  startFrame?: number;
  durationInFrames?: number;
  prefix?: string;
  suffix?: string;
  decimals?: number;
  fontSize?: number;
  color?: string;
};

export const AnimatedCounter: React.FC<Props> = ({
  from = 0,
  to,
  startFrame = 0,
  durationInFrames = 60,
  prefix = "",
  suffix = "",
  decimals = 0,
  fontSize = 120,
  color = "#FFFFFF",
}) => {
  const frame = useCurrentFrame();
  const value = interpolate(frame, [startFrame, startFrame + durationInFrames], [from, to], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <div
      style={{
        position: "absolute",
        top: 520,
        left: 120,
        right: 120,
        textAlign: "center",
        fontFamily:
          "Inter, system-ui, -apple-system, Segoe UI, Roboto, sans-serif",
        fontWeight: 900,
        fontSize,
        color,
        letterSpacing: -2,
        textShadow: "0 8px 30px rgba(0,0,0,0.4)",
        fontVariantNumeric: "tabular-nums",
      }}
    >
      {prefix}
      {value.toFixed(decimals)}
      {suffix}
    </div>
  );
};
