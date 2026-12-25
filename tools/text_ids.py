"""Draw the text-ID reference sheet for a motionkit video.

Every piece of text in a scene can carry an ID (the Blender object's
"text_id" property): card number + letter, plus a row number in lists, e.g.
"5E" or "4C3". Use the IDs to point at a piece of text when asking for a change.

Run with Blender:
    blender -b --factory-startup --python-exit-code 1 -P tools/text_ids.py -- videos/wrapped-2026

or with the ``bpy`` Python module:
    python tools/text_ids.py videos/wrapped-2026

It renders one still per card (the scene's TEXT_ID_STILLS list of
(title, card start, card end, moment[, caption])), finds the tagged text on
each, and
writes into docs/text-ids/ (or --out DIR). A card whose texts are never all on
screen at once can be listed twice with the same start; give each a caption.
Output:
    <video>.jpg   all the stills on one sheet, an ID tag on every piece of text
    <video>.pdf   the same at full size, one card per page, then a list of the
                  IDs: easy to zoom on a phone
    <video>.md    the IDs as a table, with the words each one shows

Drawing the tags needs Pillow (pip install pillow). Blender's own Python lacks
it, so the drawing step runs in python3 from PATH when needed.

The workflow ignores this file and docs/, so changing them starts no render.
"""

import argparse
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = os.path.join(ROOT, "motionkit", "fonts")
SCALE = 0.6          # sheet size relative to full-resolution stills
COLS = 4


# ----------------------------------------------------------- Blender: stills
def collect(video_dir, work):
    sys.path.insert(0, ROOT)
    import bpy
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector

    slug = os.path.basename(os.path.normpath(video_dir))
    spec = importlib.util.spec_from_file_location(f"{slug}_scene", os.path.join(video_dir, "scene.py"))
    scene = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scene)
    stills = getattr(scene, "TEXT_ID_STILLS", None)
    if not stills:
        sys.exit(f"{slug}/scene.py has no TEXT_ID_STILLS list")
    settings = dict(scene.SETTINGS)
    Kit = importlib.import_module(settings.get("kit", "ps1kit")).Kit
    kit = Kit(settings)
    scene.build(kit)
    kit.prepare()
    r = kit.scene.render
    w, h = r.resolution_x * r.resolution_percentage // 100, r.resolution_y * r.resolution_percentage // 100

    cards, num = [], 0
    for entry in stills:
        title, start, end, t = entry[:4]
        if not cards or start != cards[-1]["start"]:
            num += 1
        f = round(t * kit.fps) + 1
        kit.scene.frame_set(f)
        scene.on_frame(kit, f, (f - 1) / kit.fps)
        kit.apply()
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        texts = []
        for o in kit.scene.objects:
            if o.type != "FONT" or o.hide_render or "text_id" not in o:
                continue
            xs, ys = [], []
            for c in o.evaluated_get(dg).bound_box:
                p = world_to_camera_view(kit.scene, kit.scene.camera, o.matrix_world @ Vector(c))
                xs.append(p.x * w)
                ys.append((1 - p.y) * h)
            texts.append({"id": o["text_id"], "body": o.data.body, "box": [min(xs), min(ys), max(xs), max(ys)]})
        kit.render(work, None, [f], log=lambda *a: None)
        cards.append({"num": num, "title": title, "start": start, "end": end,
                      "caption": entry[4] if len(entry) > 4 else None, "image": os.path.join(work, f"{f:04d}.png"),
                      "texts": texts})
        print(f"  {title}: {len(texts)} tagged texts at {t:.1f}s", flush=True)
    return {"video": slug, "width": w, "height": h, "notes": list(getattr(scene, "TEXT_ID_NOTES", [])),
            "cards": cards}


# ------------------------------------------------------------ Pillow: sheet
ID_RE = re.compile(r"^(\d+[A-Z]+)(\d*)$")


def split_id(ident):
    m = ID_RE.match(ident)
    return (m.group(1), int(m.group(2) or 0)) if m else (ident, 0)


def sort_key(ident):
    base, row = split_id(ident)
    m = re.match(r"(\d+)(.*)", base)
    return (int(m.group(1)), m.group(2), row) if m else (999, base, row)


def mmss(t):
    return f"{int(t) // 60}:{int(t) % 60:02d}"


