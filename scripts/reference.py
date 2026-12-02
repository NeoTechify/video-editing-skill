"""Measure reference videos so the agent can learn their editing style (then it writes styles/<name>.json).

usage:
  python scripts/reference.py estimate VIDEO_OR_FOLDER [...] [--max-seconds 120]   # time + token cost: run FIRST
  python scripts/reference.py analyze  OUT_DIR VIDEO_OR_FOLDER [...] [--max-seconds 120] [--no-transcribe] [--lang bn]
      VIDEO_OR_FOLDER = files the user attached in chat, files anywhere on disk, or PROJECT/reference (any mix)

Writes to OUT_DIR, one sub-folder per video, plus OUT_DIR/summary.json (all videos side by side):
  analysis.json        numbers: shot lengths, cuts per minute, palette, brightness, face share, loudness, speech rate
  sheets/sheet_*.jpg   contact sheets, 1 frame per second, 6x5 grid (30 s per sheet) -> rhythm, layouts, face vs graphics
  keyframes/*.jpg      960 px frame just after each cut -> fonts, colours, layouts, caption style, icons
  strips/strip_*.jpg   10 frames at 10 fps after the biggest cuts -> how text / graphics / transitions animate
  sound/sound.json     sound design: every sound-effect hit (time, kind, closest sound in sfx/), music bed or not
  sound/spec_*.png     spectrograms with cuts (blue), sound events (red numbers) and words (grey) -> confirm by eye
  transcript.json      words with times (language detected automatically, any language)
  style_draft.json     a style profile with the measured fields filled; the agent fills the rest by LOOKING at the
                       images (fonts, caption look, motion, transitions, graphic types, sound use) - see styles/README.md

--max-seconds N analyses only the first N seconds of each video (cheaper; the style is usually clear in 2-3 minutes).
The user's videos are only read, never changed. Nothing here is guessed for you: look at the images before writing the profile.
"""
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import VIDEO_EXT, arg, load, loudness, need, probe, save  # noqa: E402
import sound_analysis  # noqa: E402


def scene_cuts(video, thr=0.15):   # 0.15 also catches soft motion-graphics changes; hard cuts score > 0.3
    e = subprocess.run([need("ffmpeg"), "-hide_banner", "-i", video, "-an", "-vf", f"scale=320:-2,select='gt(scene,{thr})',showinfo",
                        "-f", "null", "-"], capture_output=True, text=True).stderr
    return [round(float(x), 3) for x in re.findall(r"pts_time:([\d.]+)", e)]


