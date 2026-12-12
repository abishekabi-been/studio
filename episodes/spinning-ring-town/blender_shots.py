"""
Blocky 3D Story Benchmark Episode (`episodes/spinning-ring-town/blender_shots.py`)
Showcases all 3 lighting acts (`act1_daylight`, `act2_underground`, `act3_climax`),
blocky characters with Pillow expression textures, rotating rings, gears, and blueprint table.
"""

import math
import bpy
import studio_core as sc
import blocky_kit as bk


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


def _build_town_rings():
    r1 = bk.build_rotating_ring("Ring1", 1.1, 1.75, 0.32, 0.0, 8)
    r2 = bk.build_rotating_ring("Ring2", 1.95, 2.7, 0.32, 0.0, 14)
    r3 = bk.build_rotating_ring("Ring3", 2.9, 3.7, 0.32, 0.0, 20)
    return r1, r2, r3


def shot_01(scene, n_frames, fps):
    sc.setup_3act_lighting(scene, "act1_daylight", (0, 0, 1.4))
    sc.add_studio_floor(scene, -0.2, color=(0.24, 0.56, 0.26, 1.0))
    bk.build_central_monolith((0, 0, 0), height=5.2)
    r1, r2, r3 = _build_town_rings()
    for f in (1, n_frames):
        u = 0.0 if f == 1 else 1.0
        _key(r1, f, rot=(0, 0, u * 0.6))
        _key(r2, f, rot=(0, 0, -u * 0.4))
        _key(r3, f, rot=(0, 0, u * 0.25))
    cam, tgt = sc.setup_camera_dof(scene, "CAM_01", (-1.4, -7.8, 5.2), (0, 0, 1.4), lens=34, fstop=4.0)
    _cam_sweep(cam, tgt, n_frames, (-1.4, -7.8, 5.2), (1.4, -6.5, 4.4), (0, 0, 1.4), (0, 0, 1.6))


def shot_02(scene, n_frames, fps):
    sc.setup_3act_lighting(scene, "act1_daylight", (0, 0, 2.2))
    sc.add_studio_floor(scene, -0.2, color=(0.24, 0.56, 0.26, 1.0))
    bk.build_central_monolith((0, 0, 0), height=5.8)
    r1 = bk.build_rotating_ring("Ring1", 1.2, 1.9, 0.32, 0.0, 8)
    for f in (1, n_frames):
        _key(r1, f, rot=(0, 0, 0.0 if f == 1 else 0.5))
    cam, tgt = sc.setup_camera_dof(scene, "CAM_02", (0.2, -3.4, 0.8), (0, 0, 2.2), lens=36, fstop=3.5)
    _cam_sweep(cam, tgt, n_frames, (0.2, -3.4, 0.8), (-0.4, -2.9, 1.3), (0, 0, 2.2), (0, 0, 2.6))


def shot_03(scene, n_frames, fps):
    sc.setup_3act_lighting(scene, "act1_daylight", (0, 0, 0.4))
    sc.add_studio_floor(scene, -0.4, color=(0.82, 0.35, 0.20, 1.0))
    r1 = bk.build_rotating_ring("RingA", 1.2, 2.0, 0.4, 0.0, 6)
    g1 = bk.build_toothed_gear("BridgeGear", 0.65, 0.16, 14, (0, -2.15, -0.1), rot_deg=(0, 0, 0))
    for f in (1, n_frames):
        u = 0.0 if f == 1 else 1.0
        _key(r1, f, rot=(0, 0, u * 0.45))
        _key(g1, f, rot=(0, 0, -u * 2.2))
    cam, tgt = sc.setup_camera_dof(scene, "CAM_03", (0.5, -4.2, 2.6), (0, -1.8, 0.2), lens=38, fstop=3.5)
    _cam_sweep(cam, tgt, n_frames, (0.5, -4.2, 2.6), (-0.4, -3.6, 2.2), (0, -1.8, 0.2), (0, -1.8, 0.2))