def groups_on(card, skip):
    """{base id: {full id: (union box, body)}} for one card, leaving out ids in skip."""
    out = {}
    for it in card["texts"]:
        if it["id"] in skip:
            continue
        base, _ = split_id(it["id"])
        rows = out.setdefault(base, {})
        if it["id"] in rows:
            (x0, y0, x1, y1), body = rows[it["id"]]
            b = it["box"]
            rows[it["id"]] = ([min(x0, b[0]), min(y0, b[1]), max(x1, b[2]), max(y1, b[3])], f"{body} {it['body']}")
        else:
            rows[it["id"]] = (list(it["box"]), it["body"])
    return out


def draw(data, out_dir):
    from PIL import Image, ImageDraw, ImageFont

    tagf = ImageFont.truetype(os.path.join(FONTS, "Poppins-Bold.ttf"), 38)
    headf = ImageFont.truetype(os.path.join(FONTS, "ArchivoBlack-Regular.ttf"), 64)
    subf = ImageFont.truetype(os.path.join(FONTS, "Poppins-SemiBold.ttf"), 44)
    W, H = data["width"], data["height"]
    pad, head_h, gap = 8, 130, 30
    bg = (18, 18, 22)

    # an ID seen on several cards (the brand on top) is tagged on the first only
    seen, first = {}, {}
    for k, card in enumerate(data["cards"]):
        for it in card["texts"]:
            seen.setdefault(it["id"], set()).add(card["num"])
            first.setdefault(it["id"], k)
    shared = {i for i, nums in seen.items() if len(nums) > 1}
    all_nums = {card["num"] for card in data["cards"]}
    titles = {}
    for card in data["cards"]:
        titles.setdefault(card["num"], card)

    def outline(d, b):
        x0, y0, x1, y1 = b[0] - pad, b[1] - pad, b[2] + pad, b[3] + pad
        d.rectangle([x0, y0, x1, y1], outline=(0, 0, 0), width=6)
        d.rectangle([x0 + 2, y0 + 2, x1 - 2, y1 - 2], outline=(255, 255, 255), width=2)

    def tag(d, b, label, avoid):
        """Draw a tag beside box b: the first of right, left, above, below that stays on
        screen and clear of the boxes in avoid (which it then joins)."""
        tw, th = d.textlength(label, font=tagf) + 24, 52
        my = (b[1] + b[3]) / 2 - th / 2
        spots = [(b[2] + pad + 10, my), (b[0] - pad - 10 - tw, my), (b[0] - pad, b[1] - pad - th - 6),
                 (b[0] - pad, b[3] + pad + 6), (b[2] + pad - tw, b[1] - pad - th - 6)]

        def fits(x, y):
            return 6 <= x and x + tw <= W - 6 and 6 <= y and y + th <= H - 6

        def clear(x, y):
            return all(x + tw + 4 < a[0] or a[2] + 4 < x or y + th + 4 < a[1] or a[3] + 4 < y for a in avoid)

        on_screen = [sp for sp in spots if fits(*sp)] or spots
        x, y = next((sp for sp in on_screen if clear(*sp)), on_screen[0])
        avoid.append((x, y, x + tw, y + th))
        d.rounded_rectangle([x, y, x + tw, y + th], 12, fill=(0, 0, 0), outline=(255, 255, 255), width=3)
        d.text((x + 12, y + th / 2 + 1), label, font=tagf, fill=(255, 255, 255), anchor="lm")

    tiles, rows_md, by_num = [], [], {}
    for k, card in enumerate(data["cards"]):
        im = Image.open(card["image"]).convert("RGB")
        d = ImageDraw.Draw(im)
        skip = {i for i in shared if first[i] != k}
        num = card["num"]
        groups = groups_on(card, skip)
        for rows in groups.values():
            for box, _ in rows.values():
                outline(d, box)
        order = sorted(groups.items(), key=lambda g: min((b[1], b[0]) for b, _ in g[1].values()))
        avoid = [(b[0] - pad, b[1] - pad, b[2] + pad, b[3] + pad)
                 for rows in groups.values() for b, _ in rows.values()]
        for base, rows in order:
            ids = sorted(rows, key=sort_key)
            nums = [split_id(i)[1] for i in ids]
            label = base if nums == [0] else f"{base}{min(nums)}–{max(nums)}"
            tag(d, rows[ids[0]][0], label, avoid)
            for i in ids:
                on = sorted(seen[i])
                if len(on) == len(all_nums):
                    where = "every card"
                elif len(on) > 1:
                    where = "cards " + ", ".join(str(c) for c in on)
                else:
                    where = f"{num} {titles[num]['title']}"
                rows_md.append((i, where, rows[i][1]))
                by_num.setdefault(num, {})[i] = rows[i][1]
        tile = Image.new("RGB", (W, H + head_h), bg)
        tile.paste(im, (0, head_h))
        d = ImageDraw.Draw(tile)
        d.text((24, head_h // 2), f"{num}  {card['title']}", font=headf, fill=(255, 255, 255), anchor="lm")
        d.text((W - 24, head_h // 2), card["caption"] or f"{mmss(card['start'])}–{mmss(card['end'])}", font=subf,
               fill=(170, 170, 180), anchor="rm")
        tiles.append(tile)

    # a last tile that explains the tags
    note = Image.new("RGB", (W, H + head_h), bg)
    d = ImageDraw.Draw(note)
    white, grey = (255, 255, 255), (170, 170, 180)
    lines = [("How to read the tags", headf, white), None,
             ("Card number + letter: 5E is card 5,", subf, white), ("letter E.", subf, white), None,
             ("Lists add a row number: 4C3 is", subf, white), ("the third row of 4C.", subf, white)]
    if shared:
        lines += [None, (", ".join(sorted(shared, key=sort_key)) + " appears on several", subf, white),
                  ("cards; it is tagged on the first.", subf, white)]
    if data["notes"]:
        lines += [None, ("Moving text:", subf, white)]
        for n in data["notes"]:
            words, cur = n.split(), ""
            for wd in words:
                if d.textlength(f"{cur} {wd}".strip(), font=subf) > W - 120:
                    lines.append((cur, subf, grey))
                    cur = wd
                else:
                    cur = f"{cur} {wd}".strip()
            lines.append((cur, subf, grey))
    y = head_h + 120
    for ln in lines:
        if ln:
            d.text((60, y), ln[0], font=ln[1], fill=ln[2], anchor="lm")
        y += 100 if ln and ln[1] is headf else 64
    tiles.append(note)

    rows = (len(tiles) + COLS - 1) // COLS
    sheet = Image.new("RGB", (COLS * W + (COLS + 1) * gap, rows * (H + head_h) + (rows + 1) * gap), bg)
    for i, t in enumerate(tiles):
        sheet.paste(t, (gap + (i % COLS) * (W + gap), gap + (i // COLS) * (H + head_h + gap)))
    sheet = sheet.resize((round(sheet.width * SCALE), round(sheet.height * SCALE)), Image.LANCZOS)
    os.makedirs(out_dir, exist_ok=True)
    slug = data["video"]
    img = os.path.join(out_dir, f"{slug}.jpg")
    sheet.save(img, quality=90)

    # the PDF: each card at full size, the explanation, then every ID in a list
    pages = tiles + list_pages(titles, by_num, shared, (W, H + head_h), bg, headf, subf)
    pdf = os.path.join(out_dir, f"{slug}.pdf")
    pages[0].save(pdf, save_all=True, append_images=pages[1:], resolution=216, quality=92,
                  title=f"Text IDs: {slug}")

    seen_ids, table = set(), []
    for i, where, body in sorted(rows_md, key=lambda r: sort_key(r[0])):
        if i not in seen_ids:
            seen_ids.add(i)
            cell = body.replace("|", r"\|").replace("\n", " / ")
            table.append(f"| {i} | {where} | {cell} |")
    md = [f"# Text IDs: {slug}", "",
          f"Every piece of text in `videos/{slug}` has an ID: the card number, a letter, and a row "
          "number for lists. `5E` is card 5, letter E; `4C3` is the third row of `4C`. Use the IDs to "
          "point at text when asking for a change, e.g. \"change 5E to MYTHIC CARD\".", "",
          f"![Every text in {slug}, tagged with its ID]({slug}.jpg)", "",
          f"For a version you can zoom, download [{slug}.pdf]({slug}.pdf): one card per page at full "
          "size, then this list.", "",
          "| ID | Card | Text |", "|---|---|---|", *table, ""]
    if data["notes"]:
        md += ["Moving text: " + " ".join(data["notes"]), ""]
    md += [f"Made by `tools/text_ids.py` from the IDs in `videos/{slug}/scene.py`. Run it again after "
           "changing any text:", "", "```bash",
           f"blender -b --factory-startup --python-exit-code 1 -P tools/text_ids.py -- videos/{slug}", "```", ""]
    with open(os.path.join(out_dir, f"{slug}.md"), "w") as fh:
        fh.write("\n".join(md))
    print(f"wrote {img}, {slug}.pdf ({len(pages)} pages) and {slug}.md", flush=True)


def list_pages(titles, by_num, shared, size, bg, headf, subf):
    """Pages that list every ID and its words, card by card."""
    from PIL import Image, ImageDraw, ImageFont

    idf = ImageFont.truetype(os.path.join(FONTS, "Poppins-Bold.ttf"), 42)
    rowf = ImageFont.truetype(os.path.join(FONTS, "Poppins-Medium.ttf"), 42)
    white, grey, lime = (255, 255, 255), (170, 170, 180), (200, 245, 60)
    w, h = size
    x_id, x_text, right = 60, 250, w - 60

    def wrap(d, text):
        lines, cur = [], ""
        for word in text.split():
            if cur and d.textlength(f"{cur} {word}", font=rowf) > right - x_text:
                lines.append(cur)
                cur = word
            else:
                cur = f"{cur} {word}".strip()
        return lines + [cur]

    entries = [("title", "Every text ID")]
    shared_rows = {}
    for rows in by_num.values():
        for i, body in rows.items():
            if i in shared:
                shared_rows[i] = body
    if shared_rows:
        entries.append(("head", "On every card", ""))
        entries += [("row", i, b) for i, b in sorted(shared_rows.items(), key=lambda r: sort_key(r[0]))]
    for num, card in sorted(titles.items()):
        entries.append(("head", f"{num}  {card['title']}", f"{mmss(card['start'])}\u2013{mmss(card['end'])}"))
        rows = by_num.get(num, {})
        entries += [("row", i, b) for i, b in sorted(rows.items(), key=lambda r: sort_key(r[0])) if i not in shared]

    pages, page, d, y = [], None, None, 0
    for e in entries:
        if page is None:
            page = Image.new("RGB", (w, h), bg)
            d = ImageDraw.Draw(page)
            y = 90
        lines = wrap(d, e[2]) if e[0] == "row" else []
        need = {"title": 130, "head": 120}.get(e[0], 62 * len(lines) + 14)
        if y + need + (2 * 76 if e[0] == "head" else 0) > h - 60:     # keep a heading with its rows
            pages.append(page)
            page = Image.new("RGB", (w, h), bg)
            d = ImageDraw.Draw(page)
            y = 90
        if e[0] == "title":
            d.text((x_id, y + 40), e[1], font=headf, fill=white, anchor="lm")
        elif e[0] == "head":
            y += 30
            d.text((x_id, y + 40), e[1], font=headf, fill=lime, anchor="lm")
            d.text((right, y + 40), e[2], font=subf, fill=grey, anchor="rm")
            y -= 30
        else:
            d.text((x_id, y + 31), e[1], font=idf, fill=white, anchor="lm")
            for n, line in enumerate(lines):
                d.text((x_text, y + 31 + 62 * n), line, font=rowf, fill=grey, anchor="lm")
        y += need
    pages.append(page)
    return pages


# --------------------------------------------------------------------- main
def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser(prog="text_ids.py")
    p.add_argument("video", nargs="?", help="path to a folder under videos/")
    p.add_argument("--out", default=os.path.join(ROOT, "docs", "text-ids"))
    p.add_argument("--draw", metavar="JSON", help=argparse.SUPPRESS)      # internal: drawing step only
    args = p.parse_args(argv)
    if args.draw:
        with open(args.draw) as fh:
            draw(json.load(fh), args.out)
        return
    if not args.video:
        p.error("give a video folder, e.g. videos/wrapped-2026")
    work = tempfile.mkdtemp(prefix="text_ids_")
    try:
        data = collect(os.path.abspath(args.video), work)
        try:
            import PIL  # noqa: F401
            draw(data, os.path.abspath(args.out))
        except ImportError:
            js = os.path.join(work, "texts.json")
            with open(js, "w") as fh:
                json.dump(data, fh)
            py = shutil.which("python3") or "python3"
            subprocess.run([py, os.path.abspath(__file__), "--draw", js, "--out", os.path.abspath(args.out)],
                           check=True)
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
