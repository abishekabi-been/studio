"""
Procedural Blender 4.x (`bpy`) 10-shot scene builders for `episodes/induction-magnet`.
All scenes use Z-up Blender coordinates, AgX color management, 3-point softbox
area lighting, Principled BSDF PBR materials, and beveled smooth geometry.
"""

import math
import bpy
import studio_core as sc


def _link(obj):
    if obj.name not in bpy.context.scene.collection.objects:
        bpy.context.scene.collection.objects.link(obj)
    return obj


def _keyframe_loc_rot(obj, frame, loc=None, rot=None, scale=None):
    if loc is not None:
        obj.location = loc
        obj.keyframe_insert(data_path="location", frame=frame)
    if rot is not None:
        obj.rotation_euler = rot
        obj.keyframe_insert(data_path="rotation_euler", frame=frame)
    if scale is not None:
        obj.scale = scale
        obj.keyframe_insert(data_path="scale", frame=frame)


def build_wooden_table():
    mat_top = sc.make_pbr_material(
        "MAT_WoodTop",
        base_color=(0.34, 0.18, 0.08, 1.0),
        roughness=0.58,
        bump_strength=0.14,
        noise_scale=14.0,
        coat_weight=0.15,
    )
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.72))
    top = bpy.context.active_object
    top.name = "TableTop"
    top.scale = (2.2, 1.4, 0.08)
    sc.add_bevel_smooth(top, width=0.012, segments=3)
    top.data.materials.append(mat_top)

    for sx in (-0.95, 0.95):
        for sy in (-0.55, 0.55):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx, sy, 0.34))
            leg = bpy.context.active_object
            leg.scale = (0.08, 0.08, 0.68)
            sc.add_bevel_smooth(leg, width=0.008, segments=2)
            leg.data.materials.append(mat_top)
    return top


def build_pan_stand(x=0.0, y=0.0, z_base=0.76):
    mat_steel = sc.make_pbr_material(
        "MAT_SteelStand",
        base_color=(0.55, 0.58, 0.62, 1.0),
        metallic=0.95,
        roughness=0.28,
        bump_strength=0.04,
    )
    bpy.ops.mesh.primitive_torus_add(
        major_radius=0.31,
        minor_radius=0.015,
        major_segments=48,
        minor_segments=16,
        location=(x, y, z_base + 0.44),
    )
    ring = bpy.context.active_object
    sc.add_bevel_smooth(ring, width=0.003, segments=2)
    ring.data.materials.append(mat_steel)

    for i in range(3):
        ang = i * math.tau / 3.0 + 0.35
        bpy.ops.mesh.primitive_cylinder_add(
            radius=0.016,
            depth=0.44,
            vertices=20,
            location=(x + math.cos(ang) * 0.30, y + math.sin(ang) * 0.30, z_base + 0.22),
        )
        leg = bpy.context.active_object
        sc.add_bevel_smooth(leg, width=0.003, segments=2)
        leg.data.materials.append(mat_steel)


def build_cast_iron_pan(x=0.0, y=0.0, z=1.21, heat_strength=0.0):
    mat_iron = sc.make_pbr_material(
        "MAT_CastIron",
        base_color=(0.06, 0.065, 0.075, 1.0),
        metallic=0.88,
        roughness=0.44,
        bump_strength=0.14,
        noise_scale=38.0,
        coat_weight=0.12,
    )
    mat_heat = sc.make_pbr_material(
        "MAT_PanHeat",
        base_color=(0.12, 0.04, 0.02, 1.0),
        metallic=0.72,
        roughness=0.36,
        emission_color=(1.0, 0.24, 0.02, 1.0),
        emission_strength=heat_strength,
    )
    mat_water = sc.make_pbr_material(
        "MAT_Water",
        base_color=(0.18, 0.65, 0.95, 1.0),
        roughness=0.06,
        transmission=0.75,
        alpha=0.75,
        coat_weight=0.8,
        bump_strength=0.03,
        noise_scale=12.0,
    )

    root = bpy.data.objects.new("Pan_Root", None)
    root.location = (x, y, z)
    _link(root)

    bpy.ops.mesh.primitive_cylinder_add(radius=0.34, depth=0.09, vertices=48, location=(0, 0, 0.045))
    body = bpy.context.active_object
    sc.add_bevel_smooth(body, width=0.01, segments=3)
    body.data.materials.append(mat_iron)
    body.parent = root

    bpy.ops.mesh.primitive_cylinder_add(radius=0.31, depth=0.024, vertices=48, location=(0, 0, 0.012))
    base = bpy.context.active_object
    sc.add_bevel_smooth(base, width=0.005, segments=2)
    base.data.materials.append(mat_heat)
    base.parent = root

    bpy.ops.mesh.primitive_cylinder_add(radius=0.305, depth=0.032, vertices=48, location=(0, 0, 0.07))
    water = bpy.context.active_object
    water.data.materials.append(mat_water)
    water.parent = root

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.50, 0.0, 0.085))
    handle = bpy.context.active_object
    handle.scale = (0.36, 0.045, 0.02)
    handle.rotation_euler = (0.0, -0.1, 0.0)
    sc.add_bevel_smooth(handle, width=0.006, segments=2)
    handle.data.materials.append(mat_iron)
    handle.parent = root

    return root, mat_heat


