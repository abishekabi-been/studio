"""
Mega-Engineering 3D Procedural Kit (`engines/blender-studio/mega_eng_kit.py`)
Modeled on the `@AETHELFANTASYFILMS` Moving Mount Everest reference benchmark:
  - Stratified dark rock cylinders + fine magma veins + seamless snow peak skirt
  - Vertical glowing measurement brackets (e.g. `33,029 ft`)
  - Tracked hydraulic excavators + truss lattice tower cranes + diamond steel mesh
  - Circular thermal drill laser rings + glowing impact spark clusters
  - Copper-wound horseshoe electromagnets, zigzag cyan electric arcs, volumetric green lift arrows
  - Heavy steel maglev tracks with cross-ties & bolted yellow support columns
  - Ocean surface + bright green ribbed ballast-tank barges + twin nuclear reactor cores
  - Orbital Earth globe with continental bump relief & glowing Pacific route arc
"""

import math
import bpy
import studio_core as sc


def _link(obj):
    if obj.name not in bpy.context.scene.collection.objects:
        bpy.context.scene.collection.objects.link(obj)
    return obj


def make_rock_strata_material(name="MAT_RockStrata", magma_base=False):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tex_coord.outputs["Object"], sep.inputs["Vector"])

    # Horizontal geological rock strata bands
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "Z"
    wave.inputs["Scale"].default_value = 4.2
    wave.inputs["Distortion"].default_value = 3.8
    wave.inputs["Detail"].default_value = 5.0
    nt.links.new(tex_coord.outputs["Object"], wave.inputs["Vector"])

    strata_ramp = nt.nodes.new("ShaderNodeValToRGB")
    strata_ramp.color_ramp.elements[0].position = 0.25
    strata_ramp.color_ramp.elements[0].color = (0.045, 0.048, 0.058, 1.0)
    strata_ramp.color_ramp.elements[1].position = 0.78
    strata_ramp.color_ramp.elements[1].color = (0.135, 0.140, 0.155, 1.0)
    nt.links.new(wave.outputs["Fac"], strata_ramp.inputs["Fac"])
    nt.links.new(strata_ramp.outputs["Color"], bsdf.inputs["Base Color"])

    # Tactile high-frequency rock bump + roughness
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 28.0
    noise.inputs["Detail"].default_value = 7.0
    noise.inputs["Roughness"].default_value = 0.65
    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.42
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.86

    if magma_base:
        # Crisp glowing lava fissures concentrated in the lower half of the crust
        vor = nt.nodes.new("ShaderNodeTexVoronoi")
        vor.feature = "DISTANCE_TO_EDGE"
        vor.inputs["Scale"].default_value = 11.0
        nt.links.new(tex_coord.outputs["Object"], vor.inputs["Vector"])

        mag_ramp = nt.nodes.new("ShaderNodeValToRGB")
        mag_ramp.color_ramp.elements[0].position = 0.0
        mag_ramp.color_ramp.elements[0].color = (1.0, 0.34, 0.03, 1.0)
        mag_ramp.color_ramp.elements[1].position = 0.042
        mag_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
        nt.links.new(vor.outputs["Distance"], mag_ramp.inputs["Fac"])

        nt.links.new(mag_ramp.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 6.5

    return mat


def build_displaced_mountain_slab(loc=(0, 0, 0), radius=1.18, crust_height=1.0, peak_height=0.95, magma_base=False):
    root = bpy.data.objects.new("Everest_Slab_Root", None)
    root.location = loc
    _link(root)

    mat_rock = make_rock_strata_material(
        f"MAT_CrustRock_{'Magma' if magma_base else 'Strata'}",
        magma_base=magma_base,
    )
    mat_snow = sc.make_pbr_material(
        "MAT_MountainSnow",
        base_color=(0.91, 0.95, 0.99, 1.0),
        roughness=0.46,
        bump_strength=0.22,
        noise_scale=28.0,
    )

    # Lower stratified rock crust cylinder (40 verts for clean fast Cycles BVH)
    bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=crust_height, vertices=40, location=(0, 0, crust_height * 0.5))
    cyl = bpy.context.active_object
    cyl.data.materials.append(mat_rock)
    sc.add_bevel_smooth(cyl, 0.015, 2)
    cyl.parent = root

    # Exposed jagged rock rim collar so snow skirt merges cleanly with ZERO dark gap
    bpy.ops.mesh.primitive_cylinder_add(radius=radius * 1.015, depth=0.14, vertices=36, location=(0, 0, crust_height - 0.02))
    collar = bpy.context.active_object
    collar.data.materials.append(make_rock_strata_material("MAT_CollarRock", magma_base=False))
    collar.parent = root

    # Displaced alpine peak seated slightly into the rock collar (z = crust_height - 0.03)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=26, y_subdivisions=26, size=radius * 2.02, location=(0, 0, crust_height - 0.03))
    peak = bpy.context.active_object
    for v in peak.data.vertices:
        r = math.hypot(v.co.x, v.co.y) / (radius * 1.01)
        if r > 0.99:
            v.co.z = -0.04
            v.co.x *= 0.99 / max(r, 1e-4)
            v.co.y *= 0.99 / max(r, 1e-4)
        else:
            ridge = math.exp(-r * r * 2.8) * peak_height
            crag = (
                math.sin(v.co.x * 4.8 + 0.5) * math.cos(v.co.y * 4.4) * 0.16
                + math.sin(v.co.x * 10.5 - v.co.y * 8.2) * 0.07
            ) * max(0.0, 1.0 - r)
            v.co.z = max(0.0, ridge + crag)
    for p in peak.data.polygons:
        p.use_smooth = True
    peak.data.materials.append(mat_snow)
    peak.parent = root
    return root


