# Infographics, diagrams, charts and data visualisation

Show a number or a relationship only when the narration says it. One message per chart.

## Pick the right form

| the words say... | form | tool / type |
|---|---|---|
| one number ("3 hours", "87 %", "$0") | big number counting up/down, optional bar | `stat` |
| a change over time ("grew from 2k to 50k") | line chart drawing left -> right | `chart` kind `line` |
| compare 2-6 amounts | bar chart, highlight the winner | `chart` kind `bar` |
| part of a whole ("70 % of people...") | donut / progress ring | `chart` kind `donut` / `progress` |
| a process / steps | numbered cards or a path with nodes | `cards`, `wave` |
| a journey / roadmap | dotted path with nodes lighting up | `wave` |
| A vs B | two columns, ticks and crosses, winner outlined | `compare` |
| how things connect | boxes + arrows drawn in sequence | `remotion` custom (or HyperFrames block) |
| a hierarchy / list of parts | agenda / checklist | `agenda`, `checklist` |

## Rules

- Max ~6 bars / 8 points / 5 slices. More data -> show the top items and say "and others".
- Label directly (value on the bar, label under it); legends make viewers search.
- Start bar axes at zero. Don't fake differences with cropped axes.
- Highlight the one value the sentence is about (`highlight`), mute the rest (28-40 % opacity).
- Units with the number ("3h", "87 %", "$1.2M"); round to what is said aloud.
- Animate in the reading order: axis/frame (0.2 s) -> data grows (0.6-1.2 s, ease out) -> value labels count
  up with it -> highlight on the spoken word. Hold 1.5-3 s after it lands.
- Counting numbers: 0.8-1.4 s, `power3.out`, tabular numerals so digits don't jump.
- Source line (small, muted) when the number comes from somewhere: "Source: survey of 1,000 users, 2025".

## Diagrams

- Build them in the order they are explained: node, arrow, node... each on its words.
- Arrows draw in (stroke-dashoffset) 0.3-0.5 s; nodes pop 0.25 s.
- Keep shapes simple: rounded rectangles (radius 16-26 px), circles, 3-4 px lines, one accent colour for the path being discussed.

## Good / bad

- Good: "Our views went from 2,000 to 50,000" -> line chart, two labelled points, the end value in accent, 3.5 s.
- Bad: a 12-column bar chart with a legend on screen for 1.5 s.
