// motion.ts - the one source of easing curves and motion helpers for every composition.
// The rules behind each function: knowledge/motion-physics.md (section numbers in the comments).
// Everything here is a pure function of time, so any frame renders the same in any order.

export type Ease = (t: number) => number;

export const clamp01 = (t: number) => Math.min(1, Math.max(0, t));

// ---- 1. Curves -------------------------------------------------------------------------------
// Ease-out: fastest at the start, soft landing (entrances, snaps, reveals).
export const outQuad: Ease = (t) => 1 - (1 - t) ** 2;
export const outCubic: Ease = (t) => 1 - (1 - t) ** 3;
export const outQuart: Ease = (t) => 1 - (1 - t) ** 4;
export const outQuint: Ease = (t) => 1 - (1 - t) ** 5;
export const outExpo: Ease = (t) => (t >= 1 ? 1 : 1 - Math.pow(2, -10 * t));
// Ease-in: starts at rest, ends at full speed (exits, falls, slams). Never interrupted (section 6.4).
export const inQuad: Ease = (t) => t * t;
export const inCubic: Ease = (t) => t ** 3;
export const inQuint: Ease = (t) => t ** 5;
export const inCirc: Ease = (t) => 1 - Math.sqrt(1 - clamp01(t) ** 2);
// Ease-in-out: rest, fast middle, rest (moves A -> B, camera, morphs).
export const inOutQuad: Ease = (t) => (t < 0.5 ? 2 * t * t : 1 - (-2 * t + 2) ** 2 / 2);
export const inOutCubic: Ease = (t) => (t < 0.5 ? 4 * t ** 3 : 1 - (-2 * t + 2) ** 3 / 2);
export const inOutQuint: Ease = (t) => (t < 0.5 ? 16 * t ** 5 : 1 - (-2 * t + 2) ** 5 / 2);
export const inOutSine: Ease = (t) => -(Math.cos(Math.PI * t) - 1) / 2;
// Ease-out-in: rush, hang, rush (speed ramps, fly-bys). Rare.
const outIn = (o: Ease, i: Ease): Ease => (t) => (t < 0.5 ? o(t * 2) / 2 : 0.5 + i(t * 2 - 1) / 2);
export const outInQuad = outIn(outQuad, inQuad);
export const outInCubic = outIn(outCubic, inCubic);
export const outInQuint = outIn(outQuint, inQuint);
export const linear: Ease = (t) => t; // only for drifts, spins, tickers, time remaps

// ---- 3. Alive curves -------------------------------------------------------------------------
// Back: one overshoot. s 1.2 = 5 %, 1.70158 = 10 %, 2.5 = 19 %.
export const outBack = (s = 1.70158): Ease => (t) => 1 + (s + 1) * (t - 1) ** 3 + s * (t - 1) ** 2;
export const inBack = (s = 1.70158): Ease => (t) => (s + 1) * t ** 3 - s * t ** 2; // anticipation wind-up

// Spring with damping ratio zeta, scaled so t = 1 is the settle point (residual < 0.1 %).
// zeta 1 = no overshoot, 0.7 = brisk (4.6 %), 0.5 = playful (16 %), 0.2-0.4 = elastic.
export const springEase = (zeta = 0.7): Ease => {
  if (zeta >= 1) {
    const w = 9.23; // (1 + w) e^-w ~ 0.001
    return (t) => (t >= 1 ? 1 : 1 - (1 + w * t) * Math.exp(-w * t));
  }
  const w0 = 6.91 / zeta; // ln(1000) / zeta
  const wd = w0 * Math.sqrt(1 - zeta * zeta);
  const k = zeta / Math.sqrt(1 - zeta * zeta);
  return (t) => {
    if (t >= 1) return 1;
    const env = Math.exp(-zeta * w0 * t);
    return 1 - env * (Math.cos(wd * t) + k * Math.sin(wd * t));
  };
};

// Remotion spring config for a settle time (seconds) and bounciness b (0 none, 0.3 brisk).
export const springConfig = (durationS: number, b = 0) => ({
  mass: 1,
  stiffness: (2 * Math.PI / durationS) ** 2,
  damping: (4 * Math.PI * (1 - b)) / durationS,
});

