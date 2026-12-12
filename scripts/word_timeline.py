#!/usr/bin/env python3
"""
Word-level timing helper (`scripts/word_timeline.py`) modeled after
Moh4696/cinematic-skill's `Doc.W(line_idx, word)` over Faster-Whisper's
`audio/vo.words.json` + `script.json`.

Allows Blender animations (face swaps, monitor flickers, door openings,
camera cuts) to lock directly onto exact spoken words and automatically
re-time whenever TTS speed or voice changes.
"""

import argparse
import json
import re
from pathlib import Path
from typing import Any


def _norm(token: str) -> str:
    return re.sub(r"[^a-z0-9]", "", token.lower())


class WordTimeline:
    def __init__(self, words_json_path: Path | str, script_json_path: Path | str | None = None):
        self.words: list[dict[str, Any]] = json.loads(Path(words_json_path).read_text(encoding="utf-8"))
        self.lines: list[dict[str, Any]] = []
        if script_json_path and Path(script_json_path).exists():
            raw_lines: list[str] = json.loads(Path(script_json_path).read_text(encoding="utf-8"))
            cursor = 0
            for idx, line_text in enumerate(raw_lines):
                tokens = [t for t in line_text.split() if t.strip()]
                slice_words = self.words[cursor : cursor + len(tokens)]
                cursor += len(tokens)
                start_t = float(slice_words[0]["s"]) if slice_words else (self.lines[-1]["end"] if self.lines else 0.0)
                end_t = float(slice_words[-1]["e"]) if slice_words else start_t + 3.0
                self.lines.append({
                    "index": idx,
                    "text": line_text,
                    "start": start_t,
                    "end": end_t,
                    "words": slice_words,
                })

    def L(self, line_idx: int, default: float = 0.0) -> float:
        """Return exact start timestamp (seconds) of spoken line `line_idx`."""
        if 0 <= line_idx < len(self.lines):
            return float(self.lines[line_idx]["start"])
        return default

    def line_end(self, line_idx: int, default: float = 3.0) -> float:
        if 0 <= line_idx < len(self.lines):
            return float(self.lines[line_idx]["end"])
        return default

    def W(self, line_idx: int, word: str, occurrence: int = 1) -> float:
        """Return exact spoken timestamp (seconds) for `word` inside `line_idx`."""
        target = _norm(word)
        pool = self.lines[line_idx]["words"] if 0 <= line_idx < len(self.lines) else self.words
        seen = 0
        for item in pool:
            if _norm(item["w"]) == target:
                seen += 1
                if seen >= occurrence:
                    return float(item["s"])
        for item in pool:
            if target and target in _norm(item["w"]):
                return float(item["s"])
        return self.L(line_idx, 0.0)

    def frame_for_word(self, line_idx: int, word: str, fps: int = 20, shot_start: float | None = None) -> int:
        ts = self.W(line_idx, word)
        base = self.L(line_idx, 0.0) if shot_start is None else shot_start
        return max(1, round((ts - base) * fps) + 1)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--episode", required=True)
    args = parser.parse_args()
    ep_dir = Path("episodes") / args.episode
    wt = WordTimeline(ep_dir / "audio" / "vo.words.json", ep_dir / "script.json")
    for ln in wt.lines:
        first_tok = ln["words"][0]["w"] if ln["words"] else ""
        print(f"Line {ln['index']:02d} [{ln['start']:.2f}s -> {ln['end']:.2f}s] first='{first_tok}' @ {wt.W(ln['index'], first_tok):.2f}s")


if __name__ == "__main__":
    main()
