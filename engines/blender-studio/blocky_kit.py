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
import sys
from pathlib import Path
import bpy
import studio_core as sc

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))
import skia_props  # noqa: E402


def _link(obj):
    if obj.name not in bpy.context.scene.collection.objects:
        bpy.context.scene.collection.objects.link(obj)
    return obj


def generate_expression_texture(expression="neutral", out_path=None, transparent_bg=True):
    """Generates a crisp 256x256 2D cartoon face PNG using Pillow (transparent bg by default so no rectangle shows)."""
    if out_path is None:
        out_path = Path(bpy.app.tempdir or "/tmp") / f"face_{expression}_{'tr' if transparent_bg else 'bg'}.png"
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return None

    bg = (0, 0, 0, 0) if transparent_bg else (242, 198, 166, 255)
    img = Image.new("RGBA", (256, 256), bg)
    d = ImageDraw.Draw(img)

    # Eyes
    for cx in (84, 172):
        d.ellipse([cx - 22, 84, cx + 22, 134], fill=(255, 255, 255, 255), outline=(22, 22, 26, 255), width=5)
        pupil_r = 9 if expression in ("surprised", "shocked_O") else 12
        d.ellipse([cx - pupil_r, 98, cx + pupil_r, 98 + pupil_r * 2], fill=(20, 22, 28, 255))

    # Eyebrows
    if expression == "worried":
        d.line([(56, 76), (104, 60)], fill=(48, 24, 16, 255), width=10)
        d.line([(152, 60), (200, 76)], fill=(48, 24, 16, 255), width=10)
    elif expression == "determined":
        d.line([(56, 62), (106, 80)], fill=(48, 24, 16, 255), width=10)
        d.line([(150, 80), (200, 62)], fill=(48, 24, 16, 255), width=10)
    elif expression in ("surprised", "shocked_O"):
        d.arc([56, 48, 106, 76], 180, 360, fill=(48, 24, 16, 255), width=9)
        d.arc([150, 48, 200, 76], 180, 360, fill=(48, 24, 16, 255), width=9)
    else:
        d.line([(58, 66), (104, 66)], fill=(48, 24, 16, 255), width=9)
        d.line([(152, 66), (198, 66)], fill=(48, 24, 16, 255), width=9)

    # Mouth
    if expression in ("surprised", "shocked_O"):
        d.ellipse([104, 162, 152, 212], fill=(64, 18, 18, 255), outline=(22, 22, 26, 255), width=5)
    elif expression in ("worried", "frown"):
        d.arc([92, 174, 164, 214], 190, 350, fill=(42, 18, 18, 255), width=8)
    elif expression == "determined":
        d.line([(98, 184), (158, 178)], fill=(42, 18, 18, 255), width=8)
    else:
        d.arc([94, 160, 162, 198], 10, 170, fill=(42, 18, 18, 255), width=8)

    img.save(str(out_path))
    return str(out_path)


def _make_face_material(name, expression="neutral", transparent_bg=True):
    tex_path = generate_expression_texture(expression, transparent_bg=transparent_bg)
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.44
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    if tex_path:
        tex_img = nt.nodes.new("ShaderNodeTexImage")
        tex_img.image = bpy.data.images.load(tex_path)
        nt.links.new(tex_img.outputs["Color"], bsdf.inputs["Base Color"])
        if transparent_bg and "Alpha" in bsdf.inputs:
            nt.links.new(tex_img.outputs["Alpha"], bsdf.inputs["Alpha"])
    else:
        bsdf.inputs["Base Color"].default_value = (0.94, 0.77, 0.64, 1.0)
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


