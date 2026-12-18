import math
import os
import sys
import random
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asset_kit as ak


def mat_bus_burnt():
    """Black/brown scorched sheet metal with vertical rust streaks and soot."""
    mat, nt, bsdf, _ = ak._new_mat("MAT_Bus_Burnt", bare_metal=False)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs['Vector'])

    # Vertical rust streaks (stretched Z)
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (3.8, 3.8, 0.45)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    n_streak = nt.nodes.new('ShaderNodeTexNoise')
    n_streak.inputs['Scale'].default_value = 3.2
    n_streak.inputs['Detail'].default_value = 8.0
    nt.links.new(mp.outputs['Vector'], n_streak.inputs['Vector'])

    # Large soot patches
    n_soot = nt.nodes.new('ShaderNodeTexNoise')
    n_soot.inputs['Scale'].default_value = 1.4
    n_soot.inputs['Detail'].default_value = 6.0
    nt.links.new(tc.outputs['Object'], n_soot.inputs['Vector'])

    mix_b = nt.nodes.new('ShaderNodeMix')
    mix_b.data_type = 'RGBA'
    mix_b.inputs[6].default_value = (0.045, 0.038, 0.035, 1.0)  # charred soot black
    mix_b.inputs[7].default_value = (0.24, 0.095, 0.040, 1.0)   # oxidized rust brown
    nt.links.new(n_streak.outputs['Fac'], mix_b.inputs[0])

    # Scorched pale ash/charred paint remnants
    ramp_ash = nt.nodes.new('ShaderNodeValToRGB')
    ramp_ash.color_ramp.elements[0].position = 0.56
    ramp_ash.color_ramp.elements[0].color = (0, 0, 0, 1)
    ramp_ash.color_ramp.elements[1].position = 0.72
    ramp_ash.color_ramp.elements[1].color = (1, 1, 1, 1)
    nt.links.new(n_soot.outputs['Fac'], ramp_ash.inputs['Fac'])

    mix_ash = nt.nodes.new('ShaderNodeMix')
    mix_ash.data_type = 'RGBA'
    mix_ash.inputs[7].default_value = (0.14, 0.12, 0.10, 1.0)
    nt.links.new(ramp_ash.outputs['Color'], mix_ash.inputs[0])
    nt.links.new(mix_b.outputs[2], mix_ash.inputs[6])

    vr = nt.nodes.new('ShaderNodeValue')
    vr.outputs[0].default_value = 0.90
    col_out, r_out = ak._add_dirt_and_dust(
        nt, mix_ash.outputs[2], vr.outputs[0],
        dust_amt=0.25, ao_dirt=0.45, mud_amt=0.35, mud_z=0.55
    )
    nt.links.new(col_out, bsdf.inputs['Base Color'])
    nt.links.new(r_out, bsdf.inputs['Roughness'])

    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.55
    bump.inputs['Distance'].default_value = 0.02
    nt.links.new(n_streak.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def _bus_rim_wheel(bm, center, radius, width, mat_idx, dual=False):
    """Heavy burnt steel wheel rim with NO tyre, resting on Z=0."""
    offsets = [-width * 0.58, width * 0.58] if dual else [0.0]
    for ox in offsets:
        cx, cy, cz = center[0] + ox, center[1], center[2]
        hw = width * 0.48
        prof = [
            (0.0, -hw * 0.3),
            (radius * 0.42, -hw * 0.3),
            (radius * 0.72, -hw * 0.5),
            (radius, -hw),
            (radius, hw),
            (radius * 0.72, hw * 0.5),
            (radius * 0.42, hw * 0.3),
            (0.0, hw * 0.3),
        ]
        ak.bmesh_lathe(bm, prof, segs=18, center=(cx, cy, cz), axis='X', mat_idx=mat_idx)


def build():
    ak.reset_scene()

    mat_burnt = mat_bus_burnt()
    mat_char = ak.mat_burnt("MAT_Bus_Charred", (0.03, 0.028, 0.026), (0.14, 0.07, 0.03), 0.94)
    mat_rim = ak.mat_rusted_metal("MAT_Bus_Rim", (0.16, 0.14, 0.13), (0.28, 0.09, 0.03), 0.78, 0.55)

    mats = [mat_burnt, mat_char, mat_rim]
    I_BURNT, I_CHAR, I_RIM = 0, 1, 2

    bm = bmesh.new()

    # Bus dimensions: ~11.0m long (-5.50..+5.50), 2.50m wide (-1.25..+1.25), 3.20m tall
    # Sitting on rims (r=0.29m) -> chassis floor z = 0.62m (lower than inflated bus!)
    fy, ry = -3.35, 2.75
    rim_r = 0.29
    z_bot = 0.28
    z_floor = 0.62
    z_waist = 1.44
    z_eave = 2.68
    z_roof = 2.86
    hw = 1.24

    # 1. Burnt Steel Rims (no tyres!) + Axles + Chassis Frame
    for sx in (-1.0, 1.0):
        _bus_rim_wheel(bm, (sx * 1.02, fy, rim_r), rim_r, 0.26, I_RIM, dual=False)
        _bus_rim_wheel(bm, (sx * 0.92, ry, rim_r), rim_r, 0.25, I_RIM, dual=True)
    ak.bmesh_box(bm, 1.90, 0.12, 0.12, center=(0, fy, rim_r), mat_idx=I_RIM)
    ak.bmesh_box(bm, 1.90, 0.14, 0.14, center=(0, ry, rim_r), mat_idx=I_RIM)
    for sx in (-0.48, 0.48):
        ak.bmesh_box(bm, 0.12, 10.6, 0.18, center=(sx, 0.0, 0.48), mat_idx=I_RIM)

    # 2. Floor Deck & Front/Rear Stepwells
    ak.bmesh_box(bm, 2.42, 10.85, 0.08, center=(0, 0.0, z_floor), mat_idx=I_CHAR)

    # 3. Side Lower Body Panels (between wheel wells & passenger doors on -X)
    # Right side (+X): solid lower skirt except wheel cutouts
    right_lower_segs = [
        (-5.45, fy - 0.56),   # front overhang
        (fy + 0.56, ry - 0.62),  # main right body skirt
        (ry + 0.62, 5.45),    # rear overhang
    ]
    for y0, y1 in right_lower_segs:
        cy = (y0 + y1) * 0.5
        dy = y1 - y0
        ak.bmesh_box(bm, 0.08, dy, z_waist - z_bot, center=(hw - 0.04, cy, (z_bot + z_waist) * 0.5),
                     mat_idx=I_BURNT)
    # Above wheel arches on +X
    for wy, wlen in ((fy, 1.16), (ry, 1.28)):
        ak.bmesh_box(bm, 0.08, wlen, z_waist - 0.84, center=(hw - 0.04, wy, (0.84 + z_waist) * 0.5),
                     mat_idx=I_BURNT)
        # Inner wheel arch hood inside bus
        ak.bmesh_box(bm, 0.54, wlen, 0.34, center=(hw - 0.30, wy, 0.78), mat_idx=I_CHAR)

    # Left side (-X): front door opening (-5.10 .. -4.25), rear door opening (+3.75 .. +4.60)
    left_lower_segs = [
        (-5.45, -5.12),
        (-4.22, fy - 0.56),
        (fy + 0.56, ry - 0.62),
        (ry + 0.62, 3.72),
        (4.62, 5.45),
    ]
    for y0, y1 in left_lower_segs:
        cy = (y0 + y1) * 0.5
        dy = y1 - y0
        ak.bmesh_box(bm, 0.08, dy, z_waist - z_bot, center=(-hw + 0.04, cy, (z_bot + z_waist) * 0.5),
                     mat_idx=I_BURNT)
    for wy, wlen in ((fy, 1.16), (ry, 1.28)):
        ak.bmesh_box(bm, 0.08, wlen, z_waist - 0.84, center=(-hw + 0.04, wy, (0.84 + z_waist) * 0.5),
                     mat_idx=I_BURNT)
        ak.bmesh_box(bm, 0.54, wlen, 0.34, center=(-hw + 0.30, wy, 0.78), mat_idx=I_CHAR)

    # Rub-rail ribs along both sides
    for sx in (-1.0, 1.0):
        ak.bmesh_box(bm, 0.04, 10.7, 0.06, center=(sx * hw, 0.0, 0.92), mat_idx=I_RIM)
        ak.bmesh_box(bm, 0.04, 10.7, 0.06, center=(sx * hw, 0.0, z_waist - 0.04), mat_idx=I_RIM)

    # 4. Window Pillars (NO GLASS! Hollow charred window frames)
    pillar_ys = [-5.42, -5.12, -4.22, -3.15, -2.05, -0.95, 0.15, 1.25, 2.35, 3.72, 4.62, 5.42]
    rng = random.Random(77)
    for sx in (-1.0, 1.0):
        for py in pillar_ys:
            # Slight heat warp on some pillars
            warp_x = rng.uniform(-0.025, 0.025) if -3.5 < py < 4.0 else 0.0
            ak.bmesh_box(bm, 0.08, 0.10, z_eave - z_waist,
                         center=(sx * (hw - 0.04) + warp_x, py, (z_waist + z_eave) * 0.5),
                         rot=(0, warp_x * 1.2, 0), mat_idx=I_BURNT)
        # Upper window header rail
        ak.bmesh_box(bm, 0.09, 10.88, 0.14, center=(sx * (hw - 0.04), 0.0, z_eave), mat_idx=I_BURNT)

    # 5. Front Nose, Empty Windscreen Bays, Empty Headlight Sockets, Scorched Bumper
    ak.bmesh_box(bm, 2.46, 0.18, 0.22, center=(0, -5.48, 0.42),
                 rot=(0, math.radians(-1.5), 0), mat_idx=I_RIM, bevel=0.02)
    ak.bmesh_box(bm, 2.42, 0.12, z_waist - z_bot, center=(0, -5.42, (z_bot + z_waist) * 0.5), mat_idx=I_BURNT)
    # Front radiator grille slats + empty headlight sockets
    ak.bmesh_box(bm, 1.15, 0.05, 0.42, center=(0, -5.47, 0.86), mat_idx=I_CHAR)
    for gz in range(5):
        ak.bmesh_box(bm, 1.08, 0.06, 0.02, center=(0, -5.49, 0.70 + gz * 0.08), mat_idx=I_RIM)
    for sx in (-0.88, 0.88):
        ak.bmesh_box(bm, 0.30, 0.08, 0.16, center=(sx, -5.46, 0.74), mat_idx=I_CHAR)
    # Front windscreen center pillar & header (NO glass)
    ak.bmesh_box(bm, 0.08, 0.10, z_eave - z_waist, center=(0, -5.42, (z_waist + z_eave) * 0.5), mat_idx=I_BURNT)
    ak.bmesh_box(bm, 2.42, 0.12, 0.18, center=(0, -5.42, z_eave), mat_idx=I_BURNT)

    # 6. Rear Wall & Empty Rear Window
    ak.bmesh_box(bm, 2.46, 0.18, 0.20, center=(0, 5.48, 0.44), mat_idx=I_RIM)
    ak.bmesh_box(bm, 2.42, 0.12, 1.26, center=(0, 5.42, 0.96), mat_idx=I_BURNT)
    ak.bmesh_box(bm, 2.42, 0.12, 0.20, center=(0, 5.42, z_eave), mat_idx=I_BURNT)
    for sx in (-1.0, 1.0):
        ak.bmesh_box(bm, 0.36, 0.12, z_eave - 1.56, center=(sx * 1.02, 5.42, (1.56 + z_eave) * 0.5), mat_idx=I_BURNT)

    # 7. Curved Scorched Roof & Bent Luggage Rack (to 3.20m)
    roof_stations = [-5.44 + 10.88 * i / 8.0 for i in range(9)]
    roof_outer = []
    roof_inner = []
    for y in roof_stations:
        sag = -0.04 * math.sin((y + 2.0) * 0.8) if -3.0 < y < 3.0 else 0.0
        roof_outer.append([
            (-hw, y, z_eave), (-hw * 0.88, y, z_roof - 0.04 + sag),
            (0.0, y, z_roof + 0.05 + sag),
            (hw * 0.88, y, z_roof - 0.04 + sag), (hw, y, z_eave),
        ])
        roof_inner.append([
            (-hw + 0.08, y, z_eave - 0.04), (-hw * 0.84, y, z_roof - 0.09 + sag),
            (0.0, y, z_roof + sag),
            (hw * 0.84, y, z_roof - 0.09 + sag), (hw - 0.08, y, z_eave - 0.04),
        ])
    ak.bmesh_loft(bm, roof_outer, closed=False, mat_idx=I_BURNT)
    ak.bmesh_loft(bm, list(reversed(roof_inner)), closed=False, mat_idx=I_CHAR)
    # Front/rear roof caps
    ak.bmesh_loft(bm, [roof_outer[0], roof_inner[0]], closed=False, mat_idx=I_BURNT)
    ak.bmesh_loft(bm, [roof_inner[-1], roof_outer[-1]], closed=False, mat_idx=I_BURNT)

    # Roof luggage carrier rails (reaching ~3.18m height!)
    for sx in (-0.98, 0.98):
        ak.bmesh_tube(bm, [
            (sx, -2.5, z_roof + 0.02),
            (sx, -2.5, 3.16),
            (sx, 0.8, 3.18),
            (sx, 4.6, 3.14),
            (sx, 4.6, z_roof + 0.02),
        ], radius=0.024, segs=6, mat_idx=I_RIM)
        for py in (-1.2, 0.5, 2.2, 3.6):
            ak.bmesh_cyl(bm, 0.018, 0.018, 0.28, segs=6, center=(sx, py, 3.01), mat_idx=I_RIM)
    for ry_b in (-2.5, -0.5, 1.5, 3.2, 4.6):
        ak.bmesh_cyl(bm, 0.018, 0.018, 1.96, segs=6, center=(0, ry_b, 3.16), axis='X', mat_idx=I_RIM)

    # 8. Melted / Charred Interior Seats + Driver Steering Wheel (+X)
    # Driver area (+X, y = -4.7)
    ak.bmesh_box(bm, 0.85, 0.45, 0.44, center=(0.68, -5.15, 0.95), mat_idx=I_CHAR)
    ak.bmesh_cyl(bm, 0.025, 0.025, 0.55, segs=6, center=(0.68, -4.92, 1.24),
                 rot=(math.radians(28), 0, 0), mat_idx=I_RIM)
    ak.bmesh_tube(bm, [
        (0.68 + 0.21 * math.cos(a), -4.76 - 0.06 * math.sin(a), 1.46 + 0.21 * math.sin(a))
        for a in [2 * math.pi * i / 12 for i in range(12)]
    ], radius=0.018, segs=6, closed=True, mat_idx=I_CHAR)

    # Rows of double passenger seats (left x=-0.76, right x=+0.76) melted & warped!
    seat_ys = [-3.6, -2.7, -1.8, -0.9, 0.0, 0.9, 1.8, 2.7, 3.45]
    for idx_r, sy in enumerate(seat_ys):
        for sx in (-0.75, 0.75):
            # Skip left door bays
            if sx < 0 and (sy < -3.9 or sy > 3.2):
                continue
            lean_x = rng.uniform(-0.18, 0.18)
            lean_y = rng.uniform(-0.15, 0.22)
            # Steel seat legs
            ak.bmesh_box(bm, 0.64, 0.04, 0.36, center=(sx, sy, z_floor + 0.18), mat_idx=I_RIM)
            # Melted/slumped seat cushion & backrest
            ak.bmesh_sphere(bm, 0.38, 0.24, 0.08, segs=8, rings=5,
                            center=(sx, sy, z_floor + 0.39),
                            rot=(lean_y * 0.4, lean_x * 0.5, 0),
                            mat_idx=I_CHAR, noise_amp=0.18, seed=idx_r * 13 + int(sx * 10))
            ak.bmesh_box(bm, 0.68, 0.09, 0.52, center=(sx, sy + 0.19, z_floor + 0.66),
                         rot=(lean_y, lean_x, 0), mat_idx=I_CHAR, bevel=0.02)

    bus_obj = ak.create_obj("bus_burnt", bm, mats=mats, sharp_deg=42.0)
    bus_obj.rotation_euler = Euler((0.0, math.radians(0.8), 0.0), 'XYZ')
    ak.finalize_and_place(bus_obj)

    objs = [bus_obj]
    ak.unwrap_and_bake(objs, "bus_burnt", tex_size=1024)
    ak.export_and_qa(objs, "bus_burnt.glb", budget_tris=15000, qa_views=True)


if __name__ == "__main__":
    build()
