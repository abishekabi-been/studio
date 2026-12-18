"""
6-Shot Look-Dev Benchmark (`goopie-lookdev-v1`) calibrating `goopie-town-v2`
to `@goopie_yt` (`video_2.mp4` & `video_3.mp4`) visual quality.
"""

import math
import sys
from pathlib import Path

import bpy

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "engines" / "blender-studio"))
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import blocky_kit as bk  # noqa: E402
import skia_props as sp  # noqa: E402
import studio_core as sc  # noqa: E402

TEX_DIR = REPO_ROOT / "tmp" / "goopie_lookdev_tex"


def _clear_handlers():
    bpy.app.handlers.frame_change_post.clear()


def _tex(name, fn, *args, **kwargs):
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    p = TEX_DIR / name
    fn(p, *args, **kwargs)
    return p


def _hero(name="Eli", loc=(0, 0, 0), rot_z=0.0, expr="happy", hair="spiky", shirt=(0.13, 0.50, 0.93, 1.0), emblem="star"):
    face_p = _tex(f"face_{name}_{expr}.png", sp.render_goopie_face, expression=expr, blush=True, freckles=(expr == "frown"))
    bg = (int(shirt[0] * 255), int(shirt[1] * 255), int(shirt[2] * 255))
    emb_p = _tex(f"emblem_{name}_{emblem}.png", sp.render_shirt_emblem, emblem=emblem, bg_color=bg)
    return bk.make_goopie_character(
        name=name, loc=loc, rot_z=rot_z, shirt=shirt,
        hair_color=(0.48, 0.24, 0.10, 1.0), hair_style=hair,
        face_path=face_p, emblem_path=emb_p,
    )


def build_shot_01(scene, n_frames, fps):
    """Shot 1: Bright town main street, crowd, bunting flags & floating 👁 4,000,000 pill."""
    _clear_handlers()
    sc.setup_goopie_lighting(scene, "bright_town_day")
    bk.build_goopie_town_street(loc=(0, 0, 0), drab=False)

    hero = _hero("Eli_S1", loc=(0.0, 1.6, 0.0), expr="happy", hair="spiky", emblem="star")
    n1 = bk.make_goopie_character(
        "Crowd_1", loc=(-1.05, 3.0, 0.0), rot_z=-0.25,
        shirt=(0.94, 0.36, 0.62, 1.0), hair_color=(0.82, 0.84, 0.88, 1.0), hair_style="pigtails_bun",
        face_path=_tex("face_crowd1.png", sp.render_goopie_face, expression="happy", blush=True),
    )
    n2 = bk.make_goopie_character(
        "Crowd_2", loc=(1.10, 3.4, 0.0), rot_z=0.3,
        shirt=(0.24, 0.72, 0.38, 1.0), hair_color=(0.18, 0.16, 0.20, 1.0), hair_style="cap_headphones",
        face_path=_tex("face_crowd2.png", sp.render_goopie_face, expression="smirk", blush=True),
    )
    pill_p = _tex("pill_4m.png", sp.render_floating_pill, text="4,000,000", icon="eye", style="dark")
    pill = bk.build_floating_card_plane("Pill_4M", pill_p, loc=(0.0, 1.55, 2.38), width=1.18, height=0.34, emission_strength=0.45)

    cam, target = sc.setup_camera_dof(scene, "CAM_S1", loc=(0.0, -2.5, 1.65), target_loc=(0.0, 2.2, 1.25), lens=36.0, fstop=4.0)

    def _upd(scn):
        t = (scn.frame_current - 1) / max(1, fps)
        bk.animate_idle_bob(hero, t, phase=0.0)
        bk.animate_arm_gesture(hero, "right", pitch_deg=-42 + 8 * math.sin(t * 4.5), roll_deg=14)
        bk.animate_idle_bob(n1, t, phase=1.2)
        bk.animate_idle_bob(n2, t, phase=2.4)
        pill.location.z = 2.38 + 0.04 * math.sin(t * 3.5)
        cam.location.y = -2.5 + 0.55 * (t / max(1.0, n_frames / fps))

    bpy.app.handlers.frame_change_post.append(_upd)


def build_shot_02(scene, n_frames, fps):
    """Shot 2: Close-up protagonist reaction (glossy 3D spiky hair, blush, shocked_O face)."""
    _clear_handlers()
    sc.setup_goopie_lighting(scene, "bright_town_day")
    bk.build_goopie_town_street(loc=(0, 0, 0), drab=False)
    hero = _hero("Eli_S2", loc=(0.0, 1.2, 0.0), expr="shocked_o", hair="spiky", emblem="star")
    cam, target = sc.setup_camera_dof(scene, "CAM_S2", loc=(0.22, -0.35, 1.66), target_loc=(0.0, 1.15, 1.56), lens=50.0, fstop=2.8)

    def _upd(scn):
        t = (scn.frame_current - 1) / max(1, fps)
        bk.animate_idle_bob(hero, t, amp=0.015)
        bk.animate_arm_gesture(hero, "left", pitch_deg=-85, roll_deg=18)
        bk.animate_arm_gesture(hero, "right", pitch_deg=-85, roll_deg=18)
        cam.location.y = -0.35 + 0.25 * (t / max(1.0, n_frames / fps))

    bpy.app.handlers.frame_change_post.append(_upd)


