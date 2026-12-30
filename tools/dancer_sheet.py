"""Draw the reference sheet of the low-poly b-boy (motionkit.dancer): his look,
a recoloured version, and one still of every move, each labelled with the name
to use in a routine.

Run with Blender:
    blender -b --factory-startup --python-exit-code 1 -P tools/dancer_sheet.py

or with the ``bpy`` Python module:
    python tools/dancer_sheet.py

Writes docs/dancer/dancer.jpg (or --out FILE). Drawing the labels needs Pillow
(pip install pillow); Blender's own Python lacks it, so that step runs in
python3 from PATH when needed.

The workflow ignores this file and docs/, so changing them starts no render.
"""

import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = os.path.join(ROOT, "motionkit", "fonts")

SCALE = 2.6                 # screen units per dancer unit in the stills
FLOOR_Y = -4.6              # where his feet are on screen
BG = "#9a97a6"
COLS = 4

# (label, what it is, the pose as Python in motionkit.dancer's namespace; hat shown or not)
POSES = [
    ("rest()", "the look", "rest()", True),
    ("turned", "any angle", "turned(0.8)", True),
    ("from behind", "", "turned(math.pi)", True),
    ("look={...}", "recoloured", "rest()", True),
    ("toprock", "Indian step, on the beat", "toprock(0.5 * B, 0, 9, B)", True),
    ("toprock, flair=1", "one arm thrown wide", "toprock(2.45 * B, 0, 9, B, flair=1.0)", True),
    ("footwork", "on one hand, kicking out", "footwork(0.7 * B, 0, 9, B)", True),
    ("stance", "arms folded, nodding", "stance(0.4, 0, 2, B)", True),
    ("backspin", "two turns, spinning down", "backspin(0.45, 0, 1.25, B)", True),
    ("windmill", "rolling over the shoulders", "windmill(0.62, 0, 1.875, B)", True),
    ("headspin", "with the hat trick", "headspin(0.9, 0, 2.0, B)", False),
    ("cart(1)", "into and out of a headspin", "cart(1)", True),
    ("freeze", "for the last hit", "freeze(1.0, 0, 2, B)", True),
    ("tada", "arms flung out", "tada(0.5, 0, 1, B)", True),
    ("crouch()", "before a jump", "crouch()", True),
    ("jump", "leaping between spots", "aerial()", True),
]
RECOLOUR = {"pants": "#33415e", "rib": "#28334b", "stripes": ("#dbe8d2", "#8fb39a", "#b9d1b4", "#6e9480"),
            "straw": "#2b2b30", "straw_under": "#1d1d22", "band": "#c2453b"}


def collect(work):
    """Render one still per pose into work/; return the drawing step's data."""
    sys.path.insert(0, ROOT)
    from motionkit import Kit
    from motionkit import dancer as D

    B = 0.625
    names = dict(vars(D), B=B, math=math)

    def turned(a):
        p = D.rest()
        return p.orient(D.ry(a))

    def aerial():
        p = D.blend(D.crouch(), D.tuck(), 0.8)
        p.flip = -0.9
        p.lift = 0.5
        return p

    names.update(turned=turned, aerial=aerial)
    kit = Kit(dict(fps=30, seconds=len(POSES) / 30 + 0.1, title="dancer sheet"))
    kit.rect(9.5, 16.5, BG, layer=0)
    plain = D.Dancer(kit, None, scale=SCALE)
    tinted = D.Dancer(kit, None, scale=SCALE, look=RECOLOUR)
    kit.prepare()

    def on_frame(kit_, f, t):
        label, _, expr, hat = POSES[f - 1]
        use, other = (tinted, plain) if label.startswith("look=") else (plain, tinted)
        other.root.visible = other.shadow.visible = False
        air = 0.5 if label == "jump" else None             # mid-air: no shadow
        use.show(eval(expr, names), (0.0, FLOOR_Y), air, hat=None if hat else False)

    kit.render(work, on_frame=on_frame, frames=range(1, len(POSES) + 1))
    res = kit.resolution
    px = res[0] / 9.0                         # pixels per screen unit
    top = res[1] / 2 - (FLOOR_Y + 6.75) * px  # the crop: from above the hat to below the shadow
    bottom = res[1] / 2 - (FLOOR_Y - 0.55) * px
    return {"stills": [os.path.join(work, f"{f:04d}.png") for f in range(1, len(POSES) + 1)],
            "labels": [(p[0], p[1]) for p in POSES], "crop": [0, int(top), res[0], int(bottom)]}


def draw(data, out):
    from PIL import Image, ImageDraw, ImageFont

    head = ImageFont.truetype(os.path.join(FONTS, "Poppins-Bold.ttf"), 46)
    sub = ImageFont.truetype(os.path.join(FONTS, "Poppins-Medium.ttf"), 26)
    name_f = ImageFont.truetype(os.path.join(FONTS, "Poppins-Bold.ttf"), 30)
    tile_w = 520
    x0, y0, x1, y1 = data["crop"]
    tile_h = round(tile_w * (y1 - y0) / (x1 - x0))
    gap, label_h, margin, title_h = 16, 84, 40, 150
    rows = math.ceil(len(data["stills"]) / COLS)
    w = 2 * margin + COLS * tile_w + (COLS - 1) * gap
    h = title_h + margin + rows * (tile_h + label_h) + (rows - 1) * gap
    sheet = Image.new("RGB", (w, h), (23, 23, 28))
    d = ImageDraw.Draw(sheet)
    d.text((margin, 62), "The b-boy  \u00b7  motionkit.dancer", font=head, fill=(255, 255, 255), anchor="lm")
    d.text((margin, 116), "His look and every move, by the name a routine uses (see docs/dancer/README.md)",
           font=sub, fill=(170, 170, 180), anchor="lm")
    for k, (path, (name, what)) in enumerate(zip(data["stills"], data["labels"])):
        r, c = divmod(k, COLS)
        x = margin + c * (tile_w + gap)
        y = title_h + r * (tile_h + label_h + gap)
        im = Image.open(path).convert("RGB").crop((x0, y0, x1, y1)).resize((tile_w, tile_h), Image.LANCZOS)
        sheet.paste(im, (x, y))
        d.text((x + 4, y + tile_h + 30), name, font=name_f, fill=(200, 245, 60), anchor="lm")
        d.text((x + 4, y + tile_h + 64), what, font=sub, fill=(170, 170, 180), anchor="lm")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    sheet.save(out, quality=90)
    print(f"wrote {out}", flush=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser(prog="dancer_sheet.py")
    p.add_argument("--out", default=os.path.join(ROOT, "docs", "dancer", "dancer.jpg"))
    p.add_argument("--draw", metavar="JSON", help=argparse.SUPPRESS)      # internal: drawing step only
    args = p.parse_args(argv)
    out = os.path.abspath(args.out)
    if args.draw:
        with open(args.draw) as fh:
            draw(json.load(fh), out)
        return
    work = tempfile.mkdtemp(prefix="dancer_sheet_")
    try:
        data = collect(work)
        try:
            import PIL  # noqa: F401
            draw(data, out)
        except ImportError:
            js = os.path.join(work, "sheet.json")
            with open(js, "w") as fh:
                json.dump(data, fh)
            py = shutil.which("python3") or "python3"
            subprocess.run([py, os.path.abspath(__file__), "--draw", js, "--out", out], check=True)
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
