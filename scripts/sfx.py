"""Sound-effect library tools: find, trim, stretch-by-stitching, add, and duck music under a voice.

usage:
  python scripts/sfx.py list [--category whoosh] [--tag ui]        # what is in sfx/sfx_catalog.json
  python scripts/sfx.py path ID                                    # file of a sound id
  python scripts/sfx.py trim ID START DUR OUT.wav [--fade 0.04]    # take only a part of a sound
  python scripts/sfx.py fit ID DUR OUT.wav                         # exactly DUR seconds: trims a long sound,
                                                                   #   stitches a short one with crossfades
  python scripts/sfx.py stitch ID ID [ID ...] OUT.wav [--crossfade 0.08]   # join sounds into one longer sound
  python scripts/sfx.py add FILE --category pop --tags "ui,soft" --use "cards appearing" [--license CC0] [--source URL]
  python scripts/sfx.py catalog                                    # re-measure durations / add files missing from the catalog
  python scripts/sfx.py duck VOICE MUSIC OUT.wav [--music-db -20] [--duck-db 10]   # music bed that dips under speech

In edit_plan.json a beat's "sfx" entries are [ID, offset_or_keyword, volume] or
{"id": ID, "at": offset, "vol": 0.4, "trim": [start, dur], "fit": DUR}; the engine trims / fits on the fly.
"""
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import AUDIO_EXT, SFX_CATALOG, SFX_DIR, arg, duration, load, need, save  # noqa: E402


def catalog():
    return load(SFX_CATALOG) if os.path.exists(SFX_CATALOG) else {"version": 1, "sounds": []}


def path_of(sid):
    for s in catalog()["sounds"]:
        if s["id"] == sid:
            return os.path.join(SFX_DIR, s["file"])
    p = os.path.join(SFX_DIR, sid)               # a relative file path also works
    if os.path.exists(p):
        return p
    sys.exit(f"!! unknown sound '{sid}'. See: python scripts/sfx.py list")


def cmd_list(category=None, tag=None):
    for s in catalog()["sounds"]:
        if category and s.get("category") != category:
            continue
        if tag and tag not in s.get("tags", []):
            continue
        print(f"{s['id']:<22} {s.get('category', ''):<13} {s.get('duration', 0):5.2f}s  {', '.join(s.get('tags', []))[:40]:<40}  {s.get('use', '')}")


def trim(sid, start, dur, out, fade=0.04):
    src = path_of(sid)
    dur = float(dur)
    subprocess.run([need("ffmpeg"), "-v", "error", "-y", "-ss", str(start), "-t", str(dur), "-i", src, "-af",
                    f"afade=t=in:d=0.005,afade=t=out:st={max(0, dur - fade):.3f}:d={fade}", "-ar", "48000", "-ac", "2", out], check=True)
    print(f"{sid} [{start}+{dur}s] -> {out}")
    return out


def stitch(ids, out, xf=0.08):
    srcs = [path_of(i) for i in ids]
    if len(srcs) == 1:
        shutil.copy(srcs[0], out); return out
    ins, fc, last = [], [], "0:a"
    for s in srcs:
        ins += ["-i", s]
    for k in range(1, len(srcs)):
        lab = f"x{k}"
        fc.append(f"[{last}][{k}:a]acrossfade=d={xf}:c1=tri:c2=tri[{lab}]")
        last = lab
    subprocess.run([need("ffmpeg"), "-v", "error", "-y"] + ins + ["-filter_complex", ";".join(fc), "-map", f"[{last}]",
                                                                  "-ar", "48000", "-ac", "2", out], check=True)
    print(f"stitched {len(srcs)} sounds -> {out} ({duration(out):.2f}s)")
    return out


def fit(sid, dur, out):
    """make a sound exactly `dur` seconds long: trim with a fade, or repeat it with crossfades."""
    dur = float(dur); src = path_of(sid); d0 = duration(src)
    if d0 >= dur:
        return trim(sid, 0, dur, out, fade=min(0.15, dur / 4))
    xf = min(0.1, d0 / 4)
    n = 1
    while n * d0 - (n - 1) * xf < dur:
        n += 1
    tmp = out + ".tmp.wav"
    stitch([sid] * n, tmp, xf)
    subprocess.run([need("ffmpeg"), "-v", "error", "-y", "-i", tmp, "-t", str(dur), "-af",
                    f"afade=t=out:st={max(0, dur - 0.15):.3f}:d=0.15", out], check=True)
    os.remove(tmp)
    print(f"{sid} fitted to {dur}s -> {out}")
    return out


