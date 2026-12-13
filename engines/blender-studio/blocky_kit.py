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
    if expression in ("surprised", "shocked_O"):
        d.ellipse([106, 164, 150, 210], fill=(60, 18, 18, 255), outline=(25, 25, 25, 255), width=4)
    elif expression in ("worried", "frown"):
        d.arc([94, 174, 162, 212], 190, 350, fill=(45, 20, 20, 255), width=7)
    elif expression == "determined":
        d.line([(98, 184), (158, 178)], fill=(45, 20, 20, 255), width=7)
    else:
        # neutral / smile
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
    outfit_color=(0.24, 0.30, 0.38, 1.0),
    pants_color=(0.14, 0.16, 0.20, 1.0),
    hair_style="spiky",
    hair_color=(0.28, 0.16, 0.08, 1.0),
    expression="neutral",
    with_oxygen_pack=False,
    loc=(0, 0, 0),
):
    """Smooth capped cylinder head + beveled blocky body/limbs + modular hair/hazmat + Skia OXYGEN pack."""
    root = bpy.data.objects.new(f"{name}_Root", None)
    root.location = loc
    _link(root)

    mat_skin = sc.make_pbr_material(f"MAT_{name}_Skin", base_color=(0.94, 0.77, 0.64, 1.0), roughness=0.44)
    mat_outfit = sc.make_pbr_material(f"MAT_{name}_Outfit", base_color=outfit_color, roughness=0.52)
    mat_pants = sc.make_pbr_material(f"MAT_{name}_Pants", base_color=pants_color, roughness=0.58)
    mat_hair = sc.make_pbr_material(f"MAT_{name}_Hair", base_color=hair_color, roughness=0.62)
    mat_face = _make_face_material(f"MAT_{name}_Face_{expression}", expression)

    for sx in (-0.11, 0.11):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx, 0, 0.32))
        leg = bpy.context.active_object
        leg.scale = (0.18, 0.18, 0.64)
        sc.add_bevel_smooth(leg, 0.015, 2)
        leg.data.materials.append(mat_pants)
        leg.parent = root

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0.94))
    torso = bpy.context.active_object
    torso.scale = (0.42, 0.24, 0.58)
    sc.add_bevel_smooth(torso, 0.02, 2)
    torso.data.materials.append(mat_outfit)
    torso.parent = root

    arms = []
    for sx in (-0.31, 0.31):
        ap = bpy.data.objects.new(f"{name}_Arm_{'L' if sx < 0 else 'R'}", None)
        ap.location = (sx, 0, 1.15)
        _link(ap)
        ap.parent = root
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, -0.22))
        am = bpy.context.active_object
        am.scale = (0.16, 0.18, 0.52)
        sc.add_bevel_smooth(am, 0.015, 2)
        am.data.materials.append(mat_outfit)
        am.parent = ap
        arms.append(ap)

    # Smooth capped cylinder Roblox head
    head_pivot = bpy.data.objects.new(f"{name}_Head", None)
    head_pivot.location = (0, 0, 1.46)
    _link(head_pivot)
    head_pivot.parent = root

    bpy.ops.mesh.primitive_cylinder_add(radius=0.22, depth=0.40, vertices=32, location=(0, 0, 0))
    head = bpy.context.active_object
    sc.add_bevel_smooth(head, 0.035, 3)
    head.data.materials.append(mat_skin)
    head.parent = head_pivot

    bpy.ops.mesh.primitive_plane_add(size=0.32, location=(0, -0.222, 0.0), rotation=(math.radians(90), 0, 0))
    face = bpy.context.active_object
    face.data.materials.append(mat_face)
    face.parent = head_pivot

    if hair_style == "hazmat":
        mat_bubble = sc.make_pbr_material(f"MAT_{name}_Bubble", base_color=(0.86, 0.95, 1.0, 1.0), roughness=0.06, transmission=0.82, alpha=0.35, coat_weight=0.9)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.30, segments=28, ring_count=18, location=(0, 0, 0.03))
        bubble = bpy.context.active_object
        bubble.data.materials.append(mat_bubble)
        bubble.parent = head_pivot
    elif hair_style == "cap":
        mat_cap = sc.make_pbr_material(f"MAT_{name}_Cap", base_color=(0.14, 0.18, 0.25, 1.0), roughness=0.55)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.23, depth=0.11, vertices=28, location=(0, 0, 0.19))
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
        for dx, dz in ((-0.08, 0.23), (0.0, 0.26), (0.08, 0.23)):
            bpy.ops.mesh.primitive_cone_add(radius1=0.08, depth=0.14, vertices=8, location=(dx, 0, dz))
            sp = bpy.context.active_object
            sp.data.materials.append(mat_hair)
            sp.parent = head_pivot

    if with_oxygen_pack:
        mat_pack = sc.make_pbr_material(f"MAT_{name}_Oxy", base_color=(0.76, 0.78, 0.82, 1.0), metallic=0.82, roughness=0.3)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0.20, 0.96))
        pk = bpy.context.active_object
        pk.scale = (0.34, 0.16, 0.42)
        sc.add_bevel_smooth(pk, 0.02, 2)
        pk.data.materials.append(mat_pack)
        pk.parent = root

        lbl_path = skia_props.render_oxygen_label("OXYGEN", "98%", Path(bpy.app.tempdir or "/tmp") / f"{name}_oxy.png")
        bpy.ops.mesh.primitive_plane_add(size=0.26, location=(0, 0.285, 0.98), rotation=(math.radians(90), 0, math.radians(180)))
        lbl = bpy.context.active_object
        lbl.scale = (1.0, 0.5, 1.0)
        lbl.data.materials.append(_make_image_material(f"MAT_{name}_OxyLbl", lbl_path, emission_strength=0.4))
        lbl.parent = root

    return {"root": root, "torso": torso, "head": head_pivot, "arms": arms, "face": face}


