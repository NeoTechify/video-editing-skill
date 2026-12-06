# AGENTS.md

This repository is **NeoTechify Video Editor** (`neotechify-video-editor`), an **AI agent skill for editing videos** (works with Claude Code, Codex, Cursor, Antigravity,
Gemini CLI, Copilot agents and any agent that can read files and run shell commands).

When the user asks you to edit a video, cut it, add motion graphics / animations / captions / sound effects,
copy the style of a reference video, or make shorts: **read [SKILL.md](SKILL.md) and follow it step by step.**
It tells you how to set up the tools, organise the project folder, learn a style from references, and run the
pipeline (transcript -> rough cut -> voice -> edit plan -> graphics -> captions -> sound -> export -> QC).

Quick facts for agents:
- First run on a machine: `python setup/check.py`; if something is missing, `python setup/install.py` (dry run),
  show the user the list, then `python setup/install.py --yes` after their OK.
- Asked to "install / set up" this skill from its GitHub link, or Python / Git missing: README "For AI agents asked
  to install this skill" (`setup/bootstrap.ps1` / `setup/bootstrap.sh`; default target is Antigravity's global
  skills folder `~/.gemini/config/skills/neotechify-video-editor`).
- Project folder names are free ("References", "Raw Footage", "Output", "Sound Effects"...): `scripts/project.py scan`
  maps them by meaning and saves the map in `project.json`; use those paths.
- Before every edit: `python scripts/prefs.py show` - this user's saved rules, settings and style win over everything.
  Save their feedback automatically with `prefs.py` (corrections, likes, dislikes); it stays in `user/` (git-ignored).
- All tools are in `scripts/` and print their usage when run without arguments.
- Editing rules live in `knowledge/` (start with `knowledge/pacing-and-face-time.md` and `knowledge/edit-plan.md`).
- Styles live in `styles/`; sound effects in `sfx/` with `sfx/sfx_catalog.json` describing when to use each.
- Relevance first: the many graphic types, sounds, transitions and voice fixes are a toolbox, not a checklist.
  Measure first (rough-cut plan, `audio.py report`), act only where it helps, and leave out anything the video
  does not need (SKILL.md "Relevance first").
- Always check the voice (`audio.py report`) and plan every scene change (`knowledge/transitions.md`), but change
  only what the check shows needs changing.
- Never change the pitch of the voice, never claim a result without looking at frames, and keep the user's
  footage untouched (write only to the project's `preview/` and `export/` folders).

Working on this repository itself (not editing a video): keep scripts standard-library + numpy/Pillow/OpenCV,
cross-platform (Windows/macOS/Linux paths), and documented in their docstring; run `python setup/check.py`
and the smoke test in `examples/README.md` after changes.