def _make_image_material(name, img_path, emission_strength=0.6):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(img_path)
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if "Emission Color" in bsdf.inputs:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def make_roblox_character(
    name="SiloChar",
    outfit_color=(0.48, 0.10, 0.12, 1.0),
    sleeve_color=(0.88, 0.85, 0.78, 1.0),
    pants_color=(0.14, 0.18, 0.28, 1.0),
    hair_style="spiky",
    hair_color=(0.48, 0.08, 0.08, 1.0),
    expression="neutral",
    with_oxygen_pack=False,
    with_goggles=False,
    loc=(0, 0, 0),
):
    """Smooth capped cylinder head + transparent face overlay + layered hair/goggles/jacket + clear hazmat visor."""
    root = bpy.data.objects.new(f"{name}_Root", None)
    root.location = loc
    _link(root)

    mat_skin = sc.make_pbr_material(f"MAT_{name}_Skin", base_color=(0.94, 0.77, 0.64, 1.0), roughness=0.44)
    mat_outfit = sc.make_pbr_material(f"MAT_{name}_Outfit", base_color=outfit_color, roughness=0.52, bump_strength=0.04)
    mat_sleeve = sc.make_pbr_material(f"MAT_{name}_Sleeve", base_color=sleeve_color, roughness=0.52, bump_strength=0.03)
    mat_pants = sc.make_pbr_material(f"MAT_{name}_Pants", base_color=pants_color, roughness=0.58)
    mat_boot = sc.make_pbr_material(f"MAT_{name}_Boot", base_color=(0.10, 0.10, 0.12, 1.0), roughness=0.42)
    mat_hair = sc.make_pbr_material(f"MAT_{name}_Hair", base_color=hair_color, roughness=0.58)
    mat_face = _make_face_material(f"MAT_{name}_Face_{expression}", expression, transparent_bg=True)

    for sx in (-0.11, 0.11):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx, 0, 0.34))
        leg = bpy.context.active_object
        leg.scale = (0.185, 0.19, 0.60)
        sc.add_bevel_smooth(leg, 0.015, 2)
        leg.data.materials.append(mat_pants)
        leg.parent = root

        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx, -0.02, 0.05))
        boot = bpy.context.active_object
        boot.scale = (0.195, 0.24, 0.10)
        sc.add_bevel_smooth(boot, 0.015, 2)
        boot.data.materials.append(mat_boot)
        boot.parent = root

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0.94))
    torso = bpy.context.active_object
    torso.scale = (0.44, 0.25, 0.58)
    sc.add_bevel_smooth(torso, 0.022, 2)
    torso.data.materials.append(mat_outfit)
    torso.parent = root

    # Jacket collar & chest stripe detail
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -0.132, 0.94))
    placket = bpy.context.active_object
    placket.scale = (0.06, 0.02, 0.54)
    placket.data.materials.append(mat_sleeve)
    placket.parent = root

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0.66))
    belt = bpy.context.active_object
    belt.scale = (0.45, 0.26, 0.06)
    belt.data.materials.append(mat_boot)
    belt.parent = root

    arms = []
    for sx in (-0.315, 0.315):
        ap = bpy.data.objects.new(f"{name}_Arm_{'L' if sx < 0 else 'R'}", None)
        ap.location = (sx, 0, 1.15)
        _link(ap)
        ap.parent = root
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, -0.22))
        am = bpy.context.active_object
        am.scale = (0.165, 0.185, 0.50)
        sc.add_bevel_smooth(am, 0.015, 2)
        am.data.materials.append(mat_sleeve if hair_style != "hazmat" else mat_outfit)
        am.parent = ap

        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, -0.49))
        hand = bpy.context.active_object
        hand.scale = (0.13, 0.13, 0.10)
        sc.add_bevel_smooth(hand, 0.015, 2)
        hand.data.materials.append(mat_skin)
        hand.parent = ap
        arms.append(ap)

    # Smooth capped cylinder Roblox head
    head_pivot = bpy.data.objects.new(f"{name}_Head", None)
    head_pivot.location = (0, 0, 1.47)
    _link(head_pivot)
    head_pivot.parent = root

    bpy.ops.mesh.primitive_cylinder_add(radius=0.22, depth=0.40, vertices=32, location=(0, 0, 0))
    head = bpy.context.active_object
    sc.add_bevel_smooth(head, 0.04, 3)
    head.data.materials.append(mat_skin)
    head.parent = head_pivot

    bpy.ops.mesh.primitive_plane_add(size=0.30, location=(0, -0.223, -0.01), rotation=(math.radians(90), 0, 0))
    face = bpy.context.active_object
    face.data.materials.append(mat_face)
    face.parent = head_pivot

    if hair_style == "hazmat":
        mat_rim = sc.make_pbr_material(f"MAT_{name}_HelmRim", base_color=(0.72, 0.76, 0.82, 1.0), metallic=0.8, roughness=0.28)
        bpy.ops.mesh.primitive_torus_add(major_radius=0.25, minor_radius=0.04, major_segments=28, minor_segments=10, location=(0, 0, -0.18))
        rim = bpy.context.active_object
        rim.data.materials.append(mat_rim)
        rim.parent = head_pivot

        # Clear low-opacity glass visor dome so face remains crisp inside
        mat_glass = sc.make_pbr_material(
            f"MAT_{name}_GlassVisor",
            base_color=(0.88, 0.96, 1.0, 1.0),
            roughness=0.05,
            coat_weight=0.85,
            alpha=0.14,
        )
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.31, segments=28, ring_count=18, location=(0, 0, 0.03))
        bubble = bpy.context.active_object
        for p in bubble.data.polygons:
            p.use_smooth = True
        bubble.data.materials.append(mat_glass)
        bubble.parent = head_pivot
    elif hair_style == "cap":
        mat_cap = sc.make_pbr_material(f"MAT_{name}_Cap", base_color=(0.14, 0.18, 0.25, 1.0), roughness=0.55)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.235, depth=0.11, vertices=28, location=(0, 0, 0.19))
        cap = bpy.context.active_object
        sc.add_bevel_smooth(cap, 0.015, 2)
        cap.data.materials.append(mat_cap)
        cap.parent = head_pivot
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -0.22, 0.15))
        visor = bpy.context.active_object
        visor.scale = (0.34, 0.18, 0.03)
        visor.data.materials.append(mat_cap)
        visor.parent = head_pivot
    else:
        # Sculpted layered Roblox hair cap + side locks + front tuft
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.255, segments=20, ring_count=12, location=(0, 0.02, 0.15))
        hcap = bpy.context.active_object
        hcap.scale = (1.05, 1.06, 0.62)
        hcap.data.materials.append(mat_hair)
        hcap.parent = head_pivot

        for sx in (-0.21, 0.21):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx, 0.02, 0.04))
            lock = bpy.context.active_object
            lock.scale = (0.07, 0.24, 0.26)
            sc.add_bevel_smooth(lock, 0.02, 2)
            lock.data.materials.append(mat_hair)
            lock.parent = head_pivot

        for dx, dz, tilt in ((-0.10, 0.24, 0.25), (0.0, 0.27, 0.0), (0.10, 0.24, -0.25)):
            bpy.ops.mesh.primitive_cone_add(radius1=0.09, depth=0.17, vertices=10, location=(dx, -0.04, dz), rotation=(0.35, tilt, 0))
            tuft = bpy.context.active_object
            tuft.data.materials.append(mat_hair)
            tuft.parent = head_pivot

    if with_goggles:
        mat_gframe = sc.make_pbr_material(f"MAT_{name}_GogFrame", base_color=(0.94, 0.94, 0.96, 1.0), roughness=0.25)
        mat_glens = sc.make_pbr_material(f"MAT_{name}_GogLens", base_color=(0.14, 0.18, 0.24, 1.0), metallic=0.4, roughness=0.1)
        for gx in (-0.095, 0.095):
            bpy.ops.mesh.primitive_cylinder_add(radius=0.07, depth=0.06, vertices=16, location=(gx, -0.23, 0.17), rotation=(math.radians(90), 0, 0))
            gf = bpy.context.active_object
            gf.data.materials.append(mat_gframe)
            gf.parent = head_pivot
            bpy.ops.mesh.primitive_cylinder_add(radius=0.052, depth=0.068, vertices=16, location=(gx, -0.232, 0.17), rotation=(math.radians(90), 0, 0))
            gl = bpy.context.active_object
            gl.data.materials.append(mat_glens)
            gl.parent = head_pivot

    if with_oxygen_pack:
        mat_pack = sc.make_pbr_material(f"MAT_{name}_Oxy", base_color=(0.76, 0.78, 0.82, 1.0), metallic=0.82, roughness=0.3)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0.21, 0.96))
        pk = bpy.context.active_object
        pk.scale = (0.36, 0.16, 0.44)
        sc.add_bevel_smooth(pk, 0.02, 2)
        pk.data.materials.append(mat_pack)
        pk.parent = root

        lbl_path = skia_props.render_oxygen_label("OXYGEN", "", Path(bpy.app.tempdir or "/tmp") / f"{name}_oxy.png")
        bpy.ops.mesh.primitive_plane_add(size=0.30, location=(0, 0.295, 0.98), rotation=(math.radians(90), 0, math.radians(180)))
        lbl = bpy.context.active_object
        lbl.scale = (1.10, 0.44, 1.0)
        lbl.data.materials.append(_make_image_material(f"MAT_{name}_OxyLbl", lbl_path, emission_strength=0.45))
        lbl.parent = root

    return {"root": root, "torso": torso, "head": head_pivot, "arms": arms, "face": face}


