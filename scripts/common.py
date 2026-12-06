"""Shared helpers for every script in this skill. Standard library only (numpy / PIL are imported where needed)."""
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
SFX_DIR = os.path.join(ROOT, "sfx")
SFX_CATALOG = os.path.join(SFX_DIR, "sfx_catalog.json")
STYLES_DIR = os.path.join(ROOT, "styles")
FONTS_DIR = os.path.join(ROOT, "assets", "fonts")
ICONS_DIR = os.path.join(ROOT, "assets", "icons")
HF_TEMPLATE = os.path.join(ROOT, "templates", "hyperframes", "scene")
REMOTION_TEMPLATE = os.path.join(ROOT, "templates", "remotion")
PROJECT_DIRS = ("reference", "raw", "preview", "export")
USER_DIR = os.path.join(ROOT, "user")                    # this user's own data (git-ignored, survives git pull)
USER_SFX_DIR = os.path.join(USER_DIR, "sfx")             # sound effects the user added (their own packs)
USER_SFX_CATALOG = os.path.join(USER_SFX_DIR, "sfx_catalog.json")

# Folder names are free: people write "references", "Ref", "Raw Footage", "output", "Sound Effects", "SFX"...
# role_of() maps any such name to its role. Checked in this order; first match wins.
FOLDER_ROLES = (
    ("reference", ("reference", "references", "ref", "refs", "style", "styles", "inspiration", "inspo", "example",
                   "examples", "sample", "samples", "like", "liked", "copy")),
    ("sfx", ("sfx", "soundeffect", "soundeffects", "sound", "sounds", "soundfx", "fx", "audiofx", "effects", "whoosh")),
    ("music", ("music", "bgm", "backgroundmusic", "song", "songs", "track", "tracks", "beat", "beats")),
    ("export", ("export", "exports", "output", "outputs", "out", "final", "finals", "render", "renders", "rendered",
                "done", "finished", "deliver", "delivery", "result", "results", "edited")),
    ("preview", ("preview", "previews", "prev", "work", "working", "temp", "tmp", "draft", "drafts", "cache", "wip")),
    ("raw", ("raw", "raws", "footage", "footages", "input", "inputs", "source", "sources", "src", "video", "videos",
             "clip", "clips", "recording", "recordings", "rec", "camera", "cam", "original", "originals", "unedited",
             "rawfootage", "rawvideo", "rawvideos", "media", "assets", "broll")),
)


def role_of(name):
    """the role of a project sub-folder from its name, whatever the user called it; None if it is not clear."""
    n = re.sub(r"[^a-z0-9]", "", name.lower())
    if not n:
        return None
    for role, words in FOLDER_ROLES:                     # exact match first ("raw", "Sound Effects", "out")
        if n in words:
            return role
    for role, words in FOLDER_ROLES:                     # then a name that starts or ends with a keyword
        for w in words:                                  #   ("rawfootage2", "myreferences", "final_export")
            if len(w) >= 3 and (n.startswith(w) or n.endswith(w)):
                return role
    return None
for _s in (sys.stdout, sys.stderr):      # Bangla / Hindi / emoji text must print on a Windows console too
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
VIDEO_EXT =(".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v", ".mts")
AUDIO_EXT = (".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg")


def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def save(obj, p):
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    return p


def norm(w):
    """lower-case letters and digits only (any script, so Bangla / Hindi words still compare)."""
    return re.sub(r"[\W_]+", "", str(w).lower())


def need(tool):
    """path of an executable or a clear error that tells the agent to run setup."""
    p = shutil.which(tool)
    if not p:
        sys.exit(f"!! '{tool}' not found. Run: python setup/check.py  (then setup/install.py for what is missing)")
    return p


def run(cmd, **kw):
    kw.setdefault("check", True)
    return subprocess.run(cmd, **kw)


def ffmpeg(*args, quiet=True):
    return run([need("ffmpeg"), "-hide_banner"] + (["-v", "error"] if quiet else []) + ["-y"] + [str(a) for a in args])


def probe(path):
    """duration, size, fps, audio of a media file."""
    r = subprocess.run([need("ffprobe"), "-v", "error", "-show_entries",
                        "format=duration:stream=codec_type,width,height,r_frame_rate,sample_rate,channels",
                        "-of", "json", path], capture_output=True, text=True)
    if r.returncode:
        return {"path": path, "error": r.stderr.strip()[:200]}
    j = json.loads(r.stdout or "{}")
    out = {"path": path, "duration": float(j.get("format", {}).get("duration", 0) or 0), "video": None, "audio": None}
    for s in j.get("streams", []):
        if s.get("codec_type") == "video" and not out["video"]:
            num, _, den = (s.get("r_frame_rate") or "0/1").partition("/")
            fps = float(num) / float(den or 1) if float(den or 1) else 0
            out["video"] = {"w": s.get("width"), "h": s.get("height"), "fps": round(fps, 3)}
        if s.get("codec_type") == "audio" and not out["audio"]:
            out["audio"] = {"rate": int(s.get("sample_rate") or 0), "channels": s.get("channels")}
    return out


def duration(path):
    return probe(path).get("duration", 0.0)


def loudness(path):
    """integrated loudness (LUFS), loudness range (LU), true peak (dBTP)."""
    e = subprocess.run([need("ffmpeg"), "-hide_banner", "-i", path, "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    s = e[e.rindex("Summary:"):] if "Summary:" in e else ""
    g = lambda k: float(re.search(k + r":\s+(-?[\d.]+|-inf)", s).group(1).replace("-inf", "-99")) if re.search(k + r":\s+", s) else None
    return {"lufs": g("I"), "lra": g("LRA"), "peak": g("Peak")}


def words(transcript, fixes=None):
    """flat word list [{w, s, e}] from a transcript json written by transcribe.py."""
    tr = load(transcript) if isinstance(transcript, str) else transcript
    ws = [dict(w) for s in tr["segments"] for w in s["words"]]
    for w in ws:
        for a, b in (fixes or {}).items():
            if norm(w["w"]) == norm(a):
                w["w"] = re.sub(re.escape(a), b, w["w"], flags=re.I)
    return ws


def filter_script_args(path):
    """ffmpeg 7+ reads a filter graph from a file with -/filter_complex; older builds use -filter_complex_script."""
    v = subprocess.run([need("ffmpeg"), "-version"], capture_output=True, text=True).stdout
    m = re.match(r"ffmpeg version (?:n)?(\d+)\.", v)
    if m and int(m.group(1)) < 7:
        return ["-filter_complex_script", path]
    return ["-/filter_complex", path]


def config():
    """user config (config.json at the repo root, else config.example.json)."""
    for name in ("config.json", "config.example.json"):
        p = os.path.join(ROOT, name)
        if os.path.exists(p):
            return load(p)
    return {}


def arg(a, flag, default=None):
    return a[a.index(flag) + 1] if flag in a and a.index(flag) + 1 < len(a) else default
