# Tutorial and explainer scenes: a scene library and the rules that make them pro

For software tutorials, tool walkthroughs, "how I set this up" and explainer videos (screen recordings + voice,
with or without a face). The lesson behind this guide: a tutorial looks amateur when it is mostly **text in boxes**
and **moving recordings with boxes drifting over them**. It looks professional when every idea is *shown as a small
story* (something happens on screen that proves the sentence) and every screen explanation is *frozen, framed and
pointed at* calmly.

Use a scene from the library only when the narration says that thing. Most tutorials need 6-10 of these, not all.

## 1. Global rules (apply to every scene)

**Pacing and rest**
- **Change scenes only at sentence ends.** A cut while a sentence is still being spoken feels rushed even when
  nothing else is wrong. Check it on word times: no scene change inside a sentence.
- **Finish, then rest.** Every animation reaches its final state at least 1.2 s before the scene ends, and the
  finished state is held: 0.8-1.2 s after the last word inside a section, 1.0-2.0 s at a topic change.
  A median gap of ~0.15 s between the last word and the cut is the measured signature of a rushed edit.
- **Make room with pauses, not cuts.** If the voice runs from one topic straight into the next, insert silence
  instead of removing words or speeding the voice up: bring the gap between the last word of a scene and the first
  word of the next to ~0.85 s (1.4 s at a chapter change), placed ~0.12 s after the last word so the breath tail
  stays. Never time-stretch the voice to save length, and never cut spoken content just to shorten the video.
- No scene shorter than 3 s, except deliberate one-word beats.

**Show, don't label**
- Text in a box is the last resort. If more than ~35 % of the runtime is kinetic text, title cards, checklists and
  text cards, the video reads as slides: turn statements into small UI stories (library below).
- The same layout (e.g. "icon tile + headline + grey subline") at most 3-4 times per video; rotate layouts.
- Visuals must match what is said: when the voice says a range ("15 to 70 %"), show the range; when it compares
  before and after, put them **side by side**, never on two separate screens.
- A "coming up" teaser shows a real preview still of the later scene, not text.

**Screen recordings: freeze, zoom, highlight**
- Recordings play only while something is happening (typing, clicking, progress). As soon as the narration points
  at a part of the screen, **freeze that frame**.
- Never put a highlight on a recording that is still moving or scrolling: the box drifts off its target.
- Three zoom levels only: full (1.0), section (1.4-1.8), detail (2.0-2.4); ease-in-out, 18-24 frames.
- Highlight the **whole component** (the whole question card, the whole prompt bar, the whole result block), not a
  thin box around one line: 3 px accent stroke, 12 px radius, 14 px padding, drawn on over 8 frames, fully inside
  the frame.
- Outside the highlight: a soft veil of the background colour at ~45 %. **Never dim the screen to grey**: it makes
  the UI harder to read, not easier.
- Frame recordings in a window card centred with equal side margins (e.g. 1680 px wide on 1920, 120 px margins);
  never cropped at one edge with empty space at the other; title pill above the window, never over it.
- Nothing within 64 px of the frame edge; text never clipped by its own mask or the frame.

**Look**
- One background for the whole video (for a clean tech look: a flat cool white such as `#F4F8FF`, no glows,
  gradients or texture), white panels with one soft layered shadow, one radius (e.g. 24 px), one accent colour.
- One icon set (outline, 2 px stroke). No placeholder icons (dots or empty squares where a glyph should be).
- Entries ease-out cubic 10-14 frames; camera moves ease-in-out 18-24 frames; overshoot at most 4 %.
- Default transition: 10-frame fade + 24 px rise; a 14-frame push at chapter changes; no whips or zoom-throughs
  in a calm tutorial.

**Captions and sound**
- Captions in every scene, including prompt and text scenes (hiding them for minutes where the screen is busy is
  wrong, repeating a title word for word is also wrong: pick the caption-free band in the layout instead).
  Mostly one word at a time with the active word in the accent; short lines (max 4 words) only where single words
  would flicker (fast lists, numbers). Synced within +-2 frames.
