"""Voice polish: cleaner, clearer, more energetic, loudness-normalised. Pitch and timing never change.

usage:
  python scripts/audio.py enhance IN(video|audio) OUT.wav [--preset natural|energetic|podcast|punchy] [--lufs -14] [--no-denoise]
                                  [--no-level]
  python scripts/audio.py check   IN OUT.wav          # proves pitch / timing did not move, prints loudness + tone change
  python scripts/audio.py report  IN [--transcript T.json]   # sentence by sentence: too loud / too quiet / too slow / too fast
  python scripts/audio.py mux     VIDEO VOICE.wav OUT.mp4   # put the new voice back on the picture (video copied)

Chain (every step is pitch- and timing-neutral):
  1. clean: rumble high-pass 75 Hz, FFT noise reduction (afftdn), light de-esser
  2. tone:  -1.5..-2.5 dB low-mid mud (~280 Hz), presence lift (~3 kHz), a touch of air
  3. glue:  gentle compressor (2:1-3:1) so quiet words come forward
  3b. level ("riding the fader"): every phrase is brought toward the speaker's median loudness - a sentence said too
     loud comes down, one said too quietly comes up (up to +8 / -6 dB, smoothed over ~0.4 s, pauses never boosted).
     This is what makes a recording with loud and quiet parts sound like one even, confident take.
  4. emphasis (numpy, "energetic"): words already spoken louder get up to +2 dB, weak ones up to -1.5 dB,
     smoothed over ~0.2 s -> livelier delivery without any pitch or time processing
  5. level: two-pass loudnorm to the target (-14 LUFS YouTube/shorts, -16 podcasts), true peak <= -1.5 dBTP
Never use asetrate / pitch-shift tricks for "energy": they change the voice. For a faster delivery use
`roughcut.py speed` (atempo keeps the pitch).
"""
import json
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import arg, loudness, need  # noqa: E402

SR = 48000
PRESETS = {
    #            denoise  mud   presence air  ratio  emphasis  level
    "natural":   (10,     -1.5, 1.5,     1.0, 2.0,   0.0,      0.7),
    "energetic": (12,     -2.0, 2.5,     1.5, 2.8,   0.25,     0.85),
    "podcast":   (15,     -2.5, 2.0,     1.0, 3.2,   0.15,     0.85),
    "punchy":    (12,     -2.5, 3.5,     2.0, 3.5,   0.35,     0.9),    # shorts / hype: forward, bright, dense
}


def chain(preset, denoise=True):
    nr, mud, pres, air, ratio = PRESETS[preset][:5]
    f = ["highpass=f=75"]
    if denoise:
        f.append(f"afftdn=nr={nr}:nf=-40:tn=1")
    f += [f"equalizer=f=280:t=q:w=1.0:g={mud}", f"equalizer=f=3200:t=q:w=0.8:g={pres}",
          "equalizer=f=1800:t=q:w=1.2:g=0.8", f"highshelf=f=9000:g={air}",
          "deesser=i=0.25:m=0.4:f=0.5",
          f"acompressor=threshold=-21dB:ratio={ratio}:attack=8:release=120:makeup=1:knee=4"]
    return ",".join(f)


