# Master Visual Quality Rubric (Multi-Style Benchmark)

Used by `scripts/visual_critic.mjs` (`gemini-3.5-flash-lite`) to grade every rendered shot from `1.0` to `10.0`.
**Minimum Passing Score:** `>= 8.5 / 10.0` overall per shot.

## Core Scoring Dimensions (1–10 each)

1. **Lighting & Shadows (`lighting`)**
   - `9–10`: Style-matched backdrop (`zackdfilms-3d`: bright studio sky `#3fa4f5–#8ed6ff` or crisp starfield; `mega-engineering-3d`: crisp alpine daylight vs dark subterranean magma pools; `blocky-3d-story`: vibrant Act 1 daylight / moody Act 2 lantern pools / crimson Act 3 twilight), strong key/fill/rim separation, grounded contact shadows.
   - `1–5`: Flat ambient lighting, muddy gray void, or missing shadows.

2. **PBR Material Realism (`pbr`)**
   - `9–10`: Tactile shaders (metallic speculars on steel/copper/gears, procedural wood/rock bump, clearcoat glass, glowing Voronoi magma/emissive arcs, subsurface skin or clean beveled toy-block speculars).
   - `1–5`: Flat untextured solid colors, chalky shading, or broken shaders.

3. **Prop & Character Detail (`detail`)**
   - `9–10`: Beveled edges catching rim light, layered mechanical assemblies (cranes, thermal drills, electromagnets, pitched-roof ring towns, articulated blocky characters with crisp 2D cartoon face expressions), zero clipping.
   - `1–5`: Crude un-beveled primitive boxes/cylinders or broken overlaps.

4. **Camera Framing & Motion (`camera`)**
   - `9–10`: Dynamic 9:16 vertical composition, focal hero cleanly isolated with subtle DoF, clear headroom and safe-zone margin above `y = 76%`.
   - `1–5`: Cropped hero prop or subject colliding with lower-third caption band.

5. **3D HUD & FX Polish (`hud`)**
   - `9–10`: Style-appropriate visual callouts & FX (magnetic rings, force arrows, sparks, glowing `ft` brackets, `20,000 TIMES/SECOND` 3D counters, blueprint overlays, or glowing eye slit).
   - `1–5`: Missing FX, illegible 3D callouts, or clutter.

6. **Lower-Third Caption Legibility (`captions`)** *(evaluated on final assembled pass; scored `9.0` placeholder on pre-caption raw shot stills unless geometry blocks `y = 76–82%`)*
   - `9–10`: `zackdfilms-3d` & `mega-engineering-3d`: bold white `1–3` words with soft dark drop shadow; `blocky-3d-story`: bold `1–2` word yellow-to-white (`#FFD60A` / `#FFFFFF`) with thick dark stroke + drop shadow.

## Verdict Rules
- **`PASS`**: Overall score `>= 8.5` AND no single dimension `< 7.0`.
- **`RETRY_TIER1`**: Overall score `6.0–8.4` fixable in Blender (`bpy`) shaders, lighting, bevels, or camera framing.
- **`ESCALATE_TIER2`**: Overall score `< 6.0` OR complex photorealistic/organic shot requiring **Google Flow / Veo** escalation (`scripts/escalate_to_flow.mjs`).