def add(file, category, tags, use, lic="unknown", source=""):
    cat = catalog()
    sid = os.path.splitext(os.path.basename(file))[0].lower().replace(" ", "_").replace("-", "_")
    dst_dir = os.path.join(SFX_DIR, category); os.makedirs(dst_dir, exist_ok=True)
    dst = os.path.join(dst_dir, os.path.basename(file).replace(" ", "_"))
    shutil.copy(file, dst)
    cat["sounds"] = [s for s in cat["sounds"] if s["id"] != sid]
    cat["sounds"].append({"id": sid, "file": os.path.relpath(dst, SFX_DIR).replace("\\", "/"), "category": category,
                          "duration": round(duration(dst), 3), "tags": [t.strip() for t in tags.split(",") if t.strip()],
                          "mood": "", "use": use, "avoid": "", "vol": 0.4, "license": lic, "source": source})
    save(cat, SFX_CATALOG)
    print("added", sid, "->", dst)


def rebuild():
    cat = catalog(); known = {s["file"] for s in cat["sounds"]}
    for s in cat["sounds"]:
        p = os.path.join(SFX_DIR, s["file"])
        if os.path.exists(p):
            s["duration"] = round(duration(p), 3)
        else:
            print("!! missing file:", s["file"])
    for d, _, fs in os.walk(SFX_DIR):
        for f in fs:
            rel = os.path.relpath(os.path.join(d, f), SFX_DIR).replace("\\", "/")
            if f.lower().endswith(AUDIO_EXT) and rel not in known:
                sid = os.path.splitext(f)[0].lower()
                cat["sounds"].append({"id": sid, "file": rel, "category": rel.split("/")[0], "duration": round(duration(os.path.join(d, f)), 3),
                                      "tags": [], "mood": "", "use": "TODO: describe when to use", "avoid": "", "vol": 0.4,
                                      "license": "unknown", "source": ""})
                print("new (describe it in the catalog):", rel)
    save(cat, SFX_CATALOG)
    print(f"catalog: {len(cat['sounds'])} sounds -> {SFX_CATALOG}")


def duck(voice, music, out, music_db=-20.0, duck_db=10.0):
    """music bed under a voice: music set to music_db, then pushed down ~duck_db while someone speaks."""
    ratio = max(2, min(20, duck_db))
    D = duration(voice)
    fc = (f"[1:a]aloop=loop=-1:size=2e9,atrim=0:{D:.3f},volume={music_db}dB,afade=t=in:d=1.5,afade=t=out:st={max(0, D - 2.5):.3f}:d=2.5[m];"
          f"[0:a]asplit=2[v][sc];[m][sc]sidechaincompress=threshold=0.02:ratio={ratio}:attack=40:release=450:makeup=1[md];"
          f"[v][md]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.95:level=disabled[a]")
    subprocess.run([need("ffmpeg"), "-v", "error", "-y", "-i", voice, "-i", music, "-filter_complex", fc, "-map", "[a]",
                    "-ar", "48000", "-c:a", "pcm_s24le", out], check=True)
    print("voice + ducked music ->", out)


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    c = a[0]
    if c == "list":
        cmd_list(arg(a, "--category"), arg(a, "--tag"))
    elif c == "path":
        print(path_of(a[1]))
    elif c == "trim":
        trim(a[1], a[2], a[3], a[4], float(arg(a, "--fade", 0.04)))
    elif c == "fit":
        fit(a[1], a[2], a[3])
    elif c == "stitch":
        pos = [x for i, x in enumerate(a[1:], 1) if not x.startswith("--") and a[i - 1] != "--crossfade"]
        stitch(pos[:-1], pos[-1], float(arg(a, "--crossfade", 0.08)))
    elif c == "add":
        add(a[1], arg(a, "--category", "misc"), arg(a, "--tags", ""), arg(a, "--use", ""), arg(a, "--license", "unknown"), arg(a, "--source", ""))
    elif c == "catalog":
        rebuild()
    elif c == "duck":
        duck(a[1], a[2], a[3], float(arg(a, "--music-db", -20)), float(arg(a, "--duck-db", 10)))
    else:
        sys.exit(__doc__)