def read(path, af=None):
    import numpy as np
    cmd = [need("ffmpeg"), "-v", "error", "-i", path, "-vn"] + (["-af", af] if af else []) + ["-ac", "2", "-ar", str(SR), "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).astype(np.float64)


def emphasis(x, amount=0.25, up=2.0, down=1.5):
    import numpy as np
    hop = int(SR * 0.01); mono = x.mean(1); n = len(mono) // hop
    if n < 10 or amount <= 0:
        return x
    env = 10 * np.log10((mono[:n * hop].reshape(n, hop) ** 2).mean(1) + 1e-10)
    env = 10 * np.log10(np.convolve(10 ** (env / 10), np.ones(5) / 5, "same") + 1e-10)
    speech = env > np.percentile(env, 95) - 30
    ref = np.median(env[speech]) if speech.any() else 0
    g = np.where(speech, np.clip(amount * (env - ref), -down, up), 0.0)
    w = np.hanning(21); g = np.convolve(g, w / w.sum(), "same")
    gain = np.interp(np.arange(len(mono)), (np.arange(n) + 0.5) * hop, g)
    return x * (10 ** (gain / 20))[:, None]


def _env(mono, hop):
    import numpy as np
    n = len(mono) // hop
    e = (mono[:n * hop].reshape(n, hop) ** 2).mean(1)
    db = 10 * np.log10(np.convolve(e, np.ones(5) / 5, "same") + 1e-10)
    return e, db


def phrase_db(x, win_s=1.5):
    """loudness of the phrase around every 10 ms frame (speech frames only) + the speech mask."""
    import numpy as np
    hop = int(SR * 0.01); mono = x.mean(1)
    e, db = _env(mono, hop)
    if len(db) < 20:
        return db, np.zeros(len(db), bool), hop
    speech = db > np.percentile(db, 95) - 28
    k = np.ones(int(win_s / 0.01)); k /= k.sum()
    num = np.convolve(e * speech, k, "same"); den = np.convolve(speech.astype(float), k, "same")
    ph = 10 * np.log10(num / np.maximum(den, 1e-6) + 1e-10)
    return ph, speech & (den > 0.15), hop


def level(x, strength=0.85, up=8.0, down=6.0):
    """ride the fader: bring each phrase toward the speaker's median loudness. Pauses are never boosted."""
    import numpy as np
    if strength <= 0:
        return x
    ph, speech, hop = phrase_db(x)
    if speech.sum() < 50:
        return x
    target = np.median(ph[speech])
    g = np.where(speech, np.clip((target - ph) * strength, -down, up), 0.0)
    held = g.copy()                                   # hold the last phrase gain through short gaps, fade in long ones
    last, quiet = 0.0, 0
    for i in range(len(g)):
        if speech[i]:
            last, quiet = g[i], 0
        else:
            quiet += 1
            held[i] = min(last, 0.0) if quiet > 40 else last * (1 - quiet / 40) + min(last, 0.0) * (quiet / 40)
    w = np.hanning(41); held = np.convolve(held, w / w.sum(), "same")
    gain = np.interp(np.arange(len(x)), (np.arange(len(held)) + 0.5) * hop, held)
    return x * (10 ** (gain / 20))[:, None]


def spread(x):
    """how uneven the voice is: the spread (std, dB) of phrase loudness over the speech."""
    import numpy as np
    ph, speech, _ = phrase_db(x)
    return float(np.std(ph[speech])) if speech.sum() > 50 else 0.0


def loudnorm(src, out, lufs=-14.0, tp=-1.5):
    """two-pass EBU R128 normalisation (linear mode when possible = no pumping)."""
    e = subprocess.run([need("ffmpeg"), "-hide_banner", "-i", src, "-af", f"loudnorm=I={lufs}:TP={tp}:LRA=11:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True).stderr
    m = json.loads(e[e.rindex("{"):e.rindex("}") + 1])
    af = (f"loudnorm=I={lufs}:TP={tp}:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
          f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    subprocess.run([need("ffmpeg"), "-v", "error", "-y", "-i", src, "-af", af, "-ar", str(SR), "-c:a", "pcm_s24le", out], check=True)


def enhance(src, out, preset="energetic", lufs=-14.0, denoise=True, do_level=True):
    y = read(src, chain(preset, denoise))
    before = spread(y)
    if do_level:
        y = level(y, PRESETS[preset][6])
    y = emphasis(y, PRESETS[preset][5])
    fd, tmp = tempfile.mkstemp(suffix=".wav"); os.close(fd)
    subprocess.run([need("ffmpeg"), "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", "pcm_s24le", tmp],
                   input=y.astype("float32").tobytes(), check=True)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    loudnorm(tmp, out, lufs)
    os.remove(tmp)
    a, b = loudness(src), loudness(out)
    print(f"voice [{preset}]: {a['lufs']} LUFS -> {b['lufs']} LUFS, peak {b['peak']} dBTP, "
          f"phrase loudness spread {before:.1f} -> {spread(read(out)):.1f} dB -> {out}")
    return out


def f0_track(x, fmin=75, fmax=400):
    import numpy as np
    m = x.mean(1); N = 2048; hop = 960; out = []
    for s in range(0, len(m) - N, hop):
        f = m[s:s + N] * np.hanning(N)
        if np.sqrt((f ** 2).mean()) < 0.01:
            out.append(0); continue
        F = np.fft.rfft(f, 2 * N); ac = np.fft.irfft(np.abs(F) ** 2)[:N]
        a, b = SR // fmax, SR // fmin; k = a + int(np.argmax(ac[a:b]))
        if ac[k] < 0.45 * ac[0] or k <= a or k >= b - 1:
            out.append(0); continue
        d = (ac[k - 1] - ac[k + 1]) / (2 * (ac[k - 1] - 2 * ac[k] + ac[k + 1]) + 1e-12)
        out.append(SR / (k + d))
    return np.array(out)


def check(a, b):
    import numpy as np
    x, y = read(a), read(b); n = min(len(x), len(y))
    print(f"length   {len(x) / SR:.3f}s -> {len(y) / SR:.3f}s")
    L = len(x) / SR
    for t0 in (min(5, L * 0.1), L * 0.5, max(0, L - 10)):
        s = int(t0 * SR); u, v = x[s:s + SR * 4].mean(1), y[s:s + SR * 4].mean(1)
        if len(u) < SR or len(v) < SR:
            continue
        N = 2 ** 19
        c = np.fft.irfft(np.fft.rfft(v, N) * np.conj(np.fft.rfft(u, N))); k = int(np.argmax(c)); k = k - N if k > N // 2 else k
        print(f"timing   at {t0:6.1f}s: shift {1000 * k / SR:+.2f} ms")
    p, q = f0_track(x[:n]), f0_track(y[:n]); m = (p > 0) & (q > 0)
    ok = m & (np.abs(1200 * np.log2(np.where(m, q, 1) / np.where(m, p, 1))) < 300)
    if ok.sum():
        cents = 1200 * np.log2(q[ok] / p[ok])
        print(f"pitch    median {np.median(p[ok]):.1f} Hz -> {np.median(q[ok]):.1f} Hz | difference median {np.median(cents):+.2f} cents "
              f"(within +-10 cents = unchanged)")
    for name, f, z in (("before", a, x), ("after", b, y)):
        l = loudness(f)
        print(f"{name:<8} {l['lufs']} LUFS, range {l['lra']} LU, peak {l['peak']} dBTP, phrase spread {spread(z):.1f} dB"
              + (" (even: <= 2.5 dB)" if name == "after" else ""))
    sp = lambda z: (np.abs(np.fft.rfft(z[:n].mean(1)[: n // 8192 * 8192].reshape(-1, 8192) * np.hanning(8192), axis=1)) ** 2).mean(0)
    X, Y = sp(x), sp(y); f = np.fft.rfftfreq(8192, 1 / SR)
    print("tone     " + "  ".join(f"{lo}-{hi}: {10 * np.log10(Y[(f >= lo) & (f < hi)].sum() / X[(f >= lo) & (f < hi)].sum()):+.1f}dB"
                                   for lo, hi in ((80, 180), (180, 400), (400, 1000), (1000, 2500), (2500, 5000), (5000, 12000))))


def report(src, transcript=None):
    """sentence by sentence: loudness against the speaker's median and speaking rate against their median.
    Use it before planning: LOUD / QUIET lines are fixed by `enhance` (levelling); SLOW / FAST lines by
    `roughcut.py pace` (per-sentence speed, pitch kept); FLAT lines need energy from the edit (graphics, cuts)."""
    import numpy as np
    x = read(src)
    ph, speech, hop = phrase_db(x)
    print(f"voice: phrase loudness spread {spread(x):.1f} dB (even <= 2.5, uneven > 3.5)")
    if not transcript:
        L = len(ph) * 0.01
        for t in np.arange(0, L, 2.0):
            i0, i1 = int(t / 0.01), int(min(L, t + 2) / 0.01)
            m = speech[i0:i1]
            if m.sum() > 20:
                d = np.median(ph[i0:i1][m]) - np.median(ph[speech])
                print(f"{t:7.1f}s  {d:+5.1f} dB  {'LOUD' if d > 3 else 'QUIET' if d < -3 else ''}")
        return
    tr = json.load(open(transcript, encoding="utf-8"))
    med = np.median(ph[speech]) if speech.any() else 0
    rows = []
    for sgm in tr.get("segments", []):
        ws = sgm.get("words") or []
        if len(ws) < 3:
            continue
        a, b = ws[0]["s"], ws[-1]["e"]
        i0, i1 = int(a / 0.01), int(b / 0.01)
        m = speech[i0:i1]
        d = float(np.median(ph[i0:i1][m]) - med) if m.sum() > 10 else 0.0
        rows.append((a, b, len(ws) / max(0.3, b - a), d, sgm.get("text", "")))
    if not rows:
        return print("no sentences with words in the transcript")
    rate = np.median([r[2] for r in rows])
    print(f"median speaking rate {rate:.2f} words/s ({rate * 60:.0f} wpm)")
    for a, b, r, d, text in rows:
        tags = [t for t, c in (("LOUD", d > 3), ("QUIET", d < -3), ("SLOW", r < 0.82 * rate), ("FAST", r > 1.25 * rate)) if c]
        print(f"{a:7.1f}-{b:6.1f}s  {d:+5.1f} dB  {r / rate:4.2f}x rate  {' '.join(tags):<11} {text.strip()[:70]}")


def mux(video, voice, out):
    subprocess.run([need("ffmpeg"), "-v", "error", "-y", "-i", video, "-i", voice, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", out], check=True)
    print("->", out)


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 2 or (len(a) < 3 and a[0] != "report"):
        sys.exit(__doc__)
    if a[0] == "report":
        report(a[1], arg(a, "--transcript"))
        sys.exit(0)
    if a[0] == "enhance":
        enhance(a[1], a[2], arg(a, "--preset", "energetic"), float(arg(a, "--lufs", -14)), "--no-denoise" not in a,
                "--no-level" not in a)
    elif a[0] == "check":
        check(a[1], a[2])
    elif a[0] == "mux":
        mux(a[1], a[2], a[3])
    else:
        sys.exit(__doc__)
