"""
Mega-Engineering 3D Procedural Kit (`engines/blender-studio/mega_eng_kit.py`)
Modeled on the `@AETHELFANTASYFILMS` Moving Mount Everest reference benchmark:
  - Displaced snow-capped mountain cylinders + dark volcanic crust + magma veins
  - Vertical glowing measurement brackets (e.g. `33,029 ft`)
  - Lattice tower cranes & steel wire-mesh wrap
  - Circular thermal drill laser rings + spark emitters
  - Copper-wound horseshoe electromagnets, crackling electric arcs, green lift arrows
  - Steel maglev platforms on tracks
  - Ocean surface + hollow green/steel ballast-tank cutaways
  - Orbital Earth timelapse globe with carved continental progress trail
"""

import math
import bpy
import studio_core as sc


def _link(obj):
    if obj.name not in bpy.context.scene.collection.objects:
        bpy.context.scene.collection.objects.link(obj)
    return obj


def make_magma_crust_material(name="MAT_MagmaCrust"):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "DISTANCE_TO_EDGE"
    vor.inputs["Scale"].default_value = 9.5

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (1.0, 0.25, 0.02, 1.0)
    ramp.color_ramp.elements[1].position = 0.08
    ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 26.0
    noise.inputs["Detail"].default_value = 6.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.35

    bsdf.inputs["Base Color"].default_value = (0.07, 0.075, 0.085, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.85

    nt.links.new(tex_coord.outputs["Object"], vor.inputs["Vector"])
    nt.links.new(vor.outputs["Distance"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 4.5

    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def build_displaced_mountain_slab(loc=(0, 0, 0), radius=1.2, crust_height=1.1, peak_height=0.95, magma_base=True):
    root = bpy.data.objects.new("Everest_Slab_Root", None)
    root.location = loc
    _link(root)

    mat_rock = sc.make_pbr_material(
        "MAT_CrustRock",
        base_color=(0.14, 0.14, 0.16, 1.0),
        roughness=0.86,
        bump_strength=0.28,
        noise_scale=18.0,
    )
    mat_snow = sc.make_pbr_material(
        "MAT_MountainSnow",
        base_color=(0.90, 0.94, 0.98, 1.0),
        roughness=0.45,
        bump_strength=0.14,
        noise_scale=22.0,
    )

    # Lower rock crust cylinder
    bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=crust_height, vertices=48, location=(0, 0, crust_height * 0.5))
    cyl = bpy.context.active_object
    cyl.data.materials.append(make_magma_crust_material() if magma_base else mat_rock)
    sc.add_bevel_smooth(cyl, 0.015, 2)
    cyl.parent = root

    # Displaced alpine peak on top
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=28, y_subdivisions=28, size=radius * 1.85, location=(0, 0, crust_height))
    peak = bpy.context.active_object
    for v in peak.data.vertices:
        r = math.hypot(v.co.x, v.co.y) / radius
        if r > 0.96:
            v.co.z = 0.0
            v.co.x *= 0.96 / max(r, 1e-4)
            v.co.y *= 0.96 / max(r, 1e-4)
        else:
            ridge = math.exp(-r * r * 3.2) * peak_height
            crag = (
                math.sin(v.co.x * 5.2 + 0.4) * math.cos(v.co.y * 4.6) * 0.14
                + math.sin(v.co.x * 11.0 - v.co.y * 8.0) * 0.06
            ) * max(0.0, 1.0 - r)
            v.co.z = max(0.02, ridge + crag)
    for p in peak.data.polygons:
        p.use_smooth = True
    peak.data.materials.append(mat_snow)
    peak.parent = root
    return root


def build_dimension_bracket(label_text="33,029 ft", loc=(1.35, 0.0, 0.0), height=1.2, color=(0.18, 0.95, 0.35, 1.0)):
    mat = sc.make_pbr_material("MAT_DimBracket", base_color=color, emission_color=color, emission_strength=3.8, roughness=0.2)
    grp = bpy.data.objects.new("DimBracket_Root", None)
    grp.location = loc
    _link(grp)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, height * 0.5))
    bar = bpy.context.active_object
    bar.scale = (0.035, 0.035, height)
    bar.data.materials.append(mat)
    bar.parent = grp

    for zt in (0.0, height):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-0.09, 0, zt))
        tick = bpy.context.active_object
        tick.scale = (0.20, 0.035, 0.035)
        tick.data.materials.append(mat)
        tick.parent = grp

    txt = sc.make_text_3d("DimBracket_Text", label_text, loc=(loc[0] + 0.18, loc[1], loc[2] + height * 0.45), rot_deg=(90, 0, 0), scale=0.20, mat=mat, align_x="LEFT")
    return grp, txt