def build_excavator(loc=(1.65, -0.4, 0.0), rot_z=-0.5, scale_f=1.0):
    mat_y = sc.make_pbr_material("MAT_ExcavatorYellow", base_color=(0.95, 0.66, 0.04, 1.0), metallic=0.35, roughness=0.32)
    mat_dark = sc.make_pbr_material("MAT_ExcavatorTrack", base_color=(0.08, 0.09, 0.10, 1.0), metallic=0.75, roughness=0.45)
    grp = bpy.data.objects.new("Excavator_Root", None)
    grp.location = loc
    grp.rotation_euler = (0, 0, rot_z)
    grp.scale = (scale_f, scale_f, scale_f)
    _link(grp)

    for dy in (-0.16, 0.16):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, dy, 0.07))
        trk = bpy.context.active_object
        trk.scale = (0.56, 0.12, 0.14)
        sc.add_bevel_smooth(trk, 0.015, 2)
        trk.data.materials.append(mat_dark)
        trk.parent = grp

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-0.04, 0, 0.25))
    cab = bpy.context.active_object
    cab.scale = (0.44, 0.34, 0.26)
    sc.add_bevel_smooth(cab, 0.015, 2)
    cab.data.materials.append(mat_y)
    cab.parent = grp

    # Boom + stick arm reaching toward mountain
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.30, 0, 0.44), rotation=(0, -0.55, 0))
    boom = bpy.context.active_object
    boom.scale = (0.52, 0.08, 0.09)
    boom.data.materials.append(mat_y)
    boom.parent = grp

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.56, 0, 0.36), rotation=(0, 0.85, 0))
    stick = bpy.context.active_object
    stick.scale = (0.42, 0.07, 0.07)
    stick.data.materials.append(mat_y)
    stick.parent = grp

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.68, 0, 0.16))
    bkt = bpy.context.active_object
    bkt.scale = (0.18, 0.20, 0.16)
    bkt.data.materials.append(mat_dark)
    bkt.parent = grp
    return grp