def build_horseshoe_magnet(x=0.0, y=0.0, z=0.94):
    mat_red = sc.make_pbr_material("MAT_MagRed", base_color=(0.85, 0.12, 0.12, 1.0), roughness=0.28, coat_weight=0.45)
    mat_blue = sc.make_pbr_material("MAT_MagBlue", base_color=(0.12, 0.32, 0.88, 1.0), roughness=0.28, coat_weight=0.45)
    mat_tip = sc.make_pbr_material("MAT_MagTip", base_color=(0.82, 0.84, 0.88, 1.0), metallic=1.0, roughness=0.18)

    pivot = bpy.data.objects.new("Magnet_Pivot", None)
    pivot.location = (x, y, z)
    _link(pivot)

    bpy.ops.mesh.primitive_cylinder_add(radius=0.035, depth=0.18, vertices=24, location=(-0.11, 0, 0.06))
    l_arm = bpy.context.active_object
    sc.add_bevel_smooth(l_arm, 0.005, 2)
    l_arm.data.materials.append(mat_red)
    l_arm.parent = pivot

    bpy.ops.mesh.primitive_cylinder_add(radius=0.035, depth=0.18, vertices=24, location=(0.11, 0, 0.06))
    r_arm = bpy.context.active_object
    sc.add_bevel_smooth(r_arm, 0.005, 2)
    r_arm.data.materials.append(mat_blue)
    r_arm.parent = pivot

    bpy.ops.mesh.primitive_cylinder_add(radius=0.036, depth=0.045, vertices=24, location=(-0.11, 0, 0.165))
    t1 = bpy.context.active_object
    sc.add_bevel_smooth(t1, 0.004, 2)
    t1.data.materials.append(mat_tip)
    t1.parent = pivot

    bpy.ops.mesh.primitive_cylinder_add(radius=0.036, depth=0.045, vertices=24, location=(0.11, 0, 0.165))
    t2 = bpy.context.active_object
    sc.add_bevel_smooth(t2, 0.004, 2)
    t2.data.materials.append(mat_tip)
    t2.parent = pivot

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, -0.04))
    yoke = bpy.context.active_object
    yoke.scale = (0.28, 0.07, 0.065)
    sc.add_bevel_smooth(yoke, 0.015, 3)
    yoke.data.materials.append(mat_tip)
    yoke.parent = pivot
    return pivot


def add_field_rings(count=5, z_base=0.96, height=0.35, color=(0.15, 0.72, 1.0, 1.0)):
    rings = []
    mat = sc.make_pbr_material(
        "MAT_FieldRing",
        base_color=color,
        emission_color=color,
        emission_strength=4.5,
        roughness=0.2,
    )
    for i in range(count):
        bpy.ops.mesh.primitive_torus_add(
            major_radius=0.13 + i * 0.038,
            minor_radius=0.009,
            major_segments=48,
            minor_segments=12,
            location=(0, 0, z_base + (i / count) * height),
        )
        r = bpy.context.active_object
        r.data.materials.append(mat)
        rings.append(r)
    return rings


