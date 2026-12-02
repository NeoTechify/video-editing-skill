"""Health check: is everything this skill needs installed? Safe to run any time; changes nothing.

usage: python setup/check.py [--json] [--deep]
  --deep   also starts HyperFrames and Remotion once (slower; downloads them into the npm cache the first time)

Exit code 0 = ready, 1 = something required is missing (run: python setup/install.py --yes).
"""
import importlib.util
import json
import os
import platform
import re
import shutil
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def ver(cmd, pat=r"(\d+\.\d+(?:\.\d+)?)"):
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=180, shell=False)
        m = re.search(pat, (out.stdout or "") + (out.stderr or ""))
        return m.group(1) if m else ("ok" if out.returncode == 0 else None)
    except Exception:
        return None


def check(deep=False):
    rows = []
    add = lambda name, ok, version, need, note="": rows.append({"name": name, "ok": bool(ok), "version": version, "required": need, "note": note})
    py = sys.version.split()[0]
    add("python", sys.version_info >= (3, 9), py, True, "3.9 or newer")
    ff = shutil.which("ffmpeg")
    ffv = ver([ff, "-version"], r"ffmpeg version (\S+)") if ff else None
    add("ffmpeg", ff, ffv, True, "video/audio engine")
    add("ffprobe", shutil.which("ffprobe"), None, True)
    if ff:
        flt = subprocess.run([ff, "-hide_banner", "-filters"], capture_output=True, text=True).stdout
        add("ffmpeg libass (captions)", " subtitles " in flt or "subtitles" in flt, None, True, "burns captions; a 'full'/'gpl' build has it")
        add("ffmpeg zoompan/sidechain", "zoompan" in flt and "sidechaincompress" in flt, None, True)
    node = shutil.which("node")
    nv = ver([node, "--version"]) if node else None
    add("node", node and nv and int(nv.split(".")[0]) >= 18, nv, True, "18 or newer (HyperFrames, Remotion)")
    add("npm / npx", shutil.which("npm") and shutil.which("npx"), None, True)
    for mod, pip, need, note in (("numpy", "numpy", True, ""), ("PIL", "pillow", True, ""),
                                 ("faster_whisper", "faster-whisper", True, "Whisper speech-to-text (word timestamps)"),
                                 ("cv2", "opencv-python-headless", True, "face finding: face vs graphics in references, punch-ins, 9:16 reframing")):
        spec = importlib.util.find_spec(mod)
        add(f"python: {pip}", spec is not None, None, need, note)
    rem = os.path.isdir(os.path.join(ROOT, "templates", "remotion", "node_modules", "remotion"))
    add("remotion (template deps)", rem, None, False, "installed on first Remotion render if missing (npm install in templates/remotion)")
    if deep and shutil.which("npx"):
        hv = ver([shutil.which("npx"), "-y", "hyperframes@latest", "--version"])
        add("hyperframes", hv, hv, True, "HTML -> video renderer (npx hyperframes)")
        if rem:
            rv = ver([shutil.which("npx"), "remotion", "versions"], r"(\d+\.\d+\.\d+)")
            add("remotion cli", rv, rv, False)
    else:
        add("hyperframes", shutil.which("npx"), "via npx", True, "fetched by npx on first render (--deep to test now)")
    extra = os.path.join(ROOT, "assets", "fonts", "extra")
    add("extra fonts (Bangla/Hindi/...)", os.path.isdir(extra) and os.listdir(extra), None, False,
        "only for non-Latin captions: python setup/install.py --yes --fonts bengali")
    return rows


def main():
    deep = "--deep" in sys.argv
    rows = check(deep)
    if "--json" in sys.argv:
        print(json.dumps({"os": platform.system(), "rows": rows}, indent=1))
    else:
        print(f"system: {platform.system()} {platform.release()} ({platform.machine()})\n")
        for r in rows:
            mark = "OK  " if r["ok"] else ("MISS" if r["required"] else "opt ")
            print(f"[{mark}] {r['name']:<30} {r['version'] or '':<18} {r['note']}")
    missing = [r["name"] for r in rows if r["required"] and not r["ok"]]
    print("\nREADY" if not missing else f"\nMISSING (required): {', '.join(missing)}\n-> python setup/install.py --yes")
    sys.exit(1 if missing else 0)


if __name__ == "__main__":
    main()
