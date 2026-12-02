# B-roll, split screen and picture-in-picture

## B-roll selection

- Use b-roll when the words name something visible: a place, product, action, screen, result, a "look at this".
- Source order: 1) the user's own clips in `raw/` (best), 2) screenshots/screen recordings they gave you,
  3) generated graphics. Stock footage only if the user provides it or a licence that allows it.
- Match: what is said = what is shown, within the same 0.5 s. Generic "people typing" stock adds nothing.

## B-roll placement (`broll` beats)

- Start on the noun it shows (or 0.2 s before); hold 1.5-4 s; return to face/graphic on the next idea.
- Keep the voice running under it (it is a cutaway, not a new scene).
- Add a slow push (zoom [1.0, 1.06]) on stills and static shots; `fit: contain` for screenshots that must not be cropped.
- 2-3 b-roll shots in a row make a mini montage; vary shot sizes (wide, medium, close).

## Split screen (`split`)

Face in a rounded card on the left (about 44 % of the width), a graphic on the right.
- Use for personal lines that still carry information: opinion + 3 points, a story + a number.
- Right panel types: `kinetic` (key words of the sentence), `list` (✓/✗ points), `cards` (2-4 icons), `stat`.
- Never two splits with the same panel type back to back. A slow push on the face keeps it alive.
- Ending a split into full face: the card grows to full screen (automatic morph, 14 frames).

## Picture-in-picture (`pip`)

Screen recording or b-roll full frame, the speaker in a small card (default bottom-right 420x400).
- Use for tutorials and demos where the screen matters but the person keeps talking.
- Put the face card where the screen has least information (usually bottom-right; move with `card`).
- Combine with `remotion` `Callout` overlays to point at UI parts.

## Side-by-side comparisons

Two clips or images next to each other: build as `compare` (graphic) or two `broll` images in a custom
Remotion composition. Label each side; highlight the winner.

## Bad

- B-roll that contradicts the words. B-roll covering the person during an emotional line.
- A PiP face so small that the expression can't be read (< 300 px tall at 1080p).
