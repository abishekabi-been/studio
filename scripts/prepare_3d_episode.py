#!/usr/bin/env python3
"""
Stage A for Three.js 3D episodes:
1. Synthesize Kokoro voiceover (am_michael @ 1.10x, fallback am_adam / edge-tts)
   from episodes/<episode>/script.json into audio/vo.wav.
2. Convert vo.wav to 16 kHz mono PCM WAV and transcribe via faster-whisper
   using a 1D NumPy array (bypassing PyAV av.open), aligned to exact script
   spelling via difflib.SequenceMatcher -> audio/vo.words.json.
3. Generate 1-3 word CAPTIONS, DURATION, and exact shot boundaries, injecting
   them into episodes/<episode>/src/shots.js and writing audio/timeline.json.
"""

import argparse
import asyncio
import difflib
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf

SAMPLE_RATE = 24000
WHISPER_SR = 16000
PAUSE_BETWEEN_SENTENCES = 0.12
SMALL_WORDS = {
    "a", "an", "the", "at", "to", "of", "in", "on", "and", "or",
    "but", "for", "with", "by", "it", "is", "like", "as", "so",
}


def read_wav_mono(path: Path, target_sr: int) -> np.ndarray:
    data, sr = sf.read(str(path), dtype="float32")
    if data.ndim > 1:
        data = np.mean(data, axis=1)
    if sr != target_sr:
        tmp = path.with_suffix(f".{target_sr}.wav")
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(path), "-ar", str(target_sr), "-ac", "1", str(tmp)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        data, _ = sf.read(str(tmp), dtype="float32")
        if data.ndim > 1:
            data = np.mean(data, axis=1)
    return np.ascontiguousarray(data, dtype=np.float32)


def synthesize_kokoro(sentences: list[str], chunks_dir: Path, voice: str = "am_michael", speed: float = 1.10) -> tuple[list[np.ndarray], str]:
    from kokoro import KPipeline

    pipeline = KPipeline(lang_code="a", repo_id="hexgrad/Kokoro-82M")
    arrays: list[np.ndarray] = []

    for idx, text in enumerate(sentences):
        parts: list[np.ndarray] = []
        used_voice = voice
        try:
            gen = pipeline(text.strip(), voice=used_voice, speed=speed, split_pattern=r"\n+")
            for _, _, audio in gen:
                if audio is not None and len(audio) > 0:
                    parts.append(np.asarray(audio, dtype=np.float32))
        except Exception:
            used_voice = "am_adam"
            gen = pipeline(text.strip(), voice=used_voice, speed=speed, split_pattern=r"\n+")
            for _, _, audio in gen:
                if audio is not None and len(audio) > 0:
                    parts.append(np.asarray(audio, dtype=np.float32))

        if not parts:
            raise RuntimeError(f"Kokoro generated empty audio for sentence {idx + 1}")

        arr = np.concatenate(parts)
        sf.write(str(chunks_dir / f"sent_{idx + 1:02d}.wav"), arr, SAMPLE_RATE)
        arrays.append(arr)

    return arrays, f"kokoro:{voice}@{speed:.2f}"


async def _edge_tts_one(text: str, out_mp3: Path) -> None:
    import edge_tts

    comm = edge_tts.Communicate(text, "en-US-AndrewNeural", rate="+10%")
    await comm.save(str(out_mp3))


def synthesize_edge_tts(sentences: list[str], chunks_dir: Path) -> tuple[list[np.ndarray], str]:
    arrays: list[np.ndarray] = []
    for idx, text in enumerate(sentences):
        mp3_path = chunks_dir / f"sent_{idx + 1:02d}.mp3"
        wav_path = chunks_dir / f"sent_{idx + 1:02d}.wav"
        asyncio.run(_edge_tts_one(text.strip(), mp3_path))
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(mp3_path), "-ar", str(SAMPLE_RATE), "-ac", "1", str(wav_path)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        arrays.append(read_wav_mono(wav_path, SAMPLE_RATE))
    return arrays, "edge-tts:en-US-AndrewNeural@+10%"


