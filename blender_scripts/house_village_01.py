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

    mat_wall = ak.mat_plaster_brick(
        "MAT_House_Wall", plaster_rgb=(0.76, 0.67, 0.44), brick_rgb=(0.44, 0.16, 0.095),
        damp_h=0.75, wall_h=3.15, patch_amt=0.34, soot_top=0.45
    )
    mat_concrete = ak.mat_concrete("MAT_House_Concrete", (0.44, 0.42, 0.38), stain_amt=0.45, damp_h=0.45)
    mat_wood = ak.mat_wood("MAT_House_Wood", (0.24, 0.14, 0.07), (0.13, 0.075, 0.035),
                           grain_axis='Z', dirt=0.38, damp_z=0.35)
    mat_iron = ak.mat_rusted_metal("MAT_House_Iron", (0.15, 0.15, 0.16),
                                   (0.28, 0.10, 0.035), rust_amt=0.62, bare_metallic=0.60)
    mat_tank = ak.mat_rusted_metal("MAT_House_Tank", (0.52, 0.54, 0.56),
                                   (0.28, 0.11, 0.04), rust_amt=0.28, bare_metallic=0.85, roughness=0.36)

    mats = [mat_wall, mat_concrete, mat_wood, mat_iron, mat_tank]
    I_WALL, I_CONC, I_WOOD, I_IRON, I_TANK = range(5)

    bm = bmesh.new()

    # House dimensions: 8.0m wide (x: -4..+4), 7.0m deep (y: -3.5..+3.5), wall thickness 0.25m
    W, D = 8.0, 7.0
    hx, hy = W * 0.5, D * 0.5
    wt = 0.25
    z_floor = 0.16
    z_wall_top = 3.06
    wall_h = z_wall_top - z_floor  # 2.90m interior clearance

    # 1. Plinth / Floor Slab + Front Doorstep
    ak.bmesh_box(bm, W + 0.16, D + 0.16, z_floor, center=(0, 0, z_floor * 0.5), mat_idx=I_CONC)
    ak.bmesh_box(bm, 1.40, 0.48, z_floor * 0.65, center=(0, -hy - 0.24, z_floor * 0.325), mat_idx=I_CONC)

    # 2. Back Wall (+Y), Left Wall (-X), Right Wall (+X)
    ak.bmesh_box(bm, W, wt, wall_h, center=(0, hy - wt * 0.5, z_floor + wall_h * 0.5), mat_idx=I_WALL)
    ak.bmesh_box(bm, wt, D - 2 * wt, wall_h, center=(-hx + wt * 0.5, 0, z_floor + wall_h * 0.5), mat_idx=I_WALL)
    ak.bmesh_box(bm, wt, D - 2 * wt, wall_h, center=(hx - wt * 0.5, 0, z_floor + wall_h * 0.5), mat_idx=I_WALL)

    # 3. Front Wall (-Y) with Doorway (1.0m wide x 2.1m tall) & Two Windows with Iron Grills
    # Doorway: x in [-0.50, +0.50], z in [0.16, 2.26]
    # Left Window: x in [-2.85, -1.65] (w=1.20), z in [1.00, 2.15] (h=1.15)
    # Right Window: x in [+1.65, +2.85] (w=1.20), z in [1.00, 2.15] (h=1.15)
    fw_y = -hy + wt * 0.5
    # Solid pillar strips between openings
    front_pillars = [
        (-4.00, -2.85),  # far left corner
        (-1.65, -0.50),  # between left window & door
        (0.50, 1.65),    # between door & right window
        (2.85, 4.00),    # far right corner
    ]
    for x0, x1 in front_pillars:
        ak.bmesh_box(bm, x1 - x0, wt, wall_h, center=((x0 + x1) * 0.5, fw_y, z_floor + wall_h * 0.5),
                     mat_idx=I_WALL)

    # Wall header above doorway (z = 2.26 .. 3.06)
    ak.bmesh_box(bm, 1.00, wt, z_wall_top - 2.26, center=(0.0, fw_y, (2.26 + z_wall_top) * 0.5),
                 mat_idx=I_WALL)
    # Door wooden frame surround
    for sx in (-0.48, 0.48):
        ak.bmesh_box(bm, 0.05, wt + 0.02, 2.10, center=(sx, fw_y, z_floor + 1.05), mat_idx=I_WOOD)
    ak.bmesh_box(bm, 1.04, wt + 0.02, 0.06, center=(0.0, fw_y, z_floor + 2.10), mat_idx=I_WOOD)

    # Window sills, headers, wooden frames & iron grills
    for w_cx in (-2.25, 2.25):
        # Wall below sill (z = 0.16 .. 1.00)
        ak.bmesh_box(bm, 1.20, wt, 1.00 - z_floor, center=(w_cx, fw_y, (z_floor + 1.00) * 0.5), mat_idx=I_WALL)
        # Wall above window (z = 2.15 .. 3.06)
        ak.bmesh_box(bm, 1.20, wt, z_wall_top - 2.15, center=(w_cx, fw_y, (2.15 + z_wall_top) * 0.5), mat_idx=I_WALL)
        # Concrete window sill & chajja rain shade overhang
        ak.bmesh_box(bm, 1.32, wt + 0.08, 0.06, center=(w_cx, fw_y - 0.02, 1.00), mat_idx=I_CONC)
        ak.bmesh_box(bm, 1.42, 0.42, 0.07, center=(w_cx, -hy - 0.15, 2.24),
                     rot=(math.radians(8), 0, 0), mat_idx=I_CONC)
        # Wooden window frame
        for fx_off in (-0.57, 0.57):
            ak.bmesh_box(bm, 0.06, wt - 0.04, 1.15, center=(w_cx + fx_off, fw_y, 1.575), mat_idx=I_WOOD)
        for fz in (1.03, 2.12):
            ak.bmesh_box(bm, 1.20, wt - 0.04, 0.06, center=(w_cx, fw_y, fz), mat_idx=I_WOOD)
        # Iron grill bars (vertical + horizontal)
        for gx_off in (-0.36, -0.12, 0.12, 0.36):
            ak.bmesh_cyl(bm, 0.011, 0.011, 1.08, segs=6, center=(w_cx + gx_off, fw_y, 1.575), mat_idx=I_IRON)
        for gz in (1.30, 1.58, 1.86):
            ak.bmesh_cyl(bm, 0.011, 0.011, 1.12, segs=6, center=(w_cx, fw_y, gz), axis='X', mat_idx=I_IRON)

    # 4. Flat Concrete Roof Slab + Parapet Wall + Rainwater Drainage Spouts
    ak.bmesh_box(bm, W + 0.32, D + 0.32, 0.14, center=(0, 0, z_wall_top + 0.07), mat_idx=I_CONC)
    z_roof_top = z_wall_top + 0.14  # 3.20m!
    par_h = 0.52
    par_t = 0.16
    # Parapet walls around roof perimeter
    ak.bmesh_box(bm, W + 0.10, par_t, par_h, center=(0, -hy + par_t * 0.5, z_roof_top + par_h * 0.5), mat_idx=I_WALL)
    ak.bmesh_box(bm, W + 0.10, par_t, par_h, center=(0, hy - par_t * 0.5, z_roof_top + par_h * 0.5), mat_idx=I_WALL)
    ak.bmesh_box(bm, par_t, D - 2 * par_t, par_h, center=(-hx + par_t * 0.5, 0, z_roof_top + par_h * 0.5), mat_idx=I_WALL)
    ak.bmesh_box(bm, par_t, D - 2 * par_t, par_h, center=(hx - par_t * 0.5, 0, z_roof_top + par_h * 0.5), mat_idx=I_WALL)
    # Two projecting rainwater drainage pipes (parnala)
    for px in (-2.8, 2.8):
        ak.bmesh_cyl(bm, 0.045, 0.045, 0.36, segs=8, center=(px, -hy - 0.14, z_roof_top + 0.08),
                     axis='Y', rot=(math.radians(8), 0, 0), mat_idx=I_IRON)

    # 5. Steel Water Tank on Roof (corrugated cylindrical tank on brick/concrete legs)
    tx_t, ty_t = 2.15, 1.55
    for lx in (-0.34, 0.34):
        ak.bmesh_box(bm, 0.14, 0.90, 0.24, center=(tx_t + lx, ty_t, z_roof_top + 0.12), mat_idx=I_CONC)
    tank_base_z = z_roof_top + 0.24
    # Corrugated tank profile
    tank_prof = [(0.0, 0.0), (0.50, 0.0)]
    for zi in range(11):
        zz = 0.02 + 1.04 * zi / 10.0
        rr = 0.50 + (0.015 if zi % 2 == 1 else 0.0)
        tank_prof.append((rr, zz))
    tank_prof.extend([(0.49, 1.08), (0.22, 1.12), (0.22, 1.17), (0.0, 1.17)])
    ak.bmesh_lathe(bm, tank_prof, segs=18, center=(tx_t, ty_t, tank_base_z), mat_idx=I_TANK)
    # Outlet pipe from tank
    ak.bmesh_tube(bm, [
        (tx_t, ty_t - 0.48, tank_base_z + 0.12),
        (tx_t, ty_t - 0.72, tank_base_z + 0.12),
        (tx_t, ty_t - 0.72, z_roof_top + 0.02),
    ], radius=0.022, segs=6, mat_idx=I_IRON)

    house_obj = ak.create_obj("house_village_01", bm, mats=mats, sharp_deg=42.0)

    # 6. Separate Door Object (`door_front`) hinged at its LEFT edge (x = -0.46, y = -hy + 0.125, z = z_floor)
    hinge_x, hinge_y, hinge_z = -0.46, fw_y, z_floor
    bm_d = bmesh.new()
    # Door leaf: width 0.92m along +X from hinge (x=0..0.92), height 2.08m (z=0..2.08), thick 0.05m
    ak.bmesh_box(bm_d, 0.92, 0.045, 2.07, center=(0.46, 0.0, 1.035), mat_idx=I_WOOD)
    # Vertical plank seams / relief slats & cross battens + hinges + handle
    for sx in (0.15, 0.35, 0.56, 0.76):
        ak.bmesh_box(bm_d, 0.18, 0.058, 1.98, center=(sx, 0.0, 1.035), mat_idx=I_WOOD)
    for bz in (0.28, 1.04, 1.80):
        ak.bmesh_box(bm_d, 0.88, 0.072, 0.10, center=(0.46, 0.0, bz), mat_idx=I_WOOD)
    for hz in (0.35, 1.72):
        ak.bmesh_box(bm_d, 0.14, 0.078, 0.04, center=(0.06, 0.0, hz), mat_idx=I_IRON)
    ak.bmesh_box(bm_d, 0.04, 0.10, 0.14, center=(0.82, -0.01, 1.02), mat_idx=I_IRON)

    # Slightly ajar (~12 deg inward) so doorway invites exploration, while keeping origin at hinge
    bmesh.ops.transform(bm_d, matrix=Matrix.Rotation(math.radians(12.0), 4, 'Z'),
                        verts=list(bm_d.verts))

    door_obj = ak.create_obj("door_front", bm_d, mats=mats, parent=house_obj,
                             location=(hinge_x, hinge_y, hinge_z), sharp_deg=42.0)

    ak.finalize_and_place(house_obj, children=[door_obj])
    objs = [house_obj, door_obj]
    ak.unwrap_and_bake(objs, "house_village_01", tex_size=1024)
    ak.export_and_qa(objs, "house_village_01.glb", budget_tris=8000, qa_views=True)


if __name__ == "__main__":
    build()
