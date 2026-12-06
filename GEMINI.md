# GEMINI.md

Instructions for Gemini CLI and Google Antigravity: this repository is the neotechify-video-editor video-editing skill.
Read [AGENTS.md](AGENTS.md), then follow [SKILL.md](SKILL.md) whenever the user asks to edit a video.
Every edit runs through the Director (`scripts/pipeline.py`, `knowledge/pipeline.md`): one phase at a time, announced
to the user, each closed by its review gate. With Antigravity's agent manager, the parallel phases may go to two agents.
