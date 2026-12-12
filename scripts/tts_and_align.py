#!/usr/bin/env python3
"""
Stage 3: Synthesize narration via Kokoro (am_adam @ 1.08x) with automatic
edge-tts fallback (en-US-AndrewNeural @ +10%), measure exact per-scene
durations, and extract word-level timestamps via faster-whisper (CPU int8).
"""

import argparse
import asyncio
import json
import os
import subprocess
import sys
import wave
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf

SAMPLE_RATE = 24000
INTER_SCENE_GAP_SEC = 0.08
MIN_TOTAL_SEC = 15.8
MAX_TOTAL_SEC = 57.5


def read_wav_mono_float(wav_path: Path) -> np.ndarray:
    data, sr = sf.read(str(wav_path), dtype="float32")
    if data.ndim > 1:
        data = np.mean(data, axis=1)
    if sr != SAMPLE_RATE:
        resampled = wav_path.with_suffix(".24k.wav")
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-i",
                str(wav_path),
                "-ar",
                str(SAMPLE_RATE),
                "-ac",
                "1",
                str(resampled),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        data, _ = sf.read(str(resampled), dtype="float32")
        if data.ndim > 1:
            data = np.mean(data, axis=1)
    return data.astype(np.float32)


def synthesize_kokoro(scenes: list[dict[str, Any]], work_dir: Path) -> tuple[list[np.ndarray], str]:
    from kokoro import KPipeline

    pipeline = KPipeline(lang_code="a", repo_id="hexgrad/Kokoro-82M")
    chunks_by_scene: list[np.ndarray] = []

    for scene in scenes:
        text = scene["narration"].strip()
        parts: list[np.ndarray] = []
        generator = pipeline(text, voice="am_adam", speed=1.08, split_pattern=r"\n+")
        for _, _, audio in generator:
            if audio is not None and len(audio) > 0:
                parts.append(np.asarray(audio, dtype=np.float32))

        if not parts:
            raise RuntimeError(f"Kokoro produced empty audio for {scene['id']}")

        scene_audio = np.concatenate(parts)
        sf.write(str(work_dir / f"{scene['id']}.wav"), scene_audio, SAMPLE_RATE)
        chunks_by_scene.append(scene_audio)

    return chunks_by_scene, "kokoro:am_adam@1.08"


async def _edge_tts_scene(text: str, out_mp3: Path) -> None:
    import edge_tts

    communicate = edge_tts.Communicate(text, "en-US-AndrewNeural", rate="+10%")
    await communicate.save(str(out_mp3))


def synthesize_edge_tts(scenes: list[dict[str, Any]], work_dir: Path) -> tuple[list[np.ndarray], str]:
    chunks_by_scene: list[np.ndarray] = []

    for scene in scenes:
        mp3_path = work_dir / f"{scene['id']}.mp3"
        wav_path = work_dir / f"{scene['id']}.wav"
        asyncio.run(_edge_tts_scene(scene["narration"].strip(), mp3_path))
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-i",
                str(mp3_path),
                "-ar",
                str(SAMPLE_RATE),
                "-ac",
                "1",
                str(wav_path),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        chunks_by_scene.append(read_wav_mono_float(wav_path))

    return chunks_by_scene, "edge-tts:en-US-AndrewNeural@+10%"


def assemble_voiceover(
    scenes: list[dict[str, Any]],
    scene_arrays: list[np.ndarray],
    out_audio: Path,
    work_dir: Path,
) -> tuple[list[dict[str, Any]], float]:
    gap = np.zeros(int(SAMPLE_RATE * INTER_SCENE_GAP_SEC), dtype=np.float32)
    combined_parts: list[np.ndarray] = []
    timed_scenes: list[dict[str, Any]] = []
    cursor = 0.0

    for idx, (scene, arr) in enumerate(zip(scenes, scene_arrays)):
        dur = float(len(arr)) / float(SAMPLE_RATE)
        has_gap = idx < len(scenes) - 1
        slot_dur = dur + (INTER_SCENE_GAP_SEC if has_gap else 0.0)

        timed_scenes.append(
            {
                "id": scene["id"],
                "index": scene["index"],
                "start": round(cursor, 4),
                "duration": round(slot_dur, 4),
                "end": round(cursor + slot_dur, 4),
                "narration": scene["narration"],
                "cameraMove": scene["cameraMove"],
                "sfx": scene["sfx"],
                "highlightText": scene.get("highlightText", ""),
            }
        )
        combined_parts.append(arr)
        if has_gap:
            combined_parts.append(gap)
        cursor += slot_dur

    full_audio = np.concatenate(combined_parts)
    total_dur = float(len(full_audio)) / float(SAMPLE_RATE)

    # Guard against Shorts QA limits (15s-59s)
    if total_dur > MAX_TOTAL_SEC:
        factor = total_dur / MAX_TOTAL_SEC
        raw_path = work_dir / "voiceover_raw.wav"
        sf.write(str(raw_path), full_audio, SAMPLE_RATE)
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-i",
                str(raw_path),
                "-filter:a",
                f"atempo={min(factor, 1.5):.4f}",
                "-ar",
                str(SAMPLE_RATE),
                "-ac",
                "1",
                str(out_audio),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        with wave.open(str(out_audio), "rb") as wf:
            new_total = wf.getnframes() / float(wf.getframerate())
        scale = new_total / total_dur
        for ts in timed_scenes:
            ts["start"] = round(ts["start"] * scale, 4)
            ts["duration"] = round(ts["duration"] * scale, 4)
            ts["end"] = round(ts["end"] * scale, 4)
        total_dur = new_total
    elif total_dur < MIN_TOTAL_SEC:
        pad_sec = MIN_TOTAL_SEC - total_dur
        pad_samples = np.zeros(int(SAMPLE_RATE * pad_sec), dtype=np.float32)
        full_audio = np.concatenate([full_audio, pad_samples])
        timed_scenes[-1]["duration"] = round(timed_scenes[-1]["duration"] + pad_sec, 4)
        timed_scenes[-1]["end"] = round(timed_scenes[-1]["end"] + pad_sec, 4)
        total_dur = float(len(full_audio)) / float(SAMPLE_RATE)
        sf.write(str(out_audio), full_audio, SAMPLE_RATE)
    else:
        sf.write(str(out_audio), full_audio, SAMPLE_RATE)

    return timed_scenes, round(total_dur, 4)


