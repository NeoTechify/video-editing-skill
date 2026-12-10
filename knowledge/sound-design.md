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

### Voice delivery: even, energetic, well paced (never skip this)

A great edit with a flat, uneven voice still feels amateur, so the voice is always *checked*. It is only *changed*
where the check shows a problem: a recording that is already even and well paced gets a light `natural` polish or
nothing (`"voice": "original"`). Do it in this order and report what changed (and what you chose not to change):

1. **Listen with numbers first**: `python scripts/audio.py report W/cut.mp4 --transcript W/transcript_cut.json`.
   Every sentence gets its loudness against the speaker's median and its speaking rate against their median:
   - `LOUD` / `QUIET` (more than 3 dB off): said too loud or too soft -> fixed by levelling (step 2).
   - `SLOW` (under 0.82x the median rate): dragging -> first check the rough cut removed the pauses inside it, then pace it (step 3).
   - `FAST` (over 1.25x): rushed -> slow it a touch (step 3) or give it a graphic that lets it breathe.
   - the overall "phrase loudness spread": even <= 2.5 dB, uneven above 3.5 dB.
2. **Level and polish**: `audio.py enhance W/cut.mp4 W/voice.wav --preset energetic`. Levelling ("riding the fader")
   brings every phrase toward the median loudness (up to +8 / -6 dB, smoothed, pauses never boosted), then emphasis,
   then -14 LUFS. It prints the spread before -> after; after should be <= 2.5 dB. `audio.py check` proves the pitch
   did not move.
3. **Pace sentence by sentence** only when the report shows SLOW or FAST lines, or the whole talk is slow:
   `python scripts/roughcut.py pace W/cut.mp4 W/transcript_cut.json W/pace [--base 1.05]` -> `W/pace/paced.mp4` and
   `transcript_paced.json` (use both from now on, then run step 2 on `paced.mp4`). Dragging sentences are sped up
   toward the speaker's own median rate (max 1.25x), rushed ones slowed a little (min 0.92x), `--base` speeds the
   whole talk on top (1.05-1.15 for a slow speaker). Speed changes happen in the pauses between sentences and never
   jump by more than 0.2x between neighbours; atempo keeps the pitch.
   Decide like an editor, not a formula: a deliberate slow line (emotion, a big reveal, a key number) stays slow;
   hype, lists and "how to" steps can go faster. Put those choices in `pace_rules.json`
   (`[{"say": "words of the line", "speed": 1.0, "why": "emotional"}]`) and pass `--rules`. Preview with `--dry`.
   For shorts and hype edits use `--preset punchy` (more presence and air, denser compression, stronger
   emphasis): a voice that is "even but flat" is not finished. Compare `energetic` and `punchy` on the hook and
   pick the one that sounds forward and alive without harshness.
4. **Energy comes from delivery and edit together**: shorter pauses (rough cut), pacing (step 3), levelling and
   emphasis (step 2), and then graphics, punch-ins and sound landing on the stressed words. Never pitch-shift or
   over-compress to fake energy.
5. **Report it** to the user: "voice: levelled (spread 5.2 -> 1.6 dB), 3 slow sentences sped up (1.1-1.2x), whole
   talk 1.05x, -14 LUFS, pitch unchanged". `engine.py check` flags a plan with no `voice`, and `qc.py` warns when the
   finished video's voice is still uneven (spread above 3.5 dB).
   Leave the voice untouched only when the user asks (`"voice": "original"`).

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
- Tutorials and explainers: 4-6 effects per minute, each on a visible click, drop, tick or reveal (30 a minute is noise).
- Need room between topics? Insert short silences after sentences (~0.85 s gap, 1.4 s at a chapter change, starting
  ~0.12 s after the last word) instead of cutting words or speeding the voice up.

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
