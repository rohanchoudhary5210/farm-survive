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
# 1. bed_charpai.glb (1,500 tris)
# ==============================================================================
def build_bed_charpai():
    ak.reset_scene()
    mat_wood = ak.mat_wood("MAT_Charpai_Wood", (0.28, 0.16, 0.08), (0.14, 0.08, 0.038),
                           grain_axis='Y', dirt=0.35, damp_z=0.20)
    mat_rope = ak.mat_fabric("MAT_Charpai_Rope", (0.50, 0.41, 0.25), dirt_amt=0.45, weave_scale=65.0, roughness=0.92)
    mats = [mat_wood, mat_rope]
    bm = bmesh.new()

    # Size ~1.95 x 0.95 x 0.45 m
    hx, hy = 0.46, 0.96
    z_rail = 0.39
    # 4 turned wooden legs (paya)
    leg_prof = [
        (0.022, 0.0), (0.032, 0.04), (0.024, 0.09), (0.036, 0.16),
        (0.026, 0.24), (0.038, 0.33), (0.038, 0.44), (0.025, 0.45), (0.0, 0.45),
    ]
    for sx in (-hx, hx):
        for sy in (-hy, hy):
            ak.bmesh_lathe(bm, leg_prof, segs=8, center=(sx, sy, 0.0), mat_idx=0)
    # 4 side/end timber rails (bahi / seru)
    for sx in (-hx, hx):
        ak.bmesh_box(bm, 0.055, hy * 2.0 - 0.04, 0.065, center=(sx, 0, z_rail), mat_idx=0)
    for sy in (-hy, hy):
        ak.bmesh_box(bm, hx * 2.0 - 0.04, 0.055, 0.065, center=(0, sy, z_rail), mat_idx=0)

    # Woven rope net (longitudinal + transverse crisscross cords with slight central sag)
    def sag_z(x, y):
        return z_rail + 0.015 - 0.035 * (1.0 - (x / hx) ** 2) * (1.0 - (y / hy) ** 2)

    nx_lines = 7
    ny_lines = 12
    for ix in range(1, nx_lines):
        x = -hx + 2 * hx * ix / nx_lines
        pts = [(x, -hy + 2 * hy * k / 4.0, sag_z(x, -hy + 2 * hy * k / 4.0)) for k in range(5)]
        ak.bmesh_tube(bm, pts, radius=0.008, segs=4, mat_idx=1)

    for iy in range(1, ny_lines):
        y = -hy + 2 * hy * iy / ny_lines
        if iy == 4:
            # BROKEN ROPE! Snapped in middle and hanging down loosely to the ground!
            ak.bmesh_tube(bm, [
                (-hx, y, z_rail + 0.01),
                (-0.18, y, z_rail - 0.06),
                (-0.12, y - 0.04, 0.22),
                (-0.10, y - 0.07, 0.02),
            ], radius=0.0085, segs=4, mat_idx=1)
            ak.bmesh_tube(bm, [
                (hx, y, z_rail + 0.01),
                (0.24, y + 0.02, z_rail - 0.04),
                (0.20, y + 0.05, 0.16),
            ], radius=0.0085, segs=4, mat_idx=1)
            continue
        pts = [(-hx + 2 * hx * k / 3.0, y, sag_z(-hx + 2 * hx * k / 3.0, y) + 0.006) for k in range(4)]
        ak.bmesh_tube(bm, pts, radius=0.008, segs=4, mat_idx=1)

    obj = ak.create_obj("bed_charpai", bm, mats=mats, sharp_deg=42.0)
    ak.finalize_and_place(obj)
    ak.unwrap_and_bake([obj], "bed_charpai", tex_size=512)
    ak.export_and_qa([obj], "bed_charpai.glb", budget_tris=1500, qa_views=True)


