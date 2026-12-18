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


# ==============================================================================
# Mixamo-Compatible Humanoid Armature & Smooth Joint-Blended Skinning
# ==============================================================================

def create_mixamo_armature(scale=1.0):
    """Create a 22-bone Mixamo-compatible humanoid rig in T-pose facing -Y.
    Note: Facing -Y means character LEFT is +X and character RIGHT is -X!
    """
    arm_data = bpy.data.armatures.new("Armature")
    arm_obj = bpy.data.objects.new("Armature", arm_data)
    bpy.context.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='EDIT')

    eb = arm_data.edit_bones
    S = scale

    def add_b(name, head, tail, parent=None, connect=False, roll=0.0):
        b = eb.new(name)
        b.head = Vector(head) * S
        b.tail = Vector(tail) * S
        if parent is not None:
            b.parent = parent
            b.use_connect = connect
        b.roll = roll
        return b

    # Spine chain
    hips = add_b("mixamorig:Hips", (0, 0, 0.90), (0, 0, 1.01), roll=0.0)
    spine = add_b("mixamorig:Spine", (0, 0, 1.01), (0, 0, 1.14), hips, True, 0.0)
    spine1 = add_b("mixamorig:Spine1", (0, 0, 1.14), (0, 0, 1.28), spine, True, 0.0)
    spine2 = add_b("mixamorig:Spine2", (0, 0, 1.28), (0, 0, 1.44), spine1, True, 0.0)
    neck = add_b("mixamorig:Neck", (0, 0, 1.44), (0, 0, 1.51), spine2, True, 0.0)
    head = add_b("mixamorig:Head", (0, 0, 1.51), (0, 0, 1.72), neck, True, 0.0)

    # Left Arm (+X side!)
    l_sh = add_b("mixamorig:LeftShoulder", (0.04, 0, 1.38), (0.17, 0, 1.41), spine2, False, math.radians(90))
    l_arm = add_b("mixamorig:LeftArm", (0.17, 0, 1.41), (0.44, 0, 1.41), l_sh, True, math.radians(90))
    l_fore = add_b("mixamorig:LeftForeArm", (0.44, 0, 1.41), (0.70, 0, 1.41), l_arm, True, math.radians(90))
    l_hand = add_b("mixamorig:LeftHand", (0.70, 0, 1.41), (0.84, 0, 1.41), l_fore, True, math.radians(90))

    # Right Arm (-X side!)
    r_sh = add_b("mixamorig:RightShoulder", (-0.04, 0, 1.38), (-0.17, 0, 1.41), spine2, False, math.radians(-90))
    r_arm = add_b("mixamorig:RightArm", (-0.17, 0, 1.41), (-0.44, 0, 1.41), r_sh, True, math.radians(-90))
    r_fore = add_b("mixamorig:RightForeArm", (-0.44, 0, 1.41), (-0.70, 0, 1.41), r_arm, True, math.radians(-90))
    r_hand = add_b("mixamorig:RightHand", (-0.70, 0, 1.41), (-0.84, 0, 1.41), r_fore, True, math.radians(-90))

    # Left Leg (+X side!)
    l_up = add_b("mixamorig:LeftUpLeg", (0.095, 0, 0.89), (0.095, 0, 0.48), hips, False, math.radians(180))
    l_leg = add_b("mixamorig:LeftLeg", (0.095, 0, 0.48), (0.095, 0, 0.08), l_up, True, math.radians(180))
    l_foot = add_b("mixamorig:LeftFoot", (0.095, 0, 0.08), (0.095, -0.12, 0.02), l_leg, True, 0.0)
    l_toe = add_b("mixamorig:LeftToeBase", (0.095, -0.12, 0.02), (0.095, -0.22, 0.02), l_foot, True, 0.0)

    # Right Leg (-X side!)
    r_up = add_b("mixamorig:RightUpLeg", (-0.095, 0, 0.89), (-0.095, 0, 0.48), hips, False, math.radians(180))
    r_leg = add_b("mixamorig:RightLeg", (-0.095, 0, 0.48), (-0.095, 0, 0.08), r_up, True, math.radians(180))
    r_foot = add_b("mixamorig:RightFoot", (-0.095, 0, 0.08), (-0.095, -0.12, 0.02), r_leg, True, 0.0)
    r_toe = add_b("mixamorig:RightToeBase", (-0.095, -0.12, 0.02), (-0.095, -0.22, 0.02), r_foot, True, 0.0)

    bpy.ops.object.mode_set(mode='OBJECT')
    return arm_obj


