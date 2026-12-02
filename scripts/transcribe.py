"""Word-level transcript with faster-whisper (runs on CPU; uses CUDA when available).

usage: python scripts/transcribe.py VIDEO OUT.json [--model small] [--lang en] [--prompt "names, jargon"] [--fix Cloud=Claude,...]

OUT.json = {"language": "en", "segments": [{"start", "end", "text", "words": [{"w", "s", "e", "p"}]}]}
  w = word, s/e = start/end seconds, p = Whisper's confidence (low p = check that word).

Model sizes: tiny / base (fast, rough) - small (default, good on CPU) - medium / large-v3 (best, slow on CPU).
For non-English speech pass --lang (bn, hi, es, ...) and use at least "small"; "medium" for Bangla.
--prompt helps Whisper spell product names and people's names (e.g. --prompt "Remotion, HyperFrames, FFmpeg").
"""
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import arg, need, norm, save  # noqa: E402


def transcribe(video, out, model="small", lang=None, prompt=None, fixes=None):
    import numpy as np
    from faster_whisper import WhisperModel
    # decode with ffmpeg ourselves: works for every container and avoids PyAV problems
    raw = subprocess.run([need("ffmpeg"), "-v", "error", "-i", video, "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    audio = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    device, ctype = "cpu", "int8"
    try:
        import ctranslate2
        if ctranslate2.get_cuda_device_count() > 0:
            device, ctype = "cuda", "float16"
    except Exception:
        pass
    m = WhisperModel(model, device=device, compute_type=ctype)
    segs, info = m.transcribe(audio, word_timestamps=True, vad_filter=True, language=lang, initial_prompt=prompt)
    res = []
    for s in segs:
        ws = []
        for w in (s.words or []):
            txt = w.word.strip()
            for a, b in (fixes or {}).items():
                if norm(txt) == norm(a):
                    txt = re.sub(re.escape(a), b, txt, flags=re.I)
            ws.append({"w": txt, "s": round(w.start, 3), "e": round(w.end, 3), "p": round(w.probability, 2)})
        if ws:
            res.append({"start": round(s.start, 3), "end": round(s.end, 3), "text": " ".join(x["w"] for x in ws), "words": ws})
    save({"language": info.language, "model": model, "source": os.path.basename(video), "segments": res}, out)
    for s in res:
        print(f"{s['start']:8.2f}-{s['end']:8.2f}  {s['text']}")
    print(f"-> {out}  ({sum(len(s['words']) for s in res)} words, language {info.language})")
    return out


def wpm(tr):
    ws = [w for s in tr["segments"] for w in s["words"]]
    talk = sum(s["end"] - s["start"] for s in tr["segments"])
    return len(ws) / talk * 60 if talk else 0.0


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 2:
        sys.exit(__doc__)
    fx = dict(x.split("=", 1) for x in (arg(a, "--fix", "") or "").split(",") if "=" in x)
    transcribe(a[0], a[1], arg(a, "--model", "small"), arg(a, "--lang"), arg(a, "--prompt"), fx)
