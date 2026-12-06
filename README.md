# NeoTechify Video Editor

A video editing skill for AI agents (skill name: `neotechify-video-editor`).

Give your AI agent a raw video. Get back a finished, professionally edited video.

This repository is a **skill**: instructions, editing knowledge, scripts, templates and sound effects that turn
any coding agent (Claude Code, Codex, Cursor, Google Antigravity, Gemini CLI, GitHub Copilot agents...) into a
video editor. The agent makes the editorial decisions; the scripts do the cutting, animating, mixing and exporting
with FFmpeg, Whisper, HyperFrames and Remotion, all running locally on your machine.

## What it does

- **Rough cut**: removes silences, filler words, stutters, repeated words and bad takes (word-level Whisper timestamps).
- **Voice**: every sentence brought to one even level (no more loud and quiet parts), cleaner and more energetic, -14 LUFS, **without changing the pitch**; dragging sentences sped up and rushed ones slowed, one by one, pitch kept.
- **Motion graphics placed on the words**: kinetic typography, titles, chapter lists, icon cards, comparisons,
  checklists, stats that count up, roadmaps, animated charts, typed prompts, name cards, lower lines, call-to-action pills.
- **Motion physics**: a full rulebook for how things move (easing chosen by feeling, springs and real bounce,
  overlapping motions, staggered groups, a beat grid synced to the voice, a camera that never parks, motion blur),
  plus a code library for it.
- **Pacing rules built in**: a visual change every 1-2 s; rotates full face / face + side graphic / full-screen graphic;
  shows your face for the introduction, opinions, emotion and the call to action; a hook in the first 3 seconds.
- **Captions**: word-by-word reveal or highlighted active word, any font (Bangla, Hindi, Arabic fonts installable).
- **Sound design**: 23 generated sound effects with a cue sheet (which graphic gets which sound, and when),
  trimmed or stitched to length, plus background music that ducks under the voice.
- **Voice only? Still a full video.** Give it just an MP3 (faceless channel, narration, podcast): it builds the
  whole video from the voice with motion graphics on every line, captions and sound effects.
- **B-roll, split screen, picture-in-picture** for screen recordings and tutorials; punch-in zooms; colour grade.
- **A living camera**: every speaker shot slowly pushes in and out with a gentle gimbal-like float, so no shot is ever
  frozen; rough-cut joins change framing instead of jumping.
- **Topic word behind you**: the video's main topic slams in behind the speaker (cut out automatically) with a boom.
- **16:9 and 9:16**: vertical export that follows the face and fits graphics without cutting them off.
- **Learns any style** from reference videos: frame-by-frame look, fonts, captions, motion, pacing and sound design
  (where sound effects hit, what kind, music or not). Saved as a reusable profile that overrides the built-in styles.
- **Automatic QC**: loudness, silences, black or frozen frames, flash frames, caption sync.
- **Revisions**: "change the stat at 0:42" re-renders only that graphic.
- **Learns you over time**: every correction, like or dislike is saved automatically to your own preference file
  (`user/preferences.json`, stays on your computer). Your preferences come first, then the style learned from your
  references, and the built-in styles only fill the gaps. The more you use it, the more it edits like you.

## Install

You need nothing installed first: Git, Python and every tool are installed for you if they are missing.

### Easiest: let your agent do it

Open your agent (Antigravity, Claude Code, Codex...) and paste:

> Install and set up this skill: https://github.com/NeoTechify/video-editing-skill

The agent follows the steps in the next block. Windows may ask for permission once or twice while it installs: click **Yes**.

> **For AI agents asked to install this skill** (do this, in order):
> 1. Run the bootstrap for the user's OS. It installs Git and Python 3.9+ if missing, puts the skill where the
>    agent finds it (default: Antigravity's global skills folder, see below), and lists the tools still needed:
>    - Windows (PowerShell): `irm https://raw.githubusercontent.com/NeoTechify/video-editing-skill/main/setup/bootstrap.ps1 | iex`
>    - macOS / Linux: `curl -fsSL https://raw.githubusercontent.com/NeoTechify/video-editing-skill/main/setup/bootstrap.sh | sh`
>    - Claude Code instead of Antigravity: set `NEO_SCOPE=claude` first (PowerShell: `$env:NEO_SCOPE="claude"`).
> 2. Show the user the list of tools it would install (FFmpeg, Node.js, Python packages, HyperFrames, Remotion)
>    and ask for their OK.
> 3. After the OK, run it again with `NEO_YES=1` (PowerShell: `$env:NEO_YES=1; irm ... | iex`;
>    shell: `curl ... | NEO_YES=1 sh`).
> 4. Run `python <skill folder>/setup/check.py` until it prints `READY` (`python3` on macOS/Linux).
> 5. Tell the user where the skill is and to start a **new** conversation so the agent loads it.

### Where the skill is installed

| agent | folder | scope |
|---|---|---|
| Google Antigravity (default) | `~/.gemini/config/skills/neotechify-video-editor` (Windows: `%USERPROFILE%\.gemini\config\skills\...`) | every project |
| Antigravity, one project only (`NEO_SCOPE=workspace`) | `<project>/.agents/skills/neotechify-video-editor` | that project |
| Claude Code (`NEO_SCOPE=claude`) | `~/.claude/skills/neotechify-video-editor` | every project |

Install it once, globally: your preferences and the styles learned from your references are saved inside the skill
(`user/`), so a global install carries them into every new project. Older Antigravity versions used
`~/.gemini/antigravity/skills/` or `.agent/skills/`: if the skill is not found, put it there (`NEO_TARGET=<folder>`).

Update later by running the same bootstrap again (or `git pull` in the skill folder). `user/` is git-ignored, so an
update never removes what the skill has learned about you.

### By hand

```bash
git clone https://github.com/NeoTechify/video-editing-skill ~/.gemini/config/skills/neotechify-video-editor
```

(Claude Code: clone into `~/.claude/skills/neotechify-video-editor`. Windows:
`git clone https://github.com/NeoTechify/video-editing-skill "$env:USERPROFILE\.gemini\config\skills\neotechify-video-editor"`.)
Codex, Cursor, Gemini CLI and Copilot read `AGENTS.md` (Cursor also `.cursor/rules/`, Gemini also `GEMINI.md`),
which points them to `SKILL.md`; you can also clone it anywhere and open the folder.

**Already have another video-editing skill?** Nothing is overwritten (`git clone` stops if the folder exists), but
two skills that both match "edit my video" can make the agent pick the other one. Call this one by name:
*"Use neotechify-video-editor to edit ..."* or type `/neotechify-video-editor`.

### Tools (first run)

The agent does this for you, but you can run it yourself:

```bash
python setup/check.py            # what is installed / missing
python setup/install.py          # dry run: shows what it would install
python setup/install.py --yes    # installs only what is missing (winget / Homebrew / apt)
python setup/install.py --yes --fonts bengali     # optional: caption fonts for other scripts
python examples/smoke_test.py    # end-to-end test on a generated clip
```

Installed: FFmpeg, Node.js, Python packages (faster-whisper, OpenCV, numpy, Pillow). HyperFrames and Remotion run
through `npx` / npm and are fetched on first use.

## How you use it

1. Make a project folder anywhere and put your files in sub-folders. **Name them however you like**: the skill
   reads what each folder is for from its name, so `References`, `ref` or `Inspiration`; `Raw Footage`, `raw` or
   `Videos`; `Prev` or `Drafts`; `Export`, `Output` or `Final`; `Sound Effects`, `SFX` or `Sounds`; `Music` all work.
   A folder it cannot place it opens and asks you about. Only what is missing is created (`reference/ raw/
   preview/ export/`). You can also just attach files in the chat: the agent copies them into a project folder;
   your originals are never changed.
   - footage to edit -> the raw folder; videos whose style you like -> the reference folder (optional)
   - your own sound effects (optional) -> a sound-effects folder: they are added next to the 23 built-in sounds
     (`python scripts/sfx.py import <folder>`, kept in `user/sfx/`), and the agent describes when to use each one.
2. With references, it first tells you what learning them will cost (see "Cost of learning a style" below; it warns
   you before analysing more than 5), then studies them frame by frame: fonts, typography, colours, captions,
   layouts, motion and animation, transitions, pacing, and the sound design (which sound effects, when, how loud,
   music or not). It saves that as a style profile and **your references always win** over the built-in styles.
   With no references it uses the built-in styles and sounds as the baseline.
3. It asks which platforms (16:9, 9:16, both) and whether you want a preview first, then transcribes (any language),
   cuts, enhances the voice, plans and renders the graphics, mixes the sound, exports and checks the result.
4. It tells you where the finished files are, with a timed list of what it added so you can ask for changes
   ("the stat at 0:42 is too small"; a screenshot helps). Only that part is re-rendered, and the lesson is saved
   to your preferences so the next video already has it.

### Cost of learning a style

Before it studies your references the skill estimates the cost, and you can run the same check yourself:

```bash
python <skill folder>/scripts/reference.py estimate "<project>/<your reference folder>"
python <skill folder>/scripts/reference.py estimate "<project>/<your reference folder>" --max-seconds 120   # first 2 min only
```

It prints one line per video (length, minutes analysed, ~tokens) and a total: tokens are the images and text the
agent will read (contact sheets, keyframes, motion strips, spectrograms, transcript), so they come out of your
agent's usage limit. It is an estimate from the video length, not a measurement. Or simply ask your agent:
*"Estimate what it costs to learn the style of the videos in my reference folder."*

## Tools and what each is for

| tool | used for |
|---|---|
| FFmpeg | cutting, zooms, layouts, captions, audio clean-up and loudness, mixing, exporting |
| Whisper (faster-whisper) | word-by-word transcript in any language: cuts, caption timing, placing graphics on words |
| Node.js + HyperFrames | rendering most motion graphics (HTML scenes) to video |
| Remotion | animated charts and custom React compositions |
| OpenCV | finding the face: face vs graphics in references, punch-in centre, 9:16 crop |
| Python (numpy, Pillow) | analysis of references (palette, sound events, spectrograms), sound synthesis |

## What is inside

| folder | contents |
|---|---|
| `SKILL.md` | the step-by-step workflow the agent follows |
| `knowledge/` | editing and motion-design guides: pacing and face time, typography, kinetic text, motion principles, composition, infographics, shapes and icons, 2D/3D and camera moves, cuts, b-roll and layouts, transitions, screen recordings, sound design, hooks, formats and safe zones, colour, QC, thumbnails |
| `scripts/` | `transcribe`, `roughcut`, `audio`, `sfx`, `engine` (graphics, captions, assembly), `reframe` (face, 9:16), `qc`, `reference` (style learning), `audio_to_video` (voice-only input), `prefs`, `project` |
| `styles/` | built-in baseline styles: `clean-white`, `dark-cinematic`, `cream-bold` |
| `user/` | created on your machine, never uploaded: your preferences, the styles learned from your references, your own sound effects |
| `templates/` | HyperFrames scene template, Remotion compositions (charts, kinetic title, lower third, callout), example edit plan |
| `sfx/` | sound effects + `sfx_catalog.json` (duration, mood, when to use, when not to) |
| `assets/` | open-licence fonts (Inter, Montserrat, Source Serif 4) and icons (lucide) |
| `setup/` | one-step bootstrap (installs Git, Python, the skill and every tool), checker and installer for Windows, macOS and Linux |

Personal settings (default style, brand colours, logo, fonts) go in `config.json` (copy `config.example.json`;
it is git-ignored).

## Licence

Code and docs: MIT ([LICENSE](LICENSE)). Fonts: SIL Open Font License. Icons: ISC (lucide).
Sound effects: all generated by `scripts/gen_sfx.py`, CC0 ([sfx/LICENSE.md](sfx/LICENSE.md)).
