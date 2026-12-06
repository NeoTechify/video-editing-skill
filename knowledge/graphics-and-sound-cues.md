# Graphics and sound cues: which graphic, when, and which sound lands with it

A cue sheet for planning. For each moment in the script: pick the graphic, build it with the scene type shown,
and put the sound on it. All sound ids are in `sfx/sfx_catalog.json` (CC0, made by `scripts/gen_sfx.py`).
A learned style (`user/styles/`) and the user's preferences win over this sheet: use it to fill gaps.
**This is a menu, not a checklist.** Use a row only when the script has that moment; most videos need 4-6 of these
graphic types and a handful of sounds. Never add a graphic or a sound to show that it exists.

## The timing rules

1. **A new visual every 2-3 s** in fast edits (shorts, hooks); every 3-5 s in calm long-form. Something moves on screen
   at least every 1-2 s, even inside one graphic (a word lands, a card pops, a number counts).
2. **The sound lands on the graphic's first frame** (or on the motion's peak: a pop on the scale peak, a whoosh just
   before the middle of the move). Never late. `engine.py` places default sounds this way; check custom `sfx` offsets.
3. **One graphic, one main sound.** A graphic with several parts (cards, list rows, network nodes) gets one small
   sound per part, staggered with the parts, quieter than the entrance.
4. **Vary repeats.** Four pops in a row: alternate `pop` / `pop_bright`, or change the volume by a few dB.
   Two whooshes in a row: `whoosh` then `whoosh_soft`.
5. **Beds stay low.** Continuous sounds (`typing`, a run of `tick`s) sit at 0.25-0.35 and stop when the motion stops.
6. **The hook gets the biggest sound.** `hit` / `boom` / `whoosh_big` are for the hook, the big reveal and the
   ending. Used everywhere they stop meaning anything: at most 2-3 per video.
7. **Problem -> fix pairs.** A mistake gets `error`; the fix that follows gets `ding`. The pair tells the story.
8. **Silence is a tool.** A beat with no sound (`"sfx": []`) before a big moment makes that moment hit harder.
   Serious or sad topics: almost no sound effects.

## Graphic types

