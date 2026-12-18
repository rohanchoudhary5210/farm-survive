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
# 11. stove_gas_two_burner.glb (2,000 tris)
# ==============================================================================
def build_stove_gas_two_burner():
    ak.reset_scene()
    mat_steel = ak.mat_rusted_metal("MAT_Stove_Steel", (0.48, 0.50, 0.52),
                                    (0.28, 0.11, 0.04), rust_amt=0.35, bare_metallic=0.82, roughness=0.36)
    mat_iron = ak.mat_rusted_metal("MAT_Stove_Grate", (0.12, 0.12, 0.13),
                                   (0.25, 0.09, 0.03), rust_amt=0.55, bare_metallic=0.55)
    mat_brass = ak.mat_rusted_metal("MAT_Stove_Burner", (0.46, 0.34, 0.14),
                                    (0.22, 0.14, 0.06), rust_amt=0.35, bare_metallic=0.78)
    mat_rubber = ak.mat_rubber("MAT_Stove_Hose", (0.12, 0.06, 0.05), mud_amt=0.1, roughness=0.86)
    mats = [mat_steel, mat_iron, mat_brass, mat_rubber]
    bm = bmesh.new()

    # Body (0.64 x 0.34 x 0.10 m)
    ak.bmesh_box(bm, 0.64, 0.34, 0.075, center=(0, 0, 0.065), mat_idx=0, bevel=0.008)
    # 4 rubber feet
    for sx in (-0.28, 0.28):
        for sy in (-0.13, 0.13):
            ak.bmesh_cyl(bm, 0.018, 0.022, 0.03, segs=8, center=(sx, sy, 0.015), mat_idx=3)
    # Drip trays + brass burners + cast-iron pan support grates (left & right)
    for bx in (-0.17, 0.17):
        ak.bmesh_cyl(bm, 0.095, 0.085, 0.012, segs=16, center=(bx, 0.01, 0.102), mat_idx=0)
        ak.bmesh_cyl(bm, 0.042, 0.048, 0.022, segs=14, center=(bx, 0.01, 0.115), mat_idx=2)
        # 4-prong iron pan grate
        for ai in range(4):
            a = math.radians(45 + 90 * ai)
            ak.bmesh_box(bm, 0.012, 0.12, 0.022,
                         center=(bx + math.cos(a) * 0.065, 0.01 + math.sin(a) * 0.065, 0.122),
                         rot=(0, 0, a + math.pi * 0.5), mat_idx=1)
        # Front control knob (-Y)
        ak.bmesh_cyl(bm, 0.022, 0.020, 0.024, segs=10, center=(bx, -0.18, 0.065), axis='Y', mat_idx=1)

    # Rubber gas inlet pipe curling out rear-right (+X, +Y)
    ak.bmesh_tube(bm, [
        (0.32, 0.08, 0.065),
        (0.42, 0.12, 0.06),
        (0.48, 0.24, 0.03),
        (0.42, 0.36, 0.015),
        (0.28, 0.42, 0.015),
    ], radius=0.010, segs=6, mat_idx=3)

    obj = ak.create_obj("stove_gas_two_burner", bm, mats=mats, sharp_deg=42.0)
    ak.finalize_and_place(obj)
    ak.unwrap_and_bake([obj], "stove_gas_two_burner", tex_size=512)
    ak.export_and_qa([obj], "stove_gas_two_burner.glb", budget_tris=2000, qa_views=True)


