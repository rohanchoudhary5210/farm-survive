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
# 1. water_bottle_plastic.glb (400 tris)
# ==============================================================================
def make_bottle_label(out_path):
    c = ak.Canvas2D(256, 128, bg=(0.14, 0.38, 0.62, 1.0))
    c.rect(0, 0, 256, 22, (0.85, 0.86, 0.88, 1.0))
    c.rect(0, 106, 256, 128, (0.85, 0.86, 0.88, 1.0))
    c.text("NEER PURE", 28, 78, 4, (0.95, 0.96, 0.98, 1.0), spacing=2)
    c.text("1 LITRE", 54, 42, 3, (0.75, 0.88, 0.96, 1.0), spacing=2)
    # Torn jagged right corner smudge
    c.rect(190, 0, 256, 75, (0.52, 0.56, 0.54, 1.0))
    c.add_noise(amp=0.05, seed=9)
    c.save_image(out_path, is_png=False)


def build_water_bottle_plastic():
    ak.reset_scene()
    lbl_tex = os.path.join(ak.TEX_DIR, "_tmp_bottle_lbl.jpg")
    make_bottle_label(lbl_tex)

    mat_pet = ak.mat_glass("MAT_Bottle_PET", (0.68, 0.78, 0.80), alpha=0.52)
    mat_water = ak.mat_glass("MAT_Bottle_Water", (0.25, 0.45, 0.52), alpha=0.65)
    mat_cap = ak.mat_plastic("MAT_Bottle_Cap", (0.10, 0.34, 0.62), dirt_amt=0.30, roughness=0.45)
    mat_lbl = ak.mat_image_pbr("MAT_Bottle_Label", lbl_tex, roughness=0.72, bump_strength=0.15, dirt_amt=0.35)
    mats = [mat_pet, mat_water, mat_cap, mat_lbl]

    bm = bmesh.new()
    # Bottle outer shell (height 0.27m, r=0.041m)
    ak.bmesh_lathe(bm, [
        (0.0, 0.0), (0.038, 0.0), (0.042, 0.015), (0.041, 0.16),
        (0.036, 0.195), (0.016, 0.235), (0.016, 0.258), (0.0, 0.258),
    ], segs=14, mat_idx=0)
    # Cap
    ak.bmesh_cyl(bm, 0.018, 0.018, 0.022, segs=12, center=(0, 0, 0.262), mat_idx=2)
    # Half-full water inside (z = 0.008 .. 0.13)
    ak.bmesh_cyl(bm, 0.037, 0.037, 0.12, segs=12, center=(0, 0, 0.068), mat_idx=1)
    # Torn label band wrapping front 240 deg (clean cylindrical UV!)
    r_l = 0.0425
    rings = []
    n_arc = 10
    for i in range(n_arc):
        a = math.radians(-200 + 235 * i / (n_arc - 1))
        z_top = 0.145 - (0.035 if i > 6 else 0.0)
        rings.append([
            (r_l * math.cos(a), r_l * math.sin(a), 0.075),
            (r_l * math.cos(a), r_l * math.sin(a), z_top),
        ])
    _, lfaces = ak.bmesh_loft(bm, rings, closed=False, mat_idx=3)
    uv_l = bm.loops.layers.uv.new("UV_Source")
    for fi, f in enumerate(lfaces):
        for l in f.loops:
            ang = math.atan2(l.vert.co.y, l.vert.co.x)
            # Map front -Y (-pi/2) to u=0.5 cleanly
            u = ((math.degrees(ang) + 200.0) % 360.0) / 235.0
            v = (l.vert.co.z - 0.075) / 0.070
            l[uv_l].uv = (max(0.0, min(1.0, u)), max(0.0, min(1.0, v)))

    obj = ak.create_obj("water_bottle_plastic", bm, mats=mats, sharp_deg=45.0)
    ak.finalize_and_place(obj)
    ak.unwrap_and_bake([obj], "water_bottle_plastic", tex_size=512)
    ak.export_and_qa([obj], "water_bottle_plastic.glb", budget_tris=400, qa_views=True)


# ==============================================================================
# 2. food_tin_can.glb (300 tris)
# ==============================================================================
def make_tin_label(out_path):
    c = ak.Canvas2D(256, 128, bg=(0.68, 0.24, 0.14, 1.0))
    c.rect(0, 14, 256, 114, (0.76, 0.62, 0.26, 1.0))
    c.rect(0, 42, 256, 98, (0.62, 0.16, 0.12, 1.0))
    c.text("MASALA", 48, 86, 4, (0.94, 0.88, 0.68, 1.0), spacing=2)
    c.text("BEANS", 58, 56, 4, (0.94, 0.88, 0.68, 1.0), spacing=2)
    c.add_noise(amp=0.06, seed=13)
    c.save_image(out_path, is_png=False)


