# edit_plan.json: every field and scene type

The plan is the whole edit as data. You write it from the transcript; `scripts/engine.py` renders it.
All times are **absolute seconds on `source`** (the rough-cut video). Full example: `templates/edit_plan.example.json`.

## Header

```json
{
  "source": "PROJECT/preview/myvid/cut.mp4",
  "transcript": "PROJECT/preview/myvid/transcript_cut.json",
  "work": "PROJECT/preview/myvid",
  "output": "PROJECT/export/myvid.mp4",
  "style": "clean-white",
  "theme": "white",
  "vars": {"--acc": "#FF5A1F"},
  "fonts": [{"family": "Hind Siliguri", "src": "assets/fonts/extra/HindSiliguri-SemiBold.ttf", "weight": 600}],
  "logo": "spark",
  "face": {"x": 0.47, "y": 0.31},
  "fix": {"Cloud": "Claude"},
  "fps": 30,
  "voice": "PROJECT/preview/myvid/voice.wav",
  "music": {"file": "PROJECT/raw/music.mp3", "db": -22, "duck_db": 10},
  "sfx_volume": 1.0,
  "sfx_map": {"whoosh": "whoosh_big"},
  "transition": 12,
  "captions": {"on": true, "mode": "reveal", "acc_words": ["Claude"], "max_words": 4},
  "pacing": {"face_max": 0.25},
  "beats": [ ... ]
}
```

| field | meaning |
|---|---|
| `style` | a profile in `styles/` (name or path). Gives theme, colours (`vars`), fonts, captions, pacing, `sfx_map`. Plan fields win over it. |
| `theme` | built-in base look: `white`, `dark`, `cream` (`knowledge/typography.md` has what each looks like) |
| `vars` | CSS variables that recolour/refont any theme: `--bg --bg2 --card --card2 --line --ink --muted --acc --acc2 --ok --bad --display --body --dw` (display weight) `--caps` (`uppercase`/`none`) `--track` |
| `fonts` | extra font files to load (Bangla, Hindi, brand fonts). Use the family in `vars` (`"--display": "\"Hind Siliguri\", sans-serif"`) and in `captions.font` |
| `logo` | `"spark"` (generic drawn mark), `{"svg": "path.svg"}` or `{"img": "path.png"}` - brand kit |
| `max_zoom` | framing floor: the speaker is never shown closer than this (default 1.25; tight vertical footage 1.04-1.08 so the chest stays in frame) |
| `canvas` | the video's own size when it is not 1920x1080 (a native vertical edit: "1080x1920"); captions are laid out for it |
| `camera` | the living camera on speaker shots: `gimbal` (default: slow push in / out + gentle float), `push`, `off` (default for faceless). `camera_strength` 0.5-1.5 |
| `overlays` | the user's own logo / image / small clip placed ON TOP of the edit: `[{"file": "PROJECT/raw/assets/logo.png", "t": 0, "dur": 30, "pos": "top-right", "w": 160, "opacity": 0.9, "fade": 0.3}]`. `pos` top-left / top-right / bottom-left / bottom-right / top / bottom / center, or `x`/`y` (px or FFmpeg expressions); `start` = where a clip begins. For full-screen stock footage or a photo use a `broll` beat; for a screen recording with the speaker in a corner a `pip` beat |
| `face` | where the speaker's face is (0-1). `reframe.py face` measures it. Centres punch-ins and the split/pip crop |
| `fix` | misheard word -> correct word, applied to every word before planning text and captions |
| `voice` | an enhanced voice file (`audio.py enhance`), or a preset name (`energetic`/`natural`/`podcast`) to make it now. Leave out = original audio |
| `music` | optional bed: `db` level (-18 to -24), `duck_db` how far it dips under speech (8-14). Leave out for no music |
| `sfx_volume` | master gain for all sound effects. `"sfx": false` turns them off |
| `sfx_map` | swap default sound ids (`whoosh`, `pop`, `click`, `swipe`, `riser`, `hit`, `ding`...) for others from `sfx/sfx_catalog.json` |
| `faceless` | `true` for a voice-only video (no speaker on camera): stricter coverage checks, captions stay on over graphics. See `voice-only-videos.md` |
| `transition` | frames each full-screen scene dissolves in/out over (default 12 = 0.4 s at 30 fps; 0 = hard cuts) |
| `jumpcuts` | hide rough-cut jump cuts: the rough cut's `cuts.json`, or a list of join times in seconds; every other piece is framed tighter |
| `jumpcut_zoom` | the tighter framing for `jumpcuts` (default 1.08) |
| `captions` | `on`, `mode` (`reveal` word-by-word / `highlight` active word lit / `pop` shorts style: bold, each word pops in, key words bigger and in the accent / `static`), `bold`, `shadow`, `canvas` ("1080x1920" for a vertical video), `font`, `size`, `color`, `accent`, `uppercase`, `max_words`, `max_chars`, `margin_v`, `box` (hex colour for a box behind), `acc_words`, `skip` [[a, b]] |
| `pacing` | override the check targets (`face_max`, `side_min`, `graphics_min`, `max_still`, `max_bare`, `max_run`, `max_run_s`, `hook_s`) |

## Beats

