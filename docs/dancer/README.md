# The b-boy

![His look and every move](dancer.jpg)

The low-poly breakdancer from the Wrapped video, ready for any motion-graphics
video: Panama hat, sunglasses, a short-sleeve shirt with tan vertical stripes,
baggy brown corduroys, big white sneakers and a thin dark outline. He lives in
[`motionkit/dancer.py`](../../motionkit/dancer.py). Each video keeps its own
routine, the moves timed to its song (the Wrapped one is
[`videos/wrapped-2026/routine.py`](../../videos/wrapped-2026/routine.py)).

To use him in a new video, say where he should dance and what he should do, for
example "toprock in the bottom-left corner, a backspin on the chorus, then leap
to the top right and freeze on the last hit".

## Moves

| Name | What he does | Notes |
| --- | --- | --- |
| `bounce` | Standing in one place, knees dipping on every beat, arms swinging loosely from side to side | the Wrapped video's groove between tricks |
| `toprock` | Indian step: kicks and crosses over on every beat, arms swinging, head nodding | `flair=1` throws one arm out wide |
| `footwork` | Down on one hand, kicking his legs out to alternate sides on each beat | |
| `stance` | Arms folded, leaning back, nodding on the half beat | for a break in the music |
| `backspin` | Spinning on his upper back, knees hugged, then opening out as he slows | `turns=2` by default; about 1.25 s |
| `windmill` | Rolling over his shoulders with his legs in a wide V | `turns=3`; give it a beat a turn |
| `headspin` | Upside down on his head, legs in a V, speeding up | pair it with the hat trick and `cart` |
| `freeze` | A low freeze on one hand, legs folded, with a small settling wobble | snap into it on a hit |
| `tada` | Arms flung out wide | |
| `jump` / `leave` | A leap from one spot to another, landing on a beat: a flip when it crosses the screen, a twisting leap when it goes up or down | `leave` crouches first |
| hat trick | His hat flies off, tumbles high, and lands back on his head | |
| `rest()`, `crouch()`, `tuck()`, `cart(1)` | Single poses to hold | |

Moves blend smoothly into one another. `bounce`, `toprock` and `footwork` keep
to the beat (the song's tempo is given once for the whole routine), counted
from the start of the video.

## His look

Every colour can be changed without touching the others (`look={...}`, the
"recoloured" still above): `skin`, `hair`, `mouth`, `shades`, `glint`,
`straw`, `straw_under`, `band` (the hat), `stripes` (the shirt, four colours),
`placket` (collar and button strip), `pants`, `rib` (the corduroy ribs),
`sneaker`, `sole`, `sole_under` and `outline`. `scale=` changes his size: at the
usual 0.85 he is about 1.75 units tall in a 9 × 16 frame, about a ninth of the
screen's height.

## Space he needs

A spot is where his feet go. Leave about 1.8 units clear above it and 1.3 on
each side, for the spins. For Instagram Reels, keep spots out of the areas the
app covers (the bottom strip with the caption and the right-hand buttons); the
Wrapped video's `SPOTS` in `scene.py` are a worked example.

## Redrawing this sheet

```bash
blender -b --factory-startup --python-exit-code 1 -P tools/dancer_sheet.py
```

(needs Pillow, `pip install pillow`). Changing the sheet tool or this page starts no render.