# ==============================================================================
# 12. gas_cylinder_red.glb (1,500 tris)
# ==============================================================================
def build_gas_cylinder_red():
    ak.reset_scene()
    mat_red = ak.mat_weathered_paint(
        "MAT_Cylinder_Red", base_rgb=(0.56, 0.065, 0.045), fade_rgb=(0.64, 0.18, 0.12),
        rust_amt=0.35, mud_amt=0.35, mud_z=0.18, dust_amt=0.35, roughness=0.45
    )
    mat_brass = ak.mat_rusted_metal("MAT_Cylinder_Valve", (0.58, 0.45, 0.16),
                                    (0.24, 0.16, 0.06), rust_amt=0.25, bare_metallic=0.88)
    mats = [mat_red, mat_brass]
    bm = bmesh.new()

    # Standard domestic 14.2kg Indian LPG cylinder (~0.315m dia, 0.62m tall)
    r = 0.158
    prof = [
        (0.0, 0.035), (r * 0.72, 0.04), (r * 0.96, 0.09), (r, 0.14),
        (r, 0.40), (r * 0.95, 0.46), (r * 0.70, 0.50), (0.045, 0.515), (0.0, 0.515),
    ]
    ak.bmesh_lathe(bm, prof, segs=22, center=(0, 0, 0), mat_idx=0)
    # Foot ring skirt
    ak.bmesh_lathe(bm, [
        (0.11, 0.0), (0.125, 0.0), (0.125, 0.05), (0.11, 0.05)
    ], segs=18, center=(0, 0, 0), mat_idx=0)
    # Top protective collar ring (open hollow loop, not capped!) + 3 vertical stays
    ak.bmesh_lathe(bm, [
        (0.095, 0.59), (0.110, 0.59), (0.110, 0.625), (0.095, 0.625), (0.095, 0.59)
    ], segs=18, center=(0, 0, 0), mat_idx=0, close_caps=False)
    for i in range(3):
        a = 2 * math.pi * i / 3.0
        ak.bmesh_box(bm, 0.028, 0.014, 0.11,
                     center=(math.cos(a) * 0.10, math.sin(a) * 0.10, 0.545),
                     rot=(0, 0, a), mat_idx=0)
    # Brass valve stem
    ak.bmesh_cyl(bm, 0.020, 0.018, 0.07, segs=10, center=(0, 0, 0.55), mat_idx=1)

    obj = ak.create_obj("gas_cylinder_red", bm, mats=mats, sharp_deg=42.0)
    ak.finalize_and_place(obj)
    ak.unwrap_and_bake([obj], "gas_cylinder_red", tex_size=512)
    ak.export_and_qa([obj], "gas_cylinder_red.glb", budget_tris=1500, qa_views=True)


# ==============================================================================
# 13. matka_clay_pot.glb (800 tris)
# ==============================================================================
def build_matka_clay_pot():
    ak.reset_scene()
    mat_clay = ak.mat_clay("MAT_Matka_Terracotta", (0.50, 0.21, 0.12), wet_amt=0.35, roughness=0.84)
    mats = [mat_clay]
    bm = bmesh.new()

    # Round earthen clay pot with flared rim (one chipped notch on rim!)
    prof = [
        (0.0, 0.0), (0.08, 0.005), (0.15, 0.06), (0.19, 0.15),
        (0.185, 0.23), (0.13, 0.30), (0.075, 0.34), (0.095, 0.375),
        (0.082, 0.375), (0.062, 0.335), (0.115, 0.28), (0.165, 0.21), (0.0, 0.03),
    ]
    verts = ak.bmesh_lathe(bm, prof, segs=22, center=(0, 0, 0), mat_idx=0, close_caps=False)
    # Create chipped rim notch on front-right rim
    for v in verts:
        if v.co.z > 0.345 and v.co.x > 0.03 and v.co.y < -0.02:
            v.co.z -= 0.032
            v.co.x *= 0.92

    obj = ak.create_obj("matka_clay_pot", bm, mats=mats, sharp_deg=45.0)
    ak.finalize_and_place(obj)
    ak.unwrap_and_bake([obj], "matka_clay_pot", tex_size=512)
    ak.export_and_qa([obj], "matka_clay_pot.glb", budget_tris=800, qa_views=True)