// Ground bounce: gravity arcs, each impact keeps e of the speed. 1 = resting on the surface.
// e 0.25 heavy thud, 0.5 normal object, 0.7 rubber (section 3.1).
const bounceSegments = (e: number, bounces: number) => {
  const segs = [1];
  for (let n = 1; n <= bounces; n++) segs.push(2 * e ** n);
  return segs;
};
export const makeBounce = (e = 0.5, bounces = 3): Ease => {
  const segs = bounceSegments(e, bounces);
  const total = segs.reduce((a, b) => a + b, 0);
  return (t) => {
    let time = clamp01(t) * total;
    if (time <= 1) return time * time; // free fall = inQuad
    time -= 1;
    for (let n = 1; n <= bounces; n++) {
      const d = segs[n];
      if (time <= d) {
        const u = (time / d) * 2 - 1;
        return 1 - e ** (2 * n) * (1 - u * u); // parabola touching the surface at both ends
      }
      time -= d;
    }
    return 1;
  };
};
// Contact times (0-1) of a bounce: fire squash, shake, dust and the impact sound here.
export const bounceContacts = (e = 0.5, bounces = 3) => {
  const segs = bounceSegments(e, bounces);
  const total = segs.reduce((a, b) => a + b, 0);
  let acc = 0;
  return segs.map((d) => (acc += d) / total);
};

// ---- 6.3 Additive tweens: every motion is a delta, all deltas are summed ---------------------
export type Tween = { start: number; dur: number; delta: number; ease: Ease };

export const progress = (frame: number, start: number, dur: number, ease: Ease) =>
  ease(clamp01((frame - start) / Math.max(1e-6, dur)));

export const additive = (frame: number, base: number, tweens: Tween[]) =>
  tweens.reduce((v, tw) => v + tw.delta * progress(frame, tw.start, tw.dur, tw.ease), base);

// Start frame for the next motion: `after(a, 0.5)` = when `a` is half way through its time.
export const after = (a: Tween, ratio: number) => a.start + a.dur * ratio;

// Default handover ratios (section 6.2). Ease-ins are 1: never start early after them.
export const HANDOVER: Record<string, number> = {
  outExpo: 0.5, outQuart: 0.6, outQuad: 0.7, inOutQuint: 0.68, inOutCubic: 0.72, inOutQuad: 0.75,
  outBack: 0.78, spring: 0.55, inQuad: 1, inCubic: 1, inQuint: 1, inCirc: 1, inBack: 1,
};

// ---- 5. Speed tiers (seconds) ----------------------------------------------------------------
export type Tier = "fast" | "medium" | "slow";
export const DURATION: Record<string, Record<Tier, number>> = {
  outExpo: { fast: 0.35, medium: 0.6, slow: 1.0 },
  outQuart: { fast: 0.3, medium: 0.5, slow: 0.8 },
  outQuad: { fast: 0.25, medium: 0.4, slow: 0.7 },
  inCubic: { fast: 0.25, medium: 0.4, slow: 0.6 },
  inQuint: { fast: 0.3, medium: 0.5, slow: 0.8 },
  inCirc: { fast: 0.25, medium: 0.4, slow: 0.6 },
  inOutQuad: { fast: 0.35, medium: 0.6, slow: 1.0 },
  inOutCubic: { fast: 0.4, medium: 0.7, slow: 1.2 },
  inOutQuint: { fast: 0.5, medium: 0.9, slow: 1.5 },
  outBack: { fast: 0.35, medium: 0.5, slow: 0.8 },
  spring: { fast: 0.4, medium: 0.7, slow: 1.1 },
  camera: { fast: 0.8, medium: 1.5, slow: 3.0 },
};
export const frames = (curve: string, tier: Tier, fps: number) => Math.round(DURATION[curve][tier] * fps);

// ---- 6.5 Stagger -----------------------------------------------------------------------------
// Gap that keeps the whole group's spread within maxSpread x one item's duration.
export const staggerGap = (n: number, baseGap: number, itemDur: number, maxSpread = 1.0) =>
  n <= 1 ? 0 : Math.min(baseGap, (itemDur * maxSpread) / (n - 1));
export const linearDelay = (i: number, gap: number) => i * gap;
export const easedDelay = (i: number, n: number, spread: number, ease: Ease = outQuad) =>
  n <= 1 ? 0 : spread * ease(i / (n - 1));
export const centerOutDelay = (i: number, n: number, gap: number) => Math.abs(i - (n - 1) / 2) * gap;
export const radialDelay = (x: number, y: number, ox: number, oy: number, pxPerFrame = 80) =>
  Math.hypot(x - ox, y - oy) / pxPerFrame;
export const diagonalDelay = (row: number, col: number, gap: number) => (row + col) * gap;

// Seeded randomness (never Math.random: frames render out of order).
export const seeded = (i: number, seed = 1) => {
  const s = Math.sin(i * 12.9898 + seed * 78.233) * 43758.5453;
  return s - Math.floor(s); // 0..1, the same every render
};
export const jitter = (delay: number, gap: number, i: number, amount = 0.25, seed = 1) =>
  delay + (seeded(i, seed) * 2 - 1) * gap * amount;

