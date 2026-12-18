"""
Roblox-Style 3D Narrative Benchmark Episode (`episodes/roblox-silo-test/blender_shots.py`)
Calibrated to `Video-93191.mp4` (~45-55s, 9 shots):
  - `silo_industrial` -> `wasteland_gray` -> `airlock_bloom` -> `valley_daylight`
  - WordTimeline.W() locked transparent face decal swaps & monitor flicker
  - Skia-rendered signage (`DON'T ASK`, `TOP LEVEL 1`, `NO EXIT`, `OXYGEN`, dual monitors)
  - Crimson-haired goggled hero in varsity jacket, clear glass hazmat visor, lush wildflower valley + birds + trees, multi-silo cutaway
"""

import math
import sys
from pathlib import Path
import bpy
import studio_core as sc
import blocky_kit as bk

REPO_ROOT = Path(__file__).resolve().parents[2]
EP_DIR = Path(__file__).resolve().parent
if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))
import skia_props  # noqa: E402
from word_timeline import WordTimeline  # noqa: E402


def _load_timeline():
    words_p = EP_DIR / "audio" / "vo.words.json"
    script_p = EP_DIR / "script.json"
    if words_p.exists():
        return WordTimeline(words_p, script_p)
    return None


def _word_frame(wt, line_idx, word, n_frames, fps, fallback_frac=0.45):
    if wt is not None:
        shot_start = wt.L(line_idx, 0.0)
        f = wt.frame_for_word(line_idx, word, fps=fps, shot_start=shot_start)
        return max(2, min(n_frames - 2, f))
    return max(2, min(n_frames - 2, round(n_frames * fallback_frac)))


def _key(obj, frame, loc=None, rot=None, scale=None):
    if loc is not None:
        obj.location = loc
        obj.keyframe_insert(data_path="location", frame=frame)
    if rot is not None:
        obj.rotation_euler = rot
        obj.keyframe_insert(data_path="rotation_euler", frame=frame)
    if scale is not None:
        obj.scale = scale
        obj.keyframe_insert(data_path="scale", frame=frame)


def _cam_sweep(cam, tgt, n_frames, p0, p1, l0, l1):
    for f, u in ((1, 0.0), (n_frames, 1.0)):
        _key(cam, f, loc=(p0[0] + (p1[0] - p0[0]) * u, p0[1] + (p1[1] - p0[1]) * u, p0[2] + (p1[2] - p0[2]) * u))
        _key(tgt, f, loc=(l0[0] + (l1[0] - l0[0]) * u, l0[1] + (l1[1] - l0[1]) * u, l0[2] + (l1[2] - l0[2]) * u))


def _add_plaque_plane(name, text, loc, rot_deg=(90, 0, 0), scale=(1.1, 0.55, 1.0), bg="#18181b", fg="#ffd60a", border="#ff3b30"):
    img_path = skia_props.render_plaque(text, Path(bpy.app.tempdir or "/tmp") / f"{name}.png", bg_hex=bg, fg_hex=fg, border_hex=border)
    bpy.ops.mesh.primitive_plane_add(size=0.65, location=loc, rotation=tuple(math.radians(a) for a in rot_deg))
    pl = bpy.context.active_object
    pl.name = name
    pl.scale = scale
    pl.data.materials.append(bk._make_image_material(f"MAT_{name}", img_path, emission_strength=0.45))
    return pl


