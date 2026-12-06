# Motion principles: timing, easing, pacing

The short version. The full rulebook (exact curves, springs and bounce physics, overlap and stagger, the beat grid,
camera, motion blur, transitions, checks) is [motion-physics.md](motion-physics.md); its code is
`templates/remotion/src/motion.ts`. GSAP names: `power1` = quad, `power2` = cubic, `power3` = quart, `power4` = quint.

## Timing (at 30 fps)

| move | duration | frames |
|---|---|---|
| micro (icon pop, check mark, word) | 0.15-0.30 s | 5-9 |
| element entrance (card, line, label) | 0.30-0.50 s | 9-15 |
| scene / layout change | 0.40-0.70 s | 12-21 |
| camera push on a graphic | the whole beat | - |
| dissolve between scenes | 0.20-0.30 s | 6-9 |
| exit | 60-70 % of the entrance time | - |

Fast in, hold still, (no) exit. Text must be still long enough to read.

## Easing (GSAP names; Remotion: `Easing.out(Easing.exp)` etc.)

| curve | use |
|---|---|
| `expo.out` / `power3.out` / `power4.out` | almost every entrance: fast start, gentle landing |
| `power2.in` | exits (accelerate away) |
| `power2.inOut` / `sine.inOut` | moves from A to B on screen, camera pans, slow drifts |
| `back.out(1.5-2.2)` | small pops: icons, badges, stickers (overshoot 5-10 %) - never on big text blocks |
| `elastic.out(1, 0.5)` | rare playful bounce of a logo |
| linear | only for continuous things: progress bars tied to time, rotation of a loader, scrolling tickers |

Springs (Remotion `spring`): damping 200 = no bounce (text), damping 12-20 / stiffness 120-160 = gentle pop.

## Stagger

- Items synced to speech land on their words (best). Otherwise 0.06-0.12 s for small elements in a row,
  0.15-0.2 s for list rows, 0.25-0.4 s for big cards.
- Stagger from the reading direction (left->right, top->bottom) or from the centre outward.

## Principles that matter on video

- **Anticipation & follow-through**: a tiny overshoot on pops; a 2-3 % settle on big moves.
- **Motion hierarchy**: the most important element moves first and most; secondary elements move less.
- **Continuity**: an element that exists in the next scene should move there (the face card growing to full
  screen; a number flying into a chart) instead of a cut.
- **Hold**: after landing, nothing moves except a very slow drift (scale +3 % over the beat). Constant wiggle tires eyes.
- **Lead**: graphics land 0.05-0.15 s before the word; sound effects at the visual hit, not the word.
- **Consistency**: same easing family and durations for the same kind of element across the whole video.

## Pacing over the video

- Hook (0-5 s): fastest - changes every 0.7-1.5 s.
- Body: a change every 1-2 s; heavier graphics (charts, compare) can hold 4-6 s while items land inside them.
- Breathers: 2-4 s calmer face moments after dense sections.
- End: slow down into the CTA; the last 2 s can hold on a clean frame.

## Bad examples

- Everything bounces (back.out on headlines) - looks cheap.
- Linear moves on entrances - look robotic.
- 1.2 s slow fades on every element - drags; feels like a slideshow.
- Text that animates out while still being read.