def build_tower_crane(loc=(1.6, 0.3, 0.0), height=2.6, rot_z=0.3):
    mat_crane = sc.make_pbr_material("MAT_CraneRed", base_color=(0.88, 0.14, 0.10, 1.0), metallic=0.5, roughness=0.35)
    grp = bpy.data.objects.new("TowerCrane_Root", None)
    grp.location = loc
    grp.rotation_euler = (0, 0, rot_z)
    _link(grp)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, height * 0.5))
    mast = bpy.context.active_object
    mast.scale = (0.11, 0.11, height)
    sc.add_bevel_smooth(mast, 0.006, 2)
    mast.data.materials.append(mat_crane)
    mast.parent = grp

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-0.85, 0, height))
    jib = bpy.context.active_object
    jib.scale = (2.3, 0.09, 0.09)
    sc.add_bevel_smooth(jib, 0.005, 2)
    jib.data.materials.append(mat_crane)
    jib.parent = grp
    return grp


def build_steel_mesh_wrap(loc=(0, 0, 0.55), radius=1.24, height=1.12):
    mat_wire = sc.make_pbr_material("MAT_SteelMesh", base_color=(0.15, 0.17, 0.20, 1.0), metallic=0.92, roughness=0.25)
    bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=height, vertices=24, location=loc)
    mesh_obj = bpy.context.active_object
    wf = mesh_obj.modifiers.new("Wireframe", type="WIREFRAME")
    wf.thickness = 0.018
    wf.use_replace = True
    mesh_obj.data.materials.append(mat_wire)
    return mesh_obj


def build_thermal_drill_ring(radius=1.45, z=0.18, count=12):
    mat_rig = sc.make_pbr_material("MAT_DrillRig", base_color=(0.75, 0.50, 0.22, 1.0), metallic=0.7, roughness=0.36)
    mat_beam = sc.make_pbr_material("MAT_LaserBeam", base_color=(1.0, 0.32, 0.05, 1.0), emission_color=(1.0, 0.28, 0.02, 1.0), emission_strength=6.0)
    rigs = []
    for i in range(count):
        ang = (i / count) * math.tau
        px, py = math.cos(ang) * radius, math.sin(ang) * radius
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(px, py, z))
        rig = bpy.context.active_object
        rig.scale = (0.32, 0.14, 0.14)
        rig.rotation_euler = (0, 0, ang)
        sc.add_bevel_smooth(rig, 0.006, 2)
        rig.data.materials.append(mat_rig)

        bpy.ops.mesh.primitive_cylinder_add(
            radius=0.024,
            depth=0.45,
            vertices=12,
            location=(math.cos(ang) * (radius - 0.35), math.sin(ang) * (radius - 0.35), z),
            rotation=(0, math.radians(90), ang),
        )
        beam = bpy.context.active_object
        beam.data.materials.append(mat_beam)
        rigs.append((rig, beam))
    return rigs