def build_silo_vault_door(loc=(0, 0, 0), open_fraction=0.0):
    """Heavy circular steel vault door with bolted outer collar frame, spoked red valve, beacon, and NO EXIT plaque."""
    mat_steel = sc.make_pbr_material("MAT_VaultSteel", base_color=(0.24, 0.27, 0.31, 1.0), metallic=0.9, roughness=0.38, bump_strength=0.14)
    mat_frame = sc.make_pbr_material("MAT_VaultFrame", base_color=(0.14, 0.16, 0.19, 1.0), metallic=0.88, roughness=0.42, bump_strength=0.12)
    mat_valve = sc.make_pbr_material("MAT_VaultRed", base_color=(0.88, 0.12, 0.10, 1.0), metallic=0.45, roughness=0.30)
    mat_beacon = sc.make_pbr_material("MAT_VaultBeacon", base_color=(1.0, 0.15, 0.1, 1.0), emission_color=(1.0, 0.1, 0.05, 1.0), emission_strength=6.0)

    grp = bpy.data.objects.new("VaultDoor_Root", None)
    grp.location = loc
    _link(grp)

    # Recessed outer bolted frame ring
    bpy.ops.mesh.primitive_torus_add(major_radius=1.22, minor_radius=0.12, major_segments=36, minor_segments=12, location=(0, -0.02, 1.25), rotation=(math.radians(90), 0, 0))
    collar = bpy.context.active_object
    collar.data.materials.append(mat_frame)
    collar.parent = grp

    for i in range(12):
        ang = (i / 12.0) * math.tau
        bpy.ops.mesh.primitive_cylinder_add(radius=0.045, depth=0.12, vertices=10, location=(math.cos(ang) * 1.22, -0.10, 1.25 + math.sin(ang) * 1.22), rotation=(math.radians(90), 0, 0))
        bolt = bpy.context.active_object
        bolt.data.materials.append(mat_steel)
        bolt.parent = grp

    bpy.ops.mesh.primitive_cylinder_add(radius=1.14, depth=0.22, vertices=36, location=(open_fraction * 1.4, 0, 1.25), rotation=(math.radians(90), 0, 0))
    door = bpy.context.active_object
    sc.add_bevel_smooth(door, 0.02, 2)
    door.data.materials.append(mat_steel)
    door.parent = grp

    # Spoked red valve wheel parented to a rotating hub
    wheel = bpy.data.objects.new("VaultWheel_Pivot", None)
    wheel.location = (open_fraction * 1.4, -0.15, 1.25)
    wheel.rotation_euler = (math.radians(90), 0, 0)
    _link(wheel)
    wheel.parent = grp

    bpy.ops.mesh.primitive_torus_add(major_radius=0.28, minor_radius=0.04, major_segments=28, minor_segments=10, location=(0, 0, 0))
    rim_w = bpy.context.active_object
    rim_w.data.materials.append(mat_valve)
    rim_w.parent = wheel

    for rot_z in (0.0, math.radians(90)):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.024, depth=0.52, vertices=10, location=(0, 0, 0), rotation=(math.radians(90), 0, rot_z))
        spoke = bpy.context.active_object
        spoke.data.materials.append(mat_valve)
        spoke.parent = wheel

    bpy.ops.mesh.primitive_cylinder_add(radius=0.075, depth=0.10, vertices=16, location=(0, 0, 0))
    hub = bpy.context.active_object
    hub.data.materials.append(mat_frame)
    hub.parent = wheel

    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.09, location=(0, -0.12, 2.55))
    beacon = bpy.context.active_object
    beacon.data.materials.append(mat_beacon)
    beacon.parent = grp

    plaque_path = skia_props.render_plaque("NO EXIT", Path(bpy.app.tempdir or "/tmp") / "no_exit.png")
    bpy.ops.mesh.primitive_plane_add(size=0.65, location=(0, -0.15, 2.18), rotation=(math.radians(90), 0, 0))
    plaque = bpy.context.active_object
    plaque.scale = (1.2, 0.6, 1.0)
    plaque.data.materials.append(_make_image_material("MAT_NoExitPlaque", plaque_path, emission_strength=0.6))
    plaque.parent = grp
    return grp, door, wheel