def assign_scene_id(timestamp: float, timed_scenes: list[dict[str, Any]]) -> str:
    for ts in timed_scenes:
        if ts["start"] <= timestamp <= ts["end"]:
            return ts["id"]
    return timed_scenes[-1]["id"]


def fallback_proportional_words(timed_scenes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    words: list[dict[str, Any]] = []
    for ts in timed_scenes:
        tokens = [w for w in ts["narration"].split() if w.strip()]
        if not tokens:
            continue
        usable_dur = max(0.2, ts["duration"] - INTER_SCENE_GAP_SEC)
        step = usable_dur / len(tokens)
        for i, tok in enumerate(tokens):
            w_start = ts["start"] + i * step
            w_end = min(ts["end"], w_start + step * 0.95)
            words.append(
                {
                    "word": tok,
                    "start": round(w_start, 3),
                    "end": round(w_end, 3),
                    "sceneId": ts["id"],
                }
            )
    return words


def prepare_whisper_16k_audio(audio_path: Path) -> np.ndarray:
    wav_16k = audio_path.with_name(f"{audio_path.stem}_16k.wav")
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(audio_path),
            "-ar",
            "16000",
            "-ac",
            "1",
            "-c:a",
            "pcm_s16le",
            str(wav_16k),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    audio_np, _ = sf.read(str(wav_16k), dtype="float32")
    if audio_np.ndim > 1:
        audio_np = np.mean(audio_np, axis=1)
    return np.ascontiguousarray(audio_np, dtype=np.float32)


def extract_word_timestamps(
    audio_path: Path,
    timed_scenes: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], str]:
    from faster_whisper import WhisperModel

    audio_np = prepare_whisper_16k_audio(audio_path)
    preferred = os.environ.get("WHISPER_MODEL", "base")
    candidates = [preferred] + [m for m in ("base", "tiny") if m != preferred]
    last_err: Exception | None = None

    for model_name in candidates:
        try:
            model = WhisperModel(model_name, device="cpu", compute_type="int8")
            segments, _ = model.transcribe(
                audio_np,
                language="en",
                word_timestamps=True,
                vad_filter=False,
            )
            words: list[dict[str, Any]] = []
            for seg in segments:
                if not seg.words:
                    continue
                for w in seg.words:
                    clean = w.word.strip()
                    if not clean:
                        continue
                    start_t = max(0.0, float(w.start))
                    end_t = max(start_t + 0.05, float(w.end))
                    words.append(
                        {
                            "word": clean,
                            "start": round(start_t, 3),
                            "end": round(end_t, 3),
                            "sceneId": assign_scene_id((start_t + end_t) / 2.0, timed_scenes),
                        }
                    )

            if words:
                return words, f"faster-whisper:{model_name}"
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            print(f"[Stage 3] faster-whisper ({model_name}) failed: {exc}", file=sys.stderr)

    print(
        f"[Stage 3] Using proportional word timing fallback (last error: {last_err})",
        file=sys.stderr,
    )
    return fallback_proportional_words(timed_scenes), "proportional-fallback"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--storyboard", required=True)
    parser.add_argument("--out-audio", required=True)
    parser.add_argument("--out-captions", required=True)
    args = parser.parse_args()

    storyboard_path = Path(args.storyboard)
    out_audio = Path(args.out_audio)
    out_captions = Path(args.out_captions)
    work_dir = out_audio.parent / "tts_chunks"
    work_dir.mkdir(parents=True, exist_ok=True)
    out_audio.parent.mkdir(parents=True, exist_ok=True)

    storyboard = json.loads(storyboard_path.read_text(encoding="utf-8"))
    scenes = storyboard["scenes"]

    try:
        scene_arrays, tts_engine = synthesize_kokoro(scenes, work_dir)
    except Exception as exc:  # noqa: BLE001
        print(f"[Stage 3] Kokoro failed ({exc}); falling back to edge-tts.", file=sys.stderr)
        scene_arrays, tts_engine = synthesize_edge_tts(scenes, work_dir)

    timed_scenes, total_duration = assemble_voiceover(scenes, scene_arrays, out_audio, work_dir)
    words, whisper_model = extract_word_timestamps(out_audio, timed_scenes)

    payload = {
        "ttsEngine": tts_engine,
        "whisperModel": whisper_model,
        "totalDuration": total_duration,
        "scenes": timed_scenes,
        "words": words,
    }
    out_captions.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(
        f"[Stage 3] Synthesized {len(timed_scenes)} scenes ({total_duration:.2f}s) "
        f"via {tts_engine}; aligned {len(words)} words via {whisper_model}."
    )


if __name__ == "__main__":
    main()
