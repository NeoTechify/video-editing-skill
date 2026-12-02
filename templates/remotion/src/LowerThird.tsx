import React from "react";
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { getTheme } from "./theme";

// Transparent overlay (render with alpha=true): name + role card, bottom-left, inside the 16:9 title-safe area.
export type LowerThirdProps = { name: string; role?: string; theme?: string; vars?: Record<string, string> };

export const LowerThird: React.FC<LowerThirdProps> = (p) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const T = getTheme(p.theme, p.vars);
  const s = spring({ frame, fps, config: { damping: 20, stiffness: 140 } });
  const out = interpolate(frame, [durationInFrames - 10, durationInFrames], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const bar = interpolate(frame, [0, 12], [0, 1], { extrapolateRight: "clamp" });
  return (
    <AbsoluteFill style={{ background: "transparent" }}>
      <div style={{ position: "absolute", left: 110, bottom: 130, display: "flex", alignItems: "stretch", gap: 22,
                    opacity: out, transform: `translateX(${(1 - s) * -60}px)` }}>
        <div style={{ width: 8, borderRadius: 4, background: T.acc, transform: `scaleY(${bar})`, transformOrigin: "bottom" }} />
        <div style={{ background: T.card, borderRadius: 18, padding: "20px 34px", boxShadow: "0 20px 50px rgba(0,0,0,.25)", border: `1px solid ${T.line}` }}>
          <div style={{ fontFamily: T.display, fontWeight: Math.max(600, T.displayWeight), fontSize: 50, color: T.ink, letterSpacing: "-0.01em" }}>{p.name}</div>
          {p.role ? <div style={{ fontFamily: T.body, fontSize: 28, color: T.muted, marginTop: 6, opacity: s }}>{p.role}</div> : null}
        </div>
      </div>
    </AbsoluteFill>
  );
};