def build_control_room(loc=(0, 0, 0)):
    """Dual-monitor control desk with Skia screens, console switches, side cable bundles, and unobstructed DON'T ASK plaque."""
    mat_desk = sc.make_pbr_material("MAT_CtrlDesk", base_color=(0.14, 0.16, 0.20, 1.0), metallic=0.65, roughness=0.38)
    mat_wall = sc.make_pbr_material("MAT_CtrlWall", base_color=(0.08, 0.09, 0.12, 1.0), metallic=0.5, roughness=0.55)
    grp = bpy.data.objects.new("ControlRoom_Root", None)
    grp.location = loc
    _link(grp)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0.62, 1.6))
    back_wall = bpy.context.active_object
    back_wall.scale = (5.4, 0.20, 3.6)
    back_wall.data.materials.append(mat_wall)
    back_wall.parent = grp

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0.72))
    desk = bpy.context.active_object
    desk.scale = (2.3, 0.90, 0.12)
    sc.add_bevel_smooth(desk, 0.015, 2)
    desk.data.materials.append(mat_desk)
    desk.parent = grp

    # Glowing console indicator buttons on desk surface
    btn_colors = ((0.15, 0.95, 0.35, 1.0), (1.0, 0.25, 0.15, 1.0), (0.20, 0.75, 1.0, 1.0))
    for i in range(6):
        c = btn_colors[i % 3]
        mat_btn = sc.make_pbr_material(f"MAT_Btn_{i}", base_color=c, emission_color=c, emission_strength=3.5)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-0.65 + i * 0.26, -0.25, 0.79))
        b = bpy.context.active_object
        b.scale = (0.10, 0.08, 0.03)
        b.data.materials.append(mat_btn)
        b.parent = grp

    s1 = skia_props.render_landscape_monitor("wasteland", "CAM 01: DEAD ZONE", Path(bpy.app.tempdir or "/tmp") / "mon1.png")
    s2 = skia_props.render_landscape_monitor("lush", "CAM 02: LIVE GREEN", Path(bpy.app.tempdir or "/tmp") / "mon2.png")
    for sx, scr in ((-0.56, s1), (0.56, s2)):
        bpy.ops.mesh.primitive_plane_add(size=0.88, location=(sx, 0.08, 1.22), rotation=(math.radians(78), 0, 0))
        mon = bpy.context.active_object
        mon.scale = (1.14, 0.75, 1.0)
        mon.data.materials.append(_make_image_material(f"MAT_Mon_{sx}", scr, emission_strength=1.8))
        mon.parent = grp

    # Colorful hanging cable bundles kept strictly to the outer sides (never blocking DON'T ASK)
    cable_cols = ((0.85, 0.14, 0.12, 1.0), (0.95, 0.76, 0.10, 1.0), (0.15, 0.55, 0.92, 1.0), (0.06, 0.06, 0.08, 1.0))
    for idx, cx in enumerate((-1.42, -1.26, -1.12, 1.12, 1.26, 1.42)):
        mat_cb = sc.make_pbr_material(f"MAT_CtrlCable_{idx}", base_color=cable_cols[idx % len(cable_cols)], roughness=0.4)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.028, depth=2.0, vertices=8, location=(cx, 0.36, 2.25))
        cb = bpy.context.active_object
        cb.data.materials.append(mat_cb)
        cb.parent = grp

    plaque_path = skia_props.render_plaque("DON'T ASK", Path(bpy.app.tempdir or "/tmp") / "dont_ask.png", bg_hex="#18181b", fg_hex="#ffffff", border_hex="#ffd60a")
    bpy.ops.mesh.primitive_plane_add(size=0.82, location=(0, 0.48, 1.94), rotation=(math.radians(90), 0, 0))
    pl = bpy.context.active_object
    pl.scale = (1.25, 0.62, 1.0)
    pl.data.materials.append(_make_image_material("MAT_DontAsk", plaque_path, emission_strength=0.6))
    pl.parent = grp
    return grp


def build_stylized_tree(loc=(0, 0, 0), scale_f=1.0, scale=None):
    if scale is not None:
        scale_f = scale
    mat_trunk = sc.make_pbr_material("MAT_TreeTrunk", base_color=(0.30, 0.16, 0.07, 1.0), roughness=0.80, bump_strength=0.18)
    mat_leaf = sc.make_pbr_material("MAT_TreeLeaf", base_color=(0.06, 0.34, 0.06, 1.0), roughness=0.64, bump_strength=0.16)
    grp = bpy.data.objects.new("Tree_Root", None)
    grp.location = loc
    grp.scale = (scale_f, scale_f, scale_f)
    _link(grp)

    bpy.ops.mesh.primitive_cylinder_add(radius=0.14, depth=1.25, vertices=10, location=(0, 0, 0.62))
    trunk = bpy.context.active_object
    trunk.data.materials.append(mat_trunk)
    trunk.parent = grp

    for ox, oy, oz, rad in ((0, 0, 1.55, 0.62), (-0.36, 0.12, 1.38, 0.44), (0.38, -0.10, 1.40, 0.46)):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=rad, segments=14, ring_count=10, location=(ox, oy, oz))
        leaf = bpy.context.active_object
        leaf.data.materials.append(mat_leaf)
        leaf.parent = grp
    return grp


def build_valley_hills(loc=(0, 0, 0), cutaway_cap=False):
    """Sunlit wildflower valley hills with rich lush grass, winding dirt path, trees, bunker hatch dome, and flowers."""
    mat_grass = sc.make_pbr_material("MAT_ValleyGrass", base_color=(0.08, 0.38, 0.07, 1.0), roughness=0.72, bump_strength=0.24)
    size = 14.0 if cutaway_cap else 20.0
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=24, y_subdivisions=24, size=size, location=loc)
    hills = bpy.context.active_object
    for v in hills.data.vertices:
        h = 0.42 * math.sin(v.co.x * 0.45) * math.cos(v.co.y * 0.4) + 0.16 * math.sin(v.co.x * 1.1)
        v.co.z = max(0.05, h + 0.35) if cutaway_cap else h
    for p in hills.data.polygons:
        p.use_smooth = True
    hills.data.materials.append(mat_grass)

    if not cutaway_cap:
        # Winding tan dirt path + lush green trees + hillside bunker hatches
        mat_path = sc.make_pbr_material("MAT_DirtPath", base_color=(0.56, 0.42, 0.28, 1.0), roughness=0.85, bump_strength=0.16)
        for pi in range(10):
            py = -1.2 + pi * 0.85
            px = math.sin(py * 0.55) * 0.65
            pz = loc[2] + 0.42 * math.sin(px * 0.45) * math.cos(py * 0.4) + 0.16 * math.sin(px * 1.1) + 0.02
            bpy.ops.mesh.primitive_cylinder_add(radius=0.38, depth=0.06, vertices=14, location=(loc[0] + px, loc[1] + py, pz))
            st = bpy.context.active_object
            st.data.materials.append(mat_path)

        build_stylized_tree((loc[0] - 1.85, loc[1] + 2.6, loc[2] + 0.15), scale_f=1.15)
        build_stylized_tree((loc[0] + 2.15, loc[1] + 3.4, loc[2] + 0.10), scale_f=1.25)

        mat_hatch = sc.make_pbr_material("MAT_HillBunker", base_color=(0.28, 0.31, 0.35, 1.0), metallic=0.82, roughness=0.4)
        for hx, hy in ((1.45, 2.2), (-1.55, 4.4)):
            hz = loc[2] + 0.42 * math.sin(hx * 0.45) * math.cos(hy * 0.4) + 0.16 * math.sin(hx * 1.1) + 0.22
            bpy.ops.mesh.primitive_cylinder_add(radius=0.52, depth=0.38, vertices=24, location=(loc[0] + hx, loc[1] + hy, hz), rotation=(math.radians(78), 0, 0))
            hb = bpy.context.active_object
            hb.data.materials.append(mat_hatch)

        # Flying birds in upper sky
        mat_bird = sc.make_pbr_material("MAT_Bird", base_color=(0.08, 0.09, 0.12, 1.0), roughness=0.5)
        for bx, bz in ((-1.1, 4.4), (-0.7, 4.65), (-0.35, 4.5), (0.55, 4.75), (0.95, 4.55)):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(bx, 8.5, bz), rotation=(0, 0.3, 0))
            b = bpy.context.active_object
            b.scale = (0.22, 0.04, 0.04)
            b.data.materials.append(mat_bird)

    flower_mats = [
        sc.make_pbr_material("MAT_FlowerYellow", base_color=(1.0, 0.85, 0.12, 1.0), roughness=0.35),
        sc.make_pbr_material("MAT_FlowerPink", base_color=(0.98, 0.38, 0.62, 1.0), roughness=0.35),
        sc.make_pbr_material("MAT_FlowerWhite", base_color=(0.98, 0.98, 1.0, 1.0), roughness=0.35),
    ]
    for i in range(44):
        fx = ((i * 37) % 100 - 50) * 0.09
        fy = ((i * 53) % 100 - 50) * 0.09
        h = 0.42 * math.sin(fx * 0.45) * math.cos(fy * 0.4) + 0.16 * math.sin(fx * 1.1)
        fz = loc[2] + (max(0.05, h + 0.35) if cutaway_cap else h) + 0.04
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.055, segments=8, ring_count=6, location=(loc[0] + fx, loc[1] + fy, fz))
        fl = bpy.context.active_object
        fl.data.materials.append(flower_mats[i % len(flower_mats)])
    return hills