def shot_01(scene, n_frames, fps):
    """Wide underground steel silo corridor with curved overhead arches, pipes, citizens & DON'T ASK signage."""
    sc.setup_silo_lighting(scene, "silo_industrial", (0, 1.5, 1.6))
    mat_steel = sc.make_pbr_material("MAT_SiloWall", base_color=(0.15, 0.18, 0.22, 1.0), metallic=0.82, roughness=0.42, bump_strength=0.08)
    mat_floor = sc.make_pbr_material("MAT_SiloFloor", base_color=(0.12, 0.14, 0.17, 1.0), metallic=0.75, roughness=0.38)
    mat_pipe = sc.make_pbr_material("MAT_SiloPipe", base_color=(0.24, 0.27, 0.32, 1.0), metallic=0.88, roughness=0.32)
    mat_bulb = sc.make_pbr_material("MAT_TungstenBulb", base_color=(1.0, 0.84, 0.52, 1.0), emission_color=(1.0, 0.78, 0.42, 1.0), emission_strength=6.5)

    sc.add_studio_floor(scene, 0.0, color=(0.12, 0.14, 0.17, 1.0))
    for sx in (-2.4, 2.4):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx, 2.0, 2.2))
        wall = bpy.context.active_object
        wall.scale = (0.35, 11.0, 4.8)
        wall.data.materials.append(mat_steel)

        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx * 0.72, 2.0, 2.35))
        balc = bpy.context.active_object
        balc.scale = (0.95, 10.5, 0.16)
        sc.add_bevel_smooth(balc, 0.015, 2)
        balc.data.materials.append(mat_floor)

        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx * 0.54, 2.0, 2.75))
        rail = bpy.context.active_object
        rail.scale = (0.06, 10.5, 0.08)
        rail.data.materials.append(mat_steel)

    # Overhead curved structural steel arches + air ducts + warm tungsten lamps
    for ay in (-0.8, 1.2, 3.2, 5.2):
        bpy.ops.mesh.primitive_torus_add(major_radius=2.55, minor_radius=0.11, major_segments=24, minor_segments=8, location=(0, ay, 2.55), rotation=(math.radians(90), 0, 0))
        arch = bpy.context.active_object
        arch.data.materials.append(mat_steel)

    for px in (-0.95, 0.95):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.18, depth=11.0, vertices=16, location=(px, 2.0, 4.05), rotation=(math.radians(90), 0, 0))
        bpy.context.active_object.data.materials.append(mat_pipe)

    for ly in (-0.8, 1.8, 4.4):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.20, depth=0.12, vertices=16, location=(0, ly, 3.90))
        bpy.context.active_object.data.materials.append(mat_bulb)

    _add_plaque_plane("Plaque_TopLevel", "TOP LEVEL 1", (0, 5.2, 3.05), scale=(1.5, 0.7, 1.0), bg="#101820", fg="#ffffff", border="#38bdf8")
    _add_plaque_plane("Plaque_DontAsk_L", "DON'T ASK", (-2.18, 1.1, 1.55), rot_deg=(90, 0, -90), scale=(1.1, 0.55, 1.0))
    _add_plaque_plane("Plaque_DontAsk_R", "DON'T ASK", (2.18, 2.4, 1.55), rot_deg=(90, 0, 90), scale=(1.1, 0.55, 1.0))

    noah = bk.make_roblox_character("Noah01", expression="worried", with_goggles=True, loc=(0.0, 0.2, 0.0))
    c2 = bk.make_roblox_character("Guard01", outfit_color=(0.14, 0.18, 0.24, 1.0), sleeve_color=(0.14, 0.18, 0.24, 1.0), hair_style="cap", expression="neutral", loc=(-1.45, 2.2, 2.43))
    c2["root"].rotation_euler = (0, 0, -0.5)
    c3 = bk.make_roblox_character("Tech01", outfit_color=(0.86, 0.44, 0.08, 1.0), sleeve_color=(0.86, 0.44, 0.08, 1.0), hair_color=(0.18, 0.12, 0.08, 1.0), expression="neutral", loc=(1.40, 2.8, 2.43))
    c3["root"].rotation_euler = (0, 0, 0.5)
    for f in (1, n_frames):
        _key(noah["root"], f, loc=(0.0, 0.2 if f == 1 else 1.4, 0.0))

    cam, tgt = sc.setup_camera_dof(scene, "CAM_01", (0.0, -4.6, 1.75), (0, 1.8, 1.55), lens=32, fstop=3.5)
    _cam_sweep(cam, tgt, n_frames, (0.0, -4.6, 1.75), (0.0, -3.5, 1.65), (0, 1.8, 1.55), (0, 2.5, 1.55))


