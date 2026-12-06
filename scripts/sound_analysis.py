"""Sound design of a reference video: where sound effects hit, what kind they are, whether music plays,
and which sound in sfx/ is the closest match. Used by reference.py; can also run on its own.

usage: python scripts/sound_analysis.py VIDEO OUT_DIR [--transcript T.json] [--max-seconds 120]

Writes OUT_DIR/sound.json and OUT_DIR/spec_###.png (30 s per image: spectrogram, blue ticks = video cuts,
red numbers = detected sound events, grey bars = spoken words). LOOK at the images: the numbers here are
measurements and guesses (speech can look like a sound effect), the pictures let you confirm them.

sound.json:
  events      [{n, t, dur, kind, level_db, near_cut, in_speech, closest: [id, similarity]}]
  music       {likely, gap_level_db, speech_level_db, gap_tonality}  (sound between words)
  summary     events per minute, share of cuts that carry a sound, kinds, the catalog ids it resembles,
              and a suggested "sfx_map" for the style profile
"""
import json
import os
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import SFX_DIR, USER_SFX_DIR, arg, load, need, save  # noqa: E402

SR, N, HOP = 22050, 1024, 256
FPS_A = SR / HOP                          # analysis frames per second (~86)
EDGES = np.geomspace(60, 10000, 33)       # 32 log bands
FREQS = np.fft.rfftfreq(N, 1 / SR)
BAND = [np.where((FREQS >= a) & (FREQS < b))[0] for a, b in zip(EDGES[:-1], EDGES[1:])]
BAND = [b if len(b) else np.array([np.argmin(abs(FREQS - (EDGES[i] + EDGES[i + 1]) / 2))]) for i, b in enumerate(BAND)]
E96 = np.geomspace(60, 10000, 97)                               # finer bands, only for the pictures
B96 = [np.where((FREQS >= a) & (FREQS < b))[0] for a, b in zip(E96[:-1], E96[1:])]
B96 = [b if len(b) else np.array([np.argmin(abs(FREQS - (E96[i] + E96[i + 1]) / 2))]) for i, b in enumerate(B96)]


def decode(path, max_s=None):
    cmd = [need("ffmpeg"), "-v", "error", "-i", path] + (["-t", str(max_s)] if max_s else []) + [
        "-vn", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True).stdout, dtype=np.float32).astype(np.float64)


def frames(x):
    if len(x) < N:
        x = np.pad(x, (0, N - len(x)))
    n = 1 + (len(x) - N) // HOP
    idx = np.arange(N)[None, :] + HOP * np.arange(n)[:, None]
    spec = (np.abs(np.fft.rfft(x[idx] * np.hanning(N), axis=1)) ** 2 + 1e-12).astype(np.float32)
    pic = 10 * np.log10(np.stack([spec[:, b].mean(1) for b in B96], 1))
    bands = np.stack([spec[:, b].mean(1) for b in BAND], 1)
    rms_db = 10 * np.log10(spec.sum(1) / N + 1e-12) - 20
    sel = spec[:, (FREQS > 100) & (FREQS < 10000)]
    flat = np.exp(np.log(sel).mean(1)) / sel.mean(1)
    cen = (spec * FREQS).sum(1) / spec.sum(1)
    return 10 * np.log10(bands), rms_db, flat, cen, pic


CENTRES = np.sqrt(EDGES[:-1] * EDGES[1:])


def profile(exc):
    """spectral shape of a sound: dB above its background per band, 0-40."""
    return np.clip(exc, 0, 40)


def shape(exc):
    """centroid (Hz) and flatness (0 tonal .. 1 noisy) of the excess energy."""
    pw = 10 ** (np.clip(exc, 0, 60) / 10) - 1 + 1e-9
    c = float((pw * CENTRES).sum() / pw.sum())
    on = (exc > 3).mean()                      # share of bands that light up: broadband = noisy
    return c, float(on)


def catalog_profiles():
    """built-in + the user's own sounds (user/sfx), so 'closest' can also name a sound from their pack."""
    out = {}
    import sfx as sfxlib
    for s in sfxlib.catalog()["sounds"]:
        f = os.path.join(USER_SFX_DIR if s.get("user") else SFX_DIR, s["file"])
        if os.path.exists(f):
            x = decode(f)
            if len(x):
                b, *_ = frames(x)
                pk = b[:max(1, min(len(b), int(0.3 * FPS_A)))].max(0)
                out[s["id"]] = (s["category"], profile(pk - (pk.max() - 40)))
    return out


FAMILY = {"whoosh": {"whoosh"}, "swipe": {"whoosh"}, "riser": {"riser", "whoosh"}, "boom/hit": {"impact"}, "thump": {"impact", "pop"},
          "click/tick": {"click", "typing"}, "pop": {"pop", "click"}, "pop/blip": {"pop", "notification"},
          "ding/chime": {"notification", "misc"}}     # sound kind -> catalog categories it may be matched to