def stitch_voiceover(sentences: list[str], arrays: list[np.ndarray], out_wav: Path) -> tuple[list[dict[str, Any]], float]:
    gap = np.zeros(int(SAMPLE_RATE * PAUSE_BETWEEN_SENTENCES), dtype=np.float32)
    tail_pad = np.zeros(int(SAMPLE_RATE * 0.35), dtype=np.float32)
    parts: list[np.ndarray] = []
    timings: list[dict[str, Any]] = []
    cursor = 0.0

    for idx, (text, arr) in enumerate(zip(sentences, arrays)):
        dur = float(len(arr)) / float(SAMPLE_RATE)
        has_gap = idx < len(sentences) - 1
        slot = dur + (PAUSE_BETWEEN_SENTENCES if has_gap else 0.35)
        timings.append({
            "index": idx,
            "text": text,
            "start": round(cursor, 3),
            "end": round(cursor + slot, 3),
        })
        parts.append(arr)
        parts.append(gap if has_gap else tail_pad)
        cursor += slot

    full = np.concatenate(parts)
    sf.write(str(out_wav), full, SAMPLE_RATE)
    return timings, round(float(len(full)) / float(SAMPLE_RATE), 3)


def prepare_whisper_16k(wav_path: Path) -> np.ndarray:
    wav_16k = wav_path.with_name("vo_16k.wav")
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(wav_path), "-ar", str(WHISPER_SR), "-ac", "1", "-c:a", "pcm_s16le", str(wav_16k)],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    audio_np, _ = sf.read(str(wav_16k), dtype="float32")
    if audio_np.ndim > 1:
        audio_np = np.mean(audio_np, axis=1)
    return np.ascontiguousarray(audio_np, dtype=np.float32)


def align_words_to_script(heard: list[tuple[str, float, float]], script_text: str, total_dur: float) -> list[dict[str, Any]]:
    norm = lambda w: re.sub(r"[^a-z0-9]", "", w.lower())  # noqa: E731
    sw = script_text.split()
    if not heard:
        step = max(0.2, (total_dur - 0.35) / max(1, len(sw)))
        return [
            {"w": w, "s": round(i * step, 3), "e": round(min(total_dur, (i + 1) * step), 3)}
            for i, w in enumerate(sw)
        ]

    sm = difflib.SequenceMatcher(a=[norm(w) for w in sw], b=[norm(h[0]) for h in heard], autojunk=False)
    starts: list[float | None] = [None] * len(sw)
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            starts[blk.a + k] = heard[blk.b + k][1]

    for i in range(len(sw)):
        if starts[i] is None:
            lo = next((j for j in range(i - 1, -1, -1) if starts[j] is not None), None)
            hi = next((j for j in range(i + 1, len(sw)) if starts[j] is not None), None)
            if lo is not None and hi is not None:
                starts[i] = starts[lo] + (starts[hi] - starts[lo]) * (i - lo) / (hi - lo)
            elif lo is not None:
                starts[i] = min(total_dur - 0.25, starts[lo] + 0.28)
            elif hi is not None:
                starts[i] = max(0.0, starts[hi] - 0.28 * (hi - i))
            else:
                starts[i] = 0.0

    out: list[dict[str, Any]] = []
    for i, (w, s) in enumerate(zip(sw, starts)):
        st = float(s or 0.0)
        nxt = float(starts[i + 1]) if i + 1 < len(sw) and starts[i + 1] is not None else total_dur - 0.15
        en = max(st + 0.08, min(nxt, st + 1.1))
        out.append({"w": w, "s": round(st, 3), "e": round(en, 3)})
    return out