def build_dimension_bracket(label_text="33,029 ft", loc=(1.35, 0.0, 0.0), height=1.2, color=(0.18, 0.95, 0.35, 1.0)):
    mat = sc.make_pbr_material("MAT_DimBracket", base_color=color, emission_color=color, emission_strength=4.5, roughness=0.2)
    grp = bpy.data.objects.new("DimBracket_Root", None)
    grp.location = loc
    _link(grp)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, height * 0.5))
    bar = bpy.context.active_object
    bar.scale = (0.04, 0.04, height)
    bar.data.materials.append(mat)
    bar.parent = grp

    for zt in (0.0, height):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-0.10, 0, zt))
        tick = bpy.context.active_object
        tick.scale = (0.22, 0.04, 0.04)
        tick.data.materials.append(mat)
        tick.parent = grp

    txt = sc.make_text_3d(
        "DimBracket_Text",
        label_text,
        loc=(loc[0] + 0.16, loc[1], loc[2] + height * 0.48),
        rot_deg=(90, 0, 0),
        scale=0.26,
        mat=mat,
        align_x="LEFT",
    )
    return grp, txt


def build_tower_crane(loc=(1.75, 0.2, 0.0), height=2.55, rot_z=0.35):
    mat_crane = sc.make_pbr_material("MAT_CraneOrange", base_color=(0.94, 0.42, 0.05, 1.0), metallic=0.55, roughness=0.32)
    mat_steel = sc.make_pbr_material("MAT_CraneSteel", base_color=(0.18, 0.20, 0.24, 1.0), metallic=0.88, roughness=0.28)
    grp = bpy.data.objects.new("TowerCrane_Root", None)
    grp.location = loc
    grp.rotation_euler = (0, 0, rot_z)
    _link(grp)

    # Open lattice mast (4 corner chords + horizontal rings)
    for cx in (-0.06, 0.06):
        for cy in (-0.06, 0.06):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(cx, cy, height * 0.5))
            chord = bpy.context.active_object
            chord.scale = (0.025, 0.025, height)
            chord.data.materials.append(mat_crane)
            chord.parent = grp

    for kz in range(6):
        zz = (kz + 0.5) * (height / 6.0)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, zz))
        ring = bpy.context.active_object
        ring.scale = (0.145, 0.145, 0.022)
        ring.data.materials.append(mat_crane)
        ring.parent = grp

    # Operator cab + top jib + counterweight
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.08, 0, height - 0.12))
    cab = bpy.context.active_object
    cab.scale = (0.20, 0.16, 0.18)
    cab.data.materials.append(mat_steel)
    cab.parent = grp

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-0.65, 0, height))
    jib = bpy.context.active_object
    jib.scale = (2.1, 0.09, 0.09)
    sc.add_bevel_smooth(jib, 0.006, 2)
    jib.data.materials.append(mat_crane)
    jib.parent = grp

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.38, 0, height - 0.04))
    cw = bpy.context.active_object
    cw.scale = (0.28, 0.18, 0.18)
    cw.data.materials.append(mat_steel)
    cw.parent = grp

    # Hoist cable dropping toward mountain rim
    bpy.ops.mesh.primitive_cylinder_add(radius=0.012, depth=0.95, vertices=8, location=(-1.45, 0, height - 0.52))
    cable = bpy.context.active_object
    cable.data.materials.append(mat_steel)
    cable.parent = grp
    return grp


def build_steel_mesh_wrap(loc=(0, 0, 0.52), radius=1.22, height=1.06):
    mat_wire = sc.make_pbr_material("MAT_SteelMesh", base_color=(0.22, 0.25, 0.30, 1.0), metallic=0.94, roughness=0.22)
    bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=height, vertices=22, location=loc)
    mesh_obj = bpy.context.active_object
    wf = mesh_obj.modifiers.new("Wireframe", type="WIREFRAME")
    wf.thickness = 0.022
    wf.use_replace = True
    mesh_obj.data.materials.append(mat_wire)
    return mesh_obj


