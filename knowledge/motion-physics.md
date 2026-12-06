# Motion physics: easing, overlap, pacing, camera and motion blur

The motion rulebook for every graphic this skill makes (HyperFrames scenes, Remotion compositions, and the
zooms the engine puts on footage). `motion-principles.md` is the short version; this file is the full one.
A learned style or the user's preferences can change the *look*; these rules keep the *motion* professional.

Section 11 is a menu; the laws (section 0) apply to whatever you build, but they never ask you to *add* graphics,
effects or camera moves that the video does not need.

The idea in one line: **every element is a physical object with mass and momentum, every motion is a note on
a beat, and the frame is never dead.**

Code that implements everything here: `templates/remotion/src/motion.ts` (easing functions, spring, bounce,
additive tweens, stagger, seeded noise, camera shake). GSAP in the HyperFrames scenes accepts the same functions
as `ease: (t) => ...`, or the GSAP names in section 1.

---

## 0. The twelve laws

1. **Every motion has a chosen curve.** Position, scale, rotation, opacity, blur, colour, masks, paths, camera: each
   gets an easing picked for the feeling it must give (section 2). Never a library default nobody chose.
   `linear` is a deliberate choice only for scene-long drifts, constant spins, tickers and time remaps.
2. **No frame is dead.** In every frame something visibly moves: a main motion, a secondary one, a slow drift, or
   the camera. A frame where everything moves less than 0.3 px (at 1080p) is a bug. Holds are *living holds* (section 8).
3. **Motions on one element overlap.** The next motion starts in the settling tail of the previous one, never
   "A, stop, B". Build it with additive layers (section 6.3).
4. **An ease-in finishes, then something reacts.** A motion that ends at full speed (any ease-in, a fall) is never
   cut short by the next motion on the same element. Its last frame is an event: an impact, an exit, a contact.
5. **Nothing starts in sync.** Several elements doing the same motion start a few frames apart and move as one wave.
6. **Fast motion smears.** Motion blur comes from real velocity, follows the direction of travel, and is zero at rest (section 10).
7. **The video has a declared pacing and keeps it.** Mode, beat grid, a small set of durations and an energy map are
   decided before animating, and every timing comes from them (section 7).
8. **The camera never parks and moves big.** A slow drift runs underneath from the first frame to the last;
   real camera moves are large enough to be felt and overlap each other (section 9).
9. **Momentum carries over.** What leaves to the left is followed by something arriving while moving left.
   A reversal is a decision, not an accident.
10. **One motion language per video.** One entrance family, one exit family, one move curve, one camera personality,
    one bounce character, one shutter angle. The same action always looks the same. Exceptions are rare and on purpose.
11. **Every number is intentional and repeatable.** Durations come from the tier tables; offsets from the stagger
    rules; randomness is seeded (never `Math.random()`); every value is a pure function of the frame, so any frame
    renders the same in any order (Remotion and HyperFrames both render frames out of order).
12. **Overshoot stays where it can live.** Springs, back, elastic and bounce go on position, scale and rotation only.
    Opacity, blur, colour, and anything read as data (counters, chart values) are clamped.

Remember: **ease-out hands over early; ease-in lands, then reacts. Nothing starts together. Nothing freezes.
Everything fast smears. The beat grid decides time.**

---

## 1. The curves

All take `t` from 0 to 1 (clamp it first) and return progress from 0 to 1.

| family | shape | functions | GSAP | Remotion `Easing` | CSS `cubic-bezier` |
|---|---|---|---|---|---|
| ease-out (fast start, soft landing) | fastest at the start | outQuad `1-(1-t)^2`, outCubic `1-(1-t)^3`, outQuart `1-(1-t)^4`, outQuint `1-(1-t)^5`, outExpo `1-2^(-10t)` | `power1.out`, `power2.out`, `power3.out`, `power4.out`, `expo.out` | `Easing.out(Easing.quad)` ... `Easing.out(Easing.exp)` | outQuad `.5,1,.89,1`; outQuart `.25,1,.5,1`; outExpo `.16,1,.3,1` |
| ease-in (slow start, ends at full speed) | fastest at the end | inQuad `t^2`, inCubic `t^3`, inQuint `t^5`, inCirc `1-sqrt(1-t^2)` | `power1.in`, `power2.in`, `power4.in`, `circ.in` | `Easing.in(Easing.cubic)` etc. | inCubic `.32,0,.67,0`; inQuint `.64,0,.78,0`; inCirc `.55,0,1,.45` |
| ease-in-out (rest, fast middle, rest) | fastest in the middle | inOutQuad, inOutCubic, inOutQuint, inOutSine | `power1.inOut`, `power2.inOut`, `power4.inOut`, `sine.inOut` | `Easing.inOut(...)` | inOutQuad `.45,0,.55,1`; inOutCubic `.65,0,.35,1`; inOutQuint `.83,0,.17,1` |
| ease-out-in (rush, hang, rush) | slow in the middle | outInQuad / Cubic / Quint, built from two halves | custom function | custom function | none |

Careful with names: GSAP's `power2` is a *cubic*, `power3` a quartic, `power4` a quintic.
Bezier versions are approximations; for `outExpo` and `inCirc`, whose character is in the extremes, use the exact
function from `motion.ts`.

**What each curve really does** (peak speed as a multiple of average speed; how far it is at half time; when it
is 95 % done, which is when the eye reads it as finished):

| curve | peak speed | where | at 50 % time | 95 % done at |
|---|---|---|---|---|
| outQuad | 2x | start | 75 % | 78 % of the time |
| outQuart | 4x | start | 94 % | 53 % |
| outExpo | 6.9x | start | 97 % | **43 %** |
| inCubic | 3x | end | 12.5 % | 98 % |
| inQuint | 5x | end | 3 % | 99 % |
| inCirc | unbounded | end | 13 % | 100 % |
| inOutQuad | 2x | middle | 50 % | 84 % |
| inOutCubic | 3x | middle | 50 % | 77 % |
| inOutQuint | 5x | middle | 50 % | 68 % |

So: an outExpo looks finished at 43 % of its time and spends the rest settling (the "premium" feel, and why the
next motion can start early). An ease-in only reaches 95 % in its last frames, so there is no window to hand over:
the ending *is* the motion. inCirc covers about 40 % of its distance in the last frame of a 12-frame move: an impact.

---

## 2. Pick the curve by the feeling (physics -> emotion)

Ask: what force acts on this object, and when?

| curve | the physics | feels | use for |
|---|---|---|---|
| **outExpo** | a big kick, then strong friction | snappy, confident, expensive | entrances, text and UI reveals, punch-in zooms, cards snapping in, logo hits |
| **outQuart** | a strong push, a bit less friction | smooth, sure, softer | panels and big cards sliding in, heavier objects, a follow-up move |
| **outQuad** | a gentle push; also the exact rise of a thrown object | light, calm | small settles, opacity, secondary moves, slow calm videos |
| **inCubic** | starts at rest and accelerates away | leaving | exits, slides off screen |
| **inQuint** | held back, then yanked | dramatic, sucked away | dramatic exits, whip-outs |
| **inCirc** | free fall ending in a hard hit | weight, slam | things slamming down, stamps; always followed by an impact reaction |
| **inQuad** | exact gravity | natural drop | the falling half of a jump or bounce |
| **inOutQuad** | soft push, soft stop | relaxed | calm repositioning, slow camera |
| **inOutCubic** | accelerate, brake | balanced; works almost anywhere | moving from one spot to another, pans, morphs, the default move |
| **inOutQuint** | long slow start, a burst, long stop | cinematic | big transitions, hero camera moves, whips |
| **outIn** | rush in, hang, rush out | speed ramp, slow-motion moment | a showcase fly-by; at most once or twice per video |

- **Thrown objects:** up with outQuad, down with inQuad, same duration both ways.
- **Mass:** bigger or heavier things get softer curves and longer durations. Icons and dots may snap with outExpo
  fast; full-screen panels and the camera use outQuart, inOutCubic or inOutQuint at medium or slow speed.
- Defaults (outExpo in, inCubic out, inOutCubic moves) are strong, but **the feeling the moment needs wins**.
  Leave a short code comment saying why a curve was chosen.

---

## 3. The "alive" curves: back, spring, elastic, bounce

They go past the target or rebound. They make things feel physical, and they are the easiest to overuse:
**bounce only when the object has a reason** (elasticity, momentum, a surface).

| family | physics | looks like |
|---|---|---|
| **back** (outBack, inBack) | momentum carries it past the target once (or winds up backwards first) | one clean overshoot, exact duration |
| **spring** | a mass on a spring with friction | natural, decaying overshoot; the modern phone-UI feel |
| **elastic** | a spring with very little friction | several wobbles: rubber, jelly, cartoon |
| **bounce** | gravity + a hard floor + energy lost at each hit | arcs that touch the floor with sharp corners, never pass through it |

A spring swings *around* the target (both sides). A bounce never goes past the floor: it hits and rebounds, and
the contact is a sharp corner, not a smooth turn.

### 3.1 Numbers

