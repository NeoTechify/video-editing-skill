"""Project folder: create it, and scan what is inside.

usage:
  python scripts/project.py init PROJECT_DIR          # makes reference/ raw/ preview/ export/ (+ project.json)
  python scripts/project.py scan PROJECT_DIR          # lists every file with duration / size / fps / audio

PROJECT_DIR/
  reference/   videos whose style the user likes (optional). Learned into styles/<name>.json
  raw/         the footage to edit: talking head, screen recordings, b-roll, images, music, logo
  preview/     everything the agent makes while working (transcripts, plans, graphics, low-res previews)
  export/      finished videos only
  project.json what the agent knows: inventory, chosen style, platform, decisions (kept between sessions)
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import AUDIO_EXT, PROJECT_DIRS, VIDEO_EXT, load, probe, save  # noqa: E402

IMG_EXT = (".png", ".jpg", ".jpeg", ".webp", ".svg", ".gif")


def init(d):
    for sub in PROJECT_DIRS:
        os.makedirs(os.path.join(d, sub), exist_ok=True)
    pj = os.path.join(d, "project.json")
    if not os.path.exists(pj):
        save({"created": time.strftime("%Y-%m-%d"), "style": None, "platforms": ["youtube"], "preview": True,
              "inventory": {}, "notes": []}, pj)
    print(f"project ready: {d}")
    for sub in PROJECT_DIRS:
        print(f"  {sub}/")
    return d


def kind(f):
    f = f.lower()
    return "video" if f.endswith(VIDEO_EXT) else "audio" if f.endswith(AUDIO_EXT) else "image" if f.endswith(IMG_EXT) else "other"


def scan(d):
    init(d)
    inv = {}
    for sub in PROJECT_DIRS[:2] + PROJECT_DIRS[3:]:
        items = []
        for root, _, files in os.walk(os.path.join(d, sub)):
            for f in sorted(files):
                p = os.path.join(root, f); k = kind(f)
                if f.startswith("."):
                    continue
                it = {"file": os.path.relpath(p, d).replace("\\", "/"), "kind": k, "mb": round(os.path.getsize(p) / 1e6, 1)}
                if k in ("video", "audio"):
                    pr = probe(p)
                    it["duration"] = round(pr.get("duration", 0), 2)
                    if pr.get("video"): it.update(w=pr["video"]["w"], h=pr["video"]["h"], fps=pr["video"]["fps"])
                    it["audio"] = bool(pr.get("audio"))
                items.append(it)
        inv[sub] = items
    pj = os.path.join(d, "project.json"); pdata = load(pj); pdata["inventory"] = inv; pdata["scanned"] = time.strftime("%Y-%m-%d %H:%M")
    save(pdata, pj)
    for sub, items in inv.items():
        print(f"\n{sub}/ ({len(items)})")
        for it in items:
            extra = f"{it.get('duration', '')}s {it.get('w', '')}x{it.get('h', '')} {it.get('fps', '')}fps audio={it.get('audio', '')}" if it["kind"] == "video" else ""
            print(f"  {it['kind']:<6} {it['file']:<50} {it['mb']:>7} MB  {extra}")
    if not inv.get("raw"):
        print("\n!! raw/ is empty: put the footage to edit there.")
    return inv


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 2:
        sys.exit(__doc__)
    {"init": init, "scan": scan}.get(a[0], lambda _: sys.exit(__doc__))(a[1])
