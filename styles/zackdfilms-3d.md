# Master Style Sheet: zackdfilms-3d

## 1. Identity & Pacing Contract
- **Format:** Vertical 9:16 (`1080x1920`, `30fps`), `30s–45s` ideal runtime (strict QA window: `15s–59s`).
- **Immediate 2-Second Visual Hook:** Open mid-action on frame 0 with an immediate 3D tabletop physics setup, cutaway, or dramatic visual riddle. ZERO greetings ("Hey guys", "Did you know"), ZERO channel intros.
- **Shot Cadence:** `9–11` rapid cause-and-effect shots (`2.5s–3.8s` each). Every shot advances a physical chain reaction ("When X happens -> Y builds -> Z triggers").
- **Narration Tone:** Crisp, authoritative, urgent, hyper-clear 8th-grade science/engineering explanation (`80–110` words total, Kokoro `am_michael` or `am_adam` at `1.10x`).

## 2. Locked 3D Visual DNA (Three.js + Reference Style)
- **Backdrops:**
  - **Tabletop / Engineering / Physics Shots:** Clean bright studio sky blue gradient (`#59B8FF` → `#8ED6FF`) with soft studio ground shadows and softbox PMREM reflections.
  - **Planet / Orbital / Space Shots:** Crisp deep starfield space backdrop (`#050914` with sharp multi-scale stars).
- **True 3D Motion (Zero Static Slides):** Every shot MUST animate real Three.js 3D objects deterministically via `update(t)`:
  - Rotating magnets/planets, pulsing concentric magnetic field rings, 3D force arrows, rising meters/thermometers, animated glowing numeric stat callouts (e.g., `20,000 TIMES/SECOND`), camera orbits/dolly-ins, slow-motion impacts, sparks, and subtle camera shake.
- **Legacy 2D Fallback Suffix (if Flux-3D is ever invoked):**
```text
stylized 3D medical and mechanical cutaway animation, Blender Cycles render, bright studio sky blue backdrop, softbox lighting, subsurface scattering, crisp tactile PBR materials, shallow depth of field, vertical 9:16 composition, no text, no watermark, no labels
```

## 3. Palette & Composition Tokens
- **Studio Sky Top:** `#59B8FF`
- **Studio Sky Horizon:** `#8ED6FF`
- **Accent Primary:** `#ff3b30` (3D force arrows / heat / impact ripple)
- **Accent Secondary:** `#38bdf8` (glowing copper coil / electromagnetic field rings)
- **Text Primary:** `#ffffff` bold white sans-serif

## 4. YouTube Shorts Safe-Zone Captions
- **Caption Style:** Clean, bold **white sans-serif captions (`1–3` words per beat)** with a crisp soft dark drop shadow (`0 3px 10px rgba(0,0,0,0.85)`) and thin subtle dark stroke—**NO neon boxes or karaoke highlight rectangles**.
- **Placement:** Centered in the lower-third YouTube Shorts safe zone (`y` ~76%–82% height, clear of bottom `320px` and right `160px` on `1080x1920`).

## 5. Audio Mastering & SFX
- **Voiceover:** Kokoro TTS (`am_michael` / `am_adam` at `1.10x`), falling back cleanly to `edge-tts` (`en-US-AndrewNeural` @ `+10%`) if unavailable.
- **Procedural Cut SFX & Ambient Bed:** Subtle cut SFX (`whoosh`, `thud`, `pop`, tension rise) + low-volume procedural ambient bed ducked under narration, mastered to `-14 LUFS`.
