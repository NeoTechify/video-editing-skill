# Voice-only videos: a full video from just an audio file

For faceless channels, podcasts, narrations and voice notes: the user gives an MP3 / WAV / M4A (or a video whose
picture they don't want) and expects a finished video with motion graphics, animation, captions and sound effects.
There is no speaker to cut back to, so **the graphics carry every second**. Everything else in the pipeline
(rough cut, voice enhancement, styles, preferences, 9:16, QC) works exactly as for camera footage.

## The workflow

Work in `W = PROJECT/preview/<name>/` as usual.

1. **Make a source video from the audio**
   `python SKILL_DIR/scripts/audio_to_video.py AUDIO W/source.mp4 [--style NAME] [--size 1920x1080] [--image BG.png]`
   -> a soft, slowly moving gradient in the style's colours with the audio on it: the empty stage the graphics sit on.
   `--image` uses a brand background or a blurred thumbnail instead; `--still` stops all movement.
   For a vertical-first short: `--size 1080x1920`.
2. **Transcribe** `W/source.mp4` (`transcribe.py`, `--lang` for non-English). Read all of it.
3. **Rough cut** (`roughcut.py plan` / `render`): remove long pauses, retakes, "umm"s. A voice-only video tolerates
   even less dead air than a face video: keep pauses under ~0.4 s except before a big reveal.
4. **Voice** (even more important with no face): `audio.py report`, then `roughcut.py pace` for dragging or rushed
   sentences, then `audio.py enhance` to level every phrase (`natural` for a good mic, `podcast` for two voices).
   Pitch unchanged, as always. See "Voice delivery" in `sound-design.md`.
5. **Tag every sentence** (hook, list, number, tool, step, story, problem, fix, opinion, cta) and give each one a
   graphic from `knowledge/graphics-and-sound-cues.md`. That cue sheet is the main tool for this kind of video.
6. **Write the plan** with `"faceless": true`:
   ```json
   {"source": "W/cut.mp4", "faceless": true, "style": "clean-white", "voice": "W/voice.wav",
    "captions": {"on": true, "mode": "highlight", "max_words": 4}, "beats": [ ... ]}
   ```
   Then `engine.py check W/edit_plan.json`. With `faceless` it checks the voice-only rules: full-screen graphics
   on at least 70% of the time, no stretch of empty background longer than 2 s, no still graphic longer than 2.5 s,
   and no scene types that need a face (`split`, `namecard`, `punch`). Fix every `!!` line.
7. **Render, captions, assemble, 9:16, QC, report**: the normal steps 6-12 of the pipeline in SKILL.md.

## How to cover every second

- **Something new every 2-3 s, something moving every 1-2 s.** A 60 s voice-over needs roughly 20-30 visual changes:
  separate beats, plus items landing inside them (cards popping, a counter counting, words typing).
- **Follow the words.** Every list becomes `cards` / `checklist` / `agenda` with items landing on their spoken words
  (`"say"`); every number becomes a `stat` or `chart`; every tool or product becomes a card, an icon or a screenshot;
  every instruction becomes a `prompt` or a `wave` of steps; strong sentences become `kinetic` text.
- **Between graphics: kinetic text, not empty background.** When a sentence has no visual idea, show its key words
  with `kinetic` (3-8 words). The background alone may show for a moment between beats, never for long.
- **B-roll and images** carry stories and examples: the user's screenshots, screen recordings, product shots,
  or stock footage / photos they supply or allow (`broll` with slow `zoom` and `focus` so stills still move).
  Never invent a person's face or use material the user has no rights to.
- **Speaker-only scene types do not apply**: no `split`, `namecard`, `punch` (there is no face). Use `pill` and
  `lowerline` over b-roll or over the background instead.
- **Structure like any good video**: the hook graphic in the first 1-2 s (`intro` or a bold `kinetic` line with the
  biggest sound), a `title` per section, a recap (`cards` / `checklist`), a CTA `pill` at the end.
  `knowledge/hooks-and-retention.md` applies unchanged.

## Captions

Keep captions **on** for almost the whole video: viewers of faceless videos read along. With `"faceless": true`
captions stay on over cards, stats, charts, b-roll and the background, and hide only over text scenes (`kinetic`,
`title`, `intro`, `prompt`, `pill`, `lowerline`) where the words are already on screen. Turn them off for one
beat with `"no_captions": true`. `highlight` mode (the spoken word lit) suits narration best. Leave room: put
graphics in the upper two thirds so captions never cover them.

## Sound design matters more

With no face, sound effects and music give the video its energy.
- Every graphic lands on a sound (cue sheet), varied so repeats don't show; small sounds for parts, one main sound
  per graphic.
- The hook and the final reveal get the biggest sounds (`riser` -> `hit`, `whoosh_big`), nothing else does.
- Problem -> fix moments: `error` -> `ding`.
- A music bed helps more here than with a face: plan `music` with `db` -20 to -24 and `duck_db` 10 (the user supplies
  a file they may use; this repo ships no music). Check the user's preferences first: some never want music.
- Keep effects under the voice: the voice is still the story.

## Shorts from a voice-over

Make the source at 1920x1080 and export 9:16 with `reframe.py vertical` (as for any video), or start at
`--size 1080x1920` when the user wants only a vertical video. Keep the hook graphic in the first second.

## Before reporting

QC as usual, then look at the stills (`engine.py stills`): no frame should be just the background with nothing on it
for more than a moment, captions must never cover a graphic, and every number and name on screen must match the voice.
