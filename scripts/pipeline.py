"""The Director: runs every edit as a fixed series of phases, one task at a time, with a review gate after each.

Agents forget steps (export without voice work, graphics without motion, no transitions). The Director keeps one
state file per video and refuses to move on until each phase is done with proof, or skipped with a measured reason.
The final export is blocked until every phase is closed. Works with or without subagents (see knowledge/pipeline.md).

usage:
  python scripts/pipeline.py init W --raw RAW [--reference REF ...] [--project PROJECT]
                             [--platforms youtube,shorts] [--audio-only] [--plan W/edit_plan.json]
  python scripts/pipeline.py next W            the next task card(s): goal, what to read, steps, checklist, proof
  python scripts/pipeline.py done W PHASE [--evidence key=value ...] [--note "..."]
                                               review gate: checks the proof; PASS closes the phase, FAIL sends it back
  python scripts/pipeline.py skip W PHASE --why "..." [--evidence key=value ...]
                                               close a phase without doing it (only with a measured reason)
  python scripts/pipeline.py reopen W PHASE --why "..."
                                               send a phase (and everything after it) back for rework
  python scripts/pipeline.py ask W "what the user wants" [--asset FILE ...] [--at "0:12" or "whole video"]
                                               record a request with the user's own files (logo, photo, stock clip...)
  python scripts/pipeline.py ask W --decline R2 --why "..."   (only after telling the user why it cannot be done)
  python scripts/pipeline.py status W          the checklist of all phases and requests
  python scripts/pipeline.py gate W            exit 0 only when every phase before export is closed

W is the video's work folder (PROJECT/preview/<name>/). The state lives in W/pipeline_state.json.
Phases (| = may run in parallel):
  setup -> roughcut | style -> shotlist -> voice -> graphics -> transitions -> captions | sfx -> qa -> export
"""
import datetime
import glob
import json
import math
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
STATE = "pipeline_state.json"
PY = sys.executable or "python"

# id, title, depends on, may run in parallel with, can it be skipped
PHASES = [
    ("setup", "Setup: tools, preferences, project folders", [], None, False),
    ("roughcut", "Rough cut (Agent A)", ["setup"], "style", True),
    ("style", "Learn the reference style (Agent B)", ["setup"], "roughcut", True),
    ("shotlist", "Shot list: a frame-by-frame edit plan", ["roughcut", "style"], None, False),
    ("voice", "Voice and audio", ["shotlist"], None, True),
    ("graphics", "Animation and motion graphics", ["voice"], None, True),
    ("transitions", "Transitions and effects", ["graphics"], None, True),
    ("captions", "Captions", ["transitions"], "sfx", True),
    ("sfx", "Sound effects", ["transitions"], "captions", True),
    ("qa", "Final QA on a full draft (frames and audio)", ["captions", "sfx"], None, False),
    ("export", "Export and report", ["qa"], None, False),
]
ORDER = [p[0] for p in PHASES]
INFO = {p[0]: {"title": p[1], "deps": p[2], "with": p[3], "skippable": p[4]} for p in PHASES}
CLOSED = ("done", "skipped")
VOICE_PRESETS = ("energy", "energetic", "natural", "podcast", "punchy")   # engine.py polishes these itself


def now():
    return datetime.datetime.now().isoformat(timespec="seconds")


def die(msg, code=2):
    print(msg, file=sys.stderr)
    sys.exit(code)


def state_path(w):
    return os.path.join(w, STATE)


def load_state(w):
    p = state_path(w)
    if not os.path.exists(p):
        die(f"no {STATE} in {w}: run  python scripts/pipeline.py init {w} --raw RAW  first")
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def save_state(w, st):
    p = state_path(w)
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        json.dump(st, f, indent=2, ensure_ascii=False)
    os.replace(p + ".tmp", p)


def log(st, msg):
    st.setdefault("log", []).append(f"{now()} {msg}")


def plan_of(st):
    p = st.get("plan")
    if p and os.path.exists(p):
        try:
            with open(p, encoding="utf-8") as f:
                return json.load(f)
        except ValueError:
            return None
    return None


def ready(st, pid):
    return st["phases"][pid]["status"] not in CLOSED and all(st["phases"][d]["status"] in CLOSED for d in INFO[pid]["deps"])


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def images(folder):
    return [f for f in glob.glob(os.path.join(folder, "*")) if f.lower().endswith((".jpg", ".jpeg", ".png"))]


def num(ev, key):
    try:
        return float(str(ev.get(key, "")).replace("dB", "").replace("LUFS", "").strip())
    except ValueError:
        return None