def build_food_tin_can():
    ak.reset_scene()
    lbl_tex = os.path.join(ak.TEX_DIR, "_tmp_tin_lbl.jpg")
    make_tin_label(lbl_tex)
    mat_tin = ak.mat_rusted_metal("MAT_Tin_Metal", (0.50, 0.51, 0.52), (0.28, 0.11, 0.04), 0.38, 0.85)
    mat_lbl = ak.mat_image_pbr("MAT_Tin_Label", lbl_tex, roughness=0.72, bump_strength=0.15, dirt_amt=0.35)
    mats = [mat_tin, mat_lbl]

    bm = bmesh.new()
    # Cylindrical can (r=0.038, h=0.105) with rim rings & dent
    verts = ak.bmesh_lathe(bm, [
        (0.0, 0.0), (0.039, 0.0), (0.040, 0.008), (0.038, 0.012),
        (0.038, 0.093), (0.040, 0.097), (0.039, 0.105), (0.0, 0.105),
    ], segs=16, mat_idx=0)
    # Dent inward on front-left side
    for v in verts:
        if 0.025 < v.co.z < 0.080 and v.co.y < -0.015 and v.co.x < 0.01:
            v.co.x *= 0.82
            v.co.y *= 0.78
    # Label wrap cylinder faces matching 16-seg body with 1.5mm clearance & peeling gap
    r_l = 0.0398
    rings = []
    u_coords = []
    for i in range(15):
        a = 2 * math.pi * i / 16.0 - math.pi * 0.5
        d_x = 0.85 if -2.4 < a < -1.2 else 1.0
        d_y = 0.82 if -2.4 < a < -1.2 else 1.0
        peel = 1.04 if i == 14 else 1.0
        px = r_l * math.cos(a) * d_x * peel
        py = r_l * math.sin(a) * d_y * peel
        px_top = r_l * math.cos(a) * d_x * (1.12 if i == 14 else 1.0)
        py_top = r_l * math.sin(a) * d_y * (1.12 if i == 14 else 1.0)
        rings.append([(px, py, 0.015), (px_top, py_top, 0.090)])
        u_coords.append(i / 14.0)
    _, lfaces = ak.bmesh_loft(bm, rings, closed=False, mat_idx=1)
    uv_l = bm.loops.layers.uv.new("UV_Source")
    for fi, f in enumerate(lfaces):
        u0, u1 = u_coords[fi], u_coords[fi + 1]
        ang0 = 2 * math.pi * fi / 16.0 - math.pi * 0.5
        ang1 = 2 * math.pi * (fi + 1) / 16.0 - math.pi * 0.5
        for l in f.loops:
            v = (l.vert.co.z - 0.015) / 0.075
            ang_l = math.atan2(l.vert.co.y, l.vert.co.x)
            d0 = abs((ang_l - ang0 + math.pi) % (2 * math.pi) - math.pi)
            d1 = abs((ang_l - ang1 + math.pi) % (2 * math.pi) - math.pi)
            u = u0 if d0 <= d1 else u1
            l[uv_l].uv = (u, max(0.0, min(1.0, v)))

    obj = ak.create_obj("food_tin_can", bm, mats=mats, sharp_deg=45.0)
    ak.finalize_and_place(obj)
    ak.unwrap_and_bake([obj], "food_tin_can", tex_size=512)
    ak.export_and_qa([obj], "food_tin_can.glb", budget_tris=300, qa_views=True)


# ==============================================================================
# 3. biscuit_packet.glb (200 tris)
# ==============================================================================
def make_biscuit_tex(out_path):
    c = ak.Canvas2D(256, 128, bg=(0.82, 0.58, 0.14, 1.0))
    c.rect(12, 12, 244, 116, (0.68, 0.14, 0.10, 1.0))
    c.rect(20, 20, 236, 108, (0.85, 0.65, 0.18, 1.0))
    c.text("KISAN", 52, 92, 5, (0.55, 0.10, 0.08, 1.0), spacing=2)
    c.text("GLUCOSE", 40, 44, 4, (0.18, 0.12, 0.08, 1.0), spacing=2)
    c.add_noise(amp=0.05, seed=21)
    c.save_image(out_path, is_png=False)


