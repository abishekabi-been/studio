"""
Blocky 3D Story Procedural Kit (`engines/blender-studio/blocky_kit.py`)
Modeled on the `@JEXARIOO` Rotating Ring Town reference benchmark:
  - Beveled blocky 3D characters with articulated limbs & Pillow-generated 2D
    cartoon face expression textures (`neutral`, `surprised`, `worried`, `determined`)
  - Modular low-poly pitched-roof houses & rotating concentric ring platforms
  - Toothed mechanical gears & central obsidian monolith
  - Glowing blueprint tables (`THE FIVE-RING LOCK` / `SEALED`)
"""

import math
from pathlib import Path
import bpy
import studio_core as sc


def _link(obj):
    if obj.name not in bpy.context.scene.collection.objects:
        bpy.context.scene.collection.objects.link(obj)
    return obj


def generate_expression_texture(expression="neutral", out_path=None):
    """Generates a crisp 256x256 2D cartoon face PNG using Pillow."""
    if out_path is None:
        out_path = Path(bpy.app.tempdir or "/tmp") / f"face_{expression}.png"
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return None

    img = Image.new("RGBA", (256, 256), (242, 198, 166, 255))
    d = ImageDraw.Draw(img)

    # Eyes
    for cx in (84, 172):
        d.ellipse([cx - 22, 84, cx + 22, 134], fill=(255, 255, 255, 255), outline=(25, 25, 25, 255), width=4)
        pupil_r = 9 if expression == "surprised" else 12
        d.ellipse([cx - pupil_r, 98, cx + pupil_r, 98 + pupil_r * 2], fill=(22, 24, 30, 255))

    # Eyebrows
    if expression == "worried":
        d.line([(58, 76), (104, 62)], fill=(70, 42, 26, 255), width=9)
        d.line([(152, 62), (198, 76)], fill=(70, 42, 26, 255), width=9)
    elif expression == "determined":
        d.line([(58, 64), (106, 80)], fill=(70, 42, 26, 255), width=9)
        d.line([(150, 80), (198, 64)], fill=(70, 42, 26, 255), width=9)
    elif expression == "surprised":
        d.arc([58, 52, 106, 78], 180, 360, fill=(70, 42, 26, 255), width=8)
        d.arc([150, 52, 198, 78], 180, 360, fill=(70, 42, 26, 255), width=8)
    else:
        d.line([(60, 68), (104, 68)], fill=(70, 42, 26, 255), width=8)
        d.line([(152, 68), (196, 68)], fill=(70, 42, 26, 255), width=8)

    # Mouth
    if expression == "surprised":
        d.ellipse([106, 166, 150, 206], fill=(60, 18, 18, 255), outline=(25, 25, 25, 255), width=4)
    elif expression == "worried":
        d.arc([94, 174, 162, 212], 190, 350, fill=(45, 20, 20, 255), width=7)
    elif expression == "determined":
        d.line([(98, 184), (158, 178)], fill=(45, 20, 20, 255), width=7)
    else:
        d.arc([96, 160, 160, 196], 10, 170, fill=(45, 20, 20, 255), width=7)

    img.save(str(out_path))
    return str(out_path)