def make_silo_cutaway_grid(cols=3, floors=5, loc=(0, 0, 0)):
    """Multi-silo underground cross-section cutaway grid with illuminated living floors."""
    mat_conc = sc.make_pbr_material("MAT_SiloConc", base_color=(0.24, 0.26, 0.29, 1.0), roughness=0.82, bump_strength=0.16)
    mat_glow = sc.make_pbr_material("MAT_SiloLevelGlow", base_color=(1.0, 0.85, 0.48, 1.0), emission_color=(1.0, 0.78, 0.35, 1.0), emission_strength=2.2)
    grp = bpy.data.objects.new("SiloCutawayGrid", None)
    grp.location = loc
    _link(grp)

    for c in range(cols):
        cx = (c - (cols - 1) * 0.5) * 1.45
        bpy.ops.mesh.primitive_cylinder_add(radius=0.58, depth=floors * 0.52, vertices=24, location=(cx, 0.15, floors * 0.26))
        shaft = bpy.context.active_object
        shaft.data.materials.append(mat_conc)
        shaft.parent = grp
        for fl in range(floors):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(cx, -0.35, 0.28 + fl * 0.50))
            win = bpy.context.active_object
            win.scale = (0.78, 0.14, 0.26)
            win.data.materials.append(mat_glow)
            win.parent = grp
    return grp


# ==============================================================================
# GOOPIE-TOWN-V2 UGC-GRADE ROBLOX CHARACTERS, WORLD KIT & LIFE MOTION
# ==============================================================================

def _make_alpha_card_material(name, image_path, emission_strength=0.18, roughness=0.45):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(image_path), check_existing=True)
    tex.extension = "CLIP"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if "Emission Color" in bsdf.inputs:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    elif "Emission" in bsdf.inputs:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission"])
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    try:
        mat.blend_method = "BLEND"
    except Exception:
        pass
    return mat


def build_floating_card_plane(name, image_path, loc=(0, 0, 2.2), width=1.1, height=0.40, rot_deg=(90, 0, 0), emission_strength=0.35):
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=loc, rotation=tuple(math.radians(a) for a in rot_deg))
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (width, height, 1.0)
    obj.data.materials.append(_make_alpha_card_material(f"MAT_{name}", image_path, emission_strength=emission_strength))
    return obj


def add_sculpted_hair(head_pivot, style="spiky", hair_color=(0.45, 0.22, 0.09, 1.0), acc_color=(0.90, 0.22, 0.20, 1.0), name="Hair"):
    mat_hair = sc.make_pbr_material(f"MAT_{name}", base_color=hair_color, roughness=0.28, bump_strength=0.04)
    mat_acc = sc.make_pbr_material(f"MAT_{name}_Acc", base_color=acc_color, roughness=0.32)
    style = (style or "spiky").lower()

    if style == "spiky":
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.295, segments=16, ring_count=10, location=(0, 0.02, 0.18))
        cap = bpy.context.active_object
        cap.scale = (1.02, 1.02, 0.56)
        cap.data.materials.append(mat_hair)
        cap.parent = head_pivot
        spikes = [
            ((0.0, -0.05, 0.34), (0.35, 0.0, 0.0), 0.13, 0.24),
            ((-0.14, -0.02, 0.31), (0.25, -0.45, 0.2), 0.11, 0.22),
            ((0.14, -0.02, 0.31), (0.25, 0.45, -0.2), 0.11, 0.22),
            ((-0.20, 0.08, 0.26), (-0.2, -0.65, 0.0), 0.10, 0.20),
            ((0.20, 0.08, 0.26), (-0.2, 0.65, 0.0), 0.10, 0.20),
            ((0.0, 0.16, 0.28), (-0.55, 0.0, 0.0), 0.12, 0.22),
            ((-0.10, -0.21, 0.22), (0.95, -0.20, 0.0), 0.08, 0.16),
            ((0.10, -0.21, 0.22), (0.95, 0.20, 0.0), 0.08, 0.16),
        ]
        for loc, rot, r, d in spikes:
            bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=0.015, depth=d, vertices=10, location=loc, rotation=rot)
            sp = bpy.context.active_object
            sc.add_bevel_smooth(sp, 0.006, 1)
            sp.data.materials.append(mat_hair)
            sp.parent = head_pivot

    elif style == "parted":
        for sx in (-0.11, 0.11):
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.19, segments=14, ring_count=8, location=(sx, -0.01, 0.17))
            lobe = bpy.context.active_object
            lobe.scale = (0.95, 1.15, 0.72)
            lobe.data.materials.append(mat_hair)
            lobe.parent = head_pivot
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0.18, 0.05))
        back = bpy.context.active_object
        back.scale = (0.48, 0.14, 0.34)
        sc.add_bevel_smooth(back, 0.02, 2)
        back.data.materials.append(mat_hair)
        back.parent = head_pivot

    elif style == "pigtails_bun":
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.27, segments=16, ring_count=10, location=(0, 0.03, 0.14))
        cap = bpy.context.active_object
        cap.scale = (1.02, 1.02, 0.62)
        cap.data.materials.append(mat_hair)
        cap.parent = head_pivot
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.14, segments=14, ring_count=10, location=(0, 0.08, 0.33))
        bun = bpy.context.active_object
        bun.data.materials.append(mat_hair)
        bun.parent = head_pivot
        bpy.ops.mesh.primitive_torus_add(major_radius=0.11, minor_radius=0.022, location=(0, 0.08, 0.26))
        band = bpy.context.active_object
        band.data.materials.append(mat_acc)
        band.parent = head_pivot

    elif style == "elder_beard":
        for sx in (-0.23, 0.23):
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.09, segments=10, ring_count=8, location=(sx, 0.02, 0.10))
            tuft = bpy.context.active_object
            tuft.scale = (0.7, 1.2, 0.85)
            tuft.data.materials.append(mat_hair)
            tuft.parent = head_pivot
        bpy.ops.mesh.primitive_cone_add(radius1=0.16, radius2=0.03, depth=0.38, vertices=12, location=(0, -0.22, -0.24), rotation=(math.radians(172), 0, 0))
        beard = bpy.context.active_object
        sc.add_bevel_smooth(beard, 0.01, 2)
        beard.data.materials.append(mat_hair)
        beard.parent = head_pivot
        for sx, rz in ((-0.09, 0.28), (0.09, -0.28)):
            bpy.ops.mesh.primitive_cone_add(radius1=0.045, radius2=0.01, depth=0.16, vertices=8, location=(sx, -0.26, -0.09), rotation=(0, math.radians(90 if sx < 0 else -90), rz))
            stache = bpy.context.active_object
            stache.data.materials.append(mat_hair)
            stache.parent = head_pivot

    elif style == "cap_headphones":
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.27, segments=16, ring_count=10, location=(0, 0.01, 0.16))
        dome = bpy.context.active_object
        dome.scale = (1.02, 1.05, 0.56)
        dome.data.materials.append(mat_acc)
        dome.parent = head_pivot
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -0.26, 0.11))
        brim = bpy.context.active_object
        brim.scale = (0.38, 0.22, 0.035)
        sc.add_bevel_smooth(brim, 0.01, 2)
        brim.data.materials.append(mat_acc)
        brim.parent = head_pivot
        for sx in (-0.28, 0.28):
            bpy.ops.mesh.primitive_cylinder_add(radius=0.11, depth=0.07, vertices=16, location=(sx, 0.0, 0.01), rotation=(0, math.radians(90), 0))
            cup = bpy.context.active_object
            sc.add_bevel_smooth(cup, 0.01, 2)
            cup.data.materials.append(mat_hair)
            cup.parent = head_pivot


