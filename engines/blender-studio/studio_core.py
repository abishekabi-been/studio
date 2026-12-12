"""
Headless Blender 4.x (`bpy`) procedural studio core for AutoShorts Studio.
Implements AgX color management, procedural studio-sky / space worlds,
3-point softbox area lighting, Principled BSDF PBR shaders with procedural
noise bump/roughness, beveled smooth meshes, and tracked camera DoF.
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


def configure_cycles_agx(
    scene,
    res_x=540,
    res_y=960,
    fps=24,
    samples=10,
):
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = int(samples)
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.05
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.cycles.transmission_bounces = 2
    scene.cycles.transparent_max_bounces = 4

    scene.render.resolution_x = int(res_x)
    scene.render.resolution_y = int(res_y)
    scene.render.resolution_percentage = 100
    scene.render.fps = int(fps)

    # AgX Color Management
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        try:
            scene.view_settings.view_transform = "Filmic"
            scene.view_settings.look = "Medium High Contrast"
        except Exception:
            pass
    scene.view_settings.exposure = 0.15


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
        vor.inputs["Scale"].default_value = 90.0
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.0
        ramp.color_ramp.elements[0].color = (0.95, 0.97, 1.0, 1.0)
        ramp.color_ramp.elements[1].position = 0.055
        ramp.color_ramp.elements[1].color = (0.008, 0.015, 0.038, 1.0)
        nt.links.new(tex_coord.outputs["Generated"], vor.inputs["Vector"])
        nt.links.new(vor.outputs["Distance"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 1.0
        return

    # Bright @zackdfilms studio sky blue gradient (#59B8FF -> #8ED6FF)
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[0].color = (0.31, 0.62, 0.96, 1.0)  # horizon #8ED6FF-ish linear
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (0.08, 0.36, 0.85, 1.0)  # top studio sky blue
    nt.links.new(tex_coord.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 1.15


def setup_three_point_lights(scene, target_loc=(0.0, 0.0, 1.0)):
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

    add_area("LGT_Key_Main", (-2.6, -2.8, 3.6), energy=420.0, size=2.8, color=(1.0, 0.97, 0.92))
    add_area("LGT_Fill_Soft", (3.0, -2.4, 2.3), energy=170.0, size=4.2, color=(0.86, 0.94, 1.0))
    add_area("LGT_Rim_Back", (1.2, 3.2, 2.9), energy=520.0, size=2.2, color=(0.88, 0.95, 1.0))
    return target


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
        noise.inputs["Detail"].default_value = 5.0
        noise.inputs["Roughness"].default_value = 0.6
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
    cam_data.clip_end = 150.0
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


def add_studio_floor(scene, z=0.0):
    bpy.ops.mesh.primitive_plane_add(size=24.0, location=(0.0, 0.0, z))
    floor = bpy.context.active_object
    floor.name = "StudioFloor"
    floor.data.materials.append(
        make_pbr_material(
            "MAT_StudioFloor",
            base_color=(0.35, 0.62, 0.90, 1.0),
            roughness=0.72,
            bump_strength=0.01,
            rough_var=0.05,
        )
    )
    return floor