| graphic | use it when | build it with | sound |
|---|---|---|---|
| **Kinetic typography** (words appear as they are spoken) | the hook, a punchline, a key sentence (<= 10 words) | `kinetic` (words land on their spoken times) | `swipe` on the accent word, or a soft `pop` per word for short hooks; `whoosh_soft` in |
| **Big bold caption** (one huge phrase fills the frame) | a hook line, a bold claim, a section's one-liner | `kinetic` with 1-3 words and a big `size`, or `title` | `riser` 1-1.5 s before -> `hit` on the land |
| **Card pop-in** (one card or icon) | naming one tool, idea or feature | `cards` with 1 item, or `split` panel `cards` | `pop` |
| **Card grid** (2-6 cards one by one) | listing tools, steps, options, features | `cards` | `whoosh_soft` in + `pop` per card (`@items`) |
| **Checklist chips** (ticks appear) | requirements, "who is this for", do / don't | `checklist`, or `cards` with `state: check` | `click` per row, `ding` on the last / the tag |
| **Number counter** (counts up to the figure) | a %, price, time saved, count | `stat` | `tick` run while it counts (low), `ding` on the land; money: `coin` |
| **Chart** (bars grow, line draws) | several numbers that compare or change | `chart` (Remotion) | `riser` under the growth, `pop` / `ding` when the highlight lands |
| **UI / prompt typing** (text typed into a box) | a prompt, command, search, message being written | `prompt` | `typing` fitted to the typing window -> `ding` (or `notify`) on the result |
| **Phone / device or screen mockup** | showing an app, a site, a screenshot, a result | `broll` with the screenshot / recording (`zoom`, `focus`); `pip` in tutorials | `swipe` or `whoosh_soft` in, `mouse_click` / `click` on taps |
| **Icon / logo reveal** | a brand or product is named | `title` with `logo` / `iconrow`, or `cards` | tech: `glitch` -> `shimmer`; otherwise `pop` + `shimmer` |
| **Orbit / network / roadmap** (nodes connected by lines) | how things connect, a process, a journey in stages | `wave` (3-6 stages); a custom Remotion composition for a true orbit diagram | `whoosh_soft` in + `pop` per node |
| **Compare** (A vs B, old vs new) | before / after, wrong way vs right way | `compare` | `whoosh` in, `click` per row, `ding` on the winner |
| **Flash / scene transition** | a jump to a new section or a new location | `transition` frames in the plan, or a short white `broll` still | `whoosh`; a screenshot cut: `shutter` |
| **Punch-in zoom** | emphasis on a face line (talking head only) | `punch` (`mode` cut for a snap, push for smooth) | snap: soft `hit` at low volume or `whoosh_soft`; push: none |
| **Full-screen takeover** (a graphic covers everything) | a chapter start, a big list, a key number | any full-screen scene: `title`, `agenda`, `cards`, `stat` | `whoosh` in; the next cut back can take a `whoosh_soft` |
| **Mood shift** (colour or energy changes) | a twist, a serious turn, "but here is the problem" | a beat with different `theme` / `vars`, a `kinetic` line on dark | `boom` or low `hit`, or a slow `riser` into it; or silence |
| **Focus brackets on a person or object** | "look at this", pointing at one detail | `remotion` `Callout`, or `broll` with `zoom` + `focus` | `shutter` or `click` when the brackets lock |
| **Timeline / step overlay** | dates, a sequence of steps over footage | `lowerline` (over the face) or `wave` | `click` or `tick` per step |
| **Freeze + record scratch** | comedy stop, "wait, what?", a self-correction | `broll` `still: true` of the frame (freeze) + a `pill` / `kinetic` label | `scratch` (once per video at most) |
| **Error beat** (red X, myth busted) | a mistake, a myth, a failed attempt | `cards` / `checklist` item with `bad` / `state: cross`, or `compare` | `error` -> `ding` on the fix |
| **Notification / message pop** | a message, an alert, a comment arriving | `pill` (`style` tag) or `cards` | `notify` |
| **List chips with the active one lit** | a numbered framework ("3 elements of..."), explained one by one | `agenda` with `active` / `active_at` moving to the item being explained | `pop` per chip when the list appears; `click` (or `tick`) each time the highlight moves |
| **Chapter card** ("Tool number two") | the start of each item in a list video | `title` with `kicker` ("Tool number") and the number as the accent | `whoosh` in + `pop` on the number; the same treatment for every chapter |
| **Floating UI cards around the speaker** (profile card, stat badge, platform chips) | introducing yourself or a service: who, how long, how many, which platforms | `split` panel `cards` / `stat`, `pill` and `lowerline` over the face, `namecard` | soft `pop` per card, `click` per chip, `ding` when a stat badge lands; quiet (0.3) for a premium minimal look |
| **Icon grid, one highlighted** | "your exact buyer / the one that matters" out of many | `cards` with many items and one `state` (or a custom Remotion grid with a circle drawn round one) | `pop` as the grid appears (once, not per icon), `ding` on the highlight |
| **Flowchart drawn step by step** | cause -> problem -> result, viewer -> pain -> desire | `wave` (3-6 nodes landing on their words), draw-on lines | `whoosh_soft` in, `pop` per node; `error` on a pain-point node only if the script frames it as a problem |
| **Quote / example cards** | "for example: a busy mum in her 40s..." | `cards` (1-3 items with `sub`) or `compare` | `pop` per card |
| **Proof / testimonial card** | a result, a credential, a review ("20K followers in 6 months") | `cards` or `stat`, the number accented | `ding` (or `coin` for money) as it lands; one per proof, never stacked |
| **Document / page mockup** | a script, a template, a guide, the lead magnet the CTA offers | `broll` of the page image (slow `zoom` + `focus` on the key part), or `cards` | `swipe` in; `shutter` if it appears like a screenshot |
| **Countdown or big flash number** | "30 seconds", "in 3 steps": a single number that is the point | `stat` (counting down: `from` higher than `value`) or a big `kinetic` number | `tick` under the count, `hit` (small) or `ding` on the land |
| **Stamp** ("NO WAY", "WRONG", "SOLD") | a reaction, a verdict, a myth busted | the heavy-slam recipe (`motion-physics.md` 4.3) in a Remotion composition, or a `kinetic` word with `vars` in red | `hit` on the impact frame (with `error` before it for a myth) |
| **Line-art draw-on** (white strokes drawing themselves on black) | calm, teaching, concept explanations; a minimal faceless style | dark `theme`, draw-on recipe (`motion-physics.md` 4.3) in a Remotion composition, short captions under the drawing | almost none: a `whoosh_soft` following a long line, a quiet `pop` when an icon completes. The drawing holds attention by itself |
| **Waveform / timeline graphic** | talking about sound, editing, a timeline | `broll` of a screen recording, or a custom Remotion composition | `click` on buttons; let the real audio play if the graphic is about it |
| **End card with a comment keyword** ("Comment SOUND") | the last line asks for a comment, a follow or a download | `pill` with `arrow` (keyword as the `*accent*`), or `title`; a button-shaped card for "let's work together" | `pop` or `swipe` (small); `notify` if it looks like a comment arriving |

## Quick lookup: the line in the script -> graphic -> sound

