"""Project folder: create it, and scan what is inside. Folder names are free.

usage:
  python scripts/project.py init PROJECT_DIR          # makes the missing ones of reference/ raw/ preview/ export/
  python scripts/project.py scan PROJECT_DIR          # finds every folder by its meaning, lists every file

The user may name folders any way they like: "References", "ref", "Raw Footage", "Prev", "Output", "Final",
"Sound Effects", "SFX", "Music"... `scan` maps each sub-folder to its role (scripts/common.py FOLDER_ROLES) and
saves the map in project.json -> "folders". Always use the paths from that map, never assume "raw/" exists.
A folder it cannot place is listed as UNSURE: look at what is inside and decide (or ask the user).
Only roles that have no folder at all are created, with the default names below; nothing is renamed or moved.

PROJECT_DIR/
  reference/   videos whose style the user likes (optional). Learned into user/styles/<name>.json
  raw/         the footage to edit: talking head, screen recordings, b-roll, images, music, logo
  preview/     everything the agent makes while working (transcripts, plans, graphics, low-res previews)
  export/      finished videos only
  (sfx/)       optional: the user's own sound effects -> python scripts/sfx.py import PROJECT/<that folder>
  (music/)     optional: background music the user wants to use
  project.json what the agent knows: folder map, inventory, chosen style, platform, decisions (kept between sessions)
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import AUDIO_EXT, PROJECT_DIRS, VIDEO_EXT, load, probe, role_of, save  # noqa: E402

IMG_EXT = (".png", ".jpg", ".jpeg", ".webp", ".svg", ".gif")
ROLE_ORDER = ("reference", "raw", "sfx", "music", "preview", "export")


def find_folders(d):
    """{role: [folder name, ...]} for the sub-folders that exist, plus the names it could not place."""
    found, unsure = {}, []
    if os.path.isdir(d):
        for name in sorted(os.listdir(d)):
            if name.startswith(".") or not os.path.isdir(os.path.join(d, name)):
                continue
            role = role_of(name)
            if role:
                found.setdefault(role, []).append(name)
            else:
                unsure.append(name)
    return found, unsure


def init(d):
    os.makedirs(d, exist_ok=True)
    found, _ = find_folders(d)
    for sub in PROJECT_DIRS:                      # create only the roles that have no folder yet
        if sub not in found:
            os.makedirs(os.path.join(d, sub), exist_ok=True)
            found[sub] = [sub]
    pj = os.path.join(d, "project.json")
    if not os.path.exists(pj):
        save({"created": time.strftime("%Y-%m-%d"), "style": None, "platforms": ["youtube"], "preview": True,
              "folders": {}, "inventory": {}, "notes": []}, pj)
    print(f"project ready: {d}")
    for role in ROLE_ORDER:
        for name in found.get(role, []):
            print(f"  {role:<9} -> {name}/")
    return d


def kind(f):
    f = f.lower()
    return "video" if f.endswith(VIDEO_EXT) else "audio" if f.endswith(AUDIO_EXT) else "image" if f.endswith(IMG_EXT) else "other"


def list_files(d, rel_root):
    items = []
    for root, _, files in os.walk(d):
        for f in sorted(files):
            if f.startswith("."):
                continue
            p = os.path.join(root, f); k = kind(f)
            it = {"file": os.path.relpath(p, rel_root).replace("\\", "/"), "kind": k, "mb": round(os.path.getsize(p) / 1e6, 1)}
            if k in ("video", "audio"):
                pr = probe(p)
                it["duration"] = round(pr.get("duration", 0), 2)
                if pr.get("video"):
                    it.update(w=pr["video"]["w"], h=pr["video"]["h"], fps=pr["video"]["fps"])
                it["audio"] = bool(pr.get("audio"))
            items.append(it)
    return items


def scan(d):
    init(d)
    found, unsure = find_folders(d)
    folders = {role: [n.replace("\\", "/") for n in names] for role, names in found.items()}
    inv = {}
    for role in ROLE_ORDER:
        if role == "preview":                     # our own working files: not part of the inventory
            continue
        items = []
        for name in folders.get(role, []):
            items += list_files(os.path.join(d, name), d)
        if items or role in PROJECT_DIRS:
            inv[role] = items
    for name in unsure:
        inv["unsure:" + name] = list_files(os.path.join(d, name), d)
    loose = [f for f in sorted(os.listdir(d)) if os.path.isfile(os.path.join(d, f)) and kind(f) in ("video", "audio", "image")]
    if loose:
        inv["loose"] = [{"file": f, "kind": kind(f), "mb": round(os.path.getsize(os.path.join(d, f)) / 1e6, 1)} for f in loose]

    pj = os.path.join(d, "project.json"); pdata = load(pj)
    pdata["folders"] = {role: folders[role][0] for role in folders}         # main folder per role
    pdata["folders_all"] = folders
    pdata["folders_unsure"] = unsure
    pdata["inventory"] = inv; pdata["scanned"] = time.strftime("%Y-%m-%d %H:%M")
    save(pdata, pj)

    print("\nfolder map (use these paths, not the default names):")
    for role in ROLE_ORDER:
        for name in folders.get(role, []):
            print(f"  {role:<9} -> {name}/")
    for name in unsure:
        print(f"  UNSURE    -> {name}/   (look inside and decide its role, or ask the user)")
    for sec, items in inv.items():
        print(f"\n{sec} ({len(items)})")
        for it in items:
            extra = f"{it.get('duration', '')}s {it.get('w', '')}x{it.get('h', '')} {it.get('fps', '')}fps audio={it.get('audio', '')}" if it["kind"] == "video" and "duration" in it else ""
            print(f"  {it['kind']:<6} {it['file']:<50} {it['mb']:>7} MB  {extra}")
    if loose:
        print("\n!! files lying directly in the project folder (listed as 'loose'): decide which are footage and which are references.")
    if folders.get("sfx"):
        print(f"\nthe user's own sound effects found in {folders['sfx'][0]}/: make them usable with")
        print(f"   python scripts/sfx.py import \"{os.path.join(d, folders['sfx'][0])}\"   (then describe each new sound)")
    if not inv.get("raw") and not loose:
        print(f"\n!! no footage found: put the video to edit in {folders.get('raw', ['raw'])[0]}/.")
    return inv


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 2:
        sys.exit(__doc__)
    {"init": init, "scan": scan}.get(a[0], lambda _: sys.exit(__doc__))(a[1])