def assign_humanoid_weights(mesh_obj, arm_obj, scale=1.0, has_backpack=False):
    """Assign smooth, clean joint-blended Mixamo vertex weights (max 4 per vert, normalized)."""
    mesh_obj.parent = arm_obj
    mod = mesh_obj.modifiers.new("Armature", 'ARMATURE')
    mod.object = arm_obj

    vgroups = {}
    for b in arm_obj.data.bones:
        vgroups[b.name] = mesh_obj.vertex_groups.new(name=b.name)

    S = scale

    def blend(val, edge, width):
        t = max(0.0, min(1.0, (val - (edge - width)) / (2.0 * width)))
        return 0.5 - 0.5 * math.cos(math.pi * t)

    for v in mesh_obj.data.vertices:
        x, y, z = v.co.x / S, v.co.y / S, v.co.z / S
        w = {}

        # Backpack (on back y > 0.14, z in 0.90..1.45) sticks firmly to Spine1/Spine2
        if has_backpack and y > 0.135 and 0.88 < z < 1.48 and abs(x) < 0.22:
            t_up = max(0.0, min(1.0, (z - 1.00) / 0.35))
            w["mixamorig:Spine1"] = 1.0 - t_up
            w["mixamorig:Spine2"] = t_up
        # Arms (|x| > 0.165 and z > 1.24)
        elif abs(x) > 0.165 and z > 1.22:
            side = "Left" if x > 0 else "Right"
            ax = abs(x)
            # Blend smoothly at shoulder (0.17), elbow (0.44), wrist (0.70)
            if ax < 0.23:
                t = blend(ax, 0.18, 0.05)
                w["mixamorig:Spine2"] = (1.0 - t) * 0.45
                w[f"mixamorig:{side}Shoulder"] = (1.0 - t) * 0.55 + t * 0.35
                w[f"mixamorig:{side}Arm"] = t * 0.65
            elif ax < 0.40:
                w[f"mixamorig:{side}Arm"] = 1.0
            elif ax < 0.48:
                t = blend(ax, 0.44, 0.04)
                w[f"mixamorig:{side}Arm"] = 1.0 - t
                w[f"mixamorig:{side}ForeArm"] = t
            elif ax < 0.67:
                w[f"mixamorig:{side}ForeArm"] = 1.0
            elif ax < 0.73:
                t = blend(ax, 0.70, 0.03)
                w[f"mixamorig:{side}ForeArm"] = 1.0 - t
                w[f"mixamorig:{side}Hand"] = t
            else:
                w[f"mixamorig:{side}Hand"] = 1.0
        # Legs (z < 0.90) — EXCEPT kurta/kameez hem skirt if wide/central!
        elif z < 0.90:
            side = "Left" if x >= 0 else "Right"
            # Blend hip/thigh at crotch/pelvis (z ~ 0.85), knee (z ~ 0.48), ankle (z ~ 0.08), toe (y < -0.10)
            if z > 0.78:
                t = blend(z, 0.84, 0.06)
                # Center skirt/crotch blends gently with Hips
                leg_bias = min(1.0, abs(x) / 0.06)
                w["mixamorig:Hips"] = t * 0.85 + (1.0 - leg_bias) * 0.25
                w[f"mixamorig:{side}UpLeg"] = (1.0 - t) * 0.85 * leg_bias + 0.05
                if abs(x) < 0.035:
                    other = "Right" if side == "Left" else "Left"
                    w[f"mixamorig:{other}UpLeg"] = 0.15
            elif z > 0.52:
                w[f"mixamorig:{side}UpLeg"] = 1.0
            elif z > 0.44:
                t = blend(z, 0.48, 0.04)
                w[f"mixamorig:{side}Leg"] = 1.0 - t
                w[f"mixamorig:{side}UpLeg"] = t
            elif z > 0.11:
                w[f"mixamorig:{side}Leg"] = 1.0
            elif z > 0.06:
                t = blend(z, 0.085, 0.025)
                w[f"mixamorig:{side}Foot"] = 1.0 - t
                w[f"mixamorig:{side}Leg"] = t
            else:
                if y < -0.10:
                    t = blend(-y, 0.12, 0.025)
                    w[f"mixamorig:{side}Foot"] = 1.0 - t
                    w[f"mixamorig:{side}ToeBase"] = t
                else:
                    w[f"mixamorig:{side}Foot"] = 1.0
        # Torso, Neck & Head (z >= 0.90, |x| <= 0.165)
        else:
            if z < 1.00:
                t = blend(z, 0.96, 0.04)
                w["mixamorig:Hips"] = 1.0 - t
                w["mixamorig:Spine"] = t
            elif z < 1.13:
                t = blend(z, 1.08, 0.05)
                w["mixamorig:Spine"] = 1.0 - t
                w["mixamorig:Spine1"] = t
            elif z < 1.28:
                t = blend(z, 1.21, 0.06)
                w["mixamorig:Spine1"] = 1.0 - t
                w["mixamorig:Spine2"] = t
            elif z < 1.43:
                t = blend(z, 1.38, 0.05)
                if abs(x) > 0.11:
                    side = "Left" if x > 0 else "Right"
                    sh_t = blend(abs(x), 0.135, 0.025)
                    w["mixamorig:Spine2"] = 1.0 - sh_t * 0.5
                    w[f"mixamorig:{side}Shoulder"] = sh_t * 0.5
                else:
                    w["mixamorig:Spine2"] = 1.0 - t * 0.45
                    w["mixamorig:Neck"] = t * 0.45
            elif z < 1.52:
                t = blend(z, 1.48, 0.04)
                w["mixamorig:Neck"] = 1.0 - t
                w["mixamorig:Head"] = t
            else:
                w["mixamorig:Head"] = 1.0

        # Keep top 4 weights & normalize to 1.0
        items = sorted(w.items(), key=lambda kv: kv[1], reverse=True)[:4]
        tot = sum(val for _, val in items)
        if tot <= 1e-6:
            vgroups["mixamorig:Hips"].add([v.index], 1.0, 'REPLACE')
        else:
            for bname, val in items:
                if val > 1e-4:
                    vgroups[bname].add([v.index], val / tot, 'REPLACE')