def build_shot_03(scene, n_frames, fps):
    """Shot 3: Split-world high-contrast establishing shot (bright vs drab + RULE #1 yellow pill)."""
    _clear_handlers()
    sc.setup_goopie_lighting(scene, "bright_town_day")
    mat_bright = sc.make_textured_grass_material("MAT_SplitBright")
    mat_drab = sc.make_cobblestone_material("MAT_SplitDrab", scale=6.0, tint=(0.30, 0.29, 0.27, 1.0))

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-2.5, 3.0, 0.0))
    lb = bpy.context.active_object
    lb.scale = (5.0, 12.0, 0.2)
    lb.data.materials.append(mat_drab)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(2.5, 3.0, 0.0))
    rb = bpy.context.active_object
    rb.scale = (5.0, 12.0, 0.2)
    rb.data.materials.append(mat_bright)

    bk.build_pitched_house(loc=(-1.4, 3.2, 0.1), wall_color=(0.35, 0.34, 0.32, 1.0), roof_color=(0.24, 0.24, 0.24, 1.0), scale=2.2)
    bk.build_pitched_house(loc=(-2.6, 5.5, 0.1), wall_color=(0.28, 0.27, 0.26, 1.0), roof_color=(0.20, 0.20, 0.20, 1.0), scale=2.5)
    bk.build_pitched_house(loc=(1.4, 3.2, 0.1), wall_color=(0.95, 0.42, 0.34, 1.0), roof_color=(0.20, 0.52, 0.92, 1.0), scale=2.2)
    bk.build_pitched_house(loc=(2.5, 5.5, 0.1), wall_color=(0.30, 0.68, 0.94, 1.0), roof_color=(0.92, 0.54, 0.18, 1.0), scale=2.5)
    bk.build_stylized_tree(loc=(2.3, 2.0, 0.1), scale=0.95)
    bk.build_stylized_tree(loc=(0.8, 4.4, 0.1), scale=0.75)

    stink_p = _tex("stink.png", sp.render_particle_sprite, kind="stink")
    bk.build_floating_card_plane("Stink_Split1", stink_p, loc=(-1.3, 2.4, 2.0), width=1.1, height=1.1, emission_strength=0.45)
    bk.build_floating_card_plane("Stink_Split2", stink_p, loc=(-2.1, 4.2, 2.2), width=1.2, height=1.2, emission_strength=0.45)

    pill_p = _tex("pill_rule1.png", sp.render_floating_pill, text="RULE #1", icon="none", style="yellow")
    pill = bk.build_floating_card_plane("Pill_Rule1", pill_p, loc=(0.0, 1.8, 2.85), width=1.30, height=0.38, emission_strength=0.45)

    cam, target = sc.setup_camera_dof(scene, "CAM_S3", loc=(0.0, -3.2, 2.4), target_loc=(0.0, 2.8, 1.25), lens=34.0, fstop=4.5)

    def _upd(scn):
        t = (scn.frame_current - 1) / max(1, fps)
        pill.location.z = 2.85 + 0.05 * math.sin(t * 3.8)
        cam.location.x = 0.22 * math.sin(t * 1.4)

    bpy.app.handlers.frame_change_post.append(_upd)


def build_shot_04(scene, n_frames, fps):
    """Shot 4: Cozy warm interior bedroom (striped wallpaper, desk, lamp, wall clock, poster)."""
    _clear_handlers()
    sc.setup_goopie_lighting(scene, "warm_interior")
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    poster_p = Path(sp.render_landscape_monitor("lush", "TOWN MAP", TEX_DIR / "poster_town.png"))
    bk.build_cozy_bedroom(loc=(0, 0, 0), poster_path=poster_p)
    hero = _hero("Eli_S4", loc=(0.35, 0.35, 0.0), rot_z=0.35, expr="determined", hair="spiky", emblem="star")
    cam, target = sc.setup_camera_dof(scene, "CAM_S4", loc=(-0.55, -2.55, 1.55), target_loc=(0.25, 1.1, 1.25), lens=32.0, fstop=3.5)

    def _upd(scn):
        t = (scn.frame_current - 1) / max(1, fps)
        bk.animate_idle_bob(hero, t)
        bk.animate_head_look(hero, yaw_deg=14 * math.sin(t * 2.2), pitch_deg=-5)
        cam.location.y = -2.55 + 0.35 * (t / max(1.0, n_frames / fps))

    bpy.app.handlers.frame_change_post.append(_upd)


