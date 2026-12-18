import math
import os
import sys
import random
import numpy as np
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asset_kit as ak


# ==============================================================================
# 1. barricade_wooden.glb (1,200 tris)
# ==============================================================================
def build_barricade_wooden():
    ak.reset_scene()
    mat_wood = ak.mat_wood("MAT_Barricade_Wood", (0.28, 0.17, 0.085), (0.14, 0.08, 0.04), dirt=0.45, damp_z=0.25)
    mat_paint = ak.mat_weathered_paint("MAT_Barricade_Stripe", (0.72, 0.68, 0.58), (0.58, 0.52, 0.44),
                                       rust_amt=0.15, mud_amt=0.25, dust_amt=0.35)
    mat_cloth = ak.mat_fabric("MAT_Barricade_StopCloth", (0.58, 0.09, 0.07), dirt_amt=0.48, weave_scale=48.0, roughness=0.90)
    mats = [mat_wood, mat_paint, mat_cloth]
    bm = bmesh.new()

    # Sawhorse legs (two A-frames at x = -0.68, +0.68)
    for sx in (-0.68, 0.68):
        ak.bmesh_box(bm, 0.06, 0.07, 1.08, center=(sx, -0.18, 0.50), rot=(math.radians(18), 0, 0), mat_idx=0)
        ak.bmesh_box(bm, 0.06, 0.07, 1.08, center=(sx, 0.18, 0.50), rot=(math.radians(-18), 0, 0), mat_idx=0)
        ak.bmesh_box(bm, 0.05, 0.50, 0.05, center=(sx, 0, 0.28), mat_idx=0)
    # Cross barricade planks facing -Y
    ak.bmesh_box(bm, 1.82, 0.035, 0.16, center=(0, -0.11, 0.86), mat_idx=1, bevel=0.004)
    ak.bmesh_box(bm, 1.82, 0.035, 0.14, center=(0, -0.16, 0.56), rot=(0, math.radians(-2), 0), mat_idx=0, bevel=0.004)
    # Torn plain red cloth STOP-style octagon/circle banner hanging on front (no words!)
    def cloth_y(u, v, vx, vy):
        return -0.025 * math.sin(u * math.pi * 2.0) * v
    nx, ny = 5, 5
    grid = []
    verts = []
    for iy in range(ny + 1):
        row = []
        vz = -0.22 + 0.44 * (iy / ny)
        for ix in range(nx + 1):
            vx = -0.22 + 0.44 * (ix / nx)
            vy = -0.14 + cloth_y(ix / nx, iy / ny, vx, vz)
            vt = bm.verts.new((vx, vy, 0.72 + vz))
            row.append(vt)
            verts.append(vt)
        grid.append(row)
    faces = []
    for iy in range(ny):
        for ix in range(nx):
            # Octagonal corners + torn bottom-right corner
            if (ix in (0, nx - 1) and iy in (0, ny - 1)) or (ix >= 3 and iy == 0):
                continue
            faces.append(bm.faces.new((grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix])))
    ak._tag_mat(faces, 2)

    obj = ak.create_obj("barricade_wooden", bm, mats=mats, sharp_deg=42.0)
    ak.finalize_and_place(obj)
    ak.unwrap_and_bake([obj], "barricade_wooden", tex_size=512)
    ak.export_and_qa([obj], "barricade_wooden.glb", budget_tris=1200, qa_views=True)


