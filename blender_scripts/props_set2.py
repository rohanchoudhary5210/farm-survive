"""Set 2: real models for props the game still builds from code boxes.
Run: blender -b --python props_set2.py -- <name>   (no name = all)"""
import math
import os
import sys
import random
import bpy
import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asset_kit as ak


def mat_glow(name, rgb, strength=4.0):
    """Unbaked emissive material for parts the game lights up ("glow", "tube")."""
    mat, nt, bsdf, _ = ak._new_mat(name, keep_unbaked=True)
    bsdf.inputs['Base Color'].default_value = (*rgb, 1.0)
    bsdf.inputs['Emission Color'].default_value = (*rgb, 1.0)
    bsdf.inputs['Emission Strength'].default_value = strength
    return mat


def beam(bm, p0, p1, w, d, mat_idx=0):
    """Box from p0 to p1 (w x d cross-section)."""
    p0, p1 = Vector(p0), Vector(p1)
    dd = p1 - p0
    q = Vector((0, 0, 1)).rotation_difference(dd.normalized())
    ak.bmesh_box(bm, w, d, dd.length, center=tuple((p0 + p1) * 0.5), rot=tuple(q.to_euler()), mat_idx=mat_idx)


# ==============================================================================
# 1. crowbar.glb: 0.68 m upright, hook on top toward +X, flat chisel at the bottom
# ==============================================================================
def build_crowbar():
    ak.reset_scene()
    paint = ak.mat_weathered_paint("MAT_Crowbar_Paint", (0.20, 0.025, 0.02), (0.13, 0.035, 0.03), rust_amt=0.35, mud_amt=0.2)
    steel = ak.mat_rusted_metal("MAT_Crowbar_Steel", (0.30, 0.31, 0.32))
    bm = bmesh.new()
    r = 0.013
    # bare steel near the chisel, painted shaft, bare steel round the hook
    ak.bmesh_tube(bm, [(0, 0, 0.05), (0, 0, 0.12)], r, segs=10, mat_idx=1)
    ak.bmesh_tube(bm, [(0, 0, 0.12), (0, 0, 0.56)], r, segs=10, mat_idx=0)
    hook = [(0, 0, 0.56), (0.0, 0, 0.60), (0.012, 0, 0.632), (0.038, 0, 0.657), (0.07, 0, 0.667),
            (0.10, 0, 0.657), (0.118, 0, 0.632), (0.124, 0, 0.60), (0.123, 0, 0.585)]
    ak.bmesh_tube(bm, hook, r, segs=10, mat_idx=1)
    # split claw on the hook end
    for y in (-0.0055, 0.0055):
        beam(bm, (0.123, y, 0.595), (0.12, y * 1.6, 0.565), 0.018, 0.010, mat_idx=1)
    # flat chisel: thinner toward the tip
    ak.bmesh_box(bm, 0.03, 0.016, 0.03, center=(0, 0, 0.04), mat_idx=1)
    ak.bmesh_box(bm, 0.032, 0.008, 0.026, center=(0.002, 0, 0.013), rot=(0, 0.12, 0), mat_idx=1)
    obj = ak.create_obj("crowbar", bm, mats=[paint, steel], sharp_deg=50.0)
    ak.finalize_and_place(obj)
    ak.unwrap_and_bake([obj], "crowbar", tex_size=512)
    ak.export_and_qa([obj], "crowbar.glb", budget_tris=800, qa_views=True)


# ==============================================================================
# 2. helicopter_rescue.glb: nose -Y, tail +Y, origin under the CABIN centre, child "rotor" at z=2.9
# ==============================================================================
def build_helicopter_rescue():
    ak.reset_scene()
    green = ak.mat_weathered_paint("MAT_Heli_Green", (0.17, 0.20, 0.11), (0.24, 0.26, 0.17), rust_amt=0.15, mud_amt=0.35)
    metal = ak.mat_rusted_metal("MAT_Heli_Metal", (0.16, 0.17, 0.17))
    glass = ak.mat_glass("MAT_Heli_Glass", (0.05, 0.07, 0.07), alpha=0.7)
    G, M, W = 0, 1, 2
    bm = bmesh.new()
    # cabin 2.6 x 5.5: rounded nose (y -2.75..-1.35) + body box (-1.35..2.75), belly at z 0.5
    before = set(bm.faces)
    ak.bmesh_sphere(bm, 1.3, 1.4, 0.92, segs=18, rings=10, center=(0, -1.35, 1.4), mat_idx=G)
    for f in set(bm.faces) - before:   # upper front of the nose is the windscreen
        c = f.calc_center_median()
        if c.z > 1.35 and c.y < -1.5:
            f.material_index = W
    ak.bmesh_box(bm, 2.6, 4.1, 1.84, center=(0, 0.7, 1.4), mat_idx=G, bevel=0.18, bevel_segs=2)
    for sx in (-1, 1):   # side windows and the sliding door seam
        ak.bmesh_box(bm, 0.04, 1.1, 0.6, center=(sx * 1.3, -0.6, 1.75), mat_idx=W)
        ak.bmesh_box(bm, 0.04, 0.8, 0.5, center=(sx * 1.3, 1.6, 1.8), mat_idx=W)
        ak.bmesh_box(bm, 0.03, 0.05, 1.4, center=(sx * 1.31, 0.3, 1.35), mat_idx=M)
        ak.bmesh_box(bm, 0.03, 0.05, 1.4, center=(sx * 1.31, 2.3, 1.35), mat_idx=M)
    # engine hump, exhausts and mast
    ak.bmesh_box(bm, 1.4, 2.4, 0.55, center=(0, 0.9, 2.55), mat_idx=G, bevel=0.12, bevel_segs=1)
    for sx in (-0.45, 0.45):
        ak.bmesh_cyl(bm, 0.12, 0.14, 0.4, segs=10, center=(sx, 2.15, 2.6), axis='Y', mat_idx=M)
    ak.bmesh_cyl(bm, 0.1, 0.12, 0.2, segs=10, center=(0, 0.3, 2.85), mat_idx=M)
    # tail boom, fin, stabiliser, tail rotor (fixed)
    ak.bmesh_cyl(bm, 0.18, 0.48, 5.4, segs=12, center=(0, 5.2, 1.85), axis='Y', mat_idx=G)
    beam(bm, (0, 7.6, 1.9), (0, 8.15, 3.1), 0.12, 0.9, mat_idx=G)
    ak.bmesh_box(bm, 1.8, 0.45, 0.06, center=(0, 6.9, 1.85), mat_idx=G)
    ak.bmesh_cyl(bm, 0.12, 0.12, 0.12, segs=8, center=(0.14, 8.0, 2.7), axis='X', mat_idx=M)
    for a in (0.3, 0.3 + math.pi * 2 / 3, 0.3 + math.pi * 4 / 3):
        ak.bmesh_box(bm, 0.03, 0.14, 0.75, center=(0.22, 8.0 + math.sin(a) * 0.37, 2.7 + math.cos(a) * 0.37),
                     rot=(-a, 0, 0), mat_idx=M)
    # skids touch z=0, curl up at the front, struts up to the belly
    for sx in (-1.15, 1.15):
        ak.bmesh_tube(bm, [(sx, -2.75, 0.32), (sx, -2.45, 0.07), (sx, -2.0, 0.05), (sx, 2.4, 0.05)], 0.05, segs=8, mat_idx=M)
        for y in (-1.2, 1.5):
            ak.bmesh_tube(bm, [(sx, y, 0.05), (sx * 0.8, y, 0.62)], 0.045, segs=8, mat_idx=M)
    heli = ak.create_obj("helicopter_rescue", bm, mats=[green, metal, glass], sharp_deg=40.0)

    # main rotor: 11 m across, 4 blades, origin on the mast
    bm_r = bmesh.new()
    ak.bmesh_cyl(bm_r, 0.28, 0.28, 0.18, segs=12, center=(0, 0, 0.09), mat_idx=1)
    ak.bmesh_cyl(bm_r, 0.06, 0.06, 0.3, segs=8, center=(0, 0, 0.25), mat_idx=1)
    for i in range(4):
        a = i * math.pi / 2 + 0.4
        ak.bmesh_box(bm_r, 5.25, 0.34, 0.05, center=(math.cos(a) * 2.875, math.sin(a) * 2.875, 0.12 - 0.02 * 0),
                     rot=(0.04, 0, a), mat_idx=1)
    rotor = ak.create_obj("rotor", bm_r, mats=[green, metal], parent=heli, location=(0, 0, 2.9), sharp_deg=40.0)
    # no finalize_and_place: it would centre the whole length, the origin must stay under the cabin
    objs = [heli, rotor]
    ak.unwrap_and_bake(objs, "helicopter_rescue", tex_size=1024)
    ak.export_and_qa(objs, "helicopter_rescue.glb", budget_tris=10000, qa_views=True)


