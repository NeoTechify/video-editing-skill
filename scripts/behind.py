"""Text behind the speaker: a big word (the video's main topic) slams in BEHIND the person, with the person staying
in front of it. Used once, the first time the main topic is named (plan beat type "behind").

usage:
  python scripts/behind.py VIDEO OUT.mp4 --t 3.2 --dur 2.5 --text "Claude" [--face 0.5,0.4] [--color #FFFFFF]
                           [--font PATH.ttf] [--width 0.56] [--y 0.30] [--mask auto|rembg|grabcut]

OUT.mp4 is the same frames as VIDEO from t to t+dur (1920x1080) with the word composited behind the person.
engine.py calls this itself for every "behind" beat and lays the result into the speaker footage before the camera
moves, so the word moves with the shot like a real object in the room.

Person mask: `rembg` (a person-segmentation model, best edges) when it is installed, otherwise OpenCV GrabCut seeded
from the face position (no download, fine for a plain background, softer on busy ones). Look at the stills.

Motion (knowledge/motion-physics.md): the word drops in from 150 % scale with ease-in (a slam accelerates into the
hit), lands with a short squash and spring settle and a decaying shake, then keeps growing slowly (never still) and
leaves with a quick ease-in fade. The boom sound sits on the landing (engine SFX default for "behind").
"""
import math, os, subprocess, sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import FONTS_DIR, need  # noqa: E402

W, H = 1920, 1080
LAND = 6          # frames from start to impact


def _font(path=None):
    for p in [path, os.path.join(FONTS_DIR, "montserrat-latin-800-normal.ttf"), os.path.join(FONTS_DIR, "inter-latin-700-normal.ttf")]:
        if p and os.path.exists(p):
            return p
    sys.exit("!! no TTF font found")


def text_rgba(text, font_path, width_px, color):
    from PIL import Image, ImageDraw, ImageFont
    size = 400
    f = ImageFont.truetype(font_path, size)
    box = ImageDraw.Draw(Image.new("L", (10, 10))).textbbox((0, 0), text, font=f)
    size = max(40, int(size * width_px / max(1, box[2] - box[0])))
    f = ImageFont.truetype(font_path, size)
    box = ImageDraw.Draw(Image.new("L", (10, 10))).textbbox((0, 0), text, font=f)
    tw, th = box[2] - box[0], box[3] - box[1]
    pad = int(size * 0.25)
    img = Image.new("RGBA", (tw + 2 * pad, th + 2 * pad), (0, 0, 0, 0))
    c = color.lstrip("#")
    rgb = tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
    ImageDraw.Draw(img).text((pad - box[0], pad - box[1]), text, font=f, fill=rgb + (255,))
    return np.asarray(img).astype(np.float32) / 255.0


def anim(k, n):
    """scale, opacity, shake (dx, dy) for frame k of n."""
    if k < LAND:                                  # drop in, ease-in (accelerates into the hit)
        u = (k + 1) / LAND
        s, a = 1.5 - 0.5 * u ** 3, min(1.0, (k + 1) / 3)
    else:                                         # squash on impact, spring back, then a slow push (never still)
        j = k - LAND
        s = 1.0 - 0.06 * math.exp(-j / 2.5) * math.cos(j * 0.9) + 0.035 * min(1.0, j / max(1, n - LAND))
        a = 1.0
    out = n - k
    if out <= 8:                                  # leave: ease-in fade, a touch bigger
        u = 1 - out / 8
        a *= 1 - u * u
        s += 0.04 * u * u
    j = k - LAND
    amp = 12 * math.exp(-j / 3) if j >= 0 else 0
    return s, a, (amp * math.sin(j * 2.3), amp * 0.6 * math.cos(j * 3.1))