def build_thermal_drill_ring(radius=1.58, z=0.35, count=12):
    mat_rig = sc.make_pbr_material("MAT_DrillRig", base_color=(0.92, 0.58, 0.08, 1.0), metallic=0.65, roughness=0.34)
    mat_dark = sc.make_pbr_material("MAT_DrillDark", base_color=(0.14, 0.16, 0.19, 1.0), metallic=0.85, roughness=0.32)
    mat_beam = sc.make_pbr_material("MAT_LaserBeam", base_color=(1.0, 0.42, 0.05, 1.0), emission_color=(1.0, 0.30, 0.02, 1.0), emission_strength=9.0)
    mat_spark = sc.make_pbr_material("MAT_DrillSpark", base_color=(1.0, 0.85, 0.25, 1.0), emission_color=(1.0, 0.72, 0.12, 1.0), emission_strength=11.0)
    rigs = []
    for i in range(count):
        ang = (i / count) * math.tau
        px, py = math.cos(ang) * radius, math.sin(ang) * radius
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(px, py, z))
        rig = bpy.context.active_object
        rig.scale = (0.38, 0.18, 0.20)
        rig.rotation_euler = (0, 0, ang)
        sc.add_bevel_smooth(rig, 0.01, 2)
        rig.data.materials.append(mat_rig)

        bpy.ops.mesh.primitive_cylinder_add(
            radius=0.055,
            depth=0.22,
            vertices=12,
            location=(math.cos(ang) * (radius - 0.18), math.sin(ang) * (radius - 0.18), z),
            rotation=(0, math.radians(90), ang),
        )
        nozzle = bpy.context.active_object
        nozzle.data.materials.append(mat_dark)

        bpy.ops.mesh.primitive_cylinder_add(
            radius=0.030,
            depth=0.44,
            vertices=10,
            location=(math.cos(ang) * (radius - 0.40), math.sin(ang) * (radius - 0.40), z),
            rotation=(0, math.radians(90), ang),
        )
        beam = bpy.context.active_object
        beam.data.materials.append(mat_beam)

        bpy.ops.mesh.primitive_uv_sphere_add(
            radius=0.055,
            segments=10,
            ring_count=8,
            location=(math.cos(ang) * (radius - 0.44), math.sin(ang) * (radius - 0.44), z),
        )
        spark = bpy.context.active_object
        spark.data.materials.append(mat_spark)
        rigs.append((rig, beam))
    return rigs