def build_biscuit_packet():
    ak.reset_scene()
    b_tex = os.path.join(ak.TEX_DIR, "_tmp_biscuit.jpg")
    make_biscuit_tex(b_tex)
    mat_wrap = ak.mat_image_pbr("MAT_Biscuit_Wrap", b_tex, roughness=0.45, bump_strength=0.18, dirt_amt=0.35)
    mat_bis = ak.mat_fabric("MAT_Biscuit_Inner", (0.62, 0.44, 0.22), dirt_amt=0.2, weave_scale=80.0, roughness=0.88)
    mats = [mat_wrap, mat_bis]
    bm = bmesh.new()

    # Packet body (0.13 x 0.065 x 0.042 m), torn open on +X end showing a biscuit!
    v = ak.bmesh_box(bm, 0.12, 0.065, 0.042, center=(-0.01, 0, 0.021), mat_idx=0)
    faces = list({f for vt in v for f in vt.link_faces})
    ak.bmesh_set_uv_planar(bm, faces, u_axis='X', v_axis='Y', uv_name="UV_Source")
    # Crimp tail on left (-X)
    ak.bmesh_box(bm, 0.018, 0.068, 0.006, center=(-0.078, 0, 0.021), mat_idx=0)
    # Torn flared flaps on right (+X) & visible rectangular biscuit poking out
    ak.bmesh_box(bm, 0.022, 0.058, 0.004, center=(0.058, 0, 0.040),
                 rot=(0, math.radians(-28), 0), mat_idx=0)
    ak.bmesh_box(bm, 0.036, 0.048, 0.010, center=(0.060, 0, 0.012),
                 rot=(0, 0, math.radians(12)), mat_idx=1)

    obj = ak.create_obj("biscuit_packet", bm, mats=mats, sharp_deg=45.0)
    ak.finalize_and_place(obj)
    ak.unwrap_and_bake([obj], "biscuit_packet", tex_size=512)
    ak.export_and_qa([obj], "biscuit_packet.glb", budget_tris=200, qa_views=True)


# ==============================================================================
# 4. rice_bag_small.glb (500 tris)
# ==============================================================================
def make_rice_tex(out_path):
    c = ak.Canvas2D(256, 256, bg=(0.76, 0.72, 0.62, 1.0))
    c.rect(0, 175, 256, 200, (0.68, 0.14, 0.12, 1.0))
    c.rect(0, 56, 256, 78, (0.14, 0.45, 0.18, 1.0))
    c.text("5 KG RICE", 32, 152, 4, (0.16, 0.22, 0.14, 1.0), spacing=2)
    c.add_noise(amp=0.06, seed=33)
    c.save_image(out_path, is_png=False)


def build_rice_bag_small():
    ak.reset_scene()
    r_tex = os.path.join(ak.TEX_DIR, "_tmp_rice.jpg")
    make_rice_tex(r_tex)
    mat_bag = ak.mat_image_pbr("MAT_RiceBag_Cloth", r_tex, roughness=0.90, bump_strength=0.35, dirt_amt=0.45)
    mats = [mat_bag]
    bm = bmesh.new()

    # 5 kg cloth bag (0.26 x 0.16 x 0.34 m) slumped softly
    verts = ak.bmesh_sphere(bm, 0.14, 0.095, 0.18, segs=12, rings=8, center=(0, 0, 0.16),
                            mat_idx=0, noise_amp=0.05, seed=18)
    for v in verts:
        if v.co.z < 0.02:
            v.co.z = 0.0
        if v.co.z > 0.27:
            v.co.y *= 0.35
    # Stitched top seam flange
    ak.bmesh_box(bm, 0.24, 0.022, 0.025, center=(0, 0, 0.335), mat_idx=0)
    faces = list(bm.faces)
    ak.bmesh_set_uv_planar(bm, faces, u_axis='X', v_axis='Z', uv_name="UV_Source")

    obj = ak.create_obj("rice_bag_small", bm, mats=mats, sharp_deg=45.0)
    ak.finalize_and_place(obj)
    ak.unwrap_and_bake([obj], "rice_bag_small", tex_size=512)
    ak.export_and_qa([obj], "rice_bag_small.glb", budget_tris=500, qa_views=True)


# ==============================================================================
# 5. first_aid_kit.glb (800 tris)
# ==============================================================================
def make_firstaid_tex(out_path):
    c = ak.Canvas2D(256, 256, bg=(0.68, 0.65, 0.58, 1.0))
    c.circle(128, 128, 72, (0.78, 0.76, 0.72, 1.0), soft=4.0)
    # Bold red cross
    c.rect(108, 72, 148, 184, (0.68, 0.08, 0.07, 1.0))
    c.rect(72, 108, 184, 148, (0.68, 0.08, 0.07, 1.0))
    c.add_noise(amp=0.05, seed=55)
    c.save_image(out_path, is_png=False)


