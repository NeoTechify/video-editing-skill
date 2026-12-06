# 2D and 3D techniques, and camera movement inside graphics

The camera rules in depth (always drifting, big moves, overlap, zoom in log space, parallax, follow, shake, comfort
limits, social patterns): [motion-physics.md](motion-physics.md) section 9; code in `templates/remotion/src/motion.ts`.

## 2D (default)

Flat layers moved in x/y/scale/rotation/opacity/blur. Fast to render, always readable. 95 % of explainer
graphics are 2D with a little depth faked by shadows, blur and parallax.

- Parallax: background layers move 20-40 % as far as foreground layers during a camera move -> depth for free.
- Depth of field: blur the background layer 6-12 px when a foreground card appears.

## 2.5D / 3D

- CSS 3D in HyperFrames: `perspective: 1600px` on a parent, then `rotateX/rotateY` (8-20 deg) and `translateZ`.
  Good for: a UI screenshot tilting into view, cards fanning out, a "push through the screen" intro.
- Keep text facing the camera while it must be read; tilt only during entrances/transitions.
- Real 3D (three.js scenes inside HyperFrames/Remotion) only when the user asks for it - slow to render,
  easy to make look cheap. HyperFrames' registry has ready blocks (camera moves, 3D cards): use them first.

## Camera movement inside a composition

Treat the graphics stage as a set filmed by a virtual camera (`#stage` / a wrapper div scaled & translated):

| move | values | use |
|---|---|---|
| slow push (drift) | scale 1.00 -> 1.03-1.05 over the beat, sine.inOut | keeps any static layout alive |
| push-in to detail | scale 1 -> 1.6-2.5 toward a point, 0.6-0.9 s, power3.inOut | zoom into one card / number / UI part |
| pan | translateX across a wide layout, 0.6-1.0 s, power2.inOut | timelines, roadmaps, long lists |
| pull-out reveal | scale 1.8 -> 1, 0.8 s | from a detail to the whole picture |
| zoom-through transition | scale 1 -> 1.35 + blur 18 px + fade, 0.35 s power3.in | exit into the next scene |
| whip pan | translateX 0 -> -1920 with motion blur, 0.25 s | energetic scene change |

Move the camera on the beat's key word; never move it while the viewer reads a long line.

## Bad

- 3D rotation on every card. A camera that never stops moving. Perspective so strong text distorts.
