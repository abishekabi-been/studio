# Master Style Sheet: crimson-noir

## 1. Identity & Pacing Contract
- **Format:** Vertical 9:16 (`1080x1920`, `30fps`), `28s–52s` total runtime (strict QA window: `15s–59s`).
- **Immediate 2-Second Visual Hook:** Open immediately with a high-contrast crimson-lit forensic diagram or stark kinetic headline. ZERO greetings, ZERO preamble.
- **Shot Cadence:** `10–12` sharp forensic/investigative beats (`2.5s–3.5s` each) linking hidden mechanism -> failure point -> consequence.
- **Narration Tone:** Tense, deadpan, high-stakes documentary clarity. Crisp active-voice sentences (`7–13` words per shot).

## 2. Locked 3D Visual Style Suffix
```text
dark noir forensic 3D cutaway diagram, obsidian black background, dramatic crimson rim lighting, glowing neon red X-ray highlights, metallic wireframe overlays, volumetric smoke accents, sleek minimalist studio render, vertical 9:16 framing, no text, no watermark, no UI
```

## 3. Palette & Composition Tokens
- **Background:** `#060608` (obsidian void)
- **Accent Primary:** `#e11d48` (crimson neon)
- **Accent Secondary:** `#f8fafc` (stark bone white)
- **Text Primary:** `#ffffff` with `#991b1b` / `#000000` high-contrast shadow
- **Vignette:** Deep noir radial vignette (`rgba(0, 0, 0, 0.72)`) with faint scanline grid

## 4. Camera Motion & Cut Rules
- **Continuous 2.5D Camera Motion:** Smooth relentless drift or sharp snap-zoom on every beat.
- **Allowed `cameraMove` values:** `zoom-in`, `zoom-out`, `pan-left`, `pan-right`, `impact-shake`.

## 5. YouTube Shorts Safe-Zone Captions
- **Caption Box Region:** Strictly inside safe zone (clear of top `220px`, bottom `320px`, right `160px`, left `80px`).
- **Word-Pop Style:** High-contrast bold uppercase words (`1–3` at a time), active word highlighted in `#ff2e4c` crimson glow over `#060608` pill/stroke.

## 6. Procedural Cut SFX
- **Allowed `sfx` cues:** `whoosh`, `thud`, `pop` (favor `thud` on dark reveals and `whoosh` on rapid dossier cuts).
- **Mixing:** Clean transient hits tucked beneath voiceover, final master normalized to `-14 LUFS`.
