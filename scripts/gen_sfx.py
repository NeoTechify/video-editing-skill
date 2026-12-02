"""Synthesize a small sound-effect library from noise and sine waves (no downloads, no copyright: CC0).

usage: python scripts/gen_sfx.py [OUT_DIR]   (default: sfx/synth)

Every sound uses a fixed random seed, so re-running gives the same files. 48 kHz, 16-bit, mono WAV,
peak-normalised to -3 dBFS (set the loudness per use in edit_plan.json with "vol", not here).

  whoosh      0.55 s  full-screen graphic enters / scene change
  whoosh_soft 0.35 s  lighter move: card slides, split layout, camera punch
  swipe       0.18 s  a word or line arriving in kinetic text
  swoosh_up   0.6 s   upward transition into a chapter card
  pop         0.12 s  a card / icon / badge appearing
  click       0.05 s  list row, check mark, UI press
  tick        0.03 s  very light accent (use sparingly)
  typing      2.4 s   prompt box typing (trim to length)
  riser       1.4 s   build-up into an intro title or reveal
  hit         1.4 s   low impact when a title/logo lands
  ding        1.0 s   success / a number lands / payoff
  shimmer     1.2 s   logo sting sparkle
  whoosh_big  1.0 s   big scene change, whip pan, chapter jump
  boom        2.2 s   deep cinematic impact for a big reveal (rare)
  pop_bright  0.1 s   brighter, playful pop for icons / emoji / stickers
  mouse_click 0.06 s  a real mouse click in a screen recording
  notify      0.7 s   two-tone notification for message / alert graphics
  beep        1.0 s   censor bleep (trim to the word)
"""
import os, sys, wave
import numpy as np

SR = 48000
rng = np.random.default_rng(7)
HERE = os.path.dirname(os.path.abspath(__file__))


def t_(d):
    return np.arange(int(SR * d)) / SR


def env(n, a, d, curve=4.0):
    """attack seconds a, then exponential-ish decay to 0 over the rest."""
    x = np.ones(n)
    na = max(1, int(SR * a))
    x[:na] = np.linspace(0, 1, na) ** 2
    rest = n - na
    if rest > 0:
        x[na:] = np.exp(-curve * np.linspace(0, 1, rest)) * (1 - np.linspace(0, 1, rest) ** 6)
    return x


def bandsweep(noise, f0, f1, q=1.5, win=2048):
    """time-varying band-pass by overlap-add FFT masking; centre moves f0 -> f1 (log)."""
    hop = win // 4
    out = np.zeros(len(noise) + win)
    w = np.hanning(win)
    frames = range(0, len(noise), hop)
    nfr = max(1, len(frames) - 1)
    freqs = np.fft.rfftfreq(win, 1 / SR)
    for k, s in enumerate(frames):
        seg = noise[s:s + win]
        if len(seg) < win:
            seg = np.pad(seg, (0, win - len(seg)))
        fc = f0 * (f1 / f0) ** (k / nfr)
        bw = fc / q
        mask = np.exp(-0.5 * ((freqs - fc) / bw) ** 2)
        spec = np.fft.rfft(seg * w) * mask
        out[s:s + win] += np.fft.irfft(spec) * w
    return out[:len(noise)]


def lowpass(x, fc):
    spec = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    spec *= 1 / (1 + (f / fc) ** 4)
    return np.fft.irfft(spec, len(x))


def highpass(x, fc):
    spec = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    spec *= 1 - 1 / (1 + (f / fc) ** 4)
    return np.fft.irfft(spec, len(x))


def norm(x, db=-3.0):
    x = x - np.mean(x)
    p = np.max(np.abs(x)) or 1
    return x / p * 10 ** (db / 20)


def fade_out(x, d=0.02):
    n = int(SR * d)
    x[-n:] *= np.linspace(1, 0, n)
    return x


def whoosh(d=0.55, f0=300, f1=3500, peak=0.55):
    n = int(SR * d)
    x = bandsweep(rng.standard_normal(n), f0, f1, q=1.3)
    t = np.linspace(0, 1, n)
    e = np.where(t < peak, (t / peak) ** 2.2, np.exp(-5 * (t - peak) / (1 - peak)))
    return fade_out(x * e)


def pop():
    t = t_(0.12)
    f = 900 * np.exp(-t * 28) + 220
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) * np.exp(-t * 38)
    x[:int(SR * 0.004)] += rng.standard_normal(int(SR * 0.004)) * 0.4
    return fade_out(x, 0.01)


def click(d=0.05, f=3200):
    t = t_(d)
    x = np.sin(2 * np.pi * f * t) * np.exp(-t * 160)
    burst = highpass(rng.standard_normal(len(t)), 2500) * np.exp(-t * 400)
    return fade_out(x * 0.7 + burst * 0.5, 0.005)


