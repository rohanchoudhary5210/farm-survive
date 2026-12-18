import math
import os
import sys
import random
import numpy as np
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asset_kit as ak


def make_crack_texture(out_path):
    """Generate dark dusty glass base texture with spiderweb cracks."""
    c = ak.Canvas2D(512, 512, bg=(0.045, 0.068, 0.062, 1.0))
    yy, xx = np.mgrid[:512, :512]
    dist_edge = np.minimum(np.minimum(xx, 511 - xx), np.minimum(yy, 511 - yy))
    dust = np.clip(1.0 - dist_edge / 65.0, 0.0, 1.0) * 0.24
    c.buf[:, :, 0] += dust * 0.35
    c.buf[:, :, 1] += dust * 0.30
    c.buf[:, :, 2] += dust * 0.22

    ix, iy = 185, 220
    c.circle(ix, iy, 8, (0.62, 0.65, 0.64, 0.9), soft=3.5)
    rng = random.Random(42)
    rays = 15
    rings = [22, 48, 86, 138, 200]
    ray_pts = []
    for r_i in range(rays):
        ang = 2.0 * math.pi * r_i / rays + rng.uniform(-0.12, 0.12)
        length = rng.uniform(125, 250)
        pts = [(ix, iy)]
        cur_a = ang
        for step_r in rings + [length]:
            if step_r <= length:
                cur_a += rng.uniform(-0.08, 0.08)
                pts.append((ix + math.cos(cur_a) * step_r, iy + math.sin(cur_a) * step_r))
        ray_pts.append(pts)
        for k in range(len(pts) - 1):
            thick = 2.6 if k < 2 else 1.4
            c.line(pts[k][0], pts[k][1], pts[k + 1][0], pts[k + 1][1],
                   thick, (0.76, 0.80, 0.79, 0.94))
    for ring_idx in range(1, len(rings)):
        for r_i in range(rays):
            pA, pB = ray_pts[r_i], ray_pts[(r_i + 1) % rays]
            if ring_idx < len(pA) and ring_idx < len(pB) and rng.random() < 0.82:
                c.line(pA[ring_idx][0], pA[ring_idx][1],
                       pB[ring_idx][0], pB[ring_idx][1],
                       1.3, (0.68, 0.72, 0.71, 0.88))
    c.add_noise(amp=0.015, seed=7)
    c.save_image(out_path, is_png=False)