def palette(video, D, n=24, k=8):
    from PIL import Image
    import io
    imgs = []
    for i in range(n):
        t = D * (i + 0.5) / n
        raw = subprocess.run([need("ffmpeg"), "-v", "error", "-ss", f"{t:.2f}", "-i", video, "-frames:v", "1", "-vf", "scale=160:-2",
                              "-f", "image2", "-c:v", "png", "-"], capture_output=True).stdout
        if raw:
            imgs.append(Image.open(io.BytesIO(raw)).convert("RGB"))
    if not imgs:
        return [], 0
    W = sum(im.width for im in imgs); H = max(im.height for im in imgs)
    big = Image.new("RGB", (W, H)); x = 0
    for im in imgs:
        big.paste(im, (x, 0)); x += im.width
    q = big.quantize(colors=k, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette()[:k * 3]; counts = sorted(q.getcolors(), reverse=True)
    tot = sum(c for c, _ in counts)
    cols = [{"hex": "#%02X%02X%02X" % tuple(pal[i * 3:i * 3 + 3]), "share": round(c / tot, 3)} for c, i in counts]
    lum = sum(0.2126 * im.convert("RGB").resize((1, 1)).getpixel((0, 0))[0] + 0.7152 * im.resize((1, 1)).getpixel((0, 0))[1]
              + 0.0722 * im.resize((1, 1)).getpixel((0, 0))[2] for im in imgs) / len(imgs) / 255
    return cols, round(lum, 3)


def face_share(video, D, n=60):
    try:
        import cv2
        import numpy as np
    except ImportError:
        return None
    casc = cv2.CascadeClassifier(os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_default.xml"))
    full = small = none = 0; sizes = []
    for i in range(n):
        t = D * (i + 0.5) / n
        raw = subprocess.run([need("ffmpeg"), "-v", "error", "-ss", f"{t:.2f}", "-i", video, "-frames:v", "1", "-vf", "scale=480:270",
                              "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
        if len(raw) != 480 * 270:
            continue
        f = casc.detectMultiScale(np.frombuffer(raw, np.uint8).reshape(270, 480), 1.1, 5, minSize=(16, 16))
        if len(f) == 0:
            none += 1; continue
        h = max(r[3] for r in f) / 270; sizes.append(h)
        if h > 0.22: full += 1
        else: small += 1
    tot = max(1, full + small + none)
    return {"full_face": round(full / tot, 2), "small_face_or_card": round(small / tot, 2), "no_face": round(none / tot, 2),
            "note": "Haar face detection on 60 frames: rough. Confirm on the contact sheets."}


def analyze(video, out, do_transcribe=True, max_kf=60, max_s=None, lang=None):
    os.makedirs(out, exist_ok=True)
    src_name = os.path.basename(video)
    if max_s and probe(video)["duration"] > max_s + 1:      # work on a copy of the first N seconds; the original is never touched
        clip = os.path.join(out, "_first_%ds.mp4" % max_s)
        if not os.path.exists(clip):
            subprocess.run([need("ffmpeg"), "-v", "error", "-y", "-t", str(max_s), "-i", video, "-c", "copy", clip], check=True)
        video = clip
    info = probe(video); D = info["duration"]
    print(f"analysing {os.path.basename(video)} ({D:.0f}s) ...", flush=True)
    cuts = scene_cuts(video)
    shots = [b - a for a, b in zip([0.0] + cuts, cuts + [D]) if b - a > 0.04]
    shots_sorted = sorted(shots)
    med = shots_sorted[len(shots_sorted) // 2] if shots else D
    # contact sheets
    sd = os.path.join(out, "sheets"); os.makedirs(sd, exist_ok=True)
    subprocess.run([need("ffmpeg"), "-v", "error", "-y", "-i", video, "-vf", "fps=1,scale=320:-2,tile=6x5:padding=4:margin=4",
                    os.path.join(sd, "sheet_%03d.jpg")], check=True)
    # keyframes after cuts (evenly thinned)
    kd = os.path.join(out, "keyframes"); os.makedirs(kd, exist_ok=True)
    pick = cuts if len(cuts) <= max_kf else [cuts[int(i * len(cuts) / max_kf)] for i in range(max_kf)]
    for i, t in enumerate([min(1.0, D / 2)] + pick):
        subprocess.run([need("ffmpeg"), "-v", "error", "-y", "-ss", f"{t + 0.5:.2f}", "-i", video, "-frames:v", "1", "-vf", "scale=960:-2",
                        os.path.join(kd, f"k{i:03d}_{t:07.2f}s.jpg")])
    # motion strips after the 8 most spaced-out cuts
    st = os.path.join(out, "strips"); os.makedirs(st, exist_ok=True)
    for i, t in enumerate(pick[:: max(1, len(pick) // 8)][:8]):
        subprocess.run([need("ffmpeg"), "-v", "error", "-y", "-ss", f"{max(0, t - 0.1):.2f}", "-i", video, "-t", "1.0", "-vf",
                        "fps=10,scale=384:-2,tile=5x2:padding=3", "-frames:v", "1", os.path.join(st, f"strip_{i:02d}_{t:07.2f}s.jpg")])
    cols, lum = palette(video, D)
    faces = face_share(video, D)
    loud = loudness(video) if info.get("audio") else {}
    speech = None
    if do_transcribe and info.get("audio"):
        import transcribe as tr_mod
        tp = os.path.join(out, "transcript.json")
        if not os.path.exists(tp):
            tr_mod.transcribe(video, tp, lang=lang)
        tr = load(tp)
        ws = [w for s in tr["segments"] for w in s["words"]]
        pauses = sum(1 for a, b in zip(ws, ws[1:]) if b["s"] - a["e"] > 0.35)
        speech = {"wpm": round(tr_mod.wpm(tr)), "words": len(ws), "pauses_over_0.35s": pauses, "language": tr.get("language")}
    snd = sound_analysis.analyze(video, os.path.join(out, "sound"),
                                 os.path.join(out, "transcript.json") if speech else None, cuts) if info.get("audio") else None
    a = {"file": src_name, "analysed_seconds": round(D, 1), "duration": round(D, 2), "video": info.get("video"),
         "cuts": len(cuts), "cuts_per_minute": round(len(cuts) / D * 60, 1) if D else 0,
         "shot_length": {"median": round(med, 2), "mean": round(sum(shots) / len(shots), 2) if shots else D,
                         "shortest": round(shots_sorted[0], 2) if shots else D, "longest": round(shots_sorted[-1], 2) if shots else D},
         "cut_times": cuts[:400], "palette": cols, "mean_brightness": lum, "faces": faces, "loudness": loud, "speech": speech,
         "sound": {"summary": snd.get("summary"), "music": snd.get("music")} if snd else None}
    save(a, os.path.join(out, "analysis.json"))
    draft = {
        "name": "TODO-short-name", "description": "TODO one line: what this look is and when to use it",
        "learned_from": [src_name],
        "baseline": "clean-white" if lum > 0.55 else "dark-cinematic",   # built-in look that fills anything not learned
        "theme": "white" if lum > 0.55 else "dark",
        "vars": {"--acc": cols[1]["hex"] if len(cols) > 1 else "#D97757"},
        "palette": [c["hex"] for c in cols[:6]],
        "pacing": {"cuts_per_minute": a["cuts_per_minute"], "median_shot_s": a["shot_length"]["median"],
                   "face_max": (faces or {}).get("full_face", 0.3), "max_still": round(max(1.5, min(4.0, med * 1.2)), 1)},
        "captions": {"on": True, "mode": "TODO reveal|highlight|static", "font": "TODO", "size": 72, "uppercase": False,
                     "color": "#FFFFFF", "accent": cols[1]["hex"] if len(cols) > 1 else "#D97757", "max_words": 4},
        "typography": {"display_font": "TODO", "body_font": "TODO", "weights": "TODO", "case": "TODO", "tracking": "TODO"},
        "motion": {"entrance": "TODO e.g. blur+fade+rise 0.4 s expo.out", "stagger_s": "TODO", "exit": "TODO", "camera": "TODO punch-ins?"},
        "transitions": "TODO hard cuts / dissolves / whips ...",
        "graphics": ["TODO which scene types appear: kinetic, cards, stat, compare ..."],
        "sound": {"music": ("probably yes" if ((snd or {}).get("music") or {}).get("likely") else "probably no") + " - TODO confirm, mood",
                  "sfx_density": f"{((snd or {}).get('summary') or {}).get('events_per_minute')} per minute measured - TODO confirm",
                  "sfx_on_cuts": ((snd or {}).get("summary") or {}).get("cuts_with_sound"),
                  "sfx_map": ((snd or {}).get("summary") or {}).get("suggested_sfx_map", {}),
                  "notes": "TODO which moments get a sound (graphic in, text pop, transition, number), how loud vs voice"},
        "speech_wpm": (speech or {}).get("wpm"),
    }
    save(draft, os.path.join(out, "style_draft.json"))
    print(f"  {len(cuts)} cuts ({a['cuts_per_minute']}/min, median shot {med:.2f}s), brightness {lum}, faces {faces}")
    print(f"  -> {out}  (now LOOK at sheets/, keyframes/, strips/ and finish style_draft.json)")
    return a


def collect(paths):
    vids = []
    for p in paths:
        if os.path.isdir(p):
            vids += [os.path.join(p, f) for f in sorted(os.listdir(p)) if f.lower().endswith(VIDEO_EXT)]
        elif os.path.isfile(p) and p.lower().endswith(VIDEO_EXT):
            vids.append(p)
        else:
            print(f"   ! skipped (not a video or not found): {p}", file=sys.stderr)
    return vids


def estimate(vids, max_s=None):
    """rough cost of learning from these videos, so the user can decide before it starts."""
    tot_tok, tot_s = 0, 0.0
    for v in vids:
        D = probe(v).get("duration") or 0
        d = min(D, max_s) if max_s else D
        chunks = int(d // 30) + 1
        # contact sheets + 20 keyframes + 8 strips + spectrograms + transcript + json
        tok = chunks * 1600 + 20 * 700 + 8 * 1100 + chunks * 750 + int(d * 2.6 * 1.4) + 3000
        print(f"  {os.path.basename(v)[:60]:60s} {D / 60:5.1f} min (analyse {d / 60:4.1f} min)  ~{tok / 1000:4.0f}k tokens")
        tot_tok += tok; tot_s += d
    print(f"{len(vids)} video(s), {tot_s / 60:.1f} min to analyse, about {tot_tok / 1000:.0f}k tokens of images and text to read,")
    print(f"about {max(1, int(tot_s / 60 * 0.6 + len(vids)))} min of processing (longer the first time Whisper downloads its model).")
    if len(vids) > 5 or tot_tok > 250000:
        print("!! MORE THAN 5 VIDEOS OR A LOT OF TOKENS: tell the user before starting. Options: the 3-5 most typical videos,")
        print("   or --max-seconds 120 to read only the first 2 minutes of each (the style is usually clear by then).")
    return tot_tok


def summarize(out, results):
    rows = []
    for r in results:
        snd = r.get("sound") or {}
        rows.append({"file": r["file"], "cuts_per_minute": r["cuts_per_minute"], "median_shot": r["shot_length"]["median"],
                     "brightness": r["mean_brightness"], "full_face": (r.get("faces") or {}).get("full_face"),
                     "palette": [c["hex"] for c in r["palette"][:5]], "wpm": (r.get("speech") or {}).get("wpm"),
                     "sfx_per_minute": (snd.get("summary") or {}).get("events_per_minute"),
                     "music_likely": (snd.get("music") or {}).get("likely")})
    save({"videos": rows, "note": "One profile per look: if the videos differ a lot (palette, pacing), make one style per look."},
         os.path.join(out, "summary.json"))
    for x in rows:
        print("  ", x)


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 2:
        sys.exit(__doc__)
    ms = arg(a, "--max-seconds"); ms = int(ms) if ms else None
    pos, k = [], 1
    while k < len(a):
        if a[k] in ("--max-seconds", "--lang", "--max-keyframes"):
            k += 2; continue
        if not a[k].startswith("--"):
            pos.append(a[k])
        k += 1
    if a[0] == "estimate":
        vids = collect(pos)
        if not vids:
            sys.exit("no videos found")
        estimate(vids, ms)
    elif a[0] == "analyze" and len(pos) >= 2:
        out, vids = pos[0], collect(pos[1:])
        if not vids:
            sys.exit("no videos found")
        estimate(vids, ms)
        res = []
        for v in vids:
            name = os.path.splitext(os.path.basename(v))[0][:60]
            res.append(analyze(v, os.path.join(out, name), "--no-transcribe" not in a, int(arg(a, "--max-keyframes", 60)),
                               ms, arg(a, "--lang")))
        summarize(out, res)
    else:
        sys.exit(__doc__)
