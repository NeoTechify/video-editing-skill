# Colour correction and grade (speaker footage only)

Graphics are designed in their final colours; grade only the camera footage (plan `grade`, applied by
`engine.py assemble` before zooms and layouts).

```json
"grade": {"curves": "0/0 0.25/0.27 0.5/0.55 0.75/0.79 1/1",
          "balance": "rs=-0.02:bs=0.03:rm=-0.01:bm=0.02",
          "lift": {"cx": 820, "cy": 470, "rx": 250, "ry": 330, "curves": "0/0 0.3/0.36 0.6/0.66 0.75/0.77 1/1"}}
```

- `curves`: master tone curve (ffmpeg `curves`). Lift shadows a little for dark rooms; never crush blacks to pure 0.
- `balance`: ffmpeg `colorbalance` (shadows rs/gs/bs, mids rm/gm/bm, highlights rh/gh/bh; -1..1, use +-0.01..0.05).
- `lift`: extra curve inside a soft ellipse (pixels in 1920x1080) - brightens a face without the wall. Keep it
  neutral above ~0.75 or the background glows.

## Look: white cinematic (clean, bright, filmic)

For bright rooms and light-themed edits (white / cream graphics). The skin stays natural, whites are soft (never
clipped), the image has a gentle filmic roll-off instead of a flat phone look:
```json
"grade": {"curves": "0/0.03 0.2/0.21 0.5/0.53 0.8/0.84 1/0.97",
          "balance": "rs=-0.01:bs=0.02:rm=0.01:bm=-0.005:rh=0.02:bh=-0.01"}
```
- lifted blacks (0.03) and soft whites (0.97): filmic, not crushed or clipped;
- warm, creamy highlights, slightly cool shadows (depth without a colour cast);
- then, on the finished frame: saturation 0.94 (`eq=saturation=0.94`), a very light vignette (8 %), fine grain 3 %
  and optional soft bloom on highlights (blur 20 px of the top 10 % luminance at 8 % opacity).
Check skin on a still: it must stay warm and natural, never orange or grey.

## Order of work

1. Correct: exposure (face around 55-70 % luma on light skin, 40-55 % on dark skin - judge by eye), white balance
   (neutral whites/greys), contrast.
2. Match: all shots of the same scene look the same.
3. Look: match the reference style - warm/cinematic (slight warm mids, cool shadows), clean/bright (lift, slightly cool),
   moody (lower mids, desaturated greens).
4. Keep skin natural: never push skin hue toward green/magenta; check on 3-4 stills at full size.

Test on stills first (`ffmpeg -ss T -i cut.mp4 -frames:v 1 -vf "curves=...,colorbalance=..." test.jpg`), look, then render.
Without a clear need (good footage, no reference look): leave `grade` out.
