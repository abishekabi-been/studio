"""
Headless Blender 4.x (`bpy`) procedural studio core for AutoShorts Studio.
Supports all three calibrated tracks:
  - `zackdfilms-3d` (studio-sky / space)
  - `mega-engineering-3d` (alpine daylight / subterranean magma / orbital)
  - `blocky-3d-story` (act1_daylight / act2_underground / act3_climax)
"""

import math
import bpy


def _set_input(node, candidates, value):
    for name in candidates:
        if name in node.inputs:
            node.inputs[name].default_value = value
            return True
    return False


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    if not scene.world:
        scene.world = bpy.data.worlds.new("StudioWorld")
    return scene


def enable_cycles_gpu(scene):
    """Auto-detect Cycles GPU backend: CUDA (precompiled T4 cubin) -> OPTIX -> CPU fallback."""
    scene.render.engine = "CYCLES"
    try:
        cprefs = bpy.context.preferences.addons["cycles"].preferences
    except Exception:
        scene.cycles.device = "CPU"
        print("[Blender] Cycles compute device: CPU (cycles prefs unavailable)")
        return "CPU"

    for backend in ("CUDA", "OPTIX"):
        try:
            cprefs.compute_device_type = backend
            cprefs.get_devices()
            gpu_devices = [d for d in cprefs.devices if d.type == backend]
            if gpu_devices:
                for d in cprefs.devices:
                    d.use = d.type == backend
                scene.cycles.device = "GPU"
                names = ", ".join(d.name for d in gpu_devices)
                print(f"[Blender] Cycles compute device: {backend} ({len(gpu_devices)} GPU: {names})")
                return backend
        except Exception:
            continue

    try:
        cprefs.compute_device_type = "NONE"
    except Exception:
        pass
    scene.cycles.device = "CPU"
    print("[Blender] Cycles compute device: CPU (no GPU device detected)")
    return "CPU"


def configure_cycles_agx(
    scene,
    res_x=720,
    res_y=1280,
    fps=30,
    samples=16,
    high_contrast=False,
):
    enable_cycles_gpu(scene)
    scene.cycles.samples = int(samples)
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.05
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
        scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
        scene.cycles.denoising_use_gpu = True
    except Exception:
        pass
    try:
        scene.cycles.use_light_tree = True
    except Exception:
        pass
    scene.render.use_persistent_data = True
    scene.cycles.max_bounces = 3
    scene.cycles.diffuse_bounces = 1
    scene.cycles.glossy_bounces = 1
    scene.cycles.transmission_bounces = 2
    scene.cycles.volume_bounces = 0
    scene.cycles.transparent_max_bounces = 3

    scene.render.resolution_x = int(res_x)
    scene.render.resolution_y = int(res_y)
    scene.render.resolution_percentage = 100
    scene.render.fps = int(fps)

    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - High Contrast" if high_contrast else "AgX - Medium High Contrast"
    except Exception:
        try:
            scene.view_settings.view_transform = "Filmic"
            scene.view_settings.look = "Medium High Contrast"
        except Exception:
            pass
    scene.view_settings.exposure = 0.2


