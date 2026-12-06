# NeoTechify Video Editor

A video editing skill for AI agents (skill name: `neotechify-video-editor`).

Give your AI agent a raw video. Get back a finished, professionally edited video.

This repository is a **skill**: instructions, editing knowledge, scripts, templates and sound effects that turn
any coding agent (Claude Code, Codex, Cursor, Google Antigravity, Gemini CLI, GitHub Copilot agents...) into a
video editor. The agent makes the editorial decisions; the scripts do the cutting, animating, mixing and exporting
with FFmpeg, Whisper, HyperFrames and Remotion, all running locally on your machine.

## What it does

- **A Director that never skips a step**: every edit runs as 11 phases (setup, rough cut, style, shot list, voice,
  graphics, transitions, captions, sound, QA, export), one task at a time. Each phase is reviewed against proof
  (measurements, frames) before the next starts, and the export stays locked until every phase is closed.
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

You need Python 3.9+ and an agent. Everything else is checked and installed by the setup script.

### Claude Code

```bash
git clone https://github.com/NeoTechify/video-editing-skill ~/.claude/skills/neotechify-video-editor
```

(Windows: `git clone https://github.com/NeoTechify/video-editing-skill "$env:USERPROFILE\.claude\skills\neotechify-video-editor"`.)
Claude finds it through `SKILL.md`. Ask: *"Edit the video in D:\videos\my-project"*.

**Already have another video-editing skill?** Nothing is overwritten (`git clone` stops if the folder exists), but
two skills that both match "edit my video" can make the agent pick the other one. Call this one by name:
*"Use neotechify-video-editor to edit ..."* or type `/neotechify-video-editor`.

### Codex, Cursor, Antigravity, Gemini CLI, Copilot and others

Clone it anywhere and open the folder (or add it to your workspace):

```bash
git clone https://github.com/NeoTechify/video-editing-skill
```

These agents read `AGENTS.md` (Cursor also `.cursor/rules/`, Gemini/Antigravity also `GEMINI.md`), which points
them to `SKILL.md`. If your agent does not pick it up on its own, say: *"Read SKILL.md in video-editing-skill (the
neotechify-video-editor skill) and edit my video in ..."*.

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

1. Give your agent the footage and, if you like, reference videos whose style you want, either
   - as a **folder** with `reference/` (optional), `raw/`, `preview/`, `export/`
     (`python scripts/project.py init my-project` creates them), or
   - as **files in the chat** (attach them or paste their paths). The agent copies them into a project folder;
     your originals are never changed.
2. With references, it first tells you what learning them will cost (minutes and tokens; it warns you before
   analysing more than 5), then studies them frame by frame: fonts, typography, colours, captions, layouts,
   motion and animation, transitions, pacing, and the sound design (which sound effects, when, how loud, music or not).
   It saves that as a style profile and **your references always win** over the built-in styles. With no references
   it uses the built-in styles and sounds as the baseline.
3. It asks which platforms (16:9, 9:16, both) and whether you want a preview first, then transcribes (any language),
   cuts, enhances the voice, plans and renders the graphics, mixes the sound, exports and checks the result.
4. It tells you where the finished files are, with a timed list of what it added so you can ask for changes.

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
| `user/` | created on your machine, never uploaded: your preferences and the styles learned from your references |
| `templates/` | HyperFrames scene template, Remotion compositions (charts, kinetic title, lower third, callout), example edit plan |
| `sfx/` | sound effects + `sfx_catalog.json` (duration, mood, when to use, when not to) |
| `assets/` | open-licence fonts (Inter, Montserrat, Source Serif 4) and icons (lucide) |
| `setup/` | checker and installer for Windows, macOS and Linux |

Personal settings (default style, brand colours, logo, fonts) go in `config.json` (copy `config.example.json`;
it is git-ignored).

## Licence

Code and docs: MIT ([LICENSE](LICENSE)). Fonts: SIL Open Font License. Icons: ISC (lucide).
Sound effects: all generated by `scripts/gen_sfx.py`, CC0 ([sfx/LICENSE.md](sfx/LICENSE.md)).
