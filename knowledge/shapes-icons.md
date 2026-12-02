# Shapes, geometric elements, icons and illustration

## Shapes

- Vocabulary: rounded rectangle cards (radius 16-28 px), pills (full radius), circles, thin lines (2-4 px),
  dotted paths, soft glows. One radius family per video.
- Shape animation: draw-on strokes (dashoffset 0.3-0.6 s), scale-in from 0.85 with a fade, wipes (clip-path
  inset 100% -> 0), morph between two shapes only for a deliberate transition.
- Use shapes to: frame text (cards), connect ideas (lines/arrows), point (underline, circle, arrow), separate
  sections (dividers), add depth (blurred blobs/glows in the background, very low contrast).
- Hand-drawn accents (circle around a word, underline, arrow) feel human: stroke 4-6 px, accent colour, drawn in
  0.4-0.6 s `power2.inOut`, used max once per screen.

## Icons

- Bundled: `assets/icons/` - about 2,400 lucide icons (ISC licence), line style, `currentColor`.
- One icon style per video (all line, or all filled). Same stroke width (2-2.5 px at 24 px), same size per row.
- Size: 56-96 px in cards, 120-160 px as a hero. Inside a tinted square/circle (accent at 10-15 % opacity) they read better.
- Icon animation: pop (scale 0.6 -> 1, back.out 1.6, 0.3 s), draw-on strokes (0.5 s), a small rotate-in
  (-15 deg -> 0). Never loop an icon animation while text is being read.
- Product/app logos: use the real logo from the user's files only (trademarks); otherwise a neutral icon.
- Find an icon: `ls assets/icons | grep -i <word>` (e.g. `chart`, `user`, `video`, `mic`, `lock`, `rocket`).

## Illustration

- Simple flat illustrations or emojis for vlogs/shorts; avoid mixing illustration styles.
- For complex illustrations prefer the user's own assets or b-roll; don't fake a detailed scene with shapes.

## Bad

- Six differently styled icons from different sets. Icons that need a label to be understood, without the label.
- Decorative shapes moving behind text while it is being read.