def duration(path):
    if not path or not os.path.exists(path):
        return None
    code, out = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path])
    try:
        return float(out.strip().splitlines()[0])
    except (ValueError, IndexError):
        return None


# ---------------------------------------------------------------- task cards (what to do in each phase)

def card(st, pid):
    w, raw, refs = st["work"], st["raw"], st["references"]
    S = "SKILL_DIR"
    audio_only = st.get("audio_only")
    rv = os.path.join(w, "review")
    c = {
        "setup": dict(
            goal="Every tool works, the user's preferences are loaded, the project folders exist.",
            read=["SKILL.md sections 0 and 1", "AGENTS.md"],
            steps=[f"python {S}/setup/check.py  (missing tools: python {S}/setup/install.py, show the list, --yes after the user's OK)",
                   f"python {S}/scripts/prefs.py show  - write down every MUST rule, setting and dislike; they win over everything",
                   f"python {S}/scripts/project.py scan PROJECT  (or init) - raw/, reference/, preview/, export/",
                   "Ask the user only for what is still open: platforms (16:9 / 9:16 / both), preview first or straight to final.",
                   "Every instruction that comes with the user's own files (\"add this stock clip at 0:30\", \"my logo top right\", "
                   "\"show this photo when I say X\") becomes a request: copy the file into PROJECT/raw/assets/ (never edit the "
                   "original) and run  pipeline.py ask W \"...\" --asset FILE --at WHEN. Same for requests later in the edit."],
            checklist=["check.py prints READY", "preferences read and listed in the notes", "platforms known",
                       "every user file + instruction recorded with pipeline.py ask"],
            proof="done setup --evidence platforms=youtube,shorts --evidence prefs=read"),
        "roughcut": dict(
            goal=("Turn the audio into the base video every graphic sits on." if audio_only else
                  "Remove silences, repeated words, false starts and bad takes; keep the best take of every line. "
                  "If the footage is already clean, prove it and use it as it is."),
            read=(["knowledge/voice-only-videos.md"] if audio_only else ["knowledge/editing-cuts.md", "SKILL.md step 3"]),
            steps=([f"python {S}/scripts/transcribe.py {raw} {w}/transcript.json",
                    f"python {S}/scripts/audio_to_video.py {raw} {w}/base.mp4  (style colours; full visual generation follows in graphics)"]
                   if audio_only else
                   [f"python {S}/scripts/transcribe.py {raw} {w}/transcript.json  (read the whole transcript)",
                    f"python {S}/scripts/roughcut.py plan {raw} {w}/transcript.json {w}",
                    f"READ {w}/cuts.txt line by line; undo wrong cuts in {w}/cuts.json (retake detection can be wrong)",
                    f"python {S}/scripts/roughcut.py render {raw} {w}/cuts.json {w}/cut.mp4",
                    "Clean already (little to remove)? skip with the measured seconds instead of cutting for the sake of it."]),
            checklist=["transcript read in full", "every cut in cuts.txt checked by hand", "no word cut in half",
                       "best take kept for every repeated line"],
            proof=(f"done roughcut --evidence source={w}/base.mp4" if audio_only else
                   f"done roughcut --evidence source={w}/cut.mp4 --evidence removed_s=<seconds removed>   |   "
                   f"skip roughcut --why 'raw already clean' --evidence removable_s=<seconds roughcut.py found>")),
        "style": dict(
            goal="Learn the reference video(s) frame by frame and save the style so every later phase uses it.",
            read=["SKILL.md section 2", "styles/README.md"],
            steps=[f"python {S}/scripts/reference.py estimate {' '.join(refs) or 'PROJECT/reference'}",
                   f"python {S}/scripts/reference.py analyze {w}/_reference {' '.join(refs) or 'PROJECT/reference'}",
                   "LOOK at every contact sheet, 20+ keyframes, every motion strip and spectrogram; note typography, "
                   "captions, colour, layout, motion, graphic types, pacing, sound design with times",
                   f"save the profile as {S}/user/styles/<name>.json, then prefs.py default-style <name> and prefs.py rule for clear habits"],
            checklist=["every sheet / strip / spectrogram looked at", "numbers measured, not guessed",
                       "profile saved and set as default", "3-5 line summary written for the user"],
            proof="done style --evidence profile=<name>   |   skip style --why 'no references; saved default style <name> used'"),
        "shotlist": dict(
            goal="Plan the whole video before building anything: every second, what is on screen, how it moves, "
                 "how it enters and leaves, what the camera does, which sound plays. This is the most important phase.",
            read=["knowledge/pipeline.md (shot list format)", "knowledge/pacing-and-face-time.md", "knowledge/hooks-and-retention.md",
                  "knowledge/graphics-and-sound-cues.md", "knowledge/edit-plan.md", "knowledge/transitions.md",
                  "knowledge/formats-and-safe-zones.md (9:16)", "knowledge/tutorial-scenes.md (tutorials / screen "
                  "recordings / explainers: scene patterns, freeze -> zoom -> highlight, rest before every change)",
                  "the style profile and preferences"],
            steps=["Tag every sentence of the transcript (hook, step, data, tool, demo, emotion, opinion, story, cta).",
                   f"Write {w}/shot_list.md: one row per shot, at least one row every 3 s, with time in -> out, the spoken "
                   "words, layout, what appears / moves / leaves (with easing and frames), camera move, transition in and out, sound.",
                   "The first 5 s are a hook: a visual change every 1-1.5 s, the biggest sound of the video.",
                   "Every user request (R1, R2... in pipeline.py status) gets its shot: write its id in that row (\"R2 logo "
                   "top-right 0:00-end\"). Full-screen stock clip or photo -> broll beat; logo / image / small clip on top -> "
                   "plan overlays; screen recording with the speaker in a corner -> pip; the user's music -> plan music.",
                   f"Translate the shot list into {w}/edit_plan.json (beats with t / dur from word times)."],
            checklist=["a row every <= 3 s", "hook planned frame by frame", "every user request placed (its id in a row)", "every graphic has a reason in the script",
                       "every scene change has a planned transition", "the speaker framing rule for 9:16 followed",
                       "preferences and style applied (name them in the notes)"],
            proof=f"done shotlist --note 'style X, prefs Y applied'  (the gate reads {w}/shot_list.md and the plan)"),
        "voice": dict(
            goal="The voice comes out even, energetic, clean and well paced. Never skipped without measurements.",
            read=["knowledge/sound-design.md ('Voice delivery')", "SKILL.md step 4"],
            steps=[f"python {S}/scripts/audio.py report <source> --transcript <transcript>  -> spread, SLOW / FAST sentences",
                   "only if flagged: roughcut.py pace (sentence by sentence, pitch kept)",
                   f"python {S}/scripts/audio.py enhance <source> {w}/voice.wav --preset energetic|punchy|natural|podcast",
                   f"python {S}/scripts/audio.py check <source> {w}/voice.wav  -> pitch within +-10 cents",
                   f"plan \"voice\": \"{w}/voice.wav\"  (or \"original\" only when the report proves it is finished)"],
            checklist=["report run", "spread after <= 2.5 dB", "pitch unchanged", "-14 LUFS", "listened to the first 15 s"],
            proof="done voice --evidence spread=<after dB> --evidence pitch_cents=<median> --evidence preset=<name>   |   "
                  "skip voice --why 'already even and finished' --evidence spread=<measured dB>"),
        "graphics": dict(
            goal="Build every graphic of the shot list with real animation: physics-based motion, overlap, stagger, "
                 "living holds, the style's look. Nothing static, nothing generic.",
            read=["knowledge/motion-physics.md", "knowledge/motion-principles.md", "knowledge/kinetic-text.md",
                  "knowledge/tutorial-scenes.md (for tutorials and explainers)",
                  "knowledge/infographics.md", "knowledge/typography.md", "knowledge/2d-3d-and-camera.md",
                  "the style profile and preferences (they win)"],
            steps=[f"python {S}/scripts/engine.py check {st.get('plan') or w + '/edit_plan.json'}  -> fix every !! line",
                   f"python {S}/scripts/engine.py render {st.get('plan') or w + '/edit_plan.json'}",
                   f"LOOK at every clip: a 4x4 contact sheet per clip into {rv}/graphics/ "
                   f"(ffmpeg -i clips/b03.mp4 -vf \"fps=2,scale=480:-1,tile=4x4\" -frames:v 1 {rv}/graphics/b03.jpg)",
                   "re-render what is wrong with --only <id>; compare against motion-physics.md section 12"],
            checklist=["every beat of the shot list exists as a clip", "every clip looked at", "motion has easing, "
                       "overlap and a living hold", "text readable and inside safe zones", "matches the style"],
            proof="done graphics --evidence loaded=motion-physics.md,motion-principles.md,<others>"),
        "transitions": dict(
            goal="Every scene change has a designed, smooth transition that fits its meaning; most stay simple.",
            read=["knowledge/transitions.md ('Transition pass', 'zoom-out in / zoom-in out', 'Smooth, never slammed')",
                  "knowledge/editing-cuts.md (living camera, jump cuts)", "knowledge/color-grade.md"],
            steps=[f"Write {w}/transitions.md: one row per scene change - time, from -> to, type, length, sound, why.",
                   "Set them in the plan (transition, jumpcuts, camera, grade).",
                   f"Render a draft around each change and look at before / middle / after stills ({rv}/transitions/)."],
            checklist=["every scene change listed", "no change in the middle of a sentence; a rest on the finished "
                       "visual before it", "no hard switch from a graphic to the speaker", "one whoosh per "
                       "designed transition, never the same twice in a row", "camera never static", "flash check clean"],
            proof="done transitions"),
        "captions": dict(
            goal="Readable captions in the style, synced to the words, never covering a graphic's text.",
            read=["knowledge/typography.md", "knowledge/formats-and-safe-zones.md"],
            steps=[f"python {S}/scripts/engine.py captions {st.get('plan') or w + '/edit_plan.json'}",
                   "check a few frames: size, position, line breaks, off during full-screen text scenes"],
            checklist=["synced within 0.2 s", "inside the safe zone", "style font and highlight colour"],
            proof="done captions   |   skip captions --why 'user asked for none'"),
        "sfx": dict(
            goal="A sound only where something on screen causes it; varied, 8-12 dB under the voice.",
            read=["knowledge/sound-design.md", "knowledge/graphics-and-sound-cues.md", "sfx/sfx_catalog.json"],
            steps=["Go through the shot list: every sound has a visible cause and sits on that frame.",
                   "Set sfx / sfx_volume in the plan; avoid sounds the preferences reject."],
            checklist=["no sound without a visible cause", "max ~1 noticeable sound per second",
                       "the biggest sound only for the hook / reveal", "no same whoosh back to back"],
            proof="done sfx --evidence count=<number of sounds>   |   skip sfx --why 'style has no sound effects'"),
        "qa": dict(
            goal="Watch the whole draft like the viewer: frames and audio, every scene change, before the final export.",
            read=["knowledge/quality-checklist.md"],
            steps=[f"python {S}/scripts/engine.py assemble {st.get('plan') or w + '/edit_plan.json'} --draft  -> a full draft",
                   f"python {S}/scripts/qc.py <draft> --plan <plan>  (must not FAIL)",
                   f"stills at every scene change and every 5 s into {rv}/qa/ and LOOK at them all",
                   f"one still per user request named after it ({rv}/qa/R1.jpg ...): is it there, where and when they asked?",
                   "fix and re-render anything wrong (reopen the phase it belongs to)"],
            checklist=["QC not FAIL", "8+ stills looked at", "every user request visible as asked", "-14 LUFS, voice on top", "no flash / black / freeze",
                       "every preference and MUST rule visible in the result"],
            proof="done qa --evidence file=<draft.mp4>"),
        "export": dict(
            goal="Final render, final QC, report to the user.",
            read=["SKILL.md steps 9-12"],
            steps=[f"python {S}/scripts/engine.py assemble <plan>  (the Director lets it run now)",
                   f"9:16 if asked: reframe.py vertical ... ; python {S}/scripts/qc.py on every file",
                   "report: files, style used, voice before -> after, transitions, a timed list of graphics, each user "
                   "request and where it is (or why it could not be done), what was skipped and why"],
            checklist=["every platform exported", "QC PASS on each", "report written"],
            proof="done export --evidence file=PROJECT/export/<name>.mp4 [--evidence file916=...]"),
    }[pid]
    return c


