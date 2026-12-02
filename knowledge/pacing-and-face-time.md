# Pacing and face time: when to show the speaker, when to cover them

The most important guide. A professional edit changes something on screen every 1-2 seconds, but never shows
two ideas at once, and it brings the human back often enough that the viewer stays connected to them.

## 1. Read before you plan

Read the full transcript once before choosing anything. Then tag every sentence:

| tag | the words... | default layout |
|---|---|---|
| `hook` | the first claim / question / result (first 3-5 s) | kinetic text, a stat, or the most striking visual; face only if the face IS the hook |
| `intro/name` | "I'm ...", "my name is ...", "in this video I ..." | **full face** + `namecard` (or `split` with the name) |
| `emotion` | excitement, surprise, frustration, a joke, "honestly", "I was shocked" | **full face** + `punch` (cut 1.12-1.18) |
| `opinion` | "I think", "my favourite", "the problem is", advice | **split** (face left, key words right) |
| `story` | personal experience, "when I started..." | face (full or split), b-roll if available |
| `step` | "first", "step 2", "then you", "next" | full-screen `title` / `cards` / `checklist`, or `pip` on a screen recording |
| `data` | numbers, %, money, time, counts | full-screen `stat` / `chart` |
| `tool` | names of apps, products, features | `cards` with icons, or `broll` of the product |
| `demo` | "look at this", "here you can see", on-screen actions | screen recording full frame (`broll`) with `remotion` `Callout`, or `pip` |
| `list` | 3+ things in a row | `cards` / `agenda` / `lowerline`, items synced to the words |
| `contrast` | "instead of", "vs", "before... now" | `compare` |
| `transition` | "so", "now let's", "but" | a `title` card or a quick `kinetic` line; or a cut back to the face |
| `cta` | subscribe, comment, link, follow | **full face** + `pill` (last 3-5 s) |

## 2. The three layouts and their shares

| layout | what you see | typical share | built with |
|---|---|---|---|
| full face | the speaker, maybe with a pill/namecard/lowerline over them | 10-30 % | no beat (or `punch`, `pill`, `namecard`, `lowerline`) |
| face + graphic | speaker in a card (left) and a graphic (right), or the screen with the face in a corner | 15-35 % | `split`, `pip` |
| full graphic | no face: motion graphics, charts, b-roll, screen recording | 40-70 % | every full-screen type |

The style profile's `pacing` sets the exact targets (a vlog shows more face, an explainer less). `engine.py check`
reports the real shares.

## 3. Rhythm rules

1. **Something changes every 1-2 s** - a new beat, an item landing, a keyword lighting up, a punch-in, a cut.
   `max_still` (default 3 s) is the longest allowed gap; `engine.py check` lists every gap above it.
2. **Return to the face after 3-5 graphics** (or ~25 s), even if only for 1.5-3 s. The face is the anchor.
3. **Never the same layout twice for long**: alternate full graphic -> split -> full graphic -> face ...
4. **Never the same scene type 3 times in a row** (cards, cards, cards). Vary type even when content is similar.
5. **One idea at a time.** A graphic shows only what is being said now; don't pre-announce the next point.
6. **Hook in the first 3 s**: something must move or appear before 3 s. Never open on a static wide shot of
   someone saying "hey guys".
7. **The opening can be flexible**: if the hook is visual, the face may first appear after 2-3 graphics; if the
   hook is the person (emotion, a strong claim), start on the face with a punch-in.
8. **Minimum durations**: a kinetic line >= 1.5 s, a list scene >= 3.5 s, any text on screen at least as long
   as it takes to read twice (~0.3 s per word + 0.5 s). Shorter = flicker.
9. **Cut on the word**: a beat starts on the first word of its idea and ends where the next begins - no gaps,
   no overlaps (beats are back to back).
10. **Breathing room**: after a dense graphic sequence, give 2-4 s of calmer face time.

## 4. Face-time decisions in practice

- "I'm Alex and I've been using this tool for 2 years" -> full face + namecard ("Alex", "2 years with the tool").
- "It saves you 3 hours every week" -> stat 3h (full graphic), then back to face on the next personal line.
- "First open settings, then click export, then choose 4K" -> pip on the screen recording with three callouts,
  or `cards` with 3 numbered steps synced to "settings", "export", "4K".
- "Honestly, this blew my mind" -> full face, punch cut 1.15, no graphic (emotion needs the face).
- "There are three reasons: speed, price and quality" -> `cards` x3, each landing on its word.
- "Let me know in the comments" -> full face + pill "Comment below ↓".

## 5. Don't overdo it

- One motion at a time per area of the screen; don't animate the background while text animates.
- Max ~1 noticeable sound effect per second; skip sounds on tiny moves.
- No more than 2-3 accent words per screen.
- Zoom punches: at most one every ~4 s on the same shot; alternate push and cut.
- If a graphic would only repeat the words without adding structure (a list, a number, a picture), use a
  split with kinetic keywords or just the face with captions.
