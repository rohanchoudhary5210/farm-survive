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

    mat_wood = ak.mat_wood("MAT_Barn_Wood", (0.25, 0.145, 0.075), (0.12, 0.068, 0.032),
                           grain_axis='Z', dirt=0.40, damp_z=0.55)
    mat_wood_dark = ak.mat_wood("MAT_Barn_Beam", (0.16, 0.095, 0.048), (0.09, 0.05, 0.025),
                                grain_axis='Y', dirt=0.42, damp_z=0.40)
    mat_tin = ak.mat_rusted_metal("MAT_Barn_TinRoof", (0.36, 0.37, 0.38),
                                  (0.28, 0.095, 0.032), rust_amt=0.62, bare_metallic=0.68)
    mat_iron = ak.mat_rusted_metal("MAT_Barn_Iron", (0.16, 0.15, 0.15),
                                   (0.28, 0.10, 0.035), rust_amt=0.65, bare_metallic=0.65)
    mat_conc = ak.mat_concrete("MAT_Barn_Floor", (0.36, 0.34, 0.29), stain_amt=0.45, damp_h=0.35)
    mat_hay = ak.mat_fabric("MAT_Barn_Hay", (0.58, 0.45, 0.16), dirt_amt=0.35, weave_scale=24.0, roughness=0.95)

    mats = [mat_wood, mat_wood_dark, mat_tin, mat_iron, mat_conc, mat_hay]
    I_WOOD, I_BEAM, I_TIN, I_IRON, I_CONC, I_HAY = range(6)

    bm = bmesh.new()

    # Dimensions: 12m wide (-6..+6), 10m deep (-5..+5), 7m tall at ridge
    W, D = 12.0, 10.0
    hx, hy = W * 0.5, D * 0.5
    z_floor = 0.12
    z_eave = 4.10
    z_peak = 7.00

    # 1. Floor slab
    ak.bmesh_box(bm, W + 0.16, D + 0.16, z_floor, center=(0, 0, z_floor * 0.5), mat_idx=I_CONC)

    # 2. Timber Posts & Frame Trusses (4 bays along Y: -4.9, -1.65, +1.65, +4.9)
    bay_ys = [-4.90, -1.63, 1.63, 4.90]
    for by in bay_ys:
        for sx in (-1.0, 1.0):
            ak.bmesh_box(bm, 0.22, 0.22, z_eave - z_floor,
                         center=(sx * (hx - 0.15), by, (z_floor + z_eave) * 0.5), mat_idx=I_BEAM)
        # Roof rafters meeting at ridge
        for sx in (-1.0, 1.0):
            p0 = Vector((sx * (hx + 0.20), by, z_eave - 0.10))
            p1 = Vector((0.0, by, z_peak))
            d_r = p1 - p0
            q_r = Vector((0, 0, 1)).rotation_difference(d_r.normalized())
            ak.bmesh_box(bm, 0.14, 0.16, d_r.length, center=tuple((p0 + p1) * 0.5),
                         rot=tuple(q_r.to_euler()), mat_idx=I_BEAM)
        # Collar tie beam
        ak.bmesh_box(bm, W - 0.6, 0.18, 0.20, center=(0, by, z_eave - 0.05), mat_idx=I_BEAM)

    # Ridge beam & purlins
    ak.bmesh_box(bm, 0.18, D + 0.4, 0.22, center=(0, 0, z_peak - 0.08), mat_idx=I_BEAM)
    for sx in (-1.0, 1.0):
        for frac in (0.25, 0.55, 0.82):
            px = sx * hx * (1.0 - frac)
            pz = z_eave + (z_peak - z_eave) * frac
            ak.bmesh_box(bm, 0.10, D + 0.3, 0.10, center=(px, 0, pz), mat_idx=I_BEAM)

    # 3. Plank Walls (Side walls -X/+X, Rear +Y gable, Front -Y around big sliding doorway 3.6m x 3.5m)
    wall_h = z_eave - z_floor
    ak.bmesh_box(bm, 0.10, D, wall_h, center=(-hx + 0.05, 0, z_floor + wall_h * 0.5), mat_idx=I_WOOD)
    ak.bmesh_box(bm, 0.10, D, wall_h, center=(hx - 0.05, 0, z_floor + wall_h * 0.5), mat_idx=I_WOOD)
    # Rear wall + gable triangle
    ak.bmesh_box(bm, W, 0.10, wall_h, center=(0, hy - 0.05, z_floor + wall_h * 0.5), mat_idx=I_WOOD)
    ak.bmesh_loft(bm, [
        [(-hx, hy - 0.09, z_eave), (hx, hy - 0.09, z_eave), (0, hy - 0.09, z_peak)],
        [(-hx, hy, z_eave), (hx, hy, z_eave), (0, hy, z_peak)],
    ], closed=True, cap_ends=True, mat_idx=I_WOOD)

    # Front wall (-Y) with big doorway (x in [-1.85, +1.85], z in [0.12, 3.62])
    for sx in (-1.0, 1.0):
        ak.bmesh_box(bm, 4.15, 0.10, wall_h, center=(sx * 3.925, -hy + 0.05, z_floor + wall_h * 0.5), mat_idx=I_WOOD)
    ak.bmesh_box(bm, 3.70, 0.10, z_eave - 3.62, center=(0, -hy + 0.05, (3.62 + z_eave) * 0.5), mat_idx=I_WOOD)
    # Front gable triangle
    ak.bmesh_loft(bm, [
        [(-hx, -hy, z_eave), (hx, -hy, z_eave), (0, -hy, z_peak)],
        [(-hx, -hy + 0.09, z_eave), (hx, -hy + 0.09, z_eave), (0, -hy + 0.09, z_peak)],
    ], closed=True, cap_ends=True, mat_idx=I_WOOD)

    # Sliding door iron track rail above front doorway
    ak.bmesh_box(bm, 7.2, 0.12, 0.10, center=(1.55, -hy - 0.12, 3.72), mat_idx=I_IRON)

    # 4. Corrugated Tin Roof Sheets (some sheets MISSING or BENT!)
    slope_len = math.hypot(hx + 0.25, z_peak - z_eave + 0.10)
    slope_ang = math.atan2(z_peak - z_eave + 0.10, hx + 0.25)
    # Split each roof slope into 5 sheets along Y (y = -5.1 .. +5.1, each ~2.04m wide)
    rng = random.Random(88)
    for sx in (-1.0, 1.0):
        cx_s = sx * (hx + 0.25) * 0.5
        cz_s = (z_eave - 0.05 + z_peak + 0.04) * 0.5
        for yi in range(5):
            # Missing sheets: skip (sx=-1, yi=2) and (sx=1, yi=1)
            if (sx < 0 and yi == 2) or (sx > 0 and yi == 1):
                continue
            cy_s = -4.08 + yi * 2.04
            bent = (sx < 0 and yi == 3) or (sx > 0 and yi == 4)
            def tin_z(u, v, vx, vy, b=bent):
                corr = 0.025 * math.sin(v * math.pi * 16.0)
                lift = 0.42 * max(0.0, u - 0.55) ** 1.5 if b else 0.0
                return corr + lift
            ak.bmesh_grid_sheet(
                bm, nx=4, ny=12, sx=slope_len, sy=2.06, z_fn=tin_z,
                center=(cx_s, cy_s, cz_s + (0.04 if bent else 0.0)),
                rot=(0.0, sx * slope_ang + (0.07 if bent else 0.0), 0.0),
                mat_idx=I_TIN, thickness=0.015
            )

    # 5. Hay Mounds & Bales on the Floor Inside
    hay_spots = [
        (-2.8, -1.5, 1.6, 1.4, 0.55),
        (-3.4, 1.8, 1.8, 1.6, 0.68),
        (2.4, 2.2, 1.7, 1.5, 0.60),
        (3.2, -0.8, 1.4, 1.2, 0.48),
        (-0.4, 3.0, 2.0, 1.4, 0.52),
    ]
    for idx_h, (hx_p, hy_p, rx, ry, rz) in enumerate(hay_spots):
        ak.bmesh_sphere(bm, rx, ry, rz, segs=12, rings=7,
                        center=(hx_p, hy_p, z_floor + rz * 0.42),
                        mat_idx=I_HAY, noise_amp=0.22, seed=400 + idx_h)

    barn_obj = ak.create_obj("barn_wooden_old", bm, mats=mats, sharp_deg=42.0)

    # 6. Separate Sliding Barn Door (`door_barn`) half-slid open on track (+X side)
    bm_d = bmesh.new()
    # Door size 3.80m wide x 3.50m tall, origin at its center-top/left edge slid open to x = +1.85
    ak.bmesh_box(bm_d, 3.80, 0.07, 3.48, center=(0, 0, 1.74), mat_idx=I_WOOD)
    # Cross X-bracing & frame boards
    for bz in (0.18, 1.74, 3.30):
        ak.bmesh_box(bm_d, 3.80, 0.11, 0.14, center=(0, -0.01, bz), mat_idx=I_BEAM)
    for bx in (-1.82, 0.0, 1.82):
        ak.bmesh_box(bm_d, 0.14, 0.11, 3.48, center=(bx, -0.01, 1.74), mat_idx=I_BEAM)
    # Diagonal brace
    p0 = Vector((-1.75, -0.03, 0.25))
    p1 = Vector((1.75, -0.03, 3.22))
    dd = p1 - p0
    qd = Vector((0, 0, 1)).rotation_difference(dd.normalized())
    ak.bmesh_box(bm_d, 0.13, 0.05, dd.length, center=tuple((p0 + p1) * 0.5),
                 rot=tuple(qd.to_euler()), mat_idx=I_BEAM)
    # Iron roller hangers at top
    for hx_r in (-1.35, 1.35):
        ak.bmesh_box(bm_d, 0.10, 0.08, 0.32, center=(hx_r, -0.02, 3.52), mat_idx=I_IRON)

    door_obj = ak.create_obj("door_barn", bm_d, mats=mats, parent=barn_obj,
                             location=(1.95, -hy - 0.12, z_floor), sharp_deg=42.0)

    ak.finalize_and_place(barn_obj, children=[door_obj])
    objs = [barn_obj, door_obj]
    ak.unwrap_and_bake(objs, "barn_wooden_old", tex_size=1024)
    ak.export_and_qa(objs, "barn_wooden_old.glb", budget_tris=10000, qa_views=True)


if __name__ == "__main__":
    build()