**outBack overshoot by its `s` value** (GSAP `back.out(s)`): s 0.8 = 2.3 % (barely, premium); 1.0 = 3.7 %;
1.2 = 5.3 % (clean UI pop, good default); 1.7 = 10 % (classic); 2.0 = 13 % (bouncy); 2.5 = 19 % (playful);
3.0 = 25 % (cartoon). The peak comes at about 55-70 % of the time. inBack winds up by the same amounts.

**Spring by damping ratio ζ** (overshoot = `e^(-ζπ/√(1-ζ²))`):

| ζ | overshoot | wobbles | feel |
|---|---|---|---|
| 1.0 | 0 % | 0 | smooth, heavy, premium |
| 0.85 | 0.6 % | 0 | a hint of life |
| 0.8 | 1.5 % | 1 tiny | premium spring |
| 0.7 | 4.6 % | 1 | brisk, phone UI |
| 0.6 | 9.5 % | 1-2 | lively |
| 0.5 | 16 % | 2 | playful |
| 0.4 | 25 % | 2-3 | bouncy |
| 0.3 | 37 % | 3-4 | elastic |
| 0.2 | 53 % | 4+ | jelly, cartoon |

Remotion's `spring()` takes mass, stiffness and damping; its damping ratio is `damping / (2·√(stiffness·mass))`.
To get a spring that settles in `d` seconds with a "bounciness" b (0 = none, 0.3 = brisk): mass 1,
stiffness `(2π/d)²`, damping `4π(1-b)/d`. Example: 0.5 s, b 0.3 -> stiffness 158, damping 17.6.
`damping: 200` in our templates = no overshoot (text).

**Ground bounce by restitution e** (each rebound reaches e² of the previous height and lasts e times as long):

| e | rebound height | material | visible bounces |
|---|---|---|---|
| 0.2-0.35 | 4-12 % | heavy, dead: a phone, a box, a heavy title thud | 1 tiny |
| 0.4-0.55 | 16-30 % | normal object, icon, card (the classic bounce ease is e = 0.5, 3 bounces) | 2-3 |
| 0.6-0.75 | 36-56 % | rubber, playful | 3-4 |
| 0.8-0.9 | 64-81 % | super ball, cartoon | 4-6, rare |

Stop when the next bounce would be under 1-2 px.

### 3.2 Making a bounce look real

1. Arcs are parabolas: rising = outQuad, falling = inQuad, equal halves. The contact is a sharp corner.
2. Energy loss is geometric: heights shrink by e², airtimes by e. Bounces get smaller *and* quicker together.
3. Gravity looks stronger on small things. At 1080p: small icons 6000-9000 px/s², medium 4000-6000, huge or
   full-screen 2500-4000. Fall time = `√(2·height/g)`.
4. **Squash on contact, stretch in flight**, keeping the area (`scaleX = 1/scaleY`). On contact `scaleY = 1-k` with
   k 0.15-0.3 for cartoon or rubber, 0.05-0.12 for UI and premium; recover over 3-6 frames at 30 fps with outQuad or
   a ζ 0.5 spring. In flight stretch up to `1 + k/2` just before impact. Squash from the contact point
   (transform-origin at the bottom) so it doesn't float.
5. There must be a visible surface: a baseline, another element, the frame edge. A mid-air bounce looks like a bug.
6. Every contact is an ease-in landing (law 4): on the exact contact frame trigger the squash, a small camera shake
   for heavy hits (first contact only), dust or particles, the impact sound, and neighbours reacting outward from
   the contact point.
7. Sideways motion continues through the bounces and slows with friction (outQuad over the whole bounce); rotation slows too.
8. Heavier = fewer, smaller, quicker bounces and a stronger squash and shake.

### 3.3 When to use which

- **outBack, a designed pop.** Icons, buttons, badges, stickers, emoji, notifications, check marks, chips, small cards,
  logo stings. Ends exactly on its last frame, so it fits a beat precisely. Premium s 0.8-1.2, standard 1.2-1.7,
  playful 2-3. **inBack** is anticipation: a small wind-up before a launch or a purposeful exit (s 1.0-1.7).
- **Spring ζ 0.6-0.85, natural and modern.** Panels, cards, toggles, morphs (ζ 0.8-0.9), scale emphasis,
  follow-through on child elements, tiny camera settles (ζ 0.8-0.9), reactions to a hit. No fixed end: plan with the settle time.
- **Elastic ζ 0.15-0.4, personality.** Playful, kids, fun brands, a wobble after an impact, an attention wiggle on
  rotation, mascots. Mostly on scale and rotation; small distances on position. **Never** for serious, corporate,
  luxury, medical or money content, or on blocks of text.
- **Bounce, weight.** Things dropping onto a surface: letters landing on a baseline, icons falling into a grid,
  coins, items into a cart, a heavy title (e 0.2-0.3, one small bounce), a playful drop (e 0.5-0.7).