def build_electromagnet_bay(count=4):
    mat_red = sc.make_pbr_material("MAT_EmRed", base_color=(0.86, 0.12, 0.12, 1.0), roughness=0.28, coat_weight=0.45)
    mat_copper = sc.make_pbr_material("MAT_EmCopper", base_color=(0.90, 0.46, 0.18, 1.0), metallic=0.95, roughness=0.20)
    mat_arc = sc.make_pbr_material("MAT_ElectricArc", base_color=(0.55, 0.92, 1.0, 1.0), emission_color=(0.35, 0.85, 1.0, 1.0), emission_strength=10.5)
    mat_arrow = sc.make_pbr_material("MAT_LiftArrow", base_color=(0.15, 0.98, 0.35, 1.0), emission_color=(0.12, 0.92, 0.30, 1.0), emission_strength=6.5)
    mat_pipe = sc.make_pbr_material("MAT_CoolingPipe", base_color=(0.18, 0.22, 0.28, 1.0), metallic=0.88, roughness=0.34)

    # Industrial cooling pipes on back wall for subterranean bay depth
    for pz in (0.45, 0.95, 1.55):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.08, depth=6.5, vertices=16, location=(0, 1.45, pz), rotation=(0, math.radians(90), 0))
        pipe = bpy.context.active_object
        pipe.data.materials.append(mat_pipe)

    mags, arcs, arrows = [], [], []
    spacing = 0.82
    start_x = -0.5 * (count - 1) * spacing

    for i in range(count):
        cx = start_x + i * spacing
        for side_dx in (-0.17, 0.17):
            bpy.ops.mesh.primitive_cylinder_add(radius=0.075, depth=0.48, vertices=20, location=(cx + side_dx, 0, 1.18))
            col = bpy.context.active_object
            sc.add_bevel_smooth(col, 0.008, 2)
            col.data.materials.append(mat_red)

            bpy.ops.mesh.primitive_cylinder_add(radius=0.098, depth=0.25, vertices=20, location=(cx + side_dx, 0, 1.08))
            coil = bpy.context.active_object
            coil.data.materials.append(mat_copper)

        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(cx, 0, 1.44))
        yoke = bpy.context.active_object
        yoke.scale = (0.48, 0.16, 0.13)
        sc.add_bevel_smooth(yoke, 0.015, 2)
        yoke.data.materials.append(mat_red)
        mags.append(yoke)

        # Composite 3D upward green lift arrow (shaft + arrowhead cone)
        arr_root = bpy.data.objects.new(f"LiftArrow_{i}", None)
        arr_root.location = (cx, 0, 0.42)
        _link(arr_root)

        bpy.ops.mesh.primitive_cylinder_add(radius=0.032, depth=0.26, vertices=12, location=(0, 0, -0.05))
        shaft = bpy.context.active_object
        shaft.data.materials.append(mat_arrow)
        shaft.parent = arr_root

        bpy.ops.mesh.primitive_cone_add(radius1=0.085, depth=0.18, vertices=14, location=(0, 0, 0.14))
        head = bpy.context.active_object
        head.data.materials.append(mat_arrow)
        head.parent = arr_root
        arrows.append(arr_root)

        # Zigzag cyan electric arc pair under electromagnet poles
        for tilt in (-0.28, 0.28):
            bpy.ops.mesh.primitive_cylinder_add(radius=0.018, depth=0.38, vertices=8, location=(cx, 0, 0.78), rotation=(0, math.radians(90) + tilt, 0))
            arc = bpy.context.active_object
            arc.data.materials.append(mat_arc)
            arcs.append(arc)

    return mags, arcs, arrows


def build_maglev_tracks_platform(loc=(0, 0, 0.0), radius=1.22):
    mat_steel = sc.make_pbr_material("MAT_PlatformSteel", base_color=(0.45, 0.49, 0.54, 1.0), metallic=0.88, roughness=0.30, bump_strength=0.08)
    mat_track = sc.make_pbr_material("MAT_TrackGold", base_color=(0.94, 0.72, 0.12, 1.0), metallic=0.72, roughness=0.28)
    mat_tie = sc.make_pbr_material("MAT_TrackTie", base_color=(0.16, 0.18, 0.22, 1.0), metallic=0.80, roughness=0.40)

    bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=0.38, vertices=36, location=(loc[0], loc[1], loc[2] + 0.34))
    plat = bpy.context.active_object
    sc.add_bevel_smooth(plat, 0.015, 2)
    plat.data.materials.append(mat_steel)

    for sx in (-0.70, 0.0, 0.70):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(loc[0] + sx, loc[1], loc[2] + 0.08))
        rail = bpy.context.active_object
        rail.scale = (0.12, 11.0, 0.14)
        sc.add_bevel_smooth(rail, 0.008, 2)
        rail.data.materials.append(mat_track)

    for ty in range(-5, 6):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(loc[0], loc[1] + ty * 0.9, loc[2] + 0.02))
        tie = bpy.context.active_object
        tie.scale = (1.75, 0.16, 0.06)
        tie.data.materials.append(mat_tie)
    return plat