def kind_of(dur, cen, flat, rising):
    if dur < 0.09:
        return "click/tick"
    if cen < 350:
        return "boom/hit" if dur > 0.4 else "thump"
    if flat > 0.5:
        return "riser" if (rising and dur > 0.8) else ("whoosh" if dur > 0.2 else "swipe")
    if flat < 0.2:
        return "ding/chime" if dur > 0.3 else "pop/blip"
    return "pop" if dur < 0.25 else "other"


def analyze(video, out, transcript=None, cuts=None, max_s=None):
    os.makedirs(out, exist_ok=True)
    x = decode(video, max_s)
    if not len(x):
        return {"error": "no audio"}
    D = len(x) / SR
    bdb, rms, flat, cen, pic = frames(x)
    words = []
    if transcript and os.path.exists(transcript):
        words = [(w["s"], w["e"]) for s in load(transcript)["segments"] for w in s["words"]]
    in_word = np.zeros(len(rms), bool)
    for s, e in words:
        in_word[int((s - 0.3) * FPS_A):int((e + 0.03) * FPS_A) + 1] = True   # timestamps lag: a word often starts sooner
    # onset strength: positive change in band energy
    flux = np.r_[0, np.clip(np.diff(bdb, axis=0), 0, None).sum(1)]
    med, mad = np.median(flux), np.median(abs(flux - np.median(flux))) + 1e-9
    thr = med + 4 * mad
    speech_db = float(np.median(rms[in_word])) if in_word.any() else float(np.percentile(rms, 70))
    ev, last = [], -1e9
    W = 5
    for i in range(W, len(flux) - W):
        if flux[i] < thr or flux[i] != flux[i - W:i + W + 1].max() or (i - last) < 0.1 * FPS_A:
            continue
        pk = rms[i:i + int(0.08 * FPS_A)].max()
        if pk < speech_db - 14 or pk < -55:
            continue
        # measure the sound as energy ABOVE what was playing just before (works when it sits under a voice or music)
        pre_b = np.median(bdb[max(0, i - int(0.2 * FPS_A)):max(1, i - 1)], 0) if i > 3 else np.full(bdb.shape[1], -120.0)
        exc_t = lambda k: np.clip(bdb[k] - pre_b - 3, 0, None).mean()
        j = i + 1
        while j < len(rms) - 1 and j - i < 2.5 * FPS_A and exc_t(j) > 1.0:
            j += 1
        dur = (j - i) / FPS_A
        exc = (bdb[i:max(i + 1, min(j, i + int(0.3 * FPS_A)))] - pre_b).max(0)
        c, f = shape(exc)
        sp = bool(in_word[i])
        xdb = float(np.clip(exc, 0, None).mean())     # how far the sound rises above what played before
        starts = sp and not in_word[max(0, i - int(0.35 * FPS_A))]      # speech starting after a pause looks like a hit
        if xdb < (30 if sp else 18) or (starts and xdb < 50):
            continue                       # syllables rise less than an added sound effect
        half = max(1, (j - i) // 2)
        rising = cen[i + half:j + 1].mean() > cen[i:i + half].mean() * 1.15 if j > i + 2 else False
        ev.append({"t": round(i / FPS_A, 3), "dur": round(dur, 2), "kind": kind_of(dur, c, f, rising),
                   "level_db": round(float(pk - speech_db), 1), "in_speech": sp, "noisiness": round(f, 2),
                   "centroid_hz": int(c), "excess_db": round(xdb, 1), "confidence": "high" if xdb >= 35 or (not sp and xdb >= 25) else "check", "_p": profile(exc)})
        last = i
    cat = catalog_profiles()
    cuts = cuts or []
    for n, e in enumerate(ev, 1):
        p = e.pop("_p")
        if cat:
            fam = FAMILY.get(e["kind"])
            pool = {k: q for k, (c, q) in cat.items() if fam is None or c in fam} or {k: q for k, (c, q) in cat.items()}
            sims = {k: float(np.dot(p, q) / (np.linalg.norm(p) * np.linalg.norm(q) + 1e-9)) for k, q in pool.items()}
            k = max(sims, key=sims.get)
            e["closest"] = [k, round(sims[k], 2)]
        e["n"] = n
        e["near_cut"] = any(abs(e["t"] - c) <= 0.2 for c in cuts)
    # music: what is heard between words
    gap = np.zeros(len(rms), bool)
    for (s0, e0), (s1, _) in zip(words, words[1:]):
        if s1 - e0 > 0.3:
            gap[int((e0 + 0.08) * FPS_A):int((s1 - 0.05) * FPS_A)] = True
    if not words:
        gap = rms < np.percentile(rms, 20)
    g_db = float(np.median(rms[gap])) if gap.any() else None
    g_ton = float(np.median(flat[gap])) if gap.any() else None
    music = {"likely": bool(g_db is not None and g_db > -55 and g_db > speech_db - 30 and g_ton < 0.2),
             "gap_level_db": round(g_db, 1) if g_db is not None else None, "speech_level_db": round(speech_db, 1),
             "gap_tonality": None if g_ton is None else round(1 - g_ton, 2),
             "note": "likely = steady tonal sound between words (a music bed). Confirm on the spectrograms: music = "
                     "horizontal lines continuing through the gaps between grey word bars."}
    kinds, ids = {}, {}
    for e in ev:
        kinds[e["kind"]] = kinds.get(e["kind"], 0) + 1
        if "closest" in e:
            ids[e["closest"][0]] = ids.get(e["closest"][0], 0) + 1
    default_for = {"whoosh": "whoosh", "swipe": "swipe", "riser": "riser", "boom/hit": "hit", "pop": "pop",
                   "pop/blip": "pop", "click/tick": "click", "ding/chime": "ding"}
    smap = {}
    for kd, did in default_for.items():
        c = [e["closest"][0] for e in ev if e["kind"] == kd and "closest" in e]
        if c:
            best = max(set(c), key=c.count)
            if best != did:
                smap[did] = best
    summary = {"duration": round(D, 1), "events": len(ev), "events_per_minute": round(len(ev) / D * 60, 1),
               "cuts_with_sound": round(sum(any(abs(e["t"] - c) <= 0.2 for e in ev) for c in cuts) / len(cuts), 2) if cuts else None,
               "kinds": kinds, "resembles": dict(sorted(ids.items(), key=lambda kv: -kv[1])), "suggested_sfx_map": smap}
    res = {"file": os.path.basename(video), "summary": summary, "music": music, "events": ev}
    save(res, os.path.join(out, "sound.json"))
    draw(pic, ev, cuts, words, D, out)
    return res


def draw(pic, ev, cuts, words, D, out, per=30.0, pps=50):
    from PIL import Image, ImageDraw
    img = np.clip((pic - (np.percentile(pic, 99.5) - 60)) / 60, 0, 1)   # 60 dB range
    for k in range(int(np.ceil(D / per))):
        t0, t1 = k * per, min(D, (k + 1) * per)
        a, b = int(t0 * FPS_A), int(t1 * FPS_A)
        chunk = img[a:b].T[::-1]                                    # high freq at the top
        if chunk.size == 0:
            continue
        Wp, Hs = int((t1 - t0) * pps), 288
        sp = Image.fromarray((255 - chunk * 255).astype(np.uint8)).resize((max(1, Wp), Hs), Image.NEAREST).convert("RGB")
        im = Image.new("RGB", (Wp + 40, Hs + 70), "white"); im.paste(sp, (40, 22))
        d = ImageDraw.Draw(im)
        d.text((2, 22), "10k", fill="gray"); d.text((2, Hs + 10), "60", fill="gray")
        for s in range(int(t0), int(t1) + 1):
            X = 40 + int((s - t0) * pps)
            d.line([(X, Hs + 22), (X, Hs + 28 + (6 if s % 5 == 0 else 0))], fill="black")
            if s % 5 == 0:
                d.text((X + 2, Hs + 34), f"{s}s", fill="black")
        for s, e in words:
            if e >= t0 and s <= t1:
                d.rectangle([40 + int((max(s, t0) - t0) * pps), Hs + 50, 40 + int((min(e, t1) - t0) * pps), Hs + 56], fill=(170, 170, 170))
        for c in cuts:
            if t0 <= c <= t1:
                X = 40 + int((c - t0) * pps); d.line([(X, 0), (X, 20)], fill=(30, 90, 230), width=2)
        for e in ev:
            if t0 <= e["t"] <= t1:
                X = 40 + int((e["t"] - t0) * pps)
                d.line([(X, 22), (X, Hs + 22)], fill=(220, 40, 40))
                d.rectangle([X, 22, X + max(1, int(e["dur"] * pps)), 26], fill=(220, 40, 40))
                d.text((X + 2, 4), str(e["n"]), fill=(220, 40, 40))
        im.save(os.path.join(out, f"spec_{k:03d}.png"))


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 2:
        sys.exit(__doc__)
    ms = arg(a, "--max-seconds")
    r = analyze(a[0], a[1], arg(a, "--transcript"), None, float(ms) if ms else None)
    print(json.dumps(r.get("summary", r), indent=1), json.dumps(r.get("music", {}), indent=1))
