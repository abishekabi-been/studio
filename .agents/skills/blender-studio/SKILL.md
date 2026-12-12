---
name: blender-studio
description: Headless Blender 4.x (`bpy`) procedural 3D studio animation workflow distilled from open-source MIT skills (`arjun988/blender-skills`). Configures AgX color management, 3-point softbox area lighting, procedural Principled BSDF PBR shaders, beveled geometry, and tracked camera depth-of-field for Linux CI rendering (`ubuntu-latest`).
---

# Headless Blender Studio (`engines/blender-studio/`)

## Core Rendering & Color Management Rules
- **Engine:** `CYCLES` CPU with `use_adaptive_sampling = True`, `use_denoising = True`, `denoiser = 'OPENIMAGEDENOISE'`, `AgX` view transform (`AgX - Medium High Contrast`).
- **3-Point Area Lighting Rig (`COL_Lights`):**
  - `LGT_Key_Main`: Warm studio area light (`45°` above, `30°` side, `size >= 2.5`)
  - `LGT_Fill_Soft`: Cool-neutral fill opposite key (`1/3` energy, `size >= 4.0`)
  - `LGT_Rim_Back`: Bright edge-separation rim light behind hero (`TRACK_TO` `EMPTY_LightTarget`)
- **World Backdrop:**
  - `studio-sky`: Procedural gradient dome (`#59B8FF` → `#8ED6FF`) with subtle studio floor shadow catcher.
  - `space`: Deep dark cosmos (`#050914`) with Voronoi procedural starfield.
- **Procedural PBR Materials (`MAT_`):**
  - Always use `ShaderNodeBsdfPrincipled` driven by `ShaderNodeTexNoise` + `ShaderNodeMapRange` (roughness micro-variation) + `ShaderNodeBump` (surface relief).
  - Never use flat untextured colors; add `Bevel` (`segments=3`, `limit_method='ANGLE'`) + `shade_smooth()` on every hard-surface prop.
- **Camera & DoF:**
  - Track `CAM_Shot` to `EMPTY_CamTarget` (`TRACK_TO` `TRACK_NEGATIVE_Z`, `UP_Y`), focal length `35–55mm` for vertical `9:16`, shallow f-stop (`2.8–4.5`) focused on `EMPTY_CamTarget`.
