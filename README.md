# Blender animations testing

Short vertical videos made entirely from Python scripts. Blender builds and
renders each scene, a small synthesiser writes the music, and ffmpeg combines
them into an MP4. There are two kinds: PS1-style 3D scenes (`ps1kit`) and
flat motion graphics with bold type and shapes (`motionkit`), such as the
Wrapped-style year-in-music recap in `videos/wrapped-2026`. A GitHub Action does all of this on a temporary Linux
machine every time scripts are pushed.

## Watching the videos

1. Open the repo in the GitHub app or on github.com.
2. Go to **Actions** → **Render videos** to watch a render run. A 10-second
   PS1 clip takes about 1–2 minutes from push to finished video. Motion
   graphics render at full 1080×1920 and take about a second per frame, so the
   50-second Wrapped video takes about 28 minutes.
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
| `videos/wrapped-2026/routine.py` | The breakdancer's moves in the Wrapped video, timed to its song. |
| `videos/<name>/release-notes.md` | Optional: shown at the top of that video's Release notes (links and the like). |
| `ps1kit/kit.py` | The PS1 look: vertex lighting and fog, wobbly vertex snapping, warped textures, low resolution, 15-bit colour with dithering. |
| `ps1kit/figure.py` | Low-poly people: rigid body parts posed with simple IK, and footwork that keeps feet planted. |
| `ps1kit/synth.py` | A small numpy synthesiser: oscillators, envelopes, filters, echo, reverb. Both kinds of video use it. |
| `motionkit/kit.py` | Flat motion graphics: shapes, text, pictures and lines as nodes you move, scale, turn and fade each frame. |
| `motionkit/anim.py` | Easing and timing helpers (pops, slides, count-ups, beat pulses). |
| `motionkit/art.py` | Colours and small numpy drawings for album covers, artwork and gradients. |
| `motionkit/dancer.py` | The low-poly b-boy, ready for any video: his look, moves, routines and the hat trick (see `docs/dancer/`). |
| `motionkit/fonts/` | Archivo Black and Poppins (SIL Open Font License, licences included). |
| `tools/render_video.py` | Renders one video folder to `out/<name>/<name>.mp4`. |
| `tools/pick_videos.py` | Decides which videos a push should render. |
| `tools/text_ids.py` | Draws the text-ID sheets in `docs/text-ids/`. Changing it starts no render. |
| `tools/dancer_sheet.py` | Draws the b-boy's reference sheet in `docs/dancer/`. Changing it starts no render. |
| `docs/text-ids/` | One sheet per motion-graphics video showing every piece of text with its ID (see below). |
| `docs/dancer/` | The b-boy's look and every move on one sheet, and how to use him in a new video. |
| `archive/<name>/` | Finished videos kept as self-contained snapshots (their own copy of the code), so new work can't break them. Not rendered by pushes. See each folder's README. |

### Which videos a push renders

- A push that changes files in `videos/<name>/` renders those videos.
- A push that changes only shared code (`ps1kit/`, `motionkit/`, `tools/`, the workflow)
  re-renders the most recently changed video.
- A push that changes nothing above (for example, only this README or
  `docs/`) renders nothing. `tools/text_ids.py` and `tools/dancer_sheet.py` don't count either.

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

Motion-graphics videos use Blender's Workbench engine, which needs OpenGL. On
a Linux machine without a GPU, install Mesa's software drivers first (Ubuntu:
`sudo apt-get install libegl1 libegl-mesa0 libgl1-mesa-dri libgbm1`).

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

## How the motion graphics work

`motionkit` renders with Blender's Workbench engine: flat colours with
anti-aliased edges (8 samples), about a second per 1080×1920 frame on four CPU
cores. The screen is a 9 × 16 unit plane (120 pixels per unit) seen by a
perspective camera, so flat layouts line up exactly while things such as the
trading card can still spin in 3D. Each frame, the video's `on_frame` sets
every node's position, scale, rotation, opacity and colour from the time, so
any frame can be rendered on its own. Text uses real fonts and is measured to
fit; pictures are drawn with numpy or loaded from PNG files (`Kit.picture`, used
for emoji). Small 3D objects (`Kit.solid`, such as the vendor's low-poly head)
light their own faces, since Workbench's flat light shades nothing, and can
carry a thin dark outline (`outline=`): a slightly inflated copy that shows only
the faces turned away from the camera. The breakdancer (`motionkit/dancer.py`,
first seen in the Wrapped video) is fifteen such parts posed every frame by
forward kinematics, and any video can use him: see
[`docs/dancer/`](docs/dancer/README.md). ffmpeg adds
a light film grain (`video_filter` in `SETTINGS`).

`SETTINGS` for these videos: `kit="motionkit"`, `resolution`, `fps`,
`seconds`, `antialias`, `upscale=1`, `video_filter`, `crf`.

### Text IDs

Every piece of text in a motion-graphics video has a short ID, so you can point
at it when asking for a change: the card number, a letter, and a row number in
lists. `5E` is card 5, letter E; `4C3` is the third row of `4C`. The sheet in
[`docs/text-ids/wrapped-2026.md`](docs/text-ids/wrapped-2026.md) shows a still of
each card with every ID on it, plus a table of the IDs and their words.

The IDs live in the scene code (`ident="5E"` on each text) and the sheet is drawn
from them, so they can't drift apart. After changing any text, redraw the sheet
(needs Pillow, `pip install pillow`):

```bash
blender -b --factory-startup --python-exit-code 1 -P tools/text_ids.py -- videos/wrapped-2026
```

## Cost

This repo is public, so Actions minutes on GitHub's standard runners are free.
If the repo is made private, the Free plan includes 2,000 minutes a month.
Releases don't count toward artifact storage.
