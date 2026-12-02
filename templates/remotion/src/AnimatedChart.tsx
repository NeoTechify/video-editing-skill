import React from "react";
import { AbsoluteFill, Easing, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { getTheme } from "./theme";

export type ChartProps = {
  kind?: "bar" | "line" | "donut" | "progress";
  title?: string;
  labels?: string[];
  values: number[];
  unit?: string;          // shown after each value ("%", "k", "$" with prefix=true)
  prefix?: boolean;       // unit before the number
  decimals?: number;
  highlight?: number;     // index of the bar / point / slice in the accent colour
  max?: number;
  note?: string;          // small source line under the chart
  theme?: string;
  vars?: Record<string, string>;
  transparent?: boolean;
};

const fmt = (v: number, p: ChartProps) => {
  const n = v.toFixed(p.decimals ?? (Math.abs(v) < 10 && v % 1 ? 1 : 0));
  return p.prefix ? `${p.unit ?? ""}${n}` : `${n}${p.unit ?? ""}`;
};

export const AnimatedChart: React.FC<ChartProps> = (p) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const T = getTheme(p.theme, p.vars);
  const vals = p.values ?? [];
  const labels = p.labels ?? vals.map((_, i) => String(i + 1));
  const max = p.max ?? Math.max(...vals, 1) * 1.12;
  const kind = p.kind ?? "bar";
  const titleIn = spring({ frame, fps, config: { damping: 200 }, durationInFrames: 14 });
  // opaque clips hold their last frame (the engine dissolves to the next scene); overlays fade out
  const exit = p.transparent ? interpolate(frame, [durationInFrames - 8, durationInFrames], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }) : 1;
  const W = 1500, H = 560, X0 = 210, Y0 = 290;
  const grow = (i: number) => spring({ frame: frame - 8 - i * 5, fps, config: { damping: 18, stiffness: 120 }, durationInFrames: 26 });
  const colour = (i: number) => (p.highlight === i ? T.acc : T.ink);

  let body: React.ReactNode = null;
  if (kind === "bar") {
    const slot = W / vals.length, bw = Math.min(170, slot * 0.58);
    body = vals.map((v, i) => {
      const g = grow(i), h = (v / max) * H * g, x = X0 + slot * i + (slot - bw) / 2;
      return (
        <g key={i}>
          <rect x={x} y={Y0 + H - h} width={bw} height={h} rx={14} fill={colour(i)} opacity={p.highlight == null || p.highlight === i ? 1 : 0.28} />
          <text x={x + bw / 2} y={Y0 + H - h - 22} textAnchor="middle" fontSize={44} fontWeight={700} fill={T.ink} opacity={g} fontFamily={T.body}>
            {fmt(v * g, p)}
          </text>
          <text x={x + bw / 2} y={Y0 + H + 58} textAnchor="middle" fontSize={34} fill={T.muted} fontFamily={T.body}>{labels[i]}</text>
        </g>
      );
    });
  } else if (kind === "line") {
    const pts = vals.map((v, i) => [X0 + (W * i) / Math.max(1, vals.length - 1), Y0 + H - (v / max) * H]);
    const d = pts.map((q, i) => `${i ? "L" : "M"}${q[0]},${q[1]}`).join(" ");
    const len = pts.reduce((a, q, i) => (i ? a + Math.hypot(q[0] - pts[i - 1][0], q[1] - pts[i - 1][1]) : 0), 0);
    const draw = interpolate(frame, [8, 8 + fps * 1.2], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.inOut(Easing.cubic) });
    body = (
      <g>
        <path d={d} fill="none" stroke={T.acc} strokeWidth={10} strokeLinecap="round" strokeLinejoin="round"
          strokeDasharray={len} strokeDashoffset={len * (1 - draw)} />
        {pts.map((q, i) => {
          const on = draw >= i / Math.max(1, vals.length - 1) - 0.001;
          const s = spring({ frame: on ? frame - 8 - (fps * 1.2 * i) / Math.max(1, vals.length - 1) : -1, fps, config: { damping: 12 } });
          return (
            <g key={i} opacity={on ? 1 : 0}>
              <circle cx={q[0]} cy={q[1]} r={14 * s} fill={p.highlight === i ? T.acc : T.card} stroke={T.acc} strokeWidth={6} />
              <text x={q[0]} y={q[1] - 34} textAnchor="middle" fontSize={38} fontWeight={700} fill={T.ink} fontFamily={T.body}>{fmt(vals[i], p)}</text>
              <text x={q[0]} y={Y0 + H + 58} textAnchor="middle" fontSize={32} fill={T.muted} fontFamily={T.body}>{labels[i]}</text>
            </g>
          );
        })}
      </g>
    );
  } else if (kind === "donut" || kind === "progress") {
    const total = kind === "progress" ? (p.max ?? 100) : vals.reduce((a, b) => a + b, 0) || 1;
    const R = 220, C = 2 * Math.PI * R, cx = 960, cy = Y0 + H / 2 + 20;
    let acc = 0;
    const draw = interpolate(frame, [8, 8 + fps * 1.1], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.out(Easing.cubic) });
    const slices = (kind === "progress" ? [vals[0]] : vals).map((v, i) => {
      const frac = (v / total) * draw, off = acc; acc += v / total;
      return <circle key={i} cx={cx} cy={cy} r={R} fill="none" stroke={kind === "progress" || p.highlight === i ? T.acc : i % 2 ? T.muted : T.ink}
        strokeWidth={70} strokeDasharray={`${C * frac} ${C}`} strokeDashoffset={-C * off * draw} transform={`rotate(-90 ${cx} ${cy})`} />;
    });
    body = (
      <g>
        <circle cx={cx} cy={cy} r={R} fill="none" stroke={T.line} strokeWidth={70} />
        {slices}
        <text x={cx} y={cy + 30} textAnchor="middle" fontSize={96} fontWeight={800} fill={T.ink} fontFamily={T.body}>
          {fmt((kind === "progress" ? vals[0] : vals[p.highlight ?? 0]) * draw, p)}
        </text>
        {kind === "donut" && labels[p.highlight ?? 0] ? (
          <text x={cx} y={cy + 90} textAnchor="middle" fontSize={34} fill={T.muted} fontFamily={T.body}>{labels[p.highlight ?? 0]}</text>
        ) : null}
      </g>
    );
  }
  return (
    <AbsoluteFill style={{ background: p.transparent ? "transparent" : `radial-gradient(80% 80% at 0% 0%, ${T.bg2} 0%, ${T.bg} 60%)`, opacity: exit }}>
      <div style={{ position: "absolute", top: 110, width: "100%", textAlign: "center", fontFamily: T.display, fontWeight: T.displayWeight,
                    fontSize: 76, color: T.ink, letterSpacing: "-0.02em", textTransform: T.caps ? "uppercase" : "none",
                    opacity: titleIn, transform: `translateY(${(1 - titleIn) * 24}px)` }}>{p.title}</div>
      <svg width={1920} height={1080} style={{ position: "absolute", inset: 0 }}>
        {kind !== "donut" && kind !== "progress" ? <line x1={X0 - 20} x2={X0 + W + 20} y1={Y0 + H} y2={Y0 + H} stroke={T.line} strokeWidth={3} /> : null}
        {body}
      </svg>
      {p.note ? <div style={{ position: "absolute", bottom: 60, width: "100%", textAlign: "center", fontFamily: T.body, fontSize: 26, color: T.muted }}>{p.note}</div> : null}
    </AbsoluteFill>
  );
};