def shot_02(scene, n_frames, fps):
    """Close-up of Noah looking worried at bolted NO EXIT circular vault door."""
    sc.setup_silo_lighting(scene, "silo_industrial", (0, 0.5, 1.3))
    sc.add_studio_floor(scene, 0.0, color=(0.13, 0.15, 0.18, 1.0))
    bk.build_silo_vault_door(loc=(0.65, 1.8, 0.0), open_fraction=0.0)
    noah = bk.make_roblox_character("Noah02", hair_style="spiky", expression="worried", with_goggles=True, loc=(-0.55, -0.35, 0.0))
    noah["root"].rotation_euler = (0, 0, -0.35)
    for f in (1, n_frames):
        _key(noah["head"], f, rot=(0.05, 0, -0.15 if f == 1 else 0.18))
    cam, tgt = sc.setup_camera_dof(scene, "CAM_02", (-0.85, -3.2, 1.45), (-0.15, 0.45, 1.38), lens=40, fstop=2.8)
    _cam_sweep(cam, tgt, n_frames, (-0.85, -3.2, 1.45), (-0.45, -2.7, 1.48), (-0.15, 0.45, 1.38), (0.10, 0.85, 1.40))


def shot_03(scene, n_frames, fps):
    """Heavy circular steel vault door close-up with rotating spoked red valve & pulsing alarm beacon."""
    sc.setup_silo_lighting(scene, "silo_industrial", (0, 0, 1.35))
    sc.add_studio_floor(scene, 0.0, color=(0.11, 0.13, 0.16, 1.0))
    _, _, wheel = bk.build_silo_vault_door(loc=(0, 0.2, 0.0), open_fraction=0.0)

    mat_b = bpy.data.materials.get("MAT_VaultBeacon")
    for f in range(1, n_frames + 1):
        t = f / max(1, fps)
        _key(wheel, f, rot=(math.radians(90), t * 2.8, 0))
        if mat_b and mat_b.use_nodes:
            bsdf = next((n for n in mat_b.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf and "Emission Strength" in bsdf.inputs:
                bsdf.inputs["Emission Strength"].default_value = 2.0 + 7.5 * (0.5 + 0.5 * math.sin(t * 10.0))
                bsdf.inputs["Emission Strength"].keyframe_insert(data_path="default_value", frame=f)

    cam, tgt = sc.setup_camera_dof(scene, "CAM_03", (-0.35, -3.55, 1.50), (0, 0.1, 1.45), lens=36, fstop=3.2)
    _cam_sweep(cam, tgt, n_frames, (-0.35, -3.55, 1.50), (0.30, -2.95, 1.60), (0, 0.1, 1.45), (0, 0.1, 1.48))


def shot_04(scene, n_frames, fps):
    """Control room reveal with colorful side cable bundles & dual glowing Skia monitors."""
    sc.setup_silo_lighting(scene, "wasteland_gray", (0, 0.1, 1.25))
    sc.add_studio_floor(scene, 0.0, color=(0.12, 0.14, 0.17, 1.0))
    bk.build_control_room(loc=(0, 0.2, 0.0))

    wt = _load_timeline()
    flicker_f = _word_frame(wt, 3, "flickered", n_frames, fps, fallback_frac=0.5)
    mon_b_mat = bpy.data.materials.get("MAT_Mon_0.56")
    if mon_b_mat and mon_b_mat.use_nodes:
        bsdf = next((n for n in mon_b_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf and "Emission Strength" in bsdf.inputs:
            for f, val in ((1, 0.35), (max(1, flicker_f - 2), 0.35), (flicker_f, 3.2), (flicker_f + 3, 2.2), (n_frames, 2.4)):
                bsdf.inputs["Emission Strength"].default_value = val
                bsdf.inputs["Emission Strength"].keyframe_insert(data_path="default_value", frame=f)

    cam, tgt = sc.setup_camera_dof(scene, "CAM_04", (-0.25, -3.3, 1.55), (0, 0.25, 1.25), lens=34, fstop=3.0)
    _cam_sweep(cam, tgt, n_frames, (-0.25, -3.3, 1.55), (0.20, -2.65, 1.42), (0, 0.25, 1.25), (0.35, 0.25, 1.22))


def shot_05(scene, n_frames, fps):
    """Shocked reaction close-up with WordTimeline-synced worried -> shocked_O transparent face swap."""
    sc.setup_silo_lighting(scene, "silo_industrial", (0, 0, 1.45))
    sc.add_studio_floor(scene, 0.0, color=(0.12, 0.14, 0.17, 1.0))
    noah = bk.make_roblox_character("Noah05", hair_style="spiky", expression="worried", with_goggles=True, loc=(0, 0, 0))

    # Overlay transparent shocked_O decal swapped at exact spoken word ("gasped")
    bpy.ops.mesh.primitive_plane_add(size=0.30, location=(0, -0.224, -0.01), rotation=(math.radians(90), 0, 0))
    shock_face = bpy.context.active_object
    shock_face.data.materials.append(bk._make_face_material("MAT_ShockedSwap", "shocked_O", transparent_bg=True))
    shock_face.parent = noah["head"]

    wt = _load_timeline()
    swap_f = _word_frame(wt, 4, "gasped", n_frames, fps, fallback_frac=0.35)

    for f, vis in ((1, False), (max(1, swap_f - 1), False), (swap_f, True), (n_frames, True)):
        shock_face.hide_render = not vis
        shock_face.keyframe_insert(data_path="hide_render", frame=f)
        _key(shock_face, f, scale=(1, 1, 1) if vis else (0.001, 0.001, 0.001))
        noah["face"].hide_render = vis
        noah["face"].keyframe_insert(data_path="hide_render", frame=f)

    for f, ang in ((1, 0.0), (max(1, swap_f - 1), 0.0), (min(n_frames, swap_f + 4), -0.95), (n_frames, -0.85)):
        _key(noah["arms"][0], f, rot=(ang, 0, 0.25))
        _key(noah["arms"][1], f, rot=(ang, 0, -0.25))

    cam, tgt = sc.setup_camera_dof(scene, "CAM_05", (0.18, -2.05, 1.52), (0, -0.1, 1.44), lens=46, fstop=2.6)
    _cam_sweep(cam, tgt, n_frames, (0.18, -2.05, 1.52), (-0.12, -1.65, 1.48), (0, -0.1, 1.44), (0, -0.1, 1.45))


def shot_06(scene, n_frames, fps):
    """Symmetrical industrial bay corridor of white hazmat suits with OXYGEN tanks & clear glass helmets."""
    sc.setup_silo_lighting(scene, "silo_industrial", (0, 2.0, 1.25))
    mat_floor = sc.make_pbr_material("MAT_BayFloor", base_color=(0.18, 0.21, 0.25, 1.0), metallic=0.65, roughness=0.34)
    mat_bulb = sc.make_pbr_material("MAT_BayBulb", base_color=(1.0, 0.88, 0.65, 1.0), emission_color=(1.0, 0.84, 0.55, 1.0), emission_strength=6.0)
    sc.add_studio_floor(scene, 0.0, color=(0.18, 0.21, 0.25, 1.0))
    for sx in (-2.0, 2.0):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx, 2.2, 1.8))
        w = bpy.context.active_object
        w.scale = (0.25, 10.0, 3.8)
        w.data.materials.append(mat_floor)

    for ly in (0.0, 2.0, 4.0):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.18, depth=0.10, vertices=16, location=(0, ly, 3.4))
        bpy.context.active_object.data.materials.append(mat_bulb)

    for row, ry in enumerate((0.4, 1.9, 3.4)):
        for side, rx in (("L", -1.15), ("R", 1.15)):
            suit = bk.make_roblox_character(
                f"Haz_{row}_{side}",
                outfit_color=(0.94, 0.95, 0.98, 1.0),
                sleeve_color=(0.94, 0.95, 0.98, 1.0),
                pants_color=(0.88, 0.90, 0.94, 1.0),
                hair_style="hazmat",
                expression="neutral",
                with_oxygen_pack=True,
                loc=(rx, ry, 0.0),
            )
            suit["root"].rotation_euler = (0, 0, math.radians(-90 if rx < 0 else 90))

    noah = bk.make_roblox_character("Noah06", hair_style="spiky", expression="determined", with_goggles=True, loc=(0, -0.5, 0.0))
    noah["root"].rotation_euler = (0, 0, math.radians(180))
    for f in (1, n_frames):
        _key(noah["root"], f, loc=(0, -0.5 if f == 1 else 2.2, 0.0))

    cam, tgt = sc.setup_camera_dof(scene, "CAM_06", (0.0, -3.5, 1.65), (0, 2.0, 1.25), lens=32, fstop=3.4)
    _cam_sweep(cam, tgt, n_frames, (0.0, -3.5, 1.65), (0.0, -2.0, 1.55), (0, 2.0, 1.25), (0, 3.0, 1.25))


def shot_07(scene, n_frames, fps):
    """Heavy airlock cracking open inside dark bulkhead into warm golden airlock_bloom light."""
    sc.setup_silo_lighting(scene, "airlock_bloom", (0, 1.2, 1.35))
    sc.add_studio_floor(scene, 0.0, color=(0.12, 0.13, 0.16, 1.0))

    mat_wall = sc.make_pbr_material("MAT_AirlockWall", base_color=(0.12, 0.14, 0.17, 1.0), metallic=0.82, roughness=0.45)
    for sx in (-2.4, 2.4):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx, 1.5, 1.8))
        w = bpy.context.active_object
        w.scale = (2.2, 0.35, 3.8)
        w.data.materials.append(mat_wall)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 1.5, 3.35))
    lintel = bpy.context.active_object
    lintel.scale = (6.8, 0.35, 1.4)
    lintel.data.materials.append(mat_wall)

    mat_portal = sc.make_pbr_material("MAT_AirlockGold", base_color=(1.0, 0.86, 0.48, 1.0), emission_color=(1.0, 0.78, 0.36, 1.0), emission_strength=4.2)
    bpy.ops.mesh.primitive_plane_add(size=3.2, location=(0, 2.3, 1.35), rotation=(math.radians(90), 0, 0))
    bpy.context.active_object.data.materials.append(mat_portal)

    _, door, wheel = bk.build_silo_vault_door(loc=(0, 1.5, 0.0), open_fraction=0.0)
    noah = bk.make_roblox_character(
        "Noah07",
        outfit_color=(0.94, 0.95, 0.98, 1.0),
        sleeve_color=(0.94, 0.95, 0.98, 1.0),
        pants_color=(0.88, 0.90, 0.94, 1.0),
        hair_style="hazmat",
        with_oxygen_pack=True,
        loc=(0, -0.6, 0.0),
    )
    noah["root"].rotation_euler = (0, 0, math.radians(180))
    for f in (1, n_frames):
        dx = 0.0 if f == 1 else 1.45
        _key(door, f, loc=(dx, 0, 1.25))
        _key(wheel, f, loc=(dx, -0.15, 1.25))
        _key(noah["root"], f, loc=(0, -0.6 if f == 1 else 0.75, 0.0))

    cam, tgt = sc.setup_camera_dof(scene, "CAM_07", (0.25, -3.6, 1.55), (0, 1.2, 1.35), lens=34, fstop=2.8)
    _cam_sweep(cam, tgt, n_frames, (0.25, -3.6, 1.55), (0.0, -2.5, 1.48), (0, 1.2, 1.35), (0, 1.8, 1.40))