def print_card(st, pid):
    c = card(st, pid)
    i = ORDER.index(pid) + 1
    print(f"\n=== TASK {i}/{len(ORDER)}: {INFO[pid]['title']}  [{pid}] ===")
    print(f"SAY TO THE USER FIRST: \"Now doing step {i}/{len(ORDER)}: {INFO[pid]['title']}.\"")
    print(f"GOAL (one goal, nothing else): {c['goal']}")
    print("READ FIRST:")
    for r in c["read"]:
        print(f"  - {r}")
    print("STEPS:")
    for n, s in enumerate(c["steps"], 1):
        print(f"  {n}. {s}")
    print("CHECKLIST (review yourself before closing):")
    for s in c["checklist"]:
        print(f"  [ ] {s}")
    print(f"CLOSE WITH: python SKILL_DIR/scripts/pipeline.py {c['proof'].replace('done ', 'done W ', 1).replace('skip ', 'skip W ')}")
    rej = st["phases"][pid].get("rejected")
    if rej:
        print("SENT BACK BY THE REVIEW - fix these first:")
        for r in rej:
            print(f"  !! {r}")


# ---------------------------------------------------------------- review gates (proof for each phase)

def review(st, pid, ev):
    """returns a list of problems; empty = PASS"""
    w = st["work"]
    plan = plan_of(st)
    bad = []
    if pid == "setup":
        code, out = run([PY, os.path.join(SKILL, "setup", "check.py")])
        if code != 0 or "READY" not in out:
            bad.append("setup/check.py is not READY: install what is missing (setup/install.py)")
        if not ev.get("platforms"):
            bad.append("--evidence platforms=... (youtube / shorts / both) is missing")
        if not ev.get("prefs"):
            bad.append("run prefs.py show and confirm with --evidence prefs=read")
    elif pid == "roughcut":
        src = ev.get("source")
        if not src or not os.path.exists(src):
            bad.append("--evidence source=<the cut / base video> missing or the file does not exist")
        if not st.get("audio_only") and not os.path.exists(os.path.join(w, "cuts.json")):
            bad.append("W/cuts.json missing: run roughcut.py plan and check it")
        if not os.path.exists(os.path.join(w, "transcript.json")):
            bad.append("W/transcript.json missing")
    elif pid == "style":
        name = ev.get("profile")
        if not name:
            bad.append("--evidence profile=<name> missing")
        elif not os.path.exists(os.path.join(SKILL, "user", "styles", f"{name}.json")):
            bad.append(f"user/styles/{name}.json not found: save the learned profile there")
    elif pid == "shotlist":
        sl = os.path.join(w, "shot_list.md")
        if not os.path.exists(sl):
            bad.append("W/shot_list.md missing")
        else:
            txt = open(sl, encoding="utf-8").read()
            rows = len(re.findall(r"^\s*\|?\s*\d{1,2}:\d{2}", txt, re.M))
            dur = duration(st.get("source") or st["raw"]) or 0
            need = max(5, math.ceil(dur / 3)) if dur else 5
            if rows < need:
                bad.append(f"shot_list.md has {rows} timed rows, needs at least {need} (one every 3 s; rows start with m:ss)")
            for r in open_requests(st):
                if not re.search(rf"\b{r['id']}\b", txt):
                    bad.append(f"user request {r['id']} (\"{r['text'][:60]}\") has no row in shot_list.md")
        if plan is not None:
            ptxt = json.dumps(plan)
            for r in open_requests(st):
                for f in r.get("assets", []):
                    if os.path.basename(f) not in ptxt:
                        bad.append(f"{r['id']}: the plan does not use {os.path.basename(f)} (broll / overlays / pip / music)")
        if plan is None:
            bad.append("edit_plan.json missing or not valid JSON (init --plan, or write W/edit_plan.json)")
        elif not plan.get("beats"):
            bad.append("the plan has no beats")
    elif pid == "voice":
        if plan is None or "voice" not in plan:
            bad.append('plan has no "voice" decision (a processed file, or "original" with proof)')
        else:
            v = plan["voice"]
            if v not in ("original",) + VOICE_PRESETS and not os.path.exists(str(v)):
                bad.append(f"voice file {v} does not exist")
            s = num(ev, "spread")
            if s is None:
                bad.append("--evidence spread=<phrase loudness spread after, dB> missing (from audio.py)")
            elif s > 2.5:
                bad.append(f"spread {s} dB > 2.5: level the voice (audio.py enhance) and measure again")
            if v != "original":
                pc = num(ev, "pitch_cents")
                if pc is None:
                    bad.append("--evidence pitch_cents=<median from audio.py check> missing")
                elif abs(pc) > 10:
                    bad.append(f"pitch moved {pc} cents: the voice must not change pitch")
    elif pid == "graphics":
        if plan is None:
            bad.append("no plan")
        else:
            code, out = run([PY, os.path.join(HERE, "engine.py"), "check", st["plan"]])
            if code != 0 and not ev.get("accepted_check"):
                bad.append("engine.py check reports problems (!! lines; fix them, or keep a deliberate one with "
                           "--evidence accepted_check='<why the style needs it>'): " + " / ".join(
                    l.strip() for l in out.splitlines() if "!!" in l)[:400])
            clips = os.path.join(os.path.dirname(st["plan"]), "clips")
            need = [b.get("id") for b in plan.get("beats", []) if b.get("type") not in ("punch", "pip")]
            miss = [i for i in need if not glob.glob(os.path.join(clips, f"{i}.*"))]
            if miss:
                bad.append(f"no rendered clip for beats: {', '.join(map(str, miss[:12]))}")
            shots = images(os.path.join(w, "review", "graphics"))
            if len(shots) < len(need):
                bad.append(f"W/review/graphics/ has {len(shots)} contact sheets: look at every clip and keep the sheets there")
        if "motion-physics" not in ev.get("loaded", ""):
            bad.append("--evidence loaded=motion-physics.md,... missing: read the motion knowledge before animating")
    elif pid == "transitions":
        tf = os.path.join(w, "transitions.md")
        if not os.path.exists(tf):
            bad.append("W/transitions.md missing (one row per scene change)")
        elif plan:
            rows = len(re.findall(r"^\s*\|?\s*\d{1,2}:\d{2}", open(tf, encoding="utf-8").read(), re.M))
            scenes = len([b for b in plan.get("beats", []) if b.get("type") != "punch"])
            if rows < max(1, scenes // 2):
                bad.append(f"transitions.md lists {rows} changes for {scenes} scenes: plan every change")
        if len(images(os.path.join(w, "review", "transitions"))) < 3:
            bad.append("W/review/transitions/ needs before / middle / after stills of the changes")
    elif pid == "captions":
        if plan and plan.get("captions") is False:
            bad.append('captions are off in the plan: use skip captions --why "..." instead')
        elif not glob.glob(os.path.join(w, "captions*.ass")) and not glob.glob(os.path.join(os.path.dirname(st.get("plan") or w), "captions*.ass")):
            bad.append("no captions .ass file: run engine.py captions")
    elif pid == "sfx":
        if plan and plan.get("sfx") is False:
            bad.append('sounds are off in the plan: use skip sfx --why "..." instead')
        if not ev.get("count"):
            bad.append("--evidence count=<number of sounds placed> missing")
    elif pid == "qa":
        f = ev.get("file")
        if not f or not os.path.exists(f):
            bad.append("--evidence file=<full draft> missing or does not exist")
        else:
            cmd = [PY, os.path.join(HERE, "qc.py"), f] + (["--plan", st["plan"]] if st.get("plan") else [])
            code, out = run(cmd)
            if code != 0:
                bad.append("qc.py FAIL: " + " / ".join(l.strip() for l in out.splitlines() if "FAIL" in l)[:400])
        shots = [os.path.basename(x).upper() for x in images(os.path.join(w, "review", "qa"))]
        for r in open_requests(st):
            if not any(x.startswith(r["id"]) for x in shots):
                bad.append(f"no still of user request {r['id']} in W/review/qa/ ({r['id']}.jpg): check it is there as asked")
        if len(images(os.path.join(w, "review", "qa"))) < 8:
            bad.append("W/review/qa/ needs 8+ stills (every scene change and every 5 s) that you looked at")
    elif pid == "export":
        files = [v for k, v in ev.items() if k.startswith("file")]
        if not files:
            bad.append("--evidence file=<export> missing")
        for f in files:
            if not os.path.exists(f):
                bad.append(f"{f} does not exist")
                continue
            code, out = run([PY, os.path.join(HERE, "qc.py"), f])
            if code != 0:
                bad.append(f"qc.py FAIL on {os.path.basename(f)}")
        plats = st["phases"]["setup"].get("evidence", {}).get("platforms", "")
        if "short" in plats and not any(("9x16" in f or "vertical" in f or "short" in f.lower()) for f in files):
            bad.append("the user asked for shorts: pass the 9:16 file too (--evidence file916=...)")
    return bad


SKIP_NEEDS = {
    "roughcut": ("removable_s", "the seconds roughcut.py plan found removable (prove the raw is clean)"),
    "voice": ("spread", "the measured phrase loudness spread from audio.py report"),
}


def open_requests(st):
    return [r for r in st.get("requests", []) if r.get("status") != "declined"]


# ---------------------------------------------------------------- commands

def parse_ev(a):
    ev = {}
    for i, x in enumerate(a):
        if x == "--evidence" and i + 1 < len(a):
            k, _, v = a[i + 1].partition("=")
            ev[k.strip()] = v.strip()
    return ev


def opt(a, f, d=None):
    return a[a.index(f) + 1] if f in a and a.index(f) + 1 < len(a) else d


def opts(a, f):
    return [a[i + 1] for i, x in enumerate(a) if x == f and i + 1 < len(a)]


def cmd_init(w, a):
    os.makedirs(w, exist_ok=True)
    if os.path.exists(state_path(w)) and "--force" not in a:
        die(f"{state_path(w)} exists: continue with  pipeline.py next {w}  (or --force to start over)")
    raw = opt(a, "--raw")
    if not raw:
        die("--raw RAW is required (the footage or audio to edit)")
    refs = opts(a, "--reference")
    st = {"version": 1, "created": now(), "work": os.path.abspath(w), "raw": os.path.abspath(raw), "references": refs,
          "project": opt(a, "--project"), "audio_only": "--audio-only" in a,
          "plan": os.path.abspath(opt(a, "--plan", os.path.join(w, "edit_plan.json"))),
          "phases": {p: {"status": "pending", "evidence": {}, "attempts": 0} for p in ORDER}, "log": []}
    if opt(a, "--platforms"):
        st["phases"]["setup"]["evidence"]["platforms"] = opt(a, "--platforms")
    if st["audio_only"]:
        INFO["roughcut"]["title"] = "Visual base from the audio (Agent A)"
    log(st, "init")
    save_state(w, st)
    print(f"Director ready: {state_path(w)}")
    cmd_next(w)


def cmd_next(w):
    st = load_state(w)
    if st.get("audio_only"):
        INFO["roughcut"]["title"] = "Visual base from the audio (Agent A)"
    todo = [p for p in ORDER if ready(st, p)]
    if not todo:
        if all(st["phases"][p]["status"] in CLOSED for p in ORDER):
            return print("ALL PHASES CLOSED. The video is finished: send the report.")
        return print("Nothing ready: a phase before is still open (pipeline.py status).")
    first = todo[0]
    group = [first] + ([INFO[first]["with"]] if INFO[first]["with"] in todo else [])
    for p in group:
        if st["phases"][p]["status"] == "pending":
            st["phases"][p]["status"] = "active"
            st["phases"][p]["started"] = now()
    save_state(w, st)
    if len(group) > 1:
        print(f"PARALLEL: '{group[0]}' and '{group[1]}' do not depend on each other.")
        print("  With subagents: give each one its own task card below and wait for both.")
        print("  Without subagents: do them one after the other, in this order. Never skip one.")
    for p in group:
        print_card(st, p)


def cmd_done(w, pid, a):
    st = load_state(w)
    if pid not in INFO:
        die(f"unknown phase {pid}: {', '.join(ORDER)}")
    if not all(st["phases"][d]["status"] in CLOSED for d in INFO[pid]["deps"]):
        die(f"'{pid}' cannot close before {', '.join(d for d in INFO[pid]['deps'] if st['phases'][d]['status'] not in CLOSED)}")
    ph = st["phases"][pid]
    ev = {**ph.get("evidence", {}), **parse_ev(a)}
    ph["attempts"] = ph.get("attempts", 0) + 1
    bad = review(st, pid, ev)
    ph["evidence"] = ev
    if opt(a, "--note"):
        ph["note"] = opt(a, "--note")
    if bad:
        ph["status"] = "rejected"
        ph["rejected"] = bad
        log(st, f"REVIEW FAIL {pid}: {'; '.join(bad)}")
        save_state(w, st)
        print(f"REVIEW: FAIL - '{pid}' is sent back. Fix and run done again:")
        for b in bad:
            print(f"  !! {b}")
        sys.exit(1)
    ph["status"] = "done"
    ph.pop("rejected", None)
    if pid == "roughcut" and ev.get("source"):
        st["source"] = os.path.abspath(ev["source"])      # later phases work from the cut
    if pid == "roughcut" and not ev.get("source"):
        st["source"] = os.path.abspath(st["raw"])
    ph["closed"] = now()
    log(st, f"REVIEW PASS {pid}")
    save_state(w, st)
    print(f"REVIEW: PASS - '{pid}' closed.")
    cmd_next(w)


def cmd_skip(w, pid, a):
    st = load_state(w)
    if pid not in INFO:
        die(f"unknown phase {pid}")
    why = opt(a, "--why")
    if not INFO[pid]["skippable"]:
        die(f"'{pid}' can never be skipped.")
    if not why:
        die("--why \"...\" is required: say what you measured / what the user said")
    ev = parse_ev(a)
    need = SKIP_NEEDS.get(pid)
    if pid == "voice" and need:
        s = num(ev, "spread")
        if s is None:
            die("skipping voice needs --evidence spread=<dB from audio.py report>")
        if s > 2.5:
            die(f"spread {s} dB > 2.5: the voice needs work, it cannot be skipped")
    elif pid == "style":
        if st["references"] and "user" not in why.lower():
            die("references were given: learn them (or say in --why that the user asked to skip it)")
    elif need and need[0] not in ev:
        die(f"skipping {pid} needs --evidence {need[0]}=... ({need[1]})")
    ph = st["phases"][pid]
    if pid == "roughcut":
        st["source"] = os.path.abspath(st["raw"])
    ph.update(status="skipped", why=why, evidence={**ph.get("evidence", {}), **ev}, closed=now())
    log(st, f"SKIP {pid}: {why}")
    save_state(w, st)
    print(f"'{pid}' skipped: {why}  (say this in the final report)")
    cmd_next(w)


def downstream(pid):
    out, frontier = set(), {pid}
    while frontier:
        nxt = {p for p in ORDER if set(INFO[p]["deps"]) & frontier} - out
        out |= nxt
        frontier = nxt
    return out


def cmd_reopen(w, pid, a):
    st = load_state(w)
    why = opt(a, "--why") or "sent back"
    for p in [pid] + sorted(downstream(pid), key=ORDER.index):
        if st["phases"][p]["status"] != "pending":
            st["phases"][p]["status"] = "pending" if p != pid else "rejected"
    st["phases"][pid]["rejected"] = [why]
    log(st, f"REOPEN {pid}: {why}")
    save_state(w, st)
    print(f"'{pid}' and every phase after it are open again. Reason: {why}")
    cmd_next(w)


def cmd_ask(w, a):
    st = load_state(w)
    reqs = st.setdefault("requests", [])
    if "--decline" in a:
        rid, why = opt(a, "--decline"), opt(a, "--why")
        if not why:
            die("--why is required (and tell the user)")
        for r in reqs:
            if r["id"] == rid:
                r.update(status="declined", why=why)
                log(st, f"DECLINE {rid}: {why}")
                save_state(w, st)
                return print(f"{rid} declined: {why}  (it goes in the report)")
        die(f"no request {rid}")
    text = next((x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or not a[i - 1].startswith("--"))), None)
    if not text:
        die('usage: pipeline.py ask W "what the user wants" [--asset FILE ...] [--at WHEN]')
    assets = [os.path.abspath(f) for f in opts(a, "--asset")]
    for f in assets:
        if not os.path.exists(f):
            die(f"asset not found: {f} (copy the user's file into PROJECT/raw/assets/ first)")
    rid = f"R{len(reqs) + 1}"
    reqs.append({"id": rid, "text": text, "assets": assets, "at": opt(a, "--at", ""), "status": "open", "added": now()})
    log(st, f"ASK {rid}: {text}")
    save_state(w, st)
    print(f"{rid} recorded: {text}")
    if st["phases"]["shotlist"]["status"] in CLOSED:      # a late request goes back through the plan
        save_state(w, st)
        cmd_reopen(w, "shotlist", ["--why", f"new user request {rid}: {text}"])


