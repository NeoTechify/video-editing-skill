# Examples

## Smoke test (check that everything works)

```bash
python examples/smoke_test.py                 # writes to a temp folder and prints where
python examples/smoke_test.py my_test_out     # or to a folder you choose
python examples/smoke_test.py --remotion      # also renders a Remotion chart (first run installs npm packages)
python examples/smoke_test.py --faceless      # the voice-only path: an MP3 -> a graphics-only video
```

It generates a 12-second test clip (colour bars + a tone, no real footage), a hand-written transcript (no
Whisper needed) and a small edit plan, then runs the whole chain:
`engine.py check -> render (HyperFrames) -> captions -> assemble -> reframe.py vertical -> qc.py`.
It ends with `QC: PASS` and `SMOKE TEST PASSED`. Open `final.mp4` (16:9) and `final_9x16.mp4` to look at the result.

## A real project

```
my-video-project/
  reference/      videos whose style you like (optional)
  raw/            your footage: talking head, screen recordings, b-roll, logo, music
  preview/        the agent's working files, one folder per video
  export/         finished videos
```

Any folder names work ("References", "Raw Footage", "Output", "Sound Effects"...): `scripts/project.py scan`
finds each one by its meaning. Or create the defaults with `python scripts/project.py init my-video-project`,
put your footage in `raw/`, then ask your agent:
"Edit the video in my-video-project". A complete plan for a 48-second talking-head video is in
[`templates/edit_plan.example.json`](../templates/edit_plan.example.json).
