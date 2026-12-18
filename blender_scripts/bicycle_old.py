import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asset_kit as ak


def _spoked_wheel(bm, center, radius, mat_tire, mat_rim, mat_spoke, flat=False):
    """Build a hollow-center spoked bicycle wheel (thin tire + hollow steel rim + central hub + spokes)."""
    cx, cy, cz = center
    # Hollow outer tire + rim ring (no solid disc!)
    r_rim_in = radius - 0.050
    r_rim_out = radius - 0.032
    prof_tire = [
        (r_rim_out, -0.018), (radius - 0.008, -0.022), (radius, -0.012),
        (radius, 0.012), (radius - 0.008, 0.022), (r_rim_out, 0.018),
    ]
    v_tire = ak.bmesh_lathe(bm, prof_tire, segs=22, center=(0, 0, 0), axis='X',
                            mat_idx=mat_tire, close_caps=False)
    # Connect prof_tire inner edge cleanly by closing the tire cross-section loop
    prof_rim = [
        (r_rim_in, -0.014), (r_rim_out, -0.018), (r_rim_out, 0.018), (r_rim_in, 0.014),
    ]
    v_rim = ak.bmesh_lathe(bm, prof_rim, segs=22, center=(0, 0, 0), axis='X',
                           mat_idx=mat_rim, close_caps=False)
    if flat:
        cut_z = -radius * 0.78
        for v in v_tire:
            if v.co.z < cut_z:
                v.co.z = cut_z + (v.co.z - cut_z) * 0.12
    ak.bmesh_transform_verts(bm, v_tire + v_rim, center) if hasattr(ak, 'bmesh_transform_verts') else bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(center)), verts=v_tire + v_rim)
    # Small central hub
    ak.bmesh_cyl(bm, 0.022, 0.022, 0.085, segs=10, center=center, axis='X', mat_idx=mat_rim)
    # Radial spokes (12 spokes alternating slight left/right hub flange)
    r_inner = 0.018
    r_outer = r_rim_in + 0.004
    for i in range(12):
        a = 2 * math.pi * i / 12.0
        sy = math.cos(a)
        sz = math.sin(a)
        off_x = 0.022 if (i % 2 == 0) else -0.022
        if flat and sz < -0.78:
            sz = -0.78
        ak.bmesh_tube(bm, [
            (cx + off_x, cy + sy * r_inner, cz + sz * r_inner),
            (cx, cy + sy * r_outer, cz + sz * r_outer),
        ], radius=0.003, segs=4, mat_idx=mat_spoke)


