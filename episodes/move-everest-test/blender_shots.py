"""
Mega-Engineering 3D Benchmark Episode (`episodes/move-everest-test/blender_shots.py`)
Uses upgraded `mega_eng_kit.py` + `studio_core.py` (~42-48s, 10 shots).
Portrait 9:16 framing pulls cameras back cleanly so hero geometry & mega-props remain uncropped.
"""

import math
import bpy
import studio_core as sc
import mega_eng_kit as me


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


def shot_01(scene, n_frames, fps):
    sc.setup_studio_world(scene, "alpine")
    sc.setup_three_point_lights(scene, (0, 0, 1.0), key_energy=540.0, rim_energy=680.0)
    sc.add_studio_floor(scene, -0.02, color=(0.24, 0.27, 0.31, 1.0))

    # Recessed dark rock trench ring around Everest base
    mat_trench = sc.make_pbr_material("MAT_TrenchWall", base_color=(0.07, 0.075, 0.09, 1.0), roughness=0.88, bump_strength=0.3)
    bpy.ops.mesh.primitive_torus_add(major_radius=1.42, minor_radius=0.14, major_segments=36, minor_segments=10, location=(0, 0, 0.02))
    bpy.context.active_object.data.materials.append(mat_trench)

    me.build_displaced_mountain_slab((0, 0, 0), radius=1.18, crust_height=0.95, peak_height=1.05, magma_base=False)
    e1 = me.build_excavator((1.88, -0.55, 0.0), rot_z=2.85, scale_f=1.05)
    e2 = me.build_excavator((-1.82, -0.75, 0.0), rot_z=0.38, scale_f=1.0)
    me.build_dimension_bracket("29,032 ft", loc=(-1.65, 0.0, 0.0), height=1.95)
    for f in (1, n_frames):
        _key(e1, f, rot=(0, 0, 2.85 if f == 1 else 2.55))
        _key(e2, f, rot=(0, 0, 0.38 if f == 1 else 0.65))

    cam, tgt = sc.setup_camera_dof(scene, "CAM_01", (-1.5, -5.2, 2.7), (0, 0, 0.92), lens=32, fstop=3.8)
    _cam_sweep(cam, tgt, n_frames, (-1.5, -5.2, 2.7), (1.3, -4.8, 2.9), (0, 0, 0.92), (0, 0, 0.98))


def shot_02(scene, n_frames, fps):
    sc.setup_studio_world(scene, "act2_underground")
    sc.setup_three_point_lights(scene, (0, 0, 0.9), key_energy=320.0, rim_energy=580.0)
    sc.add_studio_floor(scene, -0.02, color=(0.08, 0.08, 0.10, 1.0))

    # Glowing magma pool ring beneath crust cutaway
    mat_pool = sc.make_pbr_material("MAT_MagmaPool", base_color=(1.0, 0.30, 0.02, 1.0), emission_color=(1.0, 0.28, 0.02, 1.0), emission_strength=6.0)
    bpy.ops.mesh.primitive_cylinder_add(radius=1.55, depth=0.08, vertices=36, location=(0, 0, 0.01))
    bpy.context.active_object.data.materials.append(mat_pool)

    me.build_displaced_mountain_slab((0, 0, 0.04), radius=1.18, crust_height=1.20, peak_height=0.95, magma_base=True)
    me.build_dimension_bracket("33,029 ft", loc=(1.38, 0.0, 0.04), height=1.20)
    cam, tgt = sc.setup_camera_dof(scene, "CAM_02", (0.25, -4.9, 1.65), (0.22, 0, 0.92), lens=34, fstop=3.6)
    _cam_sweep(cam, tgt, n_frames, (0.25, -4.9, 1.65), (0.75, -4.2, 1.85), (0.22, 0, 0.92), (0.18, 0, 1.0))


def shot_03(scene, n_frames, fps):
    sc.setup_studio_world(scene, "act2_underground")
    sc.setup_three_point_lights(scene, (0, 0, 0.8), key_energy=280.0, rim_energy=540.0)
    sc.add_studio_floor(scene, 0.0, color=(0.09, 0.09, 0.11, 1.0))
    me.build_displaced_mountain_slab((0, 0, 0.12), radius=1.16, crust_height=1.08, peak_height=0.90, magma_base=True)
    rigs = me.build_thermal_drill_ring(radius=1.68, z=0.28, count=12)
    for f in range(1, n_frames + 1):
        pulse = 0.8 + 0.35 * math.sin((f / max(1, fps)) * 16.0)
        for _, beam in rigs:
            _key(beam, f, scale=(pulse, pulse, 1.0))
    cam, tgt = sc.setup_camera_dof(scene, "CAM_03", (-1.6, -4.8, 2.5), (0, 0, 0.78), lens=32, fstop=3.4)
    _cam_sweep(cam, tgt, n_frames, (-1.6, -4.8, 2.5), (1.0, -4.4, 2.9), (0, 0, 0.78), (0, 0, 0.88))