# ==============================================================================
# 2. bed_metal_mattress.glb (3,000 tris)
# ==============================================================================
def build_bed_metal_mattress():
    ak.reset_scene()
    mat_iron = ak.mat_rusted_metal("MAT_Bed_Iron", (0.20, 0.24, 0.22),
                                   (0.27, 0.10, 0.035), rust_amt=0.48, bare_metallic=0.55)
    mat_matt = ak.mat_fabric("MAT_Bed_Mattress", (0.62, 0.56, 0.44), dirt_amt=0.55, weave_scale=48.0, roughness=0.92)
    mat_sheet = ak.mat_fabric("MAT_Bed_Sheet", (0.48, 0.54, 0.58), dirt_amt=0.48, weave_scale=52.0, roughness=0.90)
    mats = [mat_iron, mat_matt, mat_sheet]
    bm = bmesh.new()

    hx, hy = 0.48, 0.98
    zf = 0.36
    # Metal corner posts & headboard/footboard tubular hoops
    for sx in (-hx, hx):
        ak.bmesh_cyl(bm, 0.022, 0.022, 0.92, segs=8, center=(sx, -hy, 0.46), mat_idx=0)  # tall head posts
        ak.bmesh_cyl(bm, 0.022, 0.022, 0.68, segs=8, center=(sx, hy, 0.34), mat_idx=0)   # foot posts
        ak.bmesh_box(bm, 0.035, hy * 2, 0.05, center=(sx, 0, zf), mat_idx=0)
    for sy, top_z in ((-hy, 0.92), (hy, 0.68)):
        ak.bmesh_cyl(bm, 0.020, 0.020, hx * 2, segs=8, center=(0, sy, top_z), axis='X', mat_idx=0)
        ak.bmesh_cyl(bm, 0.016, 0.016, hx * 2, segs=8, center=(0, sy, zf + 0.08), axis='X', mat_idx=0)
        for bx in (-0.30, -0.10, 0.10, 0.30):
            h_b = top_z - zf
            ak.bmesh_cyl(bm, 0.010, 0.010, h_b, segs=6, center=(bx, sy, zf + h_b * 0.5), mat_idx=0)

    # Slatted steel frame base
    for sl_y in [-0.82 + 0.24 * i for i in range(8)]:
        ak.bmesh_box(bm, hx * 2 - 0.04, 0.04, 0.02, center=(0, sl_y, zf - 0.01), mat_idx=0)

    # Thin stained mattress (1.88 x 0.90 x 0.11m)
    ak.bmesh_box(bm, 0.90, 1.88, 0.11, center=(0, 0, zf + 0.065), mat_idx=1, bevel=0.025, bevel_segs=2)

    # Pillow at head end (-Y)
    ak.bmesh_sphere(bm, 0.28, 0.18, 0.065, segs=12, rings=6, center=(-0.05, -0.72, zf + 0.15),
                    rot=(0, 0, math.radians(8)), mat_idx=2, noise_amp=0.08, seed=12)

    # Crumpled wrinkled sheet draped across lower two-thirds & hanging off right side
    def sheet_z(u, v, vx, vy):
        folds = 0.028 * math.sin(u * 15.0 + v * 6.0) + 0.018 * math.cos(v * 18.0 - u * 5.0)
        drop = -0.20 * max(0.0, (u - 0.78) / 0.22) ** 1.4
        return folds + drop

    ak.bmesh_grid_sheet(bm, nx=14, ny=16, sx=1.02, sy=1.35, z_fn=sheet_z,
                        center=(0.06, 0.26, zf + 0.135), rot=(0, 0, math.radians(-5)),
                        mat_idx=2, thickness=0.012)

    obj = ak.create_obj("bed_metal_mattress", bm, mats=mats, sharp_deg=42.0)
    ak.finalize_and_place(obj)
    ak.unwrap_and_bake([obj], "bed_metal_mattress", tex_size=1024)
    ak.export_and_qa([obj], "bed_metal_mattress.glb", budget_tris=3000, qa_views=True)