# ==============================================================================
# 2. sandbag_wall.glb (3,000 tris)
# ==============================================================================
def build_sandbag_wall():
    ak.reset_scene()
    mat_bag = ak.mat_fabric("MAT_Sandbag_Burlap", (0.48, 0.40, 0.26), dirt_amt=0.52, weave_scale=38.0, roughness=0.92)
    mat_sand = ak.mat_concrete("MAT_Sand_Spill", (0.52, 0.44, 0.30), stain_amt=0.35, damp_h=0.2)
    mats = [mat_bag, mat_sand]
    bm = bmesh.new()

    # 2 m curved wall of stacked sandbags (4 courses, ~22 bags, some torn/spilling)
    rng = random.Random(402)
    R = 2.6
    for layer in range(4):
        n_bags = 6 - (layer % 2)
        zc = 0.08 + layer * 0.155
        for bi in range(n_bags):
            # Skip one bag on top-right for battle-damaged gap
            if layer == 3 and bi == 4:
                continue
            u = (bi + 0.5) / n_bags - 0.5
            ang = u * 0.78 + (0.04 if layer % 2 else -0.04)
            cx = R * math.sin(ang)
            cy = R * (math.cos(ang) - 1.0)
            torn = (layer == 2 and bi == 3) or (layer == 3 and bi == 1)
            v = ak.bmesh_sphere(bm, 0.24, 0.15, 0.085, segs=9, rings=5,
                                center=(cx, cy, zc), rot=(0, rng.uniform(-0.08, 0.08), -ang),
                                mat_idx=0, noise_amp=(0.22 if torn else 0.10), seed=layer * 17 + bi)
            if torn:
                # Spilled sand mound below torn bag
                ak.bmesh_sphere(bm, 0.16, 0.18, 0.07, segs=8, rings=5,
                                center=(cx, cy - 0.14, 0.04), mat_idx=1, noise_amp=0.15, seed=bi + 99)

    obj = ak.create_obj("sandbag_wall", bm, mats=mats, sharp_deg=45.0)
    ak.finalize_and_place(obj)
    ak.unwrap_and_bake([obj], "sandbag_wall", tex_size=512)
    ak.export_and_qa([obj], "sandbag_wall.glb", budget_tris=3000, qa_views=True)


# ==============================================================================
# 3. tyre_pile.glb (2,500 tris)
# ==============================================================================
def _single_tyre(bm, radius, width, center, rot, mat_idx):
    # Open hollow rubber tyre torus profile (no solid hub!)
    ir = radius - 0.11
    hw = width * 0.5
    prof = [
        (ir, -hw * 0.78), (radius - 0.03, -hw), (radius, -hw * 0.65),
        (radius, hw * 0.65), (radius - 0.03, hw), (ir, hw * 0.78),
        (ir + 0.025, hw * 0.5), (ir + 0.025, -hw * 0.5),
    ]
    ak.bmesh_lathe(bm, prof, segs=18, center=center, rot=rot, mat_idx=mat_idx, close_caps=False)


def build_tyre_pile():
    ak.reset_scene()
    mat_tire = ak.mat_rubber("MAT_TyrePile_Rubber", (0.055, 0.055, 0.06), mud_amt=0.58, z_mud=0.35, roughness=0.88)
    mats = [mat_tire]
    bm = bmesh.new()

    # 5 old tyres stacked & fallen
    _single_tyre(bm, 0.34, 0.21, (-0.12, 0.05, 0.105), (0.0, 0.0, 0.0), 0)
    _single_tyre(bm, 0.33, 0.20, (0.34, -0.10, 0.100), (0.0, 0.0, 0.3), 0)
    _single_tyre(bm, 0.34, 0.21, (-0.06, 0.02, 0.305), (0.08, -0.06, 0.0), 0)
    _single_tyre(bm, 0.32, 0.19, (0.06, -0.04, 0.495), (-0.12, 0.14, 0.2), 0)
    # 5th tyre leaning upright against stack
    _single_tyre(bm, 0.33, 0.20, (-0.34, -0.32, 0.31), (math.radians(66), math.radians(-18), 0.4), 0)

    obj = ak.create_obj("tyre_pile", bm, mats=mats, sharp_deg=45.0)
    ak.finalize_and_place(obj)
    ak.unwrap_and_bake([obj], "tyre_pile", tex_size=512)
    ak.export_and_qa([obj], "tyre_pile.glb", budget_tris=2500, qa_views=True)


