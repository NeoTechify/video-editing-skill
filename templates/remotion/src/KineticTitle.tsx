import React from "react";
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { getTheme } from "./theme";

export type KineticTitleProps = {
  kicker?: string;   // small label above ("Chapter 2")
  title: string;     // *word* = accent colour
  sub?: string;
  theme?: string;
  vars?: Record<string, string>;
  transparent?: boolean;
};

export const KineticTitle: React.FC<KineticTitleProps> = (p) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const T = getTheme(p.theme, p.vars);
  const words = (p.title ?? "").split(" ");
  // opaque clips hold their last frame (the engine dissolves to the next scene); overlays fade out
  const exit = p.transparent ? interpolate(frame, [durationInFrames - 8, durationInFrames], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }) : 1;
  const k = spring({ frame, fps, config: { damping: 200 }, durationInFrames: 12 });
  const line = interpolate(frame, [6, 20], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <AbsoluteFill style={{ background: p.transparent ? "transparent" : `radial-gradient(70% 70% at 100% 100%, ${T.bg2} 0%, ${T.bg} 65%)`,
                           alignItems: "center", justifyContent: "center", opacity: exit }}>
      {p.kicker ? (
        <div style={{ fontFamily: T.body, fontWeight: 600, fontSize: 30, letterSpacing: "0.22em", textTransform: "uppercase", color: T.acc,
                      opacity: k, transform: `translateY(${(1 - k) * 14}px)`, marginBottom: 26 }}>{p.kicker}</div>
      ) : null}
      <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "center", maxWidth: 1500, gap: "0 0.25em",
                    fontFamily: T.display, fontWeight: T.displayWeight, fontSize: words.length > 6 ? 104 : 136, lineHeight: 1.05,
                    letterSpacing: "-0.03em", textTransform: T.caps ? "uppercase" : "none", color: T.ink }}>
        {words.map((w, i) => {
          const s = spring({ frame: frame - 4 - i * 3, fps, config: { damping: 200 }, durationInFrames: 14 });
          const acc = /^\*.*\*$/.test(w);
          return (
            <span key={i} style={{ display: "inline-block", color: acc ? T.acc : T.ink, opacity: s,
                                   filter: `blur(${(1 - s) * 12}px)`, transform: `translateY(${(1 - s) * 22}px)` }}>{w.replace(/\*/g, "")}</span>
          );
        })}
      </div>
      <div style={{ width: 220 * line, height: 6, borderRadius: 3, background: T.acc, marginTop: 34 }} />
      {p.sub ? (
        <div style={{ fontFamily: T.body, fontSize: 40, color: T.muted, marginTop: 26,
                      opacity: spring({ frame: frame - 14, fps, config: { damping: 200 } }) }}>{p.sub}</div>
      ) : null}
    </AbsoluteFill>
  );
};
