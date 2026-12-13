"""
Headless Blender per-shot renderer for AutoShorts Studio with sharded CI support.
Usage:
  blender --background --python engines/blender-studio/render_episode.py -- \
    --episode induction-magnet --mode stills-only --stills-dir tmp/stills --still-samples 32
  blender --background --python engines/blender-studio/render_episode.py -- \
    --episode induction-magnet --mode video-only --shard 0 --shards 5 --shots-dir tmp/shots --fps 20 --samples 16
"""

import argparse
import importlib.util
import json
import sys
import time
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
    parser.add_argument("--mode", choices=["stills-only", "video-only", "all"], default="all")
    parser.add_argument("--shard", type=int, default=0)
    parser.add_argument("--shards", type=int, default=1)
    parser.add_argument("--shots-dir", default="tmp/shots")
    parser.add_argument("--stills-dir", default="tmp/stills")
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--samples", type=int, default=32)
    parser.add_argument("--still-samples", type=int, default=32)
    parser.add_argument("--res-x", type=int, default=1080)
    parser.add_argument("--res-y", type=int, default=1920)
    parser.add_argument("--still-res-x", type=int, default=1080)
    parser.add_argument("--still-res-y", type=int, default=1920)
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
    num_shards = max(1, int(args.shards))

    for idx, builder in enumerate(builders):
        if idx % num_shards != args.shard:
            continue

        shot_num = idx + 1
        shot_id = f"shot-{shot_num:02d}"
        override_clip = clips_dir / f"{shot_id}.mp4"
        if args.mode == "video-only" and override_clip.exists():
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

        if args.mode in ("stills-only", "all"):
            t0 = time.time()
            mid_frame = max(1, min(n_frames, round(n_frames * 0.55)))
            still_path = stills_dir / f"{shot_id}.png"
            scene.render.resolution_x = args.still_res_x
            scene.render.resolution_y = args.still_res_y
            scene.cycles.samples = args.still_samples
            scene.render.image_settings.file_format = "PNG"
            scene.render.filepath = str(still_path)
            scene.frame_set(mid_frame)
            bpy.ops.render.render(write_still=True)
            print(f"[Blender] Shot {shot_num:02d} still rendered in {time.time() - t0:.1f}s ({still_path.name})")

        if args.mode in ("video-only", "all"):
            t0 = time.time()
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
            print(f"[Blender] Shot {shot_num:02d} video rendered in {time.time() - t0:.1f}s ({n_frames} frames @ {args.fps}fps)")


if __name__ == "__main__":
    main()