def build_silo_vault_door(loc=(0, 0, 0), open_fraction=0.0):
    """Heavy circular steel vault door with rotating red wheel valve, blinking beacon, and NO EXIT plaque."""
    mat_steel = sc.make_pbr_material("MAT_VaultSteel", base_color=(0.32, 0.35, 0.39, 1.0), metallic=0.9, roughness=0.38, bump_strength=0.1)
    mat_valve = sc.make_pbr_material("MAT_VaultRed", base_color=(0.88, 0.12, 0.10, 1.0), metallic=0.5, roughness=0.32)
    mat_beacon = sc.make_pbr_material("MAT_VaultBeacon", base_color=(1.0, 0.15, 0.1, 1.0), emission_color=(1.0, 0.1, 0.05, 1.0), emission_strength=5.5)

    grp = bpy.data.objects.new("VaultDoor_Root", None)
    grp.location = loc
    _link(grp)

    bpy.ops.mesh.primitive_cylinder_add(radius=1.15, depth=0.24, vertices=36, location=(open_fraction * 1.4, 0, 1.25), rotation=(math.radians(90), 0, 0))
    door = bpy.context.active_object
    sc.add_bevel_smooth(door, 0.02, 2)
    door.data.materials.append(mat_steel)
    door.parent = grp

    bpy.ops.mesh.primitive_torus_add(major_radius=0.28, minor_radius=0.04, major_segments=28, minor_segments=10, location=(open_fraction * 1.4, -0.15, 1.25), rotation=(math.radians(90), 0, 0))
    wheel = bpy.context.active_object
    wheel.data.materials.append(mat_valve)
    wheel.parent = grp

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
    """Dual-monitor control desk with Skia telemetry screens + DON'T ASK wall plaque."""
    mat_desk = sc.make_pbr_material("MAT_CtrlDesk", base_color=(0.16, 0.18, 0.22, 1.0), metallic=0.6, roughness=0.4)
    grp = bpy.data.objects.new("ControlRoom_Root", None)
    grp.location = loc
    _link(grp)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0.72))
    desk = bpy.context.active_object
    desk.scale = (2.1, 0.85, 0.10)
    sc.add_bevel_smooth(desk, 0.015, 2)
    desk.data.materials.append(mat_desk)
    desk.parent = grp

    s1 = skia_props.render_landscape_monitor("wasteland", "CAM 01: DEAD ZONE", Path(bpy.app.tempdir or "/tmp") / "mon1.png")
    s2 = skia_props.render_landscape_monitor("lush", "CAM 02: LIVE GREEN", Path(bpy.app.tempdir or "/tmp") / "mon2.png")
    for sx, scr in ((-0.54, s1), (0.54, s2)):
        bpy.ops.mesh.primitive_plane_add(size=0.86, location=(sx, 0.1, 1.20), rotation=(math.radians(78), 0, 0))
        mon = bpy.context.active_object
        mon.scale = (1.12, 0.74, 1.0)
        mon.data.materials.append(_make_image_material(f"MAT_Mon_{sx}", scr, emission_strength=1.8))
        mon.parent = grp

    # Hanging dark ceiling cables behind monitors
    mat_cable = sc.make_pbr_material("MAT_CtrlCable", base_color=(0.06, 0.06, 0.08, 1.0), roughness=0.4)
    for cx in (-0.85, -0.35, 0.25, 0.80):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.025, depth=1.6, vertices=8, location=(cx, 0.38, 2.25))
        cb = bpy.context.active_object
        cb.data.materials.append(mat_cable)
        cb.parent = grp

    plaque_path = skia_props.render_plaque("DON'T ASK", Path(bpy.app.tempdir or "/tmp") / "dont_ask.png", bg_hex="#18181b", fg_hex="#ffffff", border_hex="#ffd60a")
    bpy.ops.mesh.primitive_plane_add(size=0.75, location=(0, 0.55, 1.90), rotation=(math.radians(90), 0, 0))
    pl = bpy.context.active_object
    pl.scale = (1.2, 0.6, 1.0)
    pl.data.materials.append(_make_image_material("MAT_DontAsk", plaque_path, emission_strength=0.45))
    pl.parent = grp
    return grp


