"""Voice polish: cleaner, clearer, more energetic, loudness-normalised. Pitch and timing never change.

usage:
  python scripts/audio.py enhance IN(video|audio) OUT.wav [--preset natural|energetic|podcast] [--lufs -14] [--no-denoise]
  python scripts/audio.py check   IN OUT.wav          # proves pitch / timing did not move, prints loudness + tone change
  python scripts/audio.py mux     VIDEO VOICE.wav OUT.mp4   # put the new voice back on the picture (video copied)

Chain (every step is pitch- and timing-neutral):
  1. clean: rumble high-pass 75 Hz, FFT noise reduction (afftdn), light de-esser
  2. tone:  -1.5..-2.5 dB low-mid mud (~280 Hz), presence lift (~3 kHz), a touch of air
  3. glue:  gentle compressor (2:1-3:1) so quiet words come forward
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
    #            denoise  mud   presence air  ratio  emphasis
    "natural":   (10,     -1.5, 1.5,     1.0, 2.0,   0.0),
    "energetic": (12,     -2.0, 2.5,     1.5, 2.8,   0.25),
    "podcast":   (15,     -2.5, 2.0,     1.0, 3.2,   0.15),
}


def chain(preset, denoise=True):
    nr, mud, pres, air, ratio, _ = PRESETS[preset]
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


def loudnorm(src, out, lufs=-14.0, tp=-1.5):
    """two-pass EBU R128 normalisation (linear mode when possible = no pumping)."""
    e = subprocess.run([need("ffmpeg"), "-hide_banner", "-i", src, "-af", f"loudnorm=I={lufs}:TP={tp}:LRA=11:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True).stderr
    m = json.loads(e[e.rindex("{"):e.rindex("}") + 1])
    af = (f"loudnorm=I={lufs}:TP={tp}:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
          f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    subprocess.run([need("ffmpeg"), "-v", "error", "-y", "-i", src, "-af", af, "-ar", str(SR), "-c:a", "pcm_s24le", out], check=True)


def enhance(src, out, preset="energetic", lufs=-14.0, denoise=True):
    y = emphasis(read(src, chain(preset, denoise)), PRESETS[preset][5])
    fd, tmp = tempfile.mkstemp(suffix=".wav"); os.close(fd)
    subprocess.run([need("ffmpeg"), "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", "pcm_s24le", tmp],
                   input=y.astype("float32").tobytes(), check=True)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    loudnorm(tmp, out, lufs)
    os.remove(tmp)
    a, b = loudness(src), loudness(out)
    print(f"voice [{preset}]: {a['lufs']} LUFS -> {b['lufs']} LUFS, peak {b['peak']} dBTP -> {out}")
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
    for name, f in (("before", a), ("after", b)):
        l = loudness(f); print(f"{name:<8} {l['lufs']} LUFS, range {l['lra']} LU, peak {l['peak']} dBTP")
    sp = lambda z: (np.abs(np.fft.rfft(z[:n].mean(1)[: n // 8192 * 8192].reshape(-1, 8192) * np.hanning(8192), axis=1)) ** 2).mean(0)
    X, Y = sp(x), sp(y); f = np.fft.rfftfreq(8192, 1 / SR)
    print("tone     " + "  ".join(f"{lo}-{hi}: {10 * np.log10(Y[(f >= lo) & (f < hi)].sum() / X[(f >= lo) & (f < hi)].sum()):+.1f}dB"
                                   for lo, hi in ((80, 180), (180, 400), (400, 1000), (1000, 2500), (2500, 5000), (5000, 12000))))


def mux(video, voice, out):
    subprocess.run([need("ffmpeg"), "-v", "error", "-y", "-i", video, "-i", voice, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", out], check=True)
    print("->", out)


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 3:
        sys.exit(__doc__)
    if a[0] == "enhance":
        enhance(a[1], a[2], arg(a, "--preset", "energetic"), float(arg(a, "--lufs", -14)), "--no-denoise" not in a)
    elif a[0] == "check":
        check(a[1], a[2])
    elif a[0] == "mux":
        mux(a[1], a[2], a[3])
    else:
        sys.exit(__doc__)
