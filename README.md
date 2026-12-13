# Blender animations testing

Short PS1-style videos made entirely from Python scripts. Blender builds and
renders each scene, a small synthesiser writes the music, and ffmpeg combines
them into an MP4. A GitHub Action does all of this on a temporary Linux
machine every time scripts are pushed.

## Watching the videos

1. Open the repo in the GitHub app or on github.com.
2. Go to **Actions** → **Render videos** to watch a render run. A 10-second clip
   takes about 1–2 minutes from push to finished video. Blender's own render
   takes about 20 seconds of that.
3. When the run finishes, open **Releases** (on the repo's main page). Each
   render is its own release, newest first. Tap the `.mp4` file to play or
   download it.

Each run's summary page also has a direct link to the video. The MP4 is also
attached to the run under **Artifacts** as a zip, kept for 14 days.

## Making a new video

Describe it to Claude in a Claude Code session on this repo, for example: "a
low-poly fox runs through a foggy forest, 10 seconds, moody synth track". Claude
writes `videos/<name>/scene.py` and `videos/<name>/music.py` and pushes them,
and the push starts a render. To change something, ask for the change; each fix
that is pushed starts a new render.

To re-render by hand: **Actions** → **Render videos** → **Run workflow**. Type a
video folder name (or `all`), or leave it empty to render the newest video.

## What's in the repo

| Path | What it is |
| --- | --- |
| `.github/workflows/render.yml` | The GitHub Action: installs Blender 4.5 LTS and ffmpeg, renders, publishes. |
| `videos/<name>/scene.py` | One video's scene: settings, `build(kit)`, and `on_frame(kit, frame, t)` for animation. |
| `videos/<name>/music.py` | That video's soundtrack: `compose(synth, seconds)`. |
| `ps1kit/kit.py` | The PS1 look: vertex lighting and fog, wobbly vertex snapping, warped textures, low resolution, 15-bit colour with dithering. |
| `ps1kit/figure.py` | Low-poly people: rigid body parts posed with simple IK, and footwork that keeps feet planted. |
| `ps1kit/synth.py` | A small numpy synthesiser: oscillators, envelopes, filters, echo, reverb. |
| `tools/render_video.py` | Renders one video folder to `out/<name>/<name>.mp4`. |
| `tools/pick_videos.py` | Decides which videos a push should render. |
| `archive/<name>/` | Finished videos kept as self-contained snapshots (their own copy of the code), so new work can't break them. Not rendered by pushes. See each folder's README. |

### Which videos a push renders

- A push that changes files in `videos/<name>/` renders those videos.
- A push that changes only shared code (`ps1kit/`, `tools/`, the workflow)
  re-renders the most recently changed video.
- A push that changes nothing above (for example, only this README) renders
  nothing.

## Rendering on a computer

With Blender 4.5 and ffmpeg installed:

```sh
blender -b --factory-startup --python-exit-code 1 -P tools/render_video.py -- videos/night-forest
```

Or with Blender as a Python module (`pip install bpy==4.5.*`, Python 3.11):

```sh
python tools/render_video.py videos/night-forest
python tools/render_video.py videos/night-forest --step 12 --no-video   # quick look at a few frames
```

The result is written to `out/night-forest/`: `night-forest.mp4`, the frames,
and `music.wav`.

## How the PS1 look works

Scenes render at a PS1-like 216×384 and are scaled ×5 with hard pixels to
1080×1920, a vertical video for phones. Cycles draws every surface as an unlit
emission shader. Before each frame, `ps1kit` computes the lighting per vertex
(Gouraud shading, as the PlayStation did), the depth fog per vertex, and the
texture warp, and snaps every vertex to the pixel grid. Because of this, one
sample per pixel is enough and frames render in about a tenth of a second on a
CPU. After rendering, colours are cut to 15 bits using the PS1's own 4×4 dither
table.

Settings in a scene's `SETTINGS` can turn effects off or change them:
`jitter`, `affine`, `dither`, `color_bits`, `jitter_px`, `resolution`,
`upscale`, `fps`, `seconds`.

## Cost

This repo is public, so Actions minutes on GitHub's standard runners are free.
If the repo is made private, the Free plan includes 2,000 minutes a month.
Releases don't count toward artifact storage.
