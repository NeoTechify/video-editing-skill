"""Find the face, and turn a 16:9 edit into 9:16 (Shorts / Reels / TikTok) or 1:1 with the face kept in frame.

usage:
  python scripts/reframe.py face   VIDEO [--samples 40]              # prints {"x": 0.47, "y": 0.31} for edit_plan.json "face"
  python scripts/reframe.py track  VIDEO OUT.json [--every 0.5]      # face centre over time (for a moving speaker)
  python scripts/reframe.py vertical VIDEO OUT.mp4 [--plan PLAN.json] [--aspect 9:16] [--face 0.5,0.4] [--track]

vertical:
  * speaker shots are cropped around the face (fixed point from --face / plan "face", or --track = follows the face
    with a calm "camera operator": it only moves when the face leaves a dead zone, then eases over 0.5 s)
  * with --plan, every full-screen graphic is NOT cropped (it would cut text): it is scaled to the full width and
    centred on a blurred, enlarged copy of itself, so nothing is lost
  * with --plan, captions are re-made for the tall frame (bigger, inside the safe zone, above the app's buttons);
    give it the caption-free edit: `engine.py assemble PLAN --no-captions` -> WORK/final_nocaptions.mp4
Safe zone (knowledge/formats-and-safe-zones.md): keep text between 12% and 75% of the height, 6% side margins.
"""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import arg, load, need, probe, save  # noqa: E402


