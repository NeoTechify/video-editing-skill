"""Voice-only (faceless) input: turn an audio file into a background video, so the whole pipeline
(rough cut, voice, graphics, captions, sound, 9:16, QC) works exactly as it does for camera footage.

usage: python scripts/audio_to_video.py AUDIO OUT.mp4 [--style clean-white] [--size 1920x1080] [--fps 30]
                                        [--image BG.png] [--still]

AUDIO     mp3 / wav / m4a / aac / ogg / flac, or a video whose picture you do not want (only its sound is used).
--style   colours come from this style profile (user/styles/ first, then styles/); default: the user's
          default style from user/preferences.json, else clean-white.
--image   use your own background image instead (brand background, blurred thumbnail ...); it slowly drifts.
--still   no movement at all in the background.

The background is a soft, slowly moving gradient in the style's colours: the "empty stage" that every
graphic sits on. In edit_plan.json set "faceless": true (see knowledge/voice-only-videos.md).
"""
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import arg, need, probe  # noqa: E402
import prefs as prefs_mod  # noqa: E402

THEME_BG = {"white": ("#FFFFFF", "#E8F4FB"), "dark": ("#0E0E10", "#1E1B22"), "cream": ("#F4EFE6", "#E9E0CF")}


def colours(style):
    name = style or prefs_mod.load_prefs().get("default_style") or "clean-white"
    p = prefs_mod.find_style(name)
    st = json.load(open(p, encoding="utf-8")) if p else {}
    v = st.get("vars", {})
    c0, c1 = THEME_BG.get(st.get("theme", "white"), THEME_BG["white"])
    return v.get("--bg", c0), v.get("--bg2", c1)


def ff_col(h):
    h = h.strip().lstrip("#")
    return "0x" + (h[:6] if len(h) >= 6 else "FFFFFF")


def make(audio, out, style=None, size="1920x1080", fps=30, image=None, still=False):
    info = probe(audio)
    if not info.get("audio"):
        sys.exit(f"!! no sound found in {audio}")
    D = info["duration"]
    W, H = (int(x) for x in size.lower().split("x"))
    if image:
        z = "1" if still else "1.04+0.03*sin(2*PI*on/(30*{f}))".format(f=fps)
        vin = ["-loop", "1", "-framerate", str(fps), "-i", image]
        vf = (f"[0:v]scale={W * 2}:{H * 2}:force_original_aspect_ratio=increase,crop={W * 2}:{H * 2},"
              f"zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={W}x{H}:fps={fps},format=yuv420p[v]")
    else:
        c0, c1 = colours(style)
        speed = 0 if still else 0.004
        vin = ["-f", "lavfi", "-i", f"gradients=s={W}x{H}:r={fps}:c0={ff_col(c0)}:c1={ff_col(c1)}:n=2:speed={speed}:d={D + 1:.2f}"]
        vf = "[0:v]format=yuv420p[v]"
    cmd = [need("ffmpeg"), "-v", "error", "-y"] + vin + ["-i", audio, "-filter_complex", vf, "-map", "[v]", "-map", "1:a",
           "-t", f"{D:.3f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-r", str(fps),
           "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", out]
    r = subprocess.run(cmd)
    if r.returncode and not image:          # very old ffmpeg without the gradients source: plain colour
        c0, _ = colours(style)
        cmd[cmd.index("-f") + 3] = f"color=c={ff_col(c0)}:s={W}x{H}:r={fps}:d={D + 1:.2f}"
        r = subprocess.run(cmd)
    if r.returncode:
        sys.exit("!! ffmpeg failed")
    print(f"voice-only source {W}x{H} {D:.1f}s -> {out}  (set \"faceless\": true in the plan)")
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 2:
        sys.exit(__doc__)
    make(a[0], a[1], arg(a, "--style"), arg(a, "--size", "1920x1080"), int(arg(a, "--fps", 30)), arg(a, "--image"), "--still" in a)
