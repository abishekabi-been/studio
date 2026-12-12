# Master Visual Quality Rubric (`@zackdfilms` Standard)

Used by `scripts/visual_critic.mjs` (`gemini-3.5-flash-lite`) to grade every rendered shot from `1.0` to `10.0`.
**Minimum Passing Score:** `>= 8.5 / 10.0` overall per shot.

## Scoring Dimensions (1–10 each, weighted equally)

1. **Lighting & Shadows (`lighting`)**
   - `9–10`: Crisp studio sky blue gradient (`#59B8FF` → `#8ED6FF`) or deep starfield space backdrop; clear 3-point key/fill/rim separation; soft grounded contact shadows; zero washed-out/flat illumination.
   - `6–8`: Correct backdrop palette but weak rim separation or harsh/missing contact shadows.
   - `1–5`: Flat ambient lighting, blown-out highlights, muddy dark gray void, or missing shadows.

2. **PBR Material Realism (`pbr`)**
   - `9–10`: Tactile physical materials (brushed/cast iron metallic speculars, wood grain bump, glossy clearcoat ceramic glass, subsurface skin/organic warmth, glowing copper coils).
   - `6–8`: Recognizable colors/metalness but overly uniform plastic/smooth roughness.
   - `1–5`: Flat untextured solid colors, chalky shading, or broken shaders.

3. **Prop & Character Detail (`detail`)**
   - `9–10`: Beveled edges catching rim highlights, readable silhouettes, multi-part layered mechanical assemblies, expressive stylized characters with zero clipping/floating defects.
   - `6–8`: Clean recognizable props/characters with minor primitive shapes or stiff framing.
   - `1–5`: Crude un-beveled primitive boxes/cylinders, intersecting meshes, or unrecognizable blobs.

4. **Camera Framing & Motion (`camera`)**
   - `9–10`: Dynamic 9:16 vertical composition, focal hero cleanly isolated with subtle DoF, clear headroom and safe-zone margin above `y = 76%`.
   - `6–8`: Subject readable but slightly centered-low or static framing.
   - `1–5`: Cropped hero prop, awkward edge tangents, or subject colliding with lower-third caption band.

5. **3D HUD & FX Polish (`hud`)**
   - `9–10`: Clean glowing volumetric/additive effects (magnetic field rings, 3D force arrows, sparks, thermal glow, crisp glowing 3D counter displays like `20,000 TIMES/SECOND`).
   - `6–8`: Effects visible but slightly small, dim, or cluttered.
   - `1–5`: Missing FX, illegible 3D callouts, or visual noise.

6. **Lower-Third Caption Legibility (`captions`)** *(evaluated on final assembled pass; scored `9.0` placeholder on pre-caption raw shot stills unless background blocks safe zone)*
   - `9–10`: Clean bold white sans-serif `1–3` words per beat, soft dark drop shadow + thin stroke, centered in lower-third safe zone (`y ~76–82%`, clear of bottom `320px` and right `160px`), zero neon boxes.

## Verdict Rules
- **`PASS`**: Overall score `>= 8.5` AND no single dimension `< 7.0`.
- **`RETRY_TIER1`**: Overall score `6.0–8.4` where lighting, camera framing, bevels, shader roughness, or scale can be fixed cleanly in Blender (`bpy`) / Three.js code.
- **`ESCALATE_TIER2`**: Overall score `< 6.0` OR shot requires complex organic/humanoid/liquid/photorealistic detail beyond procedural Tier 1 geometry—triggers `scripts/escalate_to_flow.mjs` to generate a ready-to-paste **Google Flow / Veo** prompt.