def _frames(video, every=None, samples=40):
    import numpy as np
    info = probe(video); D = info["duration"]; W, H = info["video"]["w"], info["video"]["h"]
    times = [D * (i + 0.5) / samples for i in range(samples)] if not every else [i * every for i in range(int(D / every))]
    sw = 480; sh = int(H * sw / W) // 2 * 2
    for t in times:
        raw = subprocess.run([need("ffmpeg"), "-v", "error", "-ss", f"{t:.3f}", "-i", video, "-frames:v", "1", "-vf", f"scale={sw}:{sh}",
                              "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
        if len(raw) == sw * sh:
            yield t, np.frombuffer(raw, np.uint8).reshape(sh, sw), sw, sh


def detect(gray):
    import cv2
    casc = cv2.CascadeClassifier(os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_default.xml"))
    f = casc.detectMultiScale(gray, 1.1, 5, minSize=(24, 24))
    if len(f) == 0:
        return None
    x, y, w, h = max(f, key=lambda r: r[2] * r[3])
    return x + w / 2, y + h * 0.45, w


def face(video, samples=40):
    try:
        import cv2  # noqa: F401
    except ImportError:
        sys.exit("!! needs OpenCV: pip install opencv-python-headless   (or look at a frame and set the face by eye)")
    import numpy as np
    pts = []
    for _, g, sw, sh in _frames(video, samples=samples):
        d = detect(g)
        if d: pts.append((d[0] / sw, d[1] / sh))
    if not pts:
        print("no face found: the video may be a screen recording. Use {\"x\": 0.5, \"y\": 0.4}"); return None
    x, y = float(np.median([p[0] for p in pts])), float(np.median([p[1] for p in pts]))
    r = {"x": round(x, 3), "y": round(y, 3), "found_in": f"{len(pts)}/{samples} frames"}
    print(r)
    return r


def track(video, out, every=0.5):
    import numpy as np
    pts = []
    for t, g, sw, sh in _frames(video, every=every):
        d = detect(g)
        pts.append([t, d[0] / sw if d else None, d[1] / sh if d else None])
    xs = [p[1] for p in pts]
    last = next((x for x in xs if x is not None), 0.5)
    for p in pts:          # hold the last known position through missed detections
        if p[1] is None: p[1], p[2] = last, 0.4
        last = p[1]
    k = 5; arr = np.array([p[1] for p in pts])
    sm = [float(np.median(arr[max(0, i - k):i + k + 1])) for i in range(len(arr))]
    save({"every": every, "points": [[round(p[0], 2), round(x, 3)] for p, x in zip(pts, sm)]}, out)
    print(f"face track: {len(pts)} points -> {out}")
    return out


def camera_moves(points, crop_w_frac, dead=0.08, ease=0.5):
    """calm virtual camera: hold position until the face drifts more than `dead` (fraction of frame) from it."""
    moves, cur = [], None
    for t, x in points:
        target = min(max(x - crop_w_frac / 2, 0), 1 - crop_w_frac)
        if cur is None or abs(target - cur) > dead:
            moves.append((t, target)); cur = target
    return moves, ease


def vertical_captions(plan_path, out_ass, W, H):
    """re-make the plan's captions for a tall frame (bigger, higher, narrower lines)."""
    import engine
    plan = load(plan_path); plan["_path"] = plan_path
    cap = engine.caption_cfg(plan)
    plan["captions"] = dict(cap, max_words=3, max_chars=18)
    work = engine.plan_paths(plan)
    keep = os.path.join(work, "captions.ass")
    old = open(keep, encoding="utf-8").read() if os.path.exists(keep) else None
    path = engine.cmd_captions(plan)
    txt = open(path, encoding="utf-8").read()
    if old is not None:      # leave the 16:9 captions untouched
        open(keep, "w", encoding="utf-8").write(old)
    size = int(cap.get("size", 72) * 1.15)
    txt = txt.replace("PlayResX: 1920", f"PlayResX: {W}").replace("PlayResY: 1080", f"PlayResY: {H}")
    lines = txt.split("\n")
    for i, l in enumerate(lines):
        if l.startswith("Style: Cap,"):
            f = l.split(",")
            f[2] = str(size); f[19] = "60"; f[20] = "60"; f[21] = str(int(H * 0.30))   # above the app UI
            lines[i] = ",".join(f)
    open(out_ass, "w", encoding="utf-8").write("\n".join(lines))
    return out_ass, work


def vertical(video, out, plan_path=None, aspect="9:16", face_xy=None, do_track=False):
    info = probe(video)
    if not info.get("video"):
        sys.exit(f"!! cannot read video: {video} {info.get('error', '')}")
    W, H = info["video"]["w"], info["video"]["h"]; D = info["duration"]
    a, b = (int(x) for x in aspect.split(":"))
    OW, OH = (1080, 1920) if (a, b) == (9, 16) else (1080, 1080) if a == b else (1080, int(1080 * b / a) // 2 * 2)
    cw = int(H * OW / OH) // 2 * 2; cw = min(cw, W)
    plan = load(plan_path) if plan_path else {}
    fx = face_xy or plan.get("face") or {"x": 0.5, "y": 0.4}
    fx = fx if isinstance(fx, dict) else {"x": fx[0], "y": fx[1]}
    cmds = None
    if do_track:
        tr = load(track(video, os.path.splitext(out)[0] + "_track.json"))
        moves, ease = camera_moves(tr["points"], cw / W)
        cmds = os.path.splitext(out)[0] + "_camera.cmd"
        with open(cmds, "w") as f:
            prev = None
            for t, x in moves:
                px = int(x * W)
                if prev is None:
                    f.write(f"0.0 crop x {px};\n")
                else:   # ease over `ease` seconds in 5 steps
                    for k in range(1, 6):
                        u = k / 5; u = u * u * (3 - 2 * u)
                        f.write(f"{t + ease * k / 5:.2f} crop x {int(prev + (px - prev) * u)};\n")
                prev = px
        crop = f"sendcmd=f='{os.path.basename(cmds)}',crop={cw}:{H}:0:0"
    else:
        x0 = int(min(max(fx["x"] * W - cw / 2, 0), W - cw))
        crop = f"crop={cw}:{H}:{x0}:0"
    fc = [f"[0:v]{crop},scale={OW}:{OH},setsar=1[face]"]
    last = "face"
    if plan:
        import engine
        full = [(float(b_["t"]), float(b_["t"]) + float(b_["dur"])) for b_ in plan.get("beats", []) if engine.is_full(b_) or b_["type"] in ("split", "pip")]   # whole layout fitted, never cropped
        if full:
            en = "+".join(f"between(t,{s:.3f},{e:.3f})" for s, e in full)
            fh = int(OW * H / W) // 2 * 2
            fc += ["[0:v]split=2[g1][g2]",
                   f"[g1]scale={OW}:{OH}:force_original_aspect_ratio=increase,crop={OW}:{OH},boxblur=30:3,eq=brightness=-0.08[blur]",
                   f"[g2]scale={OW}:{fh}[fit]",
                   "[blur][fit]overlay=0:(H-h)/2[gfx]",
                   f"[{last}][gfx]overlay=0:0:enable='{en}'[mix]"]
            last = "mix"
    cwd = os.path.dirname(os.path.abspath(out)) or "."
    if plan_path:
        ass, work = vertical_captions(plan_path, os.path.join(cwd, "captions_vertical.ass"), OW, OH)
        import shutil
        if os.path.abspath(os.path.join(work, "fonts")) != os.path.abspath(os.path.join(cwd, "fonts")):
            shutil.copytree(os.path.join(work, "fonts"), os.path.join(cwd, "fonts"), dirs_exist_ok=True)
        fc.append(f"[{last}]subtitles=captions_vertical.ass:fontsdir=fonts[cap]")
        last = "cap"
    fc.append(f"[{last}]format=yuv420p[v]")
    os.makedirs(cwd, exist_ok=True)
    if cmds and os.path.dirname(os.path.abspath(cmds)) != os.path.abspath(cwd):
        import shutil; shutil.copy(cmds, cwd)
    subprocess.run([need("ffmpeg"), "-v", "error", "-y", "-i", os.path.abspath(video), "-filter_complex", ";".join(fc), "-map", "[v]", "-map", "0:a?",
                    "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-c:a", "copy", "-movflags", "+faststart", os.path.abspath(out)],
                   check=True, cwd=cwd)
    print(f"{aspect} {OW}x{OH} ({D:.1f}s) -> {out}")
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 2:
        sys.exit(__doc__)
    if a[0] == "face":
        face(a[1], int(arg(a, "--samples", 40)))
    elif a[0] == "track":
        track(a[1], a[2], float(arg(a, "--every", 0.5)))
    elif a[0] == "vertical":
        f = arg(a, "--face")
        vertical(a[1], a[2], arg(a, "--plan"), arg(a, "--aspect", "9:16"),
                 {"x": float(f.split(",")[0]), "y": float(f.split(",")[1])} if f else None, "--track" in a)
    else:
        sys.exit(__doc__)