# ==============================================================================
# 4. electric_pole_leaning.glb (9 m tall, 1,500 tris)
# ==============================================================================
def build_electric_pole_leaning():
    ak.reset_scene()
    mat_conc = ak.mat_concrete("MAT_Pole_Concrete", (0.48, 0.46, 0.42), stain_amt=0.45, damp_h=0.9)
    mat_iron = ak.mat_rusted_metal("MAT_Pole_Crossarm", (0.24, 0.24, 0.25), (0.28, 0.10, 0.03), 0.65, 0.60)
    mat_ins = ak.mat_clay("MAT_Pole_Insulator", (0.45, 0.18, 0.12), wet_amt=0.2, roughness=0.40)
    mat_wire = ak.mat_rubber("MAT_Pole_Wire", (0.05, 0.05, 0.055), mud_amt=0.05, roughness=0.72)
    mats = [mat_conc, mat_iron, mat_ins, mat_wire]
    bm = bmesh.new()

    # Tapered 9m concrete pole tilted ~11 deg
    ak.bmesh_loft(bm, [
        [(-0.14, -0.14, 0.0), (0.14, -0.14, 0.0), (0.14, 0.14, 0.0), (-0.14, 0.14, 0.0)],
        [(-0.08, -0.08, 9.0), (0.08, -0.08, 9.0), (0.08, 0.08, 9.0), (-0.08, 0.08, 9.0)],
    ], closed=True, cap_ends=True, mat_idx=0)
    # Two steel crossarms near top (z = 8.15, 8.65)
    for cz, cw in ((8.15, 1.35), (8.65, 1.15)):
        ak.bmesh_box(bm, cw, 0.07, 0.07, center=(0, -0.09, cz), mat_idx=1)
        for ix in (-cw * 0.42, 0.0, cw * 0.42):
            ak.bmesh_cyl(bm, 0.032, 0.025, 0.11, segs=8, center=(ix, -0.09, cz + 0.08), mat_idx=2)
            # Snapped dangling power wires hanging down loosely!
            ak.bmesh_tube(bm, [
                (ix, -0.09, cz + 0.13),
                (ix + 0.12, -0.25, cz - 0.65),
                (ix + 0.04, -0.15, cz - 2.2),
                (ix + 0.18, -0.22, cz - 3.8),
            ], radius=0.008, segs=4, mat_idx=3)

    # Lean the pole ~11 deg
    bmesh.ops.transform(bm, matrix=Matrix.Rotation(math.radians(11.0), 4, 'Y'), verts=list(bm.verts))

    obj = ak.create_obj("electric_pole_leaning", bm, mats=mats, sharp_deg=42.0)
    ak.finalize_and_place(obj)
    ak.unwrap_and_bake([obj], "electric_pole_leaning", tex_size=512)
    ak.export_and_qa([obj], "electric_pole_leaning.glb", budget_tris=1500, qa_views=True)


# ==============================================================================
# 5. road_sign_bent.glb (600 tris)
# ==============================================================================
def make_arrow_sign_tex(out_path):
    c = ak.Canvas2D(256, 128, bg=(0.74, 0.72, 0.62, 1.0))
    c.rect(6, 6, 250, 122, (0.12, 0.12, 0.12, 1.0))
    c.rect(12, 12, 244, 116, (0.78, 0.75, 0.65, 1.0))
    # Blank bold arrow pointing right
    c.rect(44, 52, 165, 76, (0.10, 0.10, 0.10, 1.0))
    for k in range(36):
        c.line(155 + k, 64 - (36 - k), 155 + k, 64 + (36 - k), 3.0, (0.10, 0.10, 0.10, 1.0))
    c.add_noise(amp=0.05, seed=82)
    c.save_image(out_path, is_png=False)


def build_road_sign_bent():
    ak.reset_scene()
    s_tex = os.path.join(ak.TEX_DIR, "_tmp_roadsign.jpg")
    make_arrow_sign_tex(s_tex)
    mat_post = ak.mat_rusted_metal("MAT_Sign_Post", (0.28, 0.28, 0.29), (0.28, 0.10, 0.032), 0.72, 0.55)
    mat_face = ak.mat_image_pbr("MAT_Sign_Arrow", s_tex, roughness=0.62, bump_strength=0.22, dirt_amt=0.38)
    mats = [mat_post, mat_face]
    bm = bmesh.new()

    # Bent steel post (bent at z=1.1m)
    ak.bmesh_tube(bm, [
        (0, 0, 0.0), (0.01, 0, 1.05), (0.18, -0.06, 2.05)
    ], radius=0.028, segs=8, mat_idx=0)
    # Bent directional arrow sign plate at top facing -Y
    sv = ak.bmesh_box(bm, 0.68, 0.018, 0.34, center=(0.18, -0.09, 1.88),
                      rot=(math.radians(8), math.radians(14), math.radians(-10)), mat_idx=1)
    sfaces = list({f for v in sv for f in v.link_faces})
    ak.bmesh_set_uv_planar(bm, sfaces, u_axis='X', v_axis='Z', uv_name="UV_Source")

    obj = ak.create_obj("road_sign_bent", bm, mats=mats, sharp_deg=42.0)
    ak.finalize_and_place(obj)
    ak.unwrap_and_bake([obj], "road_sign_bent", tex_size=512)
    ak.export_and_qa([obj], "road_sign_bent.glb", budget_tris=600, qa_views=True)