def shot_04(scene, n_frames, fps):
    sc.setup_studio_world(scene, "alpine")
    sc.setup_three_point_lights(scene, (0, 0, 1.15), key_energy=520.0, rim_energy=640.0)
    sc.add_studio_floor(scene, 0.0, color=(0.22, 0.24, 0.28, 1.0))
    me.build_displaced_mountain_slab((0, 0, 0.0), radius=1.16, crust_height=1.05, peak_height=0.92, magma_base=False)
    me.build_steel_mesh_wrap((0, 0, 0.52), radius=1.20, height=1.04)
    c1 = me.build_tower_crane((1.82, 0.25, 0.0), height=2.55, rot_z=0.35)
    c2 = me.build_tower_crane((-1.82, -0.15, 0.0), height=2.40, rot_z=3.45)
    for f in (1, n_frames):
        _key(c1, f, rot=(0, 0, 0.35 if f == 1 else 1.10))
        _key(c2, f, rot=(0, 0, 3.45 if f == 1 else 2.75))
    cam, tgt = sc.setup_camera_dof(scene, "CAM_04", (-0.6, -5.6, 2.65), (0, 0, 1.25), lens=32, fstop=3.8)
    _cam_sweep(cam, tgt, n_frames, (-0.6, -5.6, 2.65), (0.8, -5.1, 2.9), (0, 0, 1.25), (0, 0, 1.32))


def shot_05(scene, n_frames, fps):
    sc.setup_studio_world(scene, "alpine")
    sc.setup_three_point_lights(scene, (0, 0, 1.05), key_energy=520.0, rim_energy=640.0)
    sc.add_studio_floor(scene, 0.0, color=(0.17, 0.19, 0.23, 1.0))
    me.build_displaced_mountain_slab((0, 0, 0.88), radius=1.15, crust_height=0.98, peak_height=0.86, magma_base=False)
    me.build_maglev_tracks_platform((0, 0, 0.0), radius=1.25)

    mat_col = sc.make_pbr_material("MAT_HydPillar", base_color=(0.94, 0.62, 0.08, 1.0), metallic=0.80, roughness=0.28)
    mat_brace = sc.make_pbr_material("MAT_PillarBrace", base_color=(0.20, 0.22, 0.26, 1.0), metallic=0.88, roughness=0.32)
    for i in range(10):
        ang = (i / 10.0) * math.tau
        px, py = math.cos(ang) * 0.96, math.sin(ang) * 0.96
        bpy.ops.mesh.primitive_cylinder_add(radius=0.055, depth=0.52, vertices=12, location=(px, py, 0.64))
        bpy.context.active_object.data.materials.append(mat_col)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.082, depth=0.14, vertices=12, location=(px, py, 0.48))
        bpy.context.active_object.data.materials.append(mat_brace)

    cam, tgt = sc.setup_camera_dof(scene, "CAM_05", (1.6, -5.1, 1.75), (0, 0, 1.05), lens=32, fstop=3.6)
    _cam_sweep(cam, tgt, n_frames, (1.6, -5.1, 1.75), (-0.9, -4.8, 1.95), (0, 0, 1.05), (0, 0, 1.12))


def shot_06(scene, n_frames, fps):
    sc.setup_studio_world(scene, "act2_underground")
    sc.setup_three_point_lights(scene, (0, 0, 0.95), key_energy=340.0, rim_energy=620.0)
    sc.add_studio_floor(scene, 0.0, color=(0.10, 0.12, 0.16, 1.0))
    _, arcs, arrows = me.build_electromagnet_bay(count=4)
    for f in range(1, n_frames + 1):
        t = f / max(1, fps)
        for i, arr in enumerate(arrows):
            _key(arr, f, loc=(arr.location.x, 0, 0.42 + 0.08 * math.sin(t * 7.0 + i)))
        for i, arc in enumerate(arcs):
            s = 0.75 + 0.45 * abs(math.sin(t * 18.0 + i * 2.1))
            _key(arc, f, scale=(s, s, 1.0))
    cam, tgt = sc.setup_camera_dof(scene, "CAM_06", (-1.1, -3.7, 1.25), (0, 0, 0.88), lens=34, fstop=3.2)
    _cam_sweep(cam, tgt, n_frames, (-1.1, -3.7, 1.25), (0.95, -3.5, 1.38), (0, 0, 0.88), (0, 0, 0.92))