def build_first_aid_kit():
    ak.reset_scene()
    fa_tex = os.path.join(ak.TEX_DIR, "_tmp_firstaid.jpg")
    make_firstaid_tex(fa_tex)
    mat_pouch = ak.mat_fabric("MAT_FirstAid_Cloth", (0.28, 0.34, 0.25), dirt_amt=0.45, weave_scale=55.0, roughness=0.88)
    mat_cross = ak.mat_image_pbr("MAT_FirstAid_Cross", fa_tex, roughness=0.85, bump_strength=0.25, dirt_amt=0.40)
    mat_zip = ak.mat_rusted_metal("MAT_FirstAid_Zip", (0.35, 0.35, 0.36), (0.26, 0.10, 0.03), 0.35, 0.78)
    mats = [mat_pouch, mat_cross, mat_zip]
    bm = bmesh.new()

    # Cloth pouch (0.24 x 0.16 x 0.09 m)
    ak.bmesh_box(bm, 0.24, 0.16, 0.085, center=(0, 0, 0.044), mat_idx=0, bevel=0.018, bevel_segs=2)
    # Top red cross patch
    pv = ak.bmesh_box(bm, 0.095, 0.095, 0.004, center=(0, 0, 0.087), mat_idx=1)
    pfaces = list({f for v in pv for f in v.link_faces})
    ak.bmesh_set_uv_planar(bm, pfaces, u_axis='X', v_axis='Y', uv_name="UV_Source")
    # Zipper seam ridge & pull tab + carry handle strap
    ak.bmesh_box(bm, 0.244, 0.164, 0.010, center=(0, 0, 0.056), mat_idx=2)
    ak.bmesh_tube(bm, [(-0.06, 0.08, 0.05), (-0.06, 0.11, 0.05), (0.06, 0.11, 0.05), (0.06, 0.08, 0.05)],
                  radius=0.008, segs=5, mat_idx=0)

    obj = ak.create_obj("first_aid_kit", bm, mats=mats, sharp_deg=45.0)
    ak.finalize_and_place(obj)
    ak.unwrap_and_bake([obj], "first_aid_kit", tex_size=512)
    ak.export_and_qa([obj], "first_aid_kit.glb", budget_tris=800, qa_views=True)


# ==============================================================================
# 6. torch_flashlight.glb (600 tris)
# ==============================================================================
def build_torch_flashlight():
    ak.reset_scene()
    mat_body = ak.mat_rusted_metal("MAT_Torch_Body", (0.14, 0.15, 0.16), (0.24, 0.09, 0.03), 0.30, 0.72)
    mat_switch = ak.mat_plastic("MAT_Torch_Switch", (0.58, 0.14, 0.10), dirt_amt=0.35, roughness=0.55)
    mat_lens = ak.mat_glass("MAT_Torch_Lens", (0.65, 0.68, 0.62), alpha=0.88)
    mats = [mat_body, mat_switch, mat_lens]
    bm = bmesh.new()

    # Lying along Y, front bezel facing -Y!
    ak.bmesh_lathe(bm, [
        (0.0, -0.12), (0.026, -0.12), (0.026, -0.095), (0.028, -0.095),
        (0.028, 0.045), (0.038, 0.075), (0.042, 0.115), (0.035, 0.120), (0.0, 0.120),
    ], segs=16, center=(0, 0, 0.042), axis='Y', mat_idx=0)
    # Front lens face (-Y) — wait: lathe along Y flips -Y/+Y depending on rotation!
    # Let's place lens at whichever end is flared (let's explicitly orient bezel toward -Y via rot=(pi,0,0))
    bmesh.ops.transform(bm, matrix=Matrix.Rotation(math.pi, 4, 'Z'), verts=list(bm.verts))
    ak.bmesh_cyl(bm, 0.033, 0.033, 0.008, segs=14, center=(0, -0.118, 0.042), axis='Y', mat_idx=2)
    ak.bmesh_box(bm, 0.016, 0.028, 0.010, center=(0, -0.035, 0.070), mat_idx=1)

    obj = ak.create_obj("torch_flashlight", bm, mats=mats, sharp_deg=42.0)
    ak.finalize_and_place(obj)
    ak.unwrap_and_bake([obj], "torch_flashlight", tex_size=512)
    ak.export_and_qa([obj], "torch_flashlight.glb", budget_tris=600, qa_views=True)