# ==============================================================================
# 6. trash_pile.glb (3,000 tris)
# ==============================================================================
def build_trash_pile():
    ak.reset_scene()
    mat_base = ak.mat_fabric("MAT_Trash_Grime", (0.24, 0.21, 0.16), dirt_amt=0.58, weave_scale=28.0, roughness=0.92)
    mat_bag1 = ak.mat_plastic("MAT_Trash_BlueBag", (0.14, 0.28, 0.45), dirt_amt=0.50, roughness=0.52)
    mat_bag2 = ak.mat_plastic("MAT_Trash_BlackBag", (0.08, 0.08, 0.085), dirt_amt=0.45, roughness=0.58)
    mat_paper = ak.mat_fabric("MAT_Trash_Paper", (0.70, 0.65, 0.54), dirt_amt=0.42, weave_scale=18.0, roughness=0.90)
    mats = [mat_base, mat_bag1, mat_bag2, mat_paper]
    bm = bmesh.new()

    rng = random.Random(510)
    # Central mound of mixed trash
    ak.bmesh_sphere(bm, 0.58, 0.50, 0.16, segs=12, rings=6, center=(0, 0, 0.06),
                    mat_idx=0, noise_amp=0.25, seed=510)
    # Tied plastic trash bags
    for bx, by, bz, mi in [(-0.20, 0.08, 0.14, 2), (0.22, -0.05, 0.13, 1), (0.02, 0.18, 0.18, 2)]:
        ak.bmesh_sphere(bm, 0.20, 0.18, 0.15, segs=10, rings=6, center=(bx, by, bz),
                        mat_idx=mi, noise_amp=0.22, seed=int(abs(bx * 100)))
    # Crushed plastic bottles
    for i in range(6):
        ak.bmesh_cyl(bm, 0.032, 0.028, 0.20, segs=8,
                     center=(rng.uniform(-0.4, 0.4), rng.uniform(-0.4, 0.4), rng.uniform(0.04, 0.22)),
                     rot=(rng.uniform(0.9, 2.2), rng.uniform(-0.5, 0.5), rng.uniform(0, 6.28)),
                     mat_idx=1)
    # Scattered paper/cardboard/cloth scraps
    for i in range(12):
        ak.bmesh_box(bm, rng.uniform(0.12, 0.24), rng.uniform(0.10, 0.18), 0.008,
                     center=(rng.uniform(-0.48, 0.48), rng.uniform(-0.42, 0.42), rng.uniform(0.02, 0.24)),
                     rot=(rng.uniform(-0.4, 0.4), rng.uniform(-0.4, 0.4), rng.uniform(0, 6.28)),
                     mat_idx=(3 if i % 2 == 0 else 0))

    obj = ak.create_obj("trash_pile", bm, mats=mats, sharp_deg=45.0)
    ak.finalize_and_place(obj)
    ak.unwrap_and_bake([obj], "trash_pile", tex_size=512)
    ak.export_and_qa([obj], "trash_pile.glb", budget_tris=3000, qa_views=True)


# ==============================================================================
# 7. debris_bricks.glb (2,500 tris)
# ==============================================================================
def build_debris_bricks():
    ak.reset_scene()
    mat_brick = ak.mat_clay("MAT_Debris_Brick", (0.45, 0.17, 0.10), wet_amt=0.35, roughness=0.90)
    mat_conc = ak.mat_concrete("MAT_Debris_Concrete", (0.46, 0.44, 0.40), stain_amt=0.45, damp_h=0.25)
    mats = [mat_brick, mat_conc]
    bm = bmesh.new()

    rng = random.Random(620)
    # Mortar dust base mound
    ak.bmesh_sphere(bm, 0.65, 0.58, 0.14, segs=12, rings=6, center=(0, 0, 0.04),
                    mat_idx=1, noise_amp=0.20, seed=620)
    # Broken bricks & concrete chunks
    for i in range(28):
        ang = rng.uniform(0, 6.28)
        rad = rng.uniform(0.0, 0.52)
        bx, by = math.cos(ang) * rad, math.sin(ang) * rad
        bz = max(0.03, 0.26 - rad * 0.35 + rng.uniform(-0.04, 0.05))
        if i % 3 == 0:
            ak.bmesh_box(bm, rng.uniform(0.16, 0.34), rng.uniform(0.14, 0.28), rng.uniform(0.06, 0.12),
                         center=(bx, by, bz),
                         rot=(rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5), rng.uniform(0, 6.28)),
                         mat_idx=1)
        else:
            ak.bmesh_box(bm, rng.uniform(0.10, 0.22), 0.11, 0.07,
                         center=(bx, by, bz),
                         rot=(rng.uniform(-0.7, 0.7), rng.uniform(-0.7, 0.7), rng.uniform(0, 6.28)),
                         mat_idx=0)

    obj = ak.create_obj("debris_bricks", bm, mats=mats, sharp_deg=42.0)
    ak.finalize_and_place(obj)
    ak.unwrap_and_bake([obj], "debris_bricks", tex_size=512)
    ak.export_and_qa([obj], "debris_bricks.glb", budget_tris=2500, qa_views=True)


# ==============================================================================
# 8. fence_barbed_wire.glb (4 m section, 1,500 tris)
# ==============================================================================
def build_fence_barbed_wire():
    ak.reset_scene()
    mat_wood = ak.mat_wood("MAT_FenceBW_Post", (0.24, 0.15, 0.08), (0.12, 0.07, 0.035),
                           grain_axis='Z', dirt=0.42, damp_z=0.35)
    mat_wire = ak.mat_rusted_metal("MAT_FenceBW_Wire", (0.22, 0.21, 0.20), (0.30, 0.10, 0.03), 0.72, 0.55)
    mats = [mat_wood, mat_wire]
    bm = bmesh.new()

    # 4m section (x: -2.0 .. +2.0), 3 wooden posts (middle post leaning!)
    post_specs = [(-1.90, 0.0), (0.0, math.radians(14)), (1.90, 0.0)]
    post_tops = []
    for px, lean in post_specs:
        ak.bmesh_cyl(bm, 0.065, 0.055, 1.32, segs=8, center=(px + 0.3 * math.sin(lean), 0, 0.64),
                     rot=(0, lean, 0), mat_idx=0)
        post_tops.append((px, lean))

    # 4 horizontal barbed wire strands with small X barbs
    for wz in (0.32, 0.58, 0.86, 1.14):
        pts = []
        for k in range(13):
            u = k / 12.0
            wx = -1.90 + 3.80 * u
            sag = -0.04 * math.sin(u * math.pi * 2.0) ** 2
            lean_x = 0.0
            if abs(wx) < 0.1:
                lean_x = wz * math.sin(math.radians(14)) * 0.5
            pts.append((wx + lean_x, 0.0, wz + sag))
        ak.bmesh_tube(bm, pts, radius=0.0055, segs=4, mat_idx=1)
        # Barbs every ~0.45m
        for k in range(1, 12, 2):
            bx, by, bz = pts[k]
            ak.bmesh_box(bm, 0.045, 0.005, 0.005, center=(bx, by, bz), rot=(0, 0.78, 0.4), mat_idx=1)
            ak.bmesh_box(bm, 0.045, 0.005, 0.005, center=(bx, by, bz), rot=(0, -0.78, -0.4), mat_idx=1)

    obj = ak.create_obj("fence_barbed_wire", bm, mats=mats, sharp_deg=42.0)
    ak.finalize_and_place(obj)
    ak.unwrap_and_bake([obj], "fence_barbed_wire", tex_size=512)
    ak.export_and_qa([obj], "fence_barbed_wire.glb", budget_tris=1500, qa_views=True)