def shot_07(scene, n_frames, fps):
    sc.setup_studio_world(scene, "alpine")
    sc.setup_three_point_lights(scene, (0, 0, 1.1), key_energy=520.0, rim_energy=640.0)
    sc.add_studio_floor(scene, 0.0, color=(0.20, 0.22, 0.26, 1.0))
    plat = me.build_maglev_tracks_platform((0, 0, 0.0), radius=1.22)
    slab = me.build_displaced_mountain_slab((0, 0, 0.54), radius=1.16, crust_height=0.98, peak_height=0.86, magma_base=False)
    for f in (1, n_frames):
        dy = -1.1 if f == 1 else 1.1
        _key(plat, f, loc=(0, dy, 0.34))
        _key(slab, f, loc=(0, dy, 0.54))
    cam, tgt = sc.setup_camera_dof(scene, "CAM_07", (2.2, -5.0, 1.9), (0, 0, 0.98), lens=32, fstop=3.6)
    _cam_sweep(cam, tgt, n_frames, (2.2, -5.0, 1.9), (1.7, -4.4, 1.75), (0, -0.45, 0.98), (0, 0.55, 0.98))


def shot_08(scene, n_frames, fps):
    sc.setup_studio_world(scene, "space")
    sc.setup_three_point_lights(scene, (0, 0, 1.2), key_energy=600.0, rim_energy=720.0, fill_energy=100.0)
    earth = me.build_orbital_earth((0, 0, 1.2), radius=1.22)
    mat_dot = sc.make_pbr_material("MAT_ProgressDot", base_color=(0.2, 1.0, 0.45, 1.0), emission_color=(0.2, 1.0, 0.45, 1.0), emission_strength=8.0)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.075, location=(0, -1.24, 1.45))
    dot = bpy.context.active_object
    dot.data.materials.append(mat_dot)
    for f in (1, n_frames):
        _key(earth, f, rot=(0, 0, 0.0 if f == 1 else 0.72))
        _key(dot, f, loc=(-0.38 if f == 1 else 0.42, -1.18, 1.38))
    cam, tgt = sc.setup_camera_dof(scene, "CAM_08", (0.0, -4.5, 1.45), (0, 0, 1.2), lens=36, fstop=3.8)
    _cam_sweep(cam, tgt, n_frames, (0.0, -4.5, 1.45), (0.35, -4.1, 1.58), (0, 0, 1.2), (0, 0, 1.2))


def shot_09(scene, n_frames, fps):
    sc.setup_studio_world(scene, "alpine")
    sc.setup_three_point_lights(scene, (0, 0, 0.95), key_energy=540.0, rim_energy=680.0)
    me.build_ocean_ballast_cutaway((0, 0, 0.0))
    slab = me.build_displaced_mountain_slab((0, 0, 0.16), radius=1.15, crust_height=0.95, peak_height=0.86, magma_base=False)
    for f in range(1, n_frames + 1):
        t = f / max(1, fps)
        _key(slab, f, loc=(0, 0, 0.16 + 0.04 * math.sin(t * 2.5)))
    cam, tgt = sc.setup_camera_dof(scene, "CAM_09", (-2.0, -5.1, 1.85), (0, 0, 0.85), lens=32, fstop=3.5)
    _cam_sweep(cam, tgt, n_frames, (-2.0, -5.1, 1.85), (1.1, -4.7, 2.05), (0, 0, 0.85), (0, 0, 0.95))


def shot_10(scene, n_frames, fps):
    sc.setup_studio_world(scene, "alpine")
    sc.setup_three_point_lights(scene, (0, 0, 1.05), key_energy=540.0, rim_energy=680.0)
    me.build_ocean_ballast_cutaway((0, 0, 0.0))
    me.build_nuclear_reactor_pack((0, -1.42, 0.14))
    me.build_displaced_mountain_slab((0, 0, 0.18), radius=1.18, crust_height=0.95, peak_height=1.0, magma_base=False)
    # Distant Alaskan coastal headland peak in the background
    me.build_displaced_mountain_slab((2.8, 4.2, -0.05), radius=1.45, crust_height=0.65, peak_height=1.15, magma_base=False)

    cam, tgt = sc.setup_camera_dof(scene, "CAM_10", (-0.8, -5.3, 1.95), (0, 0, 0.98), lens=32, fstop=3.8)
    _cam_sweep(cam, tgt, n_frames, (-0.8, -5.3, 1.95), (0.6, -4.9, 2.15), (0, 0, 0.98), (0.2, 0.2, 1.02))


SHOT_BUILDERS = [shot_01, shot_02, shot_03, shot_04, shot_05, shot_06, shot_07, shot_08, shot_09, shot_10]
