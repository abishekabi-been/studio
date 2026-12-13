#!/usr/bin/env python3
"""
Reference Keyframe Extractor (`scripts/extract_ref_keyframes.py`)
Scans `style-reference/videos/<style>/*.mp4` (or `--ref-dir`) using FFmpeg/FFprobe
and extracts 6-8 evenly spaced 540x960 JPEG keyframes into
`style-reference/ref-keyframes/<style>/`.
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

STYLES = ("roblox-3d-story", "zackdfilms-3d", "mega-engineering-3d", "blocky-3d-story")
VIDEO_EXTS = {".mp4", ".mov", ".m4v", ".webm", ".mkv"}


def probe_duration(video_path: Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(video_path),
        ],
        text=True,
    ).strip()
    dur = float(out) if out else 0.0
    if dur <= 0:
        raise RuntimeError(f"Could not read duration for reference video: {video_path}")
    return dur


def find_source_videos(style: str, ref_dir_arg: str | None, repo_root: Path) -> list[Path]:
    candidates: list[Path] = []
    if ref_dir_arg:
        base = Path(ref_dir_arg)
        style_sub = base / style
        if style_sub.is_dir():
            candidates.append(style_sub)
        if base.is_dir():
            candidates.append(base)
    candidates.append(repo_root / "style-reference" / "videos" / style)
    candidates.append(repo_root / "style-reference" / "videos")

    for folder in candidates:
        if not folder.is_dir():
            continue
        vids = sorted(
            p for p in folder.iterdir()
            if p.is_file() and p.suffix.lower() in VIDEO_EXTS
        )
        if vids:
            return vids
    return []


def extract_for_style(
    style: str,
    ref_dir_arg: str | None,
    out_dir_arg: str | None,
    count: int,
    force: bool,
    repo_root: Path,
) -> dict:
    out_dir = Path(out_dir_arg) if out_dir_arg else (repo_root / "style-reference" / "ref-keyframes" / style)
    out_dir.mkdir(parents=True, exist_ok=True)

    existing = sorted(
        p for p in out_dir.iterdir()
        if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg", ".png"}
    )
    if len(existing) >= 6 and not force:
        print(f"[RefExtract] Using {len(existing)} cached keyframe(s) for '{style}' in {out_dir}")
        return {"style": style, "count": len(existing), "dir": str(out_dir), "cached": True}

    videos = find_source_videos(style, ref_dir_arg, repo_root)
    if not videos:
        raise FileNotFoundError(
            f"No reference videos found for style '{style}'. "
            f"Place example .mp4 clips in style-reference/videos/{style}/ or pass --ref-dir."
        )

    for old in existing:
        old.unlink()

    target_count = max(6, min(8, count))
    durations = [probe_duration(v) for v in videos]
    extracted = []

    for idx in range(target_count):
        vid_idx = idx % len(videos)
        vid = videos[vid_idx]
        dur = durations[vid_idx]
        slot_index = idx // len(videos)
        slots_for_vid = max(1, (target_count - vid_idx + len(videos) - 1) // len(videos))
        frac = (slot_index + 0.5) / float(slots_for_vid)
        ts = max(0.15, min(dur - 0.15, dur * (0.06 + 0.88 * frac)))
        out_jpg = out_dir / f"ref-{idx + 1:02d}.jpg"

        subprocess.run(
            [
                "ffmpeg", "-y", "-v", "error",
                "-ss", f"{ts:.2f}",
                "-i", str(vid),
                "-frames:v", "1",
                "-vf", "scale=540:960:force_original_aspect_ratio=increase,crop=540:960",
                "-q:v", "3",
                str(out_jpg),
            ],
            check=True,
        )
        extracted.append(str(out_jpg))
        print(f"[RefExtract] {style} -> {out_jpg.name} ({vid.name} @ {ts:.2f}s)")

    return {"style": style, "count": len(extracted), "dir": str(out_dir), "cached": False}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--style", default="all", help="Style track or 'all'")
    parser.add_argument("--ref-dir", default="", help="Folder containing reference .mp4 videos (or <ref-dir>/<style>/)")
    parser.add_argument("--out-dir", default="", help="Override output keyframe directory (single-style only)")
    parser.add_argument("--count", type=int, default=8, help="Number of keyframes (6-8)")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parents[1]
    styles = STYLES if args.style in ("all", "auto", "") else (args.style,)

    summary = []
    missing_errors = []
    for st in styles:
        try:
            res = extract_for_style(
                style=st,
                ref_dir_arg=args.ref_dir or None,
                out_dir_arg=args.out_dir if (args.out_dir and len(styles) == 1) else None,
                count=args.count,
                force=args.force,
                repo_root=repo_root,
            )
            summary.append(res)
        except FileNotFoundError as exc:
            missing_errors.append(str(exc))

    if not summary:
        print(f"[RefExtract] ERROR: {'; '.join(missing_errors)}", file=sys.stderr)
        sys.exit(2)

    print("[RefExtract] Summary:", json.dumps(summary))


if __name__ == "__main__":
    main()