# ==============================================================================
# 9. fence_wooden_broken.glb (4 m section, 1,200 tris)
# ==============================================================================
def build_fence_wooden_broken():
    ak.reset_scene()
    mat_wood = ak.mat_wood("MAT_FenceWd_Wood", (0.28, 0.17, 0.09), (0.14, 0.08, 0.04),
                           grain_axis='Z', dirt=0.42, damp_z=0.35)
    mats = [mat_wood]
    bm = bmesh.new()

    # 3 posts along 4.0m
    for px in (-1.90, 0.0, 1.90):
        ak.bmesh_box(bm, 0.10, 0.10, 1.24, center=(px, 0.04, 0.62), mat_idx=0)
    # 2 horizontal rails
    for rz in (0.34, 0.96):
        ak.bmesh_box(bm, 3.92, 0.04, 0.08, center=(0, -0.02, rz), mat_idx=0)
    # Vertical planks (skip planks 5 & 9 — two boards missing! Plank 6 crooked!)
    n_planks = 14
    for i in range(n_planks):
        if i in (5, 10):
            continue
        px = -1.85 + 3.70 * i / (n_planks - 1)
        rot_y = math.radians(16) if i == 6 else (0.04 if i % 3 == 0 else -0.03)
        pz = 0.56 if i == 6 else 0.62
        ak.bmesh_box(bm, 0.15, 0.025, 1.18, center=(px, -0.055, pz), rot=(0, rot_y, 0), mat_idx=0)

    obj = ak.create_obj("fence_wooden_broken", bm, mats=mats, sharp_deg=42.0)
    ak.finalize_and_place(obj)
    ak.unwrap_and_bake([obj], "fence_wooden_broken", tex_size=512)
    ak.export_and_qa([obj], "fence_wooden_broken.glb", budget_tris=1200, qa_views=True)


# ==============================================================================
# 10. hand_pump_rusty.glb (1,500 tris)
# ==============================================================================
def build_hand_pump_rusty():
    ak.reset_scene()
    mat_conc = ak.mat_concrete("MAT_Pump_Cement", (0.44, 0.42, 0.39), stain_amt=0.52, damp_h=0.25)
    mat_iron = ak.mat_rusted_metal("MAT_Pump_CastIron", (0.18, 0.24, 0.22),
                                   (0.30, 0.10, 0.032), rust_amt=0.68, bare_metallic=0.58)
    mats = [mat_conc, mat_iron]
    bm = bmesh.new()

    # Cement platform base + water drain groove
    ak.bmesh_cyl(bm, 0.46, 0.48, 0.10, segs=16, center=(0, 0, 0.05), mat_idx=0)
    ak.bmesh_box(bm, 0.26, 0.42, 0.08, center=(0, -0.35, 0.04), mat_idx=0)
    # Mark-II Indian village cast-iron hand pump stand + cylindrical body + head
    ak.bmesh_lathe(bm, [
        (0.0, 0.10), (0.14, 0.10), (0.09, 0.18), (0.065, 0.20),
        (0.065, 0.72), (0.095, 0.76), (0.095, 1.02), (0.105, 1.06),
        (0.08, 1.12), (0.0, 1.12),
    ], segs=14, center=(0, 0, 0), mat_idx=1)
    # Water pouring spout facing front (-Y)
    ak.bmesh_tube(bm, [(0, -0.08, 0.84), (0, -0.26, 0.82), (0, -0.30, 0.74)],
                  radius=0.026, segs=8, mat_idx=1)
    # Long cast-iron lever pump handle (+Y side)
    ak.bmesh_box(bm, 0.05, 0.12, 0.16, center=(0, 0.10, 1.04), mat_idx=1)
    ak.bmesh_tube(bm, [(0, 0.04, 1.08), (0, 0.34, 0.94), (0, 0.62, 0.78)],
                  radius=0.018, segs=8, mat_idx=1)
    ak.bmesh_sphere(bm, 0.035, 0.035, 0.035, segs=8, rings=6, center=(0, 0.62, 0.78), mat_idx=1)

    obj = ak.create_obj("hand_pump_rusty", bm, mats=mats, sharp_deg=42.0)
    ak.finalize_and_place(obj)
    ak.unwrap_and_bake([obj], "hand_pump_rusty", tex_size=512)
    ak.export_and_qa([obj], "hand_pump_rusty.glb", budget_tris=1500, qa_views=True)