- Keep one horizontal band free for captions in every layout (e.g. y 900-1010 on 1080p).
- Sound effects 4-6 per minute in a tutorial, each on a visible event (click, drop, tick, reveal). 30 a minute is
  noise.

**Privacy (always)**
- Blur greetings with names, sidebar project lists, user folder paths (`C:\Users\<name>\`), "Activate Windows"
  watermarks, emails and keys at full resolution before export.

**Links**
- Only real links. A link the user has not given gets an empty slot and a question, never an invented URL.

## 2. The scene library

Each entry: what it is for, what happens, the timing anchor.

| # | scene | use when the voice says | what happens |
|---|---|---|---|
| 1 | **App launch** | "open <app>" | clean desktop with the app icon among 3-4 neutral icons; the cursor glides to it (0.6 s); click ripple + 4-frame press; the window scales up from the icon (0.92 -> 1.0, 12 f) showing the real start screen. Click lands on the app's name |
| 2 | **The wrong pick** | a problem: "the AI grabs the wrong files", "it gets confused" | a messy folder with realistic file names; an "AI" cursor (accent ring + sparkle) scans; it lifts the wrong file; red outline + ✕ badge on it, green dashed outline on the right one; files then sweep into one folder (into scene 3). Rest 1.2 s on the ✕ |
| 3 | **Folder explorer build** | folder structure, "put X in Y" | a real-looking file explorer (title bar, path bar, sidebar); right-click -> New folder; each sub-folder is created on its word and opens briefly to show one real item with a one-line description; automatic folders appear by themselves with an "auto" badge, optional ones slide in with an "optional" tag; the folder being named gets a 2 px accent outline, others stay at full opacity. Reusable later in the video |
| 4 | **File list with live previews** | a folder of sounds / clips / assets | the list of real file names; the cursor hovers rows, each hovered row shows a small live waveform or thumbnail and a play icon; the sound named plays quietly under the voice |
| 5 | **Video description / link reveal** | "link in the description" | a video-page layout (player, title, channel row, collapsed description); camera zooms 1.0 -> 1.6 as it expands; the link rows appear as blue links; the mentioned one gets an accent outline and the pointer hand. 5-7 s. Real links only |
| 6 | **Folder fills** | a list of things to put somewhere ("logo, b-roll, screenshots, fonts, music") | the empty folder open; on each spoken item a file drops in with its own thumbnail (logo, playing clip, screenshot, "Aa" font, waveform for music). Rest with all of them visible |
| 7 | **Real recording, then freeze on "done"** | a short real action ("create a project, connect the folder") | the recording plays at 1.0x in a centred window card through the clicks; freezes on its last frame on "done"; zoom 1.0 -> 2.0 to the result; a ✓ "Step 1" badge pops |
| 8 | **Brain + skill dock** | "give it a brain / knowledge / a plugin" | the app icon next to an empty grey outline brain ("knows nothing yet"); a skill card slides in on its name and docks into the brain; the brain fills with the accent; capability chips light up around it |
| 9 | **Many tools collapse into one** | "don't panic: A, B, C, D, E" / "it installs everything" | tool marks appear one by one as named, then collapse into one card "installed for you" with a green ✓ on the reassuring word |
| 10 | **Path card that fans out** | "installed once, used in every project" | a folder card holding the full path (card width = text width + 64 px, never clipped); three project cards appear and connect with lines; the item copies into each |
| 11 | **What it is not** | "it's not X, not Y, you don't Z" | small mini-UIs side by side (e.g. a generated-video frame, an editing timeline, a cursor dragging a clip), each crossed with a red ✕ on its words |
| 12 | **The team (role cards with a focus rule)** | several parts that work together ("four tools, each with a job") | all role cards visible together for ~4 s; then the active card scales to the front (1.0 -> 1.15, centre) while the others step back (0.85, 60 % opacity, 2 px blur) and stay visible behind; each role gets its own mini animation that shows its job (transcriber: mic -> waveform -> timed words, a stutter marked red; editor: scissors cut a dead block, gaps close, a level bar evens out; motion designer: code lines render into frames; director: a checklist ticks, a QA ring fills). Each holds until its last word + 1.0 s |
| 13 | **Freeze -> zoom -> highlight** | any "here you see..." on a recording | 1) the full frozen frame in a window card 0.8-1.2 s; 2) ease-in-out zoom (20 f) to the target with 8 % margin; 3) whole-component highlight drawn on in 8 f; 4) background-colour veil outside; 5) hold until the explanation ends + 0.8 s, then zoom out or cut |
| 14 | **It doesn't fit** | "too big for X, so Y instead" | a box holds a few items; a large stack tries to enter and doesn't fit (the box bulges, red outline); the stack moves to where it belongs (a link card, a separate folder) |
| 15 | **Drag a file in** | "drop your footage into raw" | the explorer and the file (name, duration, size) side by side; the cursor drags it into the folder (0.9 s), the folder highlights on hover; on drop it opens and shows the file with its first frame as a thumbnail |
| 16 | **One-line instruction** | "just one plain line" | the real prompt bar with the full line already written (no typing animation); the whole bar highlighted; a small ✓ on "that's it". Optionally before it: a long document shrinks into that one line ("no 5-paragraph prompt") |
| 17 | **Question cards** | an app asks the user questions | freeze the panel; zoom to the whole question card (question + all options + buttons); highlight the whole card; on the chosen option a ✓ and a soft accent fill on that row only; a pager chip "1/3, 2/3, 3/3" |
| 18 | **"Maybe not"** | a rhetorical doubt ("perfect on take one? Maybe not.") | the real result in a big phone frame (~70 % of the frame height) beside a question card; on the answer a red circle ✕ draws in (8 f) and the answer appears bold in red; problem markers then pin onto the phone |
| 19 | **Before -> after, side by side** | numbers before and after (usage, time, size) | the "before" panel cropped at its real proportions, centred; on "after" it slides left and the "after" panel slides in on the right; on each named number both rows highlight with an arrow "100 % -> 69 % · 31 % used"; the key number gets the strongest highlight |
| 20 | **Cost dashboard** | "what does it cost / what is free" | one card per item: paid tiles with a wallet icon, free tiles with real icons each stamped "Free" as named; a footer "Hidden cost: none ✓" |

More small ones from the same family: a stopwatch chip counting to the promised time ("takes 30 seconds"); a
toggle that flips off as a setting is disabled while a line stays flat (e.g. pitch unchanged); a timeline of N clips
where only one re-renders and the rest stay grey "untouched"; a note card that files itself into a folder ("it
remembers"); an edit-count bar shrinking week by week; three numbered tabs for "three things it fixed by itself";
a recap built from stills of the earlier scenes, each lighting up as named.

## 3. Building it

- Each scene is one composition (Remotion or HyperFrames) with its text and timings in a JSON file, so text changes
  never need code changes. Anchor beats to spoken phrases (word times), so they re-time automatically after a voice
  edit or inserted pauses.
- When the user asks for an editable project, assemble on separate tracks: V1 background + screen recordings,
  V2 motion graphics, V3 highlights and zooms (alpha), V4 captions (alpha), A1 voice, A2 SFX.
- Revision of an earlier version: start from the version with the full narration, keep every spoken passage the
  user did not ask to remove, and fix only what the review lists. Never overwrite earlier exports.

## 4. Checks before export

- [ ] No scene change while a sentence is being spoken (check on word times).
- [ ] Every topic change rests >= 1.0 s on a finished visual.
- [ ] No highlight on a moving recording; every highlight covers the whole component, inside the frame; no grey dimming.
- [ ] Every window centred, nothing cropped at one edge, nothing within 64 px of the frame edge, no clipped text.
- [ ] Text-box scenes under ~35 % of the runtime; no layout used more than 3-4 times.
- [ ] Before/after shown side by side; every number on screen matches the voice.
- [ ] One background, one icon set, no placeholder icons.
- [ ] Captions in every scene, synced within +-2 frames.
- [ ] SFX 4-6 per minute, each on a visible event.
- [ ] Privacy blurs checked at full resolution; every link real.
