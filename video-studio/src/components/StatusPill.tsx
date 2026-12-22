import React from "react";
import {interpolate, spring, useCurrentFrame, useVideoConfig} from "remotion";

type Props = {
  text: string;
  tone?: "neutral" | "alert";
  /** Frame when the pill appears */
  appearAtFrame?: number;
};

export const StatusPill: React.FC<Props> = ({
  text,
  tone = "neutral",
  appearAtFrame = 10,
}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const local = Math.max(0, frame - appearAtFrame);
  const enter = spring({frame: local, fps, config: {damping: 14, stiffness: 160}});
  const opacity = interpolate(local, [0, 8], [0, 1], {extrapolateRight: "clamp"});
  const y = interpolate(enter, [0, 1], [40, 0]);

  const bg = tone === "alert" ? "#DC2626" : "#111111";

  return (
    <div
      style={{
        position: "absolute",
        left: 120,
        right: 120,
        bottom: 220, // keep clear of TikTok bottom UI
        display: "flex",
        justifyContent: "center",
        pointerEvents: "none",
        opacity,
        transform: `translateY(${y}px)`,
      }}
    >
      <div
        style={{
          background: bg,
          color: "#FFFFFF",
          padding: "18px 34px",
          borderRadius: 999,
          fontFamily:
            "Inter, system-ui, -apple-system, Segoe UI, Roboto, sans-serif",
          fontSize: 34,
          fontWeight: 700,
          letterSpacing: 0.2,
          boxShadow: "0 8px 24px rgba(0,0,0,0.35)",
          maxWidth: "100%",
          textAlign: "center",
        }}
      >
        {text}
      </div>
    </div>
  );
};