# ==============================================================================
# 14. steel_utensils_set.glb (4,000 tris total, separate objects)
# ==============================================================================
def build_steel_utensils_set():
    ak.reset_scene()
    mat_steel = ak.mat_rusted_metal("MAT_Utensil_Steel", (0.58, 0.59, 0.61),
                                    (0.24, 0.10, 0.04), rust_amt=0.18, bare_metallic=0.90, roughness=0.30)
    mat_galv = ak.mat_rusted_metal("MAT_Utensil_Bucket", (0.42, 0.44, 0.46),
                                   (0.28, 0.10, 0.035), rust_amt=0.35, bare_metallic=0.78, roughness=0.42)
    mat_handle = ak.mat_plastic("MAT_Utensil_Handle", (0.06, 0.06, 0.065), dirt_amt=0.30, roughness=0.55)
    mats = [mat_steel, mat_galv, mat_handle]

    objs = []

    # 1) Pressure Cooker (center-left)
    bm1 = bmesh.new()
    ak.bmesh_lathe(bm1, [
        (0.0, 0.0), (0.095, 0.0), (0.115, 0.02), (0.115, 0.15),
        (0.105, 0.165), (0.118, 0.172), (0.118, 0.185), (0.08, 0.195), (0.0, 0.195),
    ], segs=18, mat_idx=0)
    ak.bmesh_cyl(bm1, 0.016, 0.012, 0.035, segs=10, center=(0, 0, 0.21), mat_idx=0)  # whistle weight
    ak.bmesh_box(bm1, 0.03, 0.14, 0.025, center=(0, 0.16, 0.15), mat_idx=2)         # long handle
    ak.bmesh_box(bm1, 0.03, 0.13, 0.020, center=(0, 0.155, 0.182), mat_idx=2)
    o_cooker = ak.create_obj("pressure_cooker", bm1, mats=mats, location=(-0.25, -0.10, 0.0))
    objs.append(o_cooker)

    # 2) Large Cooking Pot (handi/patila)
    bm2 = bmesh.new()
    ak.bmesh_lathe(bm2, [
        (0.0, 0.0), (0.095, 0.0), (0.115, 0.03), (0.115, 0.15), (0.130, 0.16),
        (0.112, 0.16), (0.108, 0.02), (0.0, 0.015),
    ], segs=18, mat_idx=0, close_caps=False)
    o_pot1 = ak.create_obj("pot_large", bm2, mats=mats, location=(0.06, -0.15, 0.0))
    objs.append(o_pot1)

    # 3) Small Cooking Pot
    bm3 = bmesh.new()
    ak.bmesh_lathe(bm3, [
        (0.0, 0.0), (0.072, 0.0), (0.088, 0.025), (0.088, 0.10), (0.098, 0.108),
        (0.084, 0.108), (0.082, 0.015), (0.0, 0.012),
    ], segs=16, mat_idx=0, close_caps=False)
    o_pot2 = ak.create_obj("pot_small", bm3, mats=mats, location=(0.08, 0.14, 0.0))
    objs.append(o_pot2)

    # 4) Galvanized Steel Bucket (balti) with bail handle
    bm4 = bmesh.new()
    ak.bmesh_lathe(bm4, [
        (0.0, 0.0), (0.105, 0.0), (0.145, 0.27), (0.155, 0.28),
        (0.142, 0.28), (0.100, 0.015), (0.0, 0.012),
    ], segs=18, mat_idx=1, close_caps=False)
    bail_pts = [(0.148 * math.cos(a), 0.0, 0.27 + 0.16 * math.sin(a))
                for a in [math.pi * i / 10.0 for i in range(11)]]
    ak.bmesh_tube(bm4, bail_pts, radius=0.005, segs=5, mat_idx=1)
    o_bucket = ak.create_obj("bucket_steel", bm4, mats=mats, location=(0.35, 0.02, 0.0))
    objs.append(o_bucket)

    # 5) Stack of 3 Steel Plates (thalis)
    bm5 = bmesh.new()
    for pi in range(3):
        pz = pi * 0.014
        ak.bmesh_lathe(bm5, [
            (0.0, pz), (0.115, pz), (0.140, pz + 0.022), (0.135, pz + 0.024),
            (0.110, pz + 0.005), (0.0, pz + 0.005),
        ], segs=18, mat_idx=0, close_caps=False)
    o_plates = ak.create_obj("plates_stack", bm5, mats=mats, location=(-0.22, 0.20, 0.0))
    objs.append(o_plates)

    # Clean transforms on all 5 objects
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    ak.unwrap_and_bake(objs, "steel_utensils_set", tex_size=1024)
    ak.export_and_qa(objs, "steel_utensils_set.glb", budget_tris=4000, qa_views=True)