def build_shot_05(scene, n_frames, fps):
    """Shot 5: Visual comedy gag (DAY 90 crossed-out calendar + HOUSE SIZE gauge + MAX! bubble + confetti)."""
    _clear_handlers()
    sc.setup_goopie_lighting(scene, "warm_interior")
    mat_wall = sc.make_striped_wallpaper_material("MAT_GagWall", c1=(0.94, 0.90, 0.78, 1.0), c2=(0.90, 0.85, 0.72, 1.0), scale=10.0)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 2.2, 1.5))
    bw = bpy.context.active_object
    bw.scale = (6.0, 0.2, 5.0)
    bw.data.materials.append(mat_wall)

    cal_p = _tex("cal_90.png", sp.render_calendar_card, header="DAY", number="90", crossed=True)
    bk.build_floating_card_plane("Calendar90", cal_p, loc=(-0.62, 1.9, 1.65), width=1.15, height=1.35, emission_strength=0.18)

    gauge_p = _tex("gauge_12ft.png", sp.render_gauge_board, title="HOUSE SIZE", value=0.22, unit="12 FT")
    bk.build_floating_card_plane("Gauge12", gauge_p, loc=(0.68, 1.9, 1.55), width=1.25, height=0.82, emission_strength=0.25)

    bub_p = _tex("bubble_max.png", sp.render_speech_bubble, text="MAX!", tail="bottom")
    bub = bk.build_floating_card_plane("BubbleMax", bub_p, loc=(0.0, 1.45, 2.55), width=1.15, height=0.58, emission_strength=0.35)

    conf_p = _tex("confetti.png", sp.render_particle_sprite, kind="confetti")
    c1 = bk.build_floating_card_plane("Conf1", conf_p, loc=(-0.75, 1.35, 2.45), width=0.85, height=0.85, emission_strength=0.45)
    c2 = bk.build_floating_card_plane("Conf2", conf_p, loc=(0.75, 1.35, 2.35), width=0.85, height=0.85, emission_strength=0.45)

    cam, target = sc.setup_camera_dof(scene, "CAM_S5", loc=(0.0, -1.65, 1.65), target_loc=(0.0, 1.85, 1.72), lens=38.0, fstop=4.0)

    def _upd(scn):
        t = (scn.frame_current - 1) / max(1, fps)
        bub.scale.x = 1.15 * (1.0 + 0.06 * math.sin(t * 7.0))
        bub.scale.y = 0.58 * (1.0 + 0.06 * math.sin(t * 7.0))
        c1.location.z = 2.45 - 0.35 * (t / max(1.0, n_frames / fps))
        c2.location.z = 2.35 - 0.35 * (t / max(1.0, n_frames / fps))

    bpy.app.handlers.frame_change_post.append(_upd)


def build_shot_06(scene, n_frames, fps):
    """Shot 6: Dramatic golden-sunset reveal (pink-orange-violet sky + rim light + sparkles)."""
    _clear_handlers()
    sc.setup_goopie_lighting(scene, "golden_sunset")
    bk.build_goopie_town_street(loc=(0, 0, 0), drab=False)
    hero = _hero("Eli_S6", loc=(0.0, 1.6, 0.0), expr="laugh", hair="spiky", emblem="star")
    elder = bk.make_goopie_character(
        "Elder_S6", loc=(-0.95, 2.2, 0.0), rot_z=-0.35,
        shirt=(0.24, 0.24, 0.30, 1.0), hair_color=(0.94, 0.94, 0.96, 1.0), hair_style="elder_beard",
        face_path=_tex("face_elder.png", sp.render_goopie_face, expression="happy", blush=False),
    )
    sp_p = _tex("sparkle.png", sp.render_particle_sprite, kind="sparkle")
    s1 = bk.build_floating_card_plane("Spark1", sp_p, loc=(-0.65, 1.5, 2.35), width=0.52, height=0.52, emission_strength=1.2)
    s2 = bk.build_floating_card_plane("Spark2", sp_p, loc=(0.68, 1.5, 2.42), width=0.48, height=0.48, emission_strength=1.2)

    cam, target = sc.setup_camera_dof(scene, "CAM_S6", loc=(0.35, -1.9, 1.48), target_loc=(-0.15, 1.8, 1.45), lens=36.0, fstop=3.2)

    def _upd(scn):
        t = (scn.frame_current - 1) / max(1, fps)
        bk.animate_idle_bob(hero, t)
        bk.animate_arm_gesture(hero, "right", pitch_deg=-125, roll_deg=15)
        bk.animate_arm_gesture(hero, "left", pitch_deg=-125, roll_deg=15)
        bk.animate_idle_bob(elder, t, phase=1.0)
        s1.location.z = 2.35 + 0.08 * math.sin(t * 5.0)
        s2.location.z = 2.42 + 0.08 * math.cos(t * 5.0)
        cam.location.x = 0.35 - 0.55 * (t / max(1.0, n_frames / fps))

    bpy.app.handlers.frame_change_post.append(_upd)


SHOT_BUILDERS = [
    build_shot_01,
    build_shot_02,
    build_shot_03,
    build_shot_04,
    build_shot_05,
    build_shot_06,
]