def shot_08(scene, n_frames, fps):
    """Hero exterior reveal on sunlit green wildflower hills, dirt path, trees, bunker hatch, and flying birds."""
    sc.setup_silo_lighting(scene, "valley_daylight", (0, 0, 1.2))
    bk.build_valley_hills(loc=(0, 0, -0.15), cutaway_cap=False)

    mat_cloud = sc.make_pbr_material("MAT_Cloud", base_color=(0.98, 0.99, 1.0, 1.0), roughness=0.75)
    for cx, cy, cz in ((-3.2, 8.5, 4.4), (2.8, 9.2, 5.0), (0.2, 9.8, 5.2)):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.85, segments=16, ring_count=12, location=(cx, cy, cz))
        c = bpy.context.active_object
        c.scale = (1.9, 0.9, 0.7)
        c.data.materials.append(mat_cloud)

    noah = bk.make_roblox_character(
        "Noah08",
        outfit_color=(0.94, 0.95, 0.98, 1.0),
        sleeve_color=(0.94, 0.95, 0.98, 1.0),
        pants_color=(0.88, 0.90, 0.94, 1.0),
        hair_style="hazmat",
        expression="smile",
        with_oxygen_pack=True,
        loc=(0, 0, 0.15),
    )
    cam, tgt = sc.setup_camera_dof(scene, "CAM_08", (-1.1, -4.1, 1.70), (0, 0.5, 1.30), lens=32, fstop=3.8)
    _cam_sweep(cam, tgt, n_frames, (-1.1, -4.1, 1.70), (0.9, -3.5, 1.85), (0, 0.5, 1.30), (0, 0.8, 1.36))