# ==============================================================================
# 15. sack_grain.glb (1,000 tris)
# ==============================================================================
def build_sack_grain():
    ak.reset_scene()
    mat_jute = ak.mat_fabric("MAT_Sack_Jute", (0.44, 0.35, 0.21), dirt_amt=0.45, weave_scale=42.0, roughness=0.94)
    mat_grain = ak.mat_fabric("MAT_Sack_Grain", (0.68, 0.56, 0.30), dirt_amt=0.20, weave_scale=80.0, roughness=0.90)
    mats = [mat_jute, mat_grain]
    bm = bmesh.new()

    # Slumped half-full jute sack standing & leaning slightly (-Y/side)
    # Profile pinched/folded around z = 0.42
    v_sack = ak.bmesh_sphere(bm, 0.25, 0.21, 0.30, segs=16, rings=12,
                             center=(0, 0, 0.24), mat_idx=0, noise_amp=0.06, seed=71)
    for v in v_sack:
        # Flatten bottom to sit squarely on ground and slump top forward
        if v.co.z < 0.04:
            v.co.z = 0.0
        if v.co.z > 0.34:
            t = (v.co.z - 0.34) / 0.20
            v.co.y -= 0.06 * t
            v.co.x *= 1.0 - 0.20 * t
            v.co.y *= 1.0 - 0.15 * t
    # Rolled open top cuff & wheat grain mound inside!
    ak.bmesh_lathe(bm, [
        (0.14, 0.42), (0.19, 0.44), (0.20, 0.49), (0.16, 0.50), (0.13, 0.46)
    ], segs=16, center=(0, -0.05, 0), mat_idx=0, close_caps=False)
    ak.bmesh_sphere(bm, 0.14, 0.13, 0.05, segs=12, rings=6, center=(0, -0.05, 0.45),
                    mat_idx=1, noise_amp=0.08, seed=72)

    obj = ak.create_obj("sack_grain", bm, mats=mats, sharp_deg=45.0)
    ak.finalize_and_place(obj)
    ak.unwrap_and_bake([obj], "sack_grain", tex_size=512)
    ak.export_and_qa([obj], "sack_grain.glb", budget_tris=1000, qa_views=True)


# ==============================================================================
# 16. clothes_pile.glb (1,500 tris)
# ==============================================================================
def build_clothes_pile():
    ak.reset_scene()
    mat_c1 = ak.mat_fabric("MAT_Clothes_Blue", (0.16, 0.24, 0.34), dirt_amt=0.48, weave_scale=60.0, roughness=0.90)
    mat_c2 = ak.mat_fabric("MAT_Clothes_Kurta", (0.58, 0.52, 0.42), dirt_amt=0.50, weave_scale=60.0, roughness=0.92)
    mat_c3 = ak.mat_fabric("MAT_Clothes_Red", (0.42, 0.14, 0.12), dirt_amt=0.45, weave_scale=60.0, roughness=0.90)
    mats = [mat_c1, mat_c2, mat_c3]
    bm = bmesh.new()

    # Layered crumpled cloth mounds & folded sleeve/pant limbs
    def mound_fn(seed, h):
        def fn(u, v, vx, vy):
            r2 = ((u - 0.5) * 2) ** 2 + ((v - 0.5) * 2) ** 2
            dome = max(0.0, 1.0 - r2) * h
            folds = 0.025 * math.sin(u * 14.0 + seed) * math.cos(v * 11.0 - seed)
            return max(0.0, dome + folds)
        return fn

    ak.bmesh_grid_sheet(bm, 10, 10, 0.65, 0.58, mound_fn(1.0, 0.12), center=(0, 0, 0.01),
                        mat_idx=0, thickness=0.012)
    ak.bmesh_grid_sheet(bm, 10, 10, 0.50, 0.44, mound_fn(2.5, 0.14), center=(-0.05, 0.04, 0.04),
                        rot=(0.06, -0.04, 0.6), mat_idx=1, thickness=0.012)
    ak.bmesh_grid_sheet(bm, 8, 8, 0.36, 0.32, mound_fn(4.1, 0.10), center=(0.08, -0.05, 0.08),
                        rot=(-0.05, 0.08, -0.9), mat_idx=2, thickness=0.012)

    obj = ak.create_obj("clothes_pile", bm, mats=mats, sharp_deg=45.0)
    ak.finalize_and_place(obj)
    ak.unwrap_and_bake([obj], "clothes_pile", tex_size=512)
    ak.export_and_qa([obj], "clothes_pile.glb", budget_tris=1500, qa_views=True)