def add_cooktop(z=0.76, cutaway=0.0):
    mat_chassis = sc.make_pbr_material("MAT_Chassis", base_color=(0.10, 0.11, 0.14, 1.0), metallic=0.65, roughness=0.34)
    mat_glass = sc.make_pbr_material("MAT_BlackGlass", base_color=(0.015, 0.018, 0.025, 1.0), roughness=0.06, coat_weight=1.0, alpha=0.88)
    mat_coil = sc.make_pbr_material(
        "MAT_CopperCoil",
        base_color=(0.85, 0.42, 0.18, 1.0),
        metallic=0.96,
        roughness=0.2,
        emission_color=(0.15, 0.72, 1.0, 1.0),
        emission_strength=2.6,
    )

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, z + 0.045))
    chassis = bpy.context.active_object
    chassis.scale = (0.94, 0.94, 0.09)
    sc.add_bevel_smooth(chassis, 0.01, 3)
    chassis.data.materials.append(mat_chassis)

    # Concentric spiral copper coil rings
    for i in range(6):
        bpy.ops.mesh.primitive_torus_add(
            major_radius=0.055 + i * 0.038,
            minor_radius=0.011,
            major_segments=48,
            minor_segments=12,
            location=(0, 0, z + 0.098),
        )
        c = bpy.context.active_object
        c.data.materials.append(mat_coil)

    # Glowing emerald eddy currents + green PCB control board under cooktop
    mat_pcb = sc.make_pbr_material("MAT_PcbGreen", base_color=(0.06, 0.35, 0.16, 1.0), metallic=0.35, roughness=0.45, bump_strength=0.08)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -0.35, z + 0.092))
    pcb = bpy.context.active_object
    pcb.scale = (0.78, 0.22, 0.014)
    pcb.data.materials.append(mat_pcb)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(cutaway * 0.55, 0, z + 0.115))
    glass = bpy.context.active_object
    glass.scale = (0.90, 0.90, 0.022)
    sc.add_bevel_smooth(glass, 0.006, 2)
    glass.data.materials.append(mat_glass)
    return glass, mat_coil


def _animate_camera(cam, target, n_frames, p0, p1, look0, look1):
    for f in (1, n_frames):
        u = 0.0 if f == 1 else 1.0
        _keyframe_loc_rot(
            cam,
            f,
            loc=(p0[0] + (p1[0] - p0[0]) * u, p0[1] + (p1[1] - p0[1]) * u, p0[2] + (p1[2] - p0[2]) * u),
        )
        _keyframe_loc_rot(
            target,
            f,
            loc=(look0[0] + (look1[0] - look0[0]) * u, look0[1] + (look1[1] - look0[1]) * u, look0[2] + (look1[2] - look0[2]) * u),
        )


def shot_01(scene, n_frames, fps):
    sc.setup_studio_world(scene, "studio-sky")
    sc.setup_three_point_lights(scene, (0, 0, 1.1))
    sc.add_studio_floor(scene, 0.0)
    build_wooden_table()
    build_pan_stand()
    build_cast_iron_pan(heat_strength=0.1)
    magnet = build_horseshoe_magnet()
    for f in range(1, n_frames + 1):
        _keyframe_loc_rot(magnet, f, rot=(0, 0, (f / fps) * 5.0))
    cam, tgt = sc.setup_camera_dof(scene, "CAM_01", (-0.9, -1.9, 1.52), (0, 0, 1.12), lens=40, fstop=3.5)
    _animate_camera(cam, tgt, n_frames, (-0.9, -1.9, 1.52), (0.35, -1.55, 1.38), (0, 0, 1.12), (0, 0, 1.12))


def shot_02(scene, n_frames, fps):
    sc.setup_studio_world(scene, "studio-sky")
    sc.setup_three_point_lights(scene, (0, 0, 1.0))
    sc.add_studio_floor(scene, 0.0)
    build_wooden_table()
    build_pan_stand()
    build_cast_iron_pan(heat_strength=0.1)
    magnet = build_horseshoe_magnet()
    for f in range(1, n_frames + 1):
        _keyframe_loc_rot(magnet, f, rot=(0, 0, (f / fps) * 12.0))
    cam, tgt = sc.setup_camera_dof(scene, "CAM_02", (0.5, -0.88, 1.06), (0, 0, 1.02), lens=44, fstop=2.8)
    _animate_camera(cam, tgt, n_frames, (0.5, -0.88, 1.06), (-0.35, -0.74, 1.02), (0, 0, 1.02), (0, 0, 1.02))