# ==============================================================================
# 3. almirah_steel.glb (2,000 tris, separate door_almirah)
# ==============================================================================
def build_almirah_steel():
    ak.reset_scene()
    mat_steel = ak.mat_weathered_paint(
        "MAT_Almirah_Paint", base_rgb=(0.30, 0.36, 0.35), fade_rgb=(0.40, 0.44, 0.42),
        rust_amt=0.38, mud_amt=0.20, mud_z=0.30, dust_amt=0.38, roughness=0.50
    )
    mat_chrome = ak.mat_rusted_metal("MAT_Almirah_Chrome", (0.55, 0.56, 0.58),
                                     (0.26, 0.10, 0.03), rust_amt=0.30, bare_metallic=0.88)
    mats = [mat_steel, mat_chrome]

    bm = bmesh.new()
    # Cupboard 0.92m wide (-0.46..+0.46), 0.50m deep (-0.25..+0.25), 1.92m tall
    W, D, H = 0.92, 0.50, 1.92
    t = 0.025
    z_base = 0.08
    # 4 corner feet
    for sx in (-0.42, 0.42):
        for sy in (-0.21, 0.21):
            ak.bmesh_box(bm, 0.05, 0.05, z_base, center=(sx, sy, z_base * 0.5), mat_idx=0)
    # Bottom, Top, Back, Left, Right walls
    ak.bmesh_box(bm, W, D, t, center=(0, 0, z_base + t * 0.5), mat_idx=0)
    ak.bmesh_box(bm, W, D, t, center=(0, 0, H - t * 0.5), mat_idx=0)
    ak.bmesh_box(bm, W, t, H - z_base, center=(0, D * 0.5 - t * 0.5, (z_base + H) * 0.5), mat_idx=0)
    ak.bmesh_box(bm, t, D - t, H - z_base, center=(-W * 0.5 + t * 0.5, -t * 0.5, (z_base + H) * 0.5), mat_idx=0)
    ak.bmesh_box(bm, t, D - t, H - z_base, center=(W * 0.5 - t * 0.5, -t * 0.5, (z_base + H) * 0.5), mat_idx=0)
    # 3 Internal shelves
    for sz in (0.55, 1.00, 1.44):
        ak.bmesh_box(bm, W - 2 * t, D - 2 * t, 0.02, center=(0, 0, sz), mat_idx=0)
    # Subtle dent on left side panel
    for v in bm.verts:
        if v.co.x < -0.42 and 0.95 < v.co.z < 1.35 and abs(v.co.y) < 0.15:
            v.co.x += 0.018

    # Left door CLOSED (-X half: x in [-0.45, -0.004])
    ak.bmesh_box(bm, 0.442, 0.024, H - z_base - 0.04, center=(-0.226, -D * 0.5 + 0.012, (z_base + H) * 0.5),
                 mat_idx=0, bevel=0.004)
    ak.bmesh_box(bm, 0.025, 0.03, 0.14, center=(-0.06, -D * 0.5 - 0.015, 1.02), mat_idx=1)

    alm_obj = ak.create_obj("almirah_steel", bm, mats=mats, sharp_deg=42.0)

    # Separate open right door (`door_almirah`), hinged on right edge (+0.45, -0.24, z_base)
    bm_d = bmesh.new()
    # Door extends from x=0 to x=-0.442 in local hinge coords
    ak.bmesh_box(bm_d, 0.442, 0.024, H - z_base - 0.04, center=(-0.221, 0.0, (H - z_base) * 0.5),
                 mat_idx=0, bevel=0.004)
    # Chrome handle & key plate
    ak.bmesh_box(bm_d, 0.03, 0.035, 0.15, center=(-0.38, -0.018, 0.94), mat_idx=1)
    # Swing open ~52 deg outward!
    bmesh.ops.transform(bm_d, matrix=Matrix.Rotation(math.radians(-52.0), 4, 'Z'), verts=list(bm_d.verts))

    door_obj = ak.create_obj("door_almirah", bm_d, mats=mats, parent=alm_obj,
                             location=(0.45, -D * 0.5 + 0.012, z_base + 0.02), sharp_deg=42.0)

    ak.finalize_and_place(alm_obj, children=[door_obj])
    objs = [alm_obj, door_obj]
    ak.unwrap_and_bake(objs, "almirah_steel", tex_size=1024)
    ak.export_and_qa(objs, "almirah_steel.glb", budget_tris=2000, qa_views=True)


