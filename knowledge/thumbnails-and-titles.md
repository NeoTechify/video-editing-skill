# Thumbnails and titles (optional, when asked)

## Thumbnail candidates

1. Pull sharp, expressive frames of the speaker: `ffmpeg -i cut.mp4 -vf "select='gt(scene,0.2)',scale=1280:-1" -vsync vfr thumbs/t%03d.jpg`
   then pick frames with open eyes, a clear emotion, the face large. Show the user 3-4 options.
2. Layout (1280x720): face on one side at 40-60 % of the height, 2-4 words of huge text (bold sans, 120-200 px)
   on the other, one accent colour, one object/logo if it tells the topic. Text must read at 160 px wide.
3. Make it with the HyperFrames template (`title` or `stat` beat with a 0.1 s duration rendered as a PNG frame)
   or a small Remotion composition; export PNG/JPG under 2 MB.

## Titles

- Give 3-5 options: 40-60 characters, the benefit or curiosity first, the keyword in the first half.
- Patterns: "How I ___ in ___", "___ vs ___: which is better?", "Stop doing ___", "The ___ nobody tells you".
- Match the thumbnail: the title and thumbnail text should not repeat each other; together they tell the promise.
- Chapters for the description from the plan's `title` beats: "0:00 Intro, 0:42 Setup, ...".
