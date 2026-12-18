import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asset_kit as ak


def mat_streaky_rust_tank():
    """Rusted steel water tank with heavy vertical rust streaks."""
    mat, nt, bsdf, _ = ak._new_mat("MAT_Tower_Tank", bare_metal=False)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (4.5, 4.5, 0.35)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])

    n_st = nt.nodes.new('ShaderNodeTexNoise')
    n_st.inputs['Scale'].default_value = 3.0
    n_st.inputs['Detail'].default_value = 8.0
    nt.links.new(mp.outputs['Vector'], n_st.inputs['Vector'])

    mix_c = nt.nodes.new('ShaderNodeMix')
    mix_c.data_type = 'RGBA'
    mix_c.inputs[6].default_value = (0.34, 0.36, 0.37, 1.0)  # weathered faded paint/galvanized
    mix_c.inputs[7].default_value = (0.28, 0.095, 0.032, 1.0) # rust streak brown
    nt.links.new(n_st.outputs['Fac'], mix_c.inputs[0])

    mix_r = nt.nodes.new('ShaderNodeMix')
    mix_r.data_type = 'FLOAT'
    mix_r.inputs[2].default_value = 0.52
    mix_r.inputs[3].default_value = 0.90
    nt.links.new(n_st.outputs['Fac'], mix_r.inputs[0])

    col_out, r_out = ak._add_dirt_and_dust(
        nt, mix_c.outputs[2], mix_r.outputs[0],
        dust_amt=0.25, ao_dirt=0.38, mud_amt=0.30, mud_z=1.5
    )
    nt.links.new(col_out, bsdf.inputs['Base Color'])
    nt.links.new(r_out, bsdf.inputs['Roughness'])

    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.50
    bump.inputs['Distance'].default_value = 0.015
    nt.links.new(n_st.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def _beam(bm, p0, p1, w, d, mat_idx):
    v0, v1 = Vector(p0), Vector(p1)
    dv = v1 - v0
    q = Vector((0, 0, 1)).rotation_difference(dv.normalized())
    ak.bmesh_box(bm, w, d, dv.length, center=tuple((v0 + v1) * 0.5),
                 rot=tuple(q.to_euler()), mat_idx=mat_idx)


def build():
    ak.reset_scene()

    mat_conc = ak.mat_concrete("MAT_Tower_Concrete", (0.45, 0.43, 0.39), stain_amt=0.45, damp_h=1.2)
    mat_tank = mat_streaky_rust_tank()
    mat_iron = ak.mat_rusted_metal("MAT_Tower_Iron", (0.18, 0.17, 0.17),
                                   (0.30, 0.10, 0.032), rust_amt=0.72, bare_metallic=0.60)

    mats = [mat_conc, mat_tank, mat_iron]
    I_CONC, I_TANK, I_IRON = 0, 1, 2

    bm = bmesh.new()

    # Height ~12.0 m total
    # 4 splayed concrete columns: base at (+/-1.85, +/-1.85, 0) -> top at (+/-1.25, +/-1.25, 8.4)
    z_plat = 8.40
    r_bot = 1.85
    r_top = 1.25

    corners_bot = [(-r_bot, -r_bot), (r_bot, -r_bot), (r_bot, r_bot), (-r_bot, r_bot)]
    corners_top = [(-r_top, -r_top), (r_top, -r_top), (r_top, r_top), (-r_top, r_top)]

    # 1. Footing pads + 4 Splayed Concrete Columns
    for (bx, by), (tx, ty) in zip(corners_bot, corners_top):
        ak.bmesh_box(bm, 0.65, 0.65, 0.25, center=(bx, by, 0.125), mat_idx=I_CONC)
        _beam(bm, (bx, by, 0.20), (tx, ty, z_plat), 0.32, 0.32, I_CONC)

    # 2. Horizontal Tie Beams & Diagonal Rust Steel Cross-Bracing
    tiers = [2.6, 5.4, z_plat - 0.15]
    for zt in tiers:
        t = zt / z_plat
        rt = r_bot + (r_top - r_bot) * t
        pts = [(-rt, -rt, zt), (rt, -rt, zt), (rt, rt, zt), (-rt, rt, zt)]
        for i in range(4):
            _beam(bm, pts[i], pts[(i + 1) % 4], 0.22, 0.22, I_CONC)

    # Diagonal X-bracing in lower two bays
    for z0, z1 in ((0.3, 2.6), (2.6, 5.4), (5.4, 8.25)):
        r0 = r_bot + (r_top - r_bot) * (z0 / z_plat)
        r1 = r_bot + (r_top - r_bot) * (z1 / z_plat)
        p0 = [(-r0, -r0, z0), (r0, -r0, z0), (r0, r0, z0), (-r0, r0, z0)]
        p1 = [(-r1, -r1, z1), (r1, -r1, z1), (r1, r1, z1), (-r1, r1, z1)]
        for i in range(4):
            ni = (i + 1) % 4
            _beam(bm, p0[i], p1[ni], 0.05, 0.05, I_IRON)
            _beam(bm, p0[ni], p1[i], 0.05, 0.05, I_IRON)

    # 3. Catwalk Platform & Handrail at z = 8.4m
    ak.bmesh_cyl(bm, 2.35, 2.35, 0.18, segs=20, center=(0, 0, z_plat), mat_idx=I_CONC)
    # Platform perimeter handrail
    n_rail = 16
    rail_r = 2.28
    for i in range(n_rail):
        a0 = 2 * math.pi * i / n_rail
        a1 = 2 * math.pi * (i + 1) / n_rail
        # Leave small ladder entry gap on front (-Y, around -pi/2)
        if abs(((a0 + math.pi / 2) % (2 * math.pi)) - math.pi) > 2.85:
            pass
        px0, py0 = math.cos(a0) * rail_r, math.sin(a0) * rail_r
        px1, py1 = math.cos(a1) * rail_r, math.sin(a1) * rail_r
        if i % 2 == 0:
            ak.bmesh_cyl(bm, 0.02, 0.02, 0.96, segs=6, center=(px0, py0, z_plat + 0.52), mat_idx=I_IRON)
        _beam(bm, (px0, py0, z_plat + 0.98), (px1, py1, z_plat + 0.98), 0.035, 0.035, I_IRON)
        _beam(bm, (px0, py0, z_plat + 0.54), (px1, py1, z_plat + 0.54), 0.025, 0.025, I_IRON)

    # 4. Big Round Steel Water Tank on Top (z = 8.5 .. 12.0 m)
    tank_prof = [
        (0.0, 8.50),
        (1.85, 8.50),
        (1.88, 8.70),
        (1.85, 9.50),
        (1.88, 9.60),
        (1.85, 10.50),
        (1.88, 10.60),
        (1.85, 11.45),
        (1.92, 11.52),
        (1.85, 11.60),
        (0.55, 11.95),
        (0.55, 12.05),
        (0.0, 12.05),
    ]
    ak.bmesh_lathe(bm, tank_prof, segs=22, center=(0, 0, 0), mat_idx=I_TANK)

    # 5. Central Water Riser & Outlet Pipe
    ak.bmesh_cyl(bm, 0.14, 0.14, 8.50, segs=10, center=(0, 0, 4.25), mat_idx=I_IRON)
    ak.bmesh_cyl(bm, 0.08, 0.08, 8.50, segs=8, center=(0.45, 0.25, 4.25), mat_idx=I_IRON)

    # 6. Iron Ladder Climbing Up Front (-Y) Face
    # From ground (0, -2.1, 0) up to platform (0, -2.32, 8.6) and up side of tank (0, -1.96, 11.65)
    for sx in (-0.22, 0.22):
        _beam(bm, (sx, -1.95, 0.15), (sx, -2.32, z_plat + 0.95), 0.028, 0.028, I_IRON)
        _beam(bm, (sx, -1.96, z_plat + 0.10), (sx, -1.96, 11.65), 0.025, 0.025, I_IRON)
    # Rungs every 0.34m
    n_rungs = int(8.6 / 0.34)
    for ri in range(1, n_rungs):
        z_r = ri * 0.34
        y_r = -1.95 + (-2.32 - (-1.95)) * (z_r / (z_plat + 0.95))
        ak.bmesh_cyl(bm, 0.014, 0.014, 0.44, segs=6, center=(0, y_r, z_r), axis='X', mat_idx=I_IRON)
    for ri in range(9):
        z_r = z_plat + 0.35 + ri * 0.35
        ak.bmesh_cyl(bm, 0.014, 0.014, 0.44, segs=6, center=(0, -1.96, z_r), axis='X', mat_idx=I_IRON)

    tower_obj = ak.create_obj("water_tower_rusty", bm, mats=mats, sharp_deg=42.0)
    ak.finalize_and_place(tower_obj)

    objs = [tower_obj]
    ak.unwrap_and_bake(objs, "water_tower_rusty", tex_size=1024)
    ak.export_and_qa(objs, "water_tower_rusty.glb", budget_tris=6000, qa_views=True)


if __name__ == "__main__":
    build()