def shot_03(scene, n_frames, fps):
    sc.setup_studio_world(scene, "studio-sky")
    sc.setup_three_point_lights(scene, (0, 0, 1.1))
    sc.add_studio_floor(scene, 0.0)
    build_wooden_table()
    build_pan_stand()
    build_cast_iron_pan(heat_strength=0.4)
    magnet = build_horseshoe_magnet()
    rings = add_field_rings(5, 0.96, 0.34)
    for f in range(1, n_frames + 1):
        t = f / fps
        _keyframe_loc_rot(magnet, f, rot=(0, 0, t * 14.0))
        for i, r in enumerate(rings):
            p = (t * 0.9 + i / len(rings)) % 1.0
            sc_xy = 0.65 + p * 0.8
            _keyframe_loc_rot(r, f, loc=(0, 0, 0.96 + p * 0.32), scale=(sc_xy, sc_xy, 1.0))
    cam, tgt = sc.setup_camera_dof(scene, "CAM_03", (-0.65, -1.12, 1.18), (0, 0, 1.12), lens=42, fstop=3.2)
    _animate_camera(cam, tgt, n_frames, (-0.65, -1.12, 1.18), (0.48, -1.02, 1.28), (0, 0, 1.12), (0, 0, 1.12))


def shot_04(scene, n_frames, fps):
    sc.setup_studio_world(scene, "studio-sky")
    sc.setup_three_point_lights(scene, (0, 0, 1.15))
    sc.add_studio_floor(scene, 0.0)
    build_wooden_table()
    build_pan_stand()
    build_cast_iron_pan(heat_strength=1.4)
    mat_arrow = sc.make_pbr_material("MAT_ArrowRed", base_color=(1.0, 0.12, 0.12, 1.0), emission_color=(1.0, 0.1, 0.05, 1.0), emission_strength=3.5)
    arrows = []
    for i in range(6):
        ang = (i / 6.0) * math.tau
        bpy.ops.mesh.primitive_cone_add(radius1=0.032, depth=0.14, vertices=20, location=(math.cos(ang) * 0.18, math.sin(ang) * 0.18, 1.12))
        a = bpy.context.active_object
        a.data.materials.append(mat_arrow)
        arrows.append((a, ang))
    for f in range(1, n_frames + 1):
        t = f / fps
        for i, (a, ang) in enumerate(arrows):
            osc = math.sin(t * 7.5 + i * 1.1)
            _keyframe_loc_rot(a, f, loc=(math.cos(ang) * 0.18, math.sin(ang) * 0.18, 1.11 + osc * 0.05), rot=(0 if osc >= 0 else math.pi, 0, 0))
    cam, tgt = sc.setup_camera_dof(scene, "CAM_04", (0.55, -0.95, 1.10), (0, 0, 1.16), lens=42, fstop=3.0)
    _animate_camera(cam, tgt, n_frames, (0.55, -0.95, 1.10), (-0.28, -0.85, 1.16), (0, 0, 1.16), (0, 0, 1.16))


def shot_05(scene, n_frames, fps):
    sc.setup_studio_world(scene, "studio-sky")
    sc.setup_three_point_lights(scene, (0, 0, 1.25))
    sc.add_studio_floor(scene, 0.0)
    build_wooden_table()
    build_pan_stand(-0.12, 0.0)
    build_cast_iron_pan(-0.12, 0.0, 1.21, heat_strength=3.2)

    mat_case = sc.make_pbr_material("MAT_ThermCase", base_color=(0.82, 0.85, 0.90, 1.0), metallic=0.85, roughness=0.22)
    mat_merc = sc.make_pbr_material("MAT_Mercury", base_color=(1.0, 0.12, 0.08, 1.0), emission_color=(1.0, 0.15, 0.02, 1.0), emission_strength=3.2)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.42, 0.0, 1.38))
    case = bpy.context.active_object
    case.scale = (0.11, 0.045, 0.56)
    sc.add_bevel_smooth(case, 0.01, 3)
    case.data.materials.append(mat_case)

    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.042, location=(0.42, -0.025, 1.17))
    bulb = bpy.context.active_object
    bulb.data.materials.append(mat_merc)

    bpy.ops.mesh.primitive_cylinder_add(radius=0.014, depth=0.40, vertices=16, location=(0.42, -0.025, 1.38))
    col = bpy.context.active_object
    col.data.materials.append(mat_merc)
    for f in (1, n_frames):
        s_z = 0.25 if f == 1 else 1.0
        _keyframe_loc_rot(col, f, loc=(0.42, -0.025, 1.19 + 0.20 * s_z), scale=(1, 1, s_z))

    cam, tgt = sc.setup_camera_dof(scene, "CAM_05", (0.05, -1.18, 1.88), (0.08, 0, 1.26), lens=40, fstop=3.4)
    _animate_camera(cam, tgt, n_frames, (0.05, -1.18, 1.88), (0.14, -1.02, 1.68), (0.08, 0, 1.26), (0.08, 0, 1.26))