**Not allowed (or barely):** overshoot on opacity, blur or colour; on counters and chart values (at most 2 % on a bar
whose label shows the true number, never on a counter); springy exits (leaving things don't spring back); big
full-screen panels whose edges would show (ζ ≥ 0.85); a visibly wobbling camera; paragraphs. Serious or luxury tone:
at most ζ 0.8-0.9 or s ≤ 1.0, or nothing.

**Durations:** outBack fast 0.35 s / medium 0.5 / slow 0.8; inBack 0.3 / 0.45 / 0.7; spring ζ 0.6-0.85 (to settle)
0.4 / 0.7 / 1.1; elastic 0.6 / 0.9 / 1.4; a ground bounce comes from the physics, typically 0.5-1.4 s.

**Handing over after an alive curve** (same element): outBack at 70-85 % (after the overshoot peak);
spring ζ ≥ 0.7 at 45-60 % of the settle time; ζ 0.4-0.6 at 55-70 %; elastic at 60-75 % (after the second peak);
ground bounce never during the first fall, only from the second contact on; inBack never early (it is an ease-in).
Because motions are additive layers, the leftover wobble simply continues under the next motion.

---

## 4. Combining curves

### 4.1 Grammar

1. **One lead property, several followers.** The lead (usually position, or scale for a pop) gets the most
   characteristic curve and starts first; followers (opacity, blur, rotation, shadow, children) use equal or softer
   curves and start with it or 1-4 frames later.
2. **The lead sets the feeling.** Position on outExpo = an outExpo entrance, even if opacity is outQuad.
3. **Followers finish at different times:** opacity first (about 35 % of the lead's duration), blur next (about 55 %),
   the lead at 100 %, rotation or follow-through last (110-125 %). Staggered endings are what feels organic.
4. **Only one property overshoots.** If scale springs, position doesn't. Two overshooting properties look wobbly and cheap.
5. **Long moves travel on arcs.** For anything moving more than about 20 % of the frame: give x and y different curves
   (x inOutCubic, y inOutQuad), or add a sideways bump `sin(πt) × 5-15 % of the distance`. Throws: x linear-ish to
   outQuad (air drag), y outQuad up then inQuad down.
6. Sequences on one element follow the handover tables (3.3, 6.2); across elements, the stagger rules (6.5).
7. **Order by energy:** arrive (out) -> move (inOut) -> leave (in), or fall (in) -> hit -> rebound (out).
   Never two ease-ins in a row on one element without a landing between them.

### 4.2 Where each curve belongs

| curve | main uses | also | never |
|---|---|---|---|
| outExpo | entrances, snaps, reveals, punch-ins, beat hits | counters settling on the value, bars growing, mask reveals | exits; calm slow videos where it feels aggressive |
| outQuart | panels and cards sliding, heavier entrances, follow-ups | shadows, rotation settles, children | exits |
| outQuad | gentle settles, opacity in, blur out, small moves | ambient nudges, calm entrances | the hero move of a fast video |
| inCubic | exits | opacity out, the outgoing half of a transition | entrances; anything that must settle |
| inQuint | dramatic exits, whip-outs | a camera accelerating into a cut | small UI details |
| inCirc | slams, stamps, falls into an impact | the end of a zoom-through | anything without an impact reaction |
| inOutCubic | the default move, layout changes, pans, morphs, path draws | swaps, carousels | entrances from off screen |
| inOutQuint | big transitions, hero camera moves, whips | shared-element morphs | small elements |
| inOutSine | floats, breathing, slow drifts, sways | pendulums | main moves |
| outBack | pops: icons, badges, buttons, check marks | scale accents | exits, opacity, big panels, data |
| spring ζ 0.6-0.85 | physical UI, morphs, emphasis | children follow-through, camera settle (ζ ≥ 0.8) | opacity, numbers, a wobbling camera |
| elastic | playful reactions, wiggles, mascots | fun logo stings | serious tone, text blocks, camera |
| bounce | drops onto a surface | heavy thud titles | mid-air, exits |
| linear | drifts, spins, tickers, time remaps | | any main move |

### 4.3 Recipes (medium speed at 30 fps; f = frames)

**Entrances**
- **Premium rise** (default for text, cards, UI): y +60 -> 0 outExpo 18f; opacity outQuad 6f; scale 0.94 -> 1 outQuart 15f; blur 12 -> 0 outQuad 9f.
- **Punch from depth** (hero words, a statement on a beat): scale 1.25 -> 1 outExpo 18f; opacity 5f; blur 24 -> 0 10f.
- **Slide-in panel**: x 100 % -> 0 outQuart 21f; its children enter at 40 % with the premium rise, 3f apart; shadow fades in 15f.
- **Mask reveal** (the cleanest text reveal; headlines, lists): each line rises 110 % -> 0 inside a clipping box, outExpo 18f, lines 4f apart; optional 4° -> 0 rotation.
- **Pop** (icons, badges, notifications): scale 0 -> 1 outBack(1.5) 14f or spring ζ 0.55; opacity in 3f; rotation -10° -> 0 spring ζ 0.6.
- **Drop and bounce**: y -H -> 0 bounce e 0.5 about 24f; squash at contacts (k 0.12, recover 4f); neighbours react.
- **Heavy slam** (big titles, impact lines): y -H -> 0 inCirc 10f, then on the impact frame squash k 0.15 recovering in 5f, a 3f camera shake of about 8 px, dust, neighbours nudged.
- **Draw-on** (lines, icons, charts): path length 0 -> 1 inOutCubic 24f, a dot leading the stroke end; fill fades in after 70 %.
- **Growing bars**: height outExpo 18f, bars 3f apart; the value label counts up outExpo 18f and fades in at 60 %.
- **Unfold** (dividers, highlights, underlines): scaleX 0 -> 1 outExpo 15f from the centre or one edge; content rises in at +5f.
- **Assemble** (logos, "coming together"): pieces fly from scattered spots to their places outExpo 18f, staggered from the centre, rotation ±20° -> 0.
- **Typing**: each character fades and rises 8 px, outQuad 5f, 1f apart; the cursor blinks in steps.

**Emphasis** (already on screen)
- **Beat pulse** (a spoken key word): scale +8 % outExpo 4f, back inOutCubic 12f, as an extra layer.
- **Spring pop** (a tap): a +0.1 scale kick with a ζ 0.5 spring, about 20f.
- **Shake "no"** (wrong answer): x damped sine, 3-4 cycles, 12 px, decay `e^(-5t)`, 10-12f.
- **Wiggle** (look here): rotation ±6°, ζ 0.3, 18f.
- **Nod "yes"**: y +6 px outQuad 4f, spring back ζ 0.6.
- **Highlight sweep** (key phrase): a box behind the text scaleX 0 -> 1 outExpo 12f.
- **Glow flash** (hits): brightness up outExpo 3f, down inOutQuad 15f.
- **Lift** (focus): y -8 px while the shadow grows and softens, outQuart 9f.

**Moves**
- **Standard**: inOutCubic 21f, on an arc if long.
- **Dramatic**: inOutQuint 27f with motion blur.
- **With follow-through**: parent inOutCubic 21f; children same curve 2-4f later; a ±3° lean into the move that settles with a ζ 0.7 spring.
- **Swap** (reordering, comparisons): both cross inOutCubic 18f, 2f apart; the front one swells to 1.05 at the middle.
- **Morph** (card -> full screen): position and size inOutQuint 24f or spring ζ 0.85; radius and colour inOutCubic.
- **Along a path** (flows, journeys): progress inOutCubic, rotation follows the tangent.

**Exits** (60-70 % of the matching entrance time)
- **Clean exit** (default): y 0 -> -40 inCubic 12f, opacity inQuad over the last 6f.
- **Anticipated exit** (energetic): inBack(1.4) 14f off screen.
- **Suck-out** (into a point): scale 1 -> 0 inQuint 12f, rotation +30°.
- **Fall-off**: y inQuad 15f, rotation ±15°.
- **Conveyor**: x 0 -> -110 % inCubic 12f, the same direction the next item enters.
- **Fade-down** (calm): y +16 inCubic 9f, opacity inQuad, blur 0 -> 8.

**Physical and character**: throw and land (wind back 8 % inOutQuad 6f, launch on a gravity arc, squash and bounce
e 0.4 on contact); toss a card (position outQuart 18f, rotation from ±25° to ±4° on a ζ 0.6 spring, shadow follows);
push (A slows with outQuart; on contact B takes the impulse with outExpo, and its neighbours ripple); pendulum
(rotation inOutSine loop, 2-4 s period, 2-8°); rolling (x outQuad, rotation = distance ÷ radius so it never slides);
hanging spring (ζ 0.3-0.5 after a drop with a slight stretch at the bottom).

**Camera**: see section 9. **Transitions**: section 11.2. The core: the outgoing side uses ease-in, the incoming side
ease-out; cut at the outgoing side's peak speed; the incoming element starts at 60-80 % of the exit; same direction.

### 4.4 Chains on one element

| chain | curves and handover |
|---|---|
| arrive -> reposition | outExpo -> at 50 % -> inOutCubic |
| arrive -> live -> leave | outExpo -> living hold -> inCubic (the normal life of an element) |
| arrive -> emphasise -> leave | outExpo -> at 50 % -> beat pulse on the word -> inCubic |
| wind-up -> launch -> land | inOutQuad back 8 % -> at 100 % -> outExpo or a gravity arc -> contact -> squash + spring |
| fall -> hit -> rebound -> settle | inQuad / inCirc -> impact frame -> outQuad up -> inQuad down -> ζ 0.6 squash recovery |
| pop -> settle -> float | outBack or spring -> at 75 % -> inOutSine float loop |
| grow -> morph -> expand | outExpo scale -> at 55 % -> inOutQuint morph -> at 68 % -> camera punch-in |
| exit A -> enter B (two elements) | inCubic on A; at 60-80 % of it, outExpo on B |

**Handover matrix (same element, A then B):** after an ease-out, any family may start early (6.2 table); after an
in-out, start at 65-85 %; after an ease-in, nothing starts until it ends, except an impact reaction (spring or back)
starting exactly on its last frame; after a spring or back, start after the main peak.

---

## 5. Speed tiers

Each curve has a fast, medium and slow version. Pick **one main tier per video**; borrowing from the next tier for
contrast is good (a slow camera under fast elements looks great). Link it to the tempo: one beat = 60 / BPM seconds;
fast ≈ half a beat (hype, 120+ BPM, quick talkers), medium ≈ one beat (explainers, UI), slow ≈ two beats (cinematic, emotional).

| curve | fast | medium | slow |
|---|---|---|---|
| outExpo | 0.35 s (10f at 30 fps / 21f at 60) | 0.6 s (18 / 36) | 1.0 s (30 / 60) |
| outQuart | 0.3 s (9 / 18) | 0.5 s (15 / 30) | 0.8 s (24 / 48) |
| outQuad | 0.25 s (8 / 15) | 0.4 s (12 / 24) | 0.7 s (21 / 42) |
| inCubic | 0.25 s (8 / 15) | 0.4 s (12 / 24) | 0.6 s (18 / 36) |
| inQuint | 0.3 s (9 / 18) | 0.5 s (15 / 30) | 0.8 s (24 / 48) |
| inCirc | 0.25 s (8 / 15) | 0.4 s (12 / 24) | 0.6 s (18 / 36) |
| inOutQuad | 0.35 s (10 / 21) | 0.6 s (18 / 36) | 1.0 s (30 / 60) |
| inOutCubic | 0.4 s (12 / 24) | 0.7 s (21 / 42) | 1.2 s (36 / 72) |
| inOutQuint | 0.5 s (15 / 30) | 0.9 s (27 / 54) | 1.5 s (45 / 90) |
| camera move | 0.8 s | 1.5 s | 2.5-4 s |

- **outExpo needs more time than you think**: a 0.6 s expo looks like a 0.26 s snap plus a silky settle. Too short and the settle disappears.
- **Ease-ins stay short**: a slow ease-in looks hesitant. Exits ≈ 60-70 % of the matching entrance.
- **Longer distance, a bit more time**: duration grows with the square root of distance (4x farther ≈ 2x longer).
- Frame rate: match the footage for edits with a speaker (usually 30). Pure motion-graphics videos look smoother at
  60 fps (`"fps": 60` in the plan), especially fast expo and circ moves.

---

## 6. Overlap: motion that flows

### 6.1 Why

A body never stops completely before the next action: the hand turns before the arm finishes reaching. If motion A
stops dead and then B starts, the viewer sees two robotic commands. If B starts while A is still settling, they see
one gesture. So the second motion always starts in the **settling tail** of the first, and both are summed.

### 6.2 When to start the next motion (same element)

| motion A | start B at (% of A's time) | default | A is then |
|---|---|---|---|
| outExpo | 40-65 % | 50 % | 97 % there |
| outQuart | 50-70 % | 60 % | 97 % |
| outQuad | 60-80 % | 70 % | 91 % |
| inOutQuint | 60-75 % | 68 % | 95 % |
| inOutCubic | 65-80 % | 72 % | 91 % |
| inOutQuad | 70-85 % | 75 % | 94 % |
| any ease-in | 100 % (no overlap) | 100 % | |

The rule behind it: hand over when A has covered about 90-97 % of its distance and its speed has dropped to about
30 % of its peak. Earlier end of each range for fast videos, later for calm ones. Never wait for 100 % on a decelerating curve.

### 6.3 Build it with additive layers (always)

Never animate a property as "if frame < x use this, else that" restarting from the current value: overlapping
segments jump. Instead **each motion is a change (delta), and all deltas are added to a base value**:

```ts
// value(frame) = base + Σ delta × ease((frame - start) / dur)      (motion.ts: additive, after)
const enter = { start: 0, dur: 18, delta: -400, ease: outExpo };          // rises into place
const grow  = { start: after(enter, 0.5), dur: 15, delta: 0.25, ease: outQuart };  // starts at frame 9
const slide = { start: after(grow, 0.6), dur: 21, delta: -300, ease: inOutCubic }; // starts at frame 18
const y = additive(frame, 400, [enter]), scale = additive(frame, 1, [grow]), x = additive(frame, 0, [slide]);
```

Every eased delta is continuous, so the sum is continuous: nothing can jump, however much the motions overlap.
Two motions can even share a property (a big outExpo move plus a small correction) and blend naturally.
In GSAP the same idea is two tweens on different properties, or `x` plus a wrapper's `x`, with `"+=..."` relative values
placed at overlapping times on the timeline.

### 6.4 The ease-in exception

If motion A on an element is an ease-in, the next motion on **the same element** starts exactly at A's last frame, or
after a deliberate pause. Why: an ease-in gains speed all the way and peaks on its last frame (3x average for cubic,
5x for quint, unbounded for circ). Changing course at full speed reads as a glitch and steals the impact. At 70 % of
its time an inCubic has covered only 34 % of its distance, an inQuint 17 %.

At the end of an ease-in, do one of these:
1. **React on the impact frame**: squash (`scaleY` 0.85-0.9, `scaleX` 1.08-1.12) recovering with outQuart in 6-10f;
   or a small rebound (outQuad up 8-15 % of the fall, inQuad down); optional camera shake 2-4f, 4-12 px; dust, ripples
   or neighbours pushed with outExpo from that frame.
2. **It exits**: gone, its chain ends.
3. **A deliberate pause** of 2-6 frames for tension (the rest of the frame keeps moving).

Allowed: an ease-in may *start* during the tail of an earlier ease-out (it starts at zero speed), e.g. enter with
outExpo, begin the inCubic exit at 60 % of it. And a *different* element may overlap an ease-in exit: in a transition
the incoming element starts its outExpo at 60-80 % of the outgoing exit.

### 6.5 Stagger: groups move as a wave

When two or more elements do the same motion, they **never start on the same frame**. The offset turns N motions into
one wave that the eye reads as a single gesture.

**How big:** 8-15 % of one item's duration = a tight cascade (default); 15-30 % = a distinct sequence (counting,
emphasis); above 40 % it is just separate animations; 0 % only for parts of one object (an icon and its own shadow).

| elements | gap at 30 fps | at 60 fps |
|---|---|---|
| characters | 1f | 1-2f |
| words | 2-3f | 3-5f |
| lines of text | 3-5f | 6-10f |
| icons, list rows, small UI | 2-4f | 4-8f |
| cards, tiles | 3-5f | 6-10f |
| big panels | 5-8f | 10-16f |

Fast videos x0.7, slow x1.4. When items are tied to spoken words (`"say"` in our plans), the words set the timing
instead, and these gaps are the minimum between items that land close together.

**Cap the spread:** `gap × (n - 1)` stays within one item's duration (60 % in fast videos), or the viewer waits for
the last item. For big groups shrink the gap (fractional frames are fine: easing runs on continuous time) or stagger by
word instead of by letter (`staggerGap` in motion.ts).

**Patterns** (all in motion.ts):
- **Reading order** (lists, text): `i × gap`.
- **Eased spread**: total spread fixed, gaps vary; outQuad bunches the start (a burst that relaxes), inQuad builds up.
- **Centre out**: the middle first, spreading both ways (symmetric rows, logos, titles).
- **From a point**: delay grows with distance from a cause (an impact, a click, a landing): the most physical pattern.
  Wave speed about 40-120 px per frame at 1080p.
- **Diagonal** for grids: `(row + col) × gap`.
- **Organic jitter**: ±15-30 % seeded variation on top of any pattern (never `Math.random()`).

Direction: reading order for text; the side the items come from leads (they look pulled in); a cause starts the wave.
**Exits stagger too**, with 60-70 % of the entrance gap, in the same order (a conveyor) or reverse (closing).
**Every property of an item shifts by its delay**: never stagger positions while fading the whole group at once.
A staggered group counts as one motion: the next beat starts when the *last* item reaches its handover point (earlier,
around the middle item, if the next beat is in another part of the frame). For a very organic feel also vary each
item's duration by ±5-10 % (seeded).

### 6.6 Secondary properties ride on the main move

| secondary | timing against the main move (duration D) | curve |
|---|---|---|
| opacity in | with the move, 30-40 % of D | outQuad or linear |
| opacity out | the last 40-50 % of an exit | inQuad |
| blur in (12-24 px -> 0) | with the move, 50-60 % of D | outQuad |
| scale in (0.85-0.92 -> 1) | with the move, 80-100 % of D | outQuart / outExpo |
| rotation settle (±2-6° -> 0) | with the move, 100-120 % of D (ends last) | outQuart |
| children (icon in a card, text in a button) | 2-4f after the parent | same as the parent |

Entrances rarely start from scale 0: use 0.85-0.92 with opacity and blur. Scale from 0 only for pops (dots, badges,
bubbles), with outExpo or outBack 1.2-1.7.

---

## 7. Pacing and rhythm

Perfect curves with bad pacing make a bad video; average curves with great pacing still feel good. Rhythm serves the
emotion and the message, which come first. Treat the edit like music: tempo, beats, accents, rests, builds, drops.

**Words:** *tempo* (the base speed, BPM or frames per beat); *beat grid* (the frames where beats fall); *rhythm* (which
beats carry events, accents, rests); *pacing* (how fast information arrives); *accent* (the frame where something
important visibly happens); *energy* (speed x size x density x contrast); *breath* (a planned calmer moment).

### 7.1 Write a pacing profile before animating

Put it at the top of the motion score (section 12):
```
PACING PROFILE
mode:          FAST | SLOW | VARIABLE (with a section map)
tempo from:    music BPM | the voice's rhythm | chosen (100-120 BPM)
fps:           30 (footage) | 60 (pure motion graphics)
frames/beat:   fps × 60 / BPM
grid:          bar = 4 beats | beat | ½ | ¼
speed tier:    fast | medium | slow (per section if VARIABLE)
durations:     3-4 values, all multiples of the beat, e.g. {½, 1, 2} beats
event every:   target interval between main events
holds:         minimum reading times (7.5)
energy map:    hook 5 -> body 3 -> build 4 -> climax 5 -> outro 2
shutter:       180° (whips 360°)
house style:   entrance, exit, move, camera, bounce character
```
For talking-head edits the plan already carries most of this: the learned style's `pacing`, the hook length, and the
transcript's word times. Write the motion-specific lines (tier, durations, house style, energy map) as a `"note"` in the
plan so every new graphic follows them.

### 7.2 The three modes (one dominant per video)

| | FAST | SLOW | VARIABLE |
|---|---|---|---|
| feels | energetic, hype, punchy | cinematic, premium, calm | story-driven, builds and drops |
| content | promos, hooks, launches, tech | brand films, emotional stories | explainers, most voice-over videos |
| tempo | 120-150+ BPM feel | 60-90 BPM | changes by section |
| a new main event every | 0.3-0.6 s | 1.2-2.5 s | 0.4 s at the climax, 1.5 s+ in breaths |
| durations (beats) | ¼, ½, 1 | 1, 2, 4 | ¼ to 4 |
| shortest readable hold | 0.6-1.0 s | 2-4 s | per section |
| stagger | x0.7 | x1.4 | per section |
| camera | always moving, punch-ins on beats, whips | long continuous glides, 2.5-4 s moves | calm in breaths, aggressive in builds |
| transitions | whips, cuts on the beat, flashes, zoom-throughs | morphs, slow pushes, moving dissolves | matched to the section |
| overshoot | snappy (back 1.2-1.7, ζ 0.6-0.7) | minimal (ζ ≥ 0.85) or none | per section |

Never mix modes by accident: a 3-second frozen-feeling hold in a fast video, or one random snappy move in a slow one,
breaks the rhythm. Any contrast is planned in the energy map.

### 7.3 The beat grid

**Where the tempo comes from:** music -> detect its beats (the user's music file; `librosa.beat.beat_track` if
installed, otherwise an onset-strength autocorrelation between 60 and 180 BPM), and use the detected beats because
live music drifts. Voice only -> the voice is the metronome: events sync to word and phrase starts from the transcript;
other events snap to a soft grid (100-120 BPM). Nothing -> choose: fast 128, medium 110, slow 80.

Frames per beat: 60 BPM = 30f at 30 fps; 90 = 20f; 100 = 18f; 120 = 15f; 128 = 14.06f; 140 = 12.86f (double at 60 fps).
For non-whole values compute each beat as `round(index × framesPerBeat)` from the start, so rounding never drifts.

| grid level | events |
|---|---|
| bar or phrase (every 4-8 beats) | scene transitions, big camera moves, section changes, logo hits, the climax |
| beat | main entrances and exits, punch-ins, key-word pulses |
| half beat | secondary events, the second of a pair |
| quarter beat | stagger gaps, micro accents (fast mode only) |
| off the grid | only continuous layers: drifts, floats, follow-through, blur |

**Put the accent, not the first keyframe, on the beat:**

| curve | where the eye feels the hit | on the beat |
|---|---|---|
| ease-out, back, spring | the first frames | the START |
| ease-in, gravity | the last frame (impact, exit) | the END |
| in-out passing through (whips, transitions) | the middle | the MIDDLE (also where the cut goes) |
| in-out arriving somewhere | the arrival | the END (start ½-1 beat earlier) |
| bounce | each contact | the first contact |
| wind-up then launch | the launch | the launch frame |

### 7.4 Sync to the voice

1. Use the word timestamps (`transcript.json`). Without them sync is a guess.
2. **One visual idea per spoken idea.** A new main event at each new phrase; inside a phrase, accent 1-2 key words
   (nouns, numbers, meaning-carrying verbs) with an entrance, a pulse, a highlight sweep or a punch-in.
3. **The picture leads the sound, never trails it.** People notice sound arriving early after about 45 ms but accept
   it late up to about 125 ms. So land the visual accent on the word's first frame or 1-2 frames (33-66 ms) before it,
   never after. The engine lands `"say"` items 0.08 s early for this reason.
4. On-screen text appears with or just before it is spoken and stays at least until the phrase ends plus its reading time.
5. **Pauses are breaths, not stops.** In a pause over 0.4 s, transition or move the camera; don't add new information
   (the viewer is processing). Use the pause to *move*.
6. Match the delivery: excited voice, fast accents; calm voice, slow moves; a rising sentence, building motion.

### 7.5 Reading time (minimum fully-readable hold before the exit starts)

| text | minimum |
|---|---|
| 1-2 punch words that are also spoken | 0.5-0.7 s (fast mode) |
| 1-3 words not spoken | 1.0 s |
| short phrase (≤ 6 words) | max(1.2 s, characters ÷ 14) |
| sentence | max(1.8 s, characters ÷ 13) |
| numbers, stats, prices | 1.5-2.0 s |
| lists | each item its own phrase time; the list stays 0.8 s after the last item lands |
| logo, end card | 1.5-3.0 s |

Animated text competes with motion, so it needs more time than subtitles (which use roughly 5/6 s minimum and
about 17 characters per second). During every hold the element keeps living (drift, slow scale, camera).

### 7.6 Keep the rhythm

1. Snap every main event's accent frame to the grid (±1 frame) or to its word.
2. **Use a small set of durations** (3-4, all multiples of the beat). Random durations destroy rhythm even when each
   motion looks fine alone.
3. **Same action, same timing** everywhere in the video.
4. **3 + 1**: repeat a pattern three times, change it the fourth (bigger, faster, other direction, or a held breath).
5. Gaps between events stay steady, speed up or slow down smoothly, or break on purpose at a structural moment.
   Never 2f, 40f, 9f, 30f at random.
6. Because of overlap and living holds there is never a gap of nothing between beats.

### 7.7 Contrast, builds, breaths, drops

- Speed is relative: a hit feels huge only after something slower. **Breath before the hit**: 4-12 frames of lower
  energy (camera settling, elements in living holds, no new events), then the hit on the downbeat with outExpo,
  a punch-in, a flash and blur.
- **Build**: halve the interval step by step (2 beats -> 1 -> ½ -> ¼) while the camera speeds up and pushes in, ending on a downbeat hit.
- **Release** after the climax: one tier slower, softer curves, wider camera.
- **Drop** (the musical drop): the densest motion of the video.
- **Ending** (last 10-15 %): slow down, calm drift, the CTA or logo landing on the last strong beat, then a living
  hold. Never end on a frozen frame.

### 7.8 Energy map

| energy | tier | main event every | camera | accents | typical section |
|---|---|---|---|---|---|
| 5 | fast | 0.3-0.5 s | whips, punch-ins on beats | every beat | hook, drop, climax |
| 4 | fast/medium | 0.5-0.8 s | active, overlapping moves | most beats | build, key features |
| 3 | medium | 0.8-1.2 s | continuous travel | phrase starts, key words | the body |
| 2 | medium/slow | 1.2-2.0 s | slow push or drift | key words only | breath, emotion, outro |
| 1 | slow | 2.0-3.0 s | drift only | none | a rare dramatic pause (still moving) |

Default shapes: **shorts** start at 5 for the first 1-2 s (the first motion by frame 3, no fade from black), body 3-4
with 3 + 1 variation, a 5 climax at 70-85 % of the runtime, a 2-3 ending. **Explainers**: hook 4, body 3 following the
voice, 4 on reveals, outro 2-3. **Cinematic**: 2, a slow build to 4, one 5 moment, 2 to finish.
These fit with `pacing-and-face-time.md`: the face-time and graphics rules decide *what* is on screen; this map decides
*how hard it moves*.

### 7.9 Focus: one hero at a time

- At any moment ONE main motion owns attention; the rest are secondary (smaller, softer, staggered) or ambient.
  Two equal heroes moving in different corners read as chaos. Budget: 1 main + 2-3 secondary + ambient + camera.
- **Lead the eye**: the next main event starts where the eye already is (near where the last motion ended, or along
  its direction, within about a third of the frame). If it must be far away, carry the eye there with the camera or a
  connecting motion (a line drawing across, an element travelling).

### 7.10 Scenes and transitions

Scene length (one visual idea): fast 0.7-1.5 s, medium 1.5-3 s, slow 3-6 s; in shorts a new visual idea at least every
2-3 s. Transitions land on bar or phrase downbeats; their length: fast ½ beat, medium 1, slow 2. The transition
carries the outgoing scene's momentum into the next (same direction).

### 7.11 Speed ramps

For a slow-motion hang inside a move, animate *scene time* instead of each tween: a speed curve that eases from 1 down
to (say) 0.25 and back up with inOutCubic ramps, integrated into a time lookup that all tweens read. Speed changes
smoothly, never jumps; motion blur uses the real per-frame speed (it shrinks in slow motion); words still land on time.
For footage, `broll` `speed` and `roughcut.py speed` handle constant speed changes.

### 7.12 Pacing checks before delivering

1. Every main accent within ±1 frame of the grid or its word (0-2 frames early, never late).
2. Gaps between main events: no outlier above 2x the section's median unless marked as a breath.
3. Every main duration is one of the chosen durations.
4. Every text element meets its reading time.
5. Event density per section matches the energy map.
6. Shorts: the first main motion by frame 3, no static or black opening.
7. The last frames still move; the final accent lands on the last strong beat.
8. **Watch it twice**: once with sound (does it groove?), once muted (does the motion alone have rhythm?).

---

## 8. Every frame moves

A frozen frame turns a video into a slideshow and attention drops.

1. **Zero dead frames**: no frame where every element *and* the camera move less than 0.3 px (1080p).
2. A main event (entrance, transform, exit, transition, camera beat) at least every 0.5-1.0 s (0.3-0.5 s in fast videos).
3. The next beat's first motion starts in the current beat's settling tail.
4. **Nothing lands and freezes.** After settling, an element goes into a **living hold**: a slow scale creep of +1-3 %
   over the hold; or a 3-10 px drift continuing its last direction (keeps the momentum); or a float (sine, 3-6 s
   period, 2-6 px, a different phase per element). Backgrounds shift slowly (gradient drift, particles, light grain).
5. The camera drift runs under everything (section 9).

**Momentum across beats**: if beat 1 ends moving left, beat 2 enters moving left. Reversing across a cut feels like a
collision unless that is the point.

**Self-check**: for graphics built in code, sample each element's position, scale and rotation every frame and flag
frames where the largest change is under 0.3 px (`deadFrames` in motion.ts). For a rendered video, `qc.py` flags frozen
stretches; also look at the stills. The longest gap between main events must stay under 1.0 s (0.5 s in fast videos).

---

## 9. The camera

The camera moves every pixel at once: a bad camera ruins good animation, a good one makes simple animation look
expensive. In code the camera is one transform (translate, scale, rotate) on a root container that holds every layer.
For camera footage the engine's camera is `punch` (zoom on the face) and the `zoom` / `focus` moves on b-roll;
these rules apply to both.

### 9.1 The camera follows every law

Every camera move has a curve (linear only for the drift); its speed is never zero; the next move starts in the
previous move's settle (never parks); an accelerating move ends in a cut, transition or impact, never a reversal at
speed; it does not start on the same frame as the hero element (it follows 2-4 frames later, or leads 2-6 frames
earlier to reveal where the hero will land); it is inside the motion blur; its speed and size follow the energy map;
moves are big, everything small is drift; direction carries across cuts; one camera personality per video; shake is
seeded noise.

### 9.2 The camera as layers added together

| layer | what | curve | on? |
|---|---|---|---|
| 1 drift | slow push (scale 1.00 -> 1.05-1.10 over the scene), sideways travel 2-5 % of the width, roll ≤ 1.5° | linear / long inOutSine | **always** |
| 2 beat moves | punch-ins (+15-35 % outExpo), pans and pushes (inOutCubic, inOutQuint for drama), whips | out / inOut / in | by the energy map |
| 3 follow | keeps the hero framed when it travels | spring ζ 0.9-1 (lags 4-8f) | when the hero moves |
| 4 operator settle | a tiny human overshoot at the end of beat moves | spring ζ 0.8-0.9, ≤ 2 % | optional |
| 5 shake | impact shakes, handheld breathing | smooth noise x decay | on events, or by style |

Camera = drift + beat moves + follow + settle + shake (`cameraAt` pattern in motion.ts).

- **Zoom in log space** (add to `log(zoom)`, then `exp`): going 1 -> 2 should feel like 2 -> 4.
- **Zoom toward the subject**: animate the focus point with the zoom, on the same curve, or the subject slides away
  (the most common camera bug). The engine centres punch-ins on the plan's `face`; graphics and b-roll use `focus`.
- **Push (dolly) is not zoom**: in layered 2.5D scenes a push changes the parallax (near layers grow faster), which feels
  like moving through space; a zoom scales everything equally and flattens. Push for "going in", zoom for punch-ins.
- One source of truth: every layer reads the camera from one function; never fake a camera by moving the background alone.

### 9.3 It never parks

The drift keeps it moving even when a beat move settles (additive layers blend the settle into the drift). The next
beat move starts at: outExpo punch-in 45-60 %; outQuart travel 55-70 %; inOutCubic pan 65-75 %; inOutQuint hero move
60-72 %; spring settle 40-55 %; an ease-in into a cut: only at the cut. Drift-only stretches stay under 2 beats in fast
mode, 1 bar in medium, 2 bars in slow. Direction changes blend into a curve during the overlap; a full reversal waits
until 85 % or hides in a cut. Across cuts the camera keeps its direction. The last frame still drifts.

### 9.4 Camera by energy

| energy | drift | beat moves | size | curves | shake / roll |
|---|---|---|---|---|---|
| 5 | zoom 3-6 %/s or travel 4-8 % of width/s | every 1-2 beats | 30-60 % of frame, zoom ±20-40 % | outExpo punch-ins, inOutQuint whips, inQuint into cuts | impact shakes; roll accents 3-8° |
| 4 | 2.5-4 %/s | every 2-4 beats | 25-40 %, zoom ±15-25 % | inOutCubic/Quint + punch-ins on accents | light, big hits only |
| 3 | 2-3 %/s | every 1-2 bars | 15-30 %, zoom ±12-20 % | inOutCubic travel | none or handheld breathing |
| 2 | 1-2 %/s | every 2-4 bars | 10-20 %, zoom ±8-15 % | inOutQuad / sine long pushes | none |
| 1 | 0.5-1 %/s | drift only | | linear / sine | none |

Energy changes ramp the camera over at least half a beat (fast) to a bar (slow), never a jump. Fast: the camera
performs (punch-ins on beats, whips on downbeats). Slow: a dolly on rails (long overlapping 2-4 s glides).
Punch-ins start on the beat; a move into a cut ends on it; travel arrives on it.

### 9.5 Big enough to be felt

A beat move translates at least 15-40 % of the frame or zooms at least ±12-15 % (25-60 % for drama); rolls 2-8° in
transitions, ambient roll ≤ 1.5°. Anything under about 5 % reads as an accidental wobble: commit to a move or make it a
drift. On talking-head footage punch-ins are smaller by necessity (`zoom` 1.06-1.18, see `editing-cuts.md`): that is
fine because the cut to a new framing does the work.

**Never show the edge**: the background must extend past the frame by the largest camera offset plus shake; a roll
needs extra zoom of at least `cos θ + (long side ÷ short side) × sin θ`: 1° -> 1.031, 2° -> 1.061, 3° -> 1.092,
5° -> 1.151, 8° -> 1.238 (16:9 or 9:16).

### 9.6 What each camera move says

| move | says | use for | curve and size |
|---|---|---|---|
| push-in | importance, intimacy, "listen" | key lines, the hero product, emotion, the drift | drift 3-8 % per scene; beat inOutCubic 15-30 % |
| pull-out | context, reveal, release, ending | showing the whole layout, outros | inOutCubic / Quint 20-50 % |
| punch-in (snap zoom) | emphasis, a hit | key words, punchlines, hooks | outExpo 8-18f, +15-35 %, on the beat |
| crash zoom | shock, urgency | hooks, the reveal before a cut | inQuint into a cut / outExpo out of one |
| sideways travel | progress, sequence, time | lists, timelines, step by step | inOutCubic, 30-100 % of the frame per step |
| vertical travel | rising = hope, reveal; falling = arrival | openings, endings, scrolling layouts | inOutCubic / Quint |
| roll | energy, instability | fast transitions, hype | inOutQuint + blur; ambient ≤ 1.5° |
| orbit / 3D tilt | showcase, premium | devices, cards, products | inOutCubic, 10-30°, 1-3 s |
| whip | energy, scene change | transitions on downbeats | inQuint out -> outExpo in, 360° blur |
| follow | connection with the subject | a hero travelling across the canvas | spring ζ 0.9-1 |
| reveal past a foreground object | discovery, depth | openings, product reveals | inOutCubic, foreground at 1.5-2x parallax |
| focus pull | attention shifts | from one element to another with little camera move | inOutCubic, 0.5-1 s |
| handheld | real, documentary, native social | talking heads, real footage | breathing noise (9.9) |

**Every beat move has a reason**: follow, reveal, emphasise, transition, or emotion (in for tension, out for release).
Only the drift needs none. Write the reason next to each camera beat in the motion score.

**Framing while moving:** give a moving subject more room ahead than behind (about 60/40); every move ends on a
deliberate frame (centred, or on a third line, horizon level); in 9:16 land important content inside the safe area
(`formats-and-safe-zones.md`), it may pass through the edges while moving but never rest there; compute a punch-in's
target zoom from the subject's box plus a margin so nothing important is cropped.

### 9.7 Depth and parallax

Give each layer a depth and move it by camera x factor: background 0.2-0.5x, main content 1.0x, foreground accents
1.3-2.0x. Parallax on zoom too: layer scale = `1 + (zoom - 1) × factor`. 3-5 clearly separated layers read as depth;
many tiny differences read as mush. 1-3 blurred foreground shapes, particles or light streaks crossing the camera per
scene are the strongest "real camera" signal. Depth of field follows depth (blur grows with distance from the focus
plane; the hero stays sharp). Keep each layer's factor constant during a move.

### 9.8 Following a moving element

Lag it, don't lock on: a critically damped spring computed per frame (Remotion: `spring({frame: frame - moveStart,
fps, config: {damping: 200, stiffness: 80}})`), never state carried between frames. Use a **dead zone** (the camera
ignores small moves inside the central 20-30 % of the frame), **lag then catch up** (start 4-8 frames after the hero,
settle after it lands), and **look ahead** (aim a bit ahead in its direction of travel). Follow the hero only, one at a time.

### 9.9 Shake and handheld

Bad shake looks amateur and can make people feel sick (jittery whole-frame motion is the worst offender).
1. **Smooth seeded noise, never per-frame random values.** Separate seeds per axis so x, y and roll don't move together.
2. **Trauma model**: each event adds trauma (0-1), trauma decays linearly, visible shake = trauma² x max amplitude x
   noise. Small hits barely register, big ones feel violent, overlapping hits add up.
3. Mostly rotation (±0.3-1.5°), some translation (0.3-1.5 % of the frame).
4. Two profiles only: **handheld breathing** 0.3-1.5 Hz, 0.2-0.6 % and 0.2-0.6°, continuous (documentary, UGC);
   **impact** 8-15 Hz, 0.5-1.5 % and 0.5-1.5° at full trauma, gone in 4-10 frames, on the contact frame.
5. Shake the camera, never individual layers. Shake sits inside the motion blur and needs the extra margin of 9.5.
6. Sparingly: the first contact of heavy impacts and major drops only. (`shakeAt` in motion.ts.)

### 9.10 Speed and comfort limits

At low frame rates a camera gliding at a constant medium speed across text or thin lines *judders*. Rule of thumb at
24 fps: no faster than one frame width every 7 s (about 11 px per frame at 1920 px; 9 at 30 fps; 4.6 at 60 fps).
So: sustained linear travel stays at drift speed; anything faster is a short eased move with blur at its peak;
reduce fine contrast during fast travel (blur, depth of field); use 60 fps for pure motion graphics.
Comfort on a phone held close: roll ≤ 8° per move (spin transitions only, ≤ half a beat, blurred); no sustained camera
oscillation or sway faster than about 1 Hz; no continuous high-frequency shake; never a big roll and a big zoom at once.

### 9.11 Camera patterns that work on social video

1. **Punch-ins reset attention without a cut**: on one static shot alternate wide -> punch-in (+15-25 %) on the key
   word -> drift -> ease back out at the next phrase; one shot feels like several cameras.
2. **Snap push on the beat**: outExpo +15-30 % in 6-10f from the beat, with blur and a light shake (trauma 0.2-0.4)
   for hooks, punchlines, drops.
3. **Hook camera**: frame 0 already moving (crash zoom or fast push), the first camera beat within 0.5-1 s.
4. **Zoom transition**: push hard into scene A (inQuint, peak speed at the cut), continue the same push into scene B
   (outExpo from oversized back to normal); one zoom direction across the cut.
5. **Speed-ramp energy**: fast -> slow-motion hang -> fast + punch-in + shake on the beat (fast mode only).
6. **Screen recordings**: follow the active area (cursor, focused element) with a ζ 0.9-1 spring, zoom 1.5-2.5x into
   each interaction, drift while it happens, pull out between steps (`broll` `zoom` + `focus`, `screen-and-presentation.md`).
7. **Kinetic typography camera**: phrases placed around a large canvas (offset, rotated, scaled); the camera travels to
   each new phrase with overlapping moves, so the move *is* the transition.
8. **Product or 3D card showcase**: slow push + 10-20° orbit + strong depth spacing + foreground shapes + a light sheen
   synced to the orbit; slow, continuous, never stopping.
9. **Breathing between sections**: each section ends with a slow push-in; the next begins with a slight pull-back.
10. **Loops**: the last frame's camera (position, zoom, direction) matches frame 0.

### 9.12 Camera and elements together

- Same direction = speeds add (good for hits, bad for calm content); opposite = collision energy.
- While text must be read, its *on-screen* speed (element + camera) stays at drift level, about ≤ 3 % of the frame per second.
- Hero entrance: the camera follows 2-4 frames later with a softer curve, or anticipates 2-6 frames earlier. Never the same frame.
- **The one exception: an impact.** A slam (ease-in) + camera punch-in (outExpo) + shake all fire on the same contact
  frame, because it is one physical event.
- Before a big hit the camera settles (only the drift remains) for 4-12 frames, then punches in on the downbeat.
- One hero, one camera intention.

### 9.13 Camera checks

Speed above zero every frame; every beat move ≥ 15 % (travel) or ≥ 12 % (zoom), otherwise it is drift; moves overlap
per 9.3; camera beats on the grid; no reversal at speed; the frame corners always inside the background (travel + zoom
+ roll + shake); shake seeded, smooth and decaying; no linear travel above the judder limit; roll ≤ 8° per move;
text readable while moving; direction kept across cuts; the last frame moves.

---

## 10. Motion blur

Fast eased moves cover large distances in 1-3 frames. Without blur they **strobe**: separate sharp copies jumping
across the screen, the clearest sign of amateur code animation. A real camera's shutter stays open for part of each
frame and records the object smeared along its path. Reproduce that physics, not a generic blur filter.

### 10.1 The physics

- Exposure per frame = `(shutter angle ÷ 360) ÷ fps` (180° at 30 fps = 1/60 s).
- Blur length in px = `speed (px per frame) × shutter angle ÷ 360` (80 px/frame at 180° = a 40 px smear).
- The smear follows each point's real path: straight moves blur along the direction; scale and zoom blur radially from
  the origin (far points more); rotation blurs along arcs (far from the pivot more).
- Eased moves change blur every frame: an outExpo entrance is heavily blurred for its first 2-4 frames and then
  sharpens; an inCirc fall is sharp at first and smears most on the impact frame.
- **Anything at rest is perfectly sharp**, so text is crisp the moment it lands. Elements moving at different speeds
  (parallax, staggered items) each have their own blur.

Fake blur (a constant amount, blur not along the motion, blur on still things, a Gaussian blur standing in for movement)
always looks fake.

### 10.2 Shutter angle

90° crisp and staccato (rare, hyper action); **180° the natural standard, default**; 225-270° smoother, for fast videos
full of expo moves and UI showcases; 360° dreamy, for whips and speed ramps. One shutter for the video; raise it only
for particular transitions.

### 10.3 Method A (exact): average sub-frame renders

Render the scene at several moments inside each frame's exposure and average them; it gets everything above right
automatically. In Remotion wrap the camera root:
```tsx
import { CameraMotionBlur } from "@remotion/motion-blur";
<CameraMotionBlur shutterAngle={180} samples={12}><Scene /></CameraMotionBlur>
```
Samples: the gap between samples must stay ≤ 2-3 px or "ghost copies" show: `samples ≈ clamp(ceil(maxBlurPx ÷ 2.5),
8, 32)` (120 px/frame at 180° = 60 px blur = 24 samples). It renders the scene that many times per frame, so wrap only
the fast parts if render time matters. Everything inside must depend on the frame only (no random, no state, no CSS
transitions). For canvas or WebGL: average `samples` renders at times `f - exposure × (s + 0.5) ÷ samples`, ideally in
linear light. Every animation function must accept fractional frames (the additive tweens do).

### 10.4 Method B (cheap): blur from each element's speed

When sub-frame rendering is too slow, compute each element's speed every frame (`velocity` in motion.ts: the value at
f + 0.5 minus at f - 0.5), blur length = speed x shutter ÷ 360, direction = the angle of the velocity; below 1.5 px keep
it sharp. Apply a directional blur along that angle (SVG: rotate a wrapper, x-only `feGaussianBlur` with
stdDeviation ≈ length ÷ 2.5, rotate back; GSAP scenes can drive a CSS `filter` the same way). Zoom: radial blur from the
origin; rotation: angular blur round the pivot. Good for UI and text moves; use method A for whips and hard zooms or spins.

The blur in entrance recipes (blur 12 -> 0) is a *focus/style* effect, not motion blur. Both can be used together.

### 10.5 Blur checklist

Blur comes from speed every frame; it follows the direction (and the radial or rotational path); still elements are
sharp; the camera root is blurred; no ghost copies in the fastest frame; one shutter angle. After rendering, look at the
first 3 frames of the biggest outExpo entrance, every inCirc impact frame and every whip.

---

## 11. Optional toolkit: realism and seamless transitions

Everything above is required. This is a menu: pick what fits the style and the energy map, use it consistently, and
never add effects that fight the message. Stacking every effect is an anti-pattern.

### 11.1 Realism

| effect | how | when |
|---|---|---|
| squash and stretch | scale x/y with speed and impact, area kept (3.2) | bounces, impacts, pops, playful; ≤ 5 % for premium |
| anticipation | a 5-10 % wind-up the other way, ½ beat before the launch (inBack or inOutQuad) | launches, big exits, playful reveals |
| follow-through and drag | children 2-4f behind; a lean into the move that settles with a spring | cards with content, objects with parts |
| arcs | different curves per axis, or a sideways bump | any move over ~20 % of the frame |
| lift shadows | shadow offset, blur and spread grow and opacity drops as it rises; shrinks and sharpens on contact | cards, drops, lifts, products |
| depth of field | blur with distance from the focus plane; focus pulls in transitions | cinematic or slow, layered scenes |
| parallax | layers move by camera x depth factor | whenever the camera moves |
| 3D tilt | rotateX/Y ≤ 15-25°, perspective 1000-2000 px, inOutCubic or ζ 0.8 spring | device mockups, cards, UI |
| light sheen | a diagonal gradient sweeping across at 10-30 % opacity, synced to rotation or entrance | cards, devices, logos |
| impact shake | decaying noise (9.9), first contact of heavy impacts only | slams, drops, bass hits |
| dust on contact | particles from the contact frame, outExpo outward, gravity down, fade inQuad | slams, heavy landings |
| speed colour split | RGB offset proportional to speed (0 at rest, 2-6 px at peak) along the motion | fast mode, tech, hype, whips |
| smear frames | 1-2 frames stretched 1.5-3x along the motion at peak speed | playful or cartoon only |
| trails | copies at t-1 ... t-4 frames, fading | stylised, logo stings |
| glow pulse | brightness up outExpo 3f, down inOutQuad 12-15f | beat hits, reveals |
| film grain 2-4 % | animated noise, new seed every frame | cinematic looks; any large gradient (kills banding) |
| background drift | slow hue or position shift of gradients, 8-20 s period | every flat background (`audio_to_video.py` does this) |
| **sound sync** | whoosh peak = the peak-speed frame; impact sound = the contact frame; pop = the start of an outBack; risers end on the hit | always when there are sound effects (`graphics-and-sound-cues.md`) |

### 11.2 Seamless transitions

**Laws:** cut at peak speed (blur hides the seam); keep the direction across the cut; outgoing side ease-in, incoming
side ease-out, overlapping at 60-80 %; the accent on a bar or phrase downbeat; the camera keeps moving through it, no
still frame even at the cut; length fast ½ beat, medium 1, slow 2.

| transition | how | curves | best for |
|---|---|---|---|
| whip pan | the camera whips out of A and into B the same way; cut at peak speed | inQuint out -> outExpo in; 360° shutter | fast, energetic scene changes |
| zoom-through | push into an element of A until it fills the frame; inside it is B | inQuint into the element, outExpo as B settles | "go deeper", product -> feature |
| shared-element morph | an element of A becomes an element of B (position, size, radius, colour) | inOutQuint or ζ 0.85; A's other items leave staggered, B's enter at +50 % | UI flows, card -> detail, premium |
| match cut | a shape in A matches one in B at the same place and size; cut on the match | both moving the same way at the cut | elegant storytelling, logos |
| push | A and B side by side; B pushes A out | one inOutQuint for both, blurred | carousels, steps, chapters |
| mask wipe | a shape or text mask grows to reveal B | outExpo; soft edge 2-8 px; the edge leads with a slight ζ 0.8 overshoot | clean, graphic, branded |
| object wipe | a moving bar, shape or product crosses and covers the cut | inOutCubic / Quint; cut when it covers 100 % | organic, product-led |
| card shrink | A shrinks into a card (radius and shadow grow) and slides away while B enters | scale outQuart, slide inCubic; B outExpo | app and UI showcases |
| spin | the camera rolls 90-180° through the cut | inOutQuint + 360° blur | energetic, playful |
| light flash | a 2-6 frame brightness peak covers the cut | in outExpo 2f, out inOutQuad 6-10f, on the downbeat | drops, reveals |
| moving dissolve | a crossfade while both shots move the same way | opacity inOutCubic over 1-2 beats | slow, cinematic only |
| glitch | 2-6 frames of slices, RGB split, block offsets | deliberately stepped, seeded | tech, hype; sparingly (sound: `glitch`) |
| dip | fade through a colour with motion continuing under it | inOutQuad; the camera keeps drifting | chapter breaks in slow mode |

Never: hard cuts between two *still* frames; crossfades between still images; accidental direction reversals;
transitions off the grid. In our plans the engine's `transition` (frames of dissolve between full-screen scenes) is
the moving dissolve; the others are built inside a scene or a Remotion composition.

### 11.3 Frame rate and smoothness

60 fps for pure motion graphics and typography; 24/30 fps for a filmic feel or to match footage, always with motion
blur. Never animate "on twos" unless that stylised look is the point. Evaluate easing on continuous time; never round
values to whole pixels while moving (slow drifts stair-step); round only at rest if pixel sharpness is needed.

---

## 12. How this fits the skill's workflow

1. **Understand first**: the message and the emotion, then the story, then the rhythm. Read the transcript, the
   style profile and the user's preferences (they may set the tier, overshoot or no-music rules).
2. **Pacing profile** (7.1) as a `"note"` in the plan: mode, tier, durations, house style, energy map.
3. **Beat sheet**: the plan's beats on the grid, one visual idea per spoken idea; hook, builds, breaths, climax, ending
   marked. `graphics-and-sound-cues.md` picks the graphic and sound for each line.
4. **Motion score** for any new or custom graphic (a new HyperFrames scene, a Remotion composition): every motion with
   its start, duration, curve, reason, handover and stagger, before writing code:
   ```
   | # | element | property | start | dur | change | curve | why | handover |
   | 1 | camera | scale | 0 | 600 | 1.00->1.08 | linear | drift, always on | - |
   | 2 | title | y | 0 | 36 | +80->0 | outExpo | confident entrance | next at 50 % (f18) |
   | 3 | title | opacity | 0 | 12 | 0->1 | outQuad | follower of #2 | - |
   | 4 | title | scale | 18 | 30 | 1->1.15 | outQuart | the spoken key word | next at 60 % (f36) |
   | 5 | camera | x | 36 | 54 | 0->-600 | inOutCubic | travel to part 2 | next camera move at 72 % |
   | 6 | title | x | 40 | 18 | 0->-900 | inCubic | exits; ease-in, no early handover | ends f58 |
   | 7 | card A | y | 50 | 36 | +120->0 | outExpo | enters while #6 exits | different element, allowed |
   ```
5. **Build** with one shared source of curves and timings (`motion.ts`, or GSAP eases from the table in section 1);
   no magic numbers scattered through components.
6. **Check** (below), then render, look at the clips (`engine.py render` + contact sheets) and the fastest frames,
   and watch with sound and muted. If something feels mechanical, find which law it breaks and fix that.
7. **Report** to the user with the pacing mode and any deliberate exceptions, alongside the normal export report.

**Checks for code-built graphics** (state is a pure function of the frame, so these are simple loops):
dead frames = none; same-element handovers: never before an ease-in ends, never "A stops, then B" after an ease-out
(and within the 6.2 windows); no two elements starting the same motion on the same frame; no linear main moves
(except drifts, spins, tickers, remaps); opacity within 0-1, blur ≥ 0, counters never past their value; accents on the
grid; durations from the palette; reading times met; camera checks (9.13); blur on with enough samples; a plot of the
hero's and camera's speed per frame shows no unblurred spikes, no flat-zero stretches and no unintended jumps.

---

## 13. Never do this

- Linear on a main move; "A, full stop, B"; starting a new motion on an element in the middle of its ease-in.
- Re-targeting a running animation from its current value (use additive layers).
- Several elements starting the same motion on the same frame; staggers so long the viewer waits.
- `Math.random()` for jitter or shake (seed it).
- Fake motion blur, or too few samples (ghost copies); fast moves with no blur.
- Scale from 0 for everything; overshoot on opacity, blur, counters or data; overshoot on several properties at once.
- Tiny camera moves (2-5 %) that read as jitter; a camera that parks between moves or starts from rest on frame 0;
  camera moves without a reason; following every small element; zooming round the wrong point; linear zoom values;
  changing parallax factors mid-move; showing the edge of the background; per-frame random shake, constant jitter, or
  shaking single layers; long constant medium-speed pans at 24/30 fps; a wobbling camera; big roll + big zoom together;
  the same camera speed for the whole video.
- A frozen frame "so they can read"; text leaving before it can be read; ending on a frozen frame.
- Too many curve families in one shot (keep a house style); slow ease-in exits; bezier stand-ins where the exact curve exists.
- No pacing profile; random durations and gaps; accents after the word or the beat; two hero motions at once;
  a flat energy level all video; a slow fade from black or a static opening in a short.
- Bounce in mid-air, evenly timed bounces, smooth turns at the contact; elastic or cartoon bounce in serious, luxury or
  corporate videos; springy exits.
- Straight-line paths for long moves.
- Transitions that cut at low speed, reverse direction, or sit off the grid; stacking every effect from the toolkit.

---

## 14. Cheat sheet

```
ENTRANCE / POP / PUSHED UP ...... outExpo   (fast .35s | med .6s | slow 1.0s)   hand over at 50 %
SOFT ENTRANCE / HEAVY ........... outQuart  (.3 | .5 | .8)                        at 60 %
GENTLE / SECONDARY .............. outQuad   (.25 | .4 | .7)                       at 70 %
EXIT ............................ inCubic   (.25 | .4 | .6)                       no early handover
DRAMATIC EXIT ................... inQuint   (.3 | .5 | .8)                        no early handover
SLAM / FALL INTO IMPACT ......... inCirc    (.25 | .4 | .6)                       land, then react on the impact frame
A -> B MOVE (default) ........... inOutCubic(.4 | .7 | 1.2)                       at 72 %
SOFT REPOSITION ................. inOutQuad (.35 | .6 | 1.0)                      at 75 %
BIG TRANSITION .................. inOutQuint(.5 | .9 | 1.5)                       at 68 %
SPEED RAMP / FLY-BY ............. outIn (rare)
POP / ICON / BADGE .............. outBack s1.2-1.7 or spring ζ.55-.7               after the overshoot peak
PHYSICAL UI / MORPH ............. spring ζ.7-.85 (settle .4 | .7 | 1.1)
PLAYFUL WOBBLE .................. spring ζ.2-.4 on scale / rotation only
DROP ONTO A SURFACE ............. bounce e: heavy .25 | normal .5 | rubber .7; squash on contact
ANTICIPATION .................... inBack s1.0-1.7 (wind-up 4-10 %)
GROUPS .......................... offset 8-30 % of item time (letters 1f, words 2-3f, cards 3-5f at 30 fps), spread ≤ 1 item time
CAMERA .......................... drift always + moves ≥ 15 % (zoom ≥ 12 %), overlap at 65-75 %, zoom in log space
CAMERA SHAKE .................... smooth seeded noise × trauma²; handheld .3-1.5 Hz; impact 8-15 Hz, gone in 4-10f
PACING .......................... profile first; the grid decides time; 3-4 durations; 3 + 1 variation
ACCENT ON THE BEAT .............. ease-out: start | ease-in: end | passing in-out: middle
VOICE SYNC ...................... visual on the word or 1-2f early, never late
MOTION BLUR ..................... from speed, 180°, sharp at rest

EASE-OUT HANDS OVER EARLY. EASE-IN LANDS, THEN REACTS. NOTHING STARTS TOGETHER.
NOTHING FREEZES. EVERYTHING FAST SMEARS. THE CAMERA NEVER PARKS. ADDITIVE LAYERS ALWAYS.
```

The bar is not "an AI animation that looks fine". It is motion a top motion designer would study frame by frame to
see how it was made: so fluid that viewers never notice the technique, only the feeling. When something is not covered
here, follow the spirit of the laws: physics, continuity, rhythm, intention.
