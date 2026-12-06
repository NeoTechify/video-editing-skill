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
