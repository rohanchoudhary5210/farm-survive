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


BUILDERS = {
    "crowbar": build_crowbar,
    "silo_metal": build_silo_metal,
    "helicopter_rescue": build_helicopter_rescue,
}


if __name__ == "__main__":
    only = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else None
    for name, fn in BUILDERS.items():
        if only is None or only == name:
            fn()