def build_hatchback_body_mat():
    """Faded white paint with targeted rust on wheel arches & door bottoms + roof/bonnet dust."""
    mat, nt, bsdf, _ = ak._new_mat("MAT_Car_White", bare_metal=False)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs['Vector'])

    n_paint = nt.nodes.new('ShaderNodeTexNoise')
    n_paint.inputs['Scale'].default_value = 2.2
    n_paint.inputs['Detail'].default_value = 6.0
    nt.links.new(tc.outputs['Object'], n_paint.inputs['Vector'])

    mix_p = nt.nodes.new('ShaderNodeMix')
    mix_p.data_type = 'RGBA'
    mix_p.inputs[6].default_value = (0.72, 0.70, 0.64, 1.0)
    mix_p.inputs[7].default_value = (0.58, 0.55, 0.48, 1.0)
    nt.links.new(n_paint.outputs['Fac'], mix_p.inputs[0])

    # Wheel arch & door-bottom rust mask (Z < 0.46)
    n_rust = nt.nodes.new('ShaderNodeTexNoise')
    n_rust.inputs['Scale'].default_value = 9.0
    n_rust.inputs['Detail'].default_value = 8.0
    nt.links.new(tc.outputs['Object'], n_rust.inputs['Vector'])

    map_low = nt.nodes.new('ShaderNodeMapRange')
    map_low.inputs['From Min'].default_value = 0.22
    map_low.inputs['From Max'].default_value = 0.52
    map_low.inputs['To Min'].default_value = 1.0
    map_low.inputs['To Max'].default_value = 0.18
    nt.links.new(sep.outputs['Z'], map_low.inputs['Value'])

    mul_r = nt.nodes.new('ShaderNodeMath')
    mul_r.operation = 'MULTIPLY'
    nt.links.new(map_low.outputs['Result'], mul_r.inputs[0])
    nt.links.new(n_rust.outputs['Fac'], mul_r.inputs[1])

    ramp_r = nt.nodes.new('ShaderNodeValToRGB')
    ramp_r.color_ramp.elements[0].position = 0.28
    ramp_r.color_ramp.elements[0].color = (0, 0, 0, 1)
    ramp_r.color_ramp.elements[1].position = 0.44
    ramp_r.color_ramp.elements[1].color = (1, 1, 1, 1)
    nt.links.new(mul_r.outputs['Value'], ramp_r.inputs['Fac'])

    mix_rust = nt.nodes.new('ShaderNodeMix')
    mix_rust.data_type = 'RGBA'
    mix_rust.inputs[7].default_value = (0.24, 0.085, 0.032, 1.0)
    nt.links.new(ramp_r.outputs['Color'], mix_rust.inputs[0])
    nt.links.new(mix_p.outputs[2], mix_rust.inputs[6])

    mix_rr = nt.nodes.new('ShaderNodeMix')
    mix_rr.data_type = 'FLOAT'
    mix_rr.inputs[2].default_value = 0.46
    mix_rr.inputs[3].default_value = 0.88
    nt.links.new(ramp_r.outputs['Color'], mix_rr.inputs[0])

    col_out, r_out = ak._add_dirt_and_dust(
        nt, mix_rust.outputs[2], mix_rr.outputs[0],
        dust_amt=0.45, ao_dirt=0.38, mud_amt=0.32, mud_z=0.32,
        dust_rgb=(0.52, 0.47, 0.38, 1.0)
    )
    nt.links.new(col_out, bsdf.inputs['Base Color'])
    nt.links.new(r_out, bsdf.inputs['Roughness'])

    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.45
    bump.inputs['Distance'].default_value = 0.012
    nt.links.new(n_rust.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def _beam_between(bm, p0, p1, wx, wy, mat_idx=0):
    """Create a box beam spanning cleanly between 3D points p0 and p1."""
    v0, v1 = Vector(p0), Vector(p1)
    d = v1 - v0
    L = d.length
    mid = (v0 + v1) * 0.5
    q = Vector((0, 0, 1)).rotation_difference(d.normalized())
    res = bmesh.ops.create_cube(bm, size=1.0)
    verts = res['verts']
    M = Matrix.Translation(mid) @ q.to_matrix().to_4x4() @ Matrix.Diagonal((wx, wy, L, 1.0))
    bmesh.ops.transform(bm, matrix=M, verts=verts)
    faces = list({f for v in verts for f in v.link_faces})
    ak._tag_mat(faces, mat_idx)
    return verts


def _add_side_skirt_with_arches(bm, sx, fy, ry, wr_arch, mat_idx=0):
    """Build smooth outer side fender + wheel-arch lip + wheel well liner on side sx (-1 or +1)."""
    x_in = sx * 0.50
    x_mid = sx * 0.74
    x_out = sx * 0.78
    z_sill = 0.23
    z_belt = 0.84
    z_arch_c = 0.28

    # Build smooth continuous lower flank profile from front (-1.78) to rear (+1.76)
    # around semicircular wheel arches at fy=-1.14 and ry=+1.18
    arch_pts_f = []
    for i in range(9):
        a = math.pi * (1.0 - i / 8.0)  # pi (front) -> 0 (rear)
        arch_pts_f.append((fy + math.cos(a) * wr_arch, z_arch_c + math.sin(a) * wr_arch))

    arch_pts_r = []
    for i in range(9):
        a = math.pi * (1.0 - i / 8.0)
        arch_pts_r.append((ry + math.cos(a) * wr_arch, z_arch_c + math.sin(a) * wr_arch))

    # Build solid flank around front arch, sill, rear arch by vertical quad strips
    # Front bumper corner to front arch start
    y_f0 = -1.78
    y_f1 = fy - wr_arch
    y_f2 = fy + wr_arch
    y_r1 = ry - wr_arch
    y_r2 = ry + wr_arch
    y_end = 1.76

    # Top beltline height function
    def belt_z(y):
        if y < -0.68:
            t = (y - (-1.78)) / (-0.68 - (-1.78))
            return 0.62 + 0.25 * t
        elif y < 1.20:
            return 0.87 + 0.02 * ((y + 0.68) / 1.88)
        else:
            t = (y - 1.20) / (1.76 - 1.20)
            return 0.89 - 0.04 * t

    def belt_x(y):
        if y < -0.68:
            t = (y - (-1.78)) / (-0.68 - (-1.78))
            return sx * (0.68 + 0.08 * t)
        elif y > 1.25:
            t = (y - 1.25) / (1.76 - 1.25)
            return sx * (0.76 - 0.05 * t)
        return sx * 0.76

    # Helper to skin vertical profile [(y, z_bot), ...] up to (belt_x, belt_z) with thickness!
    def skin_flank(bot_pts, flip=False):
        outer_bot, outer_top, inner_bot, inner_top = [], [], [], []
        for (y, zb) in bot_pts:
            bx = belt_x(y)
            bz = belt_z(y)
            ox = bx + sx * 0.02
            ix = bx - sx * 0.08
            outer_bot.append(bm.verts.new((bx, y, zb)))
            outer_top.append(bm.verts.new((bx - sx * 0.02, y, bz)))
            inner_bot.append(bm.verts.new((ix, y, zb)))
            inner_top.append(bm.verts.new((ix, y, bz)))
        faces = []
        for i in range(len(bot_pts) - 1):
            # outer face
            faces.append(bm.faces.new((outer_bot[i], outer_bot[i + 1], outer_top[i + 1], outer_top[i])))
            # inner face
            faces.append(bm.faces.new((inner_bot[i + 1], inner_bot[i], inner_top[i], inner_top[i + 1])))
            # top cap
            faces.append(bm.faces.new((outer_top[i], outer_top[i + 1], inner_top[i + 1], inner_top[i])))
            # bottom arch rim
            faces.append(bm.faces.new((inner_bot[i], inner_bot[i + 1], outer_bot[i + 1], outer_bot[i])))
        ak._tag_mat(faces, mat_idx)

    # Front fender segment (front corner -> front arch -> door front)
    front_bot = [(y_f0, 0.30)] + arch_pts_f + [(-0.68, z_sill)]
    skin_flank(front_bot)

    # Middle rocker sill under doors (y=-0.68 .. y=0.84) — low sill only up to door bottom z=0.35!
    sill_y = [-0.68, 0.16, ry - wr_arch]
    sill_ob, sill_ot, sill_ib, sill_it = [], [], [], []
    for y in sill_y:
        bx = belt_x(y)
        sill_ob.append(bm.verts.new((bx, y, z_sill)))
        sill_ot.append(bm.verts.new((bx, y, 0.34)))
        sill_ib.append(bm.verts.new((bx - sx * 0.10, y, z_sill)))
        sill_it.append(bm.verts.new((bx - sx * 0.10, y, 0.34)))
    sfaces = []
    for i in range(2):
        sfaces.append(bm.faces.new((sill_ob[i], sill_ob[i + 1], sill_ot[i + 1], sill_ot[i])))
        sfaces.append(bm.faces.new((sill_ot[i], sill_ot[i + 1], sill_it[i + 1], sill_it[i])))
        sfaces.append(bm.faces.new((sill_ib[i + 1], sill_ib[i], sill_it[i], sill_it[i + 1])))
        sfaces.append(bm.faces.new((sill_ib[i], sill_ib[i + 1], sill_ob[i + 1], sill_ob[i])))
    ak._tag_mat(sfaces, mat_idx)

    # Rear quarter panel (door rear -> rear arch -> rear corner)
    rear_bot = [(0.82, z_sill)] + arch_pts_r + [(y_end, 0.32)]
    skin_flank(rear_bot)

    # Wheel well inner drum liners (keep hollow wheel wells dark, no seeing straight through car)
    for wy in (fy, ry):
        liner_prof = []
        for i in range(9):
            a = math.pi * (1.0 - i / 8.0)
            liner_prof.append((wy + math.cos(a) * wr_arch, z_arch_c + math.sin(a) * wr_arch))
        ak.bmesh_extrude_profile_x(bm, liner_prof, x_in, sx * 0.72, mat_idx=1, cap_sides=True)


def build():
    ak.reset_scene()

    crack_tex = os.path.join(ak.TEX_DIR, "_tmp_crack.jpg")
    make_crack_texture(crack_tex)

    # Materials
    mat_paint = build_hatchback_body_mat()
    mat_trim = ak.mat_plastic("MAT_Car_Trim", (0.08, 0.08, 0.085), 0.38, 0.65)
    mat_tire = ak.mat_rubber("MAT_Car_Tire", (0.055, 0.055, 0.06), 0.44, 0.22)
    mat_rim = ak.mat_rusted_metal("MAT_Car_Rim", (0.42, 0.43, 0.45), (0.24, 0.09, 0.03), 0.38, 0.78)
    mat_head = ak.mat_glass("MAT_Car_Headlight", (0.50, 0.52, 0.48), alpha=0.88)
    mat_leaf = ak.mat_fabric("MAT_Car_Leaves", (0.35, 0.21, 0.08), 0.3, 18.0, 0.85)
    mat_glass = ak.mat_glass("MAT_Car_Glass", (0.05, 0.08, 0.07), alpha=0.6)
    mat_crack = ak.mat_glass_cracked("MAT_Car_Windscreen", crack_tex, alpha=0.6)

    mats = [mat_paint, mat_trim, mat_tire, mat_rim, mat_head, mat_leaf, mat_glass, mat_crack]
    I_PAINT, I_TRIM, I_TIRE, I_RIM, I_HEAD, I_LEAF, I_GLASS, I_CRACK = range(8)

    bm = bmesh.new()

    fy, ry = -1.14, 1.18
    wr = 0.275
    wr_arch = 0.335
    tx = 0.66

    # 1. Floorpan & chassis undertray
    ak.bmesh_box(bm, 1.32, 3.45, 0.09, center=(0, 0.0, 0.26), mat_idx=I_TRIM)

    # 2. Smooth Lofted Hood/Bonnet & Front Nose (y = -1.80 .. -0.68)
    hood_stations = [
        (-1.80, 0.68, 0.32, 0.62),  # front nose
        (-1.66, 0.71, 0.36, 0.72),  # grille lip
        (-1.40, 0.74, 0.58, 0.78),  # front bonnet
        (-1.05, 0.75, 0.62, 0.83),  # mid bonnet
        (-0.68, 0.76, 0.62, 0.87),  # windscreen cowl
    ]
    hood_profs = []
    for (y, hw, zb, zt) in hood_stations:
        prof = [
            (-hw, y, zb),
            (-hw, y, zt - 0.04),
            (-hw * 0.55, y, zt + 0.015),
            (0.0, y, zt + 0.03),
            (hw * 0.55, y, zt + 0.015),
            (hw, y, zt - 0.04),
            (hw, y, zb),
        ]
        hood_profs.append(prof)
    ak.bmesh_loft(bm, hood_profs, closed=True, cap_ends=True, mat_idx=I_PAINT)

    # 3. Left & Right Side Flanks with smooth semicircular wheel arches
    for sx in (-1.0, 1.0):
        _add_side_skirt_with_arches(bm, sx, fy, ry, wr_arch, mat_idx=I_PAINT)

    # 4. Seamless Greenhouse Pillars, Roof, and Rear Hatch
    # Exact key corner coordinates:
    # Cowl corners: (+/-0.74, -0.68, 0.87)
    # Roof front:   (+/-0.61, -0.18, 1.44)
    # Roof mid (B): (+/-0.61,  0.22, 1.46)
    # Roof rear:    (+/-0.60,  1.24, 1.43)
    # Hatch waist:  (+/-0.73,  1.72, 0.89)
    # Rear bumper:  (+/-0.71,  1.78, 0.34)
    roof_profs = [
        [(-0.61, -0.18, 1.43), (-0.30, -0.18, 1.46), (0.0, -0.18, 1.47), (0.30, -0.18, 1.46), (0.61, -0.18, 1.43)],
        [(-0.61,  0.22, 1.44), (-0.30,  0.22, 1.48), (0.0,  0.22, 1.49), (0.30,  0.22, 1.48), (0.61,  0.22, 1.44)],
        [(-0.61,  0.76, 1.44), (-0.30,  0.76, 1.47), (0.0,  0.76, 1.48), (0.30,  0.76, 1.47), (0.61,  0.76, 1.44)],
        [(-0.60,  1.24, 1.42), (-0.30,  1.24, 1.45), (0.0,  1.24, 1.46), (0.30,  1.24, 1.45), (0.60,  1.24, 1.42)],
    ]
    # Give roof thickness (top + underside)
    roof_profs_bot = [
        [(x, y, z - 0.045) for (x, y, z) in p] for p in roof_profs
    ]
    # Loft top, bottom, front header, rear header, left & right rails
    for k in range(len(roof_profs)):
        pass
    ak.bmesh_loft(bm, roof_profs, closed=False, cap_ends=False, mat_idx=I_PAINT)
    ak.bmesh_loft(bm, list(reversed(roof_profs_bot)), closed=False, cap_ends=False, mat_idx=I_TRIM)
    # Front & rear header caps + side rails
    for side_idx in (0, -1):
        rail_p = [
            [roof_profs[k][side_idx], roof_profs_bot[k][side_idx]] for k in range(len(roof_profs))
        ]
        if side_idx == 0:
            rail_p = [list(reversed(r)) for r in rail_p]
        ak.bmesh_loft(bm, rail_p, closed=False, mat_idx=I_PAINT)
    ak.bmesh_loft(bm, [roof_profs[0], roof_profs_bot[0]], closed=False, mat_idx=I_PAINT)
    ak.bmesh_loft(bm, [roof_profs_bot[-1], roof_profs[-1]], closed=False, mat_idx=I_PAINT)

    # Pillars & Rear Hatch Framing
    for sx in (-1.0, 1.0):
        # A-pillar (cowl to roof front)
        _beam_between(bm, (sx * 0.72, -0.68, 0.86), (sx * 0.59, -0.18, 1.43), 0.065, 0.075, mat_idx=I_PAINT)
        # B-pillar (beltline to roof mid)
        _beam_between(bm, (sx * 0.74, 0.16, 0.86), (sx * 0.59, 0.19, 1.44), 0.065, 0.095, mat_idx=I_PAINT)
        # C-pillar (rear roof to hatch waist)
        _beam_between(bm, (sx * 0.58, 1.24, 1.42), (sx * 0.71, 1.72, 0.88), 0.08, 0.14, mat_idx=I_PAINT)
    # Fill rear quarter C/D pillar triangle cleanly (between rear door y=0.84 and C-pillar y=1.72)
    for sx in (-1.0, 1.0):
        # Quarter window frame + solid quarter panel body corner
        ak.bmesh_loft(bm, [
            [(sx * 0.72, 0.84, 0.87), (sx * 0.71, 1.72, 0.88), (sx * 0.59, 1.24, 1.42)],
            [(sx * 0.65, 0.84, 0.87), (sx * 0.64, 1.72, 0.88), (sx * 0.53, 1.24, 1.42)],
        ], closed=True, cap_ends=True, mat_idx=I_PAINT)
        # Keep small triangular rear-quarter glass window inset
        ak.bmesh_loft(bm, [
            [(sx * 0.66, 0.87, 0.89), (sx * 0.67, 1.48, 0.89)],
            [(sx * 0.59, 0.87, 1.38), (sx * 0.59, 1.21, 1.38)],
        ], closed=False, mat_idx=I_GLASS)

    # Rear Lower Tailgate (waist y=1.72, z=0.89 down to bumper y=1.78, z=0.34)
    ak.bmesh_loft(bm, [
        [(-0.71, 1.77, 0.34), (-0.71, 1.72, 0.89), (0.71, 1.72, 0.89), (0.71, 1.77, 0.34)],
        [(-0.66, 1.67, 0.34), (-0.66, 1.63, 0.89), (0.66, 1.63, 0.89), (0.66, 1.67, 0.34)],
    ], closed=True, cap_ends=True, mat_idx=I_PAINT)

    # Rear Hatch Glass (fitted inside C-pillars from roof rear to hatch waist!)
    rg_p0 = [(-0.53, 1.25, 1.41), (0.0, 1.24, 1.43), (0.53, 1.25, 1.41)]
    rg_p1 = [(-0.64, 1.70, 0.90), (0.0, 1.72, 0.90), (0.64, 1.70, 0.90)]
    ak.bmesh_loft(bm, [rg_p0, rg_p1], closed=False, mat_idx=I_GLASS)

    # Front Cracked Windscreen (fitted exactly between A-pillars, cowl to roof front!)
    ws_bot = [(-0.68, -0.66, 0.87), (0.0, -0.69, 0.88), (0.68, -0.66, 0.87)]
    ws_top = [(-0.56, -0.19, 1.42), (0.0, -0.20, 1.44), (0.56, -0.19, 1.42)]
    _, ws_faces = ak.bmesh_loft(bm, [ws_bot, ws_top], closed=False, mat_idx=I_CRACK)
    ak.bmesh_set_uv_planar(bm, ws_faces, u_axis='X', v_axis='Z', uv_name="UV_Crack")

    # Closed Side Doors: Front-Left (-X), Rear-Left (-X), Rear-Right (+X)
    # (Notice: Front-Right +X is left OPEN for `door_driver`!)
    door_specs = [
        # (sx, y_front, y_rear, has_slope_front)
        (-1.0, -0.66, 0.13, True),
        (-1.0, 0.17, 0.84, False),
        (1.0, 0.17, 0.84, False),
    ]
    for sx, yf, yr, slope_f in door_specs:
        # Door lower sheet metal panel (z = 0.34 .. 0.87) - two 5-pt cross-sections at yf and yr
        prof_f = [
            (sx * 0.74, yf, 0.34), (sx * 0.77, yf, 0.60), (sx * 0.74, yf, 0.87),
            (sx * 0.67, yf, 0.87), (sx * 0.67, yf, 0.34),
        ]
        prof_r = [
            (sx * 0.74, yr, 0.34), (sx * 0.77, yr, 0.60), (sx * 0.74, yr, 0.87),
            (sx * 0.67, yr, 0.87), (sx * 0.67, yr, 0.34),
        ]
        ak.bmesh_loft(bm, [prof_f, prof_r], closed=True, cap_ends=True, mat_idx=I_PAINT)
        # Door handle
        ak.bmesh_box(bm, 0.04, 0.12, 0.035, center=(sx * 0.78, yr - 0.11, 0.77), mat_idx=I_TRIM)
        # Door window glass pane (recessed slightly inside frame)
        y_top_f = -0.18 if slope_f else yf + 0.03
        y_top_r = yr - 0.03
        g_bot = [(sx * 0.69, yf + 0.03, 0.87), (sx * 0.69, yr - 0.03, 0.87)]
        g_top = [(sx * 0.59, y_top_f, 1.40), (sx * 0.59, y_top_r, 1.40)]
        ak.bmesh_loft(bm, [g_bot, g_top], closed=False, mat_idx=I_GLASS)

    # Left wing mirror
    ak.bmesh_box(bm, 0.12, 0.08, 0.07, center=(-0.81, -0.58, 0.90), mat_idx=I_TRIM, bevel=0.015)

    # 5. Bumpers, Grille, Headlights, Taillights
    ak.bmesh_box(bm, 1.48, 0.14, 0.18, center=(0, -1.80, 0.34), mat_idx=I_TRIM, bevel=0.03)
    ak.bmesh_box(bm, 1.48, 0.14, 0.18, center=(0, 1.79, 0.34), mat_idx=I_TRIM, bevel=0.03)
    ak.bmesh_box(bm, 0.78, 0.05, 0.14, center=(0, -1.79, 0.51), mat_idx=I_TRIM, bevel=0.01)
    for gz in (0.47, 0.51, 0.55):
        ak.bmesh_box(bm, 0.72, 0.06, 0.015, center=(0, -1.80, gz), mat_idx=I_TRIM)
    for sx in (-1.0, 1.0):
        ak.bmesh_box(bm, 0.24, 0.07, 0.13, center=(sx * 0.52, -1.78, 0.52), mat_idx=I_HEAD, bevel=0.015)
        ak.bmesh_box(bm, 0.12, 0.07, 0.22, center=(sx * 0.62, 1.77, 0.62), mat_idx=I_TRIM, bevel=0.01)

    # 6. Dried Leaves at Windscreen Base & Wipers
    rng = random.Random(101)
    for _ in range(16):
        lx = rng.uniform(-0.52, 0.52)
        ly = rng.uniform(-0.74, -0.62)
        lz = 0.895 + rng.uniform(0.0, 0.018)
        ak.bmesh_box(bm, rng.uniform(0.04, 0.07), rng.uniform(0.02, 0.035), 0.004,
                     center=(lx, ly, lz),
                     rot=(rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25), rng.uniform(0, 6.28)),
                     mat_idx=I_LEAF)
    for wx in (-0.25, 0.25):
        ak.bmesh_box(bm, 0.36, 0.015, 0.015, center=(wx, -0.64, 0.90),
                     rot=(0, math.radians(-10), math.radians(12)), mat_idx=I_TRIM)

    # 7. Interior (Dashboard, Steering Wheel at +X, Front Bucket Seats, Rear Bench)
    ak.bmesh_box(bm, 1.24, 0.38, 0.34, center=(0, -0.52, 0.72), mat_idx=I_TRIM, bevel=0.02)
    ak.bmesh_cyl(bm, 0.028, 0.028, 0.26, segs=8, center=(0.33, -0.32, 0.80),
                 axis='Y', rot=(math.radians(-24), 0, 0), mat_idx=I_TRIM)
    ak.bmesh_tube(bm, [
        (0.33 + 0.15 * math.cos(a), -0.20 - 0.05 * math.sin(a), 0.85 + 0.15 * math.sin(a))
        for a in [2 * math.pi * i / 14 for i in range(14)]
    ], radius=0.015, segs=6, closed=True, mat_idx=I_TRIM)
    for sx in (-0.32, 0.32):
        ak.bmesh_box(bm, 0.44, 0.44, 0.13, center=(sx, 0.02, 0.44), mat_idx=I_TRIM, bevel=0.02)
        ak.bmesh_box(bm, 0.42, 0.13, 0.54, center=(sx, 0.22, 0.72),
                     rot=(math.radians(-12), 0, 0), mat_idx=I_TRIM, bevel=0.02)
        ak.bmesh_box(bm, 0.20, 0.09, 0.15, center=(sx, 0.26, 1.04), mat_idx=I_TRIM, bevel=0.02)
    ak.bmesh_box(bm, 1.18, 0.46, 0.15, center=(0, 0.88, 0.45), mat_idx=I_TRIM, bevel=0.02)
    ak.bmesh_box(bm, 1.16, 0.15, 0.48, center=(0, 1.10, 0.73),
                 rot=(math.radians(-14), 0, 0), mat_idx=I_TRIM, bevel=0.02)

    # 8. Wheels (Front-Right +X is FLAT!)
    for wx, wy, is_flat in [(-tx, fy, False), (tx, fy, True), (-tx, ry, False), (tx, ry, False)]:
        wz = wr - (0.045 if is_flat else 0.0)
        ak.bmesh_wheel(bm, radius=wr, width=0.17, tire_thick=0.085, rim_radius=0.175,
                       segs=18, center=(wx, wy, wz), axis='X',
                       mat_tire=I_TIRE, mat_rim=I_RIM, flat=is_flat)

    car_obj = ak.create_obj("car_hatchback_rusted", bm, mats=mats, sharp_deg=40.0)

    # 9. Separate Driver Door (`door_driver` on +X front right, hinged at A-pillar y=-0.66, x=+0.74)
    hinge_x, hinge_y = 0.74, -0.66
    bm_d = bmesh.new()
    # Door length along +Y from hinge = 0.79m (local y = 0..0.79)
    dp_f = [(0.0, 0.0, 0.34), (0.03, 0.0, 0.60), (0.0, 0.0, 0.87), (-0.07, 0.0, 0.87), (-0.07, 0.0, 0.34)]
    dp_r = [(0.0, 0.79, 0.34), (0.03, 0.79, 0.60), (0.0, 0.79, 0.87), (-0.07, 0.79, 0.87), (-0.07, 0.79, 0.34)]
    ak.bmesh_loft(bm_d, [dp_f, dp_r], closed=True, cap_ends=True, mat_idx=I_PAINT)

    # Window frame matching car's sloped A-pillar & B-pillar!
    _beam_between(bm_d, (-0.02, 0.04, 0.87), (-0.13, 0.48, 1.40), 0.04, 0.05, mat_idx=I_PAINT)
    _beam_between(bm_d, (-0.13, 0.48, 1.40), (-0.13, 0.77, 1.40), 0.04, 0.05, mat_idx=I_PAINT)
    _beam_between(bm_d, (-0.13, 0.77, 1.40), (-0.02, 0.77, 0.87), 0.04, 0.05, mat_idx=I_PAINT)
    # Door glass pane (alpha 0.6)
    ak.bmesh_loft(bm_d, [
        [(-0.03, 0.05, 0.87), (-0.03, 0.76, 0.87)],
        [(-0.13, 0.48, 1.38), (-0.13, 0.76, 1.38)],
    ], closed=False, mat_idx=I_GLASS)
    # Handle + Wing mirror
    ak.bmesh_box(bm_d, 0.04, 0.12, 0.035, center=(0.04, 0.66, 0.77), mat_idx=I_TRIM)
    ak.bmesh_box(bm_d, 0.12, 0.08, 0.07, center=(0.08, 0.09, 0.90), mat_idx=I_TRIM, bevel=0.015)

    # Rotate door slightly open (-24 deg around hinge Z) in its mesh so hinge pivot is at (0,0)
    bmesh.ops.transform(bm_d, matrix=Matrix.Rotation(math.radians(-24.0), 4, 'Z'),
                        verts=list(bm_d.verts))

    door_obj = ak.create_obj("door_driver", bm_d, mats=mats, parent=car_obj,
                             location=(hinge_x, hinge_y, 0.0), sharp_deg=40.0)

    # Subtle body sag toward flat front-right tyre
    car_obj.rotation_euler = Euler((math.radians(-0.7), math.radians(1.5), 0.0), 'XYZ')
    ak.finalize_and_place(car_obj, children=[door_obj])

    objs = [car_obj, door_obj]
    ak.unwrap_and_bake(objs, "car_hatchback_rusted", tex_size=1024)
    ak.export_and_qa(objs, "car_hatchback_rusted.glb", budget_tris=9000, qa_views=True)


if __name__ == "__main__":
    build()