def shot_06(scene, n_frames, fps):
    sc.setup_studio_world(scene, "studio-sky")
    sc.setup_three_point_lights(scene, (0, 0, 1.45))
    sc.add_studio_floor(scene, 0.0)

    mat_skin = sc.make_pbr_material("MAT_Skin", base_color=(0.86, 0.62, 0.50, 1.0), roughness=0.48, subsurface=0.25)
    mat_shirt = sc.make_pbr_material("MAT_WhiteShirt", base_color=(0.90, 0.92, 0.95, 1.0), roughness=0.68, bump_strength=0.05)
    mat_hat = sc.make_pbr_material("MAT_HardHat", base_color=(0.98, 0.78, 0.04, 1.0), roughness=0.22, coat_weight=0.65)
    mat_glass = sc.make_pbr_material("MAT_Goggles", base_color=(0.85, 0.95, 1.0, 1.0), roughness=0.05, transmission=0.82, alpha=0.65, coat_weight=0.9)
    mat_bulb = sc.make_pbr_material("MAT_IdeaBulb", base_color=(1.0, 0.92, 0.5, 1.0), emission_color=(1.0, 0.82, 0.2, 1.0), emission_strength=4.8, roughness=0.12)

    bpy.ops.mesh.primitive_cylinder_add(radius=0.18, depth=0.62, vertices=32, location=(0, 0, 1.08))
    torso = bpy.context.active_object
    sc.add_bevel_smooth(torso, 0.04, 3)
    torso.data.materials.append(mat_shirt)

    for sx in (-0.24, 0.24):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.055, depth=0.46, vertices=20, location=(sx, 0, 1.08))
        arm = bpy.context.active_object
        sc.add_bevel_smooth(arm, 0.015, 2)
        arm.data.materials.append(mat_shirt)

    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.125, segments=32, ring_count=20, location=(0, 0, 1.56))
    head = bpy.context.active_object
    head.scale = (0.92, 0.95, 1.08)
    for poly in head.data.polygons:
        poly.use_smooth = True
    head.data.materials.append(mat_skin)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -0.125, 1.59))
    goggles = bpy.context.active_object
    goggles.scale = (0.19, 0.03, 0.055)
    sc.add_bevel_smooth(goggles, 0.008, 2)
    goggles.data.materials.append(mat_glass)

    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.142, segments=32, ring_count=16, location=(0, 0, 1.63))
    hat = bpy.context.active_object
    hat.scale = (1.02, 1.16, 0.78)
    hat.data.materials.append(mat_hat)

    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.095, segments=28, ring_count=18, location=(0, 0, 1.98))
    bulb = bpy.context.active_object
    bulb.data.materials.append(mat_bulb)

    for f in range(1, n_frames + 1):
        u = f / n_frames
        pop = min(1.0, max(0.0, (u - 0.18) / 0.25))
        s = max(0.05, pop + math.sin(pop * math.pi) * 0.18)
        _keyframe_loc_rot(bulb, f, loc=(0, 0, 1.90 + pop * 0.12), scale=(s, s, s))

    cam, tgt = sc.setup_camera_dof(scene, "CAM_06", (-0.35, -1.82, 1.54), (0, 0, 1.52), lens=44, fstop=3.2)
    _animate_camera(cam, tgt, n_frames, (-0.35, -1.82, 1.54), (0.25, -1.55, 1.58), (0, 0, 1.52), (0, 0, 1.52))


def shot_07(scene, n_frames, fps):
    sc.setup_studio_world(scene, "studio-sky")
    sc.setup_three_point_lights(scene, (0, 0, 0.88))
    sc.add_studio_floor(scene, 0.0)
    build_wooden_table()
    glass, _ = add_cooktop(0.76, cutaway=0.0)
    for f in range(1, n_frames + 1):
        u = min(1.0, max(0.0, (f / n_frames - 0.12) / 0.55))
        _keyframe_loc_rot(glass, f, loc=(u * 0.56, 0, 0.875 + u * 0.06))
    cam, tgt = sc.setup_camera_dof(scene, "CAM_07", (-0.7, -1.38, 1.48), (0, 0, 0.88), lens=40, fstop=3.5)
    _animate_camera(cam, tgt, n_frames, (-0.7, -1.38, 1.48), (0.42, -1.12, 1.62), (0, 0, 0.88), (0, 0, 0.88))


