"""Render one video folder into an MP4: frames (Blender) + music (numpy) -> ffmpeg.

Run with Blender:
    blender -b --factory-startup --python-exit-code 1 -P tools/render_video.py -- videos/night-forest

or with the ``bpy`` Python module (pip install bpy==4.5.*):
    python tools/render_video.py videos/night-forest

Options (after the folder):
    --out DIR        where to write (default: out/<video name>)
    --frames A-B     render only some frames, e.g. 1-48 (handy for previews)
    --step N         render every Nth frame only (a quick, choppy preview)
    --no-video       skip the ffmpeg step

A video folder holds:
    scene.py   SETTINGS dict, build(kit), and optionally on_frame(kit, frame, t)
    music.py   compose(synth, seconds) -> stereo numpy array (optional)

SETTINGS["kit"] picks the toolkit that builds and renders the scene:
"ps1kit" (the default: low-res PS1 look, upscaled with nearest neighbour) or
"motionkit" (flat full-resolution motion graphics). SETTINGS may also set
"upscale" (default 5), "video_filter" (extra ffmpeg filters, e.g. grain) and
"crf" (x264 quality, default 16).
"""

import argparse
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import bpy  # noqa: E402,F401

from ps1kit import synth  # noqa: E402


def log(msg):
    print(msg, flush=True)


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser(prog="render_video.py")
    p.add_argument("video", help="path to a folder under videos/")
    p.add_argument("--out", default=None)
    p.add_argument("--frames", default=None, help="A-B, e.g. 1-48")
    p.add_argument("--step", type=int, default=1)
    p.add_argument("--no-video", action="store_true")
    return p.parse_args(argv)


def main():
    args = parse_args()
    video_dir = os.path.abspath(args.video)
    slug = os.path.basename(os.path.normpath(video_dir))
    out = os.path.abspath(args.out or os.path.join(ROOT, "out", slug))
    frames_dir = os.path.join(out, "frames")
    shutil.rmtree(frames_dir, ignore_errors=True)
    os.makedirs(frames_dir, exist_ok=True)

    scene_mod = load(os.path.join(video_dir, "scene.py"), f"{slug}_scene")
    settings = dict(getattr(scene_mod, "SETTINGS", {}))
    title = settings.get("title", slug)
    log(f"== {title} ({slug})")

    t0 = time.time()
    Kit = importlib.import_module(settings.get("kit", "ps1kit")).Kit
    kit = Kit(settings)
    scene_mod.build(kit)
    kit.prepare()
    log(f"Scene built in {time.time() - t0:.1f}s: "
        f"{sum(len(o.data.polygons) for o in kit.scene.objects if o.type == 'MESH')} polygons, "
        f"{kit.frame_count} frames at {kit.fps} fps, {kit.resolution[0]}x{kit.resolution[1]}")

    frames = range(1, kit.frame_count + 1)
    if args.frames:
        a, b = (int(x) for x in args.frames.split("-"))
        frames = range(max(a, 1), min(b, kit.frame_count) + 1)
    frames = list(frames)[:: max(args.step, 1)]

    t1 = time.time()
    kit.render(frames_dir, getattr(scene_mod, "on_frame", None), frames, log=log)
    log(f"Rendered {len(frames)} frames in {time.time() - t1:.1f}s")

    # Music ------------------------------------------------------------
    wav = None
    music_path = os.path.join(video_dir, "music.py")
    if os.path.exists(music_path):
        t2 = time.time()
        music = load(music_path, f"{slug}_music")
        buf = music.compose(synth, kit.seconds)
        buf = synth.master(buf, fade_out=settings.get("music_fade_out", 1.5))
        wav = os.path.join(out, "music.wav")
        synth.write_wav(wav, buf)
        log(f"Music written in {time.time() - t2:.1f}s")

    # Video ------------------------------------------------------------
    mp4 = os.path.join(out, f"{slug}.mp4")
    if not args.no_video:
        ffmpeg = shutil.which("ffmpeg")
        if not ffmpeg:
            raise SystemExit("ffmpeg not found: install it or use --no-video")
        scale = int(settings.get("upscale", 5))
        fps = kit.fps / max(args.step, 1)
        # Renumber frames 1..n so ffmpeg reads a gap-free sequence.
        seq = os.path.join(out, "seq")
        shutil.rmtree(seq, ignore_errors=True)
        os.makedirs(seq)
        for i, f in enumerate(frames, 1):
            os.link(os.path.join(frames_dir, f"{f:04d}.png"), os.path.join(seq, f"{i:05d}.png"))
        cmd = [ffmpeg, "-y", "-loglevel", "error", "-framerate", f"{fps:g}",
               "-i", os.path.join(seq, "%05d.png")]
        if wav:
            start = (frames[0] - 1) / kit.fps
            cmd += ["-ss", f"{start:.3f}", "-i", wav]
        filters = []
        if scale != 1:
            filters.append(f"scale=trunc(iw*{scale}/2)*2:trunc(ih*{scale}/2)*2:flags=neighbor")
        if settings.get("video_filter"):
            filters.append(settings["video_filter"])
        filters.append("format=yuv420p")
        cmd += ["-vf", ",".join(filters),
                "-c:v", "libx264", "-preset", "slow", "-crf", str(settings.get("crf", 16)), "-r", f"{fps:g}"]
        if wav:
            cmd += ["-c:a", "aac", "-b:a", "192k", "-shortest"]
        cmd += ["-movflags", "+faststart", mp4]
        subprocess.run(cmd, check=True)
        shutil.rmtree(seq, ignore_errors=True)
        log(f"Video: {mp4} ({os.path.getsize(mp4) / 1e6:.1f} MB)")

    with open(os.path.join(out, "info.json"), "w") as fh:
        json.dump({"slug": slug, "title": title, "seconds": kit.seconds, "fps": kit.fps,
                   "frames": len(frames), "video": os.path.basename(mp4)}, fh, indent=2)
    log(f"Done in {time.time() - t0:.1f}s")


main()
