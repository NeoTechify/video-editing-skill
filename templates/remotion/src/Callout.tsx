import React from "react";
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { getTheme } from "./theme";

// Transparent overlay for screen recordings: dims everything except a box, draws an accent outline and a label.
// box is in 1920x1080 pixels of the FINAL frame (after any zoom).
export type CalloutProps = {
  box: { x: number; y: number; w: number; h: number };
  label?: string;
  dim?: number;          // 0-1 darkness outside the box (default 0.45)
  theme?: string;
  vars?: Record<string, string>;
};

export const Callout: React.FC<CalloutProps> = (p) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const T = getTheme(p.theme, p.vars);
  const { x, y, w, h } = p.box;
  const s = spring({ frame, fps, config: { damping: 16, stiffness: 160 } });
  const out = interpolate(frame, [durationInFrames - 8, durationInFrames], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const dim = (p.dim ?? 0.45) * Math.min(1, frame / 8) * out;
  const per = 2 * (w + h);
  const draw = interpolate(frame, [2, 16], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <AbsoluteFill style={{ background: "transparent" }}>
      <svg width={1920} height={1080} style={{ position: "absolute", inset: 0 }}>
        <defs>
          <mask id="hole">
            <rect width={1920} height={1080} fill="white" />
            <rect x={x} y={y} width={w} height={h} rx={16} fill="black" />
          </mask>
        </defs>
        <rect width={1920} height={1080} fill={`rgba(0,0,0,${dim})`} mask="url(#hole)" />
        <rect x={x - 6} y={y - 6} width={w + 12} height={h + 12} rx={20} fill="none" stroke={T.acc} strokeWidth={6}
          strokeDasharray={per + 48} strokeDashoffset={(per + 48) * (1 - draw)} opacity={out} />
      </svg>
      {p.label ? (
        <div style={{ position: "absolute", left: x, top: y + h + 26 > 1000 ? y - 86 : y + h + 26, background: T.acc, color: "#fff",
                      fontFamily: T.body, fontWeight: 700, fontSize: 34, padding: "12px 22px", borderRadius: 14, opacity: out * s,
                      transform: `scale(${0.8 + 0.2 * s})`, transformOrigin: "left top", boxShadow: "0 12px 30px rgba(0,0,0,.25)" }}>{p.label}</div>
      ) : null}
    </AbsoluteFill>
  );
};