# ==============================================================================
# 11. well_brick.glb (3,000 tris)
# ==============================================================================
def build_well_brick():
    ak.reset_scene()
    mat_wall = ak.mat_plaster_brick(
        "MAT_Well_Brick", plaster_rgb=(0.56, 0.44, 0.32), brick_rgb=(0.45, 0.16, 0.095),
        damp_h=0.45, wall_h=0.90, patch_amt=0.78, soot_top=0.25
    )
    mat_conc = ak.mat_concrete("MAT_Well_Coping", (0.44, 0.42, 0.38), stain_amt=0.45, damp_h=0.35)
    mat_wood = ak.mat_wood("MAT_Well_Frame", (0.24, 0.14, 0.07), (0.13, 0.07, 0.035), grain_axis='Z', dirt=0.4)
    mat_iron = ak.mat_rusted_metal("MAT_Well_Pulley", (0.25, 0.25, 0.26), (0.28, 0.10, 0.03), 0.65, 0.62)
    mat_rope = ak.mat_fabric("MAT_Well_Rope", (0.48, 0.39, 0.23), dirt_amt=0.45, weave_scale=75.0, roughness=0.94)
    mats = [mat_wall, mat_conc, mat_wood, mat_iron, mat_rope]
    bm = bmesh.new()

    # Circular brick parapet wall (r_in=0.58, r_out=0.78, h=0.88m) + concrete coping apron & dark inner shaft
    ak.bmesh_lathe(bm, [
        (0.58, 0.0), (0.78, 0.0), (0.78, 0.85), (0.81, 0.86),
        (0.81, 0.92), (0.55, 0.92), (0.55, 0.85), (0.58, 0.85), (0.58, 0.0),
    ], segs=22, mat_idx=0, close_caps=False)
    # Stone apron base
    ak.bmesh_cyl(bm, 1.02, 1.06, 0.08, segs=22, center=(0, 0, 0.04), mat_idx=1)
    # Dark deep inner pit disc at z=0.08
    ak.bmesh_cyl(bm, 0.57, 0.57, 0.02, segs=16, center=(0, 0, 0.08), mat_idx=3)

    # Pulley Frame (two wooden uprights on -X/+X + crossbar + iron pulley wheel + rope)
    for sx in (-0.68, 0.68):
        ak.bmesh_box(bm, 0.10, 0.10, 1.48, center=(sx, 0, 1.62), mat_idx=2)
    ak.bmesh_box(bm, 1.56, 0.12, 0.12, center=(0, 0, 2.34), mat_idx=2)
    # Pulley wheel + bracket
    ak.bmesh_box(bm, 0.08, 0.06, 0.18, center=(0, 0, 2.22), mat_idx=3)
    ak.bmesh_cyl(bm, 0.11, 0.11, 0.04, segs=14, center=(0, 0, 2.12), axis='X', mat_idx=3)
    # Rope hanging down from pulley into well + small bucket
    ak.bmesh_tube(bm, [(0, 0.06, 2.12), (0, 0.06, 0.48)], radius=0.012, segs=5, mat_idx=4)
    ak.bmesh_lathe(bm, [
        (0.0, 0.30), (0.09, 0.30), (0.115, 0.48), (0.105, 0.48), (0.082, 0.31), (0.0, 0.31)
    ], segs=12, center=(0, 0.06, 0), mat_idx=3, close_caps=False)

    obj = ak.create_obj("well_brick", bm, mats=mats, sharp_deg=42.0)
    ak.finalize_and_place(obj)
    ak.unwrap_and_bake([obj], "well_brick", tex_size=1024)
    ak.export_and_qa([obj], "well_brick.glb", budget_tris=3000, qa_views=True)


