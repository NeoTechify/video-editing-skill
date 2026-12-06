# Scene transitions

How to make a transition seamless (cut at peak speed, keep the direction, ease-in out / ease-out in, on the downbeat)
and a catalogue of 13 types: [motion-physics.md](motion-physics.md) section 11.2.

Most professional talking-head edits use **hard cuts**. A transition must mean something (time passes, a new
section, a change of place) or carry energy (shorts, hype). Default in the engine: 8-frame dissolve between
graphics and face, hard cuts between graphics, face card grows to full screen after a split.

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

Rules:
- One or two transition types per video, used consistently. Fancy transitions between every shot = amateur.
- The sound effect belongs to the transition's peak (whoosh starts ~0.1 s before the visual peak).
- Never transition in the middle of a word; cut between words.
- Before a big transition (new chapter), a tiny pause (0.2-0.3 s) in the voice makes it land.
- After `assemble`, the flash check must say `clean`: a 1-6 frame glimpse of raw footage between two graphics is a bug.
