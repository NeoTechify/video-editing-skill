# The Director: how every edit is run

An edit has many steps, and an agent that keeps them all in its head forgets some: it exports without touching the
voice, builds graphics without real animation, leaves every scene change as a hard switch. The Director stops that.
It is a head editor that hands out **one task at a time, with one goal**, reviews the result, and only then hands
out the next. Nothing reaches the export until every phase is done or skipped for a measured reason.

`scripts/pipeline.py` is the Director. Its state lives in `W/pipeline_state.json` (W = `PROJECT/preview/<name>/`).

## The loop

```
python SKILL_DIR/scripts/pipeline.py init W --raw RAW [--reference REF ...] [--platforms youtube,shorts] [--audio-only]
python SKILL_DIR/scripts/pipeline.py next W          # prints the task card
   ... say "Now doing step N/11: <title>" to the user, read what the card lists, do the steps ...
python SKILL_DIR/scripts/pipeline.py done W <phase> --evidence key=value ...   # the review gate
   PASS -> the next card is printed.   FAIL -> the phase is sent back with the reasons; fix, run done again.
```

- **Announce every step** before starting it, in the user's language ("Now doing step 5/11: voice and audio").
  The user should always know where the edit is.
- **One task, one goal.** Do only what the card says. Do not start the next phase early "while you are at it".
- **Read what the card lists before working** (knowledge files, the style profile, `prefs.py show`). The user's
  preferences win over everything in every phase.
- **Self-review against the card's checklist**, then close it with `done`. The gate checks the proof (files,
  measurements, stills); a phase without proof does not close.
- **Skip only with a measured reason**: `pipeline.py skip W <phase> --why "..." --evidence ...`. The rough cut needs
  the removable seconds, the voice needs the measured spread (<= 2.5 dB), the style needs "no references".
  The shot list, QA and export can never be skipped. Every skip goes in the final report.
- **Sending work back**: when a later phase or the user finds a problem that belongs to an earlier phase,
  `pipeline.py reopen W <phase> --why "..."`. That phase and everything after it open again.
- **The export is locked**: `engine.py assemble` (without `--draft` / `--preview`) refuses to render while any
  phase before export is open. `--force` exists only for a user who explicitly wants to bypass it.
- `pipeline.py status W` shows the checklist at any time. A new session continues from the state file.

## The user's own files and instructions (requests)

Users often bring their own material with an instruction: "add this stock clip when I talk about the city", "put
my logo top-right for the whole video", "show this photo at 0:45", "use my intro music". Each one is a **request**
the Director tracks until it is visible in the video:

```
copy the file into PROJECT/raw/assets/ (never edit or move the original)
python SKILL_DIR/scripts/pipeline.py ask W "logo top-right, whole video" --asset PROJECT/raw/assets/logo.png --at "whole video"
```
- It gets an id (R1, R2 ...). Record every request in setup; a request that comes later (in the middle of the
  edit or after a review) is recorded the same way and automatically reopens the shot list and everything after it.
- **Shot list gate**: every request id appears in a row of `shot_list.md`, and its files are used in the plan.
  Which tool fits: full-screen stock footage, a photo, a screenshot -> `broll` beat (zoom, speed, fit); a logo,
  sticker, image or small clip on top of the edit -> plan `overlays` (position, size, time, opacity, fade);
  a screen recording with the speaker in a corner -> `pip`; their music -> plan `music` (ducked under the voice);
  their brand logo inside the graphics -> plan `logo`.
- **QA gate**: one still per request (`W/review/qa/R1.jpg` ...) that shows it where and when the user asked.
- Something that truly cannot be done (a file that will not open, a position that would cover the face for the
  whole video): tell the user why and offer an alternative, then `pipeline.py ask W --decline R3 --why "..."`.
  Never drop a request silently. The final report lists every request and where it is.
- Their files go into the edit only where they asked (or where it clearly helps when they said "use these
  somewhere"); the relevance and style rules still apply to how they are animated.

## The phases

| # | phase | goal | proof the gate checks |
|---|---|---|---|
| 1 | `setup` | tools installed and READY, preferences loaded, folders made, platforms known, every user file + instruction recorded as a request. First run on a machine: install everything (setup/install.py after the user's OK) | `check.py` READY, `platforms`, `prefs` |
| 2 | `roughcut` (Agent A) | silences, repeated words, false starts, bad takes out, best take kept. Clean footage: prove it and use it as it is. Audio only: build the visual base (`audio_to_video.py`) instead | `cuts.json`, transcript, `source` file |
| 3 | `style` (Agent B) | the reference video learned frame by frame and saved as the default style | `user/styles/<profile>.json` |
| 4 | `shotlist` | **the whole video planned before anything is built** (below) | `shot_list.md` with a row every <= 3 s, a valid plan |
| 5 | `voice` | clean, even, energetic, well paced; pitch unchanged | `spread` <= 2.5 dB, `pitch_cents` within +-10 |
| 6 | `graphics` | every graphic of the shot list, animated with real motion physics in the style | `engine.py check`, a clip per beat, a contact sheet per clip in `W/review/graphics/`, `loaded=motion-physics.md,...` |
| 7 | `transitions` | every scene change designed (most stay simple), living camera, grade | `W/transitions.md` row per change, stills in `W/review/transitions/` |
| 8 | `captions` (parallel) | synced, readable, in the style | the `.ass` file |
| 9 | `sfx` (parallel) | a sound only where something on screen causes it | `count` |
| 10 | `qa` | a full draft watched like the viewer: frames and audio | `qc.py` not FAIL, 8+ stills in `W/review/qa/` |
| 11 | `export` | final render, 9:16 if asked, QC, report | the files, `qc.py` on each |

## Parallel work, with or without subagents

`roughcut` and `style` do not depend on each other, nor do `captions` and `sfx`. `pipeline.py next` prints both
cards together.
- **The harness has subagents** (Claude Code, Codex, Antigravity's agent manager...): give each subagent one card,
  word for word, and wait for both before running `done`. The subagent must load the same knowledge files and
  preferences; it does not inherit yours.
- **No subagents**: do the two cards one after the other, in the order printed. Nothing else changes; no phase
  is ever dropped because it "would have run in parallel".

## The shot list (phase 4, the step that matters most)

Hand-written shot lists produce the best edits, so the Director makes one for every video, before any graphic
exists. `W/shot_list.md` is a table; each row starts with its time so the gate can count it:

```
| time | words | layout | on screen (in -> hold -> out, easing, frames) | camera | transition | sound |
|---|---|---|---|---|---|---|
| 0:00.0-0:01.4 | "This whole video..." | full speaker, chest up | caption pop, word by word | push 1.00->1.04 | - | riser in |
| 0:01.4-0:02.6 | "...was edited by AI" | split: graphic top | timeline card slides down 12 f outExpo, playhead runs | gimbal float | speaker shrinks into card 12 f | whoosh_soft |
```

- A row at least every 3 s, every 1-1.5 s in the first 5 s (the hook).
- Every graphic has a reason in the words (`graphics-and-sound-cues.md`), every sound a visible cause, every
  scene change a planned transition (`transitions.md`), the 9:16 framing rules (`formats-and-safe-zones.md`).
- Name the style and the preferences you applied in `--note` when closing.
- Then translate the table into `W/edit_plan.json` (beats on word times, `edit-plan.md`).

## What the Director does not change

The rules of the skill stay: relevance first (a tool is used only when this video needs it), the voice is always
checked, preferences beat references beat the baseline, never change the pitch, look at frames before claiming
anything. The Director only makes sure no step is forgotten and every step is proven.