# ==============================================================================
# 4. table_wooden_kitchen.glb (1,000 tris)
# ==============================================================================
def build_table_wooden_kitchen():
    ak.reset_scene()
    mat_wood = ak.mat_wood("MAT_Table_Wood", (0.31, 0.19, 0.10), (0.16, 0.095, 0.048),
                           grain_axis='X', dirt=0.38, damp_z=0.18, roughness=0.72)
    mats = [mat_wood]
    bm = bmesh.new()

    W, D, H = 1.12, 0.72, 0.76
    # 4 legs
    for sx in (-0.49, 0.49):
        for sy in (-0.29, 0.29):
            ak.bmesh_box(bm, 0.055, 0.055, H - 0.03, center=(sx, sy, (H - 0.03) * 0.5), mat_idx=0, bevel=0.004)
    # Apron rails
    for sy in (-0.29, 0.29):
        ak.bmesh_box(bm, 0.94, 0.03, 0.08, center=(0, sy, H - 0.07), mat_idx=0)
    for sx in (-0.49, 0.49):
        ak.bmesh_box(bm, 0.03, 0.54, 0.08, center=(sx, 0, H - 0.07), mat_idx=0)
    # 4-plank tabletop with small seam bevels
    pw = D / 4.0
    for i in range(4):
        py = -D * 0.5 + (i + 0.5) * pw
        ak.bmesh_box(bm, W, pw - 0.004, 0.032, center=(0, py, H - 0.016), mat_idx=0, bevel=0.003)

    obj = ak.create_obj("table_wooden_kitchen", bm, mats=mats, sharp_deg=42.0)
    ak.finalize_and_place(obj)
    ak.unwrap_and_bake([obj], "table_wooden_kitchen", tex_size=512)
    ak.export_and_qa([obj], "table_wooden_kitchen.glb", budget_tris=1000, qa_views=True)


# ==============================================================================
# 5. chair_plastic_white.glb (1,500 tris)
# ==============================================================================
def build_chair_plastic_white():
    ak.reset_scene()
    mat_pl = ak.mat_plastic("MAT_Chair_WhitePlastic", (0.72, 0.70, 0.64), dirt_amt=0.45, roughness=0.48)
    mats = [mat_pl]
    bm = bmesh.new()

    # 3 intact legs + 1 CRACKED/BENT leg (front-right +X, -Y)
    for sx, sy, cracked in [(-0.20, -0.20, False), (0.20, -0.20, True), (-0.20, 0.20, False), (0.20, 0.20, False)]:
        if not cracked:
            ak.bmesh_box(bm, 0.038, 0.038, 0.44, center=(sx * 1.08, sy * 1.08, 0.22),
                         rot=(sy * 0.14, -sx * 0.14, 0), mat_idx=0, bevel=0.005)
        else:
            # Cracked leg: continuous bent tube from seat corner (0.205, -0.205, 0.43) -> knee crack -> ground!
            ak.bmesh_tube(bm, [
                (sx * 1.03, sy * 1.03, 0.435),
                (sx * 1.08, sy * 1.08, 0.22),
                (sx * 1.34, sy * 1.22, 0.02),
            ], radius=0.020, segs=6, mat_idx=0)

    # Seat pan + slight tilt toward cracked leg
    ak.bmesh_box(bm, 0.44, 0.44, 0.035, center=(0, 0, 0.435), mat_idx=0, bevel=0.008)
    # Curved backrest ribs
    for bx in (-0.17, 0.17):
        ak.bmesh_box(bm, 0.045, 0.035, 0.42, center=(bx, 0.21, 0.64),
                     rot=(math.radians(-10), 0, 0), mat_idx=0, bevel=0.005)
    ak.bmesh_box(bm, 0.42, 0.035, 0.14, center=(0, 0.23, 0.78),
                 rot=(math.radians(-10), 0, 0), mat_idx=0, bevel=0.006)
    for sx_b in (-0.08, 0.0, 0.08):
        ak.bmesh_box(bm, 0.03, 0.025, 0.26, center=(sx_b, 0.21, 0.60),
                     rot=(math.radians(-10), 0, 0), mat_idx=0)
    # Armrests
    for sx in (-0.23, 0.23):
        ak.bmesh_box(bm, 0.045, 0.38, 0.028, center=(sx, 0.02, 0.61), mat_idx=0, bevel=0.005)
        ak.bmesh_box(bm, 0.038, 0.045, 0.18, center=(sx, -0.14, 0.52), mat_idx=0, bevel=0.004)

    obj = ak.create_obj("chair_plastic_white", bm, mats=mats, sharp_deg=42.0)
    obj.rotation_euler = Euler((math.radians(3.0), math.radians(4.5), 0.0), 'XYZ')
    ak.finalize_and_place(obj)
    ak.unwrap_and_bake([obj], "chair_plastic_white", tex_size=512)
    ak.export_and_qa([obj], "chair_plastic_white.glb", budget_tris=1500, qa_views=True)


