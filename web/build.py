#!/usr/bin/env python3
"""Build the public demo page.

    python web/build.py --videos <folder with the MP4s> --out _site

The folder holds FractionsValle.mp4, FractionsPuerto.mp4 and AgentDraft.mp4.
Copies the page and the sealed files of each example lesson (keeping their
place in the repository, so the seals' relative paths still resolve), adds the
videos when given, and writes data.json with seal.py's verdict for each lesson.
It refuses to build when a seal is broken.

Standard library only; ffmpeg, when present, makes smaller videos and posters.
"""

import argparse
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LESSONS = [   # (id on the page, folder of the seal, video name)
    ("valle-ejemplo", "examples/fractions/valle-ejemplo", "FractionsValle"),
    ("puerto-ejemplo", "examples/fractions/puerto-ejemplo", "FractionsPuerto"),
    ("agent-draft", "examples/agent-draft", "AgentDraft"),
]


def load_seal_tool():
    spec = importlib.util.spec_from_file_location("amauta_seal", ROOT / "seal/seal.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def copy_into(path, out):
    target = out / "repo" / path.resolve().relative_to(ROOT)
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(path, target)


def web_video(source, out, scene):
    """A lighter copy for the page and a poster frame; the original otherwise."""
    folder = out / "video"
    folder.mkdir(exist_ok=True)
    video, poster = folder / f"{scene}.mp4", folder / f"{scene}.jpg"
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        shutil.copyfile(source, video)
        return f"video/{scene}.mp4", None
    subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-i", str(source),
                    "-vf", "scale=540:-2", "-c:v", "libx264", "-crf", "28",
                    "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                    str(video)], check=True)
    subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-ss", "14", "-i",
                    str(source), "-frames:v", "1", "-vf", "scale=540:-2",
                    str(poster)], check=True)
    return f"video/{scene}.mp4", f"video/{scene}.jpg"


def build(out, videos=None):
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    seal_tool = load_seal_tool()
    lessons = []
    for lesson_id, folder, name in LESSONS:
        seal_path = ROOT / folder / "seal.json"
        seal = json.loads(seal_path.read_text(encoding="utf-8"))
        report = seal_tool.check(seal, seal_path.parent)
        if not report.intact:
            seal_tool.print_report(seal, report, seal_path)
            raise SystemExit(f"{lesson_id}: the seal is broken, not building")
        copy_into(seal_path, out)
        for entry in seal["lesson"]["files"] + [seal["cultural_profile"]]:
            copy_into(seal_path.parent / entry["path"], out)
        video = poster = None
        if videos and (Path(videos) / f"{name}.mp4").is_file():
            video, poster = web_video(Path(videos) / f"{name}.mp4", out, name)
        lessons.append({
            "id": lesson_id,
            "seal": f"repo/{folder}/seal.json",
            "publishable": report.publishable,
            "blockers": report.blockers,
            "video": video,
            "poster": poster,
        })
    for name in ("index.html", "style.css", "app.js"):
        shutil.copyfile(ROOT / "web" / name, out / name)
    data = {"commit": os.environ.get("GITHUB_SHA", ""), "lessons": lessons}
    (out / "data.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return data


def main(argv=None):
    ap = argparse.ArgumentParser(description="Build the public demo page")
    ap.add_argument("--out", default="_site", help="output folder (default _site)")
    ap.add_argument("--videos", help="folder with the rendered MP4s")
    args = ap.parse_args(argv)
    data = build(args.out, args.videos)
    for lesson in data["lessons"]:
        print(f"{lesson['id']}: video={'yes' if lesson['video'] else 'no'} "
              f"publishable={'yes' if lesson['publishable'] else 'no'}")
    print(f"page built in {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
