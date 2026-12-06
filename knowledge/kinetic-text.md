# Kinetic typography and animated captions

Text entrances, stagger gaps (letters 1f, words 2-3f, lines 3-5f at 30 fps), reading times and the kinetic camera:
[motion-physics.md](motion-physics.md) sections 4.3, 6.5, 7.5 and 9.11.

## Kinetic text (full-screen words)

Words appear exactly when they are spoken - the viewer reads and hears at the same moment.

- Use for: hooks, punchlines, key sentences, definitions, the one sentence a viewer should remember.
- Avoid for: long sentences (> 10-12 words), every line of the video (it becomes a lyric video), lists (use cards).
- Timing: each word lands 0.05-0.1 s before it is spoken (engine does this from the transcript).
- Size: 1-4 words -> 160-200 px; 5-8 words -> 110-140 px; break lines with `/` at natural pauses.
- One or two accent words (`*key*`), usually the noun or number that carries the meaning.

### Entrances (pick one per video and keep it)

| entrance | values | feel | theme |
|---|---|---|---|
| blur-rise | blur 12-14 px -> 0, y +10-22 px -> 0, opacity 0 -> 1, 0.4 s, expo.out | soft, modern, tech | white, dark |
| mask-rise | word slides up out of a clipping mask, yPercent 110 -> 0, 0.12-0.34 s, power4.out | punchy, editorial | cream |
| pop | scale 0.6 -> 1, opacity 0 -> 1, 0.25 s, back.out(1.6) | playful, shorts | any |
| typewriter | characters appear at 25-40 chars/s with a cursor | code, prompts | prompt scene |
| slide | x +40 px -> 0, 0.3 s, power3.out | calm, corporate | any |

Rules: same entrance for every word of a line; stagger by the speech, not by a fixed number; no exit animation
needed if the next shot cuts in; overlays over the face exit in 0.2-0.25 s (blur/fade).

### Scaling, rotation, tracking

- Scale emphasis: the accent word scales 1.0 -> 1.12 -> 1.0 over 0.3 s when spoken. Once per screen.
- Rotation: only small (-4 to 4 deg) for playful/shorts styles, settles to 0 with a spring. Never rotate body text.
- Tracking animation: letter-spacing 0.4 em -> 0 over 0.6 s for cinematic titles (slow, power2.out).
- A slow push on the whole text block (scale 1.00 -> 1.04 over the beat) keeps it alive without distraction.

## Animated captions (over the speaker)

Captions are shown only while the face is visible (graphics carry their own text).

| mode | look | use |
|---|---|---|
| `reveal` (default) | words appear one by one as spoken, blur-in 0.2 s | YouTube explainers, clean styles |
| `highlight` | the whole group is visible, the spoken word turns accent colour (karaoke) | shorts, podcasts, energetic |
| `static` | the group appears at once | calm, documentary, accessibility |

Numbers: 2-5 words per group (`max_words` 4, `max_chars` 26 in 16:9; 3 / 18 in 9:16), 64-80 px semibold,
white with a 4-5 px dark outline or soft shadow, bottom centre. Group breaks at punctuation and pauses > 0.3 s.
Keyword colour via `acc_words` (product names, numbers, the topic). Uppercase only for bold/shorts styles.
Non-Latin languages: set `captions.font` to the script's font family (see typography.md) and add it to `fonts`.

Bad: 2 lines of 12 words, white on a white wall, no outline; captions on top of a full-screen graphic that
already shows the same words; every word a different colour.

## Tools

- HyperFrames scene template (`kinetic`, `title`, `pill`, `lowerline`, `split` kinetic panel) - default.
- Remotion `KineticTitle` composition for a different look (`type: remotion`, `composition: KineticTitle`).
- Captions: `engine.py captions` (ASS subtitles burned by FFmpeg; `--mov` gives a transparent overlay for NLEs).