# ==============================================================================
# 6. chair_wooden.glb (1,000 tris)
# ==============================================================================
def build_chair_wooden():
    ak.reset_scene()
    mat_wood = ak.mat_wood("MAT_Chair_Wood", (0.26, 0.14, 0.065), (0.13, 0.07, 0.032),
                           grain_axis='Z', dirt=0.35, damp_z=0.15)
    mats = [mat_wood]
    bm = bmesh.new()

    # Front legs
    for sx in (-0.19, 0.19):
        ak.bmesh_box(bm, 0.04, 0.04, 0.44, center=(sx, -0.19, 0.22), mat_idx=0, bevel=0.003)
        # Rear legs continue up as backrest stiles
        ak.bmesh_box(bm, 0.04, 0.04, 0.90, center=(sx, 0.19, 0.45), mat_idx=0, bevel=0.003)
    # Stretcher rails
    for sz in (0.14, 0.39):
        for sx in (-0.19, 0.19):
            ak.bmesh_box(bm, 0.025, 0.36, 0.03, center=(sx, 0, sz), mat_idx=0)
        for sy in (-0.19, 0.19):
            ak.bmesh_box(bm, 0.36, 0.025, 0.03, center=(0, sy, sz), mat_idx=0)
    # Seat & backrest rails + vertical slats
    ak.bmesh_box(bm, 0.44, 0.44, 0.032, center=(0, 0, 0.445), mat_idx=0, bevel=0.004)
    ak.bmesh_box(bm, 0.42, 0.035, 0.08, center=(0, 0.19, 0.86), mat_idx=0, bevel=0.003)
    ak.bmesh_box(bm, 0.38, 0.025, 0.04, center=(0, 0.19, 0.56), mat_idx=0)
    for bx in (-0.09, 0.0, 0.09):
        ak.bmesh_box(bm, 0.035, 0.018, 0.28, center=(bx, 0.19, 0.71), mat_idx=0)

    obj = ak.create_obj("chair_wooden", bm, mats=mats, sharp_deg=42.0)
    ak.finalize_and_place(obj)
    ak.unwrap_and_bake([obj], "chair_wooden", tex_size=512)
    ak.export_and_qa([obj], "chair_wooden.glb", budget_tris=1000, qa_views=True)


# ==============================================================================
# 7. tv_crt_old.glb (1,200 tris)
# ==============================================================================
def make_crt_screen_tex(out_path):
    c = ak.Canvas2D(256, 256, bg=(0.045, 0.065, 0.06, 1.0))
    ix, iy = 158, 138
    c.circle(ix, iy, 6, (0.58, 0.60, 0.60, 0.92), soft=3.0)
    rng = random.Random(17)
    rings = [18, 38, 68, 108]
    ray_pts = []
    for i in range(11):
        a = 2 * math.pi * i / 11.0 + rng.uniform(-0.18, 0.18)
        L = rng.uniform(52, 125)
        pts = [(ix, iy)]
        ca = a
        for sr in rings + [L]:
            if sr <= L:
                ca += rng.uniform(-0.14, 0.14)
                pts.append((ix + math.cos(ca) * sr, iy + math.sin(ca) * sr))
        ray_pts.append(pts)
        for k in range(len(pts) - 1):
            c.line(pts[k][0], pts[k][1], pts[k + 1][0], pts[k + 1][1],
                   2.2 if k < 2 else 1.2, (0.72, 0.75, 0.74, 0.92))
    for ri in range(1, len(rings)):
        for i in range(11):
            pA, pB = ray_pts[i], ray_pts[(i + 1) % 11]
            if ri < len(pA) and ri < len(pB) and rng.random() < 0.75:
                c.line(pA[ri][0], pA[ri][1], pB[ri][0], pB[ri][1], 1.1, (0.64, 0.68, 0.67, 0.85))
    c.add_noise(amp=0.03, seed=5)
    c.save_image(out_path, is_png=False)