def make_goopie_character(
    name="GoopieHero",
    loc=(0, 0, 0),
    rot_z=0.0,
    skin=(0.96, 0.72, 0.52, 1.0),
    shirt=(0.13, 0.50, 0.93, 1.0),
    pants=(0.15, 0.22, 0.36, 1.0),
    shoes=(0.92, 0.22, 0.20, 1.0),
    hair_color=(0.48, 0.24, 0.10, 1.0),
    hair_style="spiky",
    face_path=None,
    emblem_path=None,
    scale=1.0,
):
    """UGC-grade beveled Roblox character with sculpted 3D hair, shirt decal, cuffs, and two-tone sneakers."""
    mat_skin = sc.make_pbr_material(f"MAT_{name}_Skin", base_color=skin, roughness=0.40)
    mat_shirt = sc.make_pbr_material(f"MAT_{name}_Shirt", base_color=shirt, roughness=0.48)
    mat_pants = sc.make_pbr_material(f"MAT_{name}_Pants", base_color=pants, roughness=0.60)
    mat_shoe = sc.make_pbr_material(f"MAT_{name}_Shoe", base_color=shoes, roughness=0.42)
    mat_sole = sc.make_pbr_material(f"MAT_{name}_Sole", base_color=(0.96, 0.97, 0.99, 1.0), roughness=0.45)

    root = bpy.data.objects.new(name, None)
    root.location = loc
    root.rotation_euler = (0, 0, rot_z)
    root.scale = (scale, scale, scale)
    _link(root)

    legs = []
    for side, sx in (("L", -0.14), ("R", 0.14)):
        lp = bpy.data.objects.new(f"{name}_Leg_{side}", None)
        lp.location = (sx, 0, 0.72)
        _link(lp)
        lp.parent = root
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, -0.31))
        leg = bpy.context.active_object
        leg.scale = (0.24, 0.24, 0.56)
        sc.add_bevel_smooth(leg, 0.022, 2)
        leg.data.materials.append(mat_pants)
        leg.parent = lp
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -0.02, -0.63))
        shoe = bpy.context.active_object
        shoe.scale = (0.25, 0.29, 0.10)
        sc.add_bevel_smooth(shoe, 0.018, 2)
        shoe.data.materials.append(mat_shoe)
        shoe.parent = lp
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -0.02, -0.69))
        sole = bpy.context.active_object
        sole.scale = (0.26, 0.30, 0.05)
        sc.add_bevel_smooth(sole, 0.012, 2)
        sole.data.materials.append(mat_sole)
        sole.parent = lp
        legs.append(lp)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 1.04))
    torso = bpy.context.active_object
    torso.scale = (0.54, 0.30, 0.64)
    sc.add_bevel_smooth(torso, 0.024, 2)
    torso.data.materials.append(mat_shirt)
    torso.parent = root

    if emblem_path:
        bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0, -0.153, 1.05), rotation=(math.radians(90), 0, 0))
        em = bpy.context.active_object
        em.scale = (0.44, 0.52, 1.0)
        em.data.materials.append(_make_alpha_card_material(f"MAT_{name}_Emblem", emblem_path, emission_strength=0.05, roughness=0.45))
        em.parent = root

    arms = []
    for side, sx in (("L", -0.40), ("R", 0.40)):
        ap = bpy.data.objects.new(f"{name}_Arm_{side}", None)
        ap.location = (sx, 0, 1.32)
        _link(ap)
        ap.parent = root
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, -0.18))
        sleeve = bpy.context.active_object
        sleeve.scale = (0.22, 0.22, 0.32)
        sc.add_bevel_smooth(sleeve, 0.020, 2)
        sleeve.data.materials.append(mat_shirt)
        sleeve.parent = ap
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, -0.44))
        hand = bpy.context.active_object
        hand.scale = (0.20, 0.20, 0.24)
        sc.add_bevel_smooth(hand, 0.022, 2)
        hand.data.materials.append(mat_skin)
        hand.parent = ap
        arms.append(ap)

    head_pivot = bpy.data.objects.new(f"{name}_Head", None)
    head_pivot.location = (0, 0, 1.62)
    _link(head_pivot)
    head_pivot.parent = root

    bpy.ops.mesh.primitive_cylinder_add(radius=0.255, depth=0.46, vertices=24, location=(0, 0, 0))
    head = bpy.context.active_object
    sc.add_bevel_smooth(head, 0.038, 2)
    head.data.materials.append(mat_skin)
    head.parent = head_pivot

    if face_path:
        bpy.ops.mesh.primitive_plane_add(size=0.42, location=(0, -0.258, -0.01), rotation=(math.radians(90), 0, 0))
        fp = bpy.context.active_object
        fp.data.materials.append(_make_alpha_card_material(f"MAT_{name}_Face", face_path, emission_strength=0.04, roughness=0.40))
        fp.parent = head_pivot

    add_sculpted_hair(head_pivot, style=hair_style, hair_color=hair_color, name=f"{name}_Hair")
    return {"root": root, "torso": torso, "head": head_pivot, "arms": arms, "legs": legs, "base_z": loc[2]}