def shot_04(scene, n_frames, fps):
    sc.setup_3act_lighting(scene, "act1_daylight", (0, 0, 1.1))
    sc.add_studio_floor(scene, 0.0, color=(0.72, 0.56, 0.34, 1.0))
    bk.build_central_monolith((0, 3.8, 0), height=5.0)
    hero = bk.make_blocky_character("Hero", outfit_color=(0.15, 0.45, 0.25, 1.0), expression="worried", loc=(-0.48, 0, 0))
    noah = bk.make_blocky_character("Noah", outfit_color=(0.12, 0.32, 0.85, 1.0), hair_color=(0.90, 0.72, 0.25, 1.0), pack_color=(0.88, 0.20, 0.18, 1.0), expression="surprised", loc=(0.48, 0, 0))
    for f in range(1, n_frames + 1):
        t = f / fps
        _key(hero["arms"][1], f, rot=(math.radians(-45 + 15 * math.sin(t * 4)), 0, 0))
        _key(noah["head"], f, rot=(0, 0, 0.15 * math.sin(t * 3)))
    cam, tgt = sc.setup_camera_dof(scene, "CAM_04", (0.0, -2.5, 1.25), (0, 0, 1.15), lens=42, fstop=2.8)
    _cam_sweep(cam, tgt, n_frames, (0.0, -2.5, 1.25), (0.2, -2.15, 1.32), (0, 0, 1.15), (0, 0, 1.2))


def shot_05(scene, n_frames, fps):
    sc.setup_3act_lighting(scene, "act2_underground", (0, 0, 0.8))
    sc.add_studio_floor(scene, 0.0, color=(0.10, 0.09, 0.12, 1.0))
    hero = bk.make_blocky_character("Hero", expression="determined", loc=(-0.35, 0.2, 0))
    noah = bk.make_blocky_character("Noah", outfit_color=(0.12, 0.32, 0.85, 1.0), hair_color=(0.90, 0.72, 0.25, 1.0), expression="worried", loc=(0.35, 0.5, 0.35))
    mat_lad = sc.make_pbr_material("MAT_Ladder", base_color=(0.08, 0.08, 0.09, 1.0), metallic=0.8, roughness=0.35)
    for sx in (-0.2, 0.2):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx, 0.7, 1.4))
        rail = bpy.context.active_object
        rail.scale = (0.05, 0.05, 2.8)
        rail.data.materials.append(mat_lad)
    cam, tgt = sc.setup_camera_dof(scene, "CAM_05", (-0.8, -2.4, 1.3), (0, 0.4, 1.0), lens=38, fstop=3.0)
    _cam_sweep(cam, tgt, n_frames, (-0.8, -2.4, 1.3), (0.6, -2.1, 1.1), (0, 0.4, 1.0), (0, 0.4, 0.9))


def shot_06(scene, n_frames, fps):
    sc.setup_3act_lighting(scene, "act2_underground", (0, 0, 1.1))
    sc.add_studio_floor(scene, 0.0, color=(0.09, 0.08, 0.10, 1.0))
    g1 = bk.build_toothed_gear("Gear1", 1.15, 0.22, 18, (-0.95, 0.4, 1.35))
    g2 = bk.build_toothed_gear("Gear2", 0.85, 0.22, 14, (0.95, 0.8, 1.15))
    # Warm lantern light
    ldata = bpy.data.lights.new("LGT_Lantern", type="POINT")
    ldata.energy = 160.0
    ldata.color = (1.0, 0.65, 0.25)
    lobj = bpy.data.objects.new("LGT_Lantern", ldata)
    lobj.location = (0, -0.6, 1.7)
    scene.collection.objects.link(lobj)

    for f in (1, n_frames):
        u = 0.0 if f == 1 else 1.0
        _key(g1, f, rot=(math.radians(90), u * 1.4, 0))
        _key(g2, f, rot=(math.radians(90), -u * 1.8, 0))
    cam, tgt = sc.setup_camera_dof(scene, "CAM_06", (-0.2, -3.1, 1.15), (0, 0.4, 1.25), lens=38, fstop=2.8)
    _cam_sweep(cam, tgt, n_frames, (-0.2, -3.1, 1.15), (0.3, -2.5, 1.35), (0, 0.4, 1.25), (0, 0.4, 1.25))


def shot_07(scene, n_frames, fps):
    sc.setup_3act_lighting(scene, "act2_underground", (0, 0, 1.0))
    sc.add_studio_floor(scene, 0.0, color=(0.14, 0.09, 0.06, 1.0))
    bk.build_blueprint_table((0, 0, 0))
    hero = bk.make_blocky_character("Hero", expression="surprised", loc=(-0.45, 0.82, -0.15))
    noah = bk.make_blocky_character("Noah", outfit_color=(0.12, 0.32, 0.85, 1.0), hair_color=(0.90, 0.72, 0.25, 1.0), expression="surprised", loc=(0.45, 0.82, -0.15))
    _ = (hero, noah)
    cam, tgt = sc.setup_camera_dof(scene, "CAM_07", (0.0, -1.75, 1.75), (0, 0.2, 0.9), lens=38, fstop=3.0)
    _cam_sweep(cam, tgt, n_frames, (0.0, -1.75, 1.75), (0.0, -1.35, 1.45), (0, 0.2, 0.9), (0, 0.0, 0.8))


