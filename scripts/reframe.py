"""Find the face, and turn a 16:9 edit into 9:16 (Shorts / Reels / TikTok) or 1:1 with the face kept in frame.

usage:
  python scripts/reframe.py face   VIDEO [--samples 40]              # prints {"x": 0.47, "y": 0.31} for edit_plan.json "face"
  python scripts/reframe.py track  VIDEO OUT.json [--every 0.5]      # face centre over time (for a moving speaker)
  python scripts/reframe.py vertical VIDEO OUT.mp4 [--plan PLAN.json] [--aspect 9:16] [--face 0.5,0.4] [--track] [--fade 0.25]

vertical:
  * speaker shots are cropped around the face (fixed point from --face / plan "face", or --track = follows the face
    with a calm "camera operator": it only moves when the face leaves a dead zone, then eases over 0.5 s)
  * with --plan, every full-screen graphic is NOT cropped (it would cut text): it is scaled to the full width and
    centred on a blurred, enlarged copy of itself, so nothing is lost
  * with --plan, speaker + graphic moments (split, pip) are STACKED: the graphic / screen on top, the speaker below
    (face framed in the lower part), never the 16:9 layout shrunk into the middle
  * layouts change with a short eased fade (--fade 0.25 s), never a hard jump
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


PANEL = (980, 130, 860, 820)      # split panel area on the 1920x1080 layout (x, y, w, h): what goes on top in 9:16


def _seg(stream, s, e, D, fade, label):
    """one layout segment cut from a full-length stream, faded in and out (alpha) so layouts blend, never jump."""
    a, b = max(0.0, s - fade / 2), min(D, e + fade / 2)
    f = [f"[{stream}]trim=start={a:.3f}:end={b:.3f},setpts=PTS-STARTPTS,format=yuva420p"]
    if a > 0.01:
        f.append(f"fade=t=in:st=0:d={fade:.3f}:alpha=1")
    if b < D - 0.01:
        f.append(f"fade=t=out:st={max(0.0, b - a - fade):.3f}:d={fade:.3f}:alpha=1")
    return ",".join(f) + f",setpts=PTS+{a:.3f}/TB[{label}]"


def vertical(video, out, plan_path=None, aspect="9:16", face_xy=None, do_track=False, fade=0.25):
    info = probe(video)
    if not info.get("video"):
        sys.exit(f"!! cannot read video: {video} {info.get('error', '')}")
    W, H = info["video"]["w"], info["video"]["h"]; D = info["duration"]
    vfps = info["video"].get("fps") or 30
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
    fc = [f"[0:v]{crop},scale={OW}:{OH},setsar=1,fps={vfps}[face]"]
    last = "face"
    extra_in = []
    if plan:
        import engine
        beats = sorted(plan.get("beats", []), key=lambda b_: float(b_["t"]))
        span = lambda b_: (float(b_["t"]), min(D, float(b_["t"]) + float(b_["dur"])))
        full = [span(b_) for b_ in beats if engine.is_full(b_)]                       # whole graphic fitted, never cropped
        stack = [b_ for b_ in beats if b_["type"] in ("split", "pip") and float(b_["t"]) < D]
        n_src = 1 + len(full) + len(stack)
        fc[0] = f"[0:v]fps={vfps},split={n_src}[src0]" + "".join(f"[src{i}]" for i in range(1, n_src)) + ";" + \
            f"[src0]{crop},scale={OW}:{OH},setsar=1[face]"
        k = 1
        fh = int(OW * H / W) // 2 * 2
        for i, (s0, e0) in enumerate(full):
            fc += [f"[src{k}]split=2[fa{i}][fb{i}]",
                   f"[fa{i}]scale={OW}:{OH}:force_original_aspect_ratio=increase,crop={OW}:{OH},boxblur=30:3,eq=brightness=-0.08[fbl{i}]",
                   f"[fb{i}]scale={OW}:{fh}[ffit{i}]",
                   f"[fbl{i}][ffit{i}]overlay=0:(H-h)/2,setsar=1[fg{i}]",
                   _seg(f"fg{i}", s0, e0, D, fade, f"fs{i}"),
                   f"[{last}][fs{i}]overlay=0:0:eof_action=pass[fm{i}]"]
            last = f"fm{i}"; k += 1
        if stack:                                                                       # speaker below, graphic above
            spk = plan.get("source")
            sinfo = probe(spk) if spk and os.path.exists(spk) else None
            if not (sinfo and sinfo.get("video")):
                print("! plan source not found: split / pip scenes are fitted instead of stacked")
            sx, sy = W / 1920, H / 1080
            for i, b_ in enumerate(stack):
                s0, e0 = span(b_)
                if b_["type"] == "split":       # top: the panel from the edit itself
                    px, py, pw, ph = (int(PANEL[0] * sx), int(PANEL[1] * sy), int(PANEL[2] * sx), int(PANEL[3] * sy))
                    th = int(OW * ph / pw) // 2 * 2
                    fc.append(f"[src{k}]crop={pw}:{ph}:{px}:{py},scale={OW}:{th},setsar=1[top{i}]")
                else:                           # pip top: the screen recording / b-roll itself (no second, small face)
                    th = int(OW * 9 / 16) // 2 * 2
                    if b_.get("file") and os.path.exists(b_["file"]):
                        lead = min(fade / 2, s0)
                        extra_in += ["-ss", f"{max(0.0, float(b_.get('start', 0)) - lead):.3f}", "-i", os.path.abspath(b_["file"])]
                        n = (1 if sinfo and sinfo.get("video") else 0) + len(extra_in) // 4
                        fc.append(f"[{n}:v]scale={OW}:{th}:force_original_aspect_ratio=increase,crop={OW}:{th},fps={vfps},"
                                  f"setpts=PTS-STARTPTS+{s0 - lead:.3f}/TB,setsar=1[top{i}]")
                    else:
                        fc.append(f"[src{k}]scale={OW}:{th},setsar=1[top{i}]")
                bh = OH - th
                if sinfo and sinfo.get("video"):
                    Ws, Hs = sinfo["video"]["w"], sinfo["video"]["h"]
                    ch = int(Hs * 0.86) // 2 * 2; cw = int(ch * OW / bh) // 2 * 2
                    if cw > Ws:
                        cw = Ws // 2 * 2; ch = int(cw * bh / OW) // 2 * 2
                    x0 = int(min(max(fx["x"] * Ws - cw / 2, 0), Ws - cw)); y0 = int(min(max(fx["y"] * Hs - ch * 0.42, 0), Hs - ch))
                    fc.append(f"[spk{i}]crop={cw}:{ch}:{x0}:{y0},scale={OW}:{bh},setsar=1[bot{i}]")
                else:                           # no source: the face crop of the edit, lower part
                    fc.append(f"[src{k}]{crop},scale={OW}:{OH},crop={OW}:{bh}:0:{(OH - bh) // 3},setsar=1[bot{i}]")
                fc += [f"[top{i}][bot{i}]vstack=inputs=2,setsar=1[stk{i}]",
                       _seg(f"stk{i}", s0, e0, D, fade, f"ss{i}"),
                       f"[{last}][ss{i}]overlay=0:0:eof_action=pass[sm{i}]"]
                last = f"sm{i}"; k += 1
            if sinfo and sinfo.get("video"):
                fc.insert(1, f"[1:v]fps={vfps},split={len(stack)}" + "".join(f"[spk{i}]" for i in range(len(stack))))
                extra_in = ["-i", os.path.abspath(spk)] + extra_in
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
    subprocess.run([need("ffmpeg"), "-v", "error", "-y", "-i", os.path.abspath(video)] + extra_in + ["-filter_complex", ";".join(fc), "-map", "[v]", "-map", "0:a?",
                    "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-c:a", "copy", "-movflags", "+faststart", os.path.abspath(out)],
                   check=True, cwd=cwd)
    print(f"{aspect} {OW}x{OH} ({D:.1f}s) -> {out}" + (f"  ({len(stack)} speaker + graphic scenes stacked: graphic top, speaker below)" if plan and stack else ""))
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
                 {"x": float(f.split(",")[0]), "y": float(f.split(",")[1])} if f else None, "--track" in a, float(arg(a, "--fade", 0.25)))
    else:
        sys.exit(__doc__)