def masks_grabcut(frames, face):
    import cv2
    sw, sh = 480, 270
    fx, fy = face["x"] * sw, face["y"] * sh
    out, prev = [], None
    for i, fr in enumerate(frames):
        small = cv2.resize(fr, (sw, sh), interpolation=cv2.INTER_AREA)
        if prev is None or i % 3 == 0:
            m = np.full((sh, sw), cv2.GC_BGD, np.uint8)
            x0, x1 = int(max(0, fx - 0.32 * sw)), int(min(sw, fx + 0.32 * sw))
            m[int(max(0, fy - 0.33 * sh)):, x0:x1] = cv2.GC_PR_FGD
            if prev is not None:                      # follow the last result
                m[(prev > 0.5)] = cv2.GC_PR_FGD
                m[(prev <= 0.5) & (m == cv2.GC_PR_FGD)] = cv2.GC_PR_BGD
                core = cv2.erode((prev > 0.5).astype(np.uint8), np.ones((9, 9), np.uint8))
                m[core > 0] = cv2.GC_FGD
            cv2.ellipse(m, (int(fx), int(fy)), (int(0.05 * sw), int(0.09 * sh)), 0, 0, 360, int(cv2.GC_FGD), -1)
            cv2.rectangle(m, (int(fx - 0.08 * sw), int(fy + 0.25 * sh)), (int(fx + 0.08 * sw), sh - 1), int(cv2.GC_FGD), -1)
            bg, fg = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
            cv2.grabCut(cv2.cvtColor(small, cv2.COLOR_RGB2BGR), m, None, bg, fg, 4 if prev is None else 2, cv2.GC_INIT_WITH_MASK)
            cur = ((m == cv2.GC_FGD) | (m == cv2.GC_PR_FGD)).astype(np.float32)
            n_, lab, st, _ = cv2.connectedComponentsWithStats(cur.astype(np.uint8))
            if n_ > 1:                                # keep the piece that holds the face
                keep = lab[int(min(sh - 1, fy)), int(min(sw - 1, fx))] or 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
                cur = (lab == keep).astype(np.float32)
            cur = cv2.morphologyEx(cur, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
            prev = cur if prev is None else 0.65 * cur + 0.35 * prev
        out.append(prev)
    return [cv2.GaussianBlur(cv2.resize(m, (W, H), interpolation=cv2.INTER_LINEAR), (0, 0), 3) for m in out]


def masks_rembg(frames):
    import cv2
    from PIL import Image
    from rembg import new_session, remove
    ses = new_session("u2net_human_seg")
    out, prev = [], None
    for fr in frames:
        m = np.asarray(remove(Image.fromarray(fr), session=ses, only_mask=True)).astype(np.float32) / 255.0
        prev = m if prev is None else 0.7 * m + 0.3 * prev
        out.append(cv2.GaussianBlur(prev, (0, 0), 1.5))
    return out


def render(video, out, t, dur, text, face=None, color="#FFFFFF", font=None, width=0.56, y=0.30, mask="auto", fps=30):
    face = face or {"x": 0.5, "y": 0.4}
    n = int(round(dur * fps))
    vf = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={fps},format=rgb24"
    raw = subprocess.run([need("ffmpeg"), "-v", "error", "-ss", f"{t:.4f}", "-i", video, "-frames:v", str(n), "-vf", vf,
                          "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    frames = [np.frombuffer(raw, np.uint8, W * H * 3, i * W * H * 3).reshape(H, W, 3) for i in range(len(raw) // (W * H * 3))]
    if not frames:
        sys.exit("!! no frames read")
    use = mask
    if mask == "auto":
        try:
            import rembg  # noqa: F401
            use = "rembg"
        except ImportError:
            use = "grabcut"
    ms = masks_rembg(frames) if use == "rembg" else masks_grabcut(frames, face)
    import cv2
    txt = text_rgba(text, _font(font), width * W, color)
    cx, cy = face["x"] * W, y * H
    cx = min(max(cx, txt.shape[1] / 2 + 40), W - txt.shape[1] / 2 - 40)
    enc = subprocess.Popen([need("ffmpeg"), "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps),
                            "-i", "-", "-c:v", "libx264", "-crf", "12", "-preset", "veryfast", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for k, (fr, m) in enumerate(zip(frames, ms)):
        s, a, (dx, dy) = anim(k, len(frames))
        tw, th = max(2, int(txt.shape[1] * s)), max(2, int(txt.shape[0] * s))
        t_ = cv2.resize(txt, (tw, th), interpolation=cv2.INTER_LINEAR)
        x0, y0 = int(cx - tw / 2 + dx), int(cy - th / 2 + dy)
        layer = np.zeros((H, W, 4), np.float32)
        ax0, ay0, ax1, ay1 = max(0, x0), max(0, y0), min(W, x0 + tw), min(H, y0 + th)
        if ax1 > ax0 and ay1 > ay0:
            layer[ay0:ay1, ax0:ax1] = t_[ay0 - y0:ay1 - y0, ax0 - x0:ax1 - x0]
        al = (layer[..., 3] * a * (1.0 - m))[..., None]
        f = fr.astype(np.float32) / 255.0
        shadow = cv2.GaussianBlur(al[..., 0], (0, 0), 18)[..., None] * 0.35       # soft contact shadow so it sits in the room
        f = f * (1 - shadow * (1.0 - m)[..., None])
        f = f * (1 - al) + layer[..., :3] * al
        enc.stdin.write((np.clip(f, 0, 1) * 255).astype(np.uint8).tobytes())
    enc.stdin.close()
    if enc.wait():
        sys.exit("!! encode failed")
    print(f"behind: '{text}' {len(frames)} frames, mask {use} -> {out}")
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 2:
        sys.exit(__doc__)
    arg = lambda f, d=None: a[a.index(f) + 1] if f in a else d
    fc = arg("--face")
    render(a[0], a[1], float(arg("--t", 0)), float(arg("--dur", 2.5)), arg("--text", "TOPIC"),
           {"x": float(fc.split(",")[0]), "y": float(fc.split(",")[1])} if fc else None,
           arg("--color", "#FFFFFF"), arg("--font"), float(arg("--width", 0.56)), float(arg("--y", 0.30)), arg("--mask", "auto"))
