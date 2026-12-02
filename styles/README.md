# Style profiles

A style profile is the reusable "look" of an edit: colours, fonts, caption look, motion, transitions, how often
the face is shown, sound use. `edit_plan.json` points to one with `"style": "<name>"`; plan values override it,
and it overrides the defaults in `knowledge/`.

Priority: `user/preferences.json` (rules and settings from the user's feedback) > a profile learned from **the
user's own references** (saved in `user/styles/`, local and git-ignored) > these built-in profiles, which are only the
baseline for what the user's preferences and references do not cover. A learned profile names its `baseline`
(`clean-white` / `dark-cinematic` / `cream-bold`); the engine fills every missing field from it.

Built-in: `clean-white.json` (bright tech explainer), `dark-cinematic.json` (warm dark, serif, cinematic),
`cream-bold.json` (bold caps, gold, graphics-heavy).

## Learning a new style from reference videos

1. `python scripts/reference.py estimate PROJECT/reference` (tell the user the cost; ask first if more than 5 videos), then
   `python scripts/reference.py analyze PROJECT/preview/_reference PROJECT/reference [video files from the chat...]`
2. Look at the images it made (contact sheets, keyframes after cuts, 10 fps motion strips, sound spectrograms) and read
   `analysis.json` and `sound/sound.json`. Full checklist of what to note: `SKILL.md` step 2.
3. Fill `style_draft.json` (every `TODO`) and save it as `user/styles/<short-name>.json`, then
   `python scripts/prefs.py default-style <short-name>`. Several references of one creator
   -> one profile (average the numbers, keep what they share). Different looks -> separate profiles.
4. Map the look onto the engine: pick the closest built-in `theme`, then override with `vars`
   (colours, fonts, weight, caps, tracking), `captions`, `pacing`, `sound.sfx_map`. Free fonts that match a
   reference font: see `knowledge/typography.md`; put font files in `assets/fonts/extra/` and list them in `fonts`.
5. Never copy the reference's logos, channel names, people or footage into a profile - only the style.

## Fields

| field | what | read by |
|---|---|---|
| `name`, `description`, `learned_from` | identity; `learned_from` = file names or "built-in", no personal paths | people |
| `theme` | `white` / `dark` / `cream` base | engine |
| `vars` | CSS variables: `--bg --bg2 --card --card2 --line --ink --muted --acc --acc2 --ok --bad --display --body --dw --caps --track` | engine (HyperFrames + Remotion) |
| `fonts` | `[{"family", "src" (repo-relative), "weight"}]` extra fonts | engine |
| `palette` | the main colours seen (hex) | you |
| `typography` | fonts, weights, case, tracking, sizes | you (planning text) |
| `motion` | entrance, stagger, hold, exit, camera moves | you (choosing scene types / custom compositions) |
| `transitions` | how scenes change | you; `transition` frames in the plan |
| `graphics` | which scene types the style uses most | you |
| `pacing` | `face_max`, `side_min`, `graphics_min`, `max_still`, `max_run`, `max_run_s`, `hook_s` (+ measured cuts/min) | `engine.py check` |
| `captions` | `on`, `mode`, `font`, `size`, `color`, `accent`, `uppercase`, `max_words`, `max_chars`, `margin_v`, `box` | engine |
| `sound` | `music`, `sfx_density`, `sfx_map` (default id -> library id) | engine + you |
| `speech_wpm` | the reference's speaking rate (speed up a much slower speaker a little) | you |
