"""Sound-effect library tools: find, trim, stretch-by-stitching, add, and duck music under a voice.

usage:
  python scripts/sfx.py list [--category whoosh] [--tag ui]        # what is in sfx/sfx_catalog.json
  python scripts/sfx.py path ID                                    # file of a sound id
  python scripts/sfx.py trim ID START DUR OUT.wav [--fade 0.04]    # take only a part of a sound
  python scripts/sfx.py fit ID DUR OUT.wav                         # exactly DUR seconds: trims a long sound,
                                                                   #   stitches a short one with crossfades
  python scripts/sfx.py stitch ID ID [ID ...] OUT.wav [--crossfade 0.08]   # join sounds into one longer sound
  python scripts/sfx.py add FILE --category pop --tags "ui,soft" --use "cards appearing" [--license CC0] [--source URL]
  python scripts/sfx.py import FOLDER [--license "mine"]           # the user's own sound pack (any folder name, any
                                                                   #   sub-folders): copied into user/sfx, kind guessed
                                                                   #   from the file / folder name; then describe each
  python scripts/sfx.py catalog                                    # re-measure durations / add files missing from the catalog

The user's own sounds live in user/sfx/ with their own user/sfx/sfx_catalog.json (git-ignored, so `git pull`
never touches them). Every command here sees built-in and user sounds together; a user sound with the same id wins.
  python scripts/sfx.py duck VOICE MUSIC OUT.wav [--music-db -20] [--duck-db 10]   # music bed that dips under speech

In edit_plan.json a beat's "sfx" entries are [ID, offset_or_keyword, volume] or
{"id": ID, "at": offset, "vol": 0.4, "trim": [start, dur], "fit": DUR}; the engine trims / fits on the fly.
"""
import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import AUDIO_EXT, SFX_CATALOG, SFX_DIR, USER_SFX_CATALOG, USER_SFX_DIR, arg, duration, load, need, save  # noqa: E402

KIND_WORDS = (   # guess a sound's category from its file / folder name (first match wins)
    ("whoosh", ("whoosh", "swoosh", "swish", "swipe", "woosh", "transition", "pass", "fly")),
    ("riser", ("riser", "rise", "build", "uplifter", "sweep")),
    ("impact", ("impact", "hit", "boom", "slam", "thud", "punch", "drop", "bass", "kick")),
    ("pop", ("pop", "bubble", "blip", "bloop")),
    ("click", ("click", "tap", "mouse", "key", "type", "typing", "keyboard", "tick")),
    ("ding", ("ding", "bell", "chime", "notify", "notification", "success", "correct", "coin")),
    ("glitch", ("glitch", "error", "wrong", "buzz", "static", "digital")),
    ("camera", ("camera", "shutter", "snap", "photo")),
)


def _builtin():
    return load(SFX_CATALOG) if os.path.exists(SFX_CATALOG) else {"version": 1, "sounds": []}


def _user():
    return load(USER_SFX_CATALOG) if os.path.exists(USER_SFX_CATALOG) else {"version": 1, "sounds": []}


def catalog():
    """built-in + the user's own sounds in one list (a user sound with the same id replaces the built-in one)."""
    cat = _builtin()
    user = _user()["sounds"]
    ids = {s["id"] for s in user}
    cat["sounds"] = [s for s in cat["sounds"] if s["id"] not in ids] + [dict(s, user=True) for s in user]
    return cat


def path_of(sid):
    for s in catalog()["sounds"]:
        if s["id"] == sid:
            return os.path.join(USER_SFX_DIR if s.get("user") else SFX_DIR, s["file"])
    for base in (USER_SFX_DIR, SFX_DIR):          # a relative file path also works
        p = os.path.join(base, sid)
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


def guess_kind(path):
    n = re.sub(r"[^a-z]", " ", path.lower())
    for k, words in KIND_WORDS:
        if any(w in n for w in words):
            return k
    return "misc"


def add(file, category, tags, use, lic="unknown", source="", quiet=False):
    """copy one sound into user/sfx/<category>/ and describe it in the user's catalog (never in the built-in one)."""
    cat = _user()
    sid = re.sub(r"[^a-z0-9_]", "_", os.path.splitext(os.path.basename(file))[0].lower()).strip("_") or "sound"
    known = {s["id"] for s in cat["sounds"] if s.get("source") != file}
    base, n = sid, 2
    while sid in known:                           # two packs with "whoosh.wav": whoosh, whoosh_2
        sid, n = f"{base}_{n}", n + 1
    dst_dir = os.path.join(USER_SFX_DIR, category); os.makedirs(dst_dir, exist_ok=True)
    dst = os.path.join(dst_dir, sid + os.path.splitext(file)[1].lower())
    shutil.copy(file, dst)
    cat["sounds"] = [s for s in cat["sounds"] if s["id"] != sid]
    cat["sounds"].append({"id": sid, "file": os.path.relpath(dst, USER_SFX_DIR).replace("\\", "/"), "category": category,
                          "duration": round(duration(dst), 3), "tags": [t.strip() for t in tags.split(",") if t.strip()],
                          "mood": "", "use": use, "avoid": "", "vol": 0.4, "license": lic, "source": source or file})
    os.makedirs(USER_SFX_DIR, exist_ok=True)
    save(cat, USER_SFX_CATALOG)
    if not quiet:
        print("added", sid, "->", dst)
    return sid


def import_folder(folder, lic="the user's own"):
    """every sound file in FOLDER (and its sub-folders) -> user/sfx, kind guessed from the file and folder names."""
    if not os.path.isdir(folder):
        sys.exit(f"!! not a folder: {folder}")
    n, done = 0, {s.get("source") for s in _user()["sounds"]}
    for root, _, files in os.walk(folder):
        for f in sorted(files):
            if not f.lower().endswith(AUDIO_EXT) or f.startswith("."):
                continue
            p = os.path.join(root, f)
            if p in done:                         # imported before: keep the description already written
                print(f"  (already imported) {os.path.relpath(p, folder)}")
                continue
            k = guess_kind(os.path.relpath(p, folder))
            sid = add(p, k, "user", "TODO: describe when to use (listen to it first)", lic, p, quiet=True)
            print(f"  {k:<8} {sid:<28} <- {os.path.relpath(p, folder)}")
            n += 1
    print(f"{n} sound(s) imported into {USER_SFX_DIR}")
    if n:
        print("Now listen to / look at each one and replace every 'TODO' in user/sfx/sfx_catalog.json with when to use it,")
        print("its mood and a volume, so they are chosen as carefully as the built-in sounds.")


def rebuild():
    cat = _builtin(); known = {s["file"] for s in cat["sounds"]}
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
    elif c == "import":
        import_folder(a[1], arg(a, "--license", "the user's own"))
    elif c == "catalog":
        rebuild()
    elif c == "duck":
        duck(a[1], a[2], a[3], float(arg(a, "--music-db", -20)), float(arg(a, "--duck-db", 10)))
    else:
        sys.exit(__doc__)
