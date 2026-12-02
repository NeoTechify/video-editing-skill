# Typography for video

Text in video is read in motion, often on a phone, for 1-3 seconds. Every rule here serves fast reading.

## Font families

| role | good free choices (OFL) | when |
|---|---|---|
| clean sans (default) | Inter, Manrope, DM Sans, Plus Jakarta Sans | tech, tutorials, explainers, captions |
| heavy display | Montserrat Black/ExtraBold, Anton, Archivo Black, Bebas Neue (caps only) | hype, opinion, shorts hooks, big numbers |
| editorial serif | Source Serif 4, Playfair Display, Fraunces, Instrument Serif | storytelling, premium, documentary, quotes |
| mono | JetBrains Mono, IBM Plex Mono | code, commands, prompts, terminals |
| non-Latin | Hind Siliguri / Noto Sans Bengali (Bangla), Hind / Noto Sans Devanagari (Hindi), Cairo / Noto Sans Arabic | always use a font made for the script; Latin fonts render boxes or wrong shapes |

Bundled in `assets/fonts`: Inter (400-700), Montserrat (700-900), Source Serif 4 (400-500). More scripts:
`python setup/install.py --yes --fonts bengali,devanagari,arabic` -> `assets/fonts/extra/`.
Rule: **max 2 families per video** (one display + one body; mono only for code).

## Weights and sizes (1920x1080; scale x1.0 for 9:16 at 1080 wide, but keep lines shorter)

| element | size px | weight | notes |
|---|---|---|---|
| hero word / big number | 180-280 | 500-900 | one per screen |
| headline | 88-140 | 500 (clean) / 800-900 (bold caps) / 400 (serif) | <= 7 words, 1-2 lines |
| card label | 38-48 | 600 | 1-3 words |
| body / list item | 36-44 | 500 | <= 6 words per line |
| caption | 64-80 | 600 | 2-5 words per group |
| small caps label / kicker | 24-30 | 600 | letter-spacing 0.18-0.24 em, uppercase |
| footnote / source | 22-26 | 400 | muted colour |

Minimum readable size on a phone: ~32 px at 1080p. Nothing important below that.

## Hierarchy

Three levels at most on one screen: **kicker** (small, accent or muted, caps) -> **headline** (big, ink) ->
**support** (medium, muted). Size steps of at least x1.5 between levels; weight alone is not enough.
The eye goes: biggest -> highest contrast -> accent colour. Put the one word that matters in the accent colour.

## Position and alignment

- Centred text for single statements, titles, kinetic lines. Left-aligned for lists, steps, anything with 3+ lines.
- Keep a title-safe margin: 5 % of width (96 px) on the sides, 5-8 % top/bottom in 16:9.
  For 9:16 keep text between 12 % and 75 % of the height (app buttons cover the bottom ~20 % and the right edge).
- In `split`, text lives on the right half; keep it left-aligned and away from the face card.
- Captions: bottom centre, ~10 % above the bottom edge in 16:9; ~30 % above the bottom in 9:16.

## Spacing

- Line height: 1.0-1.1 for big display text, 1.3-1.45 for body text.
- Tracking: tighten big text (-0.02 to -0.04 em); open small caps (+0.15 to +0.25 em). Never track lowercase body text wide.
- Space between items in a list >= 0.6 x the item text size. Group related things closer than unrelated ones.

## Highlighting important words

- Accent colour on 1-2 keywords per screen (`*word*` in plan text).
- Other tools: a marker swipe behind the word, an underline that draws in, a circle drawn around it, scale up
  1.1-1.2 when spoken, or a weight change (500 -> 800). Pick ONE method per video and stay with it.
- Don't highlight filler words ("the", "and") or more than 30 % of a line.

## Contrast and legibility

- Text/background contrast at least 4.5:1 (body) and 3:1 (very large). Dark ink on light, or white on dark.
- Text over video: add a soft shadow (0 2px 12px rgba(0,0,0,.45)) or a 4-5 px outline (captions), or a
  semi-opaque box; never thin white text on a bright busy shot.
- Avoid pure #000 on pure #FFF for large areas: use near-black (#141210) / off-white (#F4F2EE) - softer on video.

## Built-in themes

| theme | background | display font | accent | feel |
|---|---|---|---|---|
| `white` | white -> ice blue corners | Inter Medium, tight | coral #D97757, blue #3B82F6 | clean tech explainer |
| `dark` | warm near-black + coral glow | Source Serif 4 headings, Inter labels | coral #D97757 | cinematic, premium |
| `cream` | off-white + yellow glow | Montserrat Black CAPS | gold #D4A20B | bold, loud, opinion |

Any theme can be recoloured / refonted with `vars` (see `edit-plan.md`) - that is how learned styles apply.

## Good / bad

- Good: "3x *faster*" - 2 words, 200 px, the number in ink, "faster" in accent, centred, 1.8 s on screen.
- Bad: a 25-word sentence in 40 px centred over the speaker's face for 1.2 s.
- Good: list of 4 tools, left-aligned, icon + 1-word label each, landing on their spoken words.
- Bad: three fonts, two accent colours, everything bold.