def _make_face_material(name, expression="neutral"):
    tex_path = generate_expression_texture(expression)
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.45
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    if tex_path:
        tex_img = nt.nodes.new("ShaderNodeTexImage")
        tex_img.image = bpy.data.images.load(tex_path)
        nt.links.new(tex_img.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (0.95, 0.78, 0.65, 1.0)
    return mat


def make_blocky_character(
    name="Hero",
    outfit_color=(0.15, 0.48, 0.25, 1.0),
    pants_color=(0.18, 0.22, 0.34, 1.0),
    hair_color=(0.35, 0.18, 0.08, 1.0),
    pack_color=(0.16, 0.68, 0.24, 1.0),
    expression="neutral",
    loc=(0, 0, 0),
):
    root = bpy.data.objects.new(f"{name}_Root", None)
    root.location = loc
    _link(root)

    mat_skin = sc.make_pbr_material(f"MAT_{name}_Skin", base_color=(0.94, 0.77, 0.64, 1.0), roughness=0.45)
    mat_outfit = sc.make_pbr_material(f"MAT_{name}_Outfit", base_color=outfit_color, roughness=0.52, bump_strength=0.04)
    mat_pants = sc.make_pbr_material(f"MAT_{name}_Pants", base_color=pants_color, roughness=0.6)
    mat_hair = sc.make_pbr_material(f"MAT_{name}_Hair", base_color=hair_color, roughness=0.65)
    mat_pack = sc.make_pbr_material(f"MAT_{name}_Pack", base_color=pack_color, roughness=0.45, coat_weight=0.25)
    mat_face = _make_face_material(f"MAT_{name}_Face_{expression}", expression)

    # Legs
    legs = []
    for sx in (-0.11, 0.11):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx, 0, 0.32))
        leg = bpy.context.active_object
        leg.scale = (0.18, 0.18, 0.64)
        sc.add_bevel_smooth(leg, 0.015, 2)
        leg.data.materials.append(mat_pants)
        leg.parent = root
        legs.append(leg)

    # Torso
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0.94))
    torso = bpy.context.active_object
    torso.scale = (0.42, 0.24, 0.58)
    sc.add_bevel_smooth(torso, 0.02, 2)
    torso.data.materials.append(mat_outfit)
    torso.parent = root

    # Backpack
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0.18, 0.95))
    pack = bpy.context.active_object
    pack.scale = (0.30, 0.14, 0.36)
    sc.add_bevel_smooth(pack, 0.018, 2)
    pack.data.materials.append(mat_pack)
    pack.parent = root

    # Arms (pivoted near shoulder)
    arms = []
    for sx in (-0.31, 0.31):
        arm_pivot = bpy.data.objects.new(f"{name}_Arm_{'L' if sx < 0 else 'R'}", None)
        arm_pivot.location = (sx, 0, 1.15)
        _link(arm_pivot)
        arm_pivot.parent = root

        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, -0.22))
        arm_m = bpy.context.active_object
        arm_m.scale = (0.16, 0.18, 0.52)
        sc.add_bevel_smooth(arm_m, 0.015, 2)
        arm_m.data.materials.append(mat_outfit)
        arm_m.parent = arm_pivot
        arms.append(arm_pivot)

    # Head + face front plate + hair cap
    head_pivot = bpy.data.objects.new(f"{name}_Head", None)
    head_pivot.location = (0, 0, 1.46)
    _link(head_pivot)
    head_pivot.parent = root

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
    head = bpy.context.active_object
    head.scale = (0.42, 0.42, 0.42)
    sc.add_bevel_smooth(head, 0.025, 2)
    head.data.materials.append(mat_skin)
    head.parent = head_pivot

    bpy.ops.mesh.primitive_plane_add(size=0.38, location=(0, -0.214, 0.0), rotation=(math.radians(90), 0, 0))
    face_plane = bpy.context.active_object
    face_plane.data.materials.append(mat_face)
    face_plane.parent = head_pivot

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0.02, 0.18))
    hair = bpy.context.active_object
    hair.scale = (0.45, 0.44, 0.14)
    sc.add_bevel_smooth(hair, 0.02, 2)
    hair.data.materials.append(mat_hair)
    hair.parent = head_pivot

    return {"root": root, "torso": torso, "head": head_pivot, "arms": arms, "legs": legs}


def build_pitched_house(loc=(0, 0, 0), wall_color=(0.85, 0.22, 0.22, 1.0), roof_color=(0.15, 0.25, 0.55, 1.0), scale=1.0, rot_z=0.0):
    grp = bpy.data.objects.new("House_Root", None)
    grp.location = loc
    grp.rotation_euler = (0, 0, rot_z)
    grp.scale = (scale, scale, scale)
    _link(grp)

    mat_wall = sc.make_pbr_material("MAT_HouseWall", base_color=wall_color, roughness=0.58)
    mat_roof = sc.make_pbr_material("MAT_HouseRoof", base_color=roof_color, roughness=0.52)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0.25))
    base = bpy.context.active_object
    base.scale = (0.55, 0.45, 0.50)
    sc.add_bevel_smooth(base, 0.015, 2)
    base.data.materials.append(mat_wall)
    base.parent = grp

    bpy.ops.mesh.primitive_cone_add(radius1=0.42, radius2=0.02, depth=0.32, vertices=4, location=(0, 0, 0.66), rotation=(0, 0, math.radians(45)))
    roof = bpy.context.active_object
    sc.add_bevel_smooth(roof, 0.01, 2)
    roof.data.materials.append(mat_roof)
    roof.parent = grp
    return grp


def build_rotating_ring(name="Ring", inner_r=1.8, outer_r=2.5, height=0.35, z=0.0, house_count=12):
    pivot = bpy.data.objects.new(name, None)
    pivot.location = (0, 0, z)
    _link(pivot)

    mat_ring = sc.make_pbr_material(f"MAT_{name}_Stone", base_color=(0.76, 0.72, 0.62, 1.0), roughness=0.68, bump_strength=0.1)
    mid_r = (inner_r + outer_r) * 0.5
    width = outer_r - inner_r

    bpy.ops.mesh.primitive_torus_add(major_radius=mid_r, minor_radius=width * 0.42, major_segments=48, minor_segments=8, location=(0, 0, 0))
    ring_mesh = bpy.context.active_object
    ring_mesh.scale = (1.0, 1.0, height / max(0.1, width * 0.84))
    ring_mesh.data.materials.append(mat_ring)
    ring_mesh.parent = pivot

    palette = [
        ((0.88, 0.24, 0.22, 1.0), (0.18, 0.26, 0.52, 1.0)),
        ((0.20, 0.52, 0.88, 1.0), (0.85, 0.35, 0.15, 1.0)),
        ((0.92, 0.72, 0.16, 1.0), (0.20, 0.45, 0.28, 1.0)),
        ((0.18, 0.74, 0.65, 1.0), (0.55, 0.20, 0.35, 1.0)),
    ]
    for i in range(house_count):
        ang = (i / house_count) * math.tau
        wc, rc = palette[i % len(palette)]
        h = build_pitched_house(
            loc=(math.cos(ang) * mid_r, math.sin(ang) * mid_r, height * 0.35),
            wall_color=wc,
            roof_color=rc,
            scale=0.55,
            rot_z=ang + math.pi * 0.5,
        )
        h.parent = pivot
    return pivot


