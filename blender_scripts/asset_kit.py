import math
import os
import random
import struct
import json
import numpy as np
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

OUTPUT_DIR = r"c:\Users\Asus\Downloads\Farm survive\Farm survive\godot\assets\new"
PREVIEW_DIR = r"C:\Users\Asus\.gemini\antigravity\brain\37a96701-c896-4ad4-a26e-81f407e97f20\scratch\previews"
TEX_DIR = r"C:\Users\Asus\.gemini\antigravity\brain\37a96701-c896-4ad4-a26e-81f407e97f20\scratch\baked_tex"
POLYHAVEN_DIR = r"c:\Users\Asus\Downloads\Farm survive\Farm survive\godot\textures"

for _d in (OUTPUT_DIR, PREVIEW_DIR, TEX_DIR):
    os.makedirs(_d, exist_ok=True)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0
    setup_cycles_gpu()
    return scene


def setup_cycles_gpu():
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    try:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type = 'CUDA'
        prefs.refresh_devices()
        has_gpu = False
        for d in prefs.devices:
            if d.type == 'CUDA':
                d.use = True
                has_gpu = True
            else:
                d.use = False
        scene.cycles.device = 'GPU' if has_gpu else 'CPU'
    except Exception:
        scene.cycles.device = 'CPU'
    scene.cycles.samples = 4
    scene.cycles.use_denoising = False


# ==============================================================================
# BMesh Geometry Builders
# ==============================================================================

def _tag_mat(faces, mat_idx):
    for f in faces:
        f.material_index = mat_idx


def bmesh_box(bm, sx, sy, sz, center=(0.0, 0.0, 0.0), rot=(0.0, 0.0, 0.0),
              mat_idx=0, bevel=0.0, bevel_segs=1):
    res = bmesh.ops.create_cube(bm, size=1.0)
    verts = res['verts']
    S = Matrix.Diagonal((sx, sy, sz, 1.0))
    R = Euler(rot, 'XYZ').to_matrix().to_4x4()
    T = Matrix.Translation(Vector(center))
    bmesh.ops.transform(bm, matrix=T @ R @ S, verts=verts)
    faces = list({f for v in verts for f in v.link_faces})
    _tag_mat(faces, mat_idx)
    if bevel > 0.0:
        edges = list({e for v in verts for e in v.link_edges})
        bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=bevel_segs,
                        affect='EDGES', clamp_overlap=True)
    return verts


def bmesh_cyl(bm, r1, r2, length, segs=16, center=(0.0, 0.0, 0.0),
              axis='Z', rot=(0.0, 0.0, 0.0), mat_idx=0, cap_ends=True):
    res = bmesh.ops.create_cone(
        bm, cap_ends=cap_ends, cap_tris=False, segments=segs,
        radius1=r1, radius2=r2, depth=length
    )
    verts = res['verts']
    axis_rot = Euler((0.0, 0.0, 0.0), 'XYZ')
    if axis == 'X':
        axis_rot = Euler((0.0, math.pi / 2.0, 0.0), 'XYZ')
    elif axis == 'Y':
        axis_rot = Euler((math.pi / 2.0, 0.0, 0.0), 'XYZ')
    M = (Matrix.Translation(Vector(center))
         @ Euler(rot, 'XYZ').to_matrix().to_4x4()
         @ axis_rot.to_matrix().to_4x4())
    bmesh.ops.transform(bm, matrix=M, verts=verts)
    faces = list({f for v in verts for f in v.link_faces})
    _tag_mat(faces, mat_idx)
    return verts


def bmesh_sphere(bm, rx, ry, rz, segs=12, rings=8, center=(0.0, 0.0, 0.0),
                 rot=(0.0, 0.0, 0.0), mat_idx=0, noise_amp=0.0, seed=0):
    res = bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0)
    verts = res['verts']
    if noise_amp > 0.0:
        rng = random.Random(seed)
        for v in verts:
            n = 1.0 + rng.uniform(-noise_amp, noise_amp)
            v.co.x *= n
            v.co.y *= n
            v.co.z *= n
    S = Matrix.Diagonal((rx, ry, rz, 1.0))
    R = Euler(rot, 'XYZ').to_matrix().to_4x4()
    T = Matrix.Translation(Vector(center))
    bmesh.ops.transform(bm, matrix=T @ R @ S, verts=verts)
    faces = list({f for v in verts for f in v.link_faces})
    _tag_mat(faces, mat_idx)
    return verts


def bmesh_lathe(bm, profile_rz, segs=16, center=(0.0, 0.0, 0.0),
                axis='Z', rot=(0.0, 0.0, 0.0), mat_idx=0, close_caps=True):
    """Spin a 2D [(r, z), ...] profile around Z (or rotated to axis)."""
    rings = []
    all_verts = []
    for r, z in profile_rz:
        if r <= 1e-5:
            v = bm.verts.new((0.0, 0.0, z))
            rings.append([v])
            all_verts.append(v)
        else:
            ring = []
            for i in range(segs):
                a = 2.0 * math.pi * i / segs
                v = bm.verts.new((r * math.cos(a), r * math.sin(a), z))
                ring.append(v)
                all_verts.append(v)
            rings.append(ring)

    created_faces = []
    for k in range(len(rings) - 1):
        rA, rB = rings[k], rings[k + 1]
        if len(rA) == 1 and len(rB) == 1:
            continue
        elif len(rA) == 1:
            c = rA[0]
            for i in range(segs):
                created_faces.append(bm.faces.new((c, rB[i], rB[(i + 1) % segs])))
        elif len(rB) == 1:
            c = rB[0]
            for i in range(segs):
                created_faces.append(bm.faces.new((rA[i], c, rA[(i + 1) % segs])))
        else:
            for i in range(segs):
                ni = (i + 1) % segs
                created_faces.append(bm.faces.new((rA[i], rA[ni], rB[ni], rB[i])))

    if close_caps:
        if len(rings[0]) > 1:
            created_faces.append(bm.faces.new(list(reversed(rings[0]))))
        if len(rings[-1]) > 1:
            created_faces.append(bm.faces.new(rings[-1]))

    axis_rot = Euler((0.0, 0.0, 0.0), 'XYZ')
    if axis == 'X':
        axis_rot = Euler((0.0, math.pi / 2.0, 0.0), 'XYZ')
    elif axis == 'Y':
        axis_rot = Euler((math.pi / 2.0, 0.0, 0.0), 'XYZ')
    M = (Matrix.Translation(Vector(center))
         @ Euler(rot, 'XYZ').to_matrix().to_4x4()
         @ axis_rot.to_matrix().to_4x4())
    bmesh.ops.transform(bm, matrix=M, verts=all_verts)
    _tag_mat(created_faces, mat_idx)
    return all_verts


def bmesh_tube(bm, points, radius, segs=8, closed=False, mat_idx=0, cap_ends=True, radius_fn=None):
    """Sweep circular cross-section along 3D polyline."""
    pts = [Vector(p) for p in points]
    n = len(pts)
    if n < 2:
        return []
    rings = []
    all_verts = []
    prev_t = None
    prev_n = None
    for i, p in enumerate(pts):
        if closed:
            t = (pts[(i + 1) % n] - pts[(i - 1) % n]).normalized()
        elif i == 0:
            t = (pts[1] - pts[0]).normalized()
        elif i == n - 1:
            t = (pts[-1] - pts[-2]).normalized()
        else:
            t = (pts[i + 1] - pts[i - 1]).normalized()
        if t.length < 1e-6:
            t = Vector((0, 0, 1))

        if prev_n is None:
            ref = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
            norm = t.cross(ref).normalized()
        else:
            rot_q = prev_t.rotation_difference(t)
            norm = (rot_q @ prev_n).normalized()
        binorm = t.cross(norm).normalized()
        prev_t, prev_n = t, norm

        r = radius_fn(i / max(1, n - 1)) if radius_fn else radius
        ring = []
        for s in range(segs):
            a = 2.0 * math.pi * s / segs
            offset = (norm * math.cos(a) + binorm * math.sin(a)) * r
            v = bm.verts.new(p + offset)
            ring.append(v)
            all_verts.append(v)
        rings.append(ring)

    faces = []
    limit = n if closed else n - 1
    for i in range(limit):
        rA = rings[i]
        rB = rings[(i + 1) % n]
        for s in range(segs):
            ns = (s + 1) % segs
            faces.append(bm.faces.new((rA[s], rA[ns], rB[ns], rB[s])))
    if not closed and cap_ends:
        faces.append(bm.faces.new(list(reversed(rings[0]))))
        faces.append(bm.faces.new(rings[-1]))
    _tag_mat(faces, mat_idx)
    return all_verts