| the speaker says / the moment is | graphic | sound |
|---|---|---|
| the first line (hook) | bold caption or kinetic text | `riser` -> `hit` (the biggest sound of the video) |
| the main topic named for the first time ("today: Claude") | topic word behind the speaker (`behind`, once) | `whoosh_soft` -> `boom` + `hit` on the landing |
| a product / brand named as the big reveal (and no clean cut-out for `behind`) | "brand drop": its own full-screen scene. The 3D logo falls from above the frame fast (gravity, `inQuad`, 8-10 f), hits a floor with a squash, a ring of white dust / smoke bursts out sideways (particles, 0.6 s, fading), camera shake 6 f; then the name rises letter by letter under it (`outBack`, 2 f stagger). Back to the speaker with the zoom-out-in pattern | `whoosh_soft` while falling, `boom` + `hit` on the impact, `shimmer` as the name rises |
| "it built / edited the whole video / timeline" (a tool doing the work) | the speaker shrinks into the preview monitor of an editor UI; a mouse cursor drags clips (captions, graphics, b-roll, SFX) onto tracks on their words, the playhead runs, a "done" toast; the monitor grows back to full screen (custom Remotion scene) | `mouse-click` + `pop` per drop, `ding` on done |
| "there are 3 / 5 things..." | card grid or agenda | `whoosh_soft` + `pop` per item |
| a number ("90%", "$2,000", "10 hours") | number counter | `tick` -> `ding`, money -> `coin` |
| a tool, app or website by name | card pop-in / icon reveal / screen mockup | `pop` / `glitch` + `shimmer` / `swipe` |
| "type this", "I asked it..." | UI typing | `typing` -> `ding` |
| "most people get this wrong" | error beat | `error` -> `ding` on the right way |
| "before / after", "old way vs new way" | compare | `whoosh`, `click`s, `ding` on the winner |
| "step 1, step 2..." | title (kicker "Step 2") or roadmap | `swoosh_up` / `whoosh` + `pop` |
| "but here's the thing..." | mood shift | `boom` or silence, then the next line |
| "look at this" | focus brackets / zoom on b-roll | `shutter` / `click` |
| a joke or self-correction | freeze + label | `scratch` |
| "there are 3 elements / tools..." then each one | list chips (active one lit) or chapter cards | `pop` per chip, `click` when the highlight moves |
| "I've done this for 6 years / 2,000 clients" | floating stat badge | `ding` as it lands |
| "for example, ..." | quote card | `pop` |
| proof: a result, a review, a credential | proof card | `ding` (`coin` for money) |
| "here's the exact script / template" | document mockup | `swipe` / `shutter` |
| a verdict ("no way", "wrong") | stamp | `hit` (after `error` for a myth) |
| "comment X to get it" | end card with the keyword | `pop` (small) or `notify` |
| the result / big reveal | full-screen takeover or bold caption | `riser` -> `hit` / `whoosh_big` |
| subscribe / follow / link | pill with arrow | `swipe` or `pop` (small) |

## Match the sound to the look (use what is relevant, never at random)

A sound is chosen because a graphic needs it AND it fits the video's look. Pick the row for the style first, then the
graphic's sound from the tables above, at that row's level. A learned style's `sound` section and the user's
preferences (`avoid-sound`, "no music") always win.

| the video's look | how much sound | which sounds | level |
|---|---|---|---|
| **premium minimal** (white studio, floating UI cards, lots of space) | every graphic, softly | `pop`, `click`, `ding`, `whoosh_soft`; no `hit` / `boom` / `glitch` / `scratch` | low (0.25-0.35) |
| **bold talking-head explainer** (header, list chips, stacked graphic + speaker) | every graphic | `pop` per chip or card, `ding` on highlights and proof, `whoosh` between sections | normal |
| **cinematic faceless** (b-roll, screen recordings, 3D scenes) | scene changes and key moments | `whoosh` on scene changes, `typing` + `click` on prompts, `hit` on one stamp or reveal, `riser` into the hook | normal, the hook loudest |
| **tool / tutorial short** (screen recordings, numbered tools) | every graphic | `pop` on chapter cards, `tick` under counters, `ding` on the number, `click` on UI buttons | normal |
| **minimal line-art / calm teaching** | almost none | a soft `whoosh_soft` on long draws, a quiet `pop` on completed icons | very low (0.2) |
| **serious or sad topic** | almost none | none, or a single soft `whoosh_soft` per section | very low |

Patterns that held across every well-edited reference: **one sound per graphic**, **a new visual every 2-3 s**, and
**a comment-keyword CTA at the end** (an end-card `pill`). When the user's own references disagree, theirs win.

## Writing it in the plan

Default sounds per scene type come from the engine; change them only when the sheet above says something else:
```json
{"id": "b07", "t": 31.2, "dur": 2.6, "type": "stat", "value": 2000, "prefix": "$", "label": "per month",
 "sfx": [{"id": "tick", "at": 0.2, "dur": 1.0, "loop": true, "vol": 0.25}, ["coin", "statland", 0.35]]}
{"id": "b08", "t": 33.8, "dur": 2.8, "type": "checklist", "title": "The *myth*",
 "items": [{"text": "More tools = better", "bad": true, "say": "more tools"}],
 "sfx": [["whoosh_soft", 0, 0.3], ["error", "@items", 0.3]]}
```
Offsets and keywords (`land`, `@items`, `@checks`, `statland`, `winner`, `tag`, `typing`): `knowledge/edit-plan.md`.
Levels and mixing: `knowledge/sound-design.md`. How each graphic should *move* (curve, timing, overlap, where its
accent frame sits, so the sound lands on it): `knowledge/motion-physics.md`.
