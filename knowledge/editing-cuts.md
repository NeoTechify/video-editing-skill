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

A cut between two parts of the same shot. The same framing on both sides makes the head "jump": viewers feel the
cut and the edit looks rough. Hide them unless the style wants them visible:
- **change the framing at every join** (the standard fix): plan `"jumpcuts": "W/cuts.json"` (the rough cut's file;
  after `roughcut.py pace` give a list of join times on the paced timeline instead). The engine frames every other
  piece a little tighter (1.0 / 1.08, `"jumpcut_zoom"`), so each join reads as a cut to a closer shot. Pieces under
  0.8 s keep their framing; joins inside a planned `punch` are left to the punch;
- add a real punch-in (1.12-1.18 `cut`) on the strongest lines on top of that;
- cover them with a graphic or b-roll when the jump is ugly (head moves a lot);
- leave them visible in vlogs/shorts - they are part of the style.

## The camera never stands still (living camera)

A locked-off talking-head shot looks like a webcam. Professional talking-head edits keep the frame alive on every
speaker shot, all the time: a slow push in or out plus a gentle float, as if the camera were on a gimbal or held by
a steady operator. The speaker's face stays where it is in the frame; the *camera* moves around it.

The engine does this by default on all speaker footage (plan `"camera": "gimbal"`):
- **slow push**: the frame breathes in and out by about 3.5 % over 17 s, never stopping;
- **gimbal float**: a smooth, non-repeating drift of about 10 px sideways, 7 px up and down and a hint of roll
  (0.15 degrees) - felt more than seen;
- punch-ins, jump-cut framing and split / pip face cards ride on top of it, and it carries into the 9:16 export.

Settings: `"camera": "push"` (only the slow push, for calm or serious videos), `"camera": "off"` (a locked-off look the
user asked for; faceless videos default to it, their background already moves), `"camera_strength"` 0.5-1.5
(0.6 for calm interviews, 1.2-1.5 for energetic shorts). Never so strong that it reads as shaky footage.
Full-screen graphics follow the same rule in their own way: something is always moving (`motion-physics.md`
section 8 "Every frame moves": a slow push, items still settling, a drifting background). No frame of the video is still
for a full second.

## Topic word behind the speaker (`behind` beat)

The first time the speaker names the video's main topic ("Claude", "Notion", "YouTube growth"), the topic word
slams in BEHIND the person - huge, partly hidden by their head - with a boom on the landing. It tells the viewer in
one second what the video is about and looks expensive.

```json
{"id": "b03", "type": "behind", "t": 4.62, "dur": 2.5, "text": "Claude"}
```
- `t` = the start of the spoken word (from the transcript), so the slam lands ~0.2 s into it with the boom.
- **Once per video** (the main topic, its first mention; maybe once more for a second big name in a long video).
  Not for every keyword: it stops being special.
- Only on a speaker shot (no full-screen graphic over it), 2-3 s long, 1-2 words. **Every letter must stay
  inside the frame** (on 9:16 put two words on two lines and keep `width` <= 0.9); the head covers part of the word,
  the frame edge never does. Make the landing hit hard: a short `cut` punch-in (1.05) on the same frame and the boom. `color` defaults to the style's
  accent; `width` (0.56 of the frame, so it also fits the 9:16 crop), `y` (0.30 = behind the head), `font`.
- **Only with a clean cut-out.** Check stills at the landing and 0.5 s later: if letters show through the head or
  hair, or the head edge looks torn, do NOT ship it. Install `rembg` and redo it, or replace the beat with a
  "brand drop" scene (`graphics-and-sound-cues.md`): its own full-screen scene with the logo falling in.
- The person is cut out with `rembg` when it is installed (`pip install rembg`, best edges), otherwise with OpenCV
  GrabCut from the face position (works well on a calm background). Look at the stills: if the edges are poor,
  install rembg or drop the beat.
- Sounds: `whoosh_soft` in, `boom` + `hit` on the landing (default).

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