def cmd_status(w):
    st = load_state(w)
    mark = {"done": "[x]", "skipped": "[-]", "active": "[>]", "rejected": "[!]", "pending": "[ ]"}
    print(f"Director: {st['work']}")
    for i, p in enumerate(ORDER, 1):
        ph = st["phases"][p]
        extra = f"  skipped: {ph['why']}" if ph["status"] == "skipped" else ""
        extra += "  SENT BACK: " + "; ".join(ph.get("rejected", [])) if ph["status"] == "rejected" else ""
        print(f"  {mark[ph['status']]} {i:2}. {INFO[p]['title']} ({p}){extra}")
    for r in st.get("requests", []):
        print(f"  {r['id']}: {r['text']}  [{r['status']}{': ' + r['why'] if r.get('why') else ''}]"
              f"{'  files: ' + ', '.join(map(os.path.basename, r['assets'])) if r['assets'] else ''}{'  at ' + r['at'] if r['at'] else ''}")


def gate_problems(w, upto="export"):
    """phases that must be closed before `upto` but are not"""
    p = state_path(w)
    if not os.path.exists(p):
        return []
    with open(p, encoding="utf-8") as f:
        st = json.load(f)
    return [x for x in ORDER[:ORDER.index(upto)] if st["phases"][x]["status"] not in CLOSED]


def cmd_gate(w):
    open_ = gate_problems(w)
    if open_:
        print("EXPORT BLOCKED - still open: " + ", ".join(open_))
        sys.exit(1)
    print("gate open: every phase before export is closed")


def main():
    a = sys.argv[1:]
    if len(a) < 2:
        sys.exit(__doc__)
    cmd, w = a[0], a[1]
    if cmd == "init":
        cmd_init(w, a[2:])
    elif cmd == "next":
        cmd_next(w)
    elif cmd in ("done", "skip", "reopen"):
        if len(a) < 3:
            sys.exit(__doc__)
        {"done": cmd_done, "skip": cmd_skip, "reopen": cmd_reopen}[cmd](w, a[2], a[3:])
    elif cmd == "ask":
        cmd_ask(w, a[2:])
    elif cmd == "status":
        cmd_status(w)
    elif cmd == "gate":
        cmd_gate(w)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