# ==============================================================================
# 17. shoes_pair.glb (600 tris)
# ==============================================================================
def build_shoes_pair():
    ak.reset_scene()
    mat_sole = ak.mat_rubber("MAT_Sandal_Sole", (0.12, 0.11, 0.10), mud_amt=0.55, z_mud=0.03)
    mat_strap = ak.mat_fabric("MAT_Sandal_Strap", (0.24, 0.14, 0.08), dirt_amt=0.45, weave_scale=45.0, roughness=0.82)
    mats = [mat_sole, mat_strap]
    bm = bmesh.new()

    for sx, sy, rz, tilt in [(-0.08, -0.02, 0.18, 0.0), (0.09, 0.04, -0.35, 0.12)]:
        # Contoured sandal sole (~0.26 x 0.10 x 0.018 m) without bevel vertex invalidation
        v_s, _ = ak.bmesh_loft(bm, [
            [(-0.046, -0.125, 0.0), (0.046, -0.125, 0.0), (0.046, -0.125, 0.018), (-0.046, -0.125, 0.018)],
            [(-0.050, -0.020, 0.0), (0.050, -0.020, 0.0), (0.050, -0.020, 0.018), (-0.050, -0.020, 0.018)],
            [(-0.040,  0.125, 0.0), (0.040,  0.125, 0.0), (0.040,  0.125, 0.020), (-0.040,  0.125, 0.020)],
        ], closed=True, cap_ends=True, mat_idx=0)
        # Cross sandal straps
        v_st = ak.bmesh_tube(bm, [(-0.048, -0.04, 0.015), (0.0, -0.04, 0.052), (0.048, -0.04, 0.015)],
                             radius=0.008, segs=5, mat_idx=1)
        v_st2 = ak.bmesh_tube(bm, [(-0.044, 0.02, 0.015), (0.0, 0.02, 0.050), (0.044, 0.02, 0.015)],
                              radius=0.007, segs=5, mat_idx=1)
        M = Matrix.Translation((sx, sy, 0.0)) @ Euler((0, tilt, rz), 'XYZ').to_matrix().to_4x4()
        bmesh.ops.transform(bm, matrix=M, verts=v_s + v_st + v_st2)

    obj = ak.create_obj("shoes_pair", bm, mats=mats, sharp_deg=42.0)
    ak.finalize_and_place(obj)
    ak.unwrap_and_bake([obj], "shoes_pair", tex_size=512)
    ak.export_and_qa([obj], "shoes_pair.glb", budget_tris=600, qa_views=True)


# ==============================================================================
# 18. photo_frame_wall.glb (200 tris)
# ==============================================================================
def make_family_photo_tex(out_path):
    c = ak.Canvas2D(256, 320, bg=(0.56, 0.49, 0.38, 1.0))
    # Blurred sepia family silhouettes (made-up figures, soft circles/ovals)
    c.rect(12, 12, 244, 308, (0.62, 0.56, 0.44, 1.0))
    for cx, cy, r_h, body_c in [
        (82, 195, 22, (0.18, 0.14, 0.12, 0.9)),
        (174, 185, 20, (0.34, 0.18, 0.16, 0.9)),
        (128, 145, 16, (0.24, 0.28, 0.22, 0.9)),
    ]:
        c.circle(cx, cy - 55, r_h * 1.4, body_c, soft=12.0)
        c.circle(cx, cy, r_h, (0.38, 0.26, 0.19, 0.9), soft=8.0)
    # Cracked glass diagonal lines across photo
    c.line(20, 290, 145, 165, 2.2, (0.85, 0.85, 0.82, 0.92))
    c.line(145, 165, 240, 210, 1.8, (0.85, 0.85, 0.82, 0.9))
    c.line(145, 165, 110, 25, 1.8, (0.82, 0.82, 0.80, 0.9))
    c.line(145, 165, 225, 65, 1.5, (0.80, 0.80, 0.78, 0.85))
    c.add_noise(amp=0.05, seed=31)
    c.save_image(out_path, is_png=False)


def build_photo_frame_wall():
    ak.reset_scene()
    tex_p = os.path.join(ak.TEX_DIR, "_tmp_family_photo.jpg")
    make_family_photo_tex(tex_p)
    mat_wood = ak.mat_wood("MAT_Photo_Frame", (0.24, 0.13, 0.06), (0.14, 0.075, 0.035), dirt=0.35)
    mat_pic = ak.mat_image_pbr("MAT_Photo_Pic", tex_p, roughness=0.28, bump_strength=0.35, dirt_amt=0.30)
    mats = [mat_wood, mat_pic]
    bm = bmesh.new()

    W, H = 0.34, 0.42
    # 4 frame bars
    ak.bmesh_box(bm, W, 0.028, 0.035, center=(0, 0, H - 0.0175), mat_idx=0)
    ak.bmesh_box(bm, W, 0.028, 0.035, center=(0, 0, 0.0175), mat_idx=0)
    ak.bmesh_box(bm, 0.035, 0.028, H - 0.07, center=(-W * 0.5 + 0.0175, 0, H * 0.5), mat_idx=0)
    ak.bmesh_box(bm, 0.035, 0.028, H - 0.07, center=(W * 0.5 - 0.0175, 0, H * 0.5), mat_idx=0)
    # Backing board & front picture pane facing -Y
    ak.bmesh_box(bm, W - 0.05, 0.010, H - 0.05, center=(0, 0.005, H * 0.5), mat_idx=0)
    pv = ak.bmesh_box(bm, W - 0.065, 0.004, H - 0.065, center=(0, -0.003, H * 0.5), mat_idx=1)
    pfaces = list({f for v in pv for f in v.link_faces})
    ak.bmesh_set_uv_planar(bm, pfaces, u_axis='X', v_axis='Z', uv_name="UV_Source")

    obj = ak.create_obj("photo_frame_wall", bm, mats=mats, sharp_deg=42.0)
    ak.finalize_and_place(obj)
    ak.unwrap_and_bake([obj], "photo_frame_wall", tex_size=512)
    ak.export_and_qa([obj], "photo_frame_wall.glb", budget_tris=200, qa_views=True)