def shot_08(scene, n_frames, fps):
    sc.setup_3act_lighting(scene, "act2_underground", (0, 0, 0.85))
    sc.add_studio_floor(scene, 0.0, color=(0.14, 0.09, 0.06, 1.0))
    bk.build_blueprint_table((0, 0, 0))
    cam, tgt = sc.setup_camera_dof(scene, "CAM_08", (0.45, -1.1, 1.7), (0.45, 0.0, 0.78), lens=44, fstop=2.8)
    _cam_sweep(cam, tgt, n_frames, (0.45, -1.1, 1.7), (0.45, -0.75, 1.38), (0.45, 0.0, 0.78), (0.45, 0.0, 0.78))


def shot_09(scene, n_frames, fps):
    sc.setup_3act_lighting(scene, "act3_climax", (0, 0, 1.2))
    sc.add_studio_floor(scene, 0.0, color=(0.12, 0.08, 0.10, 1.0))
    g1 = bk.build_toothed_gear("BrokenGear", 1.1, 0.22, 16, (0, 0.4, 1.25))
    mat_spark = sc.make_pbr_material("MAT_Spark", base_color=(1.0, 0.75, 0.15, 1.0), emission_color=(1.0, 0.65, 0.10, 1.0), emission_strength=6.5)
    sparks = []
    for i in range(14):
        bpy.ops.mesh.primitive_cube_add(size=0.05, location=(0, 0.2, 1.2))
        s = bpy.context.active_object
        s.data.materials.append(mat_spark)
        sparks.append((s, (i - 7) * 0.16, (i % 5) * 0.22))
    for f in range(1, n_frames + 1):
        u = f / n_frames
        _key(g1, f, rot=(math.radians(90), 0.12 if u > 0.3 else u * 0.4, 0))
        for s, vx, vz in sparks:
            _key(s, f, loc=(vx * u * 2.2, 0.1 - u * 0.8, 1.2 + vz * u - u * u * 0.9))
    cam, tgt = sc.setup_camera_dof(scene, "CAM_09", (-0.8, -2.7, 1.25), (0, 0.3, 1.2), lens=38, fstop=3.0)
    _cam_sweep(cam, tgt, n_frames, (-0.8, -2.7, 1.25), (0.4, -2.3, 1.35), (0, 0.3, 1.2), (0, 0.3, 1.2))


def shot_10(scene, n_frames, fps):
    sc.setup_3act_lighting(scene, "act3_climax", (0, 0, 1.2))
    sc.add_studio_floor(scene, 0.0, color=(0.16, 0.12, 0.09, 1.0))
    bk.build_rotating_ring("RingStop", 1.6, 2.3, 0.35, 0.0, 10)
    mat_eye = sc.make_pbr_material("MAT_GiantEye", base_color=(1.0, 0.72, 0.12, 1.0), emission_color=(1.0, 0.62, 0.06, 1.0), emission_strength=5.2)
    mat_slit = sc.make_pbr_material("MAT_EyeSlit", base_color=(0.02, 0.02, 0.02, 1.0), roughness=0.2)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.85, segments=36, ring_count=24, location=(0, 0.2, 1.05))
    eye = bpy.context.active_object
    eye.data.materials.append(mat_eye)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -0.66, 1.05))
    slit = bpy.context.active_object
    slit.scale = (0.11, 0.08, 0.95)
    slit.data.materials.append(mat_slit)
    for f in (1, n_frames):
        z = 0.65 if f == 1 else 1.15
        _key(eye, f, loc=(0, 0.2, z))
        _key(slit, f, loc=(0, -0.66, z))
    cam, tgt = sc.setup_camera_dof(scene, "CAM_10", (0.0, -3.9, 1.9), (0, 0, 1.1), lens=38, fstop=3.2)
    _cam_sweep(cam, tgt, n_frames, (0.0, -3.9, 1.9), (0.0, -3.0, 1.45), (0, 0, 1.1), (0, 0, 1.15))


SHOT_BUILDERS = [shot_01, shot_02, shot_03, shot_04, shot_05, shot_06, shot_07, shot_08, shot_09, shot_10]
