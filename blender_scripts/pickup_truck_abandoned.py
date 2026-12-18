import math
import os
import sys
import random
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asset_kit as ak


def build():
    ak.reset_scene()

    # Materials
    mat_green = ak.mat_weathered_paint(
        "MAT_Pickup_Green", base_rgb=(0.075, 0.155, 0.085), fade_rgb=(0.16, 0.23, 0.15),
        rust_amt=0.30, mud_amt=0.68, mud_z=0.92, dust_amt=0.40, roughness=0.52
    )
    mat_rust = ak.mat_rusted_metal("MAT_Pickup_RustMetal", (0.20, 0.21, 0.22),
                                   (0.27, 0.095, 0.032), rust_amt=0.68, bare_metallic=0.72)
    mat_trim = ak.mat_plastic("MAT_Pickup_Trim", (0.08, 0.08, 0.085), 0.42, 0.68)
    mat_tire = ak.mat_rubber("MAT_Pickup_Tire", (0.055, 0.055, 0.06), 0.60, 0.30)
    mat_rim = ak.mat_rusted_metal("MAT_Pickup_Rim", (0.36, 0.36, 0.34),
                                  (0.25, 0.09, 0.03), rust_amt=0.45, bare_metallic=0.78)
    mat_tarp = ak.mat_fabric("MAT_Pickup_Tarp", (0.14, 0.24, 0.36), 0.48, 42.0, 0.72)
    mat_sack = ak.mat_fabric("MAT_Pickup_Sack", (0.42, 0.34, 0.21), 0.45, 34.0, 0.92)
    mat_head = ak.mat_glass("MAT_Pickup_Headlight", (0.55, 0.54, 0.48), alpha=0.85)
    mat_glass = ak.mat_glass("MAT_Pickup_Glass", (0.05, 0.075, 0.07), alpha=0.6)

    mats = [mat_green, mat_rust, mat_trim, mat_tire, mat_rim, mat_tarp, mat_sack, mat_head, mat_glass]
    (I_GREEN, I_RUST, I_TRIM, I_TIRE, I_RIM, I_TARP, I_SACK, I_HEAD, I_GLASS) = range(9)

    bm = bmesh.new()

    # Dimensions: 4.8m long (-2.40..+2.40), 1.8m wide (-0.90..+0.90), 1.9m tall
    fy, ry = -1.52, 1.38
    wr = 0.37
    tx = 0.76

    # 1. Chassis rails & underbody + dark wheel well inner liners
    for sx in (-0.42, 0.42):
        ak.bmesh_box(bm, 0.10, 4.55, 0.14, center=(sx, 0.0, 0.42), mat_idx=I_RUST)
    ak.bmesh_box(bm, 1.44, 2.00, 0.10, center=(0, -1.25, 0.48), mat_idx=I_TRIM)
    ak.bmesh_box(bm, 1.38, 0.90, 0.46, center=(0, fy, 0.72), mat_idx=I_TRIM)

    # 2. Front nose, grille, rusty bumper & headlights (left broken!)
    # Heavy rusty front steel bumper (slightly skewed/dented on left)
    ak.bmesh_box(bm, 1.82, 0.16, 0.18, center=(0.0, -2.32, 0.50),
                 rot=(0.0, math.radians(1.5), math.radians(-1.2)), mat_idx=I_RUST, bevel=0.015)
    # Front fascia & grille surround
    ak.bmesh_box(bm, 1.68, 0.18, 0.46, center=(0.0, -2.22, 0.88), mat_idx=I_GREEN, bevel=0.02)
    ak.bmesh_box(bm, 0.96, 0.08, 0.28, center=(0.0, -2.29, 0.90), mat_idx=I_TRIM, bevel=0.01)
    # Grille vertical slats
    for gx in (-0.34, -0.17, 0.0, 0.17, 0.34):
        ak.bmesh_box(bm, 0.035, 0.09, 0.25, center=(gx, -2.31, 0.90), mat_idx=I_RUST)

    # Right headlight (+X): intact bezel + cloudy glass
    ak.bmesh_box(bm, 0.24, 0.08, 0.16, center=(0.64, -2.28, 0.90), mat_idx=I_TRIM)
    ak.bmesh_box(bm, 0.20, 0.05, 0.12, center=(0.64, -2.31, 0.90), mat_idx=I_HEAD)

    # Left headlight (-X): BROKEN! Dark empty socket + jagged broken glass shards
    ak.bmesh_box(bm, 0.24, 0.09, 0.16, center=(-0.64, -2.27, 0.90), mat_idx=I_TRIM)
    ak.bmesh_box(bm, 0.18, 0.06, 0.12, center=(-0.64, -2.24, 0.90), mat_idx=I_RUST)
    for sh_x, sh_z, ang in [(-0.70, 0.94, 0.4), (-0.58, 0.86, -0.6), (-0.64, 0.85, 0.2)]:
        ak.bmesh_box(bm, 0.05, 0.015, 0.04, center=(sh_x, -2.31, sh_z),
                     rot=(0.15, ang, 0.2), mat_idx=I_GLASS)

    # Bonnet (y = -2.25 .. -1.24)
    ak.bmesh_box(bm, 1.54, 1.02, 0.12, center=(0.0, -1.74, 1.18),
                 rot=(math.radians(4.0), 0, 0), mat_idx=I_GREEN, bevel=0.025)

    # Front fenders & wheel arches + running boards
    for sx in (-1.0, 1.0):
        ak.bmesh_box(bm, 0.14, 0.34, 0.56, center=(sx * 0.80, -2.06, 0.86), mat_idx=I_GREEN, bevel=0.02)
        ak.bmesh_box(bm, 0.14, 0.80, 0.24, center=(sx * 0.80, -1.52, 1.06), mat_idx=I_GREEN, bevel=0.02)
        ak.bmesh_box(bm, 0.14, 0.24, 0.58, center=(sx * 0.80, -1.08, 0.88), mat_idx=I_GREEN, bevel=0.02)
        # Running board step under cab doors
        ak.bmesh_box(bm, 0.16, 0.96, 0.05, center=(sx * 0.83, -0.60, 0.50), mat_idx=I_RUST)
        # Rear cab corner pillar (behind doors)
        ak.bmesh_box(bm, 0.12, 0.16, 1.24, center=(sx * 0.80, -0.26, 1.22), mat_idx=I_GREEN, bevel=0.015)
        # A-pillar (connects bonnet cowl y=-1.14, z=1.22 cleanly up/back to roof y=-0.92, z=1.84)
        p_cowl = Vector((sx * 0.76, -1.14, 1.22))
        p_roof = Vector((sx * 0.74, -0.92, 1.84))
        d_ap = p_roof - p_cowl
        q_ap = Vector((0, 0, 1)).rotation_difference(d_ap.normalized())
        ak.bmesh_box(bm, 0.075, 0.085, d_ap.length, center=tuple((p_cowl + p_roof) * 0.5),
                     rot=tuple(q_ap.to_euler()), mat_idx=I_GREEN, bevel=0.01)
        # Smooth continuous wheel arch flare strip (front + rear)
        for wy in (fy, ry):
            arch_rings = []
            for ai in range(11):
                am = math.pi * (0.04 + 0.92 * ai / 10.0)
                ay = wy - math.cos(am) * 0.44
                az = 0.39 + math.sin(am) * 0.44
                ay_o = wy - math.cos(am) * 0.48
                az_o = 0.39 + math.sin(am) * 0.48
                arch_rings.append([
                    (sx * 0.80, ay, az),
                    (sx * 0.87, ay, az),
                    (sx * 0.87, ay_o, az_o),
                    (sx * 0.80, ay_o, az_o),
                ])
            ak.bmesh_loft(bm, arch_rings, closed=True, cap_ends=True, mat_idx=I_TRIM)

    # Cab roof & back wall + front windscreen & rear window
    ak.bmesh_box(bm, 1.56, 0.76, 0.07, center=(0.0, -0.56, 1.86), mat_idx=I_GREEN, bevel=0.025)
    ak.bmesh_box(bm, 1.52, 0.10, 0.70, center=(0.0, -0.24, 0.92), mat_idx=I_GREEN)
    ak.bmesh_box(bm, 1.44, 0.08, 0.14, center=(0.0, -0.24, 1.77), mat_idx=I_GREEN)
    # Rear cab window + Front windscreen (exact fit between cowl y=-1.14,z=1.22 and roof y=-0.92,z=1.84)
    ak.bmesh_box(bm, 1.24, 0.02, 0.48, center=(0.0, -0.24, 1.49), mat_idx=I_GLASS)
    ak.bmesh_loft(bm, [
        [(-0.72, -1.13, 1.22), (0.0, -1.15, 1.22), (0.72, -1.13, 1.22)],
        [(-0.70, -0.92, 1.84), (0.0, -0.94, 1.84), (0.70, -0.92, 1.84)],
    ], closed=False, mat_idx=I_GLASS)

    # Cab interior (dash, bench seat, Indian RHD steering wheel at +X)
    ak.bmesh_box(bm, 1.44, 0.36, 0.38, center=(0.0, -1.06, 0.98), mat_idx=I_TRIM, bevel=0.02)
    ak.bmesh_cyl(bm, 0.03, 0.03, 0.28, segs=8, center=(0.38, -0.84, 1.08),
                 axis='Y', rot=(math.radians(-26), 0, 0), mat_idx=I_TRIM)
    ak.bmesh_tube(bm, [
        (0.38 + 0.17 * math.cos(a), -0.72 - 0.06 * math.sin(a), 1.15 + 0.17 * math.sin(a))
        for a in [2 * math.pi * i / 14 for i in range(14)]
    ], radius=0.018, segs=6, closed=True, mat_idx=I_TRIM)
    # Bench seat
    ak.bmesh_box(bm, 1.38, 0.48, 0.16, center=(0.0, -0.54, 0.72), mat_idx=I_TRIM, bevel=0.02)
    ak.bmesh_box(bm, 1.36, 0.15, 0.56, center=(0.0, -0.34, 1.02), mat_idx=I_TRIM, bevel=0.02)

    # 3. Open Cargo Bed (y = -0.14 .. +2.34)
    # Bed floor + corrugation ribs
    ak.bmesh_box(bm, 1.66, 2.48, 0.08, center=(0.0, 1.10, 0.70), mat_idx=I_GREEN)
    for rx in (-0.60, -0.36, -0.12, 0.12, 0.36, 0.60):
        ak.bmesh_box(bm, 0.05, 2.38, 0.03, center=(rx, 1.10, 0.75), mat_idx=I_RUST)
    # Bed front wall
    ak.bmesh_box(bm, 1.68, 0.08, 0.56, center=(0.0, -0.10, 1.00), mat_idx=I_GREEN, bevel=0.015)
    # Bed side walls + vertical exterior ribs + top rail
    for sx in (-1.0, 1.0):
        ak.bmesh_box(bm, 0.08, 2.48, 0.56, center=(sx * 0.82, 1.10, 1.00), mat_idx=I_GREEN, bevel=0.015)
        ak.bmesh_box(bm, 0.11, 2.50, 0.06, center=(sx * 0.82, 1.10, 1.29), mat_idx=I_GREEN, bevel=0.01)
        for rib_y in (0.15, 0.75, 1.38, 2.02):
            ak.bmesh_box(bm, 0.04, 0.07, 0.50, center=(sx * 0.87, rib_y, 0.99), mat_idx=I_GREEN)
        # Inner wheel hump inside bed
        ak.bmesh_box(bm, 0.26, 0.76, 0.26, center=(sx * 0.67, ry, 0.86), mat_idx=I_GREEN, bevel=0.02)

    # Tailgate + Rusty Rear Bumper + Taillights
    ak.bmesh_box(bm, 1.64, 0.08, 0.54, center=(0.0, 2.30, 1.00), mat_idx=I_GREEN, bevel=0.015)
    ak.bmesh_box(bm, 1.80, 0.14, 0.16, center=(0.0, 2.36, 0.50), mat_idx=I_RUST, bevel=0.015)
    for sx in (-1.0, 1.0):
        ak.bmesh_box(bm, 0.12, 0.06, 0.26, center=(sx * 0.84, 2.34, 0.84), mat_idx=I_TRIM)

    # 4. Cargo in the Bed: Two Plump Grain Sacks + Draped Weathered Tarp!
    # Sack 1 & Sack 2 (front-left of bed)
    for sx, sy, sz, rot_z in [(-0.36, 0.42, 0.88, 0.35), (0.18, 0.32, 0.86, -0.45)]:
        ak.bmesh_sphere(bm, 0.26, 0.34, 0.16, segs=12, rings=8,
                        center=(sx, sy, sz), rot=(0.05, -0.05, rot_z),
                        mat_idx=I_SACK, noise_amp=0.08, seed=int(abs(sx * 100)))
        # Tied neck knob
        ak.bmesh_cyl(bm, 0.07, 0.04, 0.10, segs=8,
                     center=(sx + 0.25 * math.sin(rot_z), sy + 0.25 * math.cos(rot_z), sz + 0.05),
                     axis='Y', rot=(0.2, 0, rot_z), mat_idx=I_SACK)

    # Draped Tarp covering cargo mound at rear-right of bed
    def tarp_z(u, v, vx, vy):
        # Mound over hidden crate/gear + folded edges
        mound = 0.28 * math.exp(-((u - 0.55) ** 2 / 0.14 + (v - 0.55) ** 2 / 0.16))
        folds = 0.03 * math.sin(u * 18.0 + v * 7.0) + 0.02 * math.cos(v * 14.0)
        edge_drop = -0.10 * ((2 * abs(u - 0.5)) ** 3 + (2 * abs(v - 0.5)) ** 3)
        return max(0.0, mound + folds + edge_drop + 0.05)

    ak.bmesh_grid_sheet(bm, nx=12, ny=12, sx=1.18, sy=1.45, z_fn=tarp_z,
                        center=(0.12, 1.38, 0.78), rot=(0, 0, math.radians(-6)),
                        mat_idx=I_TARP, thickness=0.015)

    # 5. Four Wheels
    for sx in (-1.0, 1.0):
        for wy in (fy, ry):
            ak.bmesh_wheel(bm, radius=wr, width=0.23, tire_thick=0.12, rim_radius=0.23,
                           segs=18, center=(sx * tx, wy, wr), axis='X',
                           mat_tire=I_TIRE, mat_rim=I_RIM, flat=False)

    truck_obj = ak.create_obj("pickup_truck_abandoned", bm, mats=mats, sharp_deg=42.0)

    # 6. Separate Doors: door_left (-X) and door_right (+X)
    children = []
    for side_name, sx, open_deg in [("door_left", -1.0, 8.0), ("door_right", 1.0, -14.0)]:
        bm_d = bmesh.new()
        hx, hy = sx * 0.80, -1.08
        # Door lower panel (y = 0 .. +0.76 from hinge)
        ak.bmesh_box(bm_d, 0.09, 0.76, 0.62, center=(0.0, 0.38, 0.89), mat_idx=I_GREEN, bevel=0.015)
        # Window frame pillars & top header matching cab A-pillar slope (cowl y=0 -> roof y=0.18)
        ak.bmesh_box(bm_d, 0.04, 0.05, 0.62, center=(-sx * 0.02, 0.74, 1.52), mat_idx=I_GREEN)
        ak.bmesh_box(bm_d, 0.04, 0.56, 0.05, center=(-sx * 0.02, 0.46, 1.83), mat_idx=I_GREEN)
        p0_d = Vector((-sx * 0.02, 0.02, 1.20))
        p1_d = Vector((-sx * 0.02, 0.18, 1.83))
        d_d = p1_d - p0_d
        q_d = Vector((0, 0, 1)).rotation_difference(d_d.normalized())
        ak.bmesh_box(bm_d, 0.04, 0.05, d_d.length, center=tuple((p0_d + p1_d) * 0.5),
                     rot=tuple(q_d.to_euler()), mat_idx=I_GREEN)
        # Door handle & rugged wing mirror
        ak.bmesh_box(bm_d, 0.05, 0.13, 0.04, center=(sx * 0.05, 0.62, 1.08), mat_idx=I_TRIM)
        ak.bmesh_box(bm_d, 0.03, 0.03, 0.12, center=(sx * 0.07, 0.08, 1.24), mat_idx=I_RUST)
        ak.bmesh_box(bm_d, 0.10, 0.07, 0.16, center=(sx * 0.12, 0.08, 1.32), mat_idx=I_TRIM, bevel=0.01)
        # Window glass (alpha 0.6)
        ak.bmesh_loft(bm_d, [
            [(-sx * 0.02, 0.03, 1.20), (-sx * 0.02, 0.73, 1.20)],
            [(-sx * 0.02, 0.18, 1.82), (-sx * 0.02, 0.73, 1.82)],
        ], closed=False, mat_idx=I_GLASS)

        bmesh.ops.transform(bm_d, matrix=Matrix.Rotation(math.radians(open_deg), 4, 'Z'),
                            verts=list(bm_d.verts))
        d_obj = ak.create_obj(side_name, bm_d, mats=mats, parent=truck_obj,
                              location=(hx, hy, 0.0), sharp_deg=42.0)
        children.append(d_obj)

    ak.finalize_and_place(truck_obj, children=children)
    objs = [truck_obj] + children
    ak.unwrap_and_bake(objs, "pickup_truck_abandoned", tex_size=1024)
    ak.export_and_qa(objs, "pickup_truck_abandoned.glb", budget_tris=12000, qa_views=True)


if __name__ == "__main__":
    build()