# ==============================================================================
# 7. radio_transistor.glb (1,000 tris)
# ==============================================================================
def make_radio_dial_tex(out_path):
    c = ak.Canvas2D(256, 96, bg=(0.18, 0.16, 0.12, 1.0))
    c.rect(8, 8, 248, 88, (0.78, 0.72, 0.56, 1.0))
    for i in range(18):
        x = 20 + i * 12
        h = 22 if i % 4 == 0 else 12
        c.line(x, 22, x, 22 + h, 1.8, (0.14, 0.13, 0.12, 1.0))
    c.line(148, 12, 148, 84, 3.0, (0.75, 0.14, 0.10, 1.0))
    c.add_noise(amp=0.04, seed=64)
    c.save_image(out_path, is_png=False)


def build_radio_transistor():
    ak.reset_scene()
    dial_tex = os.path.join(ak.TEX_DIR, "_tmp_radio_dial.jpg")
    make_radio_dial_tex(dial_tex)
    mat_case = ak.mat_plastic("MAT_Radio_Case", (0.16, 0.15, 0.14), dirt_amt=0.40, roughness=0.58)
    mat_grille = ak.mat_rusted_metal("MAT_Radio_Grille", (0.44, 0.42, 0.36), (0.28, 0.11, 0.04), 0.35, 0.78)
    mat_dial = ak.mat_image_pbr("MAT_Radio_Dial", dial_tex, roughness=0.35, bump_strength=0.1, dirt_amt=0.25)
    mats = [mat_case, mat_grille, mat_dial]
    bm = bmesh.new()

    # Body (0.24 x 0.075 x 0.15 m)
    ak.bmesh_box(bm, 0.24, 0.075, 0.145, center=(0, 0, 0.0725), mat_idx=0, bevel=0.006)
    # Speaker grille on front-left (-Y)
    ak.bmesh_box(bm, 0.12, 0.008, 0.105, center=(-0.045, -0.039, 0.072), mat_idx=1)
    # Tuning dial on front-right
    dv = ak.bmesh_box(bm, 0.075, 0.008, 0.040, center=(0.068, -0.039, 0.105), mat_idx=2)
    dfaces = list({f for v in dv for f in v.link_faces})
    ak.bmesh_set_uv_planar(bm, dfaces, u_axis='X', v_axis='Z', uv_name="UV_Source")
    # Knobs
    for kz in (0.045, 0.070):
        ak.bmesh_cyl(bm, 0.012, 0.011, 0.016, segs=10, center=(0.068, -0.044, kz), axis='Y', mat_idx=1)
    # Carry handle + telescopic chrome antenna
    ak.bmesh_tube(bm, [(-0.08, 0, 0.145), (-0.08, 0, 0.195), (0.08, 0, 0.195), (0.08, 0, 0.145)],
                  radius=0.007, segs=5, mat_idx=0)
    ak.bmesh_tube(bm, [(0.095, 0.025, 0.145), (0.14, 0.035, 0.42)], radius=0.004, segs=5, mat_idx=1)

    obj = ak.create_obj("radio_transistor", bm, mats=mats, sharp_deg=42.0)
    ak.finalize_and_place(obj)
    ak.unwrap_and_bake([obj], "radio_transistor", tex_size=512)
    ak.export_and_qa([obj], "radio_transistor.glb", budget_tris=1000, qa_views=True)


