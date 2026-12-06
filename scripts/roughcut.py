"""Rough cut from a word-level transcript: remove long silences, filler words, stutters and retakes.

usage:
  python scripts/roughcut.py plan   VIDEO TRANSCRIPT.json OUT_DIR [--max-gap 0.45] [--keep-gap 0.18] [--no-fillers] [--no-retakes]
  python scripts/roughcut.py render VIDEO OUT_DIR/cuts.json OUT.mp4
  python scripts/roughcut.py apply  VIDEO TRANSCRIPT.json OUT_DIR     # plan + render in one go (still read cuts.txt!)
  python scripts/roughcut.py speed  VIDEO 1.15 OUT.mp4                 # whole video faster, pitch kept (atempo)
  python scripts/roughcut.py pace   VIDEO TRANSCRIPT.json OUT_DIR [--base 1.0] [--max 1.25] [--min 0.92]
                                    [--rules pace_rules.json] [--dry]   # sentence by sentence speed, pitch kept

plan writes:
  OUT_DIR/cuts.json            {"keep": [[a, b], ...], "removed": [{"a", "b", "why", "text"}]}  <- edit this to undo a cut
  OUT_DIR/cuts.txt             the same, human-readable: READ IT before rendering; retake guesses can be wrong
  OUT_DIR/transcript_cut.json  the transcript moved onto the new timeline (no second Whisper pass needed)

render cuts the video with tiny audio fades at every join (no clicks) and re-encodes (frame accurate).

What counts as what:
  silence  gap between words > --max-gap is shortened to --keep-gap (breath stays natural, dead air goes)
  filler   um / uh / erm / hmm ... (English + common Bangla/Hindi fillers) spoken on their own
  stutter  the same word twice in a row ("the the") -> the first one goes
  retake   the speaker restarts a phrase ("I want to... I want to show you") -> the first try goes
           also: a sentence that is said again right after (same first 3+ words) -> the earlier take goes
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import arg, duration, ffmpeg, filter_script_args, load, norm, probe, save  # noqa: E402

FILLERS = {"um", "umm", "uh", "uhh", "uhm", "erm", "er", "ah", "ahh", "hmm", "mm", "mhm",
           "উম", "উমম", "আহ", "এহ", "অ্যা", "उम", "अं", "हम्म"}


def find_removals(ws, fillers=True, retakes=True):
    gone = {}   # word index -> reason
    n = len(ws)
    if fillers:
        for i, w in enumerate(ws):
            if norm(w["w"]) in FILLERS:
                gone[i] = "filler"
    for i in range(n - 1):   # stutter: same word twice
        if norm(ws[i]["w"]) and norm(ws[i]["w"]) == norm(ws[i + 1]["w"]) and ws[i + 1]["s"] - ws[i]["e"] < 0.8:
            gone.setdefault(i, "stutter")
    if retakes:
        # phrase restart: words[i:i+k] reappear at j (k >= 2, within 14 words) -> drop words[i:j]
        i = 0
        while i < n:
            hit = None
            for k in (5, 4, 3, 2):
                if i + k > n:
                    continue
                key = [norm(w["w"]) for w in ws[i:i + k]]
                if not all(key):
                    continue
                for j in range(i + k, min(n - k + 1, i + 14)):
                    if [norm(w["w"]) for w in ws[j:j + k]] == key and ws[j]["s"] - ws[i]["s"] < 12:
                        hit = j
                        break
                if hit:
                    break
            if hit:
                for x in range(i, hit):
                    gone.setdefault(x, "retake")
                i = hit
            else:
                i += 1
    return gone


def sentence_retakes(segs, gone, ws_index):
    """an earlier sentence whose first 3 words are repeated by the next sentence = an abandoned take."""
    for a, b in zip(segs, segs[1:]):
        ka = [norm(w["w"]) for w in a["words"][:3]]
        kb = [norm(w["w"]) for w in b["words"][:3]]
        if len(ka) == 3 and ka == kb and b["start"] - a["end"] < 6:
            for w in a["words"]:
                gone.setdefault(ws_index[id(w)], "retake")


def plan(video, transcript, out_dir, max_gap=0.45, keep_gap=0.18, fillers=True, retakes=True):
    tr = load(transcript)
    segs = tr["segments"]
    ws, idx = [], {}
    for s in segs:
        for w in s["words"]:
            idx[id(w)] = len(ws)
            ws.append(w)
    D = duration(video)
    gone = find_removals(ws, fillers, retakes)
    if retakes:
        sentence_retakes(segs, gone, idx)
    kept = [w for i, w in enumerate(ws) if i not in gone]
    lead, tail = keep_gap * 0.45, keep_gap * 0.55
    keep = []
    for w in kept:
        a, b = max(0.0, w["s"] - lead), min(D, w["e"] + tail)
        if keep and a - keep[-1][1] <= max(0.0, max_gap - keep_gap):
            keep[-1][1] = max(keep[-1][1], b)      # close enough: one continuous piece
        elif keep and a < keep[-1][1]:
            keep[-1][1] = max(keep[-1][1], b)
        else:
            keep.append([a, b])
    keep = [[round(a, 3), round(b, 3)] for a, b in keep if b - a > 0.05]
    removed, t = [], 0.0
    for a, b in keep + [[D, D]]:
        if a - t > 0.05:
            inside = [i for i, w in enumerate(ws) if w["s"] >= t - 0.01 and w["e"] <= a + 0.01]
            why = sorted({gone.get(i, "?") for i in inside}) if inside else ["silence"]
            removed.append({"a": round(t, 3), "b": round(a, 3), "why": "+".join(why),
                            "text": " ".join(ws[i]["w"] for i in inside)})
        t = b
    # transcript on the new timeline
    out_segs, off = [], 0.0
    offsets = []
    for a, b in keep:
        offsets.append((a, b, off))
        off += b - a
    def move(x):
        for a, b, o in offsets:
            if a - 0.001 <= x <= b + 0.001:
                return round(o + min(max(x, a), b) - a, 3)
        return None
    for s in segs:
        nw = []
        for w in s["words"]:
            if idx[id(w)] in gone:
                continue
            s2, e2 = move(w["s"]), move(w["e"])
            if s2 is None or e2 is None:
                continue
            nw.append(dict(w, s=s2, e=max(e2, s2 + 0.02)))
        if nw:
            out_segs.append({"start": nw[0]["s"], "end": nw[-1]["e"], "text": " ".join(w["w"] for w in nw), "words": nw})
    os.makedirs(out_dir, exist_ok=True)
    cuts = {"source": os.path.abspath(video), "duration_in": round(D, 3), "duration_out": round(off, 3),
            "settings": {"max_gap": max_gap, "keep_gap": keep_gap, "fillers": fillers, "retakes": retakes},
            "keep": keep, "removed": removed}
    save(cuts, os.path.join(out_dir, "cuts.json"))
    save(dict(tr, segments=out_segs, cut_from=os.path.basename(video)), os.path.join(out_dir, "transcript_cut.json"))
    lines = [f"rough cut: {D:.1f}s -> {off:.1f}s  ({D - off:.1f}s removed in {len(removed)} places)", ""]
    for r in removed:
        if r["why"] != "silence" or r["b"] - r["a"] > 2:
            lines.append(f"{r['a']:8.2f}-{r['b']:8.2f}  {r['why']:<16} {r['text'][:90]}")
    lines.append(f"\n+ {sum(1 for r in removed if r['why'] == 'silence')} silences shortened")
    open(os.path.join(out_dir, "cuts.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines[:60]))
    print(f"-> {out_dir}/cuts.json, cuts.txt, transcript_cut.json")
    return cuts


def render(video, cuts_path, out):
    cuts = load(cuts_path)
    info = probe(video)
    fps = (info.get("video") or {}).get("fps") or 30
    has_a = bool(info.get("audio"))
    fc, cat = [], ""
    for i, (a, b) in enumerate(cuts["keep"]):
        fc.append(f"[0:v]trim=start={a}:end={b},setpts=PTS-STARTPTS[v{i}]")
        if has_a:
            d = b - a
            f = min(0.012, d / 4)
            fc.append(f"[0:a]atrim=start={a}:end={b},asetpts=PTS-STARTPTS,afade=t=in:d={f:.3f},afade=t=out:st={d - f:.3f}:d={f:.3f}[a{i}]")
        cat += f"[v{i}]" + (f"[a{i}]" if has_a else "")
    n = len(cuts["keep"])
    fc.append(cat + f"concat=n={n}:v=1:a={1 if has_a else 0}[v]" + ("[a]" if has_a else ""))
    gp = os.path.splitext(out)[0] + ".ffgraph"
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    open(gp, "w", encoding="utf-8").write(";\n".join(fc))
    ffmpeg("-i", video, *filter_script_args(gp), "-map", "[v]", *(["-map", "[a]"] if has_a else []),
           "-r", f"{fps}", "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p",
           *(["-c:a", "aac", "-b:a", "256k"] if has_a else []), "-movflags", "+faststart", out)
    os.remove(gp)
    print(f"rough cut -> {out} ({duration(out):.1f}s)")
    return out


def speed(video, factor, out):
    """Speed the whole video up (or down), pitch kept. Use when the speaker talks slowly (< ~160 wpm):
    1.1-1.2 feels natural; above 1.25 it starts to sound rushed. Re-transcribe the OUTPUT afterwards."""
    sp = float(factor)
    info = probe(video)
    fps = (info.get("video") or {}).get("fps") or 30
    atempo = f"atempo={sp}" if 0.5 <= sp <= 2 else f"atempo={sp ** 0.5},atempo={sp ** 0.5}"
    ffmpeg("-i", video, "-filter_complex", f"[0:v]setpts=PTS/{sp},fps={fps}[v];[0:a]{atempo}[a]", "-map", "[v]", "-map", "[a]",
           "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", out)
    print(f"x{sp} -> {out} ({duration(video):.1f}s -> {duration(out):.1f}s)")


def pace_plan(tr, base=1.0, fmax=1.25, fmin=0.92, rules=None):
    """one speed factor per sentence: slow sentences (against the speaker's own median rate, so any language works)
    are sped up toward the median, rushed ones slowed a little; `base` speeds the whole video on top.
    rules: [{"say": "words in the sentence" | "at": seconds, "speed": 0.95, "why": "emotional line"}] override."""
    segs = [s_ for s_ in tr["segments"] if s_.get("words")]
    rates = [len(s_["words"]) / max(0.3, s_["words"][-1]["e"] - s_["words"][0]["s"]) for s_ in segs]
    if not rates:
        return []
    med = sorted(rates)[len(rates) // 2]
    out = []
    for s_, r in zip(segs, rates):
        f = 1.0
        if len(s_["words"]) >= 3:
            if r < 0.88 * med: f = min(fmax, (0.97 * med) / r)          # dragging: bring it close to the median
            elif r > 1.3 * med: f = max(fmin, (1.2 * med) / r)          # rushed: slow down a touch
        f *= base
        why = "slow" if f > base * 1.02 else "rushed" if f < base * 0.98 else ""
        for ru in rules or []:
            hit = ("say" in ru and ru["say"].lower() in s_.get("text", "").lower()) or \
                  ("at" in ru and s_["words"][0]["s"] - 0.05 <= float(ru["at"]) <= s_["words"][-1]["e"] + 0.05)
            if hit:
                f, why = float(ru["speed"]), ru.get("why", "rule")
        out.append({"a": s_["words"][0]["s"], "b": s_["words"][-1]["e"], "rate": round(r / med, 2),
                    "speed": round(max(0.5, min(2.0, f)), 3), "why": why, "text": s_.get("text", "")})
    for i in range(1, len(out)):                                         # no jumps: neighbours differ by <= 0.2
        p_, c = out[i - 1]["speed"], out[i]["speed"]
        if abs(c - p_) > 0.2 and out[i]["why"] in ("", "slow", "rushed"):
            out[i]["speed"] = round(p_ + (0.2 if c > p_ else -0.2), 3)
    return out


def pace(video, transcript, out_dir, base=1.0, fmax=1.25, fmin=0.92, rules_path=None, dry=False):
    """speed each sentence on its own (atempo: pitch kept) so slow, dragging parts move and the whole talk keeps an
    even, engaging rhythm. Writes OUT_DIR/paced.mp4 and OUT_DIR/transcript_paced.json (words moved to the new times)."""
    tr = load(transcript)
    rules = load(rules_path) if rules_path else None
    sents = pace_plan(tr, base, fmax, fmin, rules)
    D = duration(video)
    if not sents:
        sys.exit("!! no sentences with word times in the transcript")
    # pieces: boundaries in the middle of the pause between sentences, so the speed changes where nobody speaks
    bounds = [0.0] + [round((sents[i]["b"] + sents[i + 1]["a"]) / 2, 3) for i in range(len(sents) - 1)] + [D]
    pieces = [[bounds[i], bounds[i + 1], sents[i]["speed"]] for i in range(len(sents))]
    merged = []
    for a, b, f in pieces:                                               # join equal neighbours (fewer joins)
        if merged and abs(merged[-1][2] - f) < 0.005:
            merged[-1][1] = b
        else:
            merged.append([a, b, f])
    print(f"pace: {len(sents)} sentences, base x{base}")
    for s_ in sents:
        if abs(s_["speed"] - 1) > 0.005:
            print(f"  {s_['a']:7.1f}s  rate {s_['rate']:.2f}x -> speed x{s_['speed']:.2f}  {s_['why']:<8} {s_['text'].strip()[:60]}")
    os.makedirs(out_dir, exist_ok=True)
    save({"source": os.path.abspath(video), "base": base, "sentences": sents, "pieces": merged},
         os.path.join(out_dir, "pace.json"))
    # words on the new timeline
    offs, t = [], 0.0
    for a, b, f in merged:
        offs.append((a, b, f, t)); t += (b - a) / f
    def move(x):
        for a, b, f, o in offs:
            if a - 1e-3 <= x <= b + 1e-3:
                return round(o + (min(max(x, a), b) - a) / f, 3)
        return round(x, 3)
    segs = []
    for s_ in tr["segments"]:
        ws = [dict(w, s=move(w["s"]), e=move(w["e"])) for w in s_.get("words", [])]
        segs.append(dict(s_, start=ws[0]["s"] if ws else move(s_["start"]), end=ws[-1]["e"] if ws else move(s_["end"]), words=ws))
    save(dict(tr, segments=segs, paced_from=os.path.basename(video)), os.path.join(out_dir, "transcript_paced.json"))
    print(f"length {D:.1f}s -> {t:.1f}s")
    if dry:
        return
    info = probe(video)
    fps = (info.get("video") or {}).get("fps") or 30
    has_v, has_a = bool(info.get("video")), bool(info.get("audio"))
    fc, cat = [], ""
    for i, (a, b, f) in enumerate(merged):
        at = f"atempo={f}" if 0.5 <= f <= 2 else f"atempo={f ** 0.5},atempo={f ** 0.5}"
        if has_v:
            fc.append(f"[0:v]trim=start={a}:end={b},setpts=(PTS-STARTPTS)/{f},fps={fps}[v{i}]")
        if has_a:
            fc.append(f"[0:a]atrim=start={a}:end={b},asetpts=PTS-STARTPTS,{at}[a{i}]")
        cat += (f"[v{i}]" if has_v else "") + (f"[a{i}]" if has_a else "")
    fc.append(cat + f"concat=n={len(merged)}:v={int(has_v)}:a={int(has_a)}" + ("[v]" if has_v else "") + ("[a]" if has_a else ""))
    gp = os.path.join(out_dir, "pace.ffgraph")
    open(gp, "w", encoding="utf-8").write(";\n".join(fc))
    out = os.path.join(out_dir, "paced.mp4")
    ffmpeg("-i", video, *filter_script_args(gp), *(["-map", "[v]"] if has_v else []), *(["-map", "[a]"] if has_a else []),
           *(["-r", f"{fps}", "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p"] if has_v else []),
           *(["-c:a", "aac", "-b:a", "256k"] if has_a else []), "-movflags", "+faststart", out)
    os.remove(gp)
    print(f"paced -> {out} ({duration(out):.1f}s) + transcript_paced.json")
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 4:
        sys.exit(__doc__)
    if a[0] in ("plan", "apply"):
        c = plan(a[1], a[2], a[3], float(arg(a, "--max-gap", 0.45)), float(arg(a, "--keep-gap", 0.18)),
                 "--no-fillers" not in a, "--no-retakes" not in a)
        if a[0] == "apply":
            base = os.path.splitext(os.path.basename(a[1]))[0]
            render(a[1], os.path.join(a[3], "cuts.json"), os.path.join(a[3], base + "_roughcut.mp4"))
    elif a[0] == "speed":
        speed(a[1], a[2], a[3])
    elif a[0] == "pace":
        pace(a[1], a[2], a[3], float(arg(a, "--base", 1.0)), float(arg(a, "--max", 1.25)), float(arg(a, "--min", 0.92)),
             arg(a, "--rules"), "--dry" in a)
    elif a[0] == "render":
        render(a[1], a[2], a[3])
    else:
        sys.exit(__doc__)
