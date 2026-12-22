import React from "react";
import {interpolate, spring, useCurrentFrame, useVideoConfig} from "remotion";

type Props = {
  text: string;
  appearAtFrame?: number;
  color?: string;
};

export const RubberStamp: React.FC<Props> = ({
  text,
  appearAtFrame = 40,
  color = "#DC2626",
}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const local = Math.max(0, frame - appearAtFrame);
  const slam = spring({frame: local, fps, config: {damping: 10, stiffness: 220, mass: 0.8}});
  const scale = interpolate(slam, [0, 1], [2.2, 1]);
  const opacity = interpolate(local, [0, 3], [0, 1], {extrapolateRight: "clamp"});
  const shake = local < 10 ? Math.sin(local * 2.2) * (1 - local / 10) * 4 : 0;

  return (
    <div
      style={{
        position: "absolute",
        top: "46%",
        left: 0,
        right: 0,
        display: "flex",
        justifyContent: "center",
        pointerEvents: "none",
        opacity,
        transform: `translateY(${shake}px)`,
      }}
    >
      <div
        style={{
          transform: `rotate(-10deg) scale(${scale})`,
          border: `8px solid ${color}`,
          color,
          padding: "18px 34px",
          borderRadius: 14,
          fontFamily:
            "Impact, Haettenschweiler, 'Arial Black', sans-serif",
          fontSize: 84,
          letterSpacing: 4,
          textTransform: "uppercase",
          background: "rgba(255,255,255,0.04)",
          boxShadow: "0 0 0 4px rgba(220,38,38,0.15) inset",
          textAlign: "center",
        }}
      >
        {text}
      </div>
    </div>
  );
};
