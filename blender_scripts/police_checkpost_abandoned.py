import math
import os
import sys
import random
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asset_kit as ak


def _sandbag(bm, center, rot_z, mat_idx, seed=0):
    ak.bmesh_sphere(bm, 0.28, 0.16, 0.095, segs=10, rings=6, center=center,
                    rot=(0, 0, rot_z), mat_idx=mat_idx, noise_amp=0.12, seed=seed)


def build():
    ak.reset_scene()

    mat_wall = ak.mat_plaster_brick(
        "MAT_Checkpost_Wall", plaster_rgb=(0.76, 0.72, 0.56), brick_rgb=(0.44, 0.16, 0.10),
        damp_h=0.60, wall_h=2.45, patch_amt=0.25, soot_top=0.35
    )
    mat_band = ak.mat_weathered_paint("MAT_Checkpost_Band", (0.12, 0.22, 0.44), (0.20, 0.30, 0.52),
                                      rust_amt=0.15, mud_amt=0.30, mud_z=0.5, dust_amt=0.35)
    mat_conc = ak.mat_concrete("MAT_Checkpost_Conc", (0.44, 0.42, 0.38), stain_amt=0.45, damp_h=0.4)
    mat_iron = ak.mat_rusted_metal("MAT_Checkpost_Iron", (0.18, 0.18, 0.19),
                                   (0.28, 0.10, 0.035), rust_amt=0.62, bare_metallic=0.65)
    mat_red = ak.mat_weathered_paint("MAT_Checkpost_Red", (0.62, 0.10, 0.08), (0.72, 0.22, 0.18),
                                     rust_amt=0.22, mud_amt=0.15, dust_amt=0.35)
    mat_white = ak.mat_weathered_paint("MAT_Checkpost_White", (0.76, 0.74, 0.68), (0.62, 0.58, 0.50),
                                       rust_amt=0.18, mud_amt=0.20, dust_amt=0.38)
    mat_tarp = ak.mat_fabric("MAT_Checkpost_Tarp", (0.16, 0.28, 0.46), dirt_amt=0.48, weave_scale=38.0, roughness=0.76)
    mat_bag = ak.mat_fabric("MAT_Checkpost_Sandbag", (0.48, 0.41, 0.27), dirt_amt=0.52, weave_scale=34.0, roughness=0.92)
    mat_paper = ak.mat_fabric("MAT_Checkpost_Paper", (0.80, 0.76, 0.66), dirt_amt=0.30, weave_scale=12.0, roughness=0.88)

    mats = [mat_wall, mat_band, mat_conc, mat_iron, mat_red, mat_white, mat_tarp, mat_bag, mat_paper]
    I_WALL, I_BAND, I_CONC, I_IRON, I_RED, I_WHITE, I_TARP, I_BAG, I_PAPER = range(9)

    bm = bmesh.new()

    # 1. Concrete Booth Floor & Walls (2.2m wide x 2.0m deep x 2.55m tall, centered slightly left x=-0.6)
    bx, by = -0.60, 0.45
    bw, bd = 2.20, 2.00
    wt = 0.16
    zf = 0.12
    zt = 2.50

    ak.bmesh_box(bm, bw + 0.20, bd + 0.20, zf, center=(bx, by, zf * 0.5), mat_idx=I_CONC)
    # Back wall (+Y)
    ak.bmesh_box(bm, bw, wt, zt - zf, center=(bx, by + bd * 0.5 - wt * 0.5, (zf + zt) * 0.5), mat_idx=I_WALL)
    # Left wall (-X) with observation window
    ak.bmesh_box(bm, wt, bd - 2 * wt, 0.95, center=(bx - bw * 0.5 + wt * 0.5, by, zf + 0.475), mat_idx=I_WALL)
    ak.bmesh_box(bm, wt, 0.55, 1.45, center=(bx - bw * 0.5 + wt * 0.5, by - 0.56, zf + 1.67), mat_idx=I_WALL)
    ak.bmesh_box(bm, wt, 0.55, 1.45, center=(bx - bw * 0.5 + wt * 0.5, by + 0.56, zf + 1.67), mat_idx=I_WALL)
    ak.bmesh_box(bm, wt, bd - 2 * wt, 0.36, center=(bx - bw * 0.5 + wt * 0.5, by, zt - 0.18), mat_idx=I_WALL)

    # Right wall (+X) with open doorway (0.85m wide, door missing)
    ak.bmesh_box(bm, wt, 0.85, zt - zf, center=(bx + bw * 0.5 - wt * 0.5, by - 0.42, (zf + zt) * 0.5), mat_idx=I_WALL)
    ak.bmesh_box(bm, wt, 0.85, 0.38, center=(bx + bw * 0.5 - wt * 0.5, by + 0.42, zt - 0.19), mat_idx=I_WALL)

    # Front wall (-Y) with wide guard observation counter window
    ak.bmesh_box(bm, bw, wt, 1.00, center=(bx, by - bd * 0.5 + wt * 0.5, zf + 0.50), mat_idx=I_WALL)
    for sx in (-1.0, 1.0):
        ak.bmesh_box(bm, 0.42, wt, 1.40, center=(bx + sx * (bw * 0.5 - 0.21), by - bd * 0.5 + wt * 0.5, zf + 1.70), mat_idx=I_WALL)
    ak.bmesh_box(bm, bw, wt, 0.36, center=(bx, by - bd * 0.5 + wt * 0.5, zt - 0.18), mat_idx=I_WALL)
    # Police blue stripe band around upper fascia
    ak.bmesh_box(bm, bw + 0.03, bd + 0.03, 0.22, center=(bx, by, zt - 0.14), mat_idx=I_BAND)
    # Roof slab
    ak.bmesh_box(bm, bw + 0.28, bd + 0.28, 0.14, center=(bx, by, zt + 0.07), mat_idx=I_CONC)
    # Guard desk inside
    ak.bmesh_box(bm, 1.25, 0.50, 0.05, center=(bx, by - 0.55, zf + 0.78), mat_idx=I_IRON)

    # 2. Torn Tarp Roof Extension over Front Sandbags (y: -0.55 .. -2.15)
    # Support poles at front corners
    for px in (bx - 1.15, bx + 1.15):
        ak.bmesh_cyl(bm, 0.025, 0.025, 2.05, segs=8, center=(px, -2.05, 1.025), mat_idx=I_IRON)
    # Torn sagging tarp (omitting torn right-front corner quads!)
    nx, ny = 10, 8
    sx_t, sy_t = 2.45, 1.65
    grid = []
    t_verts = []
    for iy in range(ny + 1):
        row = []
        vy = (iy / ny - 0.5) * sy_t
        for ix in range(nx + 1):
            vx = (ix / nx - 0.5) * sx_t
            u, v = ix / nx, iy / ny
            # Sagging middle + upward curl on torn corner
            sag = -0.14 * math.sin(u * math.pi) * math.sin(v * math.pi)
            slope = 0.35 * (v - 0.5)
            vz = sag + slope
            vt = bm.verts.new((bx + vx, -1.32 + vy, 2.24 + vz))
            row.append(vt)
            t_verts.append(vt)
        grid.append(row)
    t_faces = []
    for iy in range(ny):
        for ix in range(nx):
            # Tear off front-right triangle/corner (u > 0.65 and v < 0.45)
            if ix >= 7 and iy <= 3 and (ix - 6) + (4 - iy) > 3:
                continue
            t_faces.append(bm.faces.new((grid[iy][ix], grid[iy][ix + 1],
                                          grid[iy + 1][ix + 1], grid[iy + 1][ix])))
    ak._tag_mat(t_faces, I_TARP)

    # 3. Sandbag Wall in Front of Booth (stacked 3 courses high, some torn/skewed)
    rng = random.Random(612)
    for layer in range(3):
        n_bags = 6 - (layer % 2)
        z_b = 0.08 + layer * 0.165
        for bi in range(n_bags):
            u = (bi + 0.5) / n_bags
            ang = math.radians(-35 + 70 * u)
            sx_b = bx + math.sin(ang) * 1.45
            sy_b = -2.25 - math.cos(ang) * 0.32 + (0.04 if layer == 1 else 0.0)
            _sandbag(bm, (sx_b, sy_b, z_b), ang + rng.uniform(-0.18, 0.18), I_BAG, seed=layer * 20 + bi)

    # 4. Barrier Pole (RAISED ~64 deg!) on Counterweight Stand beside Booth (+X side)
    px_piv, py_piv = 1.15, -1.65
    ak.bmesh_box(bm, 0.46, 0.46, 1.05, center=(px_piv, py_piv, 0.525), mat_idx=I_IRON, bevel=0.02)
    # Boom pole segmented in alternating red & white stripes, raised upward at ~62 deg!
    pole_ang = math.radians(62.0)
    dir_p = Vector((math.cos(pole_ang), 0.0, math.sin(pole_ang)))
    piv_pt = Vector((px_piv, py_piv, 0.88))
    # Counterweight arm (-dir_p)
    p_cw = piv_pt - dir_p * 0.65
    ak.bmesh_cyl(bm, 0.04, 0.04, 0.65, segs=8, center=tuple((piv_pt + p_cw) * 0.5),
                 rot=(0, math.radians(90) - pole_ang, 0), mat_idx=I_IRON)
    ak.bmesh_box(bm, 0.22, 0.22, 0.22, center=tuple(p_cw),
                 rot=(0, -pole_ang, 0), mat_idx=I_CONC)
    # Red & white striped boom pole (+dir_p, 3.2m long!)
    for seg_i in range(8):
        s0 = seg_i * 0.38
        s1 = (seg_i + 1) * 0.38
        c_pt = piv_pt + dir_p * ((s0 + s1) * 0.5)
        ak.bmesh_cyl(bm, 0.036, 0.034, 0.38, segs=8, center=tuple(c_pt),
                     rot=(0, math.radians(90) - pole_ang, 0),
                     mat_idx=(I_RED if seg_i % 2 == 0 else I_WHITE))

    # 5. Scattered Papers on the Floor inside & outside doorway
    for pi in range(18):
        px_p = rng.uniform(bx - 0.8, bx + 1.2)
        py_p = rng.uniform(by - 1.2, by + 0.8)
        pz_p = zf + 0.008 if (abs(px_p - bx) < 1.0 and abs(py_p - by) < 0.9) else 0.01
        ak.bmesh_box(bm, 0.21, 0.29, 0.003,
                     center=(px_p, py_p, pz_p + (pi % 3) * 0.003),
                     rot=(rng.uniform(-0.08, 0.08), rng.uniform(-0.08, 0.08), rng.uniform(0, 6.28)),
                     mat_idx=I_PAPER)

    cp_obj = ak.create_obj("police_checkpost_abandoned", bm, mats=mats, sharp_deg=42.0)
    ak.finalize_and_place(cp_obj)

    objs = [cp_obj]
    ak.unwrap_and_bake(objs, "police_checkpost_abandoned", tex_size=1024)
    ak.export_and_qa(objs, "police_checkpost_abandoned.glb", budget_tris=8000, qa_views=True)


if __name__ == "__main__":
    build()