def build():
    ak.reset_scene()

    mat_black = ak.mat_weathered_paint(
        "MAT_Bike_Black", base_rgb=(0.014, 0.014, 0.016), fade_rgb=(0.035, 0.035, 0.038),
        rust_amt=0.24, mud_amt=0.28, mud_z=0.30, dust_amt=0.22, roughness=0.45
    )
    mat_rust = ak.mat_rusted_metal("MAT_Bike_Rust", (0.28, 0.27, 0.25),
                                   (0.28, 0.09, 0.03), rust_amt=0.65, bare_metallic=0.65)
    mat_chain = ak.mat_rusted_metal("MAT_Bike_Chain", (0.16, 0.10, 0.06),
                                    (0.32, 0.11, 0.035), rust_amt=0.85, bare_metallic=0.40)
    mat_tire = ak.mat_rubber("MAT_Bike_Tire", (0.06, 0.06, 0.065), 0.45, 0.22)
    mat_seat = ak.mat_fabric("MAT_Bike_Saddle", (0.14, 0.08, 0.045), 0.42, 24.0, 0.85)

    mats = [mat_black, mat_rust, mat_chain, mat_tire, mat_seat]
    I_BLACK, I_RUST, I_CHAIN, I_TIRE, I_SEAT = range(5)

    bm = bmesh.new()

    wr = 0.34
    fy, ry = -0.58, 0.58
    # Rear tyre is FLAT -> drops slightly at rear
    _spoked_wheel(bm, (0, fy, wr), wr, I_TIRE, I_RUST, I_RUST, flat=False)
    _spoked_wheel(bm, (0, ry, wr - 0.035), wr, I_TIRE, I_RUST, I_RUST, flat=True)

    # Classic Indian Roadster Double-Top-Tube Frame
    p_bb = (0.0, 0.08, 0.29)       # bottom bracket
    p_seat_top = (0.0, 0.22, 0.77) # seat post junction
    p_head_top = (0.0, -0.38, 0.82)
    p_head_bot = (0.0, -0.43, 0.68)
    p_rear_ax = (0.0, ry, wr - 0.035)
    p_front_ax = (0.0, fy, wr)

    # Double horizontal top bars!
    ak.bmesh_tube(bm, [p_head_top, p_seat_top], radius=0.015, segs=6, mat_idx=I_BLACK)
    ak.bmesh_tube(bm, [(0.0, -0.40, 0.76), (0.0, 0.20, 0.71)], radius=0.014, segs=6, mat_idx=I_BLACK)
    # Down tube & seat tube
    ak.bmesh_tube(bm, [p_head_bot, p_bb], radius=0.016, segs=6, mat_idx=I_BLACK)
    ak.bmesh_tube(bm, [p_bb, p_seat_top], radius=0.016, segs=6, mat_idx=I_BLACK)
    # Head tube
    ak.bmesh_tube(bm, [p_head_bot, p_head_top], radius=0.020, segs=8, mat_idx=I_BLACK)
    # Front fork & rear stays
    for sx in (-0.055, 0.055):
        ak.bmesh_tube(bm, [(sx * 0.6, -0.43, 0.68), (sx, fy, wr)], radius=0.011, segs=5, mat_idx=I_BLACK)
        ak.bmesh_tube(bm, [(sx * 0.5, 0.21, 0.75), (sx, ry, wr - 0.035)], radius=0.009, segs=5, mat_idx=I_BLACK)
        ak.bmesh_tube(bm, [(sx * 0.5, 0.08, 0.29), (sx, ry, wr - 0.035)], radius=0.010, segs=5, mat_idx=I_BLACK)

    # Sweeping Indian Roadster Handlebars
    ak.bmesh_tube(bm, [p_head_top, (0.0, -0.34, 0.96)], radius=0.012, segs=6, mat_idx=I_RUST)
    ak.bmesh_tube(bm, [
        (-0.26, -0.18, 0.96), (-0.20, -0.30, 0.98), (0.0, -0.34, 0.96),
        (0.20, -0.30, 0.98), (0.26, -0.18, 0.96),
    ], radius=0.011, segs=6, mat_idx=I_RUST)
    for sx in (-1.0, 1.0):
        ak.bmesh_cyl(bm, 0.016, 0.016, 0.11, segs=6, center=(sx * 0.24, -0.22, 0.965),
                     axis='Y', rot=(0, 0, sx * math.radians(24)), mat_idx=I_TIRE)

    # Mudguards (front & rear)
    for wy, wz, a0, a1 in ((fy, wr, 25, 145), (ry, wr - 0.035, 25, 145)):
        rings = []
        for i in range(9):
            a = math.radians(a0 + (a1 - a0) * i / 8.0)
            r0, r1 = wr + 0.025, wr + 0.035
            rings.append([
                (-0.032, wy + math.cos(a) * r0, wz + math.sin(a) * r0),
                (0.032, wy + math.cos(a) * r0, wz + math.sin(a) * r0),
                (0.032, wy + math.cos(a) * r1, wz + math.sin(a) * r1),
                (-0.032, wy + math.cos(a) * r1, wz + math.sin(a) * r1),
            ])
        ak.bmesh_loft(bm, rings, closed=True, cap_ends=True, mat_idx=I_BLACK)

    # Leather/Spring Saddle
    ak.bmesh_tube(bm, [p_seat_top, (0.0, 0.24, 0.87)], radius=0.012, segs=6, mat_idx=I_RUST)
    ak.bmesh_box(bm, 0.18, 0.24, 0.06, center=(0.0, 0.25, 0.90), mat_idx=I_SEAT, bevel=0.02)

    # Heavy Rear Carrier Rack (over rear mudguard)
    ak.bmesh_tube(bm, [
        (-0.08, 0.25, 0.74), (-0.08, 0.80, 0.73),
        (0.08, 0.80, 0.73), (0.08, 0.25, 0.74),
    ], radius=0.008, segs=5, mat_idx=I_BLACK)
    for cy_r in (0.36, 0.50, 0.64, 0.76):
        ak.bmesh_tube(bm, [(-0.08, cy_r, 0.735), (0.08, cy_r, 0.735)], radius=0.006, segs=4, mat_idx=I_BLACK)
    for sx in (-0.08, 0.08):
        ak.bmesh_tube(bm, [(sx, 0.75, 0.73), (sx * 0.7, ry, wr - 0.035)], radius=0.007, segs=4, mat_idx=I_BLACK)

    # Rusty Crankset, Pedals & Chain (+X side)
    ak.bmesh_cyl(bm, 0.095, 0.095, 0.012, segs=12, center=(0.045, 0.08, 0.29), axis='X', mat_idx=I_CHAIN)
    for sx, pz in ((-0.08, 0.16), (0.08, 0.42)):
        ak.bmesh_tube(bm, [(sx * 0.5, 0.08, 0.29), (sx, 0.08, pz)], radius=0.009, segs=5, mat_idx=I_RUST)
        ak.bmesh_box(bm, 0.08, 0.06, 0.022, center=(sx * 1.4, 0.08, pz), mat_idx=I_TIRE)
    # Rusty Chain Loop (upper & lower chain runs from front chainring to rear cog!)
    ak.bmesh_tube(bm, [
        (0.045, 0.08, 0.38),
        (0.045, ry, wr - 0.035 + 0.035),
        (0.045, ry + 0.03, wr - 0.035),
        (0.045, ry, wr - 0.035 - 0.035),
        (0.045, 0.08, 0.20),
        (0.045, 0.04, 0.29),
    ], radius=0.009, segs=5, closed=True, mat_idx=I_CHAIN)

    # Kickstand propping bike slightly
    ak.bmesh_tube(bm, [(-0.05, 0.16, 0.26), (-0.18, 0.22, 0.0)], radius=0.008, segs=5, mat_idx=I_RUST)

    bike_obj = ak.create_obj("bicycle_old", bm, mats=mats, sharp_deg=42.0)
    ak.finalize_and_place(bike_obj)

    objs = [bike_obj]
    ak.unwrap_and_bake(objs, "bicycle_old", tex_size=1024)
    ak.export_and_qa(objs, "bicycle_old.glb", budget_tris=4000, qa_views=True)


if __name__ == "__main__":
    build()