# ==============================================================================
# Sculpted Anatomical Humanoid Mesh Builder
# ==============================================================================

def _add_anatomical_head(bm, center_z=1.50, mat_skin=0, mat_eye=1, mat_hair=2,
                         gaunt=False, female=False, messy_hair=True):
    """Build contoured anatomical head with eye sockets, nose, jaw, ears, hair."""
    # Loft 10 vertical stations from neck base to crown (16 radial segments)
    n_seg = 16
    w_scale = 0.90 if female else 1.0
    gaunt_f = 0.85 if gaunt else 1.0

    # (z_off, rx, ry_front, ry_back, y_shift)
    stations = [
        (-0.02, 0.056 * w_scale, 0.054, 0.056, 0.004),   # neck base
        (0.02,  0.054 * w_scale, 0.054, 0.056, 0.002),   # mid neck
        (0.05,  0.064 * w_scale, 0.072, 0.064, -0.010),  # jaw / chin bottom
        (0.085, 0.072 * w_scale * gaunt_f, 0.085, 0.076, -0.012),  # mouth / cheeks
        (0.115, 0.075 * w_scale, 0.090, 0.084, -0.010),  # nose tip / cheekbones
        (0.145, 0.076 * w_scale, 0.088, 0.090, -0.006),  # eye line / brow
        (0.175, 0.074 * w_scale, 0.084, 0.092, 0.0),     # forehead
        (0.205, 0.062 * w_scale, 0.072, 0.078, 0.004),   # upper cranium
        (0.222, 0.032 * w_scale, 0.038, 0.042, 0.005),   # crown
    ]

    rings = []
    for z_o, rx, ryf, ryb, ys in stations:
        ring = []
        for i in range(n_seg):
            a = 2 * math.pi * i / n_seg  # a=0 is +X, a=-pi/2 is -Y (FACE FRONT!)
            vx = math.cos(a) * rx
            sy = math.sin(a)
            vy = (sy * ryf if sy < 0 else sy * ryb) + ys
            # Sculpt face features on front (-Y)
            if sy < -0.5:
                # Nose ridge around z_o = 0.115, vx ~ 0
                if abs(vx) < 0.016 and 0.095 < z_o < 0.145:
                    vy -= 0.018 * (1.0 - abs(vx) / 0.018)
                # Recessed eye sockets around z_o = 0.145, |vx| ~ 0.028
                if 0.015 < abs(vx) < 0.048 and 0.130 < z_o < 0.160:
                    vy += 0.010
                # Gaunt hollow cheeks for zombies
                if gaunt and 0.022 < abs(vx) < 0.055 and 0.075 < z_o < 0.115:
                    vy += 0.007
                    vx *= 0.92
            ring.append((vx, vy, center_z + z_o))
        rings.append(ring)

    ak.bmesh_loft(bm, rings, closed=True, cap_ends=True, mat_idx=mat_skin)

    # Dark eyeballs in recessed sockets
    for sx in (-0.029, 0.029):
        ak.bmesh_sphere(bm, 0.012, 0.012, 0.012, segs=8, rings=6,
                        center=(sx, -0.078, center_z + 0.145), mat_idx=mat_eye)

    # Ears
    for sx in (-1.0, 1.0):
        ak.bmesh_sphere(bm, 0.010, 0.018, 0.024, segs=6, rings=5,
                        center=(sx * 0.076 * w_scale, 0.002, center_z + 0.130), mat_idx=mat_skin)

    # Hair mass
    hair_r = 0.080 * w_scale
    v_h = ak.bmesh_sphere(bm, hair_r, 0.092, 0.068, segs=14, rings=8,
                          center=(0, 0.012, center_z + 0.178),
                          mat_idx=mat_hair, noise_amp=(0.14 if messy_hair else 0.04), seed=55)
    for v in v_h:
        if v.co.y < -0.065 and v.co.z < center_z + 0.175:
            v.co.y = -0.065  # keep forehead/face clear
    if female:
        # Back hair bun / tangled tail
        ak.bmesh_sphere(bm, 0.052, 0.060, 0.085, segs=10, rings=6,
                        center=(0, 0.092, center_z + 0.125), mat_idx=mat_hair, noise_amp=0.18, seed=58)


