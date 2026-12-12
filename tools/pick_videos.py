#!/usr/bin/env python3
"""Decide which folders under videos/ the workflow renders; prints a JSON list.

Environment (set by the workflow):
    EVENT      github.event_name
    REQUESTED  video names typed into "Run workflow" (space separated, or "all")
    BEFORE     commit before the push (all zeros for a new branch)
    AFTER      commit after the push

Rules:
    * Run workflow with names  -> those videos ("all" -> every video)
    * a push that changes files in videos/<name>/  -> those videos
    * anything else (shared code changed, first push, Run workflow with no
      names) -> the most recently changed video
"""

import json
import os
import subprocess
import sys


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout


def all_videos():
    if not os.path.isdir("videos"):
        return []
    return sorted(d for d in os.listdir("videos") if os.path.isfile(os.path.join("videos", d, "scene.py")))


def latest(videos):
    def stamp(v):
        out = git("log", "-1", "--format=%ct", "--", f"videos/{v}").strip()
        return int(out or 0)
    return max(videos, key=lambda v: (stamp(v), v))


def main():
    videos = all_videos()
    if not videos:
        print("[]")
        return
    requested = os.environ.get("REQUESTED", "").replace(",", " ").split()
    before = os.environ.get("BEFORE", "").strip()
    after = os.environ.get("AFTER", "HEAD").strip() or "HEAD"

    if requested:
        if "all" in requested:
            pick = videos
        else:
            missing = [r for r in requested if r not in videos]
            if missing:
                sys.exit(f"Unknown video(s): {', '.join(missing)}. Available: {', '.join(videos)}")
            pick = requested
    elif os.environ.get("EVENT") == "push" and before and set(before) != {"0"}:
        try:
            changed = git("diff", "--name-only", before, after).split()
        except subprocess.CalledProcessError:
            changed = []
        touched = {p.split("/")[1] for p in changed if p.startswith("videos/") and p.count("/") >= 2}
        pick = sorted(touched & set(videos)) or [latest(videos)]
    else:
        pick = [latest(videos)]
    print(json.dumps(pick))


if __name__ == "__main__":
    main()