def animate_idle_bob(char_dict, t, phase=0.0, amp=0.022):
    bz = char_dict.get("base_z", 0.0)
    char_dict["root"].location.z = bz + amp * math.sin(t * 3.6 + phase)
    char_dict["head"].rotation_euler.x = math.radians(2.5 * math.sin(t * 2.4 + phase))


def animate_walk_cycle(char_dict, t, speed=5.2, stride=0.48):
    s = math.sin(t * speed)
    char_dict["legs"][0].rotation_euler.x = s * stride
    char_dict["legs"][1].rotation_euler.x = -s * stride
    char_dict["arms"][0].rotation_euler.x = -s * stride * 0.75
    char_dict["arms"][1].rotation_euler.x = s * stride * 0.75
    char_dict["root"].location.z = char_dict.get("base_z", 0.0) + abs(s) * 0.035


def animate_head_look(char_dict, yaw_deg=0.0, pitch_deg=0.0):
    char_dict["head"].rotation_euler.z = math.radians(yaw_deg)
    char_dict["head"].rotation_euler.x = math.radians(pitch_deg)


def animate_arm_gesture(char_dict, side="right", pitch_deg=-55.0, roll_deg=15.0):
    idx = 1 if side == "right" else 0
    sign = 1.0 if side == "right" else -1.0
    char_dict["arms"][idx].rotation_euler = (math.radians(pitch_deg), math.radians(roll_deg * sign), 0.0)


def build_goopie_town_street(loc=(0, 0, 0), drab=False):
    """'100 Small Details' town main street: cobblestone + red brick runner, colorful townhouses, bunting flags, lamps & trees."""
    grp = bpy.data.objects.new("GoopieTownStreet", None)
    grp.location = loc
    _link(grp)

    mat_cobble = sc.make_cobblestone_material("MAT_TownCobble", scale=7.5, tint=(0.36, 0.35, 0.33, 1.0) if drab else (0.48, 0.52, 0.58, 1.0))
    mat_brick = sc.make_brick_runner_material(
        "MAT_TownBrick",
        brick_col=(0.42, 0.38, 0.36, 1.0) if drab else (0.72, 0.22, 0.20, 1.0),
        scale=6.5,
    )
    mat_grass = sc.make_textured_grass_material(
        "MAT_TownGrass",
        c_dark=(0.24, 0.25, 0.20, 1.0) if drab else (0.10, 0.42, 0.12, 1.0),
        c_bright=(0.34, 0.34, 0.28, 1.0) if drab else (0.26, 0.66, 0.18, 1.0),
    )

    bpy.ops.mesh.primitive_plane_add(size=24.0, location=(0, 6.0, 0.0))
    road = bpy.context.active_object
    road.data.materials.append(mat_cobble)
    road.parent = grp

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 6.0, 0.01))
    runner = bpy.context.active_object
    runner.scale = (2.1, 20.0, 0.04)
    sc.add_bevel_smooth(runner, 0.015, 2)
    runner.data.materials.append(mat_brick)
    runner.parent = grp

    for sx in (-6.5, 6.5):
        bpy.ops.mesh.primitive_plane_add(size=10.0, location=(sx, 6.0, -0.005))
        gp = bpy.context.active_object
        gp.scale = (0.8, 2.2, 1.0)
        gp.data.materials.append(mat_grass)
        gp.parent = grp

    house_pal = [
        ((0.92, 0.36, 0.32, 1.0), (0.22, 0.36, 0.68, 1.0)),
        ((0.30, 0.68, 0.94, 1.0), (0.86, 0.34, 0.18, 1.0)),
        ((0.96, 0.78, 0.24, 1.0), (0.24, 0.56, 0.36, 1.0)),
        ((0.72, 0.44, 0.88, 1.0), (0.92, 0.54, 0.20, 1.0)),
    ]
    mat_win = sc.make_pbr_material("MAT_TownWindow", base_color=(0.74, 0.90, 1.0, 1.0), emission_color=(1.0, 0.88, 0.55, 1.0), emission_strength=0.6 if drab else 1.2)
    mat_frame = sc.make_pbr_material("MAT_TownTrim", base_color=(0.96, 0.96, 0.98, 1.0), roughness=0.4)

    for row_i, y in enumerate((2.2, 5.4, 8.6, 11.8)):
        for side_i, sx in enumerate((-3.2, 3.2)):
            wc, rc = house_pal[(row_i + side_i) % len(house_pal)]
            if drab:
                wc = (0.38, 0.37, 0.35, 1.0)
                rc = (0.26, 0.26, 0.25, 1.0)
            mw = sc.make_pbr_material(f"MAT_TH_W_{row_i}_{side_i}", base_color=wc, roughness=0.52)
            mr = sc.make_pbr_material(f"MAT_TH_R_{row_i}_{side_i}", base_color=rc, roughness=0.48)
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx, y, 1.45))
            hb = bpy.context.active_object
            hb.scale = (2.3, 2.3, 2.9)
            sc.add_bevel_smooth(hb, 0.03, 2)
            hb.data.materials.append(mw)
            hb.parent = grp
            bpy.ops.mesh.primitive_cone_add(radius1=1.85, radius2=0.05, depth=1.35, vertices=4, location=(sx, y, 3.55), rotation=(0, 0, math.radians(45)))
            rf = bpy.context.active_object
            sc.add_bevel_smooth(rf, 0.02, 2)
            rf.data.materials.append(mr)
            rf.parent = grp
            face_x = sx + (1.16 if sx < 0 else -1.16)
            for wz in (1.05, 2.10):
                bpy.ops.mesh.primitive_cube_add(size=1.0, location=(face_x, y, wz))
                wf = bpy.context.active_object
                wf.scale = (0.08, 0.72, 0.62)
                wf.data.materials.append(mat_frame)
                wf.parent = grp
                bpy.ops.mesh.primitive_cube_add(size=1.0, location=(face_x + (0.02 if sx < 0 else -0.02), y, wz))
                wg = bpy.context.active_object
                wg.scale = (0.06, 0.56, 0.46)
                wg.data.materials.append(mat_win)
                wg.parent = grp

    # Overhead bunting flags & string lights
    flag_mats = [
        sc.make_pbr_material("MAT_FlagRed", base_color=(0.94, 0.22, 0.22, 1.0), roughness=0.4),
        sc.make_pbr_material("MAT_FlagYel", base_color=(0.98, 0.82, 0.16, 1.0), roughness=0.4),
        sc.make_pbr_material("MAT_FlagBlu", base_color=(0.20, 0.58, 0.96, 1.0), roughness=0.4),
        sc.make_pbr_material("MAT_FlagGrn", base_color=(0.22, 0.78, 0.34, 1.0), roughness=0.4),
    ]
    mat_wire = sc.make_pbr_material("MAT_Wire", base_color=(0.12, 0.12, 0.14, 1.0), roughness=0.5)
    for y in (2.4, 5.6, 8.8):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.015, depth=4.4, location=(0, y, 2.95), rotation=(0, math.radians(90), 0))
        wire = bpy.context.active_object
        wire.data.materials.append(mat_wire)
        wire.parent = grp
        for fi, fx in enumerate((-1.6, -1.0, -0.4, 0.2, 0.8, 1.4)):
            bpy.ops.mesh.primitive_cone_add(radius1=0.14, radius2=0.01, depth=0.26, vertices=3, location=(fx, y, 2.80), rotation=(math.radians(180), 0, 0))
            fl = bpy.context.active_object
            fl.data.materials.append(flag_mats[fi % len(flag_mats)])
            fl.parent = grp

    if not drab:
        for tx, ty in ((-1.7, 3.8), (1.7, 3.8), (-1.7, 7.0), (1.7, 7.0)):
            tr = build_stylized_tree(loc=(tx, ty, 0.0), scale=0.85)
            tr.parent = grp
    return grp


