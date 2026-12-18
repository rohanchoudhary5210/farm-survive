import math
import os
import sys
import random
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asset_kit as ak


def mat_damaged_wall():
    """Plaster/brick wall with extra burnt black scorch mark above the left front window."""
    mat, nt, bsdf, _ = ak._new_mat("MAT_HouseDamaged_Wall", bare_metal=False)
    # Reuse mat_plaster_brick base graph and blend burnt scorch above (-2.25, -3.5, 2.2)
    base_m = ak.mat_plaster_brick(
        "MAT_TmpWall", plaster_rgb=(0.74, 0.65, 0.43), brick_rgb=(0.43, 0.16, 0.095),
        damp_h=0.80, wall_h=3.15, patch_amt=0.45, soot_top=0.48
    )
    # Rebuild directly with scorch mask for clean node ownership
    bpy.data.materials.remove(base_m)

    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs['Vector'])

    comb = nt.nodes.new('ShaderNodeCombineXYZ')
    add_xy = nt.nodes.new('ShaderNodeMath')
    add_xy.operation = 'ADD'
    nt.links.new(sep.outputs['X'], add_xy.inputs[0])
    nt.links.new(sep.outputs['Y'], add_xy.inputs[1])
    nt.links.new(add_xy.outputs['Value'], comb.inputs['X'])
    nt.links.new(sep.outputs['Z'], comb.inputs['Y'])

    brick = nt.nodes.new('ShaderNodeTexBrick')
    brick.inputs['Scale'].default_value = 3.2
    brick.inputs['Mortar Size'].default_value = 0.03
    brick.inputs['Color1'].default_value = (0.43, 0.16, 0.095, 1.0)
    brick.inputs['Color2'].default_value = (0.33, 0.12, 0.07, 1.0)
    brick.inputs['Mortar'].default_value = (0.34, 0.32, 0.28, 1.0)
    nt.links.new(comb.outputs['Vector'], brick.inputs['Vector'])

    n_pl = nt.nodes.new('ShaderNodeTexNoise')
    n_pl.inputs['Scale'].default_value = 2.4
    n_pl.inputs['Detail'].default_value = 7.0
    nt.links.new(tc.outputs['Object'], n_pl.inputs['Vector'])

    mix_pl = nt.nodes.new('ShaderNodeMix')
    mix_pl.data_type = 'RGBA'
    mix_pl.inputs[6].default_value = (0.74, 0.65, 0.43, 1.0)
    mix_pl.inputs[7].default_value = (0.56, 0.49, 0.32, 1.0)
    nt.links.new(n_pl.outputs['Fac'], mix_pl.inputs[0])

    n_mask = nt.nodes.new('ShaderNodeTexNoise')
    n_mask.inputs['Scale'].default_value = 1.45
    n_mask.inputs['Detail'].default_value = 8.0
    nt.links.new(tc.outputs['Object'], n_mask.inputs['Vector'])

    ramp_p = nt.nodes.new('ShaderNodeValToRGB')
    ramp_p.color_ramp.elements[0].position = 0.50
    ramp_p.color_ramp.elements[0].color = (0, 0, 0, 1)
    ramp_p.color_ramp.elements[1].position = 0.58
    ramp_p.color_ramp.elements[1].color = (1, 1, 1, 1)
    nt.links.new(n_mask.outputs['Fac'], ramp_p.inputs['Fac'])

    mix_pb = nt.nodes.new('ShaderNodeMix')
    mix_pb.data_type = 'RGBA'
    nt.links.new(ramp_p.outputs['Color'], mix_pb.inputs[0])
    nt.links.new(mix_pl.outputs[2], mix_pb.inputs[6])
    nt.links.new(brick.outputs['Color'], mix_pb.inputs[7])

    # Burnt black smoke plume above left front window (x=-2.25, y=-3.4, z=2.1..3.2)
    # Distance to (-2.25, -3.4, 2.55) scaled for tall plume
    vm = nt.nodes.new('ShaderNodeVectorMath')
    vm.operation = 'DISTANCE'
    vm.inputs[1].default_value = (-2.25, -3.40, 2.55)
    nt.links.new(tc.outputs['Object'], vm.inputs[0])

    map_burn = nt.nodes.new('ShaderNodeMapRange')
    map_burn.inputs['From Min'].default_value = 0.35
    map_burn.inputs['From Max'].default_value = 1.45
    map_burn.inputs['To Min'].default_value = 1.0
    map_burn.inputs['To Max'].default_value = 0.0
    nt.links.new(vm.outputs['Value'], map_burn.inputs['Value'])

    n_soot = nt.nodes.new('ShaderNodeTexNoise')
    n_soot.inputs['Scale'].default_value = 3.8
    n_soot.inputs['Detail'].default_value = 6.0
    nt.links.new(tc.outputs['Object'], n_soot.inputs['Vector'])

    mul_b = nt.nodes.new('ShaderNodeMath')
    mul_b.operation = 'MULTIPLY'
    nt.links.new(map_burn.outputs['Result'], mul_b.inputs[0])
    nt.links.new(n_soot.outputs['Fac'], mul_b.inputs[1])

    ramp_b = nt.nodes.new('ShaderNodeValToRGB')
    ramp_b.color_ramp.elements[0].position = 0.12
    ramp_b.color_ramp.elements[0].color = (0, 0, 0, 1)
    ramp_b.color_ramp.elements[1].position = 0.45
    ramp_b.color_ramp.elements[1].color = (0.94, 0.94, 0.94, 1)
    nt.links.new(mul_b.outputs['Value'], ramp_b.inputs['Fac'])

    mix_burn = nt.nodes.new('ShaderNodeMix')
    mix_burn.data_type = 'RGBA'
    mix_burn.inputs[7].default_value = (0.03, 0.028, 0.026, 1.0)
    nt.links.new(ramp_b.outputs['Color'], mix_burn.inputs[0])
    nt.links.new(mix_pb.outputs[2], mix_burn.inputs[6])

    vr = nt.nodes.new('ShaderNodeValue')
    vr.outputs[0].default_value = 0.90
    col_out, r_out = ak._add_dirt_and_dust(
        nt, mix_burn.outputs[2], vr.outputs[0],
        dust_amt=0.22, ao_dirt=0.40, mud_amt=0.55, mud_z=0.75
    )
    nt.links.new(col_out, bsdf.inputs['Base Color'])
    nt.links.new(r_out, bsdf.inputs['Roughness'])

    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.65
    bump.inputs['Distance'].default_value = 0.025
    nt.links.new(brick.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def build():
    ak.reset_scene()

    mat_wall = mat_damaged_wall()
    mat_concrete = ak.mat_concrete("MAT_HouseDamaged_Concrete", (0.42, 0.40, 0.36), stain_amt=0.50, damp_h=0.50)
    mat_wood = ak.mat_wood("MAT_HouseDamaged_Wood", (0.20, 0.12, 0.06), (0.10, 0.06, 0.03),
                           grain_axis='Z', dirt=0.45, damp_z=0.35)
    mat_iron = ak.mat_rusted_metal("MAT_HouseDamaged_Iron", (0.15, 0.14, 0.14),
                                   (0.30, 0.10, 0.035), rust_amt=0.70, bare_metallic=0.55)
    mat_brick = ak.mat_clay("MAT_HouseDamaged_Brick", (0.44, 0.16, 0.095), wet_amt=0.35, roughness=0.90)

    mats = [mat_wall, mat_concrete, mat_wood, mat_iron, mat_brick]
    I_WALL, I_CONC, I_WOOD, I_IRON, I_BRICK = range(5)

    bm = bmesh.new()

    W, D = 8.0, 7.0
    hx, hy = W * 0.5, D * 0.5
    wt = 0.25
    z_floor = 0.16
    z_wall_top = 3.06
    wall_h = z_wall_top - z_floor

    # 1. Floor Slab + Doorstep
    ak.bmesh_box(bm, W + 0.16, D + 0.16, z_floor, center=(0, 0, z_floor * 0.5), mat_idx=I_CONC)
    ak.bmesh_box(bm, 1.40, 0.48, z_floor * 0.65, center=(0, -hy - 0.24, z_floor * 0.325), mat_idx=I_CONC)

    # 2. Back Wall (+Y) & Left Wall (-X) intact
    ak.bmesh_box(bm, W, wt, wall_h, center=(0, hy - wt * 0.5, z_floor + wall_h * 0.5), mat_idx=I_WALL)
    ak.bmesh_box(bm, wt, D - 2 * wt, wall_h, center=(-hx + wt * 0.5, 0, z_floor + wall_h * 0.5), mat_idx=I_WALL)

    # Right Wall (+X): partially crumbled at front-right corner (+X, -Y) where roof collapsed!
    ak.bmesh_box(bm, wt, 4.2, wall_h, center=(hx - wt * 0.5, 1.15, z_floor + wall_h * 0.5), mat_idx=I_WALL)
    # Jagged stepped lower section near collapsed front-right corner
    ak.bmesh_box(bm, wt, 1.3, 1.65, center=(hx - wt * 0.5, -1.60, z_floor + 0.825), mat_idx=I_WALL)
    ak.bmesh_box(bm, wt, 1.1, 1.15, center=(hx - wt * 0.5, -2.75, z_floor + 0.575), mat_idx=I_WALL)

    # 3. Front Wall (-Y): Doorway MISSING DOOR + Burnt Window on Left + Damaged Right Corner
    fw_y = -hy + wt * 0.5
    for x0, x1, h_top in [
        (-4.00, -2.85, z_wall_top),
        (-1.65, -0.50, z_wall_top),
        (0.50, 1.65, z_wall_top),
        (2.85, 4.00, 1.45),  # broken down at collapsed corner!
    ]:
        h = h_top - z_floor
        ak.bmesh_box(bm, x1 - x0, wt, h, center=((x0 + x1) * 0.5, fw_y, z_floor + h * 0.5), mat_idx=I_WALL)

    # Doorway header & empty broken door jamb (DOOR MISSING!)
    ak.bmesh_box(bm, 1.00, wt, z_wall_top - 2.26, center=(0.0, fw_y, (2.26 + z_wall_top) * 0.5), mat_idx=I_WALL)
    ak.bmesh_box(bm, 0.05, wt + 0.02, 2.10, center=(-0.48, fw_y, z_floor + 1.05), mat_idx=I_WOOD)
    ak.bmesh_box(bm, 0.05, wt + 0.02, 1.45, center=(0.48, fw_y, z_floor + 0.72), mat_idx=I_WOOD)  # snapped jamb

    # Left Window (burnt black marks above it!) + Right Window (partially collapsed)
    for w_cx, top_h in ((-2.25, z_wall_top), (2.25, 2.35)):
        ak.bmesh_box(bm, 1.20, wt, 1.00 - z_floor, center=(w_cx, fw_y, (z_floor + 1.00) * 0.5), mat_idx=I_WALL)
        if top_h > 2.20:
            ak.bmesh_box(bm, 1.20, wt, top_h - 2.15, center=(w_cx, fw_y, (2.15 + top_h) * 0.5), mat_idx=I_WALL)
        ak.bmesh_box(bm, 1.32, wt + 0.08, 0.06, center=(w_cx, fw_y - 0.02, 1.00), mat_idx=I_CONC)
        ak.bmesh_box(bm, 1.42, 0.42, 0.07, center=(w_cx, -hy - 0.15, 2.24),
                     rot=(math.radians(8), 0, 0), mat_idx=I_CONC)
        for fx_off in (-0.57, 0.57):
            ak.bmesh_box(bm, 0.06, wt - 0.04, 1.15, center=(w_cx + fx_off, fw_y, 1.575), mat_idx=I_WOOD)
        for fz in (1.03, 2.12):
            ak.bmesh_box(bm, 1.20, wt - 0.04, 0.06, center=(w_cx, fw_y, fz), mat_idx=I_WOOD)
        # Bent iron grill bars
        for gx_off in (-0.36, -0.12, 0.12, 0.36):
            bend = 0.08 if (w_cx > 0 and gx_off > 0) else 0.0
            ak.bmesh_cyl(bm, 0.011, 0.011, 1.08, segs=6, center=(w_cx + gx_off, fw_y, 1.575),
                         rot=(bend, 0, 0), mat_idx=I_IRON)
        for gz in (1.30, 1.58, 1.86):
            ak.bmesh_cyl(bm, 0.011, 0.011, 1.12, segs=6, center=(w_cx, fw_y, gz), axis='X', mat_idx=I_IRON)

    # 4. Roof Slab with Front-Right Corner (+X, -Y) Collapsed!
    # Intact sections: left half (x: -4.16 .. +0.90, full Y) and back-right (x: +0.90 .. +4.16, y: -0.2 .. +3.66)
    ak.bmesh_box(bm, 5.06, D + 0.32, 0.14, center=(-1.63, 0.0, z_wall_top + 0.07), mat_idx=I_CONC)
    ak.bmesh_box(bm, 3.26, 3.86, 0.14, center=(2.53, 1.73, z_wall_top + 0.07), mat_idx=I_CONC)
    # Tilted collapsed roof slab section hanging down into front-right interior!
    ak.bmesh_box(bm, 2.85, 3.05, 0.14, center=(2.35, -1.65, 2.15),
                 rot=(math.radians(24), math.radians(22), math.radians(-8)), mat_idx=I_CONC)
    # Exposed bent steel rebar rods along broken roof edge
    rng = random.Random(303)
    for rx in (1.05, 1.55, 2.15, 2.85, 3.45):
        ak.bmesh_tube(bm, [
            (rx, -0.15, z_wall_top + 0.07),
            (rx + rng.uniform(-0.08, 0.08), -0.45, z_wall_top - 0.12),
            (rx + rng.uniform(-0.12, 0.12), -0.72, z_wall_top - 0.32),
        ], radius=0.010, segs=5, mat_idx=I_IRON)

    # Remaining parapet walls (omitting collapsed corner)
    z_roof_top = z_wall_top + 0.14
    par_h, par_t = 0.50, 0.16
    ak.bmesh_box(bm, 4.90, par_t, par_h, center=(-1.55, -hy + par_t * 0.5, z_roof_top + par_h * 0.5), mat_idx=I_WALL)
    ak.bmesh_box(bm, W + 0.10, par_t, par_h, center=(0, hy - par_t * 0.5, z_roof_top + par_h * 0.5), mat_idx=I_WALL)
    ak.bmesh_box(bm, par_t, D - 2 * par_t, par_h, center=(-hx + par_t * 0.5, 0, z_roof_top + par_h * 0.5), mat_idx=I_WALL)
    ak.bmesh_box(bm, par_t, 3.60, par_h, center=(hx - par_t * 0.5, 1.60, z_roof_top + par_h * 0.5), mat_idx=I_WALL)

    # 5. Rubble Pile Inside under collapsed corner (x ~ +2.3, y ~ -1.8)
    for i in range(28):
        rx = rng.uniform(1.05, 3.55)
        ry = rng.uniform(-3.05, -0.35)
        dist_c = math.hypot(rx - 2.45, ry - (-1.75))
        base_z = z_floor + max(0.02, 0.55 - dist_c * 0.25)
        if i % 3 == 0:
            # Concrete slab chunk
            ak.bmesh_box(bm, rng.uniform(0.24, 0.55), rng.uniform(0.20, 0.48), rng.uniform(0.08, 0.16),
                         center=(rx, ry, base_z),
                         rot=(rng.uniform(-0.4, 0.4), rng.uniform(-0.4, 0.4), rng.uniform(0, 6.28)),
                         mat_idx=I_CONC)
        else:
            # Broken brick / plaster chunk
            ak.bmesh_box(bm, rng.uniform(0.12, 0.24), rng.uniform(0.09, 0.14), rng.uniform(0.06, 0.10),
                         center=(rx, ry, base_z),
                         rot=(rng.uniform(-0.6, 0.6), rng.uniform(-0.6, 0.6), rng.uniform(0, 6.28)),
                         mat_idx=I_BRICK)

    house_obj = ak.create_obj("house_village_02_damaged", bm, mats=mats, sharp_deg=42.0)
    ak.finalize_and_place(house_obj)

    objs = [house_obj]
    ak.unwrap_and_bake(objs, "house_village_02_damaged", tex_size=1024)
    ak.export_and_qa(objs, "house_village_02_damaged.glb", budget_tris=9000, qa_views=True)


if __name__ == "__main__":
    build()
