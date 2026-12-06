"""Automatic quality check of a finished video. Run it on every export before telling the user it is done.

usage: python scripts/qc.py VIDEO [--plan PLAN.json] [--target -14] [--json OUT.json]

Checks (PASS / WARN / FAIL):
  format     resolution, frame rate, duration, has audio
  loudness   integrated loudness within +-1 LU of the target (-14 LUFS for YouTube/shorts), true peak <= -1 dBTP
  voice      sentences at an even level (phrase loudness spread <= 3.5 dB)
  black      black frames longer than 0.15 s (a missing clip or a gap between graphics)
  freeze     frozen picture longer than 3 s (a stuck graphic; a deliberate still is fine - say so)
  silence    audio silences longer than 1.5 s (a cut that dropped the voice)
  flash      1-6 frame glitches between scenes (always an assembly bug)
  captions   (with --plan) every caption starts within 0.2 s of its first spoken word
"""
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import arg, load, loudness, need, probe, save  # noqa: E402


def detect(video, vf=None, af=None):
    cmd = [need("ffmpeg"), "-hide_banner", "-i", video] + (["-vf", vf] if vf else ["-vn"]) + (["-af", af] if af else ["-an"]) + ["-f", "null", "-"]
    return subprocess.run(cmd, capture_output=True, text=True).stderr


def spans(text, start_key, end_key):
    a = [float(x) for x in re.findall(start_key + r"[:=]\s*(-?[\d.]+)", text)]
    b = [float(x) for x in re.findall(end_key + r"[:=]\s*(-?[\d.]+)", text)]
    return list(zip(a, b + [None] * (len(a) - len(b))))


def qc(video, plan_path=None, target=-14.0):
    res = []
    add = lambda name, status, msg: res.append({"check": name, "status": status, "detail": msg}) or print(f"{status:<5} {name:<9} {msg}")
    info = probe(video)
    v = info.get("video") or {}
    add("format", "PASS" if v and info.get("audio") else "FAIL",
        f"{v.get('w')}x{v.get('h')} @ {v.get('fps')} fps, {info['duration']:.1f}s, audio: {'yes' if info.get('audio') else 'NO'}")
    if info.get("audio"):
        l = loudness(video)
        ok = l["lufs"] is not None and abs(l["lufs"] - target) <= 1.0 and (l["peak"] or -99) <= -0.9
        add("loudness", "PASS" if ok else "WARN", f"{l['lufs']} LUFS (target {target}), true peak {l['peak']} dBTP, range {l['lra']} LU")
        try:
            import audio as audio_mod
            sp = audio_mod.spread(audio_mod.read(video))
            add("voice", "PASS" if sp <= 3.5 else "WARN", f"phrase loudness spread {sp:.1f} dB (even <= 2.5; above 3.5 some sentences "
                "are clearly louder or quieter: audio.py enhance levels them)")
        except Exception as ex:   # numpy missing etc.: skip, never break QC
            add("voice", "WARN", f"could not measure ({ex})")
        sil = [(a, b) for a, b in spans(detect(video, af="silencedetect=n=-45dB:d=1.5"), "silence_start", "silence_end")]
        add("silence", "PASS" if not sil else "WARN", f"{len(sil)} silences > 1.5 s" + (f": {[(round(a, 1), round(b or info['duration'], 1)) for a, b in sil[:6]]}" if sil else ""))
    blk = [(a, b) for a, b in spans(detect(video, vf="blackdetect=d=0.15:pic_th=0.97"), "black_start", "black_end") if not (a < 0.05)]
    add("black", "PASS" if not blk else "WARN", f"{len(blk)} black spans" + (f": {[(round(a, 2), round(b or 0, 2)) for a, b in blk[:6]]}" if blk else ""))
    frz = spans(detect(video, vf="freezedetect=n=0.002:d=3"), "lavfi.freezedetect.freeze_start", "lavfi.freezedetect.freeze_end")
    add("freeze", "PASS" if not frz else "WARN", f"{len(frz)} frozen spans > 3 s" + (f": {[(round(a, 1), round(b or 0, 1)) for a, b in frz[:6]]}" if frz else ""))
    import engine
    engine.FPS = int(round(v.get("fps") or 30))
    fl = engine.flash_frames(video)
    add("flash", "PASS" if not fl else "FAIL", "clean" if not fl else f"stray frames at (time, frames): {fl[:8]}")
    if plan_path:
        plan = load(plan_path); plan["_path"] = plan_path
        work = engine.plan_paths(plan)
        ass = os.path.join(work, "captions.ass")
        if os.path.exists(ass):
            ws = engine.words_of(plan)
            starts = sorted(w["s"] for w in ws)
            to_s = lambda t: (lambda h, m, s: int(h) * 3600 + int(m) * 60 + float(s))(*t.split(":"))
            evs = [to_s(l.split(",")[1]) for l in open(ass, encoding="utf-8") if l.startswith("Dialogue:")]
            import bisect
            off = []
            for t in evs:
                i = bisect.bisect_left(starts, t)
                near = min((abs(starts[j] - t) for j in (i - 1, i) if 0 <= j < len(starts)), default=9)
                off.append(near)
            badc = sum(1 for x in off if x > 0.2)
            add("captions", "PASS" if not badc else "WARN", f"{len(evs)} caption events, {badc} start more than 0.2 s away from a spoken word")
    worst = "FAIL" if any(r["status"] == "FAIL" for r in res) else "WARN" if any(r["status"] == "WARN" for r in res) else "PASS"
    print(f"QC: {worst}")
    return {"video": os.path.basename(video), "result": worst, "checks": res}


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    r = qc(a[0], arg(a, "--plan"), float(arg(a, "--target", -14)))
    if arg(a, "--json"):
        save(r, arg(a, "--json"))
    sys.exit(1 if r["result"] == "FAIL" else 0)