Every beat: `{"id": "b07", "t": 12.4, "dur": 3.2, "type": "...", ...}`. Optional on any beat:
`"theme"`, `"vars"` (override for this beat), `"note"` (ignored), `"no_captions": true` (hide captions during it),
and `"sfx"` (replaces the default sounds; which sound fits which graphic: `graphics-and-sound-cues.md`):
`[["pop", 0.2, 0.4], {"id": "typing", "at": 0.5, "vol": 0.3, "trim": [0.8, 1.6]}, {"id": "riser", "at": 0, "dur": 1.2}]`
- offset = seconds from the beat start, or a keyword: `land`, `@items`, `@checks`, `@acc`, `winner`, `tag`, `typing`, `statland`
- `trim: [start, dur]` uses only part of a file; `dur` cuts it; `loop: true` + `dur` repeats a short sound. `[]` = silent beat.

**Item timing** (list items, nodes, cards, compare items, checklist tag): `"say": "first words"` (found in the
transcript inside the beat, landed 0.08 s early) or `"at": <abs s>`. Text accepts `*accent*`.
Icons: any name from `assets/icons/` (lucide: `ls assets/icons | grep <word>`), e.g. `sparkles code folder zap
brain-circuit chart-line clock camera mic film wand-sparkles rocket shield-check users`.

### Full-screen (covers the speaker; opaque)

| type | fields | use for |
|---|---|---|
| `intro` | `title` (`*accent*`), `sub`, `land` (abs s of the hit; default t+1.1) | channel/video sting, 2.5-4 s, first seconds only |
| `kinetic` | `text` ("word word / word *key*", `/` = line break) or omit = the spoken words; `size` px; `logo` | hooks, punchlines, key sentences (<= 10 words); words land on their spoken times |
| `title` | `kicker` ("Step 2"), `title`, `logo`, `iconrow` [icons], `size` | section / chapter start |
| `agenda` | `header`, `count` ("5 chapters"), `items` [{text, icon, say/at, n}], `active`, `active_at`, `lock` | "in this video..." chapter list, max 8 rows |
| `cards` | `title`, `items` [{icon or num, label, sub, say/at, state: check/cross/dim, state_at}] | 2-6 named things: tools, steps, options, features |
| `compare` | `title`, `left`/`right` {title, icon, bad, items [{text, sub, say/at, bad}]}, `winner`, `winner_at` | A vs B, before/after, old way vs new way |
| `checklist` | `title`, `items` [{text, sub, say/at, bad}], `tag` {text, say/at} | requirements, "who is this for", do/don't |
| `prompt` | `heading`, `label`, `text` (`*phrase*` highlighted), `t0`/`t1` (abs typing window), `footer` | a prompt, command, message, quote being typed |
| `stat` | `value`, `from`, `prefix`, `suffix`, `decimals`, `at`, `count_dur`, `label`, `label_at`, `bar`, `max` | one number: %, price, time, count |
| `wave` | `nodes` [{label, say/at}], `current` | roadmap, journey, process with 3-6 stages |
| `chart` | Remotion `AnimatedChart`: `kind` bar/line/donut/progress, `title`, `labels`, `values`, `unit`, `prefix`, `highlight`, `max`, `note` | several numbers that compare or change over time |
| `remotion` | `composition` (`KineticTitle`, `AnimatedChart`, `LowerThird`, `Callout` or your own in `templates/remotion/src`), `props` {...}, `alpha` true = overlay | anything custom; add compositions to `Root.tsx` |
| `broll` | `file` (video or image), `start`, `speed` (0.5 = slow motion, 2 = fast), `zoom` [from, to], `focus` {x,y}, `fit` cover/contain, `still` | cutaway footage, screenshots, product shots, screen recordings without the face |

### Speaker visible

| type | fields | use for |
|---|---|---|
| `punch` | `zoom` (1.06-1.18), `mode` push (smooth) / cut (instant) | emphasis on the face; renders nothing, zooms the footage around `face` |
| `behind` | `text` (1-2 words), `color`, `width` (0.56), `y` (0.30), `font`, `mask` auto / rembg / grabcut | the video's main topic slamming in BEHIND the speaker with a boom, once, on its first mention (`editing-cuts.md`) |
| `split` | `panel` list/kinetic/cards/stat (+ that panel's fields: list `title, items`; kinetic `text, size, underline`; cards `title, items` 2-4; stat `value, from, suffix, at, label`), `chip`, `face_zoom` (1.25), `hole` {x,y,w,h} | face in a rounded card on the LEFT, a graphic on the right: personal lines that also carry information |
| `pip` | `file` (screen recording / b-roll), `start`, `card` {x,y,w,h} (default bottom-right 420x400), `face_zoom` (1.6), `border` | tutorials: the screen full frame, the speaker small in a corner |
| `lowerline` | `items` [{text, say/at}], `y` | 2-4 short labels on a line over the face |
| `pill` | `text`, `arrow` (down arrow), `style` "tag", `at`, `y` | one key line or CTA over the face ("Link in the description") |
| `namecard` | `name`, `role`, `icon` | the self-introduction ("I'm ...") |

Captions are not beats: they are built from the transcript for every span where no full-screen graphic,
split, pip, lowerline or pill is showing.

## Checks before rendering

`python scripts/engine.py check PLAN` prints the face / side / graphics shares, overlaps, the longest stretch
without any visual change, runs of graphics without the speaker, a missing hook, missing files. Fix every `!!`.