def build_tv_crt_old():
    ak.reset_scene()
    crt_tex = os.path.join(ak.TEX_DIR, "_tmp_crt.jpg")
    make_crt_screen_tex(crt_tex)

    mat_cab = ak.mat_plastic("MAT_TV_Cabinet", (0.14, 0.14, 0.15), dirt_amt=0.42, roughness=0.58)
    mat_screen = ak.mat_image_pbr("MAT_TV_Screen", crt_tex, roughness=0.18, bump_strength=0.45, dirt_amt=0.25)
    mat_metal = ak.mat_rusted_metal("MAT_TV_Antenna", (0.48, 0.49, 0.50), (0.28, 0.10, 0.03), 0.35, 0.85)
    mats = [mat_cab, mat_screen, mat_metal]

    bm = bmesh.new()
    # Front bezel box (0.56 x 0.24 x 0.46) + tapered rear CRT housing
    ak.bmesh_box(bm, 0.56, 0.24, 0.46, center=(0, -0.06, 0.23), mat_idx=0, bevel=0.015)
    # Tapered rear bulge
    ak.bmesh_loft(bm, [
        [(-0.26, 0.06, 0.03), (0.26, 0.06, 0.03), (0.26, 0.06, 0.43), (-0.26, 0.06, 0.43)],
        [(-0.15, 0.26, 0.10), (0.15, 0.26, 0.10), (0.15, 0.26, 0.36), (-0.15, 0.26, 0.36)],
    ], closed=True, cap_ends=True, mat_idx=0)
    # Control buttons strip at bottom front
    for bx in (-0.12, -0.06, 0.0, 0.06, 0.12):
        ak.bmesh_box(bm, 0.025, 0.02, 0.018, center=(bx, -0.185, 0.045), mat_idx=2)
    # Cracked CRT screen face
    sv = ak.bmesh_box(bm, 0.42, 0.02, 0.32, center=(0, -0.18, 0.25), mat_idx=1)
    sfaces = list({f for v in sv for f in v.link_faces})
    ak.bmesh_set_uv_planar(bm, sfaces, u_axis='X', v_axis='Z', uv_name="UV_Source")
    # Rabbit-ear antenna on top (one bent!)
    ak.bmesh_cyl(bm, 0.025, 0.035, 0.03, segs=8, center=(0, -0.04, 0.475), mat_idx=0)
    ak.bmesh_tube(bm, [(0, -0.04, 0.49), (-0.22, -0.01, 0.80)], radius=0.004, segs=5, mat_idx=2)
    ak.bmesh_tube(bm, [(0, -0.04, 0.49), (0.14, 0.02, 0.65), (0.28, 0.08, 0.56)], radius=0.004, segs=5, mat_idx=2)

    obj = ak.create_obj("tv_crt_old", bm, mats=mats, sharp_deg=42.0)
    ak.finalize_and_place(obj)
    ak.unwrap_and_bake([obj], "tv_crt_old", tex_size=512)
    ak.export_and_qa([obj], "tv_crt_old.glb", budget_tris=1200, qa_views=True)


