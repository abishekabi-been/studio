"""
Mega-Engineering 3D Benchmark Episode (`episodes/move-everest-test/blender_shots.py`)
Uses `mega_eng_kit.py` + `studio_core.py` (~45-52s, 10 shots).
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
    sc.setup_three_point_lights(scene, (0, 0, 1.2))
    sc.add_studio_floor(scene, 0.0, color=(0.75, 0.80, 0.86, 1.0))
    me.build_displaced_mountain_slab((0, 0, 0), radius=1.25, crust_height=0.9, peak_height=1.05, magma_base=False)
    # Yellow excavator arm cutting trench
    mat_y = sc.make_pbr_material("MAT_Excavator", base_color=(0.95, 0.68, 0.05, 1.0), metallic=0.4, roughness=0.35)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(1.45, -0.5, 0.65))
    exc = bpy.context.active_object
    exc.scale = (0.45, 0.25, 0.28)
    sc.add_bevel_smooth(exc, 0.015, 2)
    exc.data.materials.append(mat_y)
    cam, tgt = sc.setup_camera_dof(scene, "CAM_01", (-1.8, -3.2, 2.2), (0, 0, 1.15), lens=38, fstop=3.5)
    _cam_sweep(cam, tgt, n_frames, (-1.8, -3.2, 2.2), (1.2, -2.8, 2.45), (0, 0, 1.15), (0, 0, 1.2))


def shot_02(scene, n_frames, fps):
    sc.setup_studio_world(scene, "alpine")
    sc.setup_three_point_lights(scene, (0, 0, 1.0))
    sc.add_studio_floor(scene, 0.0, color=(0.12, 0.12, 0.15, 1.0))
    me.build_displaced_mountain_slab((0, 0, 0), radius=1.2, crust_height=1.25, peak_height=0.95, magma_base=True)
    me.build_dimension_bracket("33,029 ft", loc=(1.42, 0.0, 0.0), height=1.25)
    cam, tgt = sc.setup_camera_dof(scene, "CAM_02", (0.2, -3.4, 1.3), (0.3, 0, 1.0), lens=40, fstop=3.2)
    _cam_sweep(cam, tgt, n_frames, (0.2, -3.4, 1.3), (0.6, -2.7, 1.5), (0.3, 0, 1.0), (0.2, 0, 1.1))


def shot_03(scene, n_frames, fps):
    sc.setup_studio_world(scene, "act2_underground")
    sc.setup_three_point_lights(scene, (0, 0, 0.8), key_energy=260.0, rim_energy=520.0)
    sc.add_studio_floor(scene, 0.0, color=(0.10, 0.10, 0.12, 1.0))
    me.build_displaced_mountain_slab((0, 0, 0.15), radius=1.18, crust_height=1.1, peak_height=0.9, magma_base=True)
    rigs = me.build_thermal_drill_ring(radius=1.55, z=0.22, count=12)
    for f in range(1, n_frames + 1):
        pulse = 0.8 + 0.35 * math.sin((f / fps) * 18.0)
        for _, beam in rigs:
            _key(beam, f, scale=(pulse, pulse, 1.0))
    cam, tgt = sc.setup_camera_dof(scene, "CAM_03", (-1.5, -2.9, 1.8), (0, 0, 0.75), lens=38, fstop=3.0)
    _cam_sweep(cam, tgt, n_frames, (-1.5, -2.9, 1.8), (0.8, -2.6, 2.3), (0, 0, 0.75), (0, 0, 0.9))


def shot_04(scene, n_frames, fps):
    sc.setup_studio_world(scene, "alpine")
    sc.setup_three_point_lights(scene, (0, 0, 1.4))
    sc.add_studio_floor(scene, 0.0, color=(0.24, 0.25, 0.28, 1.0))
    me.build_displaced_mountain_slab((0, 0, 0.0), radius=1.2, crust_height=1.15, peak_height=0.95, magma_base=False)
    me.build_steel_mesh_wrap((0, 0, 0.6), radius=1.24, height=1.15)
    c1 = me.build_tower_crane((1.65, 0.4, 0.0), height=2.55, rot_z=0.4)
    c2 = me.build_tower_crane((-1.65, -0.3, 0.0), height=2.35, rot_z=3.4)
    for f in (1, n_frames):
        _key(c1, f, rot=(0, 0, 0.4 if f == 1 else 1.25))
        _key(c2, f, rot=(0, 0, 3.4 if f == 1 else 2.65))
    cam, tgt = sc.setup_camera_dof(scene, "CAM_04", (-0.6, -3.5, 2.4), (0, 0, 1.4), lens=36, fstop=3.5)
    _cam_sweep(cam, tgt, n_frames, (-0.6, -3.5, 2.4), (0.7, -3.0, 2.7), (0, 0, 1.4), (0, 0, 1.5))


def shot_05(scene, n_frames, fps):
    sc.setup_studio_world(scene, "alpine")
    sc.setup_three_point_lights(scene, (0, 0, 1.2))
    sc.add_studio_floor(scene, 0.0, color=(0.18, 0.20, 0.24, 1.0))
    me.build_displaced_mountain_slab((0, 0, 0.9), radius=1.18, crust_height=1.05, peak_height=0.85, magma_base=False)
    me.build_maglev_tracks_platform((0, 0, 0.0), radius=1.25)
    mat_col = sc.make_pbr_material("MAT_Pillar", base_color=(0.78, 0.46, 0.18, 1.0), metallic=0.85, roughness=0.3)
    for i in range(10):
        ang = (i / 10.0) * math.tau
        bpy.ops.mesh.primitive_cylinder_add(radius=0.045, depth=0.55, vertices=12, location=(math.cos(ang) * 0.95, math.sin(ang) * 0.95, 0.65))
        bpy.context.active_object.data.materials.append(mat_col)
    cam, tgt = sc.setup_camera_dof(scene, "CAM_05", (1.6, -3.2, 1.5), (0, 0, 1.15), lens=38, fstop=3.4)
    _cam_sweep(cam, tgt, n_frames, (1.6, -3.2, 1.5), (-0.8, -2.9, 1.65), (0, 0, 1.15), (0, 0, 1.2))


def shot_06(scene, n_frames, fps):
    sc.setup_studio_world(scene, "act2_underground")
    sc.setup_three_point_lights(scene, (0, 0, 0.9), key_energy=300.0, rim_energy=580.0)
    sc.add_studio_floor(scene, 0.0, color=(0.12, 0.14, 0.18, 1.0))
    _, arcs, arrows = me.build_electromagnet_bay(count=4)
    for f in range(1, n_frames + 1):
        t = f / fps
        for i, arr in enumerate(arrows):
            _key(arr, f, loc=(arr.location.x, 0, 0.42 + 0.08 * math.sin(t * 7.0 + i)))
        for i, arc in enumerate(arcs):
            s = 0.7 + 0.5 * abs(math.sin(t * 19.0 + i * 2.1))
            _key(arc, f, scale=(s, s, 1.0))
    cam, tgt = sc.setup_camera_dof(scene, "CAM_06", (-1.1, -2.3, 1.1), (0, 0, 0.9), lens=40, fstop=2.8)
    _cam_sweep(cam, tgt, n_frames, (-1.1, -2.3, 1.1), (0.9, -2.1, 1.18), (0, 0, 0.9), (0, 0, 0.92))


def shot_07(scene, n_frames, fps):
    sc.setup_studio_world(scene, "alpine")
    sc.setup_three_point_lights(scene, (0, 0, 1.1))
    sc.add_studio_floor(scene, 0.0, color=(0.25, 0.27, 0.30, 1.0))
    plat = me.build_maglev_tracks_platform((0, 0, 0.0), radius=1.22)
    slab = me.build_displaced_mountain_slab((0, 0, 0.6), radius=1.18, crust_height=1.05, peak_height=0.88, magma_base=False)
    for f in (1, n_frames):
        dy = -1.2 if f == 1 else 1.2
        _key(plat, f, loc=(0, dy, 0.36))
        _key(slab, f, loc=(0, dy, 0.6))
    cam, tgt = sc.setup_camera_dof(scene, "CAM_07", (1.8, -3.2, 1.6), (0, 0, 1.1), lens=38, fstop=3.4)
    _cam_sweep(cam, tgt, n_frames, (1.8, -3.2, 1.6), (1.3, -2.4, 1.4), (0, -0.5, 1.1), (0, 0.6, 1.1))


def shot_08(scene, n_frames, fps):
    sc.setup_studio_world(scene, "space")
    sc.setup_three_point_lights(scene, (0, 0, 1.2), key_energy=580.0, rim_energy=680.0, fill_energy=90.0)
    earth = me.build_orbital_earth((0, 0, 1.2), radius=1.35)
    mat_dot = sc.make_pbr_material("MAT_ProgressDot", base_color=(0.2, 1.0, 0.4, 1.0), emission_color=(0.2, 1.0, 0.4, 1.0), emission_strength=6.0)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.06, location=(0, -1.36, 1.45))
    dot = bpy.context.active_object
    dot.data.materials.append(mat_dot)
    for f in (1, n_frames):
        _key(earth, f, rot=(0, 0, 0.0 if f == 1 else 0.75))
        _key(dot, f, loc=(-0.25 if f == 1 else 0.45, -1.28, 1.42))
    cam, tgt = sc.setup_camera_dof(scene, "CAM_08", (0.0, -3.9, 1.4), (0, 0, 1.25), lens=42, fstop=3.5)
    _cam_sweep(cam, tgt, n_frames, (0.0, -3.9, 1.4), (0.35, -3.4, 1.55), (0, 0, 1.25), (0, 0, 1.25))


def shot_09(scene, n_frames, fps):
    sc.setup_studio_world(scene, "alpine")
    sc.setup_three_point_lights(scene, (0, 0, 1.0))
    me.build_ocean_ballast_cutaway((0, 0, 0.0))
    slab = me.build_displaced_mountain_slab((0, 0, 0.05), radius=1.18, crust_height=1.05, peak_height=0.88, magma_base=False)
    for f in range(1, n_frames + 1):
        t = f / fps
        _key(slab, f, loc=(0, 0, 0.05 + 0.04 * math.sin(t * 2.5)))
    cam, tgt = sc.setup_camera_dof(scene, "CAM_09", (-1.9, -3.4, 1.4), (0, 0, 0.9), lens=38, fstop=3.2)
    _cam_sweep(cam, tgt, n_frames, (-1.9, -3.4, 1.4), (1.1, -2.9, 1.65), (0, 0, 0.9), (0, 0, 1.0))


def shot_10(scene, n_frames, fps):
    sc.setup_studio_world(scene, "alpine")
    sc.setup_three_point_lights(scene, (0, 0, 1.1))
    me.build_ocean_ballast_cutaway((0, 0, 0.0))
    me.build_displaced_mountain_slab((0, 0, 0.1), radius=1.22, crust_height=1.0, peak_height=1.05, magma_base=False)
    cam, tgt = sc.setup_camera_dof(scene, "CAM_10", (0.4, -3.3, 1.65), (0, 0, 1.15), lens=40, fstop=3.5)
    _cam_sweep(cam, tgt, n_frames, (0.4, -3.3, 1.65), (-0.4, -3.9, 2.0), (0, 0, 1.15), (0, 0, 1.25))


SHOT_BUILDERS = [shot_01, shot_02, shot_03, shot_04, shot_05, shot_06, shot_07, shot_08, shot_09, shot_10]
