"""
Smoke test: runs the whole pipeline on a generated 12 s clip, without Whisper or any real footage.

usage: python examples/smoke_test.py [OUT_DIR] [--remotion] [--faceless]

It makes a synthetic "speaker" video (test pattern + tone), a hand-written transcript, and a small plan,
then runs: engine check -> render (HyperFrames) -> captions -> assemble -> reframe vertical -> qc.
--remotion also renders one Remotion chart (first run installs npm packages, slow).
--faceless tests the voice-only path: an MP3 -> scripts/audio_to_video.py -> a graphics-only edit.
Outputs go to OUT_DIR (default: a temp folder). Nothing outside OUT_DIR is written.
"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PY = sys.executable

SENTENCE = ("Here is a quick test of the whole editing pipeline with captions graphics sound effects "
            "and a vertical export so you can see that every single step works on your machine").split()


def run(*cmd):
    print("\n$", " ".join(str(c) for c in cmd), flush=True)
    r = subprocess.run([str(c) for c in cmd])
    if r.returncode:
        sys.exit(f"FAILED: {' '.join(str(c) for c in cmd)}")


def main():
    a = sys.argv[1:]
    out = next((x for x in a if not x.startswith("--")), None) or tempfile.mkdtemp(prefix="ves_smoke_")
    out = os.path.abspath(out)
    os.makedirs(out, exist_ok=True)
    src = os.path.join(out, "cut.mp4")
    print("working in", out)

    faceless = "--faceless" in a
    if faceless:   # 1b. voice only: an MP3, turned into a background video
        mp3 = os.path.join(out, "voice.mp3")
        run("ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=frequency=220:sample_rate=48000:duration=12",
            "-af", "volume=0.25,tremolo=f=3:d=0.6", "-c:a", "libmp3lame", "-b:a", "128k", mp3)
        run(PY, os.path.join(ROOT, "scripts", "audio_to_video.py"), mp3, src, "--style", "clean-white")
    # 1. synthetic speaker clip: moving test pattern + a soft voice-like tone, 12 s, 1920x1080 30 fps
    if not faceless: run("ffmpeg", "-v", "error", "-y",
        "-f", "lavfi", "-i", "testsrc2=size=1920x1080:rate=30:duration=12",
        "-f", "lavfi", "-i", "sine=frequency=220:sample_rate=48000:duration=12",
        "-filter_complex", "[1:a]volume=0.25,tremolo=f=3:d=0.6[a]",
        "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", src)

    # 2. transcript: one word every 0.36 s
    words, t = [], 0.3
    for w in SENTENCE:
        words.append({"w": w, "s": round(t, 3), "e": round(t + 0.3, 3), "p": 0.99})
        t += 0.36
    tr = os.path.join(out, "transcript.json")
    with open(tr, "w", encoding="utf-8") as f:
        json.dump({"language": "en", "segments": [{"start": 0.3, "end": t, "text": " ".join(SENTENCE), "words": words}]}, f, indent=1)

    # 3. plan
    beats = [
        {"id": "p01", "t": 0.0, "dur": 1.5, "type": "punch", "mode": "push", "zoom": 1.08},
        {"id": "b01", "t": 1.5, "dur": 2.5, "type": "kinetic", "text": "The whole *pipeline* / in 12 seconds"},
        {"id": "s01", "t": 4.0, "dur": 3.0, "type": "split", "panel": "list", "title": "Steps",
         "items": [{"text": "Graphics", "say": "graphics"}, {"text": "Sound", "say": "sound"}, {"text": "Vertical", "say": "vertical"}]},
        {"id": "b02", "t": 7.0, "dur": 2.5, "type": "stat", "value": 100, "from": 0, "suffix": "%", "label": "automatic"},
        {"id": "k01", "t": 9.5, "dur": 2.5, "type": "pill", "text": "Works on your *machine*", "arrow": True},
    ]
    if "--remotion" in a:
        beats[3] = {"id": "c01", "t": 7.0, "dur": 2.5, "type": "chart", "kind": "bar", "title": "Test chart",
                    "labels": ["A", "B", "C"], "values": [3, 7, 5], "highlight": 1}
    if faceless:   # every second covered: no speaker to fall back on
        beats = [
            {"id": "b01", "t": 0.0, "dur": 2.4, "type": "kinetic", "text": "Only a *voice* / no camera"},
            {"id": "b02", "t": 2.4, "dur": 3.0, "type": "cards", "title": "Made from *audio*",
             "items": [{"icon": "mic", "label": "Voice", "say": "captions"}, {"icon": "sparkles", "label": "Graphics", "say": "graphics"},
                       {"icon": "music", "label": "Sound", "say": "sound"}]},
            {"id": "b03", "t": 5.4, "dur": 2.6, "type": "stat", "value": 100, "from": 0, "suffix": "%", "label": "graphics"},
            {"id": "b04", "t": 8.0, "dur": 2.0, "type": "title", "kicker": "Step 2", "title": "Every *step* works"},
            {"id": "k01", "t": 10.0, "dur": 2.0, "type": "pill", "text": "Follow for *more*", "arrow": True},
        ]
    plan = {"source": src, "transcript": tr, "work": out, "output": os.path.join(out, "final.mp4"),
            "style": "clean-white", "face": {"x": 0.5, "y": 0.4}, "fps": 30, "voice": "natural",
            "captions": {"on": True, "mode": "reveal", "max_words": 4}, "pacing": {"hook_s": 3},
            "beats": beats}
    if faceless:
        plan["faceless"] = True
    pp = os.path.join(out, "edit_plan.json")
    with open(pp, "w", encoding="utf-8") as f:
        json.dump(plan, f, indent=1)

    eng = os.path.join(ROOT, "scripts", "engine.py")
    print("\n$ engine check (warnings are fine for this tiny clip)")
    subprocess.run([PY, eng, "check", pp])
    run(PY, eng, "render", pp, "--draft")
    run(PY, eng, "captions", pp)
    run(PY, eng, "assemble", pp)
    run(PY, eng, "assemble", pp, "--no-captions")
    run(PY, os.path.join(ROOT, "scripts", "reframe.py"), "vertical", os.path.join(out, "final_nocaptions.mp4"),
        os.path.join(out, "final_9x16.mp4"), "--plan", pp)
    run(PY, os.path.join(ROOT, "scripts", "qc.py"), os.path.join(out, "final.mp4"), "--plan", pp)
    print("\nSMOKE TEST PASSED. Look at:", os.path.join(out, "final.mp4"), "and", os.path.join(out, "final_9x16.mp4"))


if __name__ == "__main__":
    main()