def typing(d=2.4, rate=11):
    n = int(SR * d)
    x = np.zeros(n)
    tt = 0.05
    while tt < d - 0.1:
        k = click(0.04, f=rng.uniform(1800, 2600)) * rng.uniform(0.5, 1.0)
        thump = lowpass(rng.standard_normal(len(k)), 600) * np.exp(-t_(0.04) * 120) * 0.6
        s = int(tt * SR)
        x[s:s + len(k)] += (k + thump)[:max(0, n - s)]
        tt += rng.uniform(0.6, 1.4) / rate
    return x


def riser(d=1.4):
    n = int(SR * d)
    t = np.linspace(0, 1, n)
    x = bandsweep(rng.standard_normal(n), 400, 6000, q=2.0)
    tone = np.sin(2 * np.pi * np.cumsum(200 + 700 * t ** 2) / SR) * 0.35
    e = t ** 2.5
    return fade_out((x + tone) * e, 0.03)


def hit(d=1.4):
    t = t_(d)
    f = 48 + 60 * np.exp(-t * 18)
    sub = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 3.2)
    trans = lowpass(rng.standard_normal(len(t)), 2500) * np.exp(-t * 30) * 0.8
    air = highpass(rng.standard_normal(len(t)), 4000) * np.exp(-t * 9) * 0.15
    return fade_out(sub + trans + air)


def ding(d=1.0):
    t = t_(d)
    x = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * k)
            for f, a, k in ((1318.5, 1.0, 4.5), (1975.5, 0.6, 6), (2637, 0.25, 9), (3951, 0.1, 12)))
    x[:int(SR * 0.002)] *= np.linspace(0, 1, int(SR * 0.002))
    return fade_out(x)


def shimmer(d=1.2):
    t = t_(d)
    x = np.zeros(len(t))
    for i, f in enumerate((2093, 2637, 3136, 3951, 4699)):
        on = 0.06 * i
        e = np.clip((t - on) * 30, 0, 1) * np.exp(-np.clip(t - on, 0, None) * 3.5)
        x += np.sin(2 * np.pi * f * t) * e * (1 + 0.3 * np.sin(2 * np.pi * 9 * t))
    x += bandsweep(rng.standard_normal(len(t)), 5000, 9000, q=2) * np.exp(-t * 4) * 0.3
    return fade_out(x)


def pop_bright():
    t = t_(0.1)
    f = 1500 * np.exp(-t * 35) + 520
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 45)
    return fade_out(x, 0.01)


def mouse_click():
    t = t_(0.06)
    a = click(0.06, 2100) * 0.8
    thump = lowpass(rng.standard_normal(len(t)), 900) * np.exp(-t * 180) * 0.7
    b = np.roll(click(0.06, 2600) * 0.4, int(SR * 0.012)); b[:int(SR * 0.012)] = 0
    return fade_out(a + thump + b, 0.005)


def boom(d=2.2):
    t = t_(d)
    f = 34 + 70 * np.exp(-t * 10)
    sub = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 1.8)
    body = lowpass(rng.standard_normal(len(t)), 400) * np.exp(-t * 4) * 0.9
    crack = lowpass(rng.standard_normal(len(t)), 3500) * np.exp(-t * 25) * 0.6
    return fade_out(sub + body + crack, 0.1)


def notify(d=0.7):
    t = t_(d)
    def tone(f, on):
        e = np.clip((t - on) * 400, 0, 1) * np.exp(-np.clip(t - on, 0, None) * 7)
        return (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t)) * e
    return fade_out(tone(880, 0.0) * 0.8 + tone(1318.5, 0.12))


def beep(d=1.0):
    t = t_(d)
    x = np.sin(2 * np.pi * 1000 * t)
    n = int(SR * 0.005); x[:n] *= np.linspace(0, 1, n)
    return fade_out(x, 0.005)


SOUNDS = {
    "whoosh": lambda: whoosh(),
    "whoosh_soft": lambda: whoosh(0.35, 500, 2500, 0.5) * 0.8,
    "swipe": lambda: whoosh(0.18, 1500, 6000, 0.4),
    "swoosh_up": lambda: whoosh(0.6, 250, 5000, 0.7),
    "pop": pop,
    "click": click,
    "tick": lambda: click(0.03, 4200) * 0.6,
    "typing": typing,
    "riser": riser,
    "hit": hit,
    "ding": ding,
    "shimmer": shimmer,
    "whoosh_big": lambda: whoosh(1.0, 150, 6000, 0.6),
    "boom": boom,
    "pop_bright": pop_bright,
    "mouse_click": mouse_click,
    "notify": notify,
    "beep": beep,
}


def write(path, x):
    y = (np.clip(x, -1, 1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(y.tobytes())


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "sfx", "synth")
    os.makedirs(out, exist_ok=True)
    for name, fn in SOUNDS.items():
        write(os.path.join(out, name + ".wav"), norm(fn()))
        print("wrote", name)


if __name__ == "__main__":
    main()