# ==============================================================================
# 12. haystack.glb (2,000 tris)
# ==============================================================================
def build_haystack():
    ak.reset_scene()
    mat_hay = ak.mat_fabric("MAT_Haystack_Straw", (0.58, 0.46, 0.18), dirt_amt=0.38, weave_scale=28.0, roughness=0.95)
    mats = [mat_hay]
    bm = bmesh.new()

    # Round haystack partly collapsed on -Y/+X side (~2.2m dia, 1.6m tall)
    verts = ak.bmesh_sphere(bm, 1.05, 1.05, 1.25, segs=18, rings=12, center=(0, 0, 0.42),
                            mat_idx=0, noise_amp=0.14, seed=810)
    for v in verts:
        if v.co.z < 0.02:
            v.co.z = 0.0
        # Slump / collapse one side
        if v.co.y < -0.15 and v.co.z > 0.35:
            t = min(1.0, (-0.15 - v.co.y) / 0.85)
            v.co.z *= (1.0 - 0.38 * t)
            v.co.y -= 0.18 * t
    # Central wooden stake sticking slightly out of top
    ak.bmesh_cyl(bm, 0.04, 0.03, 0.45, segs=6, center=(0.05, 0.12, 1.48),
                 rot=(0.08, -0.12, 0), mat_idx=0)
    # Spilled hay clumps on collapsed side
    for sx, sy, r in [(-0.4, -0.95, 0.32), (0.35, -0.88, 0.28), (-0.75, -0.55, 0.26)]:
        ak.bmesh_sphere(bm, r, r * 0.9, 0.12, segs=10, rings=5, center=(sx, sy, 0.06),
                        mat_idx=0, noise_amp=0.22, seed=int(abs(sx * 100)))

    obj = ak.create_obj("haystack", bm, mats=mats, sharp_deg=45.0)
    ak.finalize_and_place(obj)
    ak.unwrap_and_bake([obj], "haystack", tex_size=512)
    ak.export_and_qa([obj], "haystack.glb", budget_tris=2000, qa_views=True)


# ==============================================================================
# 13. campfire_old.glb (1,500 tris)
# ==============================================================================
def build_campfire_old():
    ak.reset_scene()
    mat_stone = ak.mat_concrete("MAT_Fire_Stone", (0.28, 0.26, 0.24), stain_amt=0.55, damp_h=0.15)
    mat_ash = ak.mat_burnt("MAT_Fire_Ash", (0.08, 0.08, 0.08), (0.16, 0.15, 0.14), roughness=0.96)
    mat_char = ak.mat_burnt("MAT_Fire_CharLog", (0.03, 0.025, 0.022), (0.10, 0.05, 0.02), roughness=0.94)
    mats = [mat_stone, mat_ash, mat_char]
    bm = bmesh.new()

    rng = random.Random(905)
    # Ash bed in center
    ak.bmesh_sphere(bm, 0.36, 0.35, 0.06, segs=14, rings=6, center=(0, 0, 0.015),
                    mat_idx=1, noise_amp=0.18, seed=905)
    # Stone ring (12 irregular fire-blackened stones)
    for i in range(12):
        a = 2 * math.pi * i / 12.0 + rng.uniform(-0.08, 0.08)
        r = 0.42 + rng.uniform(-0.03, 0.03)
        ak.bmesh_sphere(bm, rng.uniform(0.08, 0.12), rng.uniform(0.07, 0.10), rng.uniform(0.05, 0.08),
                        segs=8, rings=5, center=(math.cos(a) * r, math.sin(a) * r, 0.045),
                        rot=(0, 0, a), mat_idx=0, noise_amp=0.20, seed=920 + i)
    # 5 charred half-burnt logs radiating inward
    for i in range(5):
        a = 2 * math.pi * i / 5.0 + 0.3
        ak.bmesh_cyl(bm, 0.042, 0.032, 0.46, segs=8,
                     center=(math.cos(a) * 0.16, math.sin(a) * 0.16, 0.065),
                     rot=(math.radians(78), 0, a + math.pi * 0.5), mat_idx=2)

    obj = ak.create_obj("campfire_old", bm, mats=mats, sharp_deg=45.0)
    ak.finalize_and_place(obj)
    ak.unwrap_and_bake([obj], "campfire_old", tex_size=512)
    ak.export_and_qa([obj], "campfire_old.glb", budget_tris=1500, qa_views=True)


BUILDERS = {
    "barricade_wooden": build_barricade_wooden,
    "sandbag_wall": build_sandbag_wall,
    "tyre_pile": build_tyre_pile,
    "electric_pole_leaning": build_electric_pole_leaning,
    "road_sign_bent": build_road_sign_bent,
    "trash_pile": build_trash_pile,
    "debris_bricks": build_debris_bricks,
    "fence_barbed_wire": build_fence_barbed_wire,
    "fence_wooden_broken": build_fence_wooden_broken,
    "hand_pump_rusty": build_hand_pump_rusty,
    "well_brick": build_well_brick,
    "haystack": build_haystack,
    "campfire_old": build_campfire_old,
}


if __name__ == "__main__":
    only = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else None
    for name, fn in BUILDERS.items():
        if only is None or only == name:
            fn()