// ---- 8. Living hold: an element that has landed keeps moving -----------------------------------
// Returns small offsets to add during a hold: slow scale creep + drift + float.
export const livingHold = (frame: number, holdStart: number, holdDur: number, fps: number, phase = 0,
  opts = { creep: 0.02, driftPx: 6, driftAngle: 0, floatPx: 3, floatPeriodS: 4 }) => {
  const p = clamp01((frame - holdStart) / Math.max(1, holdDur));
  const float = Math.sin((2 * Math.PI * (frame / fps)) / opts.floatPeriodS + phase) * opts.floatPx;
  return {
    scale: opts.creep * p,
    x: Math.cos(opts.driftAngle) * opts.driftPx * p,
    y: Math.sin(opts.driftAngle) * opts.driftPx * p + float,
  };
};

// ---- 9. Camera -------------------------------------------------------------------------------
const hash = (n: number) => {
  const s = Math.sin(n * 127.1 + 311.7) * 43758.5453;
  return s - Math.floor(s);
};
// Smooth seeded 1D noise, -1..1.
export const smoothNoise = (t: number, seed: number) => {
  const i = Math.floor(t), f = t - i, u = f * f * (3 - 2 * f);
  return (hash(i + seed * 1000) * (1 - u) + hash(i + 1 + seed * 1000) * u) * 2 - 1;
};
export const fbm = (t: number, seed: number) => smoothNoise(t, seed) * 0.7 + smoothNoise(t * 2.3, seed + 7) * 0.3;

export type Impact = { frame: number; amount: number }; // amount 0..1
export const traumaAt = (f: number, events: Impact[], decayPerFrame = 0.12) =>
  Math.min(1, events.reduce((tr, e) => (f < e.frame ? tr : tr + Math.max(0, e.amount - (f - e.frame) * decayPerFrame)), 0));

// Camera shake: impact trauma (12 Hz, visible = trauma^2) + optional handheld breathing (0.8 Hz, hand = 1).
export const shakeAt = (f: number, fps: number, W: number, events: Impact[], hand = 0) => {
  const k = traumaAt(f, events) ** 2;
  const tHit = (f / fps) * 12, tHand = (f / fps) * 0.8;
  return {
    x: fbm(tHit, 1) * k * 0.012 * W + fbm(tHand, 11) * 0.003 * W * hand,
    y: fbm(tHit, 2) * k * 0.012 * W + fbm(tHand, 12) * 0.003 * W * hand,
    roll: fbm(tHit, 3) * k * 1.2 + fbm(tHand, 13) * 0.35 * hand, // degrees
  };
};

// Camera state in world coordinates; zoom lives in log space so every step of zoom feels the same.
export type Cam = { x: number; y: number; logZoom: number; roll: number };
export const addCams = (...cams: Partial<Cam>[]): Cam =>
  cams.reduce<Cam>((a, c) => ({
    x: a.x + (c.x ?? 0), y: a.y + (c.y ?? 0), logZoom: a.logZoom + (c.logZoom ?? 0), roll: a.roll + (c.roll ?? 0),
  }), { x: 0, y: 0, logZoom: 0, roll: 0 });
// CSS transform for the world container (transform-origin: 0 0). (x, y) is the point at the frame centre.
export const cameraTransform = (c: Cam, W: number, H: number) =>
  `translate(${W / 2}px, ${H / 2}px) rotate(${-c.roll}deg) scale(${Math.exp(c.logZoom)}) translate(${-c.x}px, ${-c.y}px)`;
// Smallest zoom that hides the frame edges for a roll of `deg` degrees (16:9 or 9:16).
export const rollCoverScale = (deg: number, longSide = 16, shortSide = 9) => {
  const a = (Math.abs(deg) * Math.PI) / 180;
  return Math.cos(a) + (longSide / shortSide) * Math.sin(a);
};

// ---- 10. Motion blur helpers -------------------------------------------------------------------
// Speed in px per frame of any frame -> value function (central difference).
export const velocity = (fn: (f: number) => number, f: number) => fn(f + 0.5) - fn(f - 0.5);
export const blurLength = (vx: number, vy: number, shutterAngle = 180) => Math.hypot(vx, vy) * (shutterAngle / 360);
export const blurSamples = (maxBlurPx: number) => Math.min(32, Math.max(8, Math.ceil(maxBlurPx / 2.5)));

// ---- 8.3 Dead-frame check for code-built scenes ------------------------------------------------
export type State = { x: number; y: number; scale: number; rotation: number };
export const deadFrames = (total: number, stateAt: (f: number) => State[], thresholdPx = 0.3) => {
  const dead: number[] = [];
  for (let f = 1; f < total; f++) {
    const a = stateAt(f - 1), b = stateAt(f);
    const move = Math.max(0, ...b.map((s, i) => Math.max(
      Math.hypot(s.x - a[i].x, s.y - a[i].y), Math.abs(s.scale - a[i].scale) * 1000, Math.abs(s.rotation - a[i].rotation) * 10)));
    if (move < thresholdPx) dead.push(f);
  }
  return dead; // should be []
};
