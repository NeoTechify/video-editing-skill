# Sound design: voice, sound effects, music

## 1. Voice first (scripts/audio.py)

- Target: clear, present, natural, consistent level. **Never change the pitch** (no asetrate, no pitch shift).
- `enhance --preset energetic` = high-pass 75 Hz, FFT denoise, -2 dB mud at 280 Hz, +2.5 dB presence at 3.2 kHz,
  light air, de-esser, gentle 2.8:1 compression, word emphasis (+2/-1.5 dB), then loudness -14 LUFS, peak -1.5 dBTP.
- `natural` for an already good mic; `podcast` for two voices / heavier compression, -16 LUFS.
- Prove it: `audio.py check ORIGINAL ENHANCED` -> pitch difference within +-10 cents, timing shift 0 ms.
- Energy comes from delivery (cut the pauses, faster pacing, emphasis) - not from processing harder.
  A slow speaker: `roughcut.py speed 1.05-1.2` (atempo keeps the pitch).
- Loud noise (fans, traffic): stronger `afftdn` (edit PRESETS) or ask the user for a cleaner take; heavy
  denoising makes voices watery.

## 2. Sound effects (sfx/ + sfx/sfx_catalog.json)

Every sound needs a visible cause at that frame. Read the catalog's `use` / `avoid` per sound.

| event on screen | sound ids | volume |
|---|---|---|
| full-screen graphic enters / scene change | `whoosh`, `whoosh_soft`, `swoosh_up`, `whoosh_big` (big) | 0.3-0.4 |
| card / icon / badge appears | `pop`, `pop_bright` (playful) | 0.35-0.45 |
| list row, check mark, UI press | `click`, `tick`, `mouse_click` | 0.4-0.5 |
| text line slides in | `swipe` | 0.3 |
| typing on screen | `typing` (fit to the typing length) | 0.3-0.35 |
| build-up into a reveal | `riser` (1-1.5 s before) -> `hit` / `boom` on the reveal | 0.45 / 0.6 |
| success, number lands, winner | `ding` | 0.3-0.35 |
| notification / message graphic | `notify` | 0.35-0.4 |
| bleep a word | `beep` trimmed to the word | 0.5 |
| logo sparkle | `shimmer` | 0.3 |
| money / price lands | `coin` | 0.35 |
| mistake, myth, red X (then `ding` on the fix) | `error` | 0.3 |
| tech / pixelated reveal | `glitch` | 0.3 |
| screenshot, photo, focus brackets lock | `shutter` | 0.4 |
| comedy freeze, "wait, what?" | `scratch` (once per video) | 0.4 |

The full cue sheet (graphic type -> when -> sound, plus timing rules): `knowledge/graphics-and-sound-cues.md`.

The engine adds default sounds per scene type; override per beat with `sfx` (see edit-plan.md), swap ids
globally with `sfx_map`.

### Trimming and stitching

- Need only part of a sound: `{"id": "whoosh_big", "at": 0, "trim": [0.2, 0.6]}` (start 0.2 s, 0.6 s long)
  or `python scripts/sfx.py trim whoosh_big 0.2 0.6 out.wav`.
- Need it longer: `{"id": "typing", "dur": 4.5, "loop": true}` or `sfx.py fit typing 4.5 out.wav`
  (repeats with crossfades). Join different sounds: `sfx.py stitch riser hit out.wav --crossfade 0.05`.
- Long whooshes (your own downloads are often ~2 s) usually need trimming to 0.4-0.8 s.
- Your own sounds: put licensed files anywhere and add them with `python scripts/sfx.py add FILE --category ... --use ...`;
  the reference analysis (`sound/` in its output) tells you which sounds a reference uses and when.
- More sounds from free libraries (for example Openverse, which indexes millions of openly licensed audio files):
  check each file's licence before adding it (CC0 needs nothing; CC BY needs a credit in the description; skip
  "non-commercial" for monetised channels), and record it with `sfx.py add ... --license`. They stay in the user's
  project, never in this repository.

### Rules

- Sound effects sit under the voice: never louder; most are 10-20 dB below the voice peak.
- Max ~1 noticeable effect per second. Skip sounds on micro moves. Silence makes the next sound matter.
- Vary similar sounds (alternate two whooshes) so repetition isn't obvious.
- Place the sound at the visual peak (whoosh slightly before the move's middle; pop exactly on the scale peak).
- Serious / sad topics: almost no sound effects.

## 3. Music (optional)

- Plan `music`: `{"file": "PROJECT/raw/music.mp3", "db": -22, "duck_db": 10}` - looped to length, faded in/out,
  automatically ducked under speech (sidechain). Without the plan: `sfx.py duck VOICE MUSIC OUT`.
- Levels: music bed -20 to -24 dB under the voice while talking; it may rise between sentences (the ducking does that).
- Mood: match the video (lo-fi/minimal for tutorials, upbeat for hype, ambient/cinematic for stories). No lyrics under speech.
- Only music the user owns or with a licence that allows it (the user supplies the file). This repo ships no music.
- Change music at section changes, not mid-sentence; end on a musical phrase or fade over 2-3 s.

## 4. Final mix targets (qc.py checks them)

- Integrated loudness -14 LUFS (YouTube, Shorts, Reels, TikTok), -16 for podcasts; true peak <= -1 dBTP.
- No silence longer than 1.5 s unless deliberate; no clicks at cuts (roughcut adds 12 ms fades).