# ==============================================================================
# 8. ceiling_fan.glb (1,500 tris)
# ==============================================================================
def build_ceiling_fan():
    ak.reset_scene()
    mat_fan = ak.mat_weathered_paint("MAT_Fan_Body", (0.58, 0.53, 0.44), (0.68, 0.64, 0.55),
                                     rust_amt=0.22, mud_amt=0.0, dust_amt=0.55, roughness=0.52)
    mat_trim = ak.mat_rusted_metal("MAT_Fan_Rod", (0.24, 0.22, 0.20), (0.28, 0.10, 0.03), 0.45, 0.65)
    mats = [mat_fan, mat_trim]
    bm = bmesh.new()

    # Center motor housing (r=0.11m, h=0.08m), downrod above (+Z), top canopy cup
    ak.bmesh_lathe(bm, [
        (0.0, 0.0), (0.09, 0.005), (0.115, 0.03), (0.115, 0.06), (0.09, 0.085), (0.0, 0.09)
    ], segs=18, center=(0, 0, 0.02), mat_idx=0)
    ak.bmesh_cyl(bm, 0.014, 0.014, 0.34, segs=8, center=(0, 0, 0.25), mat_idx=1)
    ak.bmesh_lathe(bm, [(0.0, 0.0), (0.055, 0.0), (0.035, 0.06), (0.0, 0.06)],
                   segs=12, center=(0, 0, 0.38), mat_idx=0)

    # 3 fan blades (span ~1.22m), blade #1 visibly bent downward/twisted!
    for i in range(3):
        a = 2 * math.pi * i / 3.0
        bent = (i == 0)
        # Bracket arm + flat tapered blade
        v_arm = ak.bmesh_box(bm, 0.12, 0.045, 0.010, center=(0.14, 0, 0.06), mat_idx=1)
        if bent:
            v_b = ak.bmesh_box(bm, 0.48, 0.12, 0.008, center=(0.40, 0, -0.02),
                               rot=(math.radians(22), math.radians(18), 0), mat_idx=0)
        else:
            v_b = ak.bmesh_box(bm, 0.48, 0.12, 0.008, center=(0.40, 0, 0.06),
                               rot=(math.radians(10), 0, 0), mat_idx=0)
        bmesh.ops.transform(bm, matrix=Matrix.Rotation(a, 4, 'Z'), verts=v_arm + v_b)

    obj = ak.create_obj("ceiling_fan", bm, mats=mats, sharp_deg=42.0)
    ak.finalize_and_place(obj)
    ak.unwrap_and_bake([obj], "ceiling_fan", tex_size=512)
    ak.export_and_qa([obj], "ceiling_fan.glb", budget_tris=1500, qa_views=True)


# ==============================================================================
# 9. trunk_metal_box.glb (1,200 tris, separate lid)
# ==============================================================================
def build_trunk_metal_box():
    ak.reset_scene()
    mat_galv = ak.mat_rusted_metal("MAT_Trunk_Metal", (0.28, 0.34, 0.30),
                                   (0.28, 0.10, 0.035), rust_amt=0.45, bare_metallic=0.68)
    mat_latch = ak.mat_rusted_metal("MAT_Trunk_Hardware", (0.42, 0.43, 0.44),
                                    (0.28, 0.10, 0.03), rust_amt=0.35, bare_metallic=0.82)
    mats = [mat_galv, mat_latch]

    bm = bmesh.new()
    W, D, H = 0.84, 0.48, 0.36
    # Box body
    ak.bmesh_box(bm, W, D, H, center=(0, 0, H * 0.5), mat_idx=0, bevel=0.008)
    # Reinforcement ribs around box
    for rx in (-0.28, 0.0, 0.28):
        ak.bmesh_box(bm, 0.025, D + 0.015, H - 0.02, center=(rx, 0, H * 0.5), mat_idx=0)
    # Side drop handles & front hasp latch base
    for sx in (-W * 0.5 - 0.015, W * 0.5 + 0.015):
        ak.bmesh_box(bm, 0.02, 0.12, 0.03, center=(sx, 0, H * 0.62), mat_idx=1)
        ak.bmesh_tube(bm, [(sx, -0.05, H * 0.60), (sx * 1.04, -0.05, H * 0.52),
                           (sx * 1.04, 0.05, H * 0.52), (sx, 0.05, H * 0.60)],
                      radius=0.007, segs=5, mat_idx=1)
    ak.bmesh_box(bm, 0.06, 0.025, 0.08, center=(0, -D * 0.5 - 0.01, H - 0.05), mat_idx=1)

    trunk_obj = ak.create_obj("trunk_metal_box", bm, mats=mats, sharp_deg=42.0)

    # Separate closed lid (`lid`) hinged at back edge (y = +D/2, z = H)
    bm_l = bmesh.new()
    ak.bmesh_box(bm_l, W + 0.02, D + 0.02, 0.055, center=(0, -D * 0.5, 0.025), mat_idx=0, bevel=0.008)
    ak.bmesh_box(bm_l, 0.05, 0.025, 0.07, center=(0, -D - 0.015, -0.01), mat_idx=1)
    lid_obj = ak.create_obj("lid", bm_l, mats=mats, parent=trunk_obj,
                            location=(0, D * 0.5, H), sharp_deg=42.0)

    ak.finalize_and_place(trunk_obj, children=[lid_obj])
    objs = [trunk_obj, lid_obj]
    ak.unwrap_and_bake(objs, "trunk_metal_box", tex_size=512)
    ak.export_and_qa(objs, "trunk_metal_box.glb", budget_tris=1200, qa_views=True)