# ==============================================================================
# 8. backpack_worn.glb (2,000 tris)
# ==============================================================================
def build_backpack_worn():
    ak.reset_scene()
    mat_pack = ak.mat_fabric("MAT_Backpack_Cloth", (0.18, 0.23, 0.28), dirt_amt=0.52, weave_scale=55.0, roughness=0.90)
    mat_trim = ak.mat_fabric("MAT_Backpack_Strap", (0.08, 0.08, 0.085), dirt_amt=0.42, weave_scale=70.0, roughness=0.88)
    mat_zip = ak.mat_rusted_metal("MAT_Backpack_Zip", (0.40, 0.40, 0.42), (0.28, 0.10, 0.04), 0.3, 0.78)
    mats = [mat_pack, mat_trim, mat_zip]
    bm = bmesh.new()

    # Main rounded compartment (0.32 x 0.18 x 0.42 m), front facing -Y, straps on +Y
    v_main = ak.bmesh_sphere(bm, 0.16, 0.095, 0.21, segs=14, rings=10, center=(0, 0, 0.21),
                             mat_idx=0, noise_amp=0.04, seed=91)
    for v in v_main:
        if v.co.z < 0.03:
            v.co.z = 0.005 + (v.co.z - 0.005) * 0.25
        if v.co.y > 0.05:
            v.co.y = 0.05 + (v.co.y - 0.05) * 0.45
    # Front zippered pocket (-Y) with flush arched zipper strip
    ak.bmesh_sphere(bm, 0.12, 0.055, 0.12, segs=12, rings=7, center=(0, -0.09, 0.15),
                    mat_idx=0, noise_amp=0.04, seed=92)
    ak.bmesh_tube(bm, [
        (-0.085, -0.115, 0.19), (-0.04, -0.135, 0.22), (0.0, -0.140, 0.23),
        (0.04, -0.135, 0.22), (0.085, -0.115, 0.19),
    ], radius=0.006, segs=5, mat_idx=2)
    # Two side mesh/water bottle pockets tucked flush
    for sx in (-0.14, 0.14):
        ak.bmesh_cyl(bm, 0.036, 0.040, 0.13, segs=10, center=(sx, -0.01, 0.10), mat_idx=1)
    # Padded shoulder straps (+Y) + top grab loop anchored inside top seam
    for sx in (-0.075, 0.075):
        ak.bmesh_tube(bm, [
            (sx * 0.7, 0.055, 0.35),
            (sx * 1.1, 0.11, 0.26),
            (sx * 1.15, 0.10, 0.14),
            (sx * 1.2, 0.065, 0.05),
        ], radius=0.020, segs=6, mat_idx=1)
    ak.bmesh_tube(bm, [(-0.040, 0.03, 0.38), (0.0, 0.04, 0.45), (0.040, 0.03, 0.38)],
                  radius=0.009, segs=5, mat_idx=1)

    obj = ak.create_obj("backpack_worn", bm, mats=mats, sharp_deg=45.0)
    ak.finalize_and_place(obj)
    ak.unwrap_and_bake([obj], "backpack_worn", tex_size=512)
    ak.export_and_qa([obj], "backpack_worn.glb", budget_tris=2000, qa_views=True)


# ==============================================================================
# 9. notebook_diary.glb (300 tris)
# ==============================================================================
def make_diary_tex(out_path):
    c = ak.Canvas2D(256, 192, bg=(0.82, 0.78, 0.68, 1.0))
    # Faint ruled lines + wavy ink scribbles (unreadable handwriting!)
    rng = random.Random(77)
    for gy in range(22, 175, 14):
        c.line(14, gy, 242, gy, 1.0, (0.58, 0.64, 0.72, 0.55))
        if rng.random() < 0.80:
            x_cur = 18
            while x_cur < 218:
                w = rng.randint(14, 34)
                c.line(x_cur, gy + rng.randint(1, 5), x_cur + w, gy + rng.randint(1, 5),
                       1.8, (0.14, 0.15, 0.24, 0.85))
                x_cur += w + rng.randint(4, 10)
    c.add_noise(amp=0.04, seed=77)
    c.save_image(out_path, is_png=False)


def build_notebook_diary():
    ak.reset_scene()
    d_tex = os.path.join(ak.TEX_DIR, "_tmp_diary.jpg")
    make_diary_tex(d_tex)
    mat_cov = ak.mat_fabric("MAT_Diary_Cover", (0.28, 0.10, 0.08), dirt_amt=0.40, weave_scale=40.0, roughness=0.82)
    mat_page = ak.mat_image_pbr("MAT_Diary_Page", d_tex, roughness=0.86, bump_strength=0.12, dirt_amt=0.30)
    mats = [mat_cov, mat_page]
    bm = bmesh.new()

    # Open hardcover diary (0.28 x 0.20 x 0.025 m)
    ak.bmesh_box(bm, 0.29, 0.21, 0.008, center=(0, 0, 0.004), mat_idx=0)
    # Curved left & right page blocks
    def page_z(u, v, vx, vy):
        # Arch upward away from center spine
        dist_c = abs(u - 0.5) * 2.0
        return 0.014 * math.sin(dist_c * math.pi)

    pv = ak.bmesh_grid_sheet(bm, nx=8, ny=2, sx=0.27, sy=0.195, z_fn=page_z,
                             center=(0, 0, 0.018), mat_idx=1, thickness=0.010)
    pfaces = list({f for v in pv for f in v.link_faces})
    ak.bmesh_set_uv_planar(bm, pfaces, u_axis='X', v_axis='Y', uv_name="UV_Source")

    obj = ak.create_obj("notebook_diary", bm, mats=mats, sharp_deg=45.0)
    ak.finalize_and_place(obj)
    ak.unwrap_and_bake([obj], "notebook_diary", tex_size=512)
    ak.export_and_qa([obj], "notebook_diary.glb", budget_tris=300, qa_views=True)


