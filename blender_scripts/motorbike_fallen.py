import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asset_kit as ak


def build():
    ak.reset_scene()

    mat_paint = ak.mat_weathered_paint(
        "MAT_Moto_Paint", base_rgb=(0.38, 0.055, 0.045), fade_rgb=(0.48, 0.16, 0.12),
        rust_amt=0.22, mud_amt=0.35, mud_z=0.35, dust_amt=0.45, roughness=0.42
    )
    mat_chrome = ak.mat_rusted_metal("MAT_Moto_Chrome", (0.56, 0.57, 0.58),
                                     (0.28, 0.11, 0.04), rust_amt=0.32, bare_metallic=0.88, roughness=0.28)
    mat_frame = ak.mat_plastic("MAT_Moto_Black", (0.07, 0.07, 0.075), 0.40, 0.62)
    mat_tire = ak.mat_rubber("MAT_Moto_Tire", (0.055, 0.055, 0.06), 0.45, 0.25)
    mat_head = ak.mat_glass("MAT_Moto_Headlight", (0.55, 0.55, 0.50), alpha=0.85)

    mats = [mat_paint, mat_chrome, mat_frame, mat_tire, mat_head]
    I_PAINT, I_CHROME, I_BLACK, I_TIRE, I_HEAD = range(5)

    bm = bmesh.new()

    # Build bike upright first (2.0m long -Y front, 0.78m wide, 1.10m tall), then lay on its side!
    wr = 0.29
    fy, ry = -0.66, 0.66

    # 1. Wheels (5-spoke alloy style)
    for wy in (fy, ry):
        ak.bmesh_wheel(bm, radius=wr, width=0.095, tire_thick=0.075, rim_radius=0.20,
                       segs=18, center=(0, wy, wr), axis='X',
                       mat_tire=I_TIRE, mat_rim=I_BLACK, hub_depth=0.03)
        for sp_i in range(5):
            a = 2 * math.pi * sp_i / 5.0
            ak.bmesh_box(bm, 0.025, 0.022, 0.18,
                         center=(0, wy + 0.11 * math.cos(a), wr + 0.11 * math.sin(a)),
                         rot=(a - math.pi / 2.0, 0, 0), mat_idx=I_CHROME)

    # 2. Mudguards (front & rear curved shells)
    for wy, a0_d, a1_d in ((fy, 25, 145), (ry, 15, 125)):
        rings = []
        for i in range(9):
            a = math.radians(a0_d + (a1_d - a0_d) * i / 8.0)
            r0, r1 = wr + 0.035, wr + 0.052
            cy0, cz0 = wy + math.cos(a) * r0, wr + math.sin(a) * r0
            cy1, cz1 = wy + math.cos(a) * r1, wr + math.sin(a) * r1
            rings.append([(-0.055, cy0, cz0), (0.055, cy0, cz0), (0.055, cy1, cz1), (-0.055, cy1, cz1)])
        ak.bmesh_loft(bm, rings, closed=True, cap_ends=True, mat_idx=I_PAINT)

    # 3. Front Telescopic Forks, Headlight Cowl, Speedo & Handlebars (with 1 BROKEN mirror!)
    for sx in (-0.095, 0.095):
        ak.bmesh_tube(bm, [(sx, fy, wr), (sx, -0.36, 0.88)], radius=0.020, segs=8, mat_idx=I_CHROME)
    ak.bmesh_box(bm, 0.22, 0.08, 0.06, center=(0, -0.38, 0.86), mat_idx=I_BLACK)
    # Headlamp cowling + lens
    ak.bmesh_box(bm, 0.22, 0.18, 0.20, center=(0, -0.50, 0.78),
                 rot=(math.radians(-16), 0, 0), mat_idx=I_PAINT, bevel=0.03)
    ak.bmesh_cyl(bm, 0.075, 0.075, 0.04, segs=12, center=(0, -0.58, 0.77), axis='Y', mat_idx=I_HEAD)
    # Handlebars (width ~0.76m)
    ak.bmesh_tube(bm, [
        (-0.38, -0.28, 0.94),
        (-0.14, -0.35, 0.94),
        (0.0, -0.37, 0.90),
        (0.14, -0.35, 0.94),
        (0.38, -0.28, 0.94),
    ], radius=0.015, segs=8, mat_idx=I_CHROME)
    for sx in (-1.0, 1.0):
        ak.bmesh_cyl(bm, 0.021, 0.021, 0.12, segs=8, center=(sx * 0.33, -0.295, 0.94),
                     axis='X', rot=(0, 0, sx * math.radians(-16)), mat_idx=I_TIRE)
    # Left mirror intact (top ~1.10m!)
    ak.bmesh_tube(bm, [(-0.22, -0.33, 0.95), (-0.26, -0.32, 1.07)], radius=0.007, segs=6, mat_idx=I_BLACK)
    ak.bmesh_box(bm, 0.11, 0.025, 0.065, center=(-0.27, -0.31, 1.08), mat_idx=I_BLACK, bevel=0.008)
    # Right mirror BROKEN (snapped stub only!)
    ak.bmesh_tube(bm, [(0.22, -0.33, 0.95), (0.24, -0.32, 1.00)], radius=0.007, segs=6, mat_idx=I_BLACK)

    # 4. Frame, Fuel Tank, Long Seat, Engine, Exhaust, Crash Guard
    # Frame spine & rear swingarm
    ak.bmesh_tube(bm, [(0, -0.38, 0.78), (0, 0.05, 0.68), (0, 0.72, 0.74)], radius=0.022, segs=8, mat_idx=I_BLACK)
    ak.bmesh_tube(bm, [(-0.08, 0.05, 0.34), (-0.08, ry, wr)], radius=0.018, segs=6, mat_idx=I_BLACK)
    ak.bmesh_tube(bm, [(0.08, 0.05, 0.34), (0.08, ry, wr)], radius=0.018, segs=6, mat_idx=I_BLACK)
    # Twin rear shock springs
    for sx in (-0.095, 0.095):
        ak.bmesh_tube(bm, [(sx, 0.56, 0.36), (sx, 0.42, 0.72)], radius=0.022, segs=8, mat_idx=I_CHROME)

    # Fuel tank (sculpted lofted commuter tank)
    tank_profs = []
    for y, hw, zb, zt in [
        (-0.34, 0.14, 0.68, 0.90),
        (-0.18, 0.17, 0.68, 0.92),
        (0.02, 0.14, 0.66, 0.84),
        (0.12, 0.10, 0.68, 0.78),
    ]:
        tank_profs.append([
            (-hw, y, zb), (-hw, y, zt - 0.04), (0.0, y, zt + 0.02),
            (hw, y, zt - 0.04), (hw, y, zb),
        ])
    ak.bmesh_loft(bm, tank_profs, closed=True, cap_ends=True, mat_idx=I_PAINT)

    # Long flat padded seat + rear grab rail & tail lamp
    ak.bmesh_box(bm, 0.24, 0.68, 0.11, center=(0, 0.45, 0.76),
                 rot=(math.radians(-4), 0, 0), mat_idx=I_TIRE, bevel=0.03)
    ak.bmesh_box(bm, 0.18, 0.24, 0.12, center=(0, 0.78, 0.72), mat_idx=I_PAINT, bevel=0.02)
    ak.bmesh_tube(bm, [(-0.11, 0.68, 0.81), (-0.11, 0.86, 0.82), (0.11, 0.86, 0.82), (0.11, 0.68, 0.81)],
                  radius=0.012, segs=6, mat_idx=I_CHROME)

    # Engine block + Cooling fins + Crash guard + Exhaust pipe (+X)
    ak.bmesh_box(bm, 0.22, 0.30, 0.22, center=(0, -0.08, 0.41), mat_idx=I_CHROME, bevel=0.025)
    for fz in range(5):
        ak.bmesh_box(bm, 0.18, 0.18, 0.015, center=(0, -0.22 + fz * 0.012, 0.52 + fz * 0.03),
                     rot=(math.radians(-22), 0, 0), mat_idx=I_BLACK)
    # Front crash guard bar
    ak.bmesh_tube(bm, [(-0.24, -0.32, 0.56), (-0.24, -0.34, 0.40), (0.24, -0.34, 0.40), (0.24, -0.32, 0.56)],
                  radius=0.014, segs=6, mat_idx=I_CHROME)
    # Exhaust header + muffler on right (+X)
    ak.bmesh_tube(bm, [(0.05, -0.26, 0.48), (0.13, -0.28, 0.30), (0.14, 0.15, 0.26), (0.14, 0.74, 0.30)],
                  radius=0.032, segs=8, mat_idx=I_CHROME)

    # Lay motorbike down on its right (+X) side (~80 deg roll) resting cleanly on ground!
    lay_m = Matrix.Rotation(math.radians(80.0), 4, 'Y')
    bmesh.ops.transform(bm, matrix=lay_m, verts=list(bm.verts))

    moto_obj = ak.create_obj("motorbike_fallen", bm, mats=mats, sharp_deg=42.0)
    ak.finalize_and_place(moto_obj)

    objs = [moto_obj]
    ak.unwrap_and_bake(objs, "motorbike_fallen", tex_size=1024)
    ak.export_and_qa(objs, "motorbike_fallen.glb", budget_tris=6000, qa_views=True)


if __name__ == "__main__":
    build()
