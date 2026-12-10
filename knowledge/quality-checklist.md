# Quality checklist (before telling the user it is done)

Automatic: `python scripts/qc.py EXPORT.mp4 --plan PLAN` (format, loudness, black frames, freezes, silences,
flash frames, caption sync). It must not FAIL; explain every WARN or fix it.

By eye (look at `engine.py stills` + a few contact sheets of the final):
- [ ] Every graphic is readable: nothing cut off, no overlapping text, no typos, names spelled right (`fix` map).
- [ ] Graphics land on their words (scrub 3-4 beats in the preview: item appears as it is said).
- [ ] The face is never cut awkwardly (eyes in frame on punches; face card not cropping the chin/forehead badly).
- [ ] Layouts rotate; no 3 identical scene types in a row; face returns every 3-5 graphics.
- [ ] Captions: correct words, not over graphics, readable on the background, max 2 lines.
- [ ] Sound: effects match visible events, nothing louder than the voice, no clicks at cuts, music ducked.
- [ ] Voice: same pitch as the original (`audio.py check`), no robotic denoise artefacts.
- [ ] No scene change in the middle of a sentence; every topic change rests on a finished visual.
- [ ] Screen recordings: highlights only on frozen frames, around whole components, no grey dimming, windows centred.
- [ ] Every number and comparison on screen matches what is said (before / after side by side).
- [ ] Private details blurred (names in greetings, user paths, project lists, watermarks, emails).
- [ ] Start: something happens before 3 s. End: CTA and a clean last frame (no cut mid-word).
- [ ] 9:16 version: text inside the safe zone, the face in frame in every speaker shot.
- [ ] File: plays from the start, correct length, 16:9 1920x1080 (or 1080x1920), -14 LUFS.

Report what you checked and anything you could not check.
