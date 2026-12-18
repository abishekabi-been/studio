"""
Stage 2 Full Pilot Episode (`goopie-pilot-01`): 26 rapid shots (~85s)
Story: "In this town, every time you tell a lie, your house shrinks by one foot."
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

TEX_DIR = REPO_ROOT / "tmp" / "goopie_pilot_tex"


def _clear():
    bpy.app.handlers.frame_change_post.clear()


def _tex(name, fn, *args, **kwargs):
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    p = TEX_DIR / name
    fn(p, *args, **kwargs)
    return p


def _eli(tag, loc=(0, 0, 0), rot_z=0.0, expr="happy", scale=1.0):
    face_p = _tex(f"eli_face_{expr}.png", sp.render_goopie_face, expression=expr, blush=True)
    emb_p = _tex("eli_emb_star.png", sp.render_shirt_emblem, emblem="star", bg_color=(34, 128, 238))
    return bk.make_goopie_character(
        name=f"Eli_{tag}", loc=loc, rot_z=rot_z,
        shirt=(0.13, 0.50, 0.93, 1.0), hair_color=(0.48, 0.24, 0.10, 1.0),
        hair_style="spiky", face_path=face_p, emblem_path=emb_p, scale=scale,
    )


def _npc(name, loc=(0, 0, 0), rot_z=0.0, shirt=(0.94, 0.36, 0.62, 1.0), hair_col=(0.20, 0.18, 0.22, 1.0), hair="parted", expr="happy", emblem=None, scale=1.0):
    face_p = _tex(f"npc_{name}_{expr}.png", sp.render_goopie_face, expression=expr, blush=True)
    emb_p = None
    if emblem:
        bg = (int(shirt[0] * 255), int(shirt[1] * 255), int(shirt[2] * 255))
        emb_p = _tex(f"emb_{name}_{emblem}.png", sp.render_shirt_emblem, emblem=emblem, bg_color=bg)
    return bk.make_goopie_character(
        name=name, loc=loc, rot_z=rot_z, shirt=shirt,
        hair_color=hair_col, hair_style=hair, face_path=face_p, emblem_path=emb_p, scale=scale,
    )


def _make_cam_push(cam, start_loc, end_loc, n_frames, fps):
    dur = max(0.5, n_frames / max(1, fps))
    def _upd(scn):
        u = min(1.0, max(0.0, (scn.frame_current - 1) / max(1, n_frames - 1)))
        cam.location = (
            start_loc[0] + (end_loc[0] - start_loc[0]) * u,
            start_loc[1] + (end_loc[1] - start_loc[1]) * u,
            start_loc[2] + (end_loc[2] - start_loc[2]) * u,
        )
    return _upd


# 1. Hook: Bright town street + shrinking house visual + RULE #1 pill
def shot_01(scene, n_frames, fps):
    _clear()
    sc.setup_goopie_lighting(scene, "bright_town_day")
    bk.build_goopie_town_street(loc=(0, 0, 0))
    eli = _eli("S01", loc=(0.0, 1.6, 0.0), expr="shocked_o")
    house = bk.build_pitched_house(loc=(1.65, 3.2, 0.0), wall_color=(0.95, 0.36, 0.32, 1.0), roof_color=(0.20, 0.45, 0.88, 1.0), scale=2.4)
    pill = bk.build_floating_card_plane("Pill_R1", _tex("pill_r1.png", sp.render_floating_pill, text="RULE #1", icon="none", style="yellow"), loc=(0.0, 1.5, 2.45), width=1.22, height=0.36)
    cam, _ = sc.setup_camera_dof(scene, "CAM_01", loc=(0.0, -2.5, 1.65), target_loc=(0.4, 2.2, 1.3), lens=35.0)
    def _upd(scn):
        t = (scn.frame_current - 1) / max(1, fps)
        u = min(1.0, (scn.frame_current - 1) / max(1, n_frames - 1))
        bk.animate_idle_bob(eli, t)
        s = 2.4 - 0.85 * u
        house.scale = (s, s, s)
        pill.location.z = 2.45 + 0.04 * math.sin(t * 4.0)
        cam.location.y = -2.5 + 0.55 * u
    bpy.app.handlers.frame_change_post.append(_upd)


# 2. Whispering crowd on street
def shot_02(scene, n_frames, fps):
    _clear()
    sc.setup_goopie_lighting(scene, "bright_town_day")
    bk.build_goopie_town_street(loc=(0, 0, 0))
    n1 = _npc("W1", loc=(-0.55, 1.8, 0.0), rot_z=-0.45, shirt=(0.92, 0.42, 0.65, 1.0), hair="pigtails_bun", expr="worried")
    n2 = _npc("W2", loc=(0.55, 1.9, 0.0), rot_z=0.45, shirt=(0.25, 0.72, 0.42, 1.0), hair="cap_headphones", expr="worried")
    bub = bk.build_floating_card_plane("Bub_Shh", _tex("bub_shh.png", sp.render_speech_bubble, text="SHH!"), loc=(0.0, 1.7, 2.38), width=1.05, height=0.52)
    cam, _ = sc.setup_camera_dof(scene, "CAM_02", loc=(0.0, -1.6, 1.55), target_loc=(0.0, 1.85, 1.45), lens=42.0)
    def _upd(scn):
        t = (scn.frame_current - 1) / max(1, fps)
        bk.animate_idle_bob(n1, t)
        bk.animate_idle_bob(n2, t, phase=1.2)
        bk.animate_head_look(n1, yaw_deg=-18)
        bk.animate_head_look(n2, yaw_deg=18)
        bub.location.z = 2.38 + 0.03 * math.sin(t * 5.0)
    bpy.app.handlers.frame_change_post.append(_upd)


# 3. Eli's 40-foot house + 40 FT pill
def shot_03(scene, n_frames, fps):
    _clear()
    sc.setup_goopie_lighting(scene, "bright_town_day")
    bk.build_goopie_town_street(loc=(0, 0, 0))
    eli = _eli("S03", loc=(-0.9, 1.5, 0.0), expr="happy")
    bk.build_pitched_house(loc=(1.1, 3.2, 0.0), wall_color=(0.28, 0.68, 0.96, 1.0), roof_color=(0.94, 0.56, 0.16, 1.0), scale=3.2)
    bk.build_floating_card_plane("Pill_40ft", _tex("pill_40ft.png", sp.render_floating_pill, text="40 FT", icon="none", style="yellow"), loc=(1.1, 2.5, 3.15), width=1.1, height=0.34)
    cam, _ = sc.setup_camera_dof(scene, "CAM_03", loc=(-0.4, -2.6, 1.45), target_loc=(0.2, 2.5, 1.6), lens=32.0)
    bpy.app.handlers.frame_change_post.append(_make_cam_push(cam, (-0.4, -2.6, 1.45), (-0.1, -2.0, 1.55), n_frames, fps))


# 4. Neighbor Leo bragging -> porch vanishes!
def shot_04(scene, n_frames, fps):
    _clear()
    sc.setup_goopie_lighting(scene, "bright_town_day")
    bk.build_goopie_town_street(loc=(0, 0, 0))
    leo = _npc("Leo", loc=(-0.6, 1.6, 0.0), shirt=(0.96, 0.58, 0.16, 1.0), hair="parted", expr="smirk", emblem="lightning")
    porch = bk.build_pitched_house(loc=(1.2, 2.8, 0.0), wall_color=(0.92, 0.82, 0.24, 1.0), roof_color=(0.20, 0.58, 0.36, 1.0), scale=2.1)
    bk.build_floating_card_plane("Bub_Huge", _tex("bub_huge.png", sp.render_speech_bubble, text="HUGE!"), loc=(-0.6, 1.5, 2.38), width=1.1, height=0.55)
    cam, _ = sc.setup_camera_dof(scene, "CAM_04", loc=(0.0, -2.1, 1.55), target_loc=(0.3, 2.1, 1.35), lens=36.0)
    def _upd(scn):
        t = (scn.frame_current - 1) / max(1, fps)
        u = min(1.0, (scn.frame_current - 1) / max(1, n_frames - 1))
        bk.animate_arm_gesture(leo, "right", pitch_deg=-85)
        bk.animate_arm_gesture(leo, "left", pitch_deg=-85)
        s = 2.1 - 0.8 * max(0.0, (u - 0.45) * 1.8)
        porch.scale = (s, s, s)
    bpy.app.handlers.frame_change_post.append(_upd)


# 5. Grandma burnt soup dinner + ceiling drops
def shot_05(scene, n_frames, fps):
    _clear()
    sc.setup_goopie_lighting(scene, "warm_interior")
    bk.build_cozy_bedroom(loc=(0, 0, 0))
    gma = _npc("Grandma", loc=(0.0, 1.0, 0.0), shirt=(0.92, 0.48, 0.72, 1.0), hair_col=(0.88, 0.88, 0.92, 1.0), hair="pigtails_bun", expr="happy")
    stink = bk.build_floating_card_plane("SoupStink", _tex("stink.png", sp.render_particle_sprite, kind="stink"), loc=(0.55, 0.45, 1.15), width=0.85, height=0.85)
    cam, _ = sc.setup_camera_dof(scene, "CAM_05", loc=(0.0, -1.8, 1.45), target_loc=(0.0, 0.9, 1.25), lens=36.0)
    def _upd(scn):
        t = (scn.frame_current - 1) / max(1, fps)
        bk.animate_idle_bob(gma, t)
        stink.location.z = 1.15 + 0.06 * math.sin(t * 4.5)
    bpy.app.handlers.frame_change_post.append(_upd)


# 6. Mayor's golden palace mansion
def shot_06(scene, n_frames, fps):
    _clear()
    sc.setup_goopie_lighting(scene, "bright_town_day")
    bk.build_goopie_town_street(loc=(0, 0, 0))
    bk.build_pitched_house(loc=(0.0, 4.2, 0.0), wall_color=(0.98, 0.82, 0.22, 1.0), roof_color=(0.78, 0.18, 0.22, 1.0), scale=4.2)
    sp1 = bk.build_floating_card_plane("PalaceSpark1", _tex("spark.png", sp.render_particle_sprite, kind="sparkle"), loc=(-1.4, 3.2, 3.3), width=0.7, height=0.7, emission_strength=1.2)
    sp2 = bk.build_floating_card_plane("PalaceSpark2", _tex("spark.png", sp.render_particle_sprite, kind="sparkle"), loc=(1.4, 3.2, 3.5), width=0.7, height=0.7, emission_strength=1.2)
    cam, _ = sc.setup_camera_dof(scene, "CAM_06", loc=(0.0, -3.4, 1.25), target_loc=(0.0, 4.0, 2.2), lens=30.0)
    def _upd(scn):
        t = (scn.frame_current - 1) / max(1, fps)
        sp1.location.z = 3.3 + 0.08 * math.sin(t * 5.0)
        sp2.location.z = 3.5 + 0.08 * math.cos(t * 5.0)
        cam.location.y = -3.4 + 0.65 * (t / max(1.0, n_frames / fps))
    bpy.app.handlers.frame_change_post.append(_upd)


# 7. Mayor giving speech + HOW? bubble
def shot_07(scene, n_frames, fps):
    _clear()
    sc.setup_goopie_lighting(scene, "bright_town_day")
    bk.build_goopie_town_street(loc=(0, 0, 0))
    mayor = _npc("Mayor", loc=(0.0, 1.8, 0.0), shirt=(0.14, 0.16, 0.22, 1.0), hair_col=(0.94, 0.94, 0.96, 1.0), hair="elder_beard", expr="smirk", emblem="tie")
    bk.build_floating_card_plane("Bub_How", _tex("bub_how.png", sp.render_speech_bubble, text="HOW?"), loc=(0.65, 1.6, 2.45), width=1.05, height=0.52)
    cam, _ = sc.setup_camera_dof(scene, "CAM_07", loc=(-0.2, -1.3, 1.55), target_loc=(0.1, 1.8, 1.50), lens=44.0)
    def _upd(scn):
        t = (scn.frame_current - 1) / max(1, fps)
        bk.animate_idle_bob(mayor, t)
        bk.animate_arm_gesture(mayor, "right", pitch_deg=-75 + 15 * math.sin(t * 5.0))
    bpy.app.handlers.frame_change_post.append(_upd)


# 8. 4,000,000 viewers pill + Eli watching
def shot_08(scene, n_frames, fps):
    _clear()
    sc.setup_goopie_lighting(scene, "bright_town_day")
    bk.build_goopie_town_street(loc=(0, 0, 0))
    eli = _eli("S08", loc=(0.0, 1.5, 0.0), expr="determined")
    bk.build_floating_card_plane("Pill_4M", _tex("pill_4m.png", sp.render_floating_pill, text="4,000,000", icon="eye", style="dark"), loc=(0.0, 1.45, 2.42), width=1.30, height=0.38)
    cam, _ = sc.setup_camera_dof(scene, "CAM_08", loc=(0.15, -1.2, 1.62), target_loc=(0.0, 1.5, 1.55), lens=44.0)
    bpy.app.handlers.frame_change_post.append(_make_cam_push(cam, (0.15, -1.2, 1.62), (0.05, -0.75, 1.62), n_frames, fps))


# 9. Close-up Eli reaction (smirk/suspicious)
def shot_09(scene, n_frames, fps):
    _clear()
    sc.setup_goopie_lighting(scene, "bright_town_day")
    bk.build_goopie_town_street(loc=(0, 0, 0))
    eli = _eli("S09", loc=(0.0, 1.2, 0.0), expr="smirk")
    cam, _ = sc.setup_camera_dof(scene, "CAM_09", loc=(-0.2, -0.35, 1.66), target_loc=(0.0, 1.15, 1.56), lens=52.0)
    bpy.app.handlers.frame_change_post.append(_make_cam_push(cam, (-0.2, -0.35, 1.66), (-0.1, -0.15, 1.64), n_frames, fps))


# 10. Night stealth walk toward Town Hall
def shot_10(scene, n_frames, fps):
    _clear()
    sc.setup_goopie_lighting(scene, "suspense_night")
    bk.build_goopie_town_street(loc=(0, 0, 0))
    eli = _eli("S10", loc=(0.0, 1.2, 0.0), rot_z=3.14, expr="worried")
    cam, _ = sc.setup_camera_dof(scene, "CAM_10", loc=(0.45, -1.5, 1.55), target_loc=(0.0, 2.5, 1.25), lens=35.0)
    def _upd(scn):
        t = (scn.frame_current - 1) / max(1, fps)
        bk.animate_walk_cycle(eli, t)
        eli["root"].location.y = 1.2 + 0.85 * (t / max(1.0, n_frames / fps))
    bpy.app.handlers.frame_change_post.append(_upd)


# 11. Glowing yellow window at Town Hall
def shot_11(scene, n_frames, fps):
    _clear()
    sc.setup_goopie_lighting(scene, "suspense_night")
    bk.build_goopie_town_street(loc=(0, 0, 0))
    mat_glow = sc.make_pbr_material("MAT_HallGlow", base_color=(1.0, 0.92, 0.45, 1.0), emission_color=(1.0, 0.85, 0.35, 1.0), emission_strength=4.5)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 3.2, 1.5))
    wall = bpy.context.active_object
    wall.scale = (3.8, 1.2, 3.4)
    wall.data.materials.append(sc.make_pbr_material("MAT_HallStone", base_color=(0.18, 0.20, 0.28, 1.0), roughness=0.7))
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 2.55, 1.55))
    win = bpy.context.active_object
    win.scale = (1.1, 0.12, 1.2)
    win.data.materials.append(mat_glow)
    cam, _ = sc.setup_camera_dof(scene, "CAM_11", loc=(0.0, -1.6, 1.45), target_loc=(0.0, 2.55, 1.55), lens=40.0)
    bpy.app.handlers.frame_change_post.append(_make_cam_push(cam, (0.0, -1.6, 1.45), (0.0, -0.6, 1.55), n_frames, fps))


# 12. Eli peeks & sees tiny dollhouse!
def shot_12(scene, n_frames, fps):
    _clear()
    sc.setup_goopie_lighting(scene, "warm_interior")
    bk.build_cozy_bedroom(loc=(0, 0, 0))
    bk.build_pitched_house(loc=(0.0, 1.35, 0.82), wall_color=(0.98, 0.78, 0.22, 1.0), roof_color=(0.86, 0.22, 0.22, 1.0), scale=0.65)
    eli = _eli("S12", loc=(-0.95, 0.8, 0.0), rot_z=-0.55, expr="shocked_o")
    cam, _ = sc.setup_camera_dof(scene, "CAM_12", loc=(0.25, -1.15, 1.45), target_loc=(-0.2, 1.25, 1.15), lens=38.0)
    bpy.app.handlers.frame_change_post.append(_make_cam_push(cam, (0.25, -1.15, 1.45), (0.15, -0.65, 1.35), n_frames, fps))


# 13. Close-up miniature dollhouse + TINY HOME pill
def shot_13(scene, n_frames, fps):
    _clear()
    sc.setup_goopie_lighting(scene, "warm_interior")
    bk.build_cozy_bedroom(loc=(0, 0, 0))
    dh = bk.build_pitched_house(loc=(0.0, 1.35, 0.82), wall_color=(0.98, 0.78, 0.22, 1.0), roof_color=(0.86, 0.22, 0.22, 1.0), scale=0.72)
    bk.build_floating_card_plane("Pill_Tiny", _tex("pill_tiny.png", sp.render_floating_pill, text="LEGAL HOME", icon="none", style="yellow"), loc=(0.0, 1.3, 1.82), width=1.25, height=0.36)
    cam, _ = sc.setup_camera_dof(scene, "CAM_13", loc=(0.0, -0.45, 1.35), target_loc=(0.0, 1.35, 1.18), lens=46.0)
    def _upd(scn):
        t = (scn.frame_current - 1) / max(1, fps)
        dh.rotation_euler.z = 0.25 * math.sin(t * 2.5)
    bpy.app.handlers.frame_change_post.append(_upd)


# 14. Dollhouse shrinks fraction by fraction + gauge
def shot_14(scene, n_frames, fps):
    _clear()
    sc.setup_goopie_lighting(scene, "warm_interior")
    bk.build_cozy_bedroom(loc=(0, 0, 0))
    dh = bk.build_pitched_house(loc=(-0.45, 1.4, 0.82), wall_color=(0.98, 0.78, 0.22, 1.0), roof_color=(0.86, 0.22, 0.22, 1.0), scale=0.65)
    bk.build_floating_card_plane("Gauge_12", _tex("gauge_tiny.png", sp.render_gauge_board, title="SHRINK RATE", value=0.12, unit="0.1 IN"), loc=(0.55, 1.5, 1.45), width=1.15, height=0.76)
    cam, _ = sc.setup_camera_dof(scene, "CAM_14", loc=(0.0, -1.0, 1.38), target_loc=(0.05, 1.45, 1.25), lens=40.0)
    def _upd(scn):
        u = min(1.0, (scn.frame_current - 1) / max(1, n_frames - 1))
        s = 0.65 - 0.30 * u
        dh.scale = (s, s, s)
    bpy.app.handlers.frame_change_post.append(_upd)


# 15. Mayor's untouched golden mansion + LOOPHOLE bubble
def shot_15(scene, n_frames, fps):
    _clear()
    sc.setup_goopie_lighting(scene, "bright_town_day")
    bk.build_goopie_town_street(loc=(0, 0, 0))
    mayor = _npc("Mayor15", loc=(-0.85, 1.8, 0.0), rot_z=-0.25, shirt=(0.14, 0.16, 0.22, 1.0), hair_col=(0.94, 0.94, 0.96, 1.0), hair="elder_beard", expr="laugh", emblem="tie")
    bk.build_pitched_house(loc=(1.1, 3.6, 0.0), wall_color=(0.98, 0.82, 0.22, 1.0), roof_color=(0.78, 0.18, 0.22, 1.0), scale=3.6)
    bk.build_floating_card_plane("Bub_Loop", _tex("bub_loop.png", sp.render_speech_bubble, text="GENIUS!"), loc=(-0.85, 1.7, 2.45), width=1.15, height=0.56)
    cam, _ = sc.setup_camera_dof(scene, "CAM_15", loc=(0.0, -2.5, 1.55), target_loc=(0.1, 2.5, 1.6), lens=34.0)
    bpy.app.handlers.frame_change_post.append(_make_cam_push(cam, (0.0, -2.5, 1.55), (0.0, -1.9, 1.62), n_frames, fps))


# 16. Eli slams notebook on desk in bedroom
def shot_16(scene, n_frames, fps):
    _clear()
    sc.setup_goopie_lighting(scene, "warm_interior")
    poster_p = Path(sp.render_landscape_monitor("lush", "TOWN LAW", TEX_DIR / "poster_law.png"))
    bk.build_cozy_bedroom(loc=(0, 0, 0), poster_path=poster_p)
    eli = _eli("S16", loc=(0.55, 0.65, 0.0), rot_z=0.45, expr="determined")
    cam, _ = sc.setup_camera_dof(scene, "CAM_16", loc=(-0.55, -2.2, 1.55), target_loc=(0.45, 1.15, 1.25), lens=34.0)
    def _upd(scn):
        t = (scn.frame_current - 1) / max(1, fps)
        bk.animate_idle_bob(eli, t)
        bk.animate_arm_gesture(eli, "right", pitch_deg=-75 + 25 * math.sin(t * 7.0))
    bpy.app.handlers.frame_change_post.append(_upd)


# 17. Eli smirk close-up + IDEA! sparkles
def shot_17(scene, n_frames, fps):
    _clear()
    sc.setup_goopie_lighting(scene, "warm_interior")
    bk.build_cozy_bedroom(loc=(0, 0, 0))
    eli = _eli("S17", loc=(0.0, 0.8, 0.0), expr="smirk")
    sp1 = bk.build_floating_card_plane("IdeaSpark", _tex("spark.png", sp.render_particle_sprite, kind="sparkle"), loc=(0.48, 0.78, 2.05), width=0.52, height=0.52, emission_strength=1.2)
    cam, _ = sc.setup_camera_dof(scene, "CAM_17", loc=(0.0, -0.55, 1.62), target_loc=(0.0, 0.8, 1.55), lens=48.0)
    def _upd(scn):
        t = (scn.frame_current - 1) / max(1, fps)
        sp1.location.z = 2.05 + 0.06 * math.sin(t * 6.0)
    bpy.app.handlers.frame_change_post.append(_upd)


# 18. Dusty drab side of town contrast shot
def shot_18(scene, n_frames, fps):
    _clear()
    sc.setup_goopie_lighting(scene, "contrast_drab")
    bk.build_goopie_town_street(loc=(0, 0, 0), drab=True)
    eli = _eli("S18", loc=(0.0, 1.4, 0.0), rot_z=3.14, expr="determined")
    bk.build_floating_card_plane("DrabStink", _tex("stink.png", sp.render_particle_sprite, kind="stink"), loc=(-1.1, 2.6, 1.6), width=1.1, height=1.1)
    cam, _ = sc.setup_camera_dof(scene, "CAM_18", loc=(0.35, -1.6, 1.55), target_loc=(0.0, 2.4, 1.25), lens=36.0)
    def _upd(scn):
        t = (scn.frame_current - 1) / max(1, fps)
        bk.animate_walk_cycle(eli, t)
        eli["root"].location.y = 1.4 + 0.8 * (t / max(1.0, n_frames / fps))
    bpy.app.handlers.frame_change_post.append(_upd)


# 19. Eli smiling inside a tiny wooden doghouse
def shot_19(scene, n_frames, fps):
    _clear()
    sc.setup_goopie_lighting(scene, "bright_town_day")
    bk.build_goopie_town_street(loc=(0, 0, 0))
    bk.build_pitched_house(loc=(0.0, 1.65, 0.0), wall_color=(0.62, 0.36, 0.16, 1.0), roof_color=(0.86, 0.22, 0.20, 1.0), scale=1.45)
    eli = _eli("S19", loc=(0.0, 1.25, 0.0), expr="happy", scale=0.82)
    cam, _ = sc.setup_camera_dof(scene, "CAM_19", loc=(0.0, -1.35, 1.25), target_loc=(0.0, 1.45, 0.95), lens=40.0)
    bpy.app.handlers.frame_change_post.append(_make_cam_push(cam, (0.0, -1.35, 1.25), (0.0, -0.95, 1.15), n_frames, fps))


# 20. Eli signs deed and faces crowd
def shot_20(scene, n_frames, fps):
    _clear()
    sc.setup_goopie_lighting(scene, "bright_town_day")
    bk.build_goopie_town_street(loc=(0, 0, 0))
    eli = _eli("S20", loc=(0.0, 1.6, 0.0), expr="determined")
    c1 = _npc("C20_1", loc=(-1.05, 2.8, 0.0), rot_z=-0.25, shirt=(0.94, 0.36, 0.62, 1.0), hair="pigtails_bun", expr="shocked_o")
    c2 = _npc("C20_2", loc=(1.05, 2.9, 0.0), rot_z=0.25, shirt=(0.24, 0.72, 0.38, 1.0), hair="cap_headphones", expr="shocked_o")
    cam, _ = sc.setup_camera_dof(scene, "CAM_20", loc=(0.0, -2.1, 1.55), target_loc=(0.0, 2.0, 1.35), lens=36.0)
    bpy.app.handlers.frame_change_post.append(_make_cam_push(cam, (0.0, -2.1, 1.55), (0.0, -1.6, 1.52), n_frames, fps))


# 21. Eli yells absurd lie -> PURPLE DINO! bubble
def shot_21(scene, n_frames, fps):
    _clear()
    sc.setup_goopie_lighting(scene, "bright_town_day")
    bk.build_goopie_town_street(loc=(0, 0, 0))
    eli = _eli("S21", loc=(0.0, 1.4, 0.0), expr="laugh")
    bk.build_floating_card_plane("Bub_Dino", _tex("bub_dino.png", sp.render_speech_bubble, text="DINO!"), loc=(0.0, 1.35, 2.42), width=1.15, height=0.56)
    cam, _ = sc.setup_camera_dof(scene, "CAM_21", loc=(0.0, -1.25, 1.55), target_loc=(0.0, 1.4, 1.48), lens=44.0)
    def _upd(scn):
        t = (scn.frame_current - 1) / max(1, fps)
        bk.animate_arm_gesture(eli, "right", pitch_deg=-105, roll_deg=14)
        bk.animate_arm_gesture(eli, "left", pitch_deg=-105, roll_deg=14)
    bpy.app.handlers.frame_change_post.append(_upd)


# 22. Doghouse shrinks to zero! Confetti burst!
def shot_22(scene, n_frames, fps):
    _clear()
    sc.setup_goopie_lighting(scene, "bright_town_day")
    bk.build_goopie_town_street(loc=(0, 0, 0))
    dh = bk.build_pitched_house(loc=(0.0, 1.8, 0.0), wall_color=(0.62, 0.36, 0.16, 1.0), roof_color=(0.86, 0.22, 0.20, 1.0), scale=1.5)
    c1 = bk.build_floating_card_plane("Conf_22a", _tex("confetti.png", sp.render_particle_sprite, kind="confetti"), loc=(-0.55, 1.5, 2.1), width=0.9, height=0.9)
    c2 = bk.build_floating_card_plane("Conf_22b", _tex("confetti.png", sp.render_particle_sprite, kind="confetti"), loc=(0.55, 1.5, 2.1), width=0.9, height=0.9)
    cam, _ = sc.setup_camera_dof(scene, "CAM_22", loc=(0.0, -1.5, 1.45), target_loc=(0.0, 1.8, 1.0), lens=38.0)
    def _upd(scn):
        u = min(1.0, (scn.frame_current - 1) / max(1, n_frames - 1))
        s = max(0.05, 1.5 * (1.0 - u))
        dh.scale = (s, s, s)
        c1.location.z = 2.1 - 0.55 * u
        c2.location.z = 2.1 - 0.55 * u
    bpy.app.handlers.frame_change_post.append(_upd)


# 23. Crowd gasps + BUSTED! pill
def shot_23(scene, n_frames, fps):
    _clear()
    sc.setup_goopie_lighting(scene, "bright_town_day")
    bk.build_goopie_town_street(loc=(0, 0, 0))
    c1 = _npc("C23_1", loc=(-0.7, 1.7, 0.0), shirt=(0.94, 0.36, 0.62, 1.0), hair="pigtails_bun", expr="shocked_o")
    c2 = _npc("C23_2", loc=(0.7, 1.7, 0.0), shirt=(0.24, 0.72, 0.38, 1.0), hair="cap_headphones", expr="shocked_o")
    bk.build_floating_card_plane("Pill_Bust", _tex("pill_bust.png", sp.render_floating_pill, text="BUSTED!", icon="none", style="yellow"), loc=(0.0, 1.6, 2.42), width=1.25, height=0.38)
    cam, _ = sc.setup_camera_dof(scene, "CAM_23", loc=(0.0, -1.65, 1.55), target_loc=(0.0, 1.7, 1.45), lens=38.0)
    bpy.app.handlers.frame_change_post.append(_make_cam_push(cam, (0.0, -1.65, 1.55), (0.0, -1.25, 1.55), n_frames, fps))


# 24. Sunset pizza hall celebration!
def shot_24(scene, n_frames, fps):
    _clear()
    sc.setup_goopie_lighting(scene, "golden_sunset")
    bk.build_goopie_town_street(loc=(0, 0, 0))
    eli = _eli("S24", loc=(0.0, 1.6, 0.0), expr="laugh")
    bk.build_floating_card_plane("Conf_24", _tex("confetti.png", sp.render_particle_sprite, kind="confetti"), loc=(0.0, 1.4, 2.4), width=1.1, height=1.1)
    cam, _ = sc.setup_camera_dof(scene, "CAM_24", loc=(0.35, -1.9, 1.48), target_loc=(0.0, 1.6, 1.4), lens=36.0)
    def _upd(scn):
        t = (scn.frame_current - 1) / max(1, fps)
        bk.animate_idle_bob(eli, t)
        bk.animate_arm_gesture(eli, "right", pitch_deg=-120)
        bk.animate_arm_gesture(eli, "left", pitch_deg=-120)
        cam.location.x = 0.35 - 0.65 * (t / max(1.0, n_frames / fps))
    bpy.app.handlers.frame_change_post.append(_upd)


# 25. DAY 90 calendar card + Grandma soup gag
def shot_25(scene, n_frames, fps):
    _clear()
    sc.setup_goopie_lighting(scene, "warm_interior")
    bk.build_cozy_bedroom(loc=(0, 0, 0))
    gma = _npc("Gma25", loc=(-0.55, 1.2, 0.0), shirt=(0.92, 0.48, 0.72, 1.0), hair_col=(0.88, 0.88, 0.92, 1.0), hair="pigtails_bun", expr="worried")
    bk.build_floating_card_plane("Cal90_25", _tex("cal_90.png", sp.render_calendar_card, header="DAY", number="90", crossed=True), loc=(0.55, 1.5, 1.65), width=1.05, height=1.22)
    cam, _ = sc.setup_camera_dof(scene, "CAM_25", loc=(0.0, -1.5, 1.50), target_loc=(0.0, 1.35, 1.45), lens=38.0)
    bpy.app.handlers.frame_change_post.append(_make_cam_push(cam, (0.0, -1.5, 1.50), (0.0, -1.1, 1.48), n_frames, fps))


# 26. Final loop shot: Eli + doghouse on bright street
def shot_26(scene, n_frames, fps):
    _clear()
    sc.setup_goopie_lighting(scene, "bright_town_day")
    bk.build_goopie_town_street(loc=(0, 0, 0))
    eli = _eli("S26", loc=(-0.55, 1.6, 0.0), expr="happy")
    bk.build_pitched_house(loc=(0.75, 1.85, 0.0), wall_color=(0.62, 0.36, 0.16, 1.0), roof_color=(0.86, 0.22, 0.20, 1.0), scale=1.15)
    sp1 = bk.build_floating_card_plane("FinSpark", _tex("spark.png", sp.render_particle_sprite, kind="sparkle"), loc=(0.75, 1.75, 2.05), width=0.55, height=0.55, emission_strength=1.2)
    cam, _ = sc.setup_camera_dof(scene, "CAM_26", loc=(0.0, -2.1, 1.48), target_loc=(0.1, 1.75, 1.25), lens=36.0)
    def _upd(scn):
        t = (scn.frame_current - 1) / max(1, fps)
        bk.animate_idle_bob(eli, t)
        bk.animate_arm_gesture(eli, "right", pitch_deg=-55 + 12 * math.sin(t * 4.0))
        sp1.location.z = 2.05 + 0.06 * math.sin(t * 5.0)
    bpy.app.handlers.frame_change_post.append(_upd)


SHOT_BUILDERS = [
    shot_01, shot_02, shot_03, shot_04, shot_05, shot_06, shot_07, shot_08, shot_09,
    shot_10, shot_11, shot_12, shot_13, shot_14, shot_15, shot_16, shot_17, shot_18,
    shot_19, shot_20, shot_21, shot_22, shot_23, shot_24, shot_25, shot_26,
]