# ==============================================================================
# 10. mattress_rolled.glb (1,000 tris)
# ==============================================================================
def build_mattress_rolled():
    ak.reset_scene()
    mat_cloth = ak.mat_fabric("MAT_MattRoll_Cloth", (0.56, 0.50, 0.40), dirt_amt=0.50, weave_scale=46.0, roughness=0.92)
    mat_rope = ak.mat_fabric("MAT_MattRoll_Rope", (0.45, 0.35, 0.20), dirt_amt=0.45, weave_scale=75.0, roughness=0.95)
    mats = [mat_cloth, mat_rope]
    bm = bmesh.new()

    # Rolled thin mattress (~0.92m wide along X, diameter ~0.34m)
    L = 0.92
    # Slightly squashed horizontal roll + spiral inner end caps
    v_roll = ak.bmesh_cyl(bm, 0.165, 0.17, L, segs=20, center=(0, 0, 0.16), axis='X', mat_idx=0)
    for v in v_roll:
        # Organic uneven bulge & ground squash
        if v.co.z < 0.04:
            v.co.z = 0.005 + (v.co.z - 0.005) * 0.3
        v.co.z *= 0.92
        v.co.y *= 1.06

    # Spiral seam lip running along top-front edge
    ak.bmesh_box(bm, L - 0.02, 0.04, 0.035, center=(0, -0.15, 0.22),
                 rot=(math.radians(24), 0, 0), mat_idx=0, bevel=0.01)

    # Two rope ties cinched tightly around the roll (at x = -0.24 and x = +0.24)
    for rx in (-0.24, 0.24):
        pts = []
        for i in range(18):
            a = 2 * math.pi * i / 18.0
            pts.append((rx, math.cos(a) * 0.182, 0.15 + math.sin(a) * 0.155))
        ak.bmesh_tube(bm, pts, radius=0.010, segs=6, closed=True, mat_idx=1)
        # Knot & hanging ends
        ak.bmesh_sphere(bm, 0.022, 0.022, 0.022, segs=6, rings=5, center=(rx, -0.16, 0.24), mat_idx=1)
        ak.bmesh_tube(bm, [(rx, -0.16, 0.24), (rx + 0.04, -0.21, 0.15)], radius=0.007, segs=4, mat_idx=1)

    obj = ak.create_obj("mattress_rolled", bm, mats=mats, sharp_deg=45.0)
    ak.finalize_and_place(obj)
    ak.unwrap_and_bake([obj], "mattress_rolled", tex_size=512)
    ak.export_and_qa([obj], "mattress_rolled.glb", budget_tris=1000, qa_views=True)


BUILDERS = {
    "bed_charpai": build_bed_charpai,
    "bed_metal_mattress": build_bed_metal_mattress,
    "almirah_steel": build_almirah_steel,
    "table_wooden_kitchen": build_table_wooden_kitchen,
    "chair_plastic_white": build_chair_plastic_white,
    "chair_wooden": build_chair_wooden,
    "tv_crt_old": build_tv_crt_old,
    "ceiling_fan": build_ceiling_fan,
    "trunk_metal_box": build_trunk_metal_box,
    "mattress_rolled": build_mattress_rolled,
}


if __name__ == "__main__":
    only = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else None
    for name, fn in BUILDERS.items():
        if only is None or only == name:
            fn()