# ==============================================================================
# 19. calendar_wall.glb (200 tris)
# ==============================================================================
def make_calendar_tex(out_path):
    c = ak.Canvas2D(256, 384, bg=(0.82, 0.78, 0.68, 1.0))
    # Top decorative village/scenery band
    c.rect(14, 240, 242, 368, (0.68, 0.24, 0.16, 1.0))
    c.text("OCT 2026", 46, 330, 4, (0.90, 0.86, 0.74, 1.0), spacing=2)
    # Calendar date grid lines
    for gx in range(8):
        x = 18 + gx * 31
        c.line(x, 22, x, 226, 1.5, (0.25, 0.24, 0.22, 0.9))
    for gy in range(7):
        y = 22 + gy * 34
        c.line(18, y, 235, y, 1.5, (0.25, 0.24, 0.22, 0.9))
    # Red Sunday column
    for gy in range(5):
        c.rect(24, 28 + gy * 34, 42, 48 + gy * 34, (0.65, 0.15, 0.12, 0.85))
    c.add_noise(amp=0.04, seed=44)
    c.save_image(out_path, is_png=False)


def build_calendar_wall():
    ak.reset_scene()
    cal_tex = os.path.join(ak.TEX_DIR, "_tmp_calendar.jpg")
    make_calendar_tex(cal_tex)
    mat_cal = ak.mat_image_pbr("MAT_Calendar_Paper", cal_tex, roughness=0.86, bump_strength=0.18, dirt_amt=0.35)
    mat_clip = ak.mat_rusted_metal("MAT_Calendar_Strip", (0.36, 0.36, 0.38), (0.28, 0.10, 0.03), 0.55, 0.65)
    mats = [mat_cal, mat_clip]
    bm = bmesh.new()

    # Paper sheet (0.30 x 0.44m) standing upright facing -Y, bottom-right corner curled forward!
    def curl_y(u, v, vx, vy):
        # Curled bottom-right corner (u > 0.55, v < 0.45)
        d = max(0.0, (u - 0.50)) * max(0.0, (0.45 - v))
        return -0.22 * (d ** 1.2)

    cv = ak.bmesh_grid_sheet(bm, nx=5, ny=6, sx=0.30, sy=0.44, z_fn=curl_y,
                             center=(0, 0, 0.22), rot=(math.radians(90), 0, 0),
                             mat_idx=0, thickness=0.002)
    cfaces = list({f for v in cv for f in v.link_faces})
    ak.bmesh_set_uv_planar(bm, cfaces, u_axis='X', v_axis='Z', uv_name="UV_Source")
    # Top metal binding strip
    ak.bmesh_box(bm, 0.31, 0.012, 0.018, center=(0, 0, 0.445), mat_idx=1)

    obj = ak.create_obj("calendar_wall", bm, mats=mats, sharp_deg=45.0)
    ak.finalize_and_place(obj)
    ak.unwrap_and_bake([obj], "calendar_wall", tex_size=512)
    ak.export_and_qa([obj], "calendar_wall.glb", budget_tris=200, qa_views=True)


BUILDERS = {
    "stove_gas_two_burner": build_stove_gas_two_burner,
    "gas_cylinder_red": build_gas_cylinder_red,
    "matka_clay_pot": build_matka_clay_pot,
    "steel_utensils_set": build_steel_utensils_set,
    "sack_grain": build_sack_grain,
    "clothes_pile": build_clothes_pile,
    "shoes_pair": build_shoes_pair,
    "photo_frame_wall": build_photo_frame_wall,
    "calendar_wall": build_calendar_wall,
}


if __name__ == "__main__":
    only = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else None
    for name, fn in BUILDERS.items():
        if only is None or only == name:
            fn()