def build_electromagnet_bay(count=4):
    mat_red = sc.make_pbr_material("MAT_EmRed", base_color=(0.82, 0.12, 0.12, 1.0), roughness=0.3, coat_weight=0.4)
    mat_copper = sc.make_pbr_material("MAT_EmCopper", base_color=(0.86, 0.44, 0.18, 1.0), metallic=0.95, roughness=0.22)
    mat_arc = sc.make_pbr_material("MAT_ElectricArc", base_color=(0.45, 0.88, 1.0, 1.0), emission_color=(0.35, 0.82, 1.0, 1.0), emission_strength=6.5)
    mat_arrow = sc.make_pbr_material("MAT_LiftArrow", base_color=(0.15, 0.95, 0.35, 1.0), emission_color=(0.12, 0.90, 0.30, 1.0), emission_strength=3.6)

    mags = []
    arcs = []
    arrows = []
    spacing = 0.85
    start_x = -0.5 * (count - 1) * spacing

    for i in range(count):
        cx = start_x + i * spacing
        for side_dx in (-0.18, 0.18):
            bpy.ops.mesh.primitive_cylinder_add(radius=0.075, depth=0.44, vertices=24, location=(cx + side_dx, 0, 1.0))
            col = bpy.context.active_object
            sc.add_bevel_smooth(col, 0.008, 2)
            col.data.materials.append(mat_red)
            bpy.ops.mesh.primitive_cylinder_add(radius=0.095, depth=0.22, vertices=24, location=(cx + side_dx, 0, 0.92))
            coil = bpy.context.active_object
            coil.data.materials.append(mat_copper)

        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(cx, 0, 1.24))
        yoke = bpy.context.active_object
        yoke.scale = (0.50, 0.16, 0.12)
        sc.add_bevel_smooth(yoke, 0.015, 2)
        yoke.data.materials.append(mat_red)
        mags.append(yoke)

        # Upward green lift arrow under each electromagnet
        bpy.ops.mesh.primitive_cone_add(radius1=0.07, depth=0.22, vertices=16, location=(cx, 0, 0.48))
        arr = bpy.context.active_object
        arr.data.materials.append(mat_arrow)
        arrows.append(arr)

        # Electric arc bar between poles
        bpy.ops.mesh.primitive_cylinder_add(radius=0.014, depth=0.42, vertices=8, location=(cx, 0, 0.68), rotation=(0, math.radians(90), 0))
        arc = bpy.context.active_object
        arc.data.materials.append(mat_arc)
        arcs.append(arc)

    return mags, arcs, arrows


def build_maglev_tracks_platform(loc=(0, 0, 0.0), radius=1.25):
    mat_steel = sc.make_pbr_material("MAT_PlatformSteel", base_color=(0.45, 0.48, 0.52, 1.0), metallic=0.88, roughness=0.32, bump_strength=0.06)
    mat_track = sc.make_pbr_material("MAT_TrackGold", base_color=(0.92, 0.72, 0.12, 1.0), metallic=0.65, roughness=0.32)

    bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=0.42, vertices=36, location=(loc[0], loc[1], loc[2] + 0.36))
    plat = bpy.context.active_object
    sc.add_bevel_smooth(plat, 0.012, 2)
    plat.data.materials.append(mat_steel)

    for sx in (-0.65, 0.0, 0.65):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(loc[0] + sx, loc[1], loc[2] + 0.08))
        rail = bpy.context.active_object
        rail.scale = (0.12, 9.0, 0.14)
        sc.add_bevel_smooth(rail, 0.008, 2)
        rail.data.materials.append(mat_track)
    return plat


def build_ocean_ballast_cutaway(loc=(0, 0, 0.0)):
    mat_ocean = sc.make_pbr_material("MAT_Ocean", base_color=(0.04, 0.24, 0.45, 1.0), roughness=0.14, coat_weight=0.7, bump_strength=0.16, noise_scale=8.0)
    mat_barge = sc.make_pbr_material("MAT_BallastGreen", base_color=(0.24, 0.68, 0.28, 1.0), metallic=0.4, roughness=0.42, bump_strength=0.06)

    bpy.ops.mesh.primitive_plane_add(size=40.0, location=(loc[0], loc[1], loc[2]))
    ocean = bpy.context.active_object
    ocean.data.materials.append(mat_ocean)

    barges = []
    for i in range(10):
        ang = (i / 10.0) * math.tau
        bx, by = loc[0] + math.cos(ang) * 1.45, loc[1] + math.sin(ang) * 1.45
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(bx, by, loc[2] + 0.02))
        b = bpy.context.active_object
        b.scale = (0.65, 0.24, 0.16)
        b.rotation_euler = (0, 0, ang)
        sc.add_bevel_smooth(b, 0.01, 2)
        b.data.materials.append(mat_barge)
        barges.append(b)
    return ocean, barges


def build_orbital_earth(loc=(0, 0, 1.2), radius=1.35):
    mat = bpy.data.materials.new("MAT_EarthOrbital")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.2
    noise.inputs["Detail"].default_value = 7.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.44
    ramp.color_ramp.elements[0].color = (0.04, 0.22, 0.58, 1.0)
    ramp.color_ramp.elements[1].position = 0.56
    ramp.color_ramp.elements[1].color = (0.24, 0.52, 0.22, 1.0)

    bsdf.inputs["Roughness"].default_value = 0.45
    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    bpy.ops.mesh.primitive_uv_sphere_add(radius=radius, segments=48, ring_count=32, location=loc)
    earth = bpy.context.active_object
    for p in earth.data.polygons:
        p.use_smooth = True
    earth.data.materials.append(mat)
    return earth
