# Astral Age Sprint: One Minute of Star Magic

A 60 second vertical pilot for an 80s New Age space magic fantasy series, told in eight captioned chapters. The star cartographer, a hooded traveller with amber eyes and a constellation embroidered on her robe, reaches for a ringed chrome planet, walks a synthwave grid to a chrome pyramid, casts her first spell for a small star familiar, passes a golden gate, meets a star leviathan on an astral sea, raises a glyph ring, ascends through an orbit of small planets, and lowers her hood at sunrise.

[![make.fun · u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![rank](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/khaliefk/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c-r2/rank.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![reward](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/khaliefk/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c-r2/reward.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)

Bounty: [Astral Age Sprint: One Minute of Star Magic on make.fun](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)

## The video

`video.mp4` runs 60 seconds at 1080 by 1920, H.264 with an AAC soundtrack. Eight shots crossfade into each other, each with its own camera move (push in, pull out, drift), anchored toward the bottom of the frame so the chapter caption stays in view. Each shot carries a different colour world (violet nebula, magenta sunset, teal spell-light, indigo gate, astral sea, emerald glyph ring, amber ascension, sunrise) and a readable chapter title: The Cartographer, The Star Map, First Spell, The Golden Gate, The Astral Sea, The Glyph Ring, Ascension, The Reveal. The soundtrack holds four synth pad chords (Am9, Fmaj9, Cmaj9, G6) with sparse pentatonic bells and a soft shimmer arpeggio.

Everything in the video comes from this repository. The cartographer, the star familiar, the leviathan, the chrome pyramid, the glyph rings and the music were drawn and synthesised by the programs below. Nothing was sampled, traced or borrowed.

## How it was made

- `make_scenes.py` paints the eight shots with Pillow at twice final size, then downscales them to `scenes/scene-0.png` through `scenes/scene-7.png` at 1080 by 1920. Randomness is seeded, so two runs write byte-identical files.
- `make_video.py` runs `make_scenes.py`, synthesises `audio.wav` with the Python standard library, assembles `video.mp4` with ffmpeg (written to a temporary file first, then moved into place), and takes `keyframes.jpg` from the finished video with the stills commands the competition kit publishes.
- `main.py` copies `keyframes.jpg` to `/output/entry.png` and prints that path. It uses the standard library only.

## Run it

```
python3 make_video.py
python3 main.py
```

The first command needs Pillow, ffmpeg and ffprobe. The second command writes the sheet to `/output/entry.png`, or to `$MAKEFUN_OUTPUT_DIR/entry.png` when that variable is set.