def setup_studio_world(scene, mode="studio-sky"):
    world = scene.world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    if mode == "space":
        tex_coord = nt.nodes.new("ShaderNodeTexCoord")
        vor = nt.nodes.new("ShaderNodeTexVoronoi")
        vor.inputs["Scale"].default_value = 95.0
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.0
        ramp.color_ramp.elements[0].color = (0.98, 0.99, 1.0, 1.0)
        ramp.color_ramp.elements[1].position = 0.05
        ramp.color_ramp.elements[1].color = (0.006, 0.012, 0.032, 1.0)
        nt.links.new(tex_coord.outputs["Generated"], vor.inputs["Vector"])
        nt.links.new(vor.outputs["Distance"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 1.0
        return

    if mode == "act2_underground":
        bg.inputs["Color"].default_value = (0.018, 0.016, 0.024, 1.0)
        bg.inputs["Strength"].default_value = 0.55
        return

    if mode == "act3_climax":
        tex_coord = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.38
        ramp.color_ramp.elements[0].color = (0.85, 0.28, 0.12, 1.0)
        ramp.color_ramp.elements[1].position = 0.78
        ramp.color_ramp.elements[1].color = (0.24, 0.07, 0.22, 1.0)
        nt.links.new(tex_coord.outputs["Generated"], sep.inputs["Vector"])
        nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 1.05
        return

    # studio-sky / act1_daylight / alpine-daylight
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.36
    ramp.color_ramp.elements[0].color = (0.34, 0.68, 0.98, 1.0) if mode == "alpine" else (0.31, 0.64, 0.97, 1.0)
    ramp.color_ramp.elements[1].position = 0.80
    ramp.color_ramp.elements[1].color = (0.07, 0.34, 0.86, 1.0)
    nt.links.new(tex_coord.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 1.15


def setup_three_point_lights(scene, target_loc=(0.0, 0.0, 1.0), key_energy=480.0, rim_energy=640.0, fill_energy=155.0):
    col = bpy.data.collections.get("COL_Lights")
    if not col:
        col = bpy.data.collections.new("COL_Lights")
        scene.collection.children.link(col)

    target = bpy.data.objects.new("EMPTY_LightTarget", None)
    target.location = target_loc
    col.objects.link(target)

    def add_area(name, loc, energy, size, color):
        ldata = bpy.data.lights.new(name=name, type="AREA")
        ldata.energy = energy
        ldata.size = size
        ldata.color = color
        lobj = bpy.data.objects.new(name, ldata)
        lobj.location = loc
        col.objects.link(lobj)
        c = lobj.constraints.new(type="TRACK_TO")
        c.target = target
        c.track_axis = "TRACK_NEGATIVE_Z"
        c.up_axis = "UP_Y"
        return lobj

    add_area("LGT_Key_Main", (-2.6, -2.8, 3.8), energy=key_energy, size=2.6, color=(1.0, 0.97, 0.92))
    add_area("LGT_Fill_Soft", (3.2, -2.4, 2.3), energy=fill_energy, size=4.4, color=(0.82, 0.93, 1.0))
    add_area("LGT_Rim_Back", (1.2, 3.2, 3.0), energy=rim_energy, size=2.0, color=(0.88, 0.96, 1.0))
    return target


def setup_3act_lighting(scene, act="act1_daylight", target_loc=(0.0, 0.0, 1.0)):
    setup_studio_world(scene, act)
    if act == "act2_underground":
        return setup_three_point_lights(scene, target_loc, key_energy=140.0, rim_energy=320.0, fill_energy=55.0)
    if act == "act3_climax":
        return setup_three_point_lights(scene, target_loc, key_energy=340.0, rim_energy=750.0, fill_energy=110.0)
    return setup_three_point_lights(scene, target_loc, key_energy=520.0, rim_energy=620.0, fill_energy=165.0)


def setup_silo_lighting(scene, preset="silo_industrial", target_loc=(0.0, 0.0, 1.0)):
    """4 Silo-style lighting presets: silo_industrial, wasteland_gray, airlock_bloom, valley_daylight."""
    world = scene.world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    if preset == "wasteland_gray":
        bg.inputs["Color"].default_value = (0.34, 0.35, 0.36, 1.0)
        bg.inputs["Strength"].default_value = 0.9
        return setup_three_point_lights(scene, target_loc, key_energy=280.0, rim_energy=360.0, fill_energy=140.0)
    if preset == "airlock_bloom":
        bg.inputs["Color"].default_value = (0.28, 0.32, 0.40, 1.0)
        bg.inputs["Strength"].default_value = 0.55
        return setup_three_point_lights(scene, target_loc, key_energy=300.0, rim_energy=520.0, fill_energy=90.0)
    if preset == "valley_daylight":
        setup_studio_world(scene, "studio-sky")
        for n in nt.nodes:
            if n.type == "BACKGROUND":
                n.inputs["Strength"].default_value = 0.55
        # Add crisp warm directional sun light for rich shadows and vivid grass/sky contrast
        col = bpy.data.collections.get("COL_Lights") or bpy.data.collections.new("COL_Lights")
        if col.name not in scene.collection.children:
            scene.collection.children.link(col)
        sun_d = bpy.data.lights.new(name="LGT_ValleySun", type="SUN")
        sun_d.energy = 3.6
        sun_d.angle = math.radians(2.5)
        sun_d.color = (1.0, 0.96, 0.88)
        sun_o = bpy.data.objects.new("LGT_ValleySun", sun_d)
        sun_o.rotation_euler = (math.radians(48), math.radians(-18), math.radians(28))
        col.objects.link(sun_o)
        return setup_three_point_lights(scene, target_loc, key_energy=220.0, rim_energy=280.0, fill_energy=70.0)
    # silo_industrial
    bg.inputs["Color"].default_value = (0.04, 0.05, 0.07, 1.0)
    bg.inputs["Strength"].default_value = 0.65
    return setup_three_point_lights(scene, target_loc, key_energy=220.0, rim_energy=420.0, fill_energy=85.0)


def make_pbr_material(
    name,
    base_color=(0.5, 0.5, 0.5, 1.0),
    metallic=0.0,
    roughness=0.4,
    bump_strength=0.08,
    noise_scale=22.0,
    rough_var=0.08,
    emission_color=(0.0, 0.0, 0.0, 1.0),
    emission_strength=0.0,
    coat_weight=0.0,
    transmission=0.0,
    subsurface=0.0,
    alpha=1.0,
):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    _set_input(bsdf, ["Base Color"], base_color)
    _set_input(bsdf, ["Metallic"], metallic)
    _set_input(bsdf, ["Emission Color", "Emission"], emission_color)
    _set_input(bsdf, ["Emission Strength"], emission_strength)
    _set_input(bsdf, ["Coat Weight", "Clearcoat"], coat_weight)
    _set_input(bsdf, ["Transmission Weight", "Transmission"], transmission)
    _set_input(bsdf, ["Subsurface Weight", "Subsurface"], subsurface)
    _set_input(bsdf, ["Alpha"], alpha)

    if bump_strength > 0 or rough_var > 0:
        tex_coord = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = noise_scale
        noise.inputs["Detail"].default_value = 6.0
        noise.inputs["Roughness"].default_value = 0.62
        nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])

        if rough_var > 0:
            mr = nt.nodes.new("ShaderNodeMapRange")
            mr.inputs["From Min"].default_value = 0.2
            mr.inputs["From Max"].default_value = 0.8
            mr.inputs["To Min"].default_value = max(0.02, roughness - rough_var)
            mr.inputs["To Max"].default_value = min(0.98, roughness + rough_var)
            nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
            nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
        else:
            _set_input(bsdf, ["Roughness"], roughness)

        if bump_strength > 0:
            bump = nt.nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = bump_strength
            bump.inputs["Distance"].default_value = 0.015
            nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
            nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    else:
        _set_input(bsdf, ["Roughness"], roughness)

    if alpha < 1.0:
        try:
            mat.blend_method = "BLEND"
        except Exception:
            pass

    return mat


def make_text_3d(name, body, loc=(0, 0, 1.0), rot_deg=(90, 0, 0), scale=0.22, mat=None, extrude=0.015, align_x="CENTER"):
    txt_data = bpy.data.curves.new(type="FONT", name=name)
    txt_data.body = body
    txt_data.align_x = align_x
    txt_data.extrude = extrude
    txt_data.bevel_depth = extrude * 0.22
    txt_obj = bpy.data.objects.new(name, txt_data)
    txt_obj.location = loc
    txt_obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    txt_obj.scale = (scale, scale, scale)
    if mat:
        txt_obj.data.materials.append(mat)
    bpy.context.scene.collection.objects.link(txt_obj)
    return txt_obj


def add_bevel_smooth(obj, width=0.008, segments=3):
    if obj.type == "MESH":
        for poly in obj.data.polygons:
            poly.use_smooth = True
        bev = obj.modifiers.new(name="Bevel", type="BEVEL")
        bev.width = width
        bev.segments = segments
        bev.limit_method = "ANGLE"
        bev.angle_limit = math.radians(30)
    return obj


def setup_camera_dof(scene, name="CAM_Main", loc=(0.0, -2.0, 1.3), target_loc=(0.0, 0.0, 1.0), lens=42.0, fstop=3.2):
    col = bpy.data.collections.get("COL_Cameras")
    if not col:
        col = bpy.data.collections.new("COL_Cameras")
        scene.collection.children.link(col)

    target = bpy.data.objects.new(f"EMPTY_Target_{name}", None)
    target.location = target_loc
    col.objects.link(target)

    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = lens
    cam_data.clip_start = 0.02
    cam_data.clip_end = 250.0
    cam_data.dof.use_dof = True
    cam_data.dof.focus_object = target
    cam_data.dof.aperture_fstop = fstop

    cam_obj = bpy.data.objects.new(name, cam_data)
    cam_obj.location = loc
    col.objects.link(cam_obj)

    c = cam_obj.constraints.new(type="TRACK_TO")
    c.target = target
    c.track_axis = "TRACK_NEGATIVE_Z"
    c.up_axis = "UP_Y"

    scene.camera = cam_obj
    return cam_obj, target


def add_studio_floor(scene, z=0.0, color=(0.30, 0.58, 0.88, 1.0)):
    bpy.ops.mesh.primitive_plane_add(size=36.0, location=(0.0, 0.0, z))
    floor = bpy.context.active_object
    floor.name = "StudioFloor"
    floor.data.materials.append(
        make_pbr_material(
            "MAT_StudioFloor",
            base_color=color,
            roughness=0.72,
            bump_strength=0.01,
            rough_var=0.05,
        )
    )
    return floor


def setup_goopie_lighting(scene, preset="bright_town_day"):
    """5 lighting presets calibrated to @goopie_yt bright toy-3D & high-contrast storytelling."""
    col = bpy.data.collections.get("COL_Lighting")
    if not col:
        col = bpy.data.collections.new("COL_Lighting")
        scene.collection.children.link(col)
    for obj in list(col.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    world = scene.world or bpy.data.worlds.new("GoopieWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    def _add_sun(name, rot_deg, energy, color, angle_deg=3.0):
        ld = bpy.data.lights.new(name=name, type="SUN")
        ld.energy = energy
        ld.color = color
        ld.angle = math.radians(angle_deg)
        lo = bpy.data.objects.new(name, ld)
        lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        col.objects.link(lo)
        return lo

    def _add_area(name, loc, rot_deg, energy, size, color):
        ld = bpy.data.lights.new(name=name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        col.objects.link(lo)
        return lo

    if preset == "bright_town_day":
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.0
        ramp.color_ramp.elements[0].color = (0.52, 0.84, 1.0, 1.0)
        ramp.color_ramp.elements[1].position = 0.65
        ramp.color_ramp.elements[1].color = (0.18, 0.62, 0.98, 1.0)
        nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 3.2
        noise.inputs["Detail"].default_value = 4.0
        nt.links.new(tc.outputs["Generated"], noise.inputs["Vector"])
        cr_cloud = nt.nodes.new("ShaderNodeValToRGB")
        cr_cloud.color_ramp.elements[0].position = 0.56
        cr_cloud.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
        cr_cloud.color_ramp.elements[1].position = 0.72
        cr_cloud.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
        nt.links.new(noise.outputs["Fac"], cr_cloud.inputs["Fac"])
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.inputs[7].default_value = (0.98, 0.99, 1.0, 1.0)
        nt.links.new(cr_cloud.outputs["Color"], mix.inputs[0])
        nt.links.new(ramp.outputs["Color"], mix.inputs[6])
        nt.links.new(mix.outputs[2], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 0.68
        _add_sun("LGT_GoopieSun", (46, 12, -32), energy=3.4, color=(1.0, 0.96, 0.88), angle_deg=3.0)
        _add_area("LGT_SkyFill", (-2.5, -4.0, 3.8), (58, 0, -25), energy=35, size=5.0, color=(0.82, 0.92, 1.0))

    elif preset == "warm_interior":
        bg.inputs["Color"].default_value = (0.88, 0.85, 0.80, 1.0)
        bg.inputs["Strength"].default_value = 0.42
        _add_area("LGT_CeilingMain", (0.0, -0.8, 3.4), (0, 0, 0), energy=115, size=3.4, color=(1.0, 0.96, 0.88))
        _add_area("LGT_RoomBounce", (0.0, -3.6, 1.5), (78, 0, 0), energy=55, size=3.2, color=(0.94, 0.96, 1.0))
        _add_area("LGT_WarmRim", (2.6, 1.4, 2.3), (55, 0, 140), energy=45, size=2.0, color=(1.0, 0.85, 0.65))

    elif preset == "golden_sunset":
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.0
        ramp.color_ramp.elements[0].color = (1.0, 0.45, 0.30, 1.0)
        e_mid = ramp.color_ramp.elements.new(0.42)
        e_mid.color = (0.78, 0.34, 0.72, 1.0)
        ramp.color_ramp.elements[2].position = 0.85
        ramp.color_ramp.elements[2].color = (0.20, 0.16, 0.48, 1.0)
        nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 1.05
        _add_sun("LGT_SunsetKey", (68, 8, -38), energy=3.6, color=(1.0, 0.74, 0.46), angle_deg=3.5)
        _add_area("LGT_SunsetFill", (-2.8, -3.5, 2.4), (62, 0, -35), energy=55, size=4.0, color=(0.76, 0.68, 1.0))

    elif preset == "suspense_night":
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.0
        ramp.color_ramp.elements[0].color = (0.14, 0.10, 0.34, 1.0)
        ramp.color_ramp.elements[1].position = 0.75
        ramp.color_ramp.elements[1].color = (0.04, 0.05, 0.18, 1.0)
        nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 0.85
        _add_sun("LGT_MoonRim", (52, -14, 138), energy=2.1, color=(0.56, 0.72, 1.0), angle_deg=2.6)
        _add_area("LGT_NightFill", (0.0, -3.8, 1.8), (74, 0, 0), energy=28, size=3.5, color=(0.45, 0.56, 0.92))

    else:  # contrast_drab
        bg.inputs["Color"].default_value = (0.42, 0.40, 0.37, 1.0)
        bg.inputs["Strength"].default_value = 0.75
        _add_sun("LGT_DrabSun", (52, 14, -28), energy=2.4, color=(0.88, 0.85, 0.80), angle_deg=5.0)
        _add_area("LGT_DrabFill", (-2.0, -3.5, 2.5), (65, 0, -20), energy=35, size=4.0, color=(0.68, 0.67, 0.63))

    try:
        scene.view_settings.look = "AgX - High Contrast"
        scene.view_settings.exposure = -0.12
    except Exception:
        pass


def make_cobblestone_material(name="MAT_Cobblestone", scale=8.0, tint=(0.44, 0.46, 0.50, 1.0)):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "DISTANCE_TO_EDGE"
    vor.inputs["Scale"].default_value = scale
    vor.inputs["Randomness"].default_value = 0.72
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.04
    ramp.color_ramp.elements[0].color = (0.18, 0.19, 0.22, 1.0)
    ramp.color_ramp.elements[1].position = 0.14
    ramp.color_ramp.elements[1].color = tint
    nt.links.new(vor.outputs["Distance"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    _set_input(bsdf, ["Roughness"], 0.68)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.02
    nt.links.new(vor.outputs["Distance"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_brick_runner_material(name="MAT_BrickRunner", brick_col=(0.66, 0.20, 0.18, 1.0), mortar_col=(0.38, 0.34, 0.32, 1.0), scale=6.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.inputs["Color1"].default_value = brick_col
    brick.inputs["Color2"].default_value = (brick_col[0] * 0.82, brick_col[1] * 0.82, brick_col[2] * 0.82, 1.0)
    brick.inputs["Mortar"].default_value = mortar_col
    brick.inputs["Scale"].default_value = scale
    brick.inputs["Mortar Size"].default_value = 0.03
    nt.links.new(tc.outputs["Object"], brick.inputs["Vector"])
    nt.links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])
    _set_input(bsdf, ["Roughness"], 0.65)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.16
    bump.inputs["Distance"].default_value = 0.015
    nt.links.new(brick.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_striped_wallpaper_material(name="MAT_Wallpaper", c1=(0.56, 0.74, 0.96, 1.0), c2=(0.44, 0.64, 0.90, 1.0), scale=12.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "X"
    wave.wave_profile = "SAW"
    wave.inputs["Scale"].default_value = scale
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = c1
    ramp.color_ramp.elements[1].position = 0.5
    ramp.color_ramp.elements[1].color = c2
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    _set_input(bsdf, ["Roughness"], 0.62)
    return mat


def make_hardwood_planks_material(name="MAT_Hardwood", c1=(0.52, 0.30, 0.14, 1.0), c2=(0.40, 0.22, 0.10, 1.0), scale=4.0):
    return make_brick_runner_material(name=name, brick_col=c1, mortar_col=c2, scale=scale)


def make_tatami_material(name="MAT_Tatami", scale=2.2):
    return make_brick_runner_material(
        name=name,
        brick_col=(0.82, 0.78, 0.44, 1.0),
        mortar_col=(0.14, 0.22, 0.14, 1.0),
        scale=scale,
    )


def make_textured_grass_material(name="MAT_TexturedGrass", c_dark=(0.10, 0.38, 0.10, 1.0), c_bright=(0.24, 0.62, 0.16, 1.0)):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 9.0
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.68
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.32
    ramp.color_ramp.elements[0].color = c_dark
    ramp.color_ramp.elements[1].position = 0.68
    ramp.color_ramp.elements[1].color = c_bright
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    _set_input(bsdf, ["Roughness"], 0.78)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.025
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat
