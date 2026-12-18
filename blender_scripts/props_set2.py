"""Set 2: real models for props the game still builds from code boxes.
Run: blender -b --python props_set2.py -- <name>   (no name = all)"""
import math
import os
import sys
import random
import bpy
import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asset_kit as ak


def mat_glow(name, rgb, strength=4.0):
    """Unbaked emissive material for parts the game lights up ("glow", "tube")."""
    mat, nt, bsdf, _ = ak._new_mat(name, keep_unbaked=True)
    bsdf.inputs['Base Color'].default_value = (*rgb, 1.0)
    bsdf.inputs['Emission Color'].default_value = (*rgb, 1.0)
    bsdf.inputs['Emission Strength'].default_value = strength
    return mat


def beam(bm, p0, p1, w, d, mat_idx=0):
    """Box from p0 to p1 (w x d cross-section)."""
    p0, p1 = Vector(p0), Vector(p1)
    dd = p1 - p0
    q = Vector((0, 0, 1)).rotation_difference(dd.normalized())
    ak.bmesh_box(bm, w, d, dd.length, center=tuple((p0 + p1) * 0.5), rot=tuple(q.to_euler()), mat_idx=mat_idx)


# ==============================================================================
# 1. crowbar.glb: 0.68 m upright, hook on top toward +X, flat chisel at the bottom
# ==============================================================================
def build_crowbar():
    ak.reset_scene()
    paint = ak.mat_weathered_paint("MAT_Crowbar_Paint", (0.20, 0.025, 0.02), (0.13, 0.035, 0.03), rust_amt=0.35, mud_amt=0.2)
    steel = ak.mat_rusted_metal("MAT_Crowbar_Steel", (0.30, 0.31, 0.32))
    bm = bmesh.new()
    r = 0.013
    # bare steel near the chisel, painted shaft, bare steel round the hook
    ak.bmesh_tube(bm, [(0, 0, 0.05), (0, 0, 0.12)], r, segs=10, mat_idx=1)
    ak.bmesh_tube(bm, [(0, 0, 0.12), (0, 0, 0.56)], r, segs=10, mat_idx=0)
    hook = [(0, 0, 0.56), (0.0, 0, 0.60), (0.012, 0, 0.632), (0.038, 0, 0.657), (0.07, 0, 0.667),
            (0.10, 0, 0.657), (0.118, 0, 0.632), (0.124, 0, 0.60), (0.123, 0, 0.585)]
    ak.bmesh_tube(bm, hook, r, segs=10, mat_idx=1)
    # split claw on the hook end
    for y in (-0.0055, 0.0055):
        beam(bm, (0.123, y, 0.595), (0.12, y * 1.6, 0.565), 0.018, 0.010, mat_idx=1)
    # flat chisel: thinner toward the tip
    ak.bmesh_box(bm, 0.03, 0.016, 0.03, center=(0, 0, 0.04), mat_idx=1)
    ak.bmesh_box(bm, 0.032, 0.008, 0.026, center=(0.002, 0, 0.013), rot=(0, 0.12, 0), mat_idx=1)
    obj = ak.create_obj("crowbar", bm, mats=[paint, steel], sharp_deg=50.0)
    ak.finalize_and_place(obj)
    ak.unwrap_and_bake([obj], "crowbar", tex_size=512)
    ak.export_and_qa([obj], "crowbar.glb", budget_tris=800, qa_views=True)


BUILDERS = {
    "crowbar": build_crowbar,
}


if __name__ == "__main__":
    only = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else None
    for name, fn in BUILDERS.items():
        if only is None or only == name:
            fn()