def transcribe_words(wav_path: Path, script_text: str, total_dur: float) -> tuple[list[dict[str, Any]], str]:
    from faster_whisper import WhisperModel

    audio_np = prepare_whisper_16k(wav_path)
    preferred = os.environ.get("WHISPER_MODEL", "base")
    candidates = [preferred] + [m for m in ("base", "tiny") if m != preferred]

    heard: list[tuple[str, float, float]] = []
    used_model = "proportional-fallback"
    for model_name in candidates:
        try:
            model = WhisperModel(model_name, device="cpu", compute_type="int8")
            segments, _ = model.transcribe(audio_np, language="en", word_timestamps=True, vad_filter=False)
            for seg in segments:
                if not seg.words:
                    continue
                for w in seg.words:
                    clean = w.word.strip()
                    if clean:
                        heard.append((clean, float(w.start), float(w.end)))
            if heard:
                used_model = f"faster-whisper:{model_name}"
                break
        except Exception as exc:  # noqa: BLE001
            print(f"[Stage A] faster-whisper ({model_name}) failed: {exc}", file=sys.stderr)

    aligned = align_words_to_script(heard, script_text, total_dur)
    return aligned, used_model


def chunk_captions(words: list[dict[str, Any]], maxw: int = 3, maxc: int = 18) -> list[list[dict[str, Any]]]:
    out, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        text = " ".join(x["w"] for x in cur)
        stop = bool(re.search(r"[.,?!;:]$", w["w"]))
        dangling = w["w"].lower() in SMALL_WORDS and i + 1 < len(words) and len(cur) < maxw + 1
        if stop or ((len(cur) >= maxw or len(text) >= maxc) and not dangling):
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


def format_captions_js(groups: list[list[dict[str, Any]]]) -> str:
    lines = ["export const CAPTIONS = ["]
    for i, g in enumerate(groups):
        text = re.sub(r"[.,;:?!]+$", "", " ".join(x["w"] for x in g)).replace("'", "\\'")
        end_arg = f", {g[-1]['e'] + 0.25:.2f}" if i == len(groups) - 1 else ""
        lines.append(f"  [{g[0]['s']:.2f}, '{text}'{end_arg}],")
    lines.append("];")
    return "\n".join(lines)


