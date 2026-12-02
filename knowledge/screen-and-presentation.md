# Screen recordings and presentation technique

## Editing screen recordings

1. Cut the waiting: loading, typing mistakes, mouse wandering. Speed up long typing/scrolling 2-4x (`broll` `speed`) or cut it.
2. Zoom to what matters: a screen at 1920x1080 is unreadable on a phone. Zoom 1.4-2.5x into the active area
   (`broll` `zoom` [1.0, 1.8] + `focus` {x, y}) as the cursor gets there; zoom back out when context matters.
3. Point at things: `remotion` `Callout` (dim the rest, outline the box, label) on the spoken word.
   Max one callout at a time, 1.5-3 s each.
4. Keep the cursor visible and slow; add `mouse_click` sounds on real clicks (quiet, 0.4-0.5).
5. Blur private data (emails, keys, names) - a `remotion` overlay box or an ffmpeg `boxblur` region.
6. Show the speaker as `pip` when they explain; full screen when the screen is the point.

## Presentation / explainer technique

- Show, then tell: the visual lands just before the sentence that explains it.
- Build complex screens step by step (one element per spoken point), never all at once.
- Repeat the structure: a chapter title -> 2-4 points -> back to the speaker -> next chapter.
- Summaries at the end of sections (checklist of what was covered) help retention.
- Use the same position for the same kind of information (numbers always centre, steps always left list).

## Slides from the user

If the user gives slides (PDF/images), use them as `broll` stills with a slow push and callouts instead of
recreating them - unless they ask for a redesign.