def shot_08(scene, n_frames, fps):
    sc.setup_studio_world(scene, "studio-sky")
    sc.setup_three_point_lights(scene, (0, 0, 1.15))
    sc.add_studio_floor(scene, 0.0)
    build_wooden_table()
    add_cooktop(0.76, cutaway=1.0)
    rings = add_field_rings(5, 0.86, 0.36)

    mat_txt = sc.make_pbr_material("MAT_HudText", base_color=(0.25, 0.85, 1.0, 1.0), emission_color=(0.22, 0.78, 1.0, 1.0), emission_strength=4.5)
    txt_data = bpy.data.curves.new(type="FONT", name="HUD_Counter")
    txt_data.body = "20,000\nTIMES/SEC"
    txt_data.align_x = "CENTER"
    txt_data.extrude = 0.015
    txt_data.bevel_depth = 0.003
    txt_obj = bpy.data.objects.new("HUD_Counter_Obj", txt_data)
    txt_obj.location = (0, 0, 1.38)
    txt_obj.rotation_euler = (math.radians(90), 0, 0)
    txt_obj.scale = (0.24, 0.24, 0.24)
    txt_obj.data.materials.append(mat_txt)
    _link(txt_obj)

    for f in range(1, n_frames + 1):
        t = f / fps
        for i, r in enumerate(rings):
            p = (t * 1.6 + i / len(rings)) % 1.0
            sc_xy = 0.65 + p * 0.8
            _keyframe_loc_rot(r, f, loc=(0, 0, 0.86 + p * 0.34), scale=(sc_xy, sc_xy, 1.0))

    cam, tgt = sc.setup_camera_dof(scene, "CAM_08", (-0.32, -1.42, 1.24), (0, 0, 1.16), lens=40, fstop=3.4)
    _animate_camera(cam, tgt, n_frames, (-0.32, -1.42, 1.24), (0.24, -1.24, 1.32), (0, 0, 1.16), (0, 0, 1.16))


def shot_09(scene, n_frames, fps):
    sc.setup_studio_world(scene, "studio-sky")
    sc.setup_three_point_lights(scene, (0, 0, 0.95))
    sc.add_studio_floor(scene, 0.0)
    build_wooden_table()
    add_cooktop(0.76, cutaway=0.15)
    pan, _ = build_cast_iron_pan(0, 0, 1.35, heat_strength=2.6)
    rings = add_field_rings(4, 0.87, 0.18)
    for f in range(1, n_frames + 1):
        t = f / fps
        u = min(1.0, t / 0.95)
        _keyframe_loc_rot(pan, f, loc=(0, 0, 1.35 - 0.46 * (1 - (1 - u) ** 3)))
        for i, r in enumerate(rings):
            p = (t * 1.4 + i / len(rings)) % 1.0
            sc_xy = 0.7 + p * 0.7
            _keyframe_loc_rot(r, f, loc=(0, 0, 0.87 + p * 0.16), scale=(sc_xy, sc_xy, 1.0))
    cam, tgt = sc.setup_camera_dof(scene, "CAM_09", (0.55, -1.42, 1.36), (0, 0, 0.95), lens=42, fstop=3.2)
    _animate_camera(cam, tgt, n_frames, (0.55, -1.42, 1.36), (-0.35, -1.15, 1.24), (0, 0, 0.95), (0, 0, 0.95))


def shot_10(scene, n_frames, fps):
    sc.setup_studio_world(scene, "studio-sky")
    sc.setup_three_point_lights(scene, (0, 0, 1.0))
    sc.add_studio_floor(scene, 0.0)
    build_wooden_table()
    add_cooktop(0.76, cutaway=0.0)
    build_cast_iron_pan(0, 0, 0.89, heat_strength=3.6)
    cam, tgt = sc.setup_camera_dof(scene, "CAM_10", (-0.25, -1.22, 1.38), (0, 0, 1.0), lens=40, fstop=3.4)
    _animate_camera(cam, tgt, n_frames, (-0.25, -1.22, 1.38), (0.15, -1.85, 1.62), (0, 0, 1.0), (0, 0, 1.0))


SHOT_BUILDERS = [
    shot_01,
    shot_02,
    shot_03,
    shot_04,
    shot_05,
    shot_06,
    shot_07,
    shot_08,
    shot_09,
    shot_10,
]
