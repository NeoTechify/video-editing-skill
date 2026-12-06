# Cuts, jump cuts, punch-ins, reframing, speed ramps, slow motion

## Rough cut (scripts/roughcut.py)

- Silences: any gap > 0.45 s between words is shortened to ~0.18 s (keeps breath, removes dead air).
  Calm/documentary content: `--max-gap 0.7 --keep-gap 0.3`. Shorts / hype: `--max-gap 0.3 --keep-gap 0.12`.
- Fillers (um, uh, erm, hmm + common Bangla/Hindi ones) are removed when they stand alone.
- Stutters ("the the") and retakes (the speaker restarts a phrase, or repeats a whole sentence) keep the LAST take.
- Always read `cuts.txt`: a deliberate repetition ("again and again", a rhetorical repeat) can look like a retake.
  Restore it by putting the range back into `keep` in `cuts.json`.
- Never cut inside a word; keep 40-80 ms of room before and after words (the script does).

## Jump cuts

A cut between two parts of the same shot. Fine on YouTube - it signals pace. Hide or use them:
- alternate a punch-in (1.12-1.18 `cut`) on every 2nd-3rd jump cut so the framing changes;
- cover them with a graphic or b-roll when the jump is ugly (head moves a lot);
- leave them visible in vlogs/shorts - they are part of the style.

## Punch-in / punch-out zooms (`punch` beats)

| mode | values | use |
|---|---|---|
| `cut` | jump to 1.12-1.18 instantly | emphasis, a joke, a strong claim, hiding a jump cut |
| `push` | ease 1.00 -> 1.06-1.12 over the beat | building tension, story, keeping a long face shot alive |
| punch-out | back to 1.0 on the next cut | release after the emphasis |

Max ~1 punch every 4 s on the same shot; alternate push and cut. Centre = plan `face` (eyes stay in frame).
Footage is upscaled 2x before zooming; above 1.25 on 1080p footage it gets soft.

## Dynamic reframing

- 16:9 -> 9:16: `reframe.py vertical` crops around the face; `--track` follows a moving speaker with a calm
  virtual camera (moves only when the face leaves a dead zone). Graphics are fitted, not cropped.
- Within 16:9: reframe tighter on emotional lines (punch) and wider on explanations.

## Speed ramps and slow motion (b-roll)

- `broll` `speed`: 0.5 = half speed (slow motion), 2 = double. Slow motion looks smooth only from footage
  shot at 50-120 fps; 24-30 fps footage slowed below 0.7 stutters (use 0.75-1.0 or leave it).
- Speed ramp (fast -> slow on the action moment): split the b-roll into two beats, e.g. 2.0x then 0.5x, with a
  whoosh on the change.
- Never change the speed of the talking voice in a ramp. Pacing the talk: `roughcut.py pace` speeds dragging sentences one by one (pitch kept; `--base 1.05-1.15` for a slow speaker overall), `roughcut.py speed` changes the whole video.

## Cutting on action and on the beat

- Cut on a movement (a hand gesture, a head turn) - the motion hides the cut.
- With music: cut on beats or bars for montages; for talking content the voice rhythm wins over the music.
- J-cut / L-cut: let the next shot's audio start before its picture (J) or the previous audio continue (L)
  for natural b-roll transitions.