# ==============================================================================
# 3. silo_metal.glb: r 2.5, 9 m corrugated wall + dome = 11.5 m, ladder on the front (-Y)
# ==============================================================================
def build_silo_metal():
    ak.reset_scene()
    tin = ak.mat_rusted_metal("MAT_Silo_Tin", (0.40, 0.41, 0.40), rust_amt=0.38, scale=1.3)
    rust = ak.mat_rusted_metal("MAT_Silo_Rust", (0.30, 0.20, 0.14))
    bm = bmesh.new()
    R, H, N = 2.5, 9.0, 64
    # corrugated wall: every other column of verts pushed in 4 cm, 6 bands
    verts = ak.bmesh_cyl(bm, R, R, H, segs=N, center=(0, 0, H / 2), mat_idx=0, cap_ends=False)
    for v in verts:
        a = math.atan2(v.co.y, v.co.x)
        k = round(a / (2 * math.pi / N))
        if k % 2:
            v.co.x *= (R - 0.04) / R
            v.co.y *= (R - 0.04) / R
    for z in (0.15, 3.0, 6.0, 8.9):   # bolted seam rings, the bottom one rusty
        ak.bmesh_cyl(bm, R + 0.03, R + 0.03, 0.12, segs=N // 2, center=(0, 0, z), mat_idx=1 if z < 1 else 0, cap_ends=False)
    # dome 9 -> 11.3 and a vent cap to 11.5
    ak.bmesh_lathe(bm, [(R + 0.06, H), (2.2, 9.7), (1.6, 10.4), (0.9, 10.95), (0.35, 11.25), (0.0, 11.3)], segs=32, mat_idx=0)
    ak.bmesh_cyl(bm, 0.3, 0.3, 0.12, segs=12, center=(0, 0, 11.36), mat_idx=1)
    ak.bmesh_cyl(bm, 0.42, 0.1, 0.1, segs=12, center=(0, 0, 11.45), mat_idx=1)
    # concrete-ish footing ring look: low rusty skirt, and a hatch on the front
    ak.bmesh_box(bm, 0.9, 0.06, 0.9, center=(0.9, -R + 0.02, 0.7), mat_idx=1)
    # outside ladder on the front, offset to -X
    lx = -0.6
    for sx in (-0.22, 0.22):
        ak.bmesh_box(bm, 0.05, 0.05, 10.0, center=(lx + sx, -R - 0.28, 5.2), mat_idx=1)
    for i in range(32):
        ak.bmesh_cyl(bm, 0.016, 0.016, 0.44, segs=6, center=(lx, -R - 0.28, 0.4 + i * 0.3), axis='X', mat_idx=1)
    for z in (1.5, 4.5, 7.5, 9.8):   # wall brackets
        for sx in (-0.22, 0.22):
            ak.bmesh_box(bm, 0.04, 0.3, 0.04, center=(lx + sx, -R - 0.13, z), mat_idx=1)
    for z in range(3, 10, 1):   # safety cage hoops from 2.5 m up
        ak.bmesh_tube(bm, [(lx - 0.25, -R - 0.28, z), (lx - 0.35, -R - 0.75, z), (lx + 0.35, -R - 0.75, z), (lx + 0.25, -R - 0.28, z)],
                      0.015, segs=5, mat_idx=1)
    obj = ak.create_obj("silo_metal", bm, mats=[tin, rust], sharp_deg=50.0)
    ak.finalize_and_place(obj)
    ak.unwrap_and_bake([obj], "silo_metal", tex_size=1024)
    ak.export_and_qa([obj], "silo_metal.glb", budget_tris=4000, qa_views=True)


# ==============================================================================
# 4. chicken_coop.glb: 5 x 4 m, walls 2.2, mono-pitch roof up to 3.6 at the back
# ==============================================================================
def build_chicken_coop():
    ak.reset_scene()
    wood = ak.mat_wood("MAT_Coop_Wood", (0.22, 0.16, 0.10), (0.11, 0.08, 0.055), grain_axis="Z", dirt=0.45)
    tin = ak.mat_rusted_metal("MAT_Coop_Tin", (0.38, 0.39, 0.38), rust_amt=0.5, scale=2.5)
    dark = ak.mat_burnt("MAT_Coop_Dark")
    wire = ak.mat_bare_metal("MAT_Coop_Wire", (0.35, 0.36, 0.37), roughness=0.5)
    WD, TN, DK, WR = 0, 1, 2, 3
    bm = bmesh.new()
    X, Y, t = 2.5, 2.0, 0.08
    zf, zb = 2.2, 3.39
    ak.bmesh_box(bm, 2 * X, t, zf, center=(0, -Y, zf / 2), mat_idx=WD)
    ak.bmesh_box(bm, 2 * X, t, zb, center=(0, Y, zb / 2), mat_idx=WD)
    for sx in (-1, 1):
        x0 = sx * X
        ak.bmesh_extrude_profile_x(bm, [(-Y, 0), (Y, 0), (Y, zb), (-Y, zf)], min(x0, x0 - sx * t), max(x0, x0 - sx * t), mat_idx=WD)
    # corner posts and plank battens
    for sx in (-1, 1):
        for sy in (-1, 1):
            h = zf if sy < 0 else zb
            ak.bmesh_box(bm, 0.12, 0.12, h, center=(sx * (X - 0.02), sy * (Y - 0.02), h / 2), mat_idx=WD)
    for i in range(10):
        x = -X + 0.25 + i * 0.5
        ak.bmesh_box(bm, 0.05, 0.025, zf - 0.1, center=(x, -Y - 0.05, (zf - 0.1) / 2), mat_idx=WD)
        ak.bmesh_box(bm, 0.05, 0.025, zb - 0.1, center=(x, Y + 0.05, (zb - 0.1) / 2), mat_idx=WD)
    for sy in (-1, 1):   # sill beams
        ak.bmesh_box(bm, 2 * X + 0.1, 0.1, 0.12, center=(0, sy * (Y + 0.03), 0.06), mat_idx=WD)
    # small door (front, left) with frame and hinges
    ak.bmesh_box(bm, 0.75, 0.05, 1.3, center=(-1.4, -Y - 0.07, 0.75), mat_idx=WD)
    ak.bmesh_box(bm, 0.85, 0.04, 0.08, center=(-1.4, -Y - 0.07, 1.42), mat_idx=WD)
    beam(bm, (-1.72, -Y - 0.1, 0.2), (-1.08, -Y - 0.1, 1.3), 0.08, 0.03, mat_idx=WD)
    for z in (0.35, 1.15):
        ak.bmesh_box(bm, 0.22, 0.02, 0.05, center=(-1.68, -Y - 0.1, z), mat_idx=WR)
    # wire-mesh window (front, right): dark opening behind a frame and a wire grid
    wx, wz, ww, wh = 1.0, 1.4, 1.5, 0.7
    ak.bmesh_box(bm, ww, 0.02, wh, center=(wx, -Y - 0.045, wz), mat_idx=DK)
    for sz in (-1, 1):
        ak.bmesh_box(bm, ww + 0.12, 0.06, 0.07, center=(wx, -Y - 0.07, wz + sz * (wh / 2 + 0.03)), mat_idx=WD)
    for sx in (-1, 1):
        ak.bmesh_box(bm, 0.07, 0.06, wh + 0.12, center=(wx + sx * (ww / 2 + 0.03), -Y - 0.07, wz), mat_idx=WD)
    for i in range(1, 10):
        ak.bmesh_box(bm, 0.012, 0.012, wh, center=(wx - ww / 2 + i * ww / 10, -Y - 0.065, wz), mat_idx=WR)
    for i in range(1, 5):
        ak.bmesh_box(bm, ww, 0.012, 0.012, center=(wx, -Y - 0.065, wz - wh / 2 + i * wh / 5), mat_idx=WR)
    # hen hatch on the +X side with a small landing board (no ramp: keeps the 5 m footprint)
    ak.bmesh_box(bm, 0.04, 0.4, 0.45, center=(X + 0.03, 0.6, 0.55), mat_idx=DK)
    ak.bmesh_box(bm, 0.1, 0.5, 0.03, center=(X + 0.06, 0.6, 0.31), mat_idx=WD)
    # mono-pitch tin roof with overhang, top edge reaches 3.6
    beam(bm, (0, -Y - 0.3, zf + 0.06), (0, Y + 0.3, zb + 0.16), 2 * X + 0.2, 0.05, mat_idx=TN)
    for i in range(14):   # corrugation ribs
        x = -X - 0.07 + i * (2 * X + 0.14) / 13
        beam(bm, (x, -Y - 0.3, zf + 0.095), (x, Y + 0.3, zb + 0.195), 0.05, 0.03, mat_idx=TN)
    obj = ak.create_obj("chicken_coop", bm, mats=[wood, tin, dark, wire], sharp_deg=40.0)
    ak.finalize_and_place(obj)
    ak.unwrap_and_bake([obj], "chicken_coop", tex_size=1024)
    ak.export_and_qa([obj], "chicken_coop.glb", budget_tris=4000, qa_views=True)


# ==============================================================================
# 5. drinks_cooler.glb: 0.8 x 0.75 x 1.8, red, glass door, cans on 3 shelves, child "glow"
# ==============================================================================
def build_drinks_cooler():
    ak.reset_scene()
    red = ak.mat_weathered_paint("MAT_Cooler_Red", (0.28, 0.025, 0.02), (0.20, 0.045, 0.035), rust_amt=0.3, mud_amt=0.15)
    inner = ak.mat_plastic("MAT_Cooler_Inner", (0.62, 0.62, 0.58), dirt_amt=0.5)
    metal = ak.mat_rusted_metal("MAT_Cooler_Metal", (0.30, 0.31, 0.32), rust_amt=0.4, scale=6.0)
    glass = ak.mat_glass("MAT_Cooler_Glass", (0.08, 0.10, 0.10), alpha=0.35)
    can_r = ak.mat_weathered_paint("MAT_Cooler_CanRed", (0.55, 0.05, 0.04), rust_amt=0.05, mud_amt=0.05)
    can_g = ak.mat_weathered_paint("MAT_Cooler_CanGreen", (0.07, 0.35, 0.10), rust_amt=0.05, mud_amt=0.05)
    RD, IN, MT, GL, CR, CG = range(6)
    bm = bmesh.new()
    W, D, H, t = 0.8, 0.672, 1.8, 0.05  # + door/handle depth = 0.75
    y0 = -D / 2
    ak.bmesh_box(bm, W, t, H - 0.08, center=(0, D / 2 - t / 2, 0.04 + (H - 0.08) / 2), mat_idx=RD)   # back
    for sx in (-1, 1):
        ak.bmesh_box(bm, t, D, H - 0.08, center=(sx * (W - t) / 2, 0, 0.04 + (H - 0.08) / 2), mat_idx=RD)
    ak.bmesh_box(bm, W, D, 0.22, center=(0, 0, H - 0.11), mat_idx=RD, bevel=0.01)              # header
    ak.bmesh_box(bm, W, D, 0.2, center=(0, 0, 0.14), mat_idx=RD)                                 # base
    ak.bmesh_box(bm, W - 2 * t, 0.02, H - 0.46, center=(0, D / 2 - t - 0.01, 0.24 + (H - 0.46) / 2), mat_idx=IN)
    for i in range(6):   # compressor grille slats
        ak.bmesh_box(bm, W - 0.14, 0.02, 0.012, center=(0, y0 - 0.005, 0.08 + i * 0.022), mat_idx=MT)
    for sx in (-1, 1):
        for sy in (-1, 1):
            ak.bmesh_cyl(bm, 0.025, 0.025, 0.04, segs=8, center=(sx * 0.33, sy * 0.3, 0.02), mat_idx=MT)
    # door: red frame round a glass pane, handle on the right
    dz0, dz1 = 0.25, H - 0.23
    for sx in (-1, 1):
        ak.bmesh_box(bm, 0.06, 0.04, dz1 - dz0, center=(sx * (W / 2 - 0.03), y0 - 0.02, (dz0 + dz1) / 2), mat_idx=RD)
    for z in (dz0 + 0.03, dz1 - 0.03):
        ak.bmesh_box(bm, W, 0.04, 0.06, center=(0, y0 - 0.02, z), mat_idx=RD)
    ak.bmesh_box(bm, W - 0.12, 0.01, dz1 - dz0 - 0.12, center=(0, y0 - 0.015, (dz0 + dz1) / 2), mat_idx=GL)
    ak.bmesh_box(bm, 0.025, 0.035, 0.45, center=(W / 2 - 0.04, y0 - 0.06, 1.0), mat_idx=MT)
    # 3 wire shelves with red/green cans
    rnd = random.Random(5)
    for z in (0.55, 0.95, 1.35):
        ak.bmesh_box(bm, W - 2 * t, D - 0.16, 0.015, center=(0, 0.02, z), mat_idx=MT)
        for col in range(7):
            for row in range(2):
                if rnd.random() < 0.18:
                    continue   # gaps where cans were taken
                x = -0.3 + col * 0.1 + rnd.uniform(-0.008, 0.008)
                ak.bmesh_cyl(bm, 0.033, 0.033, 0.12, segs=8, center=(x, -0.12 + row * 0.12, z + 0.0675),
                             mat_idx=CR if rnd.random() < 0.55 else CG)
    obj = ak.create_obj("drinks_cooler", bm, mats=[red, inner, metal, glass, can_r, can_g], sharp_deg=40.0)

    # glow: the light strip under the header, behind the glass
    bm_g = bmesh.new()
    ak.bmesh_box(bm_g, W - 0.16, 0.03, 0.03, center=(0, 0, 0), mat_idx=0)
    glow = ak.create_obj("glow", bm_g, mats=[mat_glow("MAT_Cooler_Glow", (0.85, 0.95, 1.0), 3.0)], parent=obj,
                         location=(0, y0 + 0.06, dz1 - 0.1))
    ak.finalize_and_place(obj, children=[glow])
    objs = [obj, glow]
    ak.unwrap_and_bake(objs, "drinks_cooler", tex_size=1024)
    ak.export_and_qa(objs, "drinks_cooler.glb", budget_tris=2500, qa_views=True)


# ==============================================================================
# 6. lantern_old.glb: hurricane lantern 0.17 x 0.27, child "glow" = flame inside the glass
# ==============================================================================
def build_lantern_old():
    ak.reset_scene()
    paint = ak.mat_weathered_paint("MAT_Lantern_Paint", (0.24, 0.05, 0.03), (0.18, 0.07, 0.05), rust_amt=0.55, mud_amt=0.2)
    metal = ak.mat_rusted_metal("MAT_Lantern_Metal", (0.28, 0.27, 0.25), rust_amt=0.6, scale=14.0)
    glass = ak.mat_glass("MAT_Lantern_Glass", (0.30, 0.26, 0.16), alpha=0.35)
    PT, MT, GL = 0, 1, 2
    bm = bmesh.new()
    # fuel tank, burner collar, globe, chimney cap
    ak.bmesh_lathe(bm, [(0.0, 0.0), (0.066, 0.0), (0.072, 0.012), (0.07, 0.04), (0.05, 0.055), (0.03, 0.06), (0.0, 0.06)], segs=16, mat_idx=PT)
    ak.bmesh_cyl(bm, 0.03, 0.026, 0.02, segs=12, center=(0, 0, 0.068), mat_idx=MT)
    ak.bmesh_lathe(bm, [(0.028, 0.075), (0.045, 0.095), (0.052, 0.125), (0.046, 0.155), (0.03, 0.172)], segs=16, mat_idx=GL, close_caps=False)
    ak.bmesh_lathe(bm, [(0.0, 0.17), (0.055, 0.17), (0.06, 0.18), (0.04, 0.2), (0.025, 0.205), (0.02, 0.215), (0.0, 0.215)], segs=16, mat_idx=PT)
    # wire guards round the globe
    for i in range(4):
        a = i * math.pi / 2 + math.pi / 4
        ca, sa = math.cos(a), math.sin(a)
        ak.bmesh_tube(bm, [(0.032 * ca, 0.032 * sa, 0.074), (0.056 * ca, 0.056 * sa, 0.11), (0.056 * ca, 0.056 * sa, 0.14), (0.042 * ca, 0.042 * sa, 0.168)],
                      0.0018, segs=4, mat_idx=MT)
    # side air tubes (the 0.17 width), wick knob on the front
    for sx in (-1, 1):
        ak.bmesh_tube(bm, [(sx * 0.068, 0, 0.035), (sx * 0.08, 0, 0.06), (sx * 0.08, 0, 0.17), (sx * 0.05, 0, 0.19)], 0.0055, segs=6, mat_idx=PT)
    ak.bmesh_cyl(bm, 0.01, 0.01, 0.025, segs=8, center=(0, -0.04, 0.066), axis='Y', mat_idx=MT)
    # wire bail handle up to 0.27
    bail = [(-0.05, 0, 0.19)] + [(math.cos(t) * 0.05, 0, 0.215 + math.sin(t) * 0.053) for t in [math.pi * k / 8 for k in range(8, -1, -1)]] + [(0.05, 0, 0.19)]
    ak.bmesh_tube(bm, bail, 0.0022, segs=5, mat_idx=MT)
    obj = ak.create_obj("lantern_old", bm, mats=[paint, metal, glass], sharp_deg=50.0)
    bm_g = bmesh.new()
    ak.bmesh_sphere(bm_g, 0.008, 0.008, 0.016, segs=8, rings=5, center=(0, 0, 0.012))
    glow = ak.create_obj("glow", bm_g, mats=[mat_glow("MAT_Lantern_Flame", (1.0, 0.55, 0.15), 6.0)], parent=obj, location=(0, 0, 0.08))
    ak.finalize_and_place(obj, children=[glow])
    objs = [obj, glow]
    ak.unwrap_and_bake(objs, "lantern_old", tex_size=512)
    ak.export_and_qa(objs, "lantern_old.glb", budget_tris=1000, qa_views=True)


# ==============================================================================
# 7. siren_pole.glb: 2.4 m iron pole, two horns (+X / -X), red switch box 0.5 x 0.35 x 0.35
# ==============================================================================
def build_siren_pole():
    ak.reset_scene()
    iron = ak.mat_rusted_metal("MAT_Siren_Iron", (0.22, 0.23, 0.23), rust_amt=0.6, scale=4.0)
    grey = ak.mat_weathered_paint("MAT_Siren_Grey", (0.24, 0.25, 0.23), rust_amt=0.45, mud_amt=0.1)
    red = ak.mat_weathered_paint("MAT_Siren_Red", (0.30, 0.03, 0.02), (0.22, 0.05, 0.04), rust_amt=0.4, mud_amt=0.3)
    dark = ak.mat_rubber("MAT_Siren_Dark")
    IR, GR, RD, DK = range(4)
    bm = bmesh.new()
    ak.bmesh_box(bm, 0.3, 0.3, 0.02, center=(0, 0, 0.01), mat_idx=IR)
    for sx in (-0.11, 0.11):
        for sy in (-0.11, 0.11):
            ak.bmesh_cyl(bm, 0.012, 0.012, 0.03, segs=6, center=(sx, sy, 0.03), mat_idx=IR)
    ak.bmesh_cyl(bm, 0.045, 0.04, 2.25, segs=12, center=(0, 0, 0.02 + 1.125), mat_idx=IR)
    ak.bmesh_cyl(bm, 0.05, 0.05, 0.03, segs=12, center=(0, 0, 2.27), mat_idx=IR)
    # top bracket and two horns
    ak.bmesh_box(bm, 0.5, 0.06, 0.05, center=(0, 0, 2.2), mat_idx=IR)
    for sx in (-1, 1):
        rz = 0.0 if sx > 0 else math.pi
        ak.bmesh_cyl(bm, 0.07, 0.07, 0.14, segs=12, center=(sx * 0.2, 0, 2.3), axis='X', mat_idx=GR)     # driver
        ak.bmesh_cyl(bm, 0.075, 0.075, 0.02, segs=12, center=(sx * 0.13, 0, 2.3), axis='X', mat_idx=IR)
        ak.bmesh_lathe(bm, [(0.05, 0.0), (0.07, 0.12), (0.11, 0.24), (0.15, 0.31), (0.145, 0.33)], segs=14,
                       center=(sx * 0.27, 0, 2.3), axis='X', rot=(0, 0, rz), mat_idx=GR, close_caps=False)
        ak.bmesh_cyl(bm, 0.04, 0.04, 0.005, segs=12, center=(sx * 0.33, 0, 2.3), axis='X', mat_idx=DK)  # throat seen from the mouth
        beam(bm, (sx * 0.2, 0, 2.23), (sx * 0.2, 0, 2.2), 0.04, 0.04, mat_idx=IR)
    # switch box on the front of the pole, lever on its front face
    bz = 1.15
    ak.bmesh_box(bm, 0.5, 0.35, 0.35, center=(0, -0.22, bz), mat_idx=RD, bevel=0.012)
    ak.bmesh_box(bm, 0.52, 0.37, 0.03, center=(0, -0.22, bz + 0.185), mat_idx=RD)     # rain lip
    for z in (bz - 0.1, bz + 0.1):
        ak.bmesh_box(bm, 0.12, 0.1, 0.04, center=(0, -0.02, z), mat_idx=IR)            # clamps to the pole
    ak.bmesh_box(bm, 0.1, 0.04, 0.16, center=(0.12, -0.415, bz), mat_idx=DK)
    beam(bm, (0.12, -0.43, bz - 0.02), (0.12, -0.53, bz + 0.12), 0.025, 0.025, mat_idx=IR)
    ak.bmesh_sphere(bm, 0.025, 0.025, 0.025, segs=8, rings=5, center=(0.12, -0.535, bz + 0.13), mat_idx=RD)
    ak.bmesh_cyl(bm, 0.02, 0.02, 0.02, segs=8, center=(-0.12, -0.405, bz + 0.06), axis='Y', mat_idx=DK)
    # conduit from the box top up the pole to the horns
    ak.bmesh_tube(bm, [(0.08, -0.12, bz + 0.17), (0.08, -0.07, bz + 0.3), (0.05, -0.05, bz + 0.45), (0.05, -0.05, 2.15), (0.12, -0.03, 2.25)],
                  0.012, segs=6, mat_idx=DK)
    obj = ak.create_obj("siren_pole", bm, mats=[iron, grey, red, dark], sharp_deg=45.0)
    # no finalize_and_place: origin stays at the pole foot, not the bbox centre (the box sticks out front)
    ak.unwrap_and_bake([obj], "siren_pole", tex_size=1024)
    ak.export_and_qa([obj], "siren_pole.glb", budget_tris=2500, qa_views=True)


# ==============================================================================
# 8. shop_counter.glb: 2.7 (X) x 0.72 x 1.0, wooden body, worn cement top
# ==============================================================================
def build_shop_counter():
    ak.reset_scene()
    wood = ak.mat_wood("MAT_Counter_Wood", (0.25, 0.16, 0.09), (0.12, 0.08, 0.045), grain_axis="Z", dirt=0.5)
    top = ak.mat_concrete("MAT_Counter_Top", (0.47, 0.45, 0.41), stain_amt=0.55, damp_h=0.0)
    WD, TP = 0, 1
    bm = bmesh.new()
    L, D, H = 2.7, 0.72, 1.0
    bl, bd, bh = L - 0.1, D - 0.12, H - 0.07
    ak.bmesh_box(bm, bl, 0.03, bh, center=(0, -bd / 2, bh / 2), mat_idx=WD)                 # front panel
    for sx in (-1, 1):
        ak.bmesh_box(bm, 0.03, bd, bh, center=(sx * bl / 2, 0, bh / 2), mat_idx=WD)
    ak.bmesh_box(bm, bl, 0.1, 0.08, center=(0, -bd / 2 - 0.01, 0.04), mat_idx=WD)           # kick board
    for i in range(12):   # vertical planks on the front
        ak.bmesh_box(bm, 0.035, 0.02, bh - 0.12, center=(-bl / 2 + 0.11 + i * (bl - 0.22) / 11, -bd / 2 - 0.02, 0.08 + (bh - 0.12) / 2), mat_idx=WD)
    ak.bmesh_box(bm, bl, 0.05, 0.06, center=(0, -bd / 2 - 0.02, bh - 0.04), mat_idx=WD)     # top rail
    # shopkeeper side (+Y): open, two shelves
    for z in (0.08, 0.45):
        ak.bmesh_box(bm, bl - 0.06, bd - 0.04, 0.025, center=(0, 0.0, z), mat_idx=WD)
    for x in (-0.45, 0.45):
        ak.bmesh_box(bm, 0.03, bd - 0.04, bh, center=(x, 0, bh / 2), mat_idx=WD)
    # cement slab top with a chipped corner
    ak.bmesh_box(bm, L, D, 0.07, center=(0, 0, H - 0.035), mat_idx=TP, bevel=0.012)
    obj = ak.create_obj("shop_counter", bm, mats=[wood, top], sharp_deg=40.0)
    for v in obj.data.vertices:   # chip: pull the front-left top corner down a little
        if v.co.x < -L / 2 + 0.05 and v.co.y < -D / 2 + 0.05 and v.co.z > H - 0.02:
            v.co.z -= 0.025
    ak.finalize_and_place(obj)
    ak.unwrap_and_bake([obj], "shop_counter", tex_size=1024)
    ak.export_and_qa([obj], "shop_counter.glb", budget_tris=1200, qa_views=True)


# ==============================================================================
# 9. rack_steel.glb: 1.28 (X) x 0.42 x 1.8, empty, shelf tops at z 0.165 / 0.665 / 1.165 / 1.665
# ==============================================================================
def build_rack_steel():
    ak.reset_scene()
    steel = ak.mat_weathered_paint("MAT_Rack_Steel", (0.15, 0.17, 0.16), rust_amt=0.5, mud_amt=0.15, dust_amt=0.08)
    RX, RY, H = 1.28, 0.42, 1.8
    bm = bmesh.new()
    a = 0.035   # L-angle post leg
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * (RX / 2 - a / 2), sy * (RY / 2 - a / 2)
            ak.bmesh_box(bm, a, 0.004, H, center=(x, sy * (RY / 2 - 0.002), H / 2))
            ak.bmesh_box(bm, 0.004, a, H, center=(sx * (RX / 2 - 0.002), y, H / 2))
    for zt in (0.165, 0.665, 1.165, 1.665):   # shelf sheet top at zt, bent lips below
        ak.bmesh_box(bm, RX - 0.01, RY - 0.01, 0.006, center=(0, 0, zt - 0.003))
        for sy in (-1, 1):
            ak.bmesh_box(bm, RX - 0.01, 0.004, 0.035, center=(0, sy * (RY / 2 - 0.007), zt - 0.0175))
        for sx in (-1, 1):
            ak.bmesh_box(bm, 0.004, RY - 0.01, 0.035, center=(sx * (RX / 2 - 0.007), 0, zt - 0.0175))
    for sy in (-1, 1):   # X-brace on the back and the sides? only the back, keeps the front open
        if sy > 0:
            beam(bm, (-RX / 2 + 0.03, RY / 2 - 0.004, 0.2), (RX / 2 - 0.03, RY / 2 - 0.004, 1.63), 0.025, 0.004)
            beam(bm, (RX / 2 - 0.03, RY / 2 - 0.004, 0.2), (-RX / 2 + 0.03, RY / 2 - 0.004, 1.63), 0.025, 0.004)
    obj = ak.create_obj("rack_steel", bm, mats=[steel], sharp_deg=40.0)
    ak.finalize_and_place(obj)
    ak.unwrap_and_bake([obj], "rack_steel", tex_size=1024)
    ak.export_and_qa([obj], "rack_steel.glb", budget_tris=800, qa_views=True)


# ==============================================================================
# 10. tube_light.glb: 1.3 m batten + end holders, child "tube" = the glass tube
# ==============================================================================
def build_tube_light():
    ak.reset_scene()
    body = ak.mat_weathered_paint("MAT_Tube_Body", (0.50, 0.49, 0.44), rust_amt=0.35, mud_amt=0.3)
    holder = ak.mat_plastic("MAT_Tube_Holder", (0.55, 0.52, 0.44), dirt_amt=0.6)
    bm = bmesh.new()
    L = 1.3
    ak.bmesh_box(bm, L - 0.1, 0.05, 0.035, center=(0, 0, 0.0175), mat_idx=0, bevel=0.006)   # batten (mounting side z=0)
    for sx in (-1, 1):
        ak.bmesh_box(bm, 0.03, 0.045, 0.06, center=(sx * (L / 2 - 0.015), 0, 0.03), mat_idx=1)
        ak.bmesh_box(bm, 0.02, 0.012, 0.012, center=(sx * (L / 2 - 0.015), 0.02, 0.045), mat_idx=0)  # wire stub
    obj = ak.create_obj("tube_light", bm, mats=[body, holder], sharp_deg=40.0)
    bm_t = bmesh.new()
    ak.bmesh_cyl(bm_t, 0.013, 0.013, L - 0.1, segs=10, center=(0, 0, 0), axis='X', mat_idx=0)
    for sx in (-1, 1):   # dark burnt ends of an old tube
        ak.bmesh_cyl(bm_t, 0.0135, 0.0135, 0.04, segs=10, center=(sx * (L / 2 - 0.07), 0, 0), axis='X', mat_idx=1)
    tube = ak.create_obj("tube", bm_t, mats=[mat_glow("MAT_Tube_Glass", (0.92, 0.96, 1.0), 2.5), ak.mat_burnt("MAT_Tube_Ends")],
                         parent=obj, location=(0, 0, 0.048))
    ak.finalize_and_place(obj, children=[tube])
    objs = [obj, tube]
    ak.unwrap_and_bake(objs, "tube_light", tex_size=512)
    ak.export_and_qa(objs, "tube_light.glb", budget_tris=400, qa_views=True)


# ==============================================================================
# 11. signal_flare.glb: 0.5 m red road flare stuck in the ground, slight lean
# ==============================================================================
def build_signal_flare():
    ak.reset_scene()
    red = ak.mat_weathered_paint("MAT_Flare_Red", (0.45, 0.04, 0.03), (0.35, 0.06, 0.04), rust_amt=0.0, mud_amt=0.45, mud_z=0.15)
    cap = ak.mat_plastic("MAT_Flare_Cap", (0.08, 0.08, 0.08), dirt_amt=0.4)
    wire = ak.mat_clay("MAT_Flare_Soil")
    bm = bmesh.new()
    lean = (0.0, 0.12, 0.0)
    def on_axis(h):   # centres along the leaning axis so the parts stay stacked
        return (math.sin(lean[1]) * h, 0.0, math.cos(lean[1]) * h)
    ak.bmesh_cyl(bm, 0.019, 0.019, 0.43, segs=10, center=on_axis(0.215), rot=lean, mat_idx=0)
    ak.bmesh_cyl(bm, 0.021, 0.021, 0.05, segs=10, center=on_axis(0.455), rot=lean, mat_idx=1)
    ak.bmesh_cyl(bm, 0.014, 0.01, 0.02, segs=8, center=on_axis(0.49), rot=lean, mat_idx=1)
    ak.bmesh_cyl(bm, 0.0195, 0.0195, 0.012, segs=10, center=on_axis(0.1), rot=lean, mat_idx=1)    # band
    ak.bmesh_cyl(bm, 0.035, 0.03, 0.02, segs=10, center=(0, 0, 0.01), mat_idx=2)                # soil-crusted foot
    obj = ak.create_obj("signal_flare", bm, mats=[red, cap, wire], sharp_deg=50.0)
    # no finalize_and_place: origin stays where the flare enters the ground, not the bbox centre of the lean
    ak.unwrap_and_bake([obj], "signal_flare", tex_size=512)
    ak.export_and_qa([obj], "signal_flare.glb", budget_tris=400, qa_views=True)


# ==============================================================================
# 12. washing_line.glb: two wooden posts 4.4 m apart (X), 2 m tall, wire, 4 sun-faded clothes
# ==============================================================================
def _cloth(bm, x0, x1, z_top, h, mat_idx, seed, nx=5, nz=4, sleeves=False):
    """A hanging sheet in the XZ plane with a soft wave in Y."""
    rnd = random.Random(seed)
    rows = []
    for j in range(nz + 1):
        z = z_top - h * j / nz
        row = []
        for i in range(nx + 1):
            x = x0 + (x1 - x0) * i / nx
            y = 0.03 * math.sin(i * 1.7 + seed) * (j / nz) + rnd.uniform(-0.01, 0.01)
            row.append(bm.verts.new((x, y, z)))
        rows.append(row)
    faces = []
    for j in range(nz):
        for i in range(nx):
            faces.append(bm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i])))
    if sleeves:   # short sleeves on a shirt
        for sx, xe in ((-1, x0), (1, x1)):
            a = bm.verts.new((xe, 0, z_top - 0.02)); b = bm.verts.new((xe, 0, z_top - 0.2))
            c = bm.verts.new((xe + sx * 0.16, 0.01, z_top - 0.24)); d = bm.verts.new((xe + sx * 0.18, 0.01, z_top - 0.08))
            faces.append(bm.faces.new((a, b, c, d) if sx < 0 else (a, d, c, b)))
    for f in faces:
        f.material_index = mat_idx
    return faces