def build_toothed_gear(name="Gear", radius=0.9, thickness=0.18, teeth=16, loc=(0, 0, 0), rot_deg=(90, 0, 0)):
    mat_gear = sc.make_pbr_material(f"MAT_{name}_Brass", base_color=(0.82, 0.56, 0.16, 1.0), metallic=0.88, roughness=0.32, bump_strength=0.05)
    pivot = bpy.data.objects.new(name, None)
    pivot.location = loc
    pivot.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    _link(pivot)

    bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=thickness, vertices=36, location=(0, 0, 0))
    wheel = bpy.context.active_object
    sc.add_bevel_smooth(wheel, 0.012, 2)
    wheel.data.materials.append(mat_gear)
    wheel.parent = pivot

    for i in range(teeth):
        ang = (i / teeth) * math.tau
        bpy.ops.mesh.primitive_cube_add(
            size=1.0,
            location=(math.cos(ang) * (radius + 0.07), math.sin(ang) * (radius + 0.07), 0),
            rotation=(0, 0, ang),
        )
        tooth = bpy.context.active_object
        tooth.scale = (0.16, 0.12, thickness * 0.92)
        sc.add_bevel_smooth(tooth, 0.01, 2)
        tooth.data.materials.append(mat_gear)
        tooth.parent = pivot

    return pivot


def build_central_monolith(loc=(0, 0, 0), height=5.8):
    mat_obs = sc.make_pbr_material("MAT_ObsidianSpire", base_color=(0.025, 0.028, 0.036, 1.0), metallic=0.25, roughness=0.26, coat_weight=0.55, bump_strength=0.08)
    mat_gold = sc.make_pbr_material("MAT_MonolithGold", base_color=(1.0, 0.68, 0.10, 1.0), emission_color=(1.0, 0.58, 0.05, 1.0), emission_strength=3.2)

    grp = bpy.data.objects.new("Monolith_Root", None)
    grp.location = loc
    _link(grp)

    bpy.ops.mesh.primitive_cone_add(radius1=0.65, radius2=0.14, depth=height, vertices=16, location=(0, 0, height * 0.5))
    spire = bpy.context.active_object
    sc.add_bevel_smooth(spire, 0.015, 2)
    spire.data.materials.append(mat_obs)
    spire.parent = grp

    bpy.ops.mesh.primitive_torus_add(major_radius=0.28, minor_radius=0.045, major_segments=32, minor_segments=12, location=(0, -0.52, 1.35), rotation=(math.radians(90), 0, 0))
    crest = bpy.context.active_object
    crest.data.materials.append(mat_gold)
    crest.parent = grp
    return grp


def build_blueprint_table(loc=(0, 0, 0)):
    mat_wood = sc.make_pbr_material("MAT_TableWood", base_color=(0.24, 0.12, 0.05, 1.0), roughness=0.55, bump_strength=0.1)
    mat_blue = sc.make_pbr_material("MAT_BlueprintGlow", base_color=(0.04, 0.25, 0.65, 1.0), emission_color=(0.12, 0.55, 1.0, 1.0), emission_strength=2.4)
    mat_line = sc.make_pbr_material("MAT_BlueprintLine", base_color=(0.88, 0.96, 1.0, 1.0), emission_color=(0.65, 0.90, 1.0, 1.0), emission_strength=4.5)
    mat_red = sc.make_pbr_material("MAT_SealedRed", base_color=(0.95, 0.14, 0.12, 1.0), emission_color=(1.0, 0.15, 0.08, 1.0), emission_strength=3.5)

    grp = bpy.data.objects.new("BlueprintTable_Root", None)
    grp.location = loc
    _link(grp)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0.72))
    desk = bpy.context.active_object
    desk.scale = (2.0, 1.3, 0.08)
    sc.add_bevel_smooth(desk, 0.01, 2)
    desk.data.materials.append(mat_wood)
    desk.parent = grp

    bpy.ops.mesh.primitive_plane_add(size=1.8, location=(0, 0, 0.766))
    sheet = bpy.context.active_object
    sheet.scale = (1.0, 0.65, 1.0)
    sheet.data.materials.append(mat_blue)
    sheet.parent = grp

    for r in (0.14, 0.24, 0.34, 0.44):
        bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=0.008, major_segments=48, minor_segments=8, location=(-0.35, 0, 0.772))
        ring = bpy.context.active_object
        ring.data.materials.append(mat_line)
        ring.parent = grp

    bpy.ops.mesh.primitive_torus_add(major_radius=0.22, minor_radius=0.014, major_segments=40, minor_segments=8, location=(0.45, 0, 0.772))
    seal = bpy.context.active_object
    seal.data.materials.append(mat_red)
    seal.parent = grp
    return grp