def _add_arm(bm, sx, mat_skin, mat_sleeve, sleeve_end_t=0.55,
             slim=1.0, torn_sleeve=False):
    """Build articulated arm + forearm + palm/fingers along sx * +X at z=1.41."""
    # Upper arm + forearm stations from shoulder x=0.17 to wrist x=0.70
    # Stations from deep inside torso shoulder (0.12) through elbow (0.44) to wrist (0.70)
    stations = [
        (0.115, 0.068 * slim, 0.068 * slim, True),
        (0.175, 0.064 * slim, 0.064 * slim, True),
        (0.25, 0.056 * slim, 0.056 * slim, True),
        (0.35, 0.050 * slim, 0.050 * slim, True),
        (0.41, 0.044 * slim, 0.044 * slim, False),
        (0.44, 0.041 * slim, 0.041 * slim, False),  # elbow
        (0.47, 0.043 * slim, 0.043 * slim, False),
        (0.57, 0.038 * slim, 0.038 * slim, False),
        (0.68, 0.030 * slim, 0.027 * slim, False),  # wrist
        (0.70, 0.028 * slim, 0.024 * slim, False),
    ]
    n_seg = 10
    z_c = 1.41
    # Split sleeve vs bare skin cleanly
    sleeve_rings = []
    skin_rings = []
    for x_d, ry, rz, is_sl in stations:
        ring = []
        for i in range(n_seg):
            a = 2 * math.pi * i / n_seg
            jag = (0.015 * math.sin(a * 4.0) if (torn_sleeve and abs(x_d - 0.35) < 0.02) else 0.0)
            ring.append((sx * (x_d + jag), math.cos(a) * ry, z_c + math.sin(a) * rz))
        if x_d <= 0.35:
            sleeve_rings.append(ring)
        if x_d >= 0.35:
            # Slightly narrower skin inside sleeve opening
            s_ring = [(p[0], p[1] * (0.86 if x_d == 0.35 else 1.0),
                       z_c + (p[2] - z_c) * (0.86 if x_d == 0.35 else 1.0)) for p in ring]
            skin_rings.append(s_ring)

    ak.bmesh_loft(bm, sleeve_rings, closed=True, cap_ends=False, mat_idx=mat_sleeve)
    ak.bmesh_loft(bm, skin_rings, closed=True, cap_ends=True, mat_idx=mat_skin)

    # Hand (palm + thumb + fingers) extending from x=0.70 to 0.85
    hx_m = sx * 0.745
    ak.bmesh_box(bm, 0.095, 0.068, 0.026, center=(hx_m, 0.0, z_c), mat_idx=mat_skin, bevel=0.006)
    ak.bmesh_box(bm, 0.070, 0.062, 0.020, center=(sx * 0.815, 0.0, z_c), mat_idx=mat_skin, bevel=0.004)
    ak.bmesh_box(bm, 0.052, 0.022, 0.020, center=(sx * 0.75, -0.042, z_c - 0.006),
                 rot=(0, 0, sx * math.radians(-28)), mat_idx=mat_skin, bevel=0.004)


def _add_leg(bm, sx, mat_pant, mat_skin, mat_shoe, slim=1.0, torn_knee=False):
    """Build articulated leg + knee + calf + foot/shoe at x = sx*0.095."""
    cx = sx * 0.095
    n_seg = 12
    # Stations from hip (z=0.90) down to ankle (z=0.08)
    stations = [
        (0.90, 0.088 * slim, 0.092 * slim),
        (0.72, 0.082 * slim, 0.086 * slim),
        (0.52, 0.068 * slim, 0.070 * slim),
        (0.48, 0.062 * slim, 0.064 * slim),  # knee
        (0.44, 0.060 * slim, 0.062 * slim),
        (0.32, 0.062 * slim, 0.066 * slim),  # calf
        (0.16, 0.048 * slim, 0.050 * slim),
        (0.08, 0.042 * slim, 0.044 * slim),  # ankle
    ]
    if not torn_knee:
        rings = []
        for z, rx, ry in stations:
            rings.append([(cx + math.cos(2 * math.pi * i / n_seg) * rx,
                           math.sin(2 * math.pi * i / n_seg) * ry, z) for i in range(n_seg)])
        ak.bmesh_loft(bm, rings, closed=True, cap_ends=True, mat_idx=mat_pant)
    else:
        # Upper pant torn below knee (z=0.44), bare zombie calf below!
        top_rings = []
        bot_rings = []
        for z, rx, ry in stations:
            ring = [(cx + math.cos(2 * math.pi * i / n_seg) * rx,
                     math.sin(2 * math.pi * i / n_seg) * ry, z) for i in range(n_seg)]
            if z >= 0.44:
                top_rings.append(ring)
            if z <= 0.44:
                s_ring = [(cx + (p[0] - cx) * 0.85, p[1] * 0.85, p[2]) for p in ring]
                bot_rings.append(s_ring)
        ak.bmesh_loft(bm, top_rings, closed=True, cap_ends=False, mat_idx=mat_pant)
        ak.bmesh_loft(bm, bot_rings, closed=True, cap_ends=True, mat_idx=mat_skin)

    # Foot / Shoe resting flat on Z=0, toes facing -Y
    ak.bmesh_loft(bm, [
        [(cx - 0.044, 0.045, 0.0), (cx + 0.044, 0.045, 0.0), (cx + 0.042, 0.045, 0.08), (cx - 0.042, 0.045, 0.08)],
        [(cx - 0.048, -0.10, 0.0), (cx + 0.048, -0.10, 0.0), (cx + 0.044, -0.10, 0.062), (cx - 0.044, -0.10, 0.062)],
        [(cx - 0.038, -0.22, 0.0), (cx + 0.038, -0.22, 0.0), (cx + 0.034, -0.22, 0.035), (cx - 0.034, -0.22, 0.035)],
    ], closed=True, cap_ends=True, mat_idx=mat_shoe)


