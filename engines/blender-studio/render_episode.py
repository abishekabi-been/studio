"""
Headless Blender per-shot renderer for AutoShorts Studio.
Usage:
  blender --background --python engines/blender-studio/render_episode.py -- \
    --episode induction-magnet --shots-dir tmp/shots --stills-dir tmp/stills --fps 24
"""

import argparse
import importlib.util
import json
import sys
from pathlib import Path

import bpy

REPO_ROOT = Path(__file__).resolve().parents[2]
ENGINE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(ENGINE_DIR))
import studio_core  # noqa: E402
import mega_eng_kit  # noqa: E402, F401
import blocky_kit  # noqa: E402, F401


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []
    parser = argparse.ArgumentParser()
    parser.add_argument("--episode", required=True)
    parser.add_argument("--shots-dir", default="tmp/shots")
    parser.add_argument("--stills-dir", default="tmp/stills")
    parser.add_argument("--fps", type=int, default=24)
    parser.add_argument("--samples", type=int, default=8)
    parser.add_argument("--still-samples", type=int, default=20)
    parser.add_argument("--res-x", type=int, default=540)
    parser.add_argument("--res-y", type=int, default=960)
    return parser.parse_args(argv)


def load_episode_module(ep_dir: Path):
    mod_path = ep_dir / "blender_shots.py"
    spec = importlib.util.spec_from_file_location("blender_shots", str(mod_path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    args = parse_args()
    ep_dir = REPO_ROOT / "episodes" / args.episode
    shots_dir = (REPO_ROOT / args.shots_dir).resolve()
    stills_dir = (REPO_ROOT / args.stills_dir).resolve()
    clips_dir = ep_dir / "clips"

    shots_dir.mkdir(parents=True, exist_ok=True)
    stills_dir.mkdir(parents=True, exist_ok=True)

    timeline_path = ep_dir / "audio" / "timeline.json"
    if timeline_path.exists():
        timeline = json.loads(timeline_path.read_text(encoding="utf-8"))
        shot_timings = timeline.get("shots", [])
    else:
        shot_timings = []

    ep_mod = load_episode_module(ep_dir)
    builders = ep_mod.SHOT_BUILDERS

    for idx, builder in enumerate(builders):
        shot_num = idx + 1
        shot_id = f"shot-{shot_num:02d}"
        override_clip = clips_dir / f"{shot_id}.mp4"
        if override_clip.exists():
            print(f"[Blender] Skipping {shot_id} (Tier 2 clip override found at {override_clip})")
            continue

        if idx < len(shot_timings):
            dur = max(1.0, float(shot_timings[idx]["end"]) - float(shot_timings[idx]["start"]))
        else:
            dur = 3.4

        n_frames = max(12, round(dur * args.fps))
        scene = studio_core.reset_scene()
        studio_core.configure_cycles_agx(
            scene,
            res_x=args.res_x,
            res_y=args.res_y,
            fps=args.fps,
            samples=args.samples,
        )

        builder(scene, n_frames, args.fps)
        scene.frame_start = 1
        scene.frame_end = n_frames

        # 1. Render representative mid-action PNG keyframe at crisp 1080x1920 for Visual Critic
        mid_frame = max(1, min(n_frames, round(n_frames * 0.55)))
        still_path = stills_dir / f"{shot_id}.png"
        scene.render.resolution_x = 1080
        scene.render.resolution_y = 1920
        scene.cycles.samples = args.still_samples
        scene.render.image_settings.file_format = "PNG"
        scene.render.filepath = str(still_path)
        scene.frame_set(mid_frame)
        bpy.ops.render.render(write_still=True)
        print(f"[Blender] Rendered still {still_path.name} (frame {mid_frame}/{n_frames})")

        # 2. Render per-shot animation MP4
        mp4_path = shots_dir / f"{shot_id}.mp4"
        scene.render.resolution_x = args.res_x
        scene.render.resolution_y = args.res_y
        scene.cycles.samples = args.samples
        scene.render.image_settings.file_format = "FFMPEG"
        scene.render.ffmpeg.format = "MPEG4"
        scene.render.ffmpeg.codec = "H264"
        scene.render.ffmpeg.constant_rate_factor = "HIGH"
        scene.render.ffmpeg.ffmpeg_preset = "GOOD"
        scene.render.filepath = str(mp4_path)
        bpy.ops.render.render(animation=True)
        print(f"[Blender] Rendered {mp4_path.name} ({n_frames} frames @ {args.fps}fps)")


if __name__ == "__main__":
    main()
