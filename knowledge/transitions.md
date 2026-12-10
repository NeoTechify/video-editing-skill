# Scene transitions

How to make a transition seamless (cut at peak speed, keep the direction, ease-in out / ease-out in, on the downbeat)
and a catalogue of 13 types: [motion-physics.md](motion-physics.md) section 11.2.

Most professional talking-head edits use **hard cuts**. A transition must mean something (time passes, a new
section, a change of place) or carry energy (shorts, hype). Default in the engine: 12-frame (0.4 s) dissolve
between graphics and face, hard cuts between graphics, face card grows to full screen after a split.

## The zoom-out in, zoom-in out pattern (shorts, high energy)

The most engaging default for speaker <-> graphic edits in shorts. Every speaker scene ENTERS by pulling back
(the shot starts at 1.12 and eases to 1.0 in 12 f, `outExpo`, with 4 f of motion blur) and LEAVES by pushing in
(1.0 -> 1.15 in 8 f, `inCubic`, motion blur) straight into the next scene, which itself starts slightly zoomed
(1.08 -> 1.0) so the movement carries across the cut. One `whoosh` on each cut frame (vary them).
Graphic scenes do the same in their own space: in = scale up from 0.9 with blur, out = scale to 1.1 + fade.
Never a plain hard switch from a graphic to the speaker.

## Smooth, never "slammed"

**Never change scene in the middle of a sentence**, and let the outgoing scene rest on its finished state first
(0.8-1.2 s after the last word, 1-2 s at a topic change). If the voice gives no room, insert a pause in the voice
(silence after the sentence) instead of cutting early (`tutorial-scenes.md` "Pacing and rest").

A scene change feels abrupt ("it just jumps") when the frame changes with nothing carrying the eye. Check every
change against this list:
- **Face <-> full-screen graphic**: dissolve 10-15 frames (`"transition": 12`, the default). 6-8 frames only for
  fast hype edits; 0 only when the style is hard cuts on purpose.
- **Jump cuts in the talking footage** (rough-cut joins): change the framing at each join (`"jumpcuts"`, see
  `editing-cuts.md`). Same framing on both sides of a join is the main reason an edit looks "cut".
- **Graphic -> graphic**: the outgoing graphic animates out (ease-in) while the next one animates in (ease-out),
  or both share a moving element (a card that becomes the next scene). Never one still graphic replaced by another.
- **Motion carries the cut**: something is moving on both sides (a slow push, items still settling); a cut from a
  frozen frame to a frozen frame always jumps.
- **Sound bridges it**: a soft whoosh across a section change, or the music running through; the voice never cuts
  mid-word.
- **9:16**: layouts fade into each other (`reframe.py --fade 0.25`); see `formats-and-safe-zones.md`.

| transition | duration | when | how |
|---|---|---|---|
| hard cut | 0 | default between almost everything | `transition: 0` or beats back to back |
| short dissolve | 6-9 frames | graphic <-> face, softens the change | plan `transition` (default 8) |
| card grow / shrink (morph) | 12-16 frames | split -> full face; face -> split | automatic |
| zoom-through | 0.35 s | into a new section; intro exit | built into `intro`; custom in Remotion |
| whip pan | 0.2-0.3 s + motion blur | energetic shorts, "meanwhile" | Remotion/HyperFrames block + `whoosh_big` |
| wipe / shape reveal | 0.3-0.5 s | chapter change, playful | HyperFrames registry transitions |
| match cut | 0 | the same shape/position continues in the next shot | plan the layouts so elements line up |
| flash / white frame | 1-2 frames | before a big reveal, max once | custom |
| glitch | 0.2-0.4 s | tech/gaming tone only | HyperFrames registry |

## Transition pass (do it for every plan; most answers will be "cut")

Defaults only dissolve between full-screen graphics and the face. Good transitions are chosen. Before rendering,
list every scene change in the plan and decide each one:

1. **What does this change mean?** Same idea continues -> hard cut (or the face card morph). New section / chapter
   -> a motivated transition (zoom-through, wipe, push, card shrink) with a `whoosh` or `swoosh_up` on its peak.
   A reveal or hook payoff -> riser into a flash or a punch. A change of place or time -> dissolve or whip.
2. **One house set**: pick 1-2 transition types for sections plus hard cuts/dissolves for everything else, and use
   them the same way every time (the 3 + 1 rule: the fourth may be bigger).
3. **Timing**: the transition sits between words (never mid-word), in or just after a pause; its peak lands on a
   phrase start; length fast 1/2 beat, medium 1, slow 2 (`motion-physics.md` 7.10). Before a big one, a 0.2-0.3 s
   pause in the voice (keep it in the rough cut).
4. **Motion**: outgoing side ease-in, incoming side ease-out, cut at peak speed with blur, same direction across the
   cut, the frame never stops (`motion-physics.md` 11.2).
5. **Sound**: every non-cut transition gets exactly one sound on its peak (`whoosh` family, `shutter` for screenshot
   cuts, `glitch` only for tech); hard cuts get none. Vary repeated whooshes.
6. **Write it down**: add `"note": "transition: zoom-through into chapter 2"` on the beat that starts after it, set
   the plan's `transition` (frames of dissolve, 0 = hard cuts), and give section-start beats the transition sound in
   `sfx` if the default does not fit.
7. **Check after assembling**: the flash check says `clean`, and the stills around each change look intended.

Rules:
- One or two transition types per video, used consistently. Fancy transitions between every shot = amateur.
- The sound effect belongs to the transition's peak (whoosh starts ~0.1 s before the visual peak).
- Never transition in the middle of a word; cut between words.
- Before a big transition (new chapter), a tiny pause (0.2-0.3 s) in the voice makes it land.
- After `assemble`, the flash check must say `clean`: a 1-6 frame glimpse of raw footage between two graphics is a bug.