# ==============================================================================
# 10. rope_coil.glb (800 tris)
# ==============================================================================
def build_rope_coil():
    ak.reset_scene()
    mat_rope = ak.mat_fabric("MAT_Rope_Coir", (0.48, 0.39, 0.23), dirt_amt=0.45, weave_scale=80.0, roughness=0.95)
    mats = [mat_rope]
    bm = bmesh.new()

    # 3 stacked helical rope coils + trailing loose end
    pts = []
    n_steps = 54
    for i in range(n_steps):
        t = i / (n_steps - 1)
        a = t * 3.5 * 2.0 * math.pi
        r = 0.14 + 0.03 * math.sin(t * math.pi * 2.0)
        z = 0.016 + t * 0.085
        pts.append((r * math.cos(a), r * math.sin(a), z))
    pts.extend([(0.19, -0.05, 0.04), (0.26, -0.14, 0.016), (0.34, -0.20, 0.016)])
    ak.bmesh_tube(bm, pts, radius=0.015, segs=6, mat_idx=0)

    obj = ak.create_obj("rope_coil", bm, mats=mats, sharp_deg=45.0)
    ak.finalize_and_place(obj)
    ak.unwrap_and_bake([obj], "rope_coil", tex_size=512)
    ak.export_and_qa([obj], "rope_coil.glb", budget_tris=800, qa_views=True)


# ==============================================================================
# 11. scrap_metal_pile.glb (2,000 tris)
# ==============================================================================
def build_scrap_metal_pile():
    ak.reset_scene()
    mat_tin = ak.mat_rusted_metal("MAT_Scrap_Tin", (0.36, 0.37, 0.38), (0.28, 0.10, 0.032), 0.65, 0.68)
    mat_iron = ak.mat_rusted_metal("MAT_Scrap_Pipe", (0.22, 0.22, 0.24), (0.26, 0.095, 0.03), 0.72, 0.60)
    mats = [mat_tin, mat_iron]
    bm = bmesh.new()

    rng = random.Random(204)
    # 3 bent corrugated/flat rusted metal sheets
    for idx_s, (cx, cy, cz, rz, rx, ry) in enumerate([
        (-0.08, 0.04, 0.03, 0.35, 0.08, -0.06),
        (0.10, -0.06, 0.08, -0.85, -0.14, 0.12),
        (-0.02, 0.10, 0.13, 1.15, 0.18, -0.10),
    ]):
        def bend_z(u, v, vx, vy, s=idx_s):
            return 0.015 * math.sin(u * math.pi * 8.0) + 0.04 * (v - 0.5) ** 2
        ak.bmesh_grid_sheet(bm, 6, 3, 0.52, 0.38, bend_z, center=(cx, cy, cz),
                            rot=(rx, ry, rz), mat_idx=0, thickness=0.008)

    # 5 rusted steel pipes / angle bars
    for i in range(5):
        ak.bmesh_cyl(bm, 0.022, 0.022, rng.uniform(0.45, 0.72), segs=8,
                     center=(rng.uniform(-0.18, 0.18), rng.uniform(-0.16, 0.16), 0.06 + i * 0.035),
                     rot=(math.radians(82 + rng.uniform(-14, 14)), rng.uniform(-0.3, 0.3), rng.uniform(0, 6.28)),
                     mat_idx=1)

    # 12 scattered bent nails & bolts
    for i in range(12):
        nx, ny = rng.uniform(-0.32, 0.32), rng.uniform(-0.28, 0.28)
        nz = 0.01 + rng.uniform(0.0, 0.14)
        ak.bmesh_cyl(bm, 0.004, 0.003, 0.075, segs=5, center=(nx, ny, nz),
                     rot=(math.radians(90), rng.uniform(-0.2, 0.2), rng.uniform(0, 6.28)), mat_idx=1)
        ak.bmesh_cyl(bm, 0.009, 0.009, 0.008, segs=6, center=(nx, ny, nz),
                     rot=(math.radians(90), 0, 0), mat_idx=1)

    obj = ak.create_obj("scrap_metal_pile", bm, mats=mats, sharp_deg=42.0)
    ak.finalize_and_place(obj)
    ak.unwrap_and_bake([obj], "scrap_metal_pile", tex_size=512)
    ak.export_and_qa([obj], "scrap_metal_pile.glb", budget_tris=2000, qa_views=True)


