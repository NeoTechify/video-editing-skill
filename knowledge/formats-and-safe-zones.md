# Formats, export settings and safe zones

| platform | aspect / size | fps | length | loudness | notes |
|---|---|---|---|---|---|
| YouTube | 16:9, 1920x1080 (or 3840x2160) | source fps (24/25/30/60) | any | -14 LUFS | H.264 CRF 17-18, AAC 192-320k, +faststart |
| YouTube Shorts | 9:16, 1080x1920 | 30 or 60 | <= 60 s (up to 3 min allowed) | -14 | hook in 1 s |
| Instagram Reels | 9:16, 1080x1920 | 30 | 15-90 s | -14 | cover frame matters |
| TikTok | 9:16, 1080x1920 | 30 | 15 s - 10 min | -14 | big captions |
| LinkedIn / X | 1:1 1080x1080 or 16:9 | 30 | < 2-3 min | -14 | captions on (muted autoplay) |

`engine.py assemble` writes 1920x1080 H.264 + AAC. `reframe.py vertical --aspect 9:16 | 1:1 | 4:5` makes the others.

## Safe zones

16:9: title-safe 5 % each side (96 px horizontal, 54 px vertical); keep captions >= 90 px above the bottom.

9:16 (1080x1920): the app UI covers
- top ~12 % (230 px): username/search,
- bottom ~20-25 % (380-480 px): caption text, buttons, music line,
- right ~12 % (130 px) from 40 % to 85 % height: like/comment/share buttons.
Keep all text and faces inside x 64-950, y 230-1440. `reframe.py` puts captions at ~30 % from the bottom.

## Native vertical edits (the raw is already 9:16)

When the footage itself is vertical (a phone or a vertical camera), edit at 1080x1920 from the start; never design
for 16:9 and shrink it. Lessons from real shorts that came out "generic":
- **Framing**: show the speaker from the head to at least the middle of the chest, better to the belly. Vertical
  footage is usually framed tight already, so zooms must stay small: `max_zoom` 1.04-1.08, `camera_strength` 0.6-0.8,
  punch-ins 1.04-1.06 and short (1-2 s, then back to wide). A head-and-neck crop for most of the video is wrong.
- **Graphics fill the frame**: every full-screen graphic uses 80-90 % of the width; titles 80-110 px, items 48-64 px,
  labels never under 36 px on a 1080 px wide frame. A card that covers a fifth of the screen with 25 px text on a
  white page is unreadable on a phone and looks empty. If a graphic has 2 items, make them huge, not small.
- **Speaker + graphic** (the look of top creators' shorts): graphic in the top half; under it the caption line;
  the speaker in a rounded card (radius 36-44, width 80-88 % of the frame, aspect about 1:1.05, bottom margin
  60-90 px). The card shows the WHOLE vertical frame scaled down (scale the source to the card width and crop
  only a little top / bottom), so the speaker is seen from above the head to the chest, like the full shot,
  just smaller. Keep 5-8 % headroom: the head never touches or leaves the card edge. Never a face-only crop
  in the card, never a zoom inside the card. The same rule for any "screen inside the edit" (an editor preview
  monitor, a phone mockup): it shows the full shot scaled down, never a tight crop of the face.
- **Captions**: `"mode": "pop"`, `"canvas": "1080x1920"`, size 95-110, uppercase, outline 6-8, 1-3 words
  (`max_chars` 14), key words in the accent colour and bigger; placed at 60-68 % of the height (`margin_v` 560-700),
  never over the face. Plain thin white words in the middle are the "generic" look.
- **Hook (first 3-5 s)**: something big happens in the first second (topic word behind the speaker, a punch-in on
  the first stressed word, a pop caption, a sound); by 5 s the viewer has seen 3-4 visual changes.
- **One theme**: do not switch from a light to a dark look in the middle unless it marks a clear chapter.
- **Nothing still**: a graphic that holds for more than 2.5 s without a new item, a counter or a slow push is dead
  air; split long holds or add the next item on its spoken word.

## Face auto-crop for 9:16

`reframe.py vertical`: speaker shots are cropped around `face` (or tracked with `--track`); full-screen graphics
are fitted to the width over a blurred copy so no text is cut. For graphics designed natively for 9:16, build a
second plan with vertical layouts (bigger text, stacked instead of side by side) - worth it for important shorts.

**Speaker + graphic at the same time (split, pip, screen + face): graphic on TOP, speaker BELOW.** This is a fixed
rule for 9:16. The top part shows the graphic / screen recording full width; the bottom part shows the speaker,
framed from the original footage with the face in the upper-middle of that area. Never shrink the 16:9 side-by-side
layout into the middle of the frame, and never put the speaker on top. `reframe.py vertical --plan` does this
for every `split` and `pip` beat (it needs plan `source` to frame the speaker). Every layout change fades over
0.25 s (`--fade`), never a hard switch.