def bmesh_grid_sheet(bm, nx, ny, sx, sy, z_fn, center=(0.0, 0.0, 0.0),
                     rot=(0.0, 0.0, 0.0), mat_idx=0, thickness=0.0):
    """Create a displaced grid sheet with optional solidify thickness."""
    grid = []
    all_verts = []
    for iy in range(ny + 1):
        row = []
        v_y = (iy / ny - 0.5) * sy
        for ix in range(nx + 1):
            v_x = (ix / nx - 0.5) * sx
            v_z = z_fn(ix / nx, iy / ny, v_x, v_y)
            v = bm.verts.new((v_x, v_y, v_z))
            row.append(v)
            all_verts.append(v)
        grid.append(row)

    faces = []
    for iy in range(ny):
        for ix in range(nx):
            f = bm.faces.new((grid[iy][ix], grid[iy][ix + 1],
                              grid[iy + 1][ix + 1], grid[iy + 1][ix]))
            faces.append(f)

    if thickness > 0.0:
        bot = []
        for iy in range(ny + 1):
            row = []
            for ix in range(nx + 1):
                co = grid[iy][ix].co
                v = bm.verts.new((co.x, co.y, co.z - thickness))
                row.append(v)
                all_verts.append(v)
            bot.append(row)
        for iy in range(ny):
            for ix in range(nx):
                faces.append(bm.faces.new((bot[iy][ix], bot[iy + 1][ix],
                                           bot[iy + 1][ix + 1], bot[iy][ix + 1])))
        for ix in range(nx):
            faces.append(bm.faces.new((grid[0][ix], bot[0][ix], bot[0][ix + 1], grid[0][ix + 1])))
            faces.append(bm.faces.new((grid[ny][ix + 1], bot[ny][ix + 1], bot[ny][ix], grid[ny][ix])))
        for iy in range(ny):
            faces.append(bm.faces.new((grid[iy + 1][0], bot[iy + 1][0], bot[iy][0], grid[iy][0])))
            faces.append(bm.faces.new((grid[iy][nx], bot[iy][nx], bot[iy + 1][nx], grid[iy + 1][nx])))

    B = Matrix.Translation(Vector(center)) @ Euler(rot, 'XYZ').to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=B, verts=all_verts)
    _tag_mat(faces, mat_idx)
    return all_verts


def bmesh_loft(bm, profiles, closed=False, cap_ends=False, mat_idx=0):
    """Loft a list of 3D vertex coordinate rings/lists [(x,y,z), ...] into quad faces."""
    rings = []
    all_verts = []
    for prof in profiles:
        ring = [bm.verts.new(p) for p in prof]
        rings.append(ring)
        all_verts.extend(ring)
    faces = []
    for k in range(len(rings) - 1):
        rA, rB = rings[k], rings[k + 1]
        n = len(rA)
        limit = n if closed else n - 1
        for i in range(limit):
            ni = (i + 1) % n
            faces.append(bm.faces.new((rA[i], rA[ni], rB[ni], rB[i])))
    if cap_ends and len(rings[0]) >= 3:
        faces.append(bm.faces.new(list(reversed(rings[0]))))
        faces.append(bm.faces.new(rings[-1]))
    _tag_mat(faces, mat_idx)
    return all_verts, faces


def bmesh_extrude_profile_x(bm, poly_yz, x0, x1, mat_idx=0, cap_sides=True):
    """Extrude a 2D closed polygon [(y, z), ...] along X from x0 to x1."""
    v0 = [bm.verts.new((x0, y, z)) for (y, z) in poly_yz]
    v1 = [bm.verts.new((x1, y, z)) for (y, z) in poly_yz]
    n = len(poly_yz)
    faces = []
    for i in range(n):
        ni = (i + 1) % n
        faces.append(bm.faces.new((v0[i], v0[ni], v1[ni], v1[i])))
    if cap_sides:
        faces.append(bm.faces.new(list(reversed(v0))))
        faces.append(bm.faces.new(v1))
    _tag_mat(faces, mat_idx)
    return v0 + v1, faces


def bmesh_wheel(bm, radius, width, tire_thick, rim_radius, segs=18,
                center=(0.0, 0.0, 0.0), axis='X', mat_tire=0, mat_rim=1,
                flat=False, hub_depth=0.04):
    """Build a realistic vehicle wheel (profiled tire + recessed steel rim + hub)."""
    hw = width * 0.5
    tw = width * 0.44
    ir = radius - tire_thick
    # Outer tire profile
    tire_prof = [
        (ir + 0.01, -tw),
        (radius - 0.02, -hw),
        (radius, -hw * 0.65),
        (radius, hw * 0.65),
        (radius - 0.02, hw),
        (ir + 0.01, tw),
        (ir, tw * 0.8),
        (ir, -tw * 0.8),
    ]
    v_tire = bmesh_lathe(bm, tire_prof, segs=segs, center=(0, 0, 0), axis='Z',
                         mat_idx=mat_tire, close_caps=False)
    # Connect inner loop cleanly by adding end cap / rim barrel
    rim_prof = [
        (0.0, -hub_depth),
        (rim_radius * 0.35, -hub_depth),
        (rim_radius * 0.45, -hw * 0.3),
        (rim_radius * 0.85, -hw * 0.5),
        (ir + 0.01, -tw * 0.85),
        (ir + 0.01, tw * 0.85),
        (rim_radius * 0.85, hw * 0.5),
        (rim_radius * 0.45, hw * 0.3),
        (rim_radius * 0.35, hub_depth),
        (0.0, hub_depth),
    ]
    v_rim = bmesh_lathe(bm, rim_prof, segs=max(12, segs - 2), center=(0, 0, 0),
                        axis='Z', mat_idx=mat_rim, close_caps=False)

    all_v = v_tire + v_rim
    axis_rot = Euler((0, math.pi / 2.0, 0), 'XYZ') if axis == 'X' else Euler((math.pi / 2.0, 0, 0), 'XYZ')
    M = axis_rot.to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=M, verts=all_v)

    if flat:
        # Squash bottom contact patch and bulge lower sidewall slightly
        cut_z = -radius * 0.72
        for v in v_tire:
            if v.co.z < cut_z:
                bulge = 1.0 + 0.14 * min(1.0, (cut_z - v.co.z) / (radius * 0.28))
                if axis == 'X':
                    v.co.x *= bulge
                else:
                    v.co.y *= bulge
                v.co.z = cut_z + (v.co.z - cut_z) * 0.15

    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(center)), verts=all_v)
    return all_v


# ==============================================================================
# Object Management, Cleanup & Origin Alignment
# ==============================================================================

def create_obj(name, bm, mats=None, parent=None, location=(0.0, 0.0, 0.0), sharp_deg=42.0):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    if mats:
        for m in mats:
            obj.data.materials.append(m)
    bm.to_mesh(mesh)
    bm.free()
    obj.location = Vector(location)
    if parent is not None:
        obj.parent = parent
    clean_mesh(obj, sharp_deg=sharp_deg)
    return obj


def clean_mesh(obj, sharp_deg=42.0, merge_dist=0.0002):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=merge_dist)
    for v in list(bm.verts):
        if len(v.link_edges) == 0:
            bm.verts.remove(v)
    for e in list(bm.edges):
        if len(e.link_faces) == 0:
            bm.edges.remove(e)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))

    thresh = math.radians(sharp_deg)
    bm.edges.ensure_lookup_table()
    for e in bm.edges:
        if len(e.link_faces) == 2:
            n0, n1 = e.link_faces[0].normal, e.link_faces[1].normal
            if n0.length > 1e-6 and n1.length > 1e-6:
                e.smooth = (n0.angle(n1) < thresh)
            else:
                e.smooth = False
        else:
            e.smooth = False
    for f in bm.faces:
        f.smooth = True

    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def tri_count(obj):
    if obj.type != 'MESH':
        return 0
    return sum(max(0, len(p.vertices) - 2) for p in obj.data.polygons)


def total_tri_count(objs):
    return sum(tri_count(o) for o in objs)


def _world_bbox(objs):
    xs, ys, zs = [], [], []
    for o in objs:
        if o.type != 'MESH':
            continue
        M = o.matrix_world
        for v in o.data.vertices:
            w = M @ v.co
            xs.append(w.x)
            ys.append(w.y)
            zs.append(w.z)
    if not xs:
        return (0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
    return (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))


def finalize_and_place(main_obj, children=None, front_rot_z=0.0):
    """Apply transforms, orient front to -Y, align origin to bottom center (0,0,0)."""
    children = children or []
    bpy.context.view_layer.update()

    if abs(front_rot_z) > 1e-6:
        R = Matrix.Rotation(front_rot_z, 4, 'Z')
        main_obj.matrix_world = R @ main_obj.matrix_world
        bpy.context.view_layer.update()

    # Apply rotation & scale cleanly on all objects
    bpy.ops.object.select_all(action='DESELECT')
    for o in [main_obj] + children:
        o.select_set(True)
    bpy.context.view_layer.objects.active = main_obj
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    bpy.context.view_layer.update()

    # Center X/Y on main_obj, rest Z min across main+children at Z=0
    x0, x1, y0, y1, _, _ = _world_bbox([main_obj])
    _, _, _, _, z0, _ = _world_bbox([main_obj] + children)
    cx = (x0 + x1) * 0.5
    cy = (y0 + y1) * 0.5
    shift = Vector((-cx, -cy, -z0))

    # Shift main mesh vertices so main_obj stays at (0,0,0)
    M_main_inv = main_obj.matrix_world.inverted()
    for v in main_obj.data.vertices:
        v.co = v.co + (M_main_inv.to_3x3() @ shift)
    main_obj.data.update()
    main_obj.location = Vector((0.0, 0.0, 0.0))

    # Shift direct children relative location so their hinge origins move with main mesh
    for ch in children:
        ch.location = ch.location + shift
    bpy.context.view_layer.update()


# ==============================================================================
# Pure-NumPy 2D Procedural Texture & Text Canvas (Signs, Labels, Decals)
# ==============================================================================

