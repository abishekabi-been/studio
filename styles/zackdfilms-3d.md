# Master Style Sheet: zackdfilms-3d

## 1. Identity & Pacing Contract
- **Format:** Vertical 9:16 (`1080x1920`, `30fps`), `28s–52s` total runtime (strict QA window: `15s–59s`).
- **Immediate 2-Second Visual Hook:** Open mid-action on frame 0 with a dramatic anatomical/mechanical cutaway or extreme close-up. ZERO greetings ("Hey guys", "Did you know"), ZERO channel intros, ZERO filler.
- **Shot Cadence:** `10–12` rapid cause-and-effect shots, each `2.5s–3.5s` long. Every shot advances a physical chain reaction ("When X happens -> Y compresses -> Z triggers").
- **Narration Tone:** Crisp, authoritative, urgent, hyper-clear 8th-grade science/engineering explanation. Short punchy clauses (`7–13` words per shot, `~105–135` words total).

## 2. Locked 3D Visual Style Suffix
```text
stylized 3D medical and mechanical cutaway animation, Blender Cycles render, Octane studio softbox lighting, subsurface scattering, clean anatomical cross-section, subtle rim light, crisp tactile PBR materials, shallow depth of field, high contrast dark slate background, vertical 9:16 composition, no text, no watermark, no labels
```

## 3. Palette & Composition Tokens
- **Background:** `#0b0f17` (deep studio slate)
- **Accent Primary:** `#ff3b30` (surgical crimson alert highlight)
- **Accent Secondary:** `#ffd60a` (high-visibility caption highlight)
- **Text Primary:** `#ffffff` with `#000000` heavy stroke + drop shadow
- **Vignette:** Subtle dark edge vignette (`rgba(5, 8, 14, 0.55)`) to lock focus center-frame

## 4. Camera Motion & Cut Rules
- **Continuous 2.5D Camera Motion:** Every shot MUST have smooth continuous movement—never a static still.
- **Allowed `cameraMove` values:**
  - `zoom-in` — slow push-in (`1.00 -> 1.14`) for rising tension or microscopic reveal
  - `zoom-out` — pull-back reveal (`1.15 -> 1.02`) to show wider system context
  - `pan-left` — horizontal slide (`+4% -> -4%` X at `1.10` scale) across cross-section
  - `pan-right` — horizontal slide (`-4% -> +4%` X at `1.10` scale) following flow/motion
  - `impact-shake` — rapid micro-jolt (`±12px` decay over first `0.45s`) + zoom punch (`1.18 -> 1.06`) for impacts, ruptures, or triggers

## 5. YouTube Shorts Safe-Zone Captions
- **Caption Box Region:** Strictly centered inside safe zone:
  - Clear of **top 220px** (status bar / search / tabs)
  - Clear of **bottom 320px** (channel title, caption description, audio pill)
  - Clear of **right 160px** (like, comment, share, remix buttons)
  - Clear of **left 80px** (horizontal breathing room)
- **Word-Pop Style:** Display `1–3` words per pop synced to Whisper word timestamps; active word scales (`1.12x`) in `#ffd60a` with bold uppercase condensed sans-serif typography, `#000000` outline, and crisp drop shadow.

## 6. Procedural Cut SFX
- **Allowed `sfx` cues:** `whoosh` (fast spatial transition), `thud` (heavy mechanical/internal impact), `pop` (microscopic trigger or sudden expansion).
- **Mixing:** Subtle transient accents (`-14 dB` to `-18 dB` under voiceover), final master normalized to `-14 LUFS`.
