#!/usr/bin/env python3
"""Fetch open-licensed condensed sans font (Bebas Neue, SIL OFL) into ~/.cache/autoshorts-fonts/."""

import urllib.request
from pathlib import Path

FONTS = {
    "cond.ttf": "https://raw.githubusercontent.com/google/fonts/main/ofl/bebasneue/BebasNeue-Regular.ttf",
}


def main() -> None:
    cache_dir = Path.home() / ".cache" / "autoshorts-fonts"
    cache_dir.mkdir(parents=True, exist_ok=True)
    for fname, url in FONTS.items():
        dest = cache_dir / fname
        if dest.exists() and dest.stat().st_size > 10_000:
            print(f"[fonts] Cached {dest}")
            continue
        req = urllib.request.Request(url, headers={"User-Agent": "autoshorts-studio/2.0"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            dest.write_bytes(resp.read())
        print(f"[fonts] Downloaded {dest} ({dest.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