FONT_5X7 = {
    'A': ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    'B': ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    'C': ["01111", "10000", "10000", "10000", "10000", "10000", "01111"],
    'D': ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    'E': ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    'F': ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    'G': ["01111", "10000", "10000", "10111", "10001", "10001", "01111"],
    'H': ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    'I': ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    'J': ["00111", "00010", "00010", "00010", "10010", "10010", "01100"],
    'K': ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    'L': ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    'M': ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    'N': ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    'O': ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    'P': ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    'Q': ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    'R': ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    'S': ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    'T': ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    'U': ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    'V': ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    'W': ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    'X': ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    'Y': ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    'Z': ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    '0': ["01110", "10011", "10101", "10101", "11001", "10001", "01110"],
    '1': ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    '2': ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    '3': ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    '4': ["10001", "10001", "10001", "11111", "00001", "00001", "00001"],
    '5': ["11111", "10000", "10000", "11110", "00001", "00001", "11110"],
    '6': ["01110", "10000", "10000", "11110", "10001", "10001", "01110"],
    '7': ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    '8': ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    '9': ["01110", "10001", "10001", "01111", "00001", "00001", "01110"],
    '-': ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    '&': ["01100", "10010", "10100", "01000", "10101", "10010", "01101"],
    '!': ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
    ':': ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
    '/': ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
    ' ': ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


class Canvas2D:
    def __init__(self, w, h, bg=(0.5, 0.5, 0.5, 1.0)):
        self.w = w
        self.h = h
        self.buf = np.zeros((h, w, 4), dtype=np.float32)
        self.buf[:, :] = bg

    def rect(self, x0, y0, x1, y1, color):
        x0, x1 = max(0, int(x0)), min(self.w, int(x1))
        y0, y1 = max(0, int(y0)), min(self.h, int(y1))
        if x1 > x0 and y1 > y0:
            c = np.array(color, dtype=np.float32)
            a = c[3]
            self.buf[y0:y1, x0:x1, :3] = self.buf[y0:y1, x0:x1, :3] * (1.0 - a) + c[:3] * a
            self.buf[y0:y1, x0:x1, 3] = np.maximum(self.buf[y0:y1, x0:x1, 3], a)

    def circle(self, cx, cy, r, color, soft=0.0):
        yy, xx = np.ogrid[:self.h, :self.w]
        d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
        if soft <= 0.0:
            m = (d <= r).astype(np.float32)
        else:
            m = np.clip(1.0 - (d - r + soft) / max(1e-5, soft), 0.0, 1.0)
        c = np.array(color, dtype=np.float32)
        a = m * c[3]
        self.buf[:, :, :3] = self.buf[:, :, :3] * (1.0 - a[..., None]) + c[:3] * a[..., None]
        self.buf[:, :, 3] = np.maximum(self.buf[:, :, 3], a)

    def line(self, x0, y0, x1, y1, thickness, color):
        steps = int(max(abs(x1 - x0), abs(y1 - y0)) * 1.5) + 1
        xs = np.linspace(x0, x1, steps)
        ys = np.linspace(y0, y1, steps)
        r = thickness * 0.5
        for x, y in zip(xs, ys):
            ix0, ix1 = max(0, int(x - r - 1)), min(self.w, int(x + r + 2))
            iy0, iy1 = max(0, int(y - r - 1)), min(self.h, int(y + r + 2))
            if ix1 <= ix0 or iy1 <= iy0:
                continue
            yy, xx = np.ogrid[iy0:iy1, ix0:ix1]
            d = np.sqrt((xx - x) ** 2 + (yy - y) ** 2)
            m = np.clip(1.0 - (d - r), 0.0, 1.0) * color[3]
            self.buf[iy0:iy1, ix0:ix1, :3] = (
                self.buf[iy0:iy1, ix0:ix1, :3] * (1.0 - m[..., None])
                + np.array(color[:3], dtype=np.float32) * m[..., None]
            )
            self.buf[iy0:iy1, ix0:ix1, 3] = np.maximum(self.buf[iy0:iy1, ix0:ix1, 3], m)

    def text(self, s, x, y, scale, color, spacing=1):
        cx = int(x)
        for ch in s.upper():
            glyph = FONT_5X7.get(ch, FONT_5X7[' '])
            for ry, row in enumerate(glyph):
                for rx, bit in enumerate(row):
                    if bit == '1':
                        # Flip Y since Blender image buffer bottom row is y=0
                        py = int(y - (ry + 1) * scale)
                        px = int(cx + rx * scale)
                        self.rect(px, py, px + scale, py + scale, color)
            cx += (5 + spacing) * scale

    def add_noise(self, amp=0.06, seed=1):
        rng = np.random.default_rng(seed)
        n = rng.normal(0.0, amp, size=(self.h, self.w, 1)).astype(np.float32)
        self.buf[:, :, :3] = np.clip(self.buf[:, :, :3] + n, 0.0, 1.0)

    def save_image(self, path, is_png=False):
        name = os.path.basename(path)
        img = bpy.data.images.new(name, self.w, self.h, alpha=is_png)
        img.pixels[:] = np.clip(self.buf, 0.0, 1.0).ravel()
        img.filepath_raw = path
        img.file_format = 'PNG' if is_png else 'JPEG'
        if not is_png:
            bpy.context.scene.render.image_settings.file_format = 'JPEG'
            bpy.context.scene.render.image_settings.quality = 90
        img.save()
        return img


# ==============================================================================
# Procedural PBR Weathering Materials (Cycles Node Trees)
# ==============================================================================

def _new_mat(name, bare_metal=False, keep_unbaked=False):
    mat = bpy.data.materials.new(name)
    mat["is_bare_metal"] = bare_metal
    mat["keep_unbaked"] = keep_unbaked
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return mat, nt, bsdf, out


def _add_dirt_and_dust(nt, base_socket, rough_socket, dust_amt=0.35, ao_dirt=0.35,
                       mud_amt=0.0, mud_z=0.35, dirt_rgb=(0.14, 0.10, 0.06, 1.0),
                       dust_rgb=(0.48, 0.43, 0.35, 1.0)):
    """Layer cavity AO grime, bottom mud splatter, and top-surface dust."""
    tc = nt.nodes.new('ShaderNodeTexCoord')
    geom = nt.nodes.new('ShaderNodeNewGeometry')
    cur = base_socket
    cur_r = rough_socket

    # 1) Cavity AO dirt
    if ao_dirt > 0.01:
        ao = nt.nodes.new('ShaderNodeAmbientOcclusion')
        ao.samples = 8
        ao.inputs['Distance'].default_value = 0.28
        inv = nt.nodes.new('ShaderNodeMath')
        inv.operation = 'SUBTRACT'
        inv.inputs[0].default_value = 1.0
        nt.links.new(ao.outputs['AO'], inv.inputs[1])
        mul_ao = nt.nodes.new('ShaderNodeMath')
        mul_ao.operation = 'MULTIPLY'
        mul_ao.inputs[1].default_value = ao_dirt
        nt.links.new(inv.outputs['Value'], mul_ao.inputs[0])

        mix_c = nt.nodes.new('ShaderNodeMix')
        mix_c.data_type = 'RGBA'
        mix_c.inputs[7].default_value = dirt_rgb
        nt.links.new(mul_ao.outputs['Value'], mix_c.inputs[0])
        nt.links.new(cur, mix_c.inputs[6])
        cur = mix_c.outputs[2]

        mix_r = nt.nodes.new('ShaderNodeMix')
        mix_r.data_type = 'FLOAT'
        mix_r.inputs[3].default_value = 0.92
        nt.links.new(mul_ao.outputs['Value'], mix_r.inputs[0])
        nt.links.new(cur_r, mix_r.inputs[2])
        cur_r = mix_r.outputs[0]

    # 2) Bottom mud / damp grime
    if mud_amt > 0.01:
        sep = nt.nodes.new('ShaderNodeSeparateXYZ')
        nt.links.new(tc.outputs['Object'], sep.inputs['Vector'])
        noise_m = nt.nodes.new('ShaderNodeTexNoise')
        noise_m.inputs['Scale'].default_value = 7.0
        noise_m.inputs['Detail'].default_value = 6.0
        nt.links.new(tc.outputs['Object'], noise_m.inputs['Vector'])

        # Combine height + noise
        map_z = nt.nodes.new('ShaderNodeMapRange')
        map_z.inputs['From Min'].default_value = 0.0
        map_z.inputs['From Max'].default_value = mud_z
        map_z.inputs['To Min'].default_value = 1.0
        map_z.inputs['To Max'].default_value = 0.0
        nt.links.new(sep.outputs['Z'], map_z.inputs['Value'])

        mul_n = nt.nodes.new('ShaderNodeMath')
        mul_n.operation = 'MULTIPLY'
        nt.links.new(map_z.outputs['Result'], mul_n.inputs[0])
        nt.links.new(noise_m.outputs['Fac'], mul_n.inputs[1])

        ramp_m = nt.nodes.new('ShaderNodeValToRGB')
        ramp_m.color_ramp.elements[0].position = 0.15
        ramp_m.color_ramp.elements[0].color = (0, 0, 0, 1)
        ramp_m.color_ramp.elements[1].position = 0.55
        ramp_m.color_ramp.elements[1].color = (mud_amt, mud_amt, mud_amt, 1)
        nt.links.new(mul_n.outputs['Value'], ramp_m.inputs['Fac'])

        mix_mc = nt.nodes.new('ShaderNodeMix')
        mix_mc.data_type = 'RGBA'
        mix_mc.inputs[7].default_value = (0.16, 0.11, 0.07, 1.0)
        nt.links.new(ramp_m.outputs['Color'], mix_mc.inputs[0])
        nt.links.new(cur, mix_mc.inputs[6])
        cur = mix_mc.outputs[2]

        mix_mr = nt.nodes.new('ShaderNodeMix')
        mix_mr.data_type = 'FLOAT'
        mix_mr.inputs[3].default_value = 0.94
        nt.links.new(ramp_m.outputs['Color'], mix_mr.inputs[0])
        nt.links.new(cur_r, mix_mr.inputs[2])
        cur_r = mix_mr.outputs[0]

    # 3) Top-surface dust accumulation
    if dust_amt > 0.01:
        sepn = nt.nodes.new('ShaderNodeSeparateXYZ')
        nt.links.new(geom.outputs['Normal'], sepn.inputs['Vector'])
        noise_d = nt.nodes.new('ShaderNodeTexNoise')
        noise_d.inputs['Scale'].default_value = 4.5
        noise_d.inputs['Detail'].default_value = 5.0
        nt.links.new(tc.outputs['Object'], noise_d.inputs['Vector'])

        map_nz = nt.nodes.new('ShaderNodeMapRange')
        map_nz.inputs['From Min'].default_value = 0.45
        map_nz.inputs['From Max'].default_value = 0.95
        nt.links.new(sepn.outputs['Z'], map_nz.inputs['Value'])

        mul_d = nt.nodes.new('ShaderNodeMath')
        mul_d.operation = 'MULTIPLY'
        nt.links.new(map_nz.outputs['Result'], mul_d.inputs[0])
        nt.links.new(noise_d.outputs['Fac'], mul_d.inputs[1])

        scale_d = nt.nodes.new('ShaderNodeMath')
        scale_d.operation = 'MULTIPLY'
        scale_d.inputs[1].default_value = dust_amt
        nt.links.new(mul_d.outputs['Value'], scale_d.inputs[0])

        mix_dc = nt.nodes.new('ShaderNodeMix')
        mix_dc.data_type = 'RGBA'
        mix_dc.inputs[7].default_value = dust_rgb
        nt.links.new(scale_d.outputs['Value'], mix_dc.inputs[0])
        nt.links.new(cur, mix_dc.inputs[6])
        cur = mix_dc.outputs[2]

        mix_dr = nt.nodes.new('ShaderNodeMix')
        mix_dr.data_type = 'FLOAT'
        mix_dr.inputs[3].default_value = 0.90
        nt.links.new(scale_d.outputs['Value'], mix_dr.inputs[0])
        nt.links.new(cur_r, mix_dr.inputs[2])
        cur_r = mix_dr.outputs[0]

    return cur, cur_r


def mat_weathered_paint(name, base_rgb, fade_rgb=None, rust_amt=0.28, mud_amt=0.25,
                        mud_z=0.38, dust_amt=0.35, roughness=0.48, bump_dist=0.012):
    if fade_rgb is None:
        fade_rgb = (min(1.0, base_rgb[0] * 1.2 + 0.08),
                    min(1.0, base_rgb[1] * 1.2 + 0.08),
                    min(1.0, base_rgb[2] * 1.2 + 0.08))
    mat, nt, bsdf, _ = _new_mat(name, bare_metal=False)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    geom = nt.nodes.new('ShaderNodeNewGeometry')

    # Faded paint blotches
    n_fade = nt.nodes.new('ShaderNodeTexNoise')
    n_fade.inputs['Scale'].default_value = 2.8
    n_fade.inputs['Detail'].default_value = 6.0
    nt.links.new(tc.outputs['Object'], n_fade.inputs['Vector'])

    mix_p = nt.nodes.new('ShaderNodeMix')
    mix_p.data_type = 'RGBA'
    mix_p.inputs[6].default_value = (*base_rgb, 1.0)
    mix_p.inputs[7].default_value = (*fade_rgb, 1.0)
    nt.links.new(n_fade.outputs['Fac'], mix_p.inputs[0])

    # Edge wear + rust patches
    n_rust = nt.nodes.new('ShaderNodeTexNoise')
    n_rust.inputs['Scale'].default_value = 8.5
    n_rust.inputs['Detail'].default_value = 8.0
    nt.links.new(tc.outputs['Object'], n_rust.inputs['Vector'])

    ramp_r = nt.nodes.new('ShaderNodeValToRGB')
    thresh = max(0.25, 0.72 - rust_amt * 0.45)
    ramp_r.color_ramp.elements[0].position = thresh
    ramp_r.color_ramp.elements[0].color = (0, 0, 0, 1)
    ramp_r.color_ramp.elements[1].position = min(0.95, thresh + 0.16)
    ramp_r.color_ramp.elements[1].color = (1, 1, 1, 1)
    nt.links.new(n_rust.outputs['Fac'], ramp_r.inputs['Fac'])

    mix_rust = nt.nodes.new('ShaderNodeMix')
    mix_rust.data_type = 'RGBA'
    mix_rust.inputs[7].default_value = (0.24, 0.085, 0.032, 1.0)
    nt.links.new(ramp_r.outputs['Color'], mix_rust.inputs[0])
    nt.links.new(mix_p.outputs[2], mix_rust.inputs[6])

    # Roughness variation + rust roughness
    mix_rr = nt.nodes.new('ShaderNodeMix')
    mix_rr.data_type = 'FLOAT'
    mix_rr.inputs[2].default_value = roughness
    mix_rr.inputs[3].default_value = 0.88
    nt.links.new(ramp_r.outputs['Color'], mix_rr.inputs[0])

    col_out, r_out = _add_dirt_and_dust(
        nt, mix_rust.outputs[2], mix_rr.outputs[0],
        dust_amt=dust_amt, ao_dirt=0.38, mud_amt=mud_amt, mud_z=mud_z
    )
    nt.links.new(col_out, bsdf.inputs['Base Color'])
    nt.links.new(r_out, bsdf.inputs['Roughness'])
    bsdf.inputs['Metallic'].default_value = 0.0

    # Micro scratches + rust bump
    n_micro = nt.nodes.new('ShaderNodeTexNoise')
    n_micro.inputs['Scale'].default_value = 32.0
    n_micro.inputs['Detail'].default_value = 6.0
    nt.links.new(tc.outputs['Object'], n_micro.inputs['Vector'])

    mix_b = nt.nodes.new('ShaderNodeMix')
    mix_b.data_type = 'FLOAT'
    nt.links.new(ramp_r.outputs['Color'], mix_b.inputs[0])
    nt.links.new(n_micro.outputs['Fac'], mix_b.inputs[2])
    nt.links.new(n_rust.outputs['Fac'], mix_b.inputs[3])

    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.45
    bump.inputs['Distance'].default_value = bump_dist
    nt.links.new(mix_b.outputs[0], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def mat_rusted_metal(name, steel_rgb=(0.24, 0.25, 0.26), rust_rgb=(0.25, 0.09, 0.035),
                     rust_amt=0.55, bare_metallic=0.78, roughness=0.45, scale=9.0):
    mat, nt, bsdf, _ = _new_mat(name, bare_metal=(bare_metallic > 0.5))
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n = nt.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = scale
    n.inputs['Detail'].default_value = 8.0
    nt.links.new(tc.outputs['Object'], n.inputs['Vector'])

    ramp = nt.nodes.new('ShaderNodeValToRGB')
    t0 = max(0.15, 0.65 - rust_amt * 0.4)
    ramp.color_ramp.elements[0].position = t0
    ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
    ramp.color_ramp.elements[1].position = min(0.95, t0 + 0.22)
    ramp.color_ramp.elements[1].color = (1, 1, 1, 1)
    nt.links.new(n.outputs['Fac'], ramp.inputs['Fac'])

    mix_c = nt.nodes.new('ShaderNodeMix')
    mix_c.data_type = 'RGBA'
    mix_c.inputs[6].default_value = (*steel_rgb, 1.0)
    mix_c.inputs[7].default_value = (*rust_rgb, 1.0)
    nt.links.new(ramp.outputs['Color'], mix_c.inputs[0])

    mix_r = nt.nodes.new('ShaderNodeMix')
    mix_r.data_type = 'FLOAT'
    mix_r.inputs[2].default_value = roughness
    mix_r.inputs[3].default_value = 0.88
    nt.links.new(ramp.outputs['Color'], mix_r.inputs[0])

    col_out, r_out = _add_dirt_and_dust(
        nt, mix_c.outputs[2], mix_r.outputs[0], dust_amt=0.25, ao_dirt=0.35
    )
    nt.links.new(col_out, bsdf.inputs['Base Color'])
    nt.links.new(r_out, bsdf.inputs['Roughness'])
    bsdf.inputs['Metallic'].default_value = bare_metallic

    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.55
    bump.inputs['Distance'].default_value = 0.015
    nt.links.new(n.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def mat_bare_metal(name, rgb=(0.45, 0.46, 0.48), roughness=0.32, grime=0.25):
    mat, nt, bsdf, _ = _new_mat(name, bare_metal=True)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n = nt.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = 18.0
    n.inputs['Detail'].default_value = 6.0
    nt.links.new(tc.outputs['Object'], n.inputs['Vector'])

    mix_c = nt.nodes.new('ShaderNodeMix')
    mix_c.data_type = 'RGBA'
    mix_c.inputs[6].default_value = (*rgb, 1.0)
    mix_c.inputs[7].default_value = (rgb[0] * 0.55, rgb[1] * 0.52, rgb[2] * 0.48, 1.0)
    nt.links.new(n.outputs['Fac'], mix_c.inputs[0])

    mix_r = nt.nodes.new('ShaderNodeMix')
    mix_r.data_type = 'FLOAT'
    mix_r.inputs[2].default_value = roughness
    mix_r.inputs[3].default_value = min(0.85, roughness + 0.35)
    nt.links.new(n.outputs['Fac'], mix_r.inputs[0])

    col_out, r_out = _add_dirt_and_dust(
        nt, mix_c.outputs[2], mix_r.outputs[0], dust_amt=0.18, ao_dirt=grime
    )
    nt.links.new(col_out, bsdf.inputs['Base Color'])
    nt.links.new(r_out, bsdf.inputs['Roughness'])
    bsdf.inputs['Metallic'].default_value = 0.92

    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.25
    bump.inputs['Distance'].default_value = 0.008
    nt.links.new(n.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def mat_wood(name, rgb1=(0.28, 0.17, 0.09), rgb2=(0.15, 0.09, 0.045),
             grain_axis='X', dirt=0.32, damp_z=0.2, roughness=0.76):
    mat, nt, bsdf, _ = _new_mat(name, bare_metal=False)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    if grain_axis == 'X':
        mp.inputs['Scale'].default_value = (1.5, 16.0, 16.0)
    elif grain_axis == 'Y':
        mp.inputs['Scale'].default_value = (16.0, 1.5, 16.0)
    else:
        mp.inputs['Scale'].default_value = (16.0, 16.0, 1.5)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])

    wave = nt.nodes.new('ShaderNodeTexWave')
    wave.inputs['Scale'].default_value = 3.2
    wave.inputs['Distortion'].default_value = 6.5
    wave.inputs['Detail'].default_value = 5.0
    nt.links.new(mp.outputs['Vector'], wave.inputs['Vector'])

    mix_c = nt.nodes.new('ShaderNodeMix')
    mix_c.data_type = 'RGBA'
    mix_c.inputs[6].default_value = (*rgb1, 1.0)
    mix_c.inputs[7].default_value = (*rgb2, 1.0)
    nt.links.new(wave.outputs['Fac'], mix_c.inputs[0])

    mix_r = nt.nodes.new('ShaderNodeMix')
    mix_r.data_type = 'FLOAT'
    mix_r.inputs[2].default_value = roughness - 0.08
    mix_r.inputs[3].default_value = min(0.95, roughness + 0.12)
    nt.links.new(wave.outputs['Fac'], mix_r.inputs[0])

    col_out, r_out = _add_dirt_and_dust(
        nt, mix_c.outputs[2], mix_r.outputs[0],
        dust_amt=0.28, ao_dirt=dirt, mud_amt=0.22 if damp_z > 0 else 0.0, mud_z=damp_z
    )
    nt.links.new(col_out, bsdf.inputs['Base Color'])
    nt.links.new(r_out, bsdf.inputs['Roughness'])

    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.45
    bump.inputs['Distance'].default_value = 0.015
    nt.links.new(wave.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def mat_plaster_brick(name, plaster_rgb=(0.74, 0.65, 0.45), brick_rgb=(0.43, 0.17, 0.10),
                      damp_h=0.65, wall_h=3.1, patch_amt=0.30, soot_top=0.38):
    mat, nt, bsdf, _ = _new_mat(name, bare_metal=False)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs['Vector'])

    # Brick texture using planar-projected XY+Z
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
    brick.inputs['Color1'].default_value = (*brick_rgb, 1.0)
    brick.inputs['Color2'].default_value = (brick_rgb[0] * 0.78, brick_rgb[1] * 0.75, brick_rgb[2] * 0.7, 1.0)
    brick.inputs['Mortar'].default_value = (0.36, 0.34, 0.30, 1.0)
    nt.links.new(comb.outputs['Vector'], brick.inputs['Vector'])

    # Plaster mottled variation
    n_pl = nt.nodes.new('ShaderNodeTexNoise')
    n_pl.inputs['Scale'].default_value = 2.4
    n_pl.inputs['Detail'].default_value = 7.0
    nt.links.new(tc.outputs['Object'], n_pl.inputs['Vector'])

    mix_pl = nt.nodes.new('ShaderNodeMix')
    mix_pl.data_type = 'RGBA'
    mix_pl.inputs[6].default_value = (*plaster_rgb, 1.0)
    mix_pl.inputs[7].default_value = (plaster_rgb[0] * 0.78, plaster_rgb[1] * 0.75, plaster_rgb[2] * 0.68, 1.0)
    nt.links.new(n_pl.outputs['Fac'], mix_pl.inputs[0])

    # Fallen plaster mask exposing brick
    n_mask = nt.nodes.new('ShaderNodeTexNoise')
    n_mask.inputs['Scale'].default_value = 1.4
    n_mask.inputs['Detail'].default_value = 8.0
    nt.links.new(tc.outputs['Object'], n_mask.inputs['Vector'])

    ramp_p = nt.nodes.new('ShaderNodeValToRGB')
    t0 = max(0.2, 0.72 - patch_amt * 0.45)
    ramp_p.color_ramp.elements[0].position = t0
    ramp_p.color_ramp.elements[0].color = (0, 0, 0, 1)
    ramp_p.color_ramp.elements[1].position = min(0.95, t0 + 0.08)
    ramp_p.color_ramp.elements[1].color = (1, 1, 1, 1)
    nt.links.new(n_mask.outputs['Fac'], ramp_p.inputs['Fac'])

    mix_pb = nt.nodes.new('ShaderNodeMix')
    mix_pb.data_type = 'RGBA'
    nt.links.new(ramp_p.outputs['Color'], mix_pb.inputs[0])
    nt.links.new(mix_pl.outputs[2], mix_pb.inputs[6])
    nt.links.new(brick.outputs['Color'], mix_pb.inputs[7])

    # Black rainwater streaks dripping from top roof edge
    mp_streak = nt.nodes.new('ShaderNodeMapping')
    mp_streak.inputs['Scale'].default_value = (4.5, 4.5, 0.35)
    nt.links.new(tc.outputs['Object'], mp_streak.inputs['Vector'])
    n_st = nt.nodes.new('ShaderNodeTexNoise')
    n_st.inputs['Scale'].default_value = 2.0
    n_st.inputs['Detail'].default_value = 5.0
    nt.links.new(mp_streak.outputs['Vector'], n_st.inputs['Vector'])

    map_top = nt.nodes.new('ShaderNodeMapRange')
    map_top.inputs['From Min'].default_value = wall_h - 0.9
    map_top.inputs['From Max'].default_value = wall_h
    nt.links.new(sep.outputs['Z'], map_top.inputs['Value'])

    mul_st = nt.nodes.new('ShaderNodeMath')
    mul_st.operation = 'MULTIPLY'
    nt.links.new(map_top.outputs['Result'], mul_st.inputs[0])
    nt.links.new(n_st.outputs['Fac'], mul_st.inputs[1])

    mul_st2 = nt.nodes.new('ShaderNodeMath')
    mul_st2.operation = 'MULTIPLY'
    mul_st2.inputs[1].default_value = soot_top
    nt.links.new(mul_st.outputs['Value'], mul_st2.inputs[0])

    mix_st = nt.nodes.new('ShaderNodeMix')
    mix_st.data_type = 'RGBA'
    mix_st.inputs[7].default_value = (0.10, 0.095, 0.085, 1.0)
    nt.links.new(mul_st2.outputs['Value'], mix_st.inputs[0])
    nt.links.new(mix_pb.outputs[2], mix_st.inputs[6])

    val_r = nt.nodes.new('ShaderNodeValue')
    val_r.outputs[0].default_value = 0.88

    col_out, r_out = _add_dirt_and_dust(
        nt, mix_st.outputs[2], val_r.outputs[0],
        dust_amt=0.18, ao_dirt=0.35, mud_amt=0.52, mud_z=damp_h,
        dirt_rgb=(0.13, 0.14, 0.09, 1.0)
    )
    nt.links.new(col_out, bsdf.inputs['Base Color'])
    nt.links.new(r_out, bsdf.inputs['Roughness'])

    # Plaster cracks + brick relief bump
    mix_h = nt.nodes.new('ShaderNodeMix')
    mix_h.data_type = 'FLOAT'
    nt.links.new(ramp_p.outputs['Color'], mix_h.inputs[0])
    nt.links.new(n_pl.outputs['Fac'], mix_h.inputs[2])
    nt.links.new(brick.outputs['Fac'], mix_h.inputs[3])

    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.65
    bump.inputs['Distance'].default_value = 0.025
    nt.links.new(mix_h.outputs[0], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def mat_concrete(name, rgb=(0.43, 0.41, 0.38), stain_amt=0.38, damp_h=0.45, roughness=0.90):
    mat, nt, bsdf, _ = _new_mat(name, bare_metal=False)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n = nt.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = 4.2
    n.inputs['Detail'].default_value = 8.0
    nt.links.new(tc.outputs['Object'], n.inputs['Vector'])

    mix_c = nt.nodes.new('ShaderNodeMix')
    mix_c.data_type = 'RGBA'
    mix_c.inputs[6].default_value = (*rgb, 1.0)
    mix_c.inputs[7].default_value = (rgb[0] * 0.68, rgb[1] * 0.66, rgb[2] * 0.60, 1.0)
    nt.links.new(n.outputs['Fac'], mix_c.inputs[0])

    vr = nt.nodes.new('ShaderNodeValue')
    vr.outputs[0].default_value = roughness
    col_out, r_out = _add_dirt_and_dust(
        nt, mix_c.outputs[2], vr.outputs[0],
        dust_amt=0.28, ao_dirt=stain_amt, mud_amt=0.35, mud_z=damp_h
    )
    nt.links.new(col_out, bsdf.inputs['Base Color'])
    nt.links.new(r_out, bsdf.inputs['Roughness'])

    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.45
    bump.inputs['Distance'].default_value = 0.02
    nt.links.new(n.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def mat_rubber(name, rgb=(0.06, 0.06, 0.065), mud_amt=0.38, z_mud=0.22, roughness=0.84):
    mat, nt, bsdf, _ = _new_mat(name, bare_metal=False)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n = nt.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = 24.0
    n.inputs['Detail'].default_value = 6.0
    nt.links.new(tc.outputs['Object'], n.inputs['Vector'])

    mix_c = nt.nodes.new('ShaderNodeMix')
    mix_c.data_type = 'RGBA'
    mix_c.inputs[6].default_value = (*rgb, 1.0)
    mix_c.inputs[7].default_value = (rgb[0] + 0.04, rgb[1] + 0.035, rgb[2] + 0.03, 1.0)
    nt.links.new(n.outputs['Fac'], mix_c.inputs[0])

    vr = nt.nodes.new('ShaderNodeValue')
    vr.outputs[0].default_value = roughness
    col_out, r_out = _add_dirt_and_dust(
        nt, mix_c.outputs[2], vr.outputs[0],
        dust_amt=0.25, ao_dirt=0.3, mud_amt=mud_amt, mud_z=z_mud
    )
    nt.links.new(col_out, bsdf.inputs['Base Color'])
    nt.links.new(r_out, bsdf.inputs['Roughness'])

    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.35
    bump.inputs['Distance'].default_value = 0.01
    nt.links.new(n.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def mat_fabric(name, rgb=(0.38, 0.32, 0.22), dirt_amt=0.38, weave_scale=55.0, roughness=0.90):
    mat, nt, bsdf, _ = _new_mat(name, bare_metal=False)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    w1 = nt.nodes.new('ShaderNodeTexWave')
    w1.wave_type = 'BANDS'
    w1.bands_direction = 'X'
    w1.inputs['Scale'].default_value = weave_scale
    nt.links.new(tc.outputs['Object'], w1.inputs['Vector'])

    w2 = nt.nodes.new('ShaderNodeTexWave')
    w2.wave_type = 'BANDS'
    w2.bands_direction = 'Y'
    w2.inputs['Scale'].default_value = weave_scale
    nt.links.new(tc.outputs['Object'], w2.inputs['Vector'])

    add_w = nt.nodes.new('ShaderNodeMath')
    add_w.operation = 'ADD'
    nt.links.new(w1.outputs['Fac'], add_w.inputs[0])
    nt.links.new(w2.outputs['Fac'], add_w.inputs[1])

    n_st = nt.nodes.new('ShaderNodeTexNoise')
    n_st.inputs['Scale'].default_value = 4.0
    n_st.inputs['Detail'].default_value = 6.0
    nt.links.new(tc.outputs['Object'], n_st.inputs['Vector'])

    mix_c = nt.nodes.new('ShaderNodeMix')
    mix_c.data_type = 'RGBA'
    mix_c.inputs[6].default_value = (*rgb, 1.0)
    mix_c.inputs[7].default_value = (rgb[0] * 0.62, rgb[1] * 0.58, rgb[2] * 0.50, 1.0)
    nt.links.new(n_st.outputs['Fac'], mix_c.inputs[0])

    vr = nt.nodes.new('ShaderNodeValue')
    vr.outputs[0].default_value = roughness
    col_out, r_out = _add_dirt_and_dust(
        nt, mix_c.outputs[2], vr.outputs[0],
        dust_amt=0.25, ao_dirt=dirt_amt, mud_amt=0.18, mud_z=0.18
    )
    nt.links.new(col_out, bsdf.inputs['Base Color'])
    nt.links.new(r_out, bsdf.inputs['Roughness'])

    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.45
    bump.inputs['Distance'].default_value = 0.008
    nt.links.new(add_w.outputs['Value'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def mat_plastic(name, rgb=(0.68, 0.66, 0.60), dirt_amt=0.35, roughness=0.46):
    mat, nt, bsdf, _ = _new_mat(name, bare_metal=False)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n = nt.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = 6.0
    n.inputs['Detail'].default_value = 5.0
    nt.links.new(tc.outputs['Object'], n.inputs['Vector'])

    mix_c = nt.nodes.new('ShaderNodeMix')
    mix_c.data_type = 'RGBA'
    mix_c.inputs[6].default_value = (*rgb, 1.0)
    mix_c.inputs[7].default_value = (rgb[0] * 0.78, rgb[1] * 0.75, rgb[2] * 0.68, 1.0)
    nt.links.new(n.outputs['Fac'], mix_c.inputs[0])

    vr = nt.nodes.new('ShaderNodeValue')
    vr.outputs[0].default_value = roughness
    col_out, r_out = _add_dirt_and_dust(
        nt, mix_c.outputs[2], vr.outputs[0],
        dust_amt=0.30, ao_dirt=dirt_amt, mud_amt=0.15, mud_z=0.18
    )
    nt.links.new(col_out, bsdf.inputs['Base Color'])
    nt.links.new(r_out, bsdf.inputs['Roughness'])

    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.2
    bump.inputs['Distance'].default_value = 0.008
    nt.links.new(n.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def mat_clay(name, rgb=(0.48, 0.22, 0.13), wet_amt=0.25, roughness=0.82):
    mat, nt, bsdf, _ = _new_mat(name, bare_metal=False)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n = nt.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = 9.0
    n.inputs['Detail'].default_value = 6.0
    nt.links.new(tc.outputs['Object'], n.inputs['Vector'])

    mix_c = nt.nodes.new('ShaderNodeMix')
    mix_c.data_type = 'RGBA'
    mix_c.inputs[6].default_value = (*rgb, 1.0)
    mix_c.inputs[7].default_value = (rgb[0] * 0.65, rgb[1] * 0.62, rgb[2] * 0.58, 1.0)
    nt.links.new(n.outputs['Fac'], mix_c.inputs[0])

    vr = nt.nodes.new('ShaderNodeValue')
    vr.outputs[0].default_value = roughness
    col_out, r_out = _add_dirt_and_dust(
        nt, mix_c.outputs[2], vr.outputs[0],
        dust_amt=0.28, ao_dirt=wet_amt
    )
    nt.links.new(col_out, bsdf.inputs['Base Color'])
    nt.links.new(r_out, bsdf.inputs['Roughness'])

    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.4
    bump.inputs['Distance'].default_value = 0.012
    nt.links.new(n.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def mat_burnt(name, soot_rgb=(0.04, 0.035, 0.03), rust_rgb=(0.24, 0.09, 0.035), roughness=0.90):
    mat, nt, bsdf, _ = _new_mat(name, bare_metal=False)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n = nt.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = 4.5
    n.inputs['Detail'].default_value = 8.0
    nt.links.new(tc.outputs['Object'], n.inputs['Vector'])

    mix_c = nt.nodes.new('ShaderNodeMix')
    mix_c.data_type = 'RGBA'
    mix_c.inputs[6].default_value = (*soot_rgb, 1.0)
    mix_c.inputs[7].default_value = (*rust_rgb, 1.0)
    nt.links.new(n.outputs['Fac'], mix_c.inputs[0])

    vr = nt.nodes.new('ShaderNodeValue')
    vr.outputs[0].default_value = roughness
    col_out, r_out = _add_dirt_and_dust(
        nt, mix_c.outputs[2], vr.outputs[0], dust_amt=0.22, ao_dirt=0.35
    )
    nt.links.new(col_out, bsdf.inputs['Base Color'])
    nt.links.new(r_out, bsdf.inputs['Roughness'])

    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.55
    bump.inputs['Distance'].default_value = 0.018
    nt.links.new(n.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def mat_glass(name, rgb=(0.05, 0.075, 0.07), alpha=0.6, cracked=False):
    mat, nt, bsdf, _ = _new_mat(name, bare_metal=False, keep_unbaked=True)
    bsdf.inputs['Base Color'].default_value = (*rgb, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.14 if not cracked else 0.25
    bsdf.inputs['Metallic'].default_value = 0.0
    bsdf.inputs['Alpha'].default_value = alpha
    return mat


def bmesh_set_uv_planar(bm, faces, u_axis='X', v_axis='Z', uv_name="UV_Source", flip_u=False):
    """Map selected faces onto [0,1]x[0,1] in a named UV layer for Canvas2D decals/labels."""
    uv_layer = bm.loops.layers.uv.get(uv_name) or bm.loops.layers.uv.new(uv_name)
    idx_u = {'X': 0, 'Y': 1, 'Z': 2}[u_axis]
    idx_v = {'X': 0, 'Y': 1, 'Z': 2}[v_axis]
    us = [l.vert.co[idx_u] for f in faces for l in f.loops]
    vs = [l.vert.co[idx_v] for f in faces for l in f.loops]
    if not us:
        return
    u0, u1 = min(us), max(us)
    v0, v1 = min(vs), max(vs)
    du = max(1e-5, u1 - u0)
    dv = max(1e-5, v1 - v0)
    for f in faces:
        for l in f.loops:
            u = (l.vert.co[idx_u] - u0) / du
            if flip_u:
                u = 1.0 - u
            v = (l.vert.co[idx_v] - v0) / dv
            l[uv_layer].uv = (u, v)


def mat_image_pbr(name, img_path, roughness=0.68, bump_strength=0.25,
                  dirt_amt=0.28, dust_amt=0.2, uv_name="UV_Source"):
    mat, nt, bsdf, _ = _new_mat(name, bare_metal=False)
    img = bpy.data.images.load(img_path)
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = img
    tex.extension = 'EXTEND'
    uv_node = nt.nodes.new('ShaderNodeUVMap')
    uv_node.uv_map = uv_name
    nt.links.new(uv_node.outputs['UV'], tex.inputs['Vector'])

    tc = nt.nodes.new('ShaderNodeTexCoord')
    vr = nt.nodes.new('ShaderNodeValue')
    vr.outputs[0].default_value = roughness
    col_out, r_out = _add_dirt_and_dust(
        nt, tex.outputs['Color'], vr.outputs[0],
        dust_amt=dust_amt, ao_dirt=dirt_amt
    )
    nt.links.new(col_out, bsdf.inputs['Base Color'])
    nt.links.new(r_out, bsdf.inputs['Roughness'])

    n = nt.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = 18.0
    nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = bump_strength
    bump.inputs['Distance'].default_value = 0.008
    nt.links.new(n.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def mat_glass_cracked(name, crack_img_path, alpha=0.6):
    """Dark dusty glass with baked spiderweb crack texture, alpha=0.6."""
    mat, nt, bsdf, _ = _new_mat(name, bare_metal=False, keep_unbaked=True)
    img = bpy.data.images.load(crack_img_path)
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = img
    tex.extension = 'EXTEND'
    uv_node = nt.nodes.new('ShaderNodeUVMap')
    uv_node.uv_map = "UV_Crack"
    nt.links.new(uv_node.outputs['UV'], tex.inputs['Vector'])
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])

    # Generate companion roughness + normal maps directly via Sobel for clean glTF export!
    arr = np.array(img.pixels[:]).reshape(img.size[1], img.size[0], 4)
    lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]

    # Roughness map (glossy where clean, rough where cracked/dusty)
    r_val = np.clip(0.10 + (lum - 0.05) * 1.15, 0.10, 0.85)
    r_buf = np.ones_like(arr)
    r_buf[:, :, 0] = r_val
    r_buf[:, :, 1] = r_val
    r_buf[:, :, 2] = r_val
    r_path = crack_img_path.replace(".jpg", "_r.jpg")
    r_img = bpy.data.images.new(name + "_r", img.size[0], img.size[1], alpha=False)
    r_img.colorspace_settings.name = 'Non-Color'
    r_img.pixels[:] = r_buf.ravel()
    r_img.filepath_raw = r_path
    r_img.file_format = 'JPEG'
    r_img.save()
    r_img.reload()

    # Normal map (Sobel gradient of crack height)
    gx = np.roll(lum, -1, axis=1) - np.roll(lum, 1, axis=1)
    gy = np.roll(lum, -1, axis=0) - np.roll(lum, 1, axis=0)
    strength = 2.8
    nx = -gx * strength
    ny = -gy * strength
    nz = np.ones_like(lum)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
    n_buf = np.ones_like(arr)
    n_buf[:, :, 0] = (nx * inv_len) * 0.5 + 0.5
    n_buf[:, :, 1] = (ny * inv_len) * 0.5 + 0.5
    n_buf[:, :, 2] = (nz * inv_len) * 0.5 + 0.5
    n_path = crack_img_path.replace(".jpg", "_n.jpg")
    n_img = bpy.data.images.new(name + "_n", img.size[0], img.size[1], alpha=False)
    n_img.colorspace_settings.name = 'Non-Color'
    n_img.pixels[:] = n_buf.ravel()
    n_img.filepath_raw = n_path
    n_img.file_format = 'JPEG'
    n_img.save()
    n_img.reload()

    tr = nt.nodes.new('ShaderNodeTexImage')
    tr.image = r_img
    tr.extension = 'EXTEND'
    nt.links.new(uv_node.outputs['UV'], tr.inputs['Vector'])
    nt.links.new(tr.outputs['Color'], bsdf.inputs['Roughness'])

    tn = nt.nodes.new('ShaderNodeTexImage')
    tn.image = n_img
    tn.extension = 'EXTEND'
    nmap = nt.nodes.new('ShaderNodeNormalMap')
    nmap.uv_map = "UV_Crack"
    nt.links.new(uv_node.outputs['UV'], tn.inputs['Vector'])
    nt.links.new(tn.outputs['Color'], nmap.inputs['Color'])
    nt.links.new(nmap.outputs['Normal'], bsdf.inputs['Normal'])
    bsdf.inputs['Alpha'].default_value = alpha
    return mat


# ==============================================================================
# UV Unwrap & GPU Cycles Baking Pipeline
# ==============================================================================

def _find_bsdf_and_out(nt):
    out = None
    bsdf = None
    for n in nt.nodes:
        if n.type == 'OUTPUT_MATERIAL':
            out = n
        elif n.type == 'BSDF_PRINCIPLED':
            bsdf = n
    return bsdf, out


def _bake_socket_via_emit(objs, mats_to_bake, img, socket_name, default_val):
    """Temporarily wire each material's Principled BSDF socket into Emission and bake."""
    saved = []
    for mat in mats_to_bake:
        nt = mat.node_tree
        bsdf, out = _find_bsdf_and_out(nt)
        orig_link = out.inputs['Surface'].links[0].from_socket if out.inputs['Surface'].links else None
        emit = nt.nodes.new('ShaderNodeEmission')
        emit.inputs['Strength'].default_value = 1.0

        sock = bsdf.inputs[socket_name]
        if sock.links:
            nt.links.new(sock.links[0].from_socket, emit.inputs['Color'])
        else:
            v = sock.default_value
            if isinstance(v, (int, float)):
                emit.inputs['Color'].default_value = (v, v, v, 1.0)
            else:
                emit.inputs['Color'].default_value = tuple(v)

        nt.links.new(emit.outputs['Emission'], out.inputs['Surface'])
        tex_n = nt.nodes.new('ShaderNodeTexImage')
        tex_n.image = img
        nt.nodes.active = tex_n
        saved.append((mat, nt, out, orig_link, emit, tex_n))

    scene = bpy.context.scene
    scene.cycles.bake_type = 'EMIT'
    scene.render.bake.margin = 8
    scene.render.bake.use_clear = True
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.bake(type='EMIT')

    for mat, nt, out, orig_link, emit, tex_n in saved:
        nt.nodes.remove(tex_n)
        nt.nodes.remove(emit)
        if orig_link:
            nt.links.new(orig_link, out.inputs['Surface'])


def _bake_normals(objs, mats_to_bake, img_n):
    saved = []
    for mat in mats_to_bake:
        nt = mat.node_tree
        tex_n = nt.nodes.new('ShaderNodeTexImage')
        tex_n.image = img_n
        nt.nodes.active = tex_n
        saved.append((nt, tex_n))

    scene = bpy.context.scene
    scene.cycles.bake_type = 'NORMAL'
    scene.render.bake.normal_space = 'TANGENT'
    scene.render.bake.margin = 8
    scene.render.bake.use_clear = True
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.bake(type='NORMAL')

    for nt, tex_n in saved:
        nt.nodes.remove(tex_n)


def unwrap_and_bake(objs, asset_name, tex_size=1024, skip_smart_uv_if_exists=False):
    """UV unwrap all mesh objects together and bake BC, Roughness, Normal JPEGs."""
    objs = [o for o in objs if o.type == 'MESH']
    if not objs:
        return
    # Create/activate UVMap as bake target while keeping UV_Source intact
    for o in objs:
        uv = o.data.uv_layers.get("UVMap") or o.data.uv_layers.new(name="UVMap")
        o.data.uv_layers.active = uv
        uv.active_render = True

    if not skip_smart_uv_if_exists:
        bpy.ops.object.select_all(action='DESELECT')
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(58.0), island_margin=0.015)
        bpy.ops.uv.pack_islands(margin=0.012)
        bpy.ops.object.mode_set(mode='OBJECT')

    # Gather procedural mats to bake vs keep_unbaked (like glass)
    bake_mats = []
    seen = set()
    for o in objs:
        for m in o.data.materials:
            if m and m.name not in seen and not m.get("keep_unbaked", False):
                seen.add(m.name)
                bake_mats.append(m)

    if not bake_mats:
        return

    img_bc = bpy.data.images.new(f"{asset_name}_bc", tex_size, tex_size, alpha=False)
    img_bc.colorspace_settings.name = 'sRGB'
    img_r = bpy.data.images.new(f"{asset_name}_r", tex_size, tex_size, alpha=False)
    img_r.colorspace_settings.name = 'Non-Color'
    img_n = bpy.data.images.new(f"{asset_name}_n", tex_size, tex_size, alpha=False)
    img_n.colorspace_settings.name = 'Non-Color'

    # Temporarily hide keep_unbaked material slots from Cycles during bake
    saved_obj_mats = {}
    for o in objs:
        saved_obj_mats[o.name] = list(o.data.materials)
        for idx, m in enumerate(o.data.materials):
            if m and m.get("keep_unbaked", False):
                o.data.materials[idx] = None

    _bake_socket_via_emit(objs, bake_mats, img_bc, 'Base Color', (0.5, 0.5, 0.5, 1.0))
    _bake_socket_via_emit(objs, bake_mats, img_r, 'Roughness', 0.7)
    _bake_normals(objs, bake_mats, img_n)

    for o in objs:
        for idx, m in enumerate(saved_obj_mats[o.name]):
            o.data.materials[idx] = m

    scene = bpy.context.scene
    scene.render.image_settings.file_format = 'JPEG'
    scene.render.image_settings.quality = 90
    for img, suf in ((img_bc, "bc"), (img_r, "r"), (img_n, "n")):
        p = os.path.join(TEX_DIR, f"{asset_name}_{suf}.jpg")
        img.filepath_raw = p
        img.file_format = 'JPEG'
        img.save()
        img.reload()

    # Build clean baked Principled BSDF materials (dielectric vs bare metal)
    def _make_baked_mat(mname, metallic):
        m = bpy.data.materials.new(mname)
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new('ShaderNodeOutputMaterial')
        bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
        bsdf.inputs['Metallic'].default_value = metallic
        tc = nt.nodes.new('ShaderNodeTexImage')
        tc.image = img_bc
        tr = nt.nodes.new('ShaderNodeTexImage')
        tr.image = img_r
        tn = nt.nodes.new('ShaderNodeTexImage')
        tn.image = img_n
        nmap = nt.nodes.new('ShaderNodeNormalMap')
        nt.links.new(tc.outputs['Color'], bsdf.inputs['Base Color'])
        nt.links.new(tr.outputs['Color'], bsdf.inputs['Roughness'])
        nt.links.new(tn.outputs['Color'], nmap.inputs['Color'])
        nt.links.new(nmap.outputs['Normal'], bsdf.inputs['Normal'])
        nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
        return m

    has_dielectric = any(not m.get("is_bare_metal", False) for m in bake_mats)
    has_metal = any(m.get("is_bare_metal", False) for m in bake_mats)
    mat_main = _make_baked_mat(f"MAT_{asset_name}_Main", 0.0) if has_dielectric else None
    mat_metal = _make_baked_mat(f"MAT_{asset_name}_Metal", 0.90) if has_metal else None

    for o in objs:
        old_mats = list(o.data.materials)
        slot_remap = {}
        new_mats = []
        new_idx_map = {}

        def _get_or_add(m_obj):
            if m_obj.name not in new_idx_map:
                new_idx_map[m_obj.name] = len(new_mats)
                new_mats.append(m_obj)
            return new_idx_map[m_obj.name]

        for idx, om in enumerate(old_mats):
            if om is None:
                continue
            if om.get("keep_unbaked", False):
                slot_remap[idx] = _get_or_add(om)
            elif om.get("is_bare_metal", False):
                slot_remap[idx] = _get_or_add(mat_metal)
            else:
                slot_remap[idx] = _get_or_add(mat_main)

        old_poly_mats = [poly.material_index for poly in o.data.polygons]

        o.data.materials.clear()
        for nm in new_mats:
            o.data.materials.append(nm)

        for poly, old_idx in zip(o.data.polygons, old_poly_mats):
            poly.material_index = slot_remap.get(old_idx, 0)

        # Clean up temporary source UV layers once baked
        for uv_rm in ("UV_Source",):
            lay = o.data.uv_layers.get(uv_rm)
            if lay is not None:
                o.data.uv_layers.remove(lay)


# ==============================================================================
# Export & Studio QA Contact Sheet
# ==============================================================================

def _render_qa_sheet(objs, stem):
    """Render 4-angle EEVEE studio turnaround sheet AFTER GLB export."""
    scene = bpy.context.scene
    x0, x1, y0, y1, z0, z1 = _world_bbox(objs)
    cx, cy, cz = (x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5
    diag = max(0.3, math.sqrt((x1 - x0) ** 2 + (y1 - y0) ** 2 + (z1 - z0) ** 2))

    # Temp floor
    bm_f = bmesh.new()
    bmesh.ops.create_grid(bm_f, x_segments=1, y_segments=1, size=diag * 3.0)
    floor_m = bpy.data.meshes.new("_QA_Floor")
    floor = bpy.data.objects.new("_QA_Floor", floor_m)
    bpy.context.collection.objects.link(floor)
    bm_f.to_mesh(floor_m)
    bm_f.free()
    floor.location = (cx, cy, z0 - 0.002)
    fmat = bpy.data.materials.new("_QA_FloorMat")
    bsdf = fmat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs['Base Color'].default_value = (0.28, 0.27, 0.25, 1.0)
        bsdf.inputs['Roughness'].default_value = 0.92
    floor.data.materials.append(fmat)

    # Temp lights & sky
    world = bpy.data.worlds.new("_QA_World")
    scene.world = world
    wnt = world.node_tree
    bg = wnt.nodes.get("Background")
    if bg:
        bg.inputs['Color'].default_value = (0.45, 0.48, 0.52, 1.0)
        bg.inputs['Strength'].default_value = 1.2

    sun_d = bpy.data.lights.new("_QA_Sun", 'SUN')
    sun_d.energy = 3.2
    sun = bpy.data.objects.new("_QA_Sun", sun_d)
    bpy.context.collection.objects.link(sun)
    sun.rotation_euler = Euler((math.radians(52), 0.0, math.radians(-35)), 'XYZ')

    cam_d = bpy.data.cameras.new("_QA_Cam")
    cam_d.lens = 42.0
    cam = bpy.data.objects.new("_QA_Cam", cam_d)
    bpy.context.collection.objects.link(cam)
    scene.camera = cam

    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x = 512
    scene.render.resolution_y = 512
    scene.render.image_settings.file_format = 'PNG'

    target = Vector((cx, cy, cz))
    dist = diag * 1.45
    angles = [
        (math.radians(-135), math.radians(22)),  # Front-Left 3/4 (front is -Y)
        (math.radians(45), math.radians(22)),    # Rear-Right 3/4
        (math.radians(-90), math.radians(8)),    # Front (-Y)
        (math.radians(180), math.radians(10)),   # Side (-X)
    ]

    tiles = []
    for idx, (az, el) in enumerate(angles):
        pos = target + Vector((
            dist * math.cos(el) * math.cos(az),
            dist * math.cos(el) * math.sin(az),
            dist * math.sin(el)
        ))
        cam.location = pos
        direction = (target - pos).normalized()
        cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
        tp = os.path.join(PREVIEW_DIR, f"_tmp_{stem}_{idx}.png")
        scene.render.filepath = tp
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(tp)
        arr = np.array(img.pixels[:]).reshape(512, 512, 4)
        tiles.append(arr)
        bpy.data.images.remove(img)
        os.remove(tp)

    # Stitch 2x2 into 1024x1024 (remember y=0 is bottom in Blender)
    grid_img = np.zeros((1024, 1024, 4), dtype=np.float32)
    grid_img[512:1024, 0:512] = tiles[0]
    grid_img[512:1024, 512:1024] = tiles[1]
    grid_img[0:512, 0:512] = tiles[2]
    grid_img[0:512, 512:1024] = tiles[3]

    out_png = os.path.join(PREVIEW_DIR, f"{stem}_qa.png")
    cimg = bpy.data.images.new(f"qa_{stem}", 1024, 1024, alpha=True)
    cimg.pixels[:] = grid_img.ravel()
    cimg.filepath_raw = out_png
    cimg.file_format = 'PNG'
    cimg.save()

    # Clean temp objects
    for o in (floor, sun, cam):
        bpy.data.objects.remove(o, do_unlink=True)


def _strip_jpeg_app_markers(b):
    if len(b) < 4 or b[:2] != b'\xff\xd8':
        return b
    out = bytearray(b[:2])
    pos = 2
    while pos < len(b) - 4:
        if b[pos] != 0xFF:
            return b
        m = b[pos + 1]
        if m in (0xD9, 0xDA):
            out.extend(b[pos:])
            break
        ln = struct.unpack('>H', b[pos + 2:pos + 4])[0]
        if m not in (0xE1, 0xE2):
            out.extend(b[pos:pos + 2 + ln])
        pos += 2 + ln
    return bytes(out)


def sanitize_glb_jpegs(path):
    """Strip Blender 5.3's malformed APP1/APP2 ICC_PROFILE markers so Godot 4 libjpeg-turbo loads JPEGs cleanly."""
    with open(path, 'rb') as f:
        data = f.read()
    magic, ver, _ = struct.unpack('<III', data[:12])
    if magic != 0x46546C67:
        return
    jlen, jtype = struct.unpack('<II', data[12:20])
    j = json.loads(data[20:20 + jlen].decode('utf-8'))
    blen, btype = struct.unpack('<II', data[20 + jlen:28 + jlen])
    old_bin = data[28 + jlen:28 + jlen + blen]

    jpeg_bvs = {im['bufferView'] for im in j.get('images', []) if im.get('mimeType') == 'image/jpeg'}
    if not jpeg_bvs:
        return

    bvs = j.get('bufferViews', [])
    order = sorted(range(len(bvs)), key=lambda i: bvs[i].get('byteOffset', 0))
    new_bin = bytearray()
    for idx in order:
        bv = bvs[idx]
        off = bv.get('byteOffset', 0)
        chunk = old_bin[off:off + bv['byteLength']]
        if idx in jpeg_bvs:
            chunk = _strip_jpeg_app_markers(chunk)
        while len(new_bin) % 4 != 0:
            new_bin.append(0)
        bv['byteOffset'] = len(new_bin)
        bv['byteLength'] = len(chunk)
        new_bin.extend(chunk)
    while len(new_bin) % 4 != 0:
        new_bin.append(0)

    j['buffers'][0]['byteLength'] = len(new_bin)
    new_json = json.dumps(j, separators=(',', ':')).encode('utf-8')
    while len(new_json) % 4 != 0:
        new_json += b' '

    new_total = 12 + 8 + len(new_json) + 8 + len(new_bin)
    out = (
        struct.pack('<III', 0x46546C67, 2, new_total)
        + struct.pack('<II', len(new_json), 0x4E4F534A) + new_json
        + struct.pack('<II', len(new_bin), 0x004E4942) + bytes(new_bin)
    )
    with open(path, 'wb') as f:
        f.write(out)


def export_and_qa(objs, filename, budget_tris, qa_views=True, use_png_for_alpha=False):
    """Export GLB to OUTPUT_DIR, verify triangle budget & sizes, and render QA sheet."""
    # Ensure zero lights/cameras/ground in export
    for o in list(bpy.data.objects):
        if o not in objs:
            bpy.data.objects.remove(o, do_unlink=True)

    bpy.context.view_layer.update()
    total_tris = total_tri_count(objs)
    if total_tris > budget_tris:
        print(f"WARNING: {filename} exceeded triangle budget: {total_tris} > {budget_tris}")

    out_path = os.path.join(OUTPUT_DIR, filename)
    img_fmt = 'AUTO' if use_png_for_alpha else 'JPEG'
    bpy.ops.export_scene.gltf(
        filepath=out_path,
        export_format='GLB',
        export_image_format=img_fmt,
        export_image_quality=90,
        export_yup=True,
        export_apply=True,
    )
    sanitize_glb_jpegs(out_path)

    print(f"=== EXPORTED: {filename} (Total Tris: {total_tris} / Budget: {budget_tris}) ===")
    for o in objs:
        if o.type != 'MESH':
            print(f"  Armature '{o.name}': bones={len(o.data.bones)}")
            continue
        t = tri_count(o)
        x0, x1, y0, y1, z0, z1 = _world_bbox([o])
        sx, sy, sz = x1 - x0, y1 - y0, z1 - z0
        print(f"  Object '{o.name}': tris={t}, size=({sx:.3f}, {sy:.3f}, {sz:.3f}) m")

    if qa_views:
        stem = os.path.splitext(filename)[0]
        _render_qa_sheet([o for o in objs if o.type == 'MESH'], stem)