def update_shots_js(
    shots_js_path: Path,
    duration: float,
    captions_js: str,
    sentence_timings: list[dict[str, Any]],
) -> dict[str, Any]:
    default_shots = [
        {"shot": f"shot_{idx + 1:02d}", "start": 0.0 if idx == 0 else st["start"], "end": duration if idx == len(sentence_timings) - 1 else st["end"]}
        for idx, st in enumerate(sentence_timings)
    ]
    default_sfx = [
        {"time": st["start"], "type": ("thud" if i % 3 == 0 else ("pop" if i % 3 == 1 else "whoosh"))}
        for i, st in enumerate(default_shots[1:])
    ]

    if not shots_js_path.exists():
        return {"duration": duration, "shots": default_shots, "sfx": default_sfx}

    raw = shots_js_path.read_text(encoding="utf-8")

    # 1. Update DURATION
    raw = re.sub(
        r"export const DURATION\s*=\s*[^;]+;",
        f"export const DURATION = {duration:.2f};",
        raw,
        count=1,
    )

    # 2. Update CAPTIONS
    raw = re.sub(
        r"export const CAPTIONS\s*=\s*\[[\s\S]*?\];",
        captions_js,
        raw,
        count=1,
    )

    # 3. Extract existing SHOTS block and align 1:1 to sentence_timings (or scale proportionally)
    shots_match = re.search(r"(export const SHOTS\s*=\s*\[)([\s\S]*?)(\];)", raw)
    synced_shots: list[dict[str, Any]] = []
    if shots_match:
        entries = re.findall(r"\{\s*start:\s*[\d.]+\s*,\s*end:\s*[\d.]+\s*,\s*build:\s*([a-zA-Z0-9_]+)\s*\}", shots_match.group(2))
        if entries:
            if len(entries) == len(sentence_timings):
                new_rows = []
                for idx, (fn_name, st) in enumerate(zip(entries, sentence_timings)):
                    s_t = 0.0 if idx == 0 else st["start"]
                    e_t = duration if idx == len(entries) - 1 else st["end"]
                    synced_shots.append({"shot": fn_name, "start": round(s_t, 2), "end": round(e_t, 2)})
                    new_rows.append(f"  {{ start: {s_t:.2f}, end: {e_t:.2f}, build: {fn_name} }},")
                new_block = f"{shots_match.group(1)}\n" + "\n".join(new_rows) + f"\n{shots_match.group(3)}"
                raw = raw[:shots_match.start()] + new_block + raw[shots_match.end():]

            # Also sync SHOT_SFX cut times to shot starts (excluding shot 0)
            sfx_match = re.search(r"(export const SHOT_SFX\s*=\s*\[)([\s\S]*?)(\];)", raw)
            if sfx_match and len(synced_shots) == len(entries):
                sfx_types = re.findall(r"type:\s*'([^']+)'", sfx_match.group(2))
                sfx_rows = []
                for idx in range(1, len(synced_shots)):
                    t_type = sfx_types[idx - 1] if idx - 1 < len(sfx_types) else "whoosh"
                    sfx_rows.append(f"  {{ time: {synced_shots[idx]['start']:.2f}, type: '{t_type}' }},")
                new_sfx = f"{sfx_match.group(1)}\n" + "\n".join(sfx_rows) + f"\n{sfx_match.group(3)}"
                raw = raw[:sfx_match.start()] + new_sfx + raw[sfx_match.end():]

    shots_js_path.write_text(raw, encoding="utf-8")

    # Parse final SHOT_SFX for timeline.json
    sfx_list = []
    for m in re.finditer(r"\{\s*time:\s*([\d.]+)\s*,\s*type:\s*'([^']+)'\s*\}", raw):
        sfx_list.append({"time": float(m.group(1)), "type": m.group(2)})

    return {"duration": duration, "shots": synced_shots or default_shots, "sfx": sfx_list or default_sfx}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--episode", required=True, help="Episode folder name under episodes/")
    parser.add_argument("--voice", default="am_michael")
    parser.add_argument("--speed", type=float, default=1.10)
    args = parser.parse_args()

    ep_dir = Path("episodes") / args.episode
    script_path = ep_dir / "script.json"
    shots_js_path = ep_dir / "src" / "shots.js"
    audio_dir = ep_dir / "audio"
    chunks_dir = audio_dir / "chunks"
    audio_dir.mkdir(parents=True, exist_ok=True)
    chunks_dir.mkdir(parents=True, exist_ok=True)

    sentences: list[str] = json.loads(script_path.read_text(encoding="utf-8"))
    try:
        arrays, tts_engine = synthesize_kokoro(sentences, chunks_dir, voice=args.voice, speed=args.speed)
    except Exception as exc:  # noqa: BLE001
        print(f"[Stage A] Kokoro failed ({exc}); falling back to edge-tts.", file=sys.stderr)
        arrays, tts_engine = synthesize_edge_tts(sentences, chunks_dir)

    vo_wav = audio_dir / "vo.wav"
    sentence_timings, total_dur = stitch_voiceover(sentences, arrays, vo_wav)
    words, whisper_model = transcribe_words(vo_wav, " ".join(sentences), total_dur)

    words_path = audio_dir / "vo.words.json"
    words_path.write_text(json.dumps(words, indent=2), encoding="utf-8")

    groups = chunk_captions(words)
    captions_js = format_captions_js(groups)
    timeline = update_shots_js(shots_js_path, total_dur, captions_js, sentence_timings)
    timeline["ttsEngine"] = tts_engine
    timeline["whisperModel"] = whisper_model
    timeline["wordCount"] = len(words)
    timeline["captionBeats"] = len(groups)

    (audio_dir / "timeline.json").write_text(json.dumps(timeline, indent=2), encoding="utf-8")
    print(
        f"[Stage A] Episode={args.episode} duration={total_dur:.2f}s "
        f"tts={tts_engine} whisper={whisper_model} words={len(words)} beats={len(groups)}"
    )


if __name__ == "__main__":
    main()