def build_cozy_bedroom(loc=(0, 0, 0), poster_path=None):
    """Lived-in toy-3D bedroom: striped wallpaper, hardwood floor, striped rug, bed, desk, monitor, lamp & string lights."""
    grp = bpy.data.objects.new("CozyBedroom", None)
    grp.location = loc
    _link(grp)

    mat_wall = sc.make_striped_wallpaper_material("MAT_BedWall", scale=14.0)
    mat_floor = sc.make_hardwood_planks_material("MAT_BedFloor", scale=5.0)
    mat_rug = sc.make_striped_wallpaper_material("MAT_PinkRug", c1=(0.98, 0.48, 0.72, 1.0), c2=(0.98, 0.94, 0.96, 1.0), scale=8.0)
    mat_wood = sc.make_pbr_material("MAT_BedWood", base_color=(0.56, 0.34, 0.16, 1.0), roughness=0.45)
    mat_blanket = sc.make_pbr_material("MAT_Blanket", base_color=(0.24, 0.56, 0.94, 1.0), roughness=0.65)
    mat_pillow = sc.make_pbr_material("MAT_Pillow", base_color=(0.98, 0.98, 1.0, 1.0), roughness=0.60)
    mat_lamp = sc.make_pbr_material("MAT_DeskLamp", base_color=(1.0, 0.90, 0.55, 1.0), emission_color=(1.0, 0.85, 0.45, 1.0), emission_strength=3.0)

    bpy.ops.mesh.primitive_plane_add(size=8.0, location=(0, 0, 0))
    fl = bpy.context.active_object
    fl.data.materials.append(mat_floor)
    fl.parent = grp

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 2.4, 1.8))
    bw = bpy.context.active_object
    bw.scale = (7.2, 0.14, 3.8)
    bw.data.materials.append(mat_wall)
    bw.parent = grp

    for sx in (-2.4, 2.4):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx, 0.2, 1.8))
        sw = bpy.context.active_object
        sw.scale = (0.14, 4.8, 3.8)
        sw.data.materials.append(mat_wall)
        sw.parent = grp

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -0.2, 0.015))
    rug = bpy.context.active_object
    rug.scale = (2.2, 2.8, 0.025)
    sc.add_bevel_smooth(rug, 0.01, 2)
    rug.data.materials.append(mat_rug)
    rug.parent = grp

    # Bed on left
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-1.45, 1.1, 0.30))
    bed = bpy.context.active_object
    bed.scale = (1.35, 2.1, 0.42)
    sc.add_bevel_smooth(bed, 0.03, 2)
    bed.data.materials.append(mat_blanket)
    bed.parent = grp
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-1.45, 1.95, 0.56))
    pil = bpy.context.active_object
    pil.scale = (0.85, 0.42, 0.18)
    sc.add_bevel_smooth(pil, 0.04, 2)
    pil.data.materials.append(mat_pillow)
    pil.parent = grp

    # Desk + lamp on right
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(1.35, 1.45, 0.78))
    desk = bpy.context.active_object
    desk.scale = (1.5, 0.85, 0.08)
    sc.add_bevel_smooth(desk, 0.02, 2)
    desk.data.materials.append(mat_wood)
    desk.parent = grp
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.14, location=(1.85, 1.45, 1.05))
    lamp = bpy.context.active_object
    lamp.data.materials.append(mat_lamp)
    lamp.parent = grp

    # Wall clock
    bpy.ops.mesh.primitive_cylinder_add(radius=0.28, depth=0.06, vertices=24, location=(-0.9, 2.28, 2.15), rotation=(math.radians(90), 0, 0))
    clk = bpy.context.active_object
    clk.data.materials.append(mat_pillow)
    clk.parent = grp

    if poster_path:
        p = build_floating_card_plane("BedroomPoster", poster_path, loc=(0.45, 2.28, 2.0), width=1.15, height=0.75, emission_strength=0.15)
        p.parent = grp
    return grp
