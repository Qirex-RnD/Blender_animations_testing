# Archive: Dance Interrupted (salsa version)

A 10-second PS1-style video. A tall dark-haired man and a black-haired woman
in a yellow dress dance salsa on an outdoor stage at sunset, to a funk
groove. At about eight seconds a blonde woman runs in, jumps onto the stage
and slaps him.

- Watch it: [release dance-interrupted-run4](https://github.com/Qirex-RnD/Blender_animations_testing/releases/tag/dance-interrupted-run4)
  (1080×1920, 10 s, with music)
- Archived from commit `08aec14`. The tag `dance-interrupted-run4` also marks
  that commit, so the whole repo can be seen exactly as it was then.

This folder is a self-contained copy: it holds its own copies of the shared
code, so later changes elsewhere in the repo cannot break it. Pushes that
change only `archive/` don't trigger the GitHub Action.

## What's here

| Path | What it is |
| --- | --- |
| `videos/dance-interrupted/scene.py` | The dancers, the salsa routine (basic, cross-body lead, right turn), the jump and slap, and the camera. |
| `videos/dance-interrupted/music.py` | The Bass Player groove plus whoosh, thud and slap sounds. |
| `videos/bass-player/` | The stage, sunset, string lights and funk groove that this video reuses. (The bassist is removed.) |
| `ps1kit/` | The PS1 look (`kit.py`), the low-poly people (`figure.py`) and the synthesiser (`synth.py`). |
| `tools/render_video.py` | Renders a video folder to an MP4. |

## Rendering it again

From the repo root, with Blender 4.5 and ffmpeg installed:

```sh
blender -b --factory-startup --python-exit-code 1 \
    -P archive/dance-interrupted/tools/render_video.py -- archive/dance-interrupted/videos/dance-interrupted
```

Or with the `bpy` Python module (`pip install bpy==4.5.*`, Python 3.11):

```sh
python archive/dance-interrupted/tools/render_video.py archive/dance-interrupted/videos/dance-interrupted
```

The video is written to `archive/dance-interrupted/out/dance-interrupted/`,
which git ignores. A render takes under a minute and matches the released
video frame for frame.

## The routine

Salsa "on 1": one 8-count per bar of the 96 BPM groove (steps on eighth
notes), stepping on counts 1-2-3 and 5-6-7 and pausing on 4 and 8.

| Time | Move |
| --- | --- |
| 0–2.5 s | Basic step in closed hold, with Cuban hip motion |
| 2.5–5 s | Cross-body lead: he steps out of the slot, she passes in front of him and turns; they swap ends |
| 5–7.5 s | Basic, then a right turn: she spins under his raised arm (head spotting, skirt flare) |
| 7.5 s– | Basic, interrupted when the blonde lands on count 4 (8.42 s) and slaps him (8.68 s) |