def shot_09(scene, n_frames, fps):
    """Final zoom-out cutaway revealing a grid of lit underground silos embedded inside dark soil beneath lush hills & sky."""
    sc.setup_silo_lighting(scene, "valley_daylight", (0, 0, 1.65))
    mat_earth = sc.make_pbr_material("MAT_UndergroundSoil", base_color=(0.11, 0.08, 0.06, 1.0), roughness=0.92, bump_strength=0.30)
    mat_strata = sc.make_pbr_material("MAT_EarthStrata", base_color=(0.07, 0.055, 0.045, 1.0), roughness=0.94, bump_strength=0.25)
    mat_hatch = sc.make_pbr_material("MAT_SurfaceHatch", base_color=(0.24, 0.27, 0.31, 1.0), metallic=0.82, roughness=0.38)

    # Full deep subterranean earth cutaway slab spanning cleanly from deep underground (-2.5) to surface (2.75)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 1.35, 0.12))
    backing = bpy.context.active_object
    backing.scale = (16.0, 1.6, 5.25)
    backing.data.materials.append(mat_earth)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0.55, -0.85))
    bedrock = bpy.context.active_object
    bedrock.scale = (16.0, 2.2, 1.7)
    bedrock.data.materials.append(mat_strata)

    bk.make_silo_cutaway_grid(cols=3, floors=5, loc=(0, 0.05, 0.0))
    bk.build_valley_hills(loc=(0, 0.9, 2.75), cutaway_cap=True)
    for hx in (-1.45, 0.0, 1.45):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.48, depth=0.32, vertices=20, location=(hx, 0.35, 3.12))
        cap = bpy.context.active_object
        cap.data.materials.append(mat_hatch)
    bk.build_stylized_tree((-2.6, 0.8, 3.12), scale_f=0.95)
    bk.build_stylized_tree((2.6, 0.9, 3.12), scale_f=1.05)

    cam, tgt = sc.setup_camera_dof(scene, "CAM_09", (0.0, -6.5, 2.35), (0, 0.2, 2.05), lens=32, fstop=4.2)
    _cam_sweep(cam, tgt, n_frames, (0.0, -6.5, 2.35), (0.0, -9.8, 2.15), (0, 0.2, 2.05), (0, 0.2, 1.75))


SHOT_BUILDERS = [shot_01, shot_02, shot_03, shot_04, shot_05, shot_06, shot_07, shot_08, shot_09]