def build_valley_hills(loc=(0, 0, 0)):
    """Sunlit wildflower valley hills with procedural grass and bright flower dots."""
    mat_grass = sc.make_pbr_material("MAT_ValleyGrass", base_color=(0.18, 0.62, 0.18, 1.0), roughness=0.68, bump_strength=0.14)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=24, y_subdivisions=24, size=18.0, location=loc)
    hills = bpy.context.active_object
    for v in hills.data.vertices:
        v.co.z = 0.45 * math.sin(v.co.x * 0.45) * math.cos(v.co.y * 0.4) + 0.18 * math.sin(v.co.x * 1.1)
    for p in hills.data.polygons:
        p.use_smooth = True
    hills.data.materials.append(mat_grass)

    flower_mats = [
        sc.make_pbr_material("MAT_FlowerYellow", base_color=(1.0, 0.85, 0.12, 1.0), roughness=0.35),
        sc.make_pbr_material("MAT_FlowerPink", base_color=(0.98, 0.38, 0.62, 1.0), roughness=0.35),
        sc.make_pbr_material("MAT_FlowerWhite", base_color=(0.98, 0.98, 1.0, 1.0), roughness=0.35),
    ]
    for i in range(28):
        fx = ((i * 37) % 100 - 50) * 0.11
        fy = ((i * 53) % 100 - 50) * 0.11
        fz = loc[2] + 0.45 * math.sin(fx * 0.45) * math.cos(fy * 0.4) + 0.18 * math.sin(fx * 1.1) + 0.04
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.06, segments=8, ring_count=6, location=(loc[0] + fx, loc[1] + fy, fz))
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
