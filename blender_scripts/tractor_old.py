import math
import os
import sys
import random
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asset_kit as ak


def mat_tractor_peeling_red():
    """Peeling weathered red tractor paint revealing dark primer and rust."""
    mat, nt, bsdf, _ = ak._new_mat("MAT_Tractor_Red", bare_metal=False)
    tc = nt.nodes.new('ShaderNodeTexCoord')

    n_fade = nt.nodes.new('ShaderNodeTexNoise')
    n_fade.inputs['Scale'].default_value = 3.0
    n_fade.inputs['Detail'].default_value = 6.0
    nt.links.new(tc.outputs['Object'], n_fade.inputs['Vector'])

    mix_p = nt.nodes.new('ShaderNodeMix')
    mix_p.data_type = 'RGBA'
    mix_p.inputs[6].default_value = (0.48, 0.055, 0.035, 1.0)
    mix_p.inputs[7].default_value = (0.62, 0.16, 0.09, 1.0)
    nt.links.new(n_fade.outputs['Fac'], mix_p.inputs[0])

    # Peeling patches exposing rust/dark primer
    n_peel = nt.nodes.new('ShaderNodeTexVoronoi')
    n_peel.inputs['Scale'].default_value = 7.5
    nt.links.new(tc.outputs['Object'], n_peel.inputs['Vector'])

    n_warp = nt.nodes.new('ShaderNodeTexNoise')
    n_warp.inputs['Scale'].default_value = 11.0
    n_warp.inputs['Detail'].default_value = 7.0
    nt.links.new(tc.outputs['Object'], n_warp.inputs['Vector'])

    mix_m = nt.nodes.new('ShaderNodeMath')
    mix_m.operation = 'MULTIPLY'
    nt.links.new(n_peel.outputs['Distance'], mix_m.inputs[0])
    nt.links.new(n_warp.outputs['Fac'], mix_m.inputs[1])

    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.24
    ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
    ramp.color_ramp.elements[1].position = 0.31
    ramp.color_ramp.elements[1].color = (1, 1, 1, 1)
    nt.links.new(mix_m.outputs['Value'], ramp.inputs['Fac'])

    mix_rust = nt.nodes.new('ShaderNodeMix')
    mix_rust.data_type = 'RGBA'
    mix_rust.inputs[7].default_value = (0.22, 0.075, 0.028, 1.0)
    nt.links.new(ramp.outputs['Color'], mix_rust.inputs[0])
    nt.links.new(mix_p.outputs[2], mix_rust.inputs[6])

    mix_r = nt.nodes.new('ShaderNodeMix')
    mix_r.data_type = 'FLOAT'
    mix_r.inputs[2].default_value = 0.45
    mix_r.inputs[3].default_value = 0.90
    nt.links.new(ramp.outputs['Color'], mix_r.inputs[0])

    col_out, r_out = ak._add_dirt_and_dust(
        nt, mix_rust.outputs[2], mix_r.outputs[0],
        dust_amt=0.38, ao_dirt=0.40, mud_amt=0.60, mud_z=0.65
    )
    nt.links.new(col_out, bsdf.inputs['Base Color'])
    nt.links.new(r_out, bsdf.inputs['Roughness'])

    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.55
    bump.inputs['Distance'].default_value = 0.015
    nt.links.new(ramp.outputs['Color'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def _tractor_rear_wheel(bm, center, radius, width, mat_tire, mat_rim):
    """Build large rear tractor wheel with chunky angled chevron tread lugs."""
    ak.bmesh_wheel(bm, radius=radius - 0.03, width=width, tire_thick=0.28,
                   rim_radius=radius * 0.54, segs=22, center=center, axis='X',
                   mat_tire=mat_tire, mat_rim=mat_rim, flat=False, hub_depth=0.08)
    cx, cy, cz = center
    n_lugs = 20
    lug_r = radius - 0.02
    for i in range(n_lugs):
        a = 2.0 * math.pi * i / n_lugs
        for side_x, tilt in ((-width * 0.22, 0.42), (width * 0.22, -0.42)):
            a_off = a + (0.0 if side_x < 0 else math.pi / n_lugs)
            ly = cy + math.cos(a_off) * lug_r
            lz = cz + math.sin(a_off) * lug_r
            # Radial normal is (0, cos, sin); align lug cleanly tangent to tire
            ak.bmesh_box(bm, width * 0.42, 0.055, 0.045,
                         center=(cx + side_x, ly, lz),
                         rot=(a_off, 0.0, tilt), mat_idx=mat_tire)


def build():
    ak.reset_scene()

    mat_red = mat_tractor_peeling_red()
    mat_iron = ak.mat_rusted_metal("MAT_Tractor_CastIron", (0.14, 0.14, 0.15),
                                   (0.24, 0.085, 0.03), rust_amt=0.52, bare_metallic=0.65)
    mat_exhaust = ak.mat_rusted_metal("MAT_Tractor_Exhaust", (0.16, 0.14, 0.13),
                                      (0.28, 0.09, 0.03), rust_amt=0.75, bare_metallic=0.55)
    mat_tire = ak.mat_rubber("MAT_Tractor_Tire", (0.06, 0.055, 0.05), mud_amt=0.82, z_mud=0.45, roughness=0.88)
    mat_rim = ak.mat_weathered_paint("MAT_Tractor_Rim", (0.68, 0.65, 0.56), (0.55, 0.50, 0.42),
                                     rust_amt=0.45, mud_amt=0.55, mud_z=0.5, dust_amt=0.35)
    mat_seat = ak.mat_plastic("MAT_Tractor_Seat", (0.08, 0.075, 0.07), 0.45, 0.72)
    mat_foam = ak.mat_fabric("MAT_Tractor_Foam", (0.62, 0.52, 0.22), 0.40, 28.0, 0.94)
    mat_head = ak.mat_glass("MAT_Tractor_Headlight", (0.52, 0.52, 0.48), alpha=0.88)

    mats = [mat_red, mat_iron, mat_exhaust, mat_tire, mat_rim, mat_seat, mat_foam, mat_head]
    I_RED, I_IRON, I_EXH, I_TIRE, I_RIM, I_SEAT, I_FOAM, I_HEAD = range(8)

    bm = bmesh.new()

    # Dimensions: ~3.4m long (-1.70..+1.70), 1.80m wide, 2.40m tall
    # Big rear wheels: r=0.72, w=0.36 at y=+0.88, x=+/-0.70
    # Small front wheels: r=0.36, w=0.18 at y=-1.18, x=+/-0.62
    ry, fy = 0.88, -1.18
    rr, fr = 0.72, 0.36

    # 1. Big Rear Wheels & Small Front Wheels
    for sx in (-1.0, 1.0):
        _tractor_rear_wheel(bm, (sx * 0.70, ry, rr), radius=rr, width=0.36,
                            mat_tire=I_TIRE, mat_rim=I_RIM)
        ak.bmesh_wheel(bm, radius=fr, width=0.18, tire_thick=0.12, rim_radius=0.22,
                       segs=16, center=(sx * 0.62, fy, fr), axis='X',
                       mat_tire=I_TIRE, mat_rim=I_RIM)

    # 2. Front Axle Beam & Rear Differential Axle Housing
    ak.bmesh_box(bm, 1.18, 0.11, 0.11, center=(0, fy, fr), mat_idx=I_IRON)
    ak.bmesh_cyl(bm, 0.12, 0.12, 1.24, segs=12, center=(0, ry, rr), axis='X', mat_idx=I_IRON)
    ak.bmesh_box(bm, 0.42, 0.48, 0.42, center=(0, ry, rr), mat_idx=I_IRON, bevel=0.03)
    # Front weights / bumper bar
    ak.bmesh_box(bm, 0.72, 0.16, 0.22, center=(0, -1.62, 0.62), mat_idx=I_IRON, bevel=0.02)

    # 3. Cast-Iron Spine & Exposed Engine Block
    ak.bmesh_box(bm, 0.34, 2.25, 0.34, center=(0, -0.22, 0.68), mat_idx=I_IRON, bevel=0.02)
    # Engine cylinder block, sump, manifolds, cooling fins
    ak.bmesh_box(bm, 0.44, 0.92, 0.42, center=(0, -0.78, 0.94), mat_idx=I_IRON, bevel=0.02)
    ak.bmesh_box(bm, 0.48, 0.22, 0.48, center=(0, -1.36, 0.96), mat_idx=I_IRON, bevel=0.02)  # radiator

    # 4. Sculpted Red Tractor Bonnet / Hood (y = -1.52 .. -0.14)
    hood_stations = [
        (-1.52, 0.24, 0.74, 1.38),
        (-1.38, 0.27, 1.02, 1.44),
        (-0.80, 0.29, 1.05, 1.48),
        (-0.14, 0.31, 1.05, 1.50),
    ]
    hood_profs = []
    for (y, hw, zb, zt) in hood_stations:
        hood_profs.append([
            (-hw, y, zb), (-hw, y, zt - 0.08), (-hw * 0.6, y, zt),
            (0.0, y, zt + 0.03),
            (hw * 0.6, y, zt), (hw, y, zt - 0.08), (hw, y, zb),
        ])
    ak.bmesh_loft(bm, hood_profs, closed=True, cap_ends=True, mat_idx=I_RED)
    # Front grille mesh insert & badge plate (no logo)
    ak.bmesh_box(bm, 0.40, 0.05, 0.44, center=(0, -1.51, 1.12), mat_idx=I_IRON)
    # Side-mounted Twin Headlights
    for sx in (-1.0, 1.0):
        ak.bmesh_box(bm, 0.14, 0.04, 0.04, center=(sx * 0.32, -1.34, 1.12), mat_idx=I_IRON)
        ak.bmesh_cyl(bm, 0.075, 0.075, 0.11, segs=12, center=(sx * 0.40, -1.34, 1.12), axis='Y', mat_idx=I_RED)
        ak.bmesh_cyl(bm, 0.068, 0.068, 0.02, segs=12, center=(sx * 0.40, -1.39, 1.12), axis='Y', mat_idx=I_HEAD)

    # 5. Tall Vertical Exhaust Stack (reaching ~2.38m height!)
    ak.bmesh_tube(bm, [
        (0.22, -0.78, 1.10),
        (0.32, -0.78, 1.16),
        (0.34, -0.78, 1.48),
        (0.34, -0.78, 2.36),
    ], radius=0.036, segs=10, mat_idx=I_EXH)
    # Muffler canister barrel & bent rain flap
    ak.bmesh_cyl(bm, 0.072, 0.072, 0.48, segs=12, center=(0.34, -0.78, 1.82), axis='Z', mat_idx=I_EXH)
    ak.bmesh_box(bm, 0.09, 0.09, 0.015, center=(0.35, -0.78, 2.38),
                 rot=(0.0, math.radians(-22), 0.0), mat_idx=I_EXH)

    # 6. Rear Mudguard Fenders (curved shell over big rear wheels)
    for sx in (-1.0, 1.0):
        f_rings = []
        fx_in, fx_out = sx * 0.44, sx * 0.88
        if fx_in > fx_out:
            fx_in, fx_out = fx_out, fx_in
        for ai in range(11):
            a = math.radians(-15 + 150 * ai / 10.0)  # wraps from back-top to front-bottom step
            fy_p = ry + math.cos(a) * 0.84
            fz_p = rr + math.sin(a) * 0.84
            fy_o = ry + math.cos(a) * 0.88
            fz_o = rr + math.sin(a) * 0.88
            f_rings.append([
                (fx_in, fy_p, fz_p), (fx_out, fy_p, fz_p),
                (fx_out, fy_o, fz_o), (fx_in, fy_o, fz_o),
            ])
        ak.bmesh_loft(bm, f_rings, closed=True, cap_ends=True, mat_idx=I_RED)
        # Footstep platform
        ak.bmesh_box(bm, 0.30, 0.56, 0.04, center=(sx * 0.34, 0.02, 0.60), mat_idx=I_IRON)
        # Fender grab handles
        ak.bmesh_tube(bm, [
            (sx * 0.64, ry - 0.10, 1.60),
            (sx * 0.64, ry - 0.10, 1.70),
            (sx * 0.64, ry + 0.18, 1.70),
            (sx * 0.64, ry + 0.18, 1.60),
        ], radius=0.016, segs=6, mat_idx=I_IRON)

    # 7. Operator Controls: Dash cowl, Steering Column + Wheel, Gear Levers, Torn Seat Cushion
    ak.bmesh_box(bm, 0.44, 0.24, 0.42, center=(0, -0.05, 1.24), mat_idx=I_RED, bevel=0.02)
    ak.bmesh_cyl(bm, 0.025, 0.025, 0.44, segs=8, center=(0, 0.14, 1.44),
                 axis='Y', rot=(math.radians(-48), 0, 0), mat_idx=I_IRON)
    # Steering wheel
    sc = Vector((0, 0.30, 1.60))
    tilt_m = Matrix.Rotation(math.radians(-48), 4, 'X')
    wheel_pts = [tuple(sc + (tilt_m @ Vector((0.20 * math.cos(a), 0.20 * math.sin(a), 0))))
                 for a in [2 * math.pi * i / 14 for i in range(14)]]
    ak.bmesh_tube(bm, wheel_pts, radius=0.018, segs=6, closed=True, mat_idx=I_SEAT)
    for sp_a in (0, 2.094, 4.188):
        p_out = sc + (tilt_m @ Vector((0.19 * math.cos(sp_a), 0.19 * math.sin(sp_a), 0)))
        ak.bmesh_tube(bm, [tuple(sc), tuple(p_out)], radius=0.010, segs=5, mat_idx=I_IRON)
    # Gear levers
    for gx, gy, ang in ((-0.08, 0.08, 0.15), (0.08, 0.12, -0.18)):
        ak.bmesh_cyl(bm, 0.012, 0.012, 0.42, segs=6, center=(gx, gy, 1.05),
                     rot=(ang, 0, 0), mat_idx=I_IRON)
        ak.bmesh_sphere(bm, 0.026, 0.026, 0.026, segs=8, rings=6,
                        center=(gx, gy - 0.04 * math.sin(ang), 1.26), mat_idx=I_SEAT)

    # Torn Seat Cushion on spring pan
    ak.bmesh_box(bm, 0.16, 0.18, 0.18, center=(0, 0.78, 0.96), mat_idx=I_IRON)
    ak.bmesh_box(bm, 0.46, 0.42, 0.08, center=(0, 0.78, 1.08), mat_idx=I_SEAT, bevel=0.02)
    ak.bmesh_box(bm, 0.44, 0.08, 0.32, center=(0, 0.96, 1.24),
                 rot=(math.radians(-12), 0, 0), mat_idx=I_SEAT, bevel=0.02)
    # Ripped foam chunk bursting out of seat corner (+X side)
    ak.bmesh_sphere(bm, 0.12, 0.13, 0.06, segs=10, rings=6,
                    center=(0.14, 0.72, 1.12), mat_idx=I_FOAM, noise_amp=0.22, seed=19)
    ak.bmesh_sphere(bm, 0.08, 0.10, 0.05, segs=8, rings=5,
                    center=(0.16, 0.88, 1.22), mat_idx=I_FOAM, noise_amp=0.25, seed=23)

    # 8. Rear ROPS Rollbar & 3-Point Hitch Arms
    ak.bmesh_tube(bm, [
        (-0.44, 1.22, 1.05),
        (-0.44, 1.22, 2.34),
        (0.44, 1.22, 2.34),
        (0.44, 1.22, 1.05),
    ], radius=0.036, segs=8, mat_idx=I_IRON)
    for sx in (-0.30, 0.30):
        ak.bmesh_box(bm, 0.05, 0.62, 0.07, center=(sx, 1.38, 0.56),
                     rot=(math.radians(-8), 0, 0), mat_idx=I_IRON)
    ak.bmesh_box(bm, 0.68, 0.06, 0.05, center=(0, 1.66, 0.52), mat_idx=I_IRON)

    tractor_obj = ak.create_obj("tractor_old", bm, mats=mats, sharp_deg=42.0)
    ak.finalize_and_place(tractor_obj)

    objs = [tractor_obj]
    ak.unwrap_and_bake(objs, "tractor_old", tex_size=1024)
    ak.export_and_qa(objs, "tractor_old.glb", budget_tris=12000, qa_views=True)


if __name__ == "__main__":
    build()