def build_washing_line():
    ak.reset_scene()
    wood = ak.mat_wood("MAT_Line_Wood", (0.24, 0.18, 0.12), (0.12, 0.09, 0.06), grain_axis="Z", dirt=0.5)
    wire = ak.mat_rusted_metal("MAT_Line_Wire", rust_amt=0.6)
    c1 = ak.mat_fabric("MAT_Line_Blue", (0.30, 0.38, 0.48), dirt_amt=0.3)
    c2 = ak.mat_fabric("MAT_Line_Rose", (0.55, 0.38, 0.36), dirt_amt=0.3)
    c3 = ak.mat_fabric("MAT_Line_Cream", (0.62, 0.58, 0.48), dirt_amt=0.35)
    c4 = ak.mat_fabric("MAT_Line_Green", (0.36, 0.44, 0.32), dirt_amt=0.3)
    bm = bmesh.new()
    S, H = 2.2, 2.0
    for sx in (-1, 1):
        ak.bmesh_box(bm, 0.09, 0.09, H, center=(sx * S, 0, H / 2), mat_idx=0, bevel=0.01)
        ak.bmesh_box(bm, 0.07, 0.5, 0.06, center=(sx * S, 0, H - 0.08), mat_idx=0)   # small crossbar
        beam(bm, (sx * S, 0, H - 0.5), (sx * S, -0.2, H - 0.12), 0.04, 0.04, mat_idx=0)
    # wire sags 12 cm in the middle
    pts = [(x, 0, H - 0.1 - 0.12 * (1 - (x / S) ** 2)) for x in [S * (k / 8 * 2 - 1) for k in range(9)]]
    ak.bmesh_tube(bm, pts, 0.003, segs=4, mat_idx=1)
    def wz(x):
        return H - 0.1 - 0.12 * (1 - (x / S) ** 2)
    _cloth(bm, -1.75, -1.25, wz(-1.5) - 0.01, 0.6, 2, 1, sleeves=True)       # shirt
    _cloth(bm, -0.85, 0.05, wz(-0.4) - 0.01, 0.75, 4, 2, nx=6)               # sheet/towel
    _cloth(bm, 0.35, 0.85, wz(0.6) - 0.01, 0.45, 3, 3)                       # towel
    _cloth(bm, 1.15, 1.55, wz(1.35) - 0.01, 0.8, 5, 4, nx=3, nz=5)           # long cloth
    for x in (-1.7, -1.3, -0.8, 0.0, 0.4, 0.8, 1.2, 1.5):                   # pegs
        ak.bmesh_box(bm, 0.012, 0.018, 0.06, center=(x, 0, wz(x) - 0.01), mat_idx=0)
    obj = ak.create_obj("washing_line", bm, mats=[wood, wire, c1, c2, c3, c4], sharp_deg=60.0)
    # cloth is single-sided: Godot needs cull disabled on the MAT_Line_* cloth materials
    ak.finalize_and_place(obj)
    ak.unwrap_and_bake([obj], "washing_line", tex_size=1024)
    ak.export_and_qa([obj], "washing_line.glb", budget_tris=2000, qa_views=True)