def build_ocean_ballast_cutaway(loc=(0, 0, 0.0)):
    mat_ocean = sc.make_pbr_material("MAT_Ocean", base_color=(0.03, 0.22, 0.48, 1.0), roughness=0.14, coat_weight=0.75, bump_strength=0.18, noise_scale=7.5)
    mat_barge = sc.make_pbr_material("MAT_BallastGreen", base_color=(0.18, 0.76, 0.28, 1.0), metallic=0.35, roughness=0.36, bump_strength=0.06)
    mat_deck = sc.make_pbr_material("MAT_BargeDeck", base_color=(0.14, 0.16, 0.20, 1.0), metallic=0.85, roughness=0.34)

    bpy.ops.mesh.primitive_plane_add(size=45.0, location=(loc[0], loc[1], loc[2]))
    ocean = bpy.context.active_object
    ocean.data.materials.append(mat_ocean)

    # Steel floating foundation deck right above waterline
    bpy.ops.mesh.primitive_cylinder_add(radius=1.35, depth=0.18, vertices=32, location=(loc[0], loc[1], loc[2] + 0.12))
    deck = bpy.context.active_object
    deck.data.materials.append(mat_deck)

    barges = []
    for i in range(10):
        ang = (i / 10.0) * math.tau
        bx, by = loc[0] + math.cos(ang) * 1.48, loc[1] + math.sin(ang) * 1.48
        bpy.ops.mesh.primitive_cylinder_add(
            radius=0.17,
            depth=0.68,
            vertices=16,
            location=(bx, by, loc[2] + 0.14),
            rotation=(0, math.radians(90), ang),
        )
        b = bpy.context.active_object
        b.data.materials.append(mat_barge)
        barges.append(b)
    return ocean, barges


def build_nuclear_reactor_pack(loc=(0.0, -1.35, 0.22)):
    mat_hull = sc.make_pbr_material("MAT_ReactorHull", base_color=(0.72, 0.76, 0.80, 1.0), metallic=0.82, roughness=0.28)
    mat_core = sc.make_pbr_material("MAT_CherenkovBlue", base_color=(0.15, 0.78, 1.0, 1.0), emission_color=(0.12, 0.72, 1.0, 1.0), emission_strength=7.5)
    grp = bpy.data.objects.new("NuclearPack_Root", None)
    grp.location = loc
    _link(grp)

    for dx in (-0.28, 0.28):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.16, depth=0.42, vertices=20, location=(dx, 0, 0.21))
        body = bpy.context.active_object
        sc.add_bevel_smooth(body, 0.01, 2)
        body.data.materials.append(mat_hull)
        body.parent = grp

        bpy.ops.mesh.primitive_cylinder_add(radius=0.11, depth=0.10, vertices=16, location=(dx, 0, 0.44))
        core = bpy.context.active_object
        core.data.materials.append(mat_core)
        core.parent = grp
    return grp


def build_orbital_earth(loc=(0, 0, 1.2), radius=1.22):
    mat = bpy.data.materials.new("MAT_EarthOrbital")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.4
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.58
    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.45
    ramp.color_ramp.elements[0].color = (0.03, 0.18, 0.56, 1.0)
    ramp.color_ramp.elements[1].position = 0.55
    ramp.color_ramp.elements[1].color = (0.20, 0.48, 0.19, 1.0)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.26
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.36
    bsdf.inputs["Coat Weight"].default_value = 0.35

    bpy.ops.mesh.primitive_uv_sphere_add(radius=radius, segments=40, ring_count=28, location=loc)
    earth = bpy.context.active_object
    for p in earth.data.polygons:
        p.use_smooth = True
    earth.data.materials.append(mat)

    # Glowing green orbital route arc across the front hemisphere
    mat_arc = sc.make_pbr_material("MAT_RouteArc", base_color=(0.20, 1.0, 0.42, 1.0), emission_color=(0.15, 0.98, 0.38, 1.0), emission_strength=6.5)
    bpy.ops.mesh.primitive_torus_add(
        major_radius=radius * 1.03,
        minor_radius=0.022,
        major_segments=48,
        minor_segments=10,
        location=loc,
        rotation=(math.radians(72), 0, math.radians(15)),
    )
    arc = bpy.context.active_object
    arc.data.materials.append(mat_arc)
    return earth