# ==============================================================================
# 12. plank_stack.glb (600 tris)
# ==============================================================================
def build_plank_stack():
    ak.reset_scene()
    mat_wood = ak.mat_wood("MAT_Planks_Wood", (0.30, 0.19, 0.10), (0.16, 0.095, 0.045),
                           grain_axis='X', dirt=0.40, damp_z=0.10)
    mats = [mat_wood]
    bm = bmesh.new()

    # 5 wooden planks (~1.4m long, 0.18m wide, 0.035m thick) stacked unevenly
    planks = [
        (0.0, -0.10, 0.018, 0.04),
        (0.04, 0.11, 0.018, -0.05),
        (-0.03, -0.02, 0.054, 0.12),
        (0.06, 0.10, 0.054, -0.09),
        (-0.05, 0.02, 0.090, 0.22),
    ]
    for px, py, pz, rz in planks:
        ak.bmesh_box(bm, 1.38, 0.18, 0.035, center=(px, py, pz), rot=(0, 0, rz), mat_idx=0, bevel=0.003)

    obj = ak.create_obj("plank_stack", bm, mats=mats, sharp_deg=42.0)
    ak.finalize_and_place(obj)
    ak.unwrap_and_bake([obj], "plank_stack", tex_size=512)
    ak.export_and_qa([obj], "plank_stack.glb", budget_tris=600, qa_views=True)


# ==============================================================================
# 13. jerry_can_plastic.glb (1,000 tris)
# ==============================================================================
def build_jerry_can_plastic():
    ak.reset_scene()
    mat_yel = ak.mat_plastic("MAT_Jerry_Yellow", (0.76, 0.56, 0.08), dirt_amt=0.48, roughness=0.48)
    mat_cap = ak.mat_plastic("MAT_Jerry_Cap", (0.12, 0.12, 0.12), dirt_amt=0.35, roughness=0.55)
    mats = [mat_yel, mat_cap]
    bm = bmesh.new()

    # Yellow plastic jerry can (0.28 x 0.16 x 0.39 m) with handle cutout & spout
    # Lower main body
    ak.bmesh_box(bm, 0.28, 0.16, 0.27, center=(0, 0, 0.135), mat_idx=0, bevel=0.016, bevel_segs=2)
    # Upper sloped shoulder & handle bridge (back +Y side has handle, front -Y has spout)
    ak.bmesh_box(bm, 0.11, 0.15, 0.10, center=(-0.08, 0, 0.31), mat_idx=0, bevel=0.014)
    ak.bmesh_box(bm, 0.14, 0.06, 0.04, center=(0.04, 0, 0.35), mat_idx=0, bevel=0.012)  # top carry grip
    ak.bmesh_box(bm, 0.05, 0.14, 0.10, center=(0.11, 0, 0.31), mat_idx=0, bevel=0.010)  # rear handle pillar
    # Side X-rib indentations / raised emboss bars
    for sx in (-0.082, 0.082):
        for ang in (math.radians(38), math.radians(-38)):
            ak.bmesh_box(bm, 0.16, 0.016, 0.024, center=(0, sx, 0.14), rot=(0, ang, 0), mat_idx=0)
    # Screw cap spout
    ak.bmesh_cyl(bm, 0.024, 0.024, 0.032, segs=12, center=(-0.08, -0.02, 0.37),
                 rot=(math.radians(-14), 0, 0), mat_idx=1)

    obj = ak.create_obj("jerry_can_plastic", bm, mats=mats, sharp_deg=42.0)
    ak.finalize_and_place(obj)
    ak.unwrap_and_bake([obj], "jerry_can_plastic", tex_size=512)
    ak.export_and_qa([obj], "jerry_can_plastic.glb", budget_tris=1000, qa_views=True)


BUILDERS = {
    "water_bottle_plastic": build_water_bottle_plastic,
    "food_tin_can": build_food_tin_can,
    "biscuit_packet": build_biscuit_packet,
    "rice_bag_small": build_rice_bag_small,
    "first_aid_kit": build_first_aid_kit,
    "torch_flashlight": build_torch_flashlight,
    "radio_transistor": build_radio_transistor,
    "backpack_worn": build_backpack_worn,
    "notebook_diary": build_notebook_diary,
    "rope_coil": build_rope_coil,
    "scrap_metal_pile": build_scrap_metal_pile,
    "plank_stack": build_plank_stack,
    "jerry_can_plastic": build_jerry_can_plastic,
}


if __name__ == "__main__":
    only = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else None
    for name, fn in BUILDERS.items():
        if only is None or only == name:
            fn()
