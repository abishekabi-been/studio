# Master Style Sheet: roblox-3d-story

Calibrated directly against the `Video-93191.mp4` Roblox Silo 3D narrative benchmark.

## 1. Identity & Pacing Contract
- **Format:** Vertical 9:16 (`1080x1920`, `30fps`), `45s–55s` benchmark (supports up to `178s` Shorts narratives).
- **Tone:** Suspenseful first-person/omniscient dystopian reveal pacing through atmospheric underground confinement into blinding airlock escape and sunlit valley reveal. Tight `4.0s–6.5s` beats with word-locked visual cues (`WordTimeline.W()`).

## 2. Locked Visual DNA (Calibrated to `Video-93191.mp4`)
- **Characters (`make_roblox_character`):**
  - Smooth capped cylinder heads, beveled blocky torsos/arms/legs, layered hair & props (spiky hair, goggles, peaked guard cap, glass-bubble hazmat helmet + `OXYGEN` backpack).
  - Glossy plastic skin/gear vs. matte fabric outfit PBR contrast.
  - Crisp 2D cartoon face expression decals (`neutral`, `smile`, `shocked_O`, `frown`, `worried`) swapped cleanly on exact spoken words via `scripts/word_timeline.py`.
- **Sets & Skia-Rendered Prop Textures:**
  - Underground steel silo corridors with curved industrial balconies and `DON'T ASK` Skia wall posters.
  - Circular heavy steel vault door (`build_silo_vault_door`) with rotating red valve wheel, blinking red alarm beacon, and `NO EXIT` / `TOP LEVEL 1` Skia plaques.
  - Dual-monitor control room (`build_control_room`) with hanging ceiling cables and glowing Skia screens: Monitor A showing desaturated gray dead wasteland vs. Monitor B flickering to lush sunlit green valley hills.
  - Symmetrical white hazmat suit corridor (`OXYGEN` labeled tanks + glass bubble helmets).
  - Airlock exit cracking open into blinding warm golden `airlock_bloom` light.
  - Sunlit wildflower valley hills (`build_valley_hills`) under blue sky + final zoom-out multi-silo underground cross-section cutaway (`make_silo_cutaway_grid`).
- **4-Stage Lighting Progression (`setup_silo_lighting`):**
  - `silo_industrial` -> `wasteland_gray` -> `airlock_bloom` -> `valley_daylight`.

## 3. Captions & Audio
- **Lower-Third Captions:** Single-word (`1` word per beat) bold **lowercase white** sans-serif text (`#FFFFFF`) with thick dark outline (`~4px`) and subtle drop shadow centered at `~78%` vertical height, synced 1:1 to Faster-Whisper word timestamps.
- **Audio:** Kokoro narration (`1.10x`), mechanical door/alarm/airlock `thud`/`whoosh`/`pop`/`rise` SFX, and a ducked subterranean-to-airy ambient bed mastered to `-14 LUFS`.