# ==============================================================================
# 13. rohan_house.glb: 10 x 8 m walls, origin at the wall centre, red tile gable roof,
#     front porch. Children: "door_front" (origin on its hinge), "window_glass".
# ==============================================================================
def _wall_x(bm, y, x0, x1, H, T, holes, mat_idx):
    """Wall running along X at depth y, with rectangular holes (cx, w, z0, z1)."""
    x = x0
    for cx, w, z0, z1 in sorted(holes):
        a, b = cx - w / 2, cx + w / 2
        if a > x:
            ak.bmesh_box(bm, a - x, T, H, center=((x + a) / 2, y, H / 2), mat_idx=mat_idx)
        if z0 > 0:
            ak.bmesh_box(bm, w, T, z0, center=(cx, y, z0 / 2), mat_idx=mat_idx)
        ak.bmesh_box(bm, w, T, H - z1, center=(cx, y, (z1 + H) / 2), mat_idx=mat_idx)
        x = b
    if x1 > x:
        ak.bmesh_box(bm, x1 - x, T, H, center=((x + x1) / 2, y, H / 2), mat_idx=mat_idx)


def build_rohan_house():
    ak.reset_scene()
    wall = ak.mat_plaster_brick("MAT_House_Wall", plaster_rgb=(0.70, 0.62, 0.48), damp_h=0.8, wall_h=3.2, patch_amt=0.45)
    tile = ak.mat_clay("MAT_House_Tile", (0.25, 0.075, 0.04), wet_amt=0.15)
    wood = ak.mat_wood("MAT_House_Wood", (0.26, 0.17, 0.10), (0.12, 0.08, 0.05), grain_axis="Z", dirt=0.5)
    cem = ak.mat_concrete("MAT_House_Cement", (0.46, 0.44, 0.40))
    tin = ak.mat_rusted_metal("MAT_House_Tin", (0.34, 0.35, 0.34), rust_amt=0.55, scale=2.5)
    brick = ak.mat_clay("MAT_House_Brick", (0.22, 0.085, 0.05), wet_amt=0.3)
    W, D, H, T = 10.0, 8.0, 3.2, 0.25
    hx, hy = W / 2, D / 2
    WIN = 1.2, 0.9, 2.1          # width, sill, top
    DOOR = 1.0, 2.1
    bm = bmesh.new()
    # --- walls with openings (front -Y, back +Y, sides X) ---
    front = [(0.0, DOOR[0], 0.0, DOOR[1]), (-2.8, WIN[0], WIN[1], WIN[2]), (2.8, WIN[0], WIN[1], WIN[2])]
    back = [(-2.0, WIN[0], WIN[1], WIN[2]), (2.0, WIN[0], WIN[1], WIN[2])]
    _wall_x(bm, -hy + T / 2, -hx, hx, H, T, front, 0)
    _wall_x(bm, hy - T / 2, -hx, hx, H, T, back, 0)
    for sx in (-1, 1):   # side walls: build along X then the hole sits at the wall's middle (y=0)
        y0, y1 = -hy + T, hy - T
        ak.bmesh_box(bm, T, (y1 - y0) / 2 - WIN[0] / 2, H, center=(sx * (hx - T / 2), (y0 - WIN[0] / 2) / 2, H / 2), mat_idx=0)
        ak.bmesh_box(bm, T, (y1 - y0) / 2 - WIN[0] / 2, H, center=(sx * (hx - T / 2), (y1 + WIN[0] / 2) / 2, H / 2), mat_idx=0)
        ak.bmesh_box(bm, T, WIN[0], WIN[1], center=(sx * (hx - T / 2), 0, WIN[1] / 2), mat_idx=0)
        ak.bmesh_box(bm, T, WIN[0], H - WIN[2], center=(sx * (hx - T / 2), 0, (WIN[2] + H) / 2), mat_idx=0)
        # gable triangle up to the roof
        ak.bmesh_extrude_profile_x(bm, [(-hy, H), (hy, H), (0, 5.3)], sx * hx - (T if sx > 0 else 0), sx * hx + (0 if sx > 0 else T), mat_idx=0)
    # exposed brick plinth band, a few cm proud of the plaster, with a gap for the door
    pb = 0.55
    for sx in (-1, 1):
        ak.bmesh_box(bm, hx - DOOR[0] / 2, 0.04, pb, center=(sx * (hx + DOOR[0] / 2) / 2, -hy - 0.02, pb / 2), mat_idx=5)
        ak.bmesh_box(bm, 0.04, D + 0.08, pb, center=(sx * (hx + 0.02), 0, pb / 2), mat_idx=5)
    ak.bmesh_box(bm, W + 0.08, 0.04, pb, center=(0, hy + 0.02, pb / 2), mat_idx=5)
    # patches where the plaster fell off and bricks show
    rnd = random.Random(13)
    for px, pz, pw, ph in ((-4.1, 1.6, 0.7, 0.5), (1.6, 2.6, 0.9, 0.35), (4.2, 1.1, 0.5, 0.6)):
        ak.bmesh_box(bm, pw, 0.03, ph, center=(px, -hy - 0.01, pz), rot=(0, rnd.uniform(-0.1, 0.1), 0), mat_idx=5)
    ak.bmesh_box(bm, 0.03, 1.0, 0.6, center=(hx + 0.01, 2.4, 1.9), mat_idx=5)
    ak.bmesh_box(bm, 1.1, 0.03, 0.5, center=(-3.4, hy + 0.01, 2.5), mat_idx=5)
    # --- frames: door + windows (wood), sills (cement) ---
    def frame(c, w, z0, z1, axis_y):   # axis_y: wall runs along X (front/back) if True
        fw = 0.07
        if axis_y:
            cx, y = c
            ak.bmesh_box(bm, w + 2 * fw, T + 0.04, fw, center=(cx, y, z1 + fw / 2), mat_idx=2)
            for e in (-1, 1):
                ak.bmesh_box(bm, fw, T + 0.04, z1 - z0, center=(cx + e * (w / 2 + fw / 2), y, (z0 + z1) / 2), mat_idx=2)
            if z0 > 0:
                ak.bmesh_box(bm, w + 0.2, T + 0.12, 0.06, center=(cx, y - 0.04 * (1 if y < 0 else -1), z0 - 0.03), mat_idx=3)
                ak.bmesh_box(bm, 0.04, 0.05, z1 - z0, center=(cx, y, (z0 + z1) / 2), mat_idx=2)          # mullion
                ak.bmesh_box(bm, w, 0.05, 0.04, center=(cx, y, (z0 + z1) / 2 + 0.15), mat_idx=2)
        else:
            x, cy = c
            ak.bmesh_box(bm, T + 0.04, w + 2 * fw, fw, center=(x, cy, z1 + fw / 2), mat_idx=2)
            for e in (-1, 1):
                ak.bmesh_box(bm, T + 0.04, fw, z1 - z0, center=(x, cy + e * (w / 2 + fw / 2), (z0 + z1) / 2), mat_idx=2)
            ak.bmesh_box(bm, T + 0.12, w + 0.2, 0.06, center=(x + 0.04 * (1 if x > 0 else -1), cy, z0 - 0.03), mat_idx=3)
            ak.bmesh_box(bm, 0.05, 0.04, z1 - z0, center=(x, cy, (z0 + z1) / 2), mat_idx=2)
            ak.bmesh_box(bm, 0.05, w, 0.04, center=(x, cy, (z0 + z1) / 2 + 0.15), mat_idx=2)
    glass_panes = []
    for cx, w, z0, z1 in front:
        frame((cx, -hy + T / 2), w, z0, z1, True)
        if z0 > 0:
            glass_panes.append(((cx, -hy + T / 2, (z0 + z1) / 2), (w, 0.01, z1 - z0)))
    for cx, w, z0, z1 in back:
        frame((cx, hy - T / 2), w, z0, z1, True)
        glass_panes.append(((cx, hy - T / 2, (z0 + z1) / 2), (w, 0.01, z1 - z0)))
    for sx in (-1, 1):
        frame((sx * (hx - T / 2), 0.0), WIN[0], WIN[1], WIN[2], False)
        glass_panes.append(((sx * (hx - T / 2), 0, (WIN[1] + WIN[2]) / 2), (0.01, WIN[0], WIN[2] - WIN[1])))
    # --- red tile gable roof, ridge along X, 9 m deep ---
    RW, RD, zr, zw = W + 0.7, 4.5, 5.40, 3.27        # zw: slab centre height over the wall line
    s = (zr - zw) / hy
    ze = zw - (RD - hy) * s
    for e in (-1, 1):
        beam(bm, (0, e * RD, ze), (0, 0, zr), RW, 0.12, mat_idx=1)
        for k in range(1, 10):   # tile courses
            t = k / 10.0
            yy, zz = e * RD * (1 - t), ze + (zr - ze) * t
            ak.bmesh_box(bm, RW, 0.05, 0.035, center=(0, yy, zz + 0.075), rot=(e * -math.atan(s), 0, 0), mat_idx=1)
    ak.bmesh_cyl(bm, 0.09, 0.09, RW, segs=8, center=(0, 0, 5.41), axis='X', mat_idx=1)   # ridge tiles
    # chimney through the back slope at (3, 2)
    ak.bmesh_box(bm, 0.6, 0.6, 1.6, center=(3.0, 2.0, 4.7), mat_idx=5, bevel=0.01)
    ak.bmesh_box(bm, 0.72, 0.72, 0.08, center=(3.0, 2.0, 5.46), mat_idx=3)
    # --- front porch: 5.5 x 2 m cement slab 0.2 high, two posts, tin roof at 2.95 ---
    ak.bmesh_box(bm, 5.5, 2.0, 0.2, center=(0, -hy - 1.0, 0.1), mat_idx=3, bevel=0.02)
    for sx in (-1, 1):
        ak.bmesh_box(bm, 0.18, 0.18, 2.72, center=(sx * 2.5, -hy - 1.85, 0.2 + 1.36), mat_idx=2, bevel=0.01)
        ak.bmesh_box(bm, 0.26, 0.26, 0.06, center=(sx * 2.5, -hy - 1.85, 0.23), mat_idx=3)
    ak.bmesh_box(bm, 5.6, 0.14, 0.12, center=(0, -hy - 1.85, 2.86), mat_idx=2)          # front beam
    beam(bm, (0, -hy + 0.05, 3.05), (0, -hy - 2.15, 2.92), 5.9, 0.03, mat_idx=4)       # tin sheet, avg ~2.95
    for k in range(-14, 15):   # corrugation ribs
        beam(bm, (k * 0.2, -hy + 0.05, 3.075), (k * 0.2, -hy - 2.15, 2.945), 0.03, 0.025, mat_idx=4)
    obj = ak.create_obj("rohan_house", bm, mats=[wall, tile, wood, cem, tin, brick], sharp_deg=35.0)

    # door: origin on the hinge (left edge seen from outside), swings around Z
    bm_d = bmesh.new()
    dw, dh = DOOR[0] - 0.02, DOOR[1] - 0.02
    ak.bmesh_box(bm_d, dw, 0.05, dh, center=(dw / 2, 0, dh / 2), mat_idx=0)
    for zz in (0.35, 1.05, 1.75):
        ak.bmesh_box(bm_d, dw - 0.08, 0.02, 0.1, center=(dw / 2, -0.03, zz), mat_idx=0)
    ak.bmesh_box(bm_d, 0.03, 0.04, 0.12, center=(dw - 0.1, -0.05, 1.0), mat_idx=1)        # latch
    door = ak.create_obj("door_front", bm_d, mats=[wood, ak.mat_rusted_metal("MAT_House_Latch", rust_amt=0.7)],
                         parent=obj, location=(-dw / 2, -hy + 0.06, 0.01))
    bm_g = bmesh.new()
    for c, sz in glass_panes:
        ak.bmesh_box(bm_g, sz[0], sz[1], sz[2], center=c, mat_idx=0)
    glass = ak.create_obj("window_glass", bm_g, mats=[ak.mat_glass("MAT_House_Glass", (0.06, 0.08, 0.075), alpha=0.55)], parent=obj)
    # no finalize_and_place: origin must stay at the wall centre, not the bbox centre (porch sticks out front)
    objs = [obj, door, glass]
    ak.unwrap_and_bake(objs, "rohan_house", tex_size=1024)
    ak.export_and_qa(objs, "rohan_house.glb", budget_tris=10000, qa_views=True)


BUILDERS = {
    "crowbar": build_crowbar,
    "silo_metal": build_silo_metal,
    "chicken_coop": build_chicken_coop,
    "drinks_cooler": build_drinks_cooler,
    "lantern_old": build_lantern_old,
    "siren_pole": build_siren_pole,
    "shop_counter": build_shop_counter,
    "rack_steel": build_rack_steel,
    "tube_light": build_tube_light,
    "signal_flare": build_signal_flare,
    "washing_line": build_washing_line,
    "rohan_house": build_rohan_house,
    "helicopter_rescue": build_helicopter_rescue,
}


if __name__ == "__main__":
    only = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else None
    for name, fn in BUILDERS.items():
        if only is None or only == name:
            fn()