def mat_zombie_skin(name):
    """Necrotic grey skin with sunken dark grime, blood wounds, and dirt."""
    mat, nt, bsdf, _ = ak._new_mat(name, bare_metal=False)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n_skin = nt.nodes.new('ShaderNodeTexNoise')
    n_skin.inputs['Scale'].default_value = 7.0
    n_skin.inputs['Detail'].default_value = 6.0
    nt.links.new(tc.outputs['Object'], n_skin.inputs['Vector'])

    mix_s = nt.nodes.new('ShaderNodeMix')
    mix_s.data_type = 'RGBA'
    mix_s.inputs[6].default_value = (0.34, 0.37, 0.32, 1.0)  # necrotic pale grey-green
    mix_s.inputs[7].default_value = (0.24, 0.25, 0.22, 1.0)  # mottled dark grey
    nt.links.new(n_skin.outputs['Fac'], mix_s.inputs[0])

    # Bloodied wounds & dried crimson patches
    n_w = nt.nodes.new('ShaderNodeTexNoise')
    n_w.inputs['Scale'].default_value = 5.5
    n_w.inputs['Detail'].default_value = 8.0
    nt.links.new(tc.outputs['Object'], n_w.inputs['Vector'])

    ramp_w = nt.nodes.new('ShaderNodeValToRGB')
    ramp_w.color_ramp.elements[0].position = 0.56
    ramp_w.color_ramp.elements[0].color = (0, 0, 0, 1)
    ramp_w.color_ramp.elements[1].position = 0.68
    ramp_w.color_ramp.elements[1].color = (1, 1, 1, 1)
    nt.links.new(n_w.outputs['Fac'], ramp_w.inputs['Fac'])

    mix_blood = nt.nodes.new('ShaderNodeMix')
    mix_blood.data_type = 'RGBA'
    mix_blood.inputs[7].default_value = (0.18, 0.018, 0.015, 1.0)
    nt.links.new(ramp_w.outputs['Color'], mix_blood.inputs[0])
    nt.links.new(mix_s.outputs[2], mix_blood.inputs[6])

    vr = nt.nodes.new('ShaderNodeValue')
    vr.outputs[0].default_value = 0.62
    col_out, r_out = ak._add_dirt_and_dust(
        nt, mix_blood.outputs[2], vr.outputs[0],
        dust_amt=0.22, ao_dirt=0.48, mud_amt=0.42, mud_z=0.35
    )
    nt.links.new(col_out, bsdf.inputs['Base Color'])
    nt.links.new(r_out, bsdf.inputs['Roughness'])

    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.32
    bump.inputs['Distance'].default_value = 0.008
    nt.links.new(n_w.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def mat_cloth_bloodstained(name, cloth_rgb, blood_amt=0.35, weave=60.0):
    """Torn cloth with dirt, grime, and dried blood patches."""
    mat, nt, bsdf, _ = ak._new_mat(name, bare_metal=False)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n_c = nt.nodes.new('ShaderNodeTexNoise')
    n_c.inputs['Scale'].default_value = 4.5
    n_c.inputs['Detail'].default_value = 6.0
    nt.links.new(tc.outputs['Object'], n_c.inputs['Vector'])

    mix_c = nt.nodes.new('ShaderNodeMix')
    mix_c.data_type = 'RGBA'
    mix_c.inputs[6].default_value = (*cloth_rgb, 1.0)
    mix_c.inputs[7].default_value = (cloth_rgb[0] * 0.65, cloth_rgb[1] * 0.60, cloth_rgb[2] * 0.55, 1.0)
    nt.links.new(n_c.outputs['Fac'], mix_c.inputs[0])

    n_b = nt.nodes.new('ShaderNodeTexNoise')
    n_b.inputs['Scale'].default_value = 3.8
    n_b.inputs['Detail'].default_value = 8.0
    nt.links.new(tc.outputs['Object'], n_b.inputs['Vector'])

    ramp_b = nt.nodes.new('ShaderNodeValToRGB')
    t0 = max(0.35, 0.72 - blood_amt * 0.35)
    ramp_b.color_ramp.elements[0].position = t0
    ramp_b.color_ramp.elements[0].color = (0, 0, 0, 1)
    ramp_b.color_ramp.elements[1].position = min(0.95, t0 + 0.14)
    ramp_b.color_ramp.elements[1].color = (1, 1, 1, 1)
    nt.links.new(n_b.outputs['Fac'], ramp_b.inputs['Fac'])

    mix_blood = nt.nodes.new('ShaderNodeMix')
    mix_blood.data_type = 'RGBA'
    mix_blood.inputs[7].default_value = (0.16, 0.018, 0.014, 1.0)
    nt.links.new(ramp_b.outputs['Color'], mix_blood.inputs[0])
    nt.links.new(mix_c.outputs[2], mix_blood.inputs[6])

    vr = nt.nodes.new('ShaderNodeValue')
    vr.outputs[0].default_value = 0.90
    col_out, r_out = ak._add_dirt_and_dust(
        nt, mix_blood.outputs[2], vr.outputs[0],
        dust_amt=0.25, ao_dirt=0.45, mud_amt=0.45, mud_z=0.35
    )
    nt.links.new(col_out, bsdf.inputs['Base Color'])
    nt.links.new(r_out, bsdf.inputs['Roughness'])

    w = nt.nodes.new('ShaderNodeTexWave')
    w.inputs['Scale'].default_value = weave
    nt.links.new(tc.outputs['Object'], w.inputs['Vector'])
    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.35
    bump.inputs['Distance'].default_value = 0.006
    nt.links.new(w.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def mat_healthy_skin(name):
    mat, nt, bsdf, _ = ak._new_mat(name, bare_metal=False)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n = nt.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = 9.0
    nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    mix.inputs[6].default_value = (0.44, 0.27, 0.17, 1.0)
    mix.inputs[7].default_value = (0.37, 0.22, 0.14, 1.0)
    nt.links.new(n.outputs['Fac'], mix.inputs[0])
    vr = nt.nodes.new('ShaderNodeValue')
    vr.outputs[0].default_value = 0.56
    col_out, r_out = ak._add_dirt_and_dust(nt, mix.outputs[2], vr.outputs[0], dust_amt=0.12, ao_dirt=0.25)
    nt.links.new(col_out, bsdf.inputs['Base Color'])
    nt.links.new(r_out, bsdf.inputs['Roughness'])
    return mat


# ==============================================================================
# Build 1: zombie_villager_male.glb (1.72 m, torn kurta-pyjama)
# ==============================================================================
def _align_char_z0(char_obj):
    """Apply transforms and shift Z so feet rest cleanly at Z=0 while keeping spine at (0,0)."""
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='DESELECT')
    char_obj.select_set(True)
    bpy.context.view_layer.objects.active = char_obj
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    min_z = min(v.co.z for v in char_obj.data.vertices)
    if abs(min_z) > 1e-6:
        for v in char_obj.data.vertices:
            v.co.z -= min_z
        char_obj.data.update()


def build_zombie_villager_male():
    ak.reset_scene()
    mat_skin = mat_zombie_skin("MAT_ZMale_Skin")
    mat_eye = ak.mat_plastic("MAT_ZMale_Eye", (0.04, 0.03, 0.03), dirt_amt=0.1, roughness=0.25)
    mat_hair = ak.mat_fabric("MAT_ZMale_Hair", (0.06, 0.055, 0.05), dirt_amt=0.4, weave_scale=85.0, roughness=0.92)
    mat_kurta = mat_cloth_bloodstained("MAT_ZMale_Kurta", (0.58, 0.54, 0.44), blood_amt=0.45)
    mat_pyj = mat_cloth_bloodstained("MAT_ZMale_Pyjama", (0.44, 0.41, 0.34), blood_amt=0.35)
    mat_shoe = ak.mat_rubber("MAT_ZMale_Sandal", (0.14, 0.10, 0.07), mud_amt=0.65, z_mud=0.05)
    mats = [mat_skin, mat_eye, mat_hair, mat_kurta, mat_pyj, mat_shoe]

    bm = bmesh.new()
    # Contoured Torso + Knee-length Torn Kurta Skirt (z = 0.64 .. 1.44)
    n_seg = 16
    torso_stations = [
        (0.64, 0.21, 0.14, True),   # jagged kurta hem
        (0.76, 0.19, 0.13, False),
        (0.90, 0.175, 0.12, False), # hips
        (1.04, 0.155, 0.105, False),# waist
        (1.18, 0.170, 0.115, False),
        (1.32, 0.185, 0.125, False),# chest
        (1.42, 0.170, 0.105, False),# shoulders
        (1.46, 0.075, 0.070, False),# collar opening
    ]
    rings = []
    for z, rx, ry, torn in torso_stations:
        ring = []
        for i in range(n_seg):
            a = 2 * math.pi * i / n_seg
            jz = (0.045 * math.sin(a * 5.0) if torn else 0.0)
            ring.append((math.cos(a) * rx, math.sin(a) * ry, z + jz))
        rings.append(ring)
    ak.bmesh_loft(bm, rings, closed=True, cap_ends=True, mat_idx=3)

    _add_anatomical_head(bm, center_z=1.50, mat_skin=0, mat_eye=1, mat_hair=2, gaunt=True, female=False)
    for sx in (-1.0, 1.0):
        _add_arm(bm, sx, mat_skin=0, mat_sleeve=3, torn_sleeve=True)
    _add_leg(bm, 1.0, mat_pant=4, mat_skin=0, mat_shoe=5, torn_knee=False)
    _add_leg(bm, -1.0, mat_pant=4, mat_skin=0, mat_shoe=5, torn_knee=True)

    char_obj = ak.create_obj("zombie_villager_male", bm, mats=mats, sharp_deg=60.0)
    _align_char_z0(char_obj)
    arm_obj = create_mixamo_armature(scale=1.0)
    assign_humanoid_weights(char_obj, arm_obj, scale=1.0)

    objs = [char_obj, arm_obj]
    ak.unwrap_and_bake(objs, "zombie_villager_male", tex_size=1024)
    ak.export_and_qa(objs, "zombie_villager_male.glb", budget_tris=15000, qa_views=True)


# ==============================================================================
# Build 2: zombie_villager_female.glb (1.64 m, torn salwar suit + dupatta)
# ==============================================================================
def build_zombie_villager_female():
    ak.reset_scene()
    S = 1.64 / 1.72  # 1.64m height
    mat_skin = mat_zombie_skin("MAT_ZFemale_Skin")
    mat_eye = ak.mat_plastic("MAT_ZFemale_Eye", (0.04, 0.03, 0.03), dirt_amt=0.1, roughness=0.25)
    mat_hair = ak.mat_fabric("MAT_ZFemale_Hair", (0.05, 0.045, 0.04), dirt_amt=0.4, weave_scale=85.0, roughness=0.92)
    mat_kam = mat_cloth_bloodstained("MAT_ZFemale_Kameez", (0.44, 0.14, 0.14), blood_amt=0.45)
    mat_sal = mat_cloth_bloodstained("MAT_ZFemale_Salwar", (0.58, 0.45, 0.24), blood_amt=0.35)
    mat_dup = mat_cloth_bloodstained("MAT_ZFemale_Dupatta", (0.55, 0.32, 0.16), blood_amt=0.38)
    mat_shoe = ak.mat_rubber("MAT_ZFemale_Sandal", (0.14, 0.10, 0.07), mud_amt=0.60, z_mud=0.05)
    mats = [mat_skin, mat_eye, mat_hair, mat_kam, mat_sal, mat_dup, mat_shoe]

    bm = bmesh.new()
    n_seg = 16
    torso_stations = [
        (0.60, 0.21, 0.14, True),
        (0.74, 0.18, 0.125, False),
        (0.90, 0.175, 0.12, False),
        (1.06, 0.135, 0.095, False),
        (1.22, 0.155, 0.110, False),
        (1.33, 0.162, 0.112, False),
        (1.42, 0.150, 0.095, False),
        (1.46, 0.068, 0.064, False),
    ]
    rings = []
    for z, rx, ry, torn in torso_stations:
        ring = []
        for i in range(n_seg):
            a = 2 * math.pi * i / n_seg
            jz = (0.045 * math.sin(a * 6.0) if torn else 0.0)
            ring.append((math.cos(a) * rx, math.sin(a) * ry, z + jz))
        rings.append(ring)
    ak.bmesh_loft(bm, rings, closed=True, cap_ends=True, mat_idx=3)

    # Flat draped Dupatta cloth ribbon hugging torso across chest & over left (+X) shoulder
    dup_path = [
        (-0.15, -0.118, 0.84, 0.055),
        (-0.07, -0.128, 1.06, 0.065),
        (0.02, -0.132, 1.24, 0.060),
        (0.09, -0.112, 1.39, 0.048),
        (0.105, 0.00, 1.445, 0.045),
        (0.095, 0.110, 1.34, 0.052),
        (0.07, 0.132, 1.08, 0.062),
        (0.04, 0.138, 0.78, 0.068),
    ]
    dup_profs = []
    for px, py, pz, hw in dup_path:
        t_n = 0.014
        dup_profs.append([
            (px - hw, py - t_n * 0.5, pz),
            (px + hw, py - t_n * 0.5, pz),
            (px + hw, py + t_n * 0.5, pz + t_n),
            (px - hw, py + t_n * 0.5, pz + t_n),
        ])
    ak.bmesh_loft(bm, dup_profs, closed=True, cap_ends=True, mat_idx=5)

    _add_anatomical_head(bm, center_z=1.50, mat_skin=0, mat_eye=1, mat_hair=2, gaunt=True, female=True)
    for sx in (-1.0, 1.0):
        _add_arm(bm, sx, mat_skin=0, mat_sleeve=3, slim=0.86, torn_sleeve=True)
    _add_leg(bm, 1.0, mat_pant=4, mat_skin=0, mat_shoe=6, slim=0.95, torn_knee=False)
    _add_leg(bm, -1.0, mat_pant=4, mat_skin=0, mat_shoe=6, slim=0.95, torn_knee=False)

    bmesh.ops.transform(bm, matrix=Matrix.Scale(S, 4), verts=list(bm.verts))

    char_obj = ak.create_obj("zombie_villager_female", bm, mats=mats, sharp_deg=60.0)
    _align_char_z0(char_obj)
    arm_obj = create_mixamo_armature(scale=S)
    assign_humanoid_weights(char_obj, arm_obj, scale=S)

    objs = [char_obj, arm_obj]
    ak.unwrap_and_bake(objs, "zombie_villager_female", tex_size=1024)
    ak.export_and_qa(objs, "zombie_villager_female.glb", budget_tris=15000, qa_views=True)


# ==============================================================================
# Build 3: survivor_rohan.glb (1.74 m, jacket, jeans, backpack, alive)
# ==============================================================================
def build_survivor_rohan():
    ak.reset_scene()
    S = 1.74 / 1.72
    mat_skin = mat_healthy_skin("MAT_Rohan_Skin")
    mat_eye = ak.mat_plastic("MAT_Rohan_Eye", (0.04, 0.03, 0.025), dirt_amt=0.05, roughness=0.20)
    mat_hair = ak.mat_fabric("MAT_Rohan_Hair", (0.05, 0.045, 0.04), dirt_amt=0.15, weave_scale=85.0, roughness=0.88)
    mat_jacket = ak.mat_fabric("MAT_Rohan_Jacket", (0.24, 0.27, 0.17), dirt_amt=0.35, weave_scale=52.0, roughness=0.88)
    mat_jeans = ak.mat_fabric("MAT_Rohan_Jeans", (0.14, 0.21, 0.34), dirt_amt=0.38, weave_scale=62.0, roughness=0.90)
    mat_pack = ak.mat_fabric("MAT_Rohan_Backpack", (0.30, 0.22, 0.14), dirt_amt=0.40, weave_scale=48.0, roughness=0.88)
    mat_boot = ak.mat_rubber("MAT_Rohan_Boots", (0.12, 0.08, 0.05), mud_amt=0.45, z_mud=0.08)
    mats = [mat_skin, mat_eye, mat_hair, mat_jacket, mat_jeans, mat_pack, mat_boot]

    bm = bmesh.new()
    n_seg = 16
    torso_stations = [
        (0.86, 0.175, 0.125),  # jacket waist hem
        (0.95, 0.175, 0.125),
        (1.06, 0.165, 0.115),
        (1.20, 0.185, 0.130),
        (1.34, 0.195, 0.135),
        (1.43, 0.175, 0.110),
        (1.47, 0.080, 0.075),
    ]
    rings = []
    for z, rx, ry in torso_stations:
        rings.append([(math.cos(2 * math.pi * i / n_seg) * rx,
                       math.sin(2 * math.pi * i / n_seg) * ry, z) for i in range(n_seg)])
    ak.bmesh_loft(bm, rings, closed=True, cap_ends=True, mat_idx=3)
    # Jacket collar & chest pockets
    for sx in (-0.08, 0.08):
        ak.bmesh_box(bm, 0.075, 0.02, 0.08, center=(sx, -0.13, 1.24), mat_idx=3)

    _add_anatomical_head(bm, center_z=1.50, mat_skin=0, mat_eye=1, mat_hair=2, gaunt=False, female=False, messy_hair=False)
    for sx in (-1.0, 1.0):
        _add_arm(bm, sx, mat_skin=0, mat_sleeve=3, slim=1.02, torn_sleeve=False)
    for sx in (-1.0, 1.0):
        _add_leg(bm, sx, mat_pant=4, mat_skin=0, mat_shoe=6, slim=1.02, torn_knee=False)

    # Worn Backpack strapped on back (+Y)!
    v_bp = ak.bmesh_sphere(bm, 0.15, 0.085, 0.20, segs=12, rings=8, center=(0, 0.19, 1.19),
                           mat_idx=5, noise_amp=0.03, seed=303)
    ak.bmesh_sphere(bm, 0.11, 0.045, 0.11, segs=10, rings=6, center=(0, 0.265, 1.12), mat_idx=5)
    for sx in (-0.095, 0.095):
        ak.bmesh_tube(bm, [
            (sx, 0.13, 1.38), (sx, 0.05, 1.43), (sx, -0.11, 1.35),
            (sx, -0.12, 1.15), (sx, 0.08, 0.98), (sx, 0.15, 1.02),
        ], radius=0.018, segs=5, mat_idx=5)

    bmesh.ops.transform(bm, matrix=Matrix.Scale(S, 4), verts=list(bm.verts))

    char_obj = ak.create_obj("survivor_rohan", bm, mats=mats, sharp_deg=60.0)
    _align_char_z0(char_obj)
    arm_obj = create_mixamo_armature(scale=S)
    assign_humanoid_weights(char_obj, arm_obj, scale=S, has_backpack=True)

    objs = [char_obj, arm_obj]
    ak.unwrap_and_bake(objs, "survivor_rohan", tex_size=1024)
    ak.export_and_qa(objs, "survivor_rohan.glb", budget_tris=15000, qa_views=True)


BUILDERS = {
    "zombie_villager_male": build_zombie_villager_male,
    "zombie_villager_female": build_zombie_villager_female,
    "survivor_rohan": build_survivor_rohan,
}


if __name__ == "__main__":
    only = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else None
    for name, fn in BUILDERS.items():
        if only is None or only == name:
            fn()
