import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asset_kit as ak


def make_shop_sign_tex(out_path):
    """Faded hand-painted Indian kirana/dhaba signboard (no real brands)."""
    c = ak.Canvas2D(512, 192, bg=(0.14, 0.27, 0.44, 1.0))
    # Faded cream inner border
    c.rect(12, 12, 500, 180, (0.76, 0.72, 0.58, 1.0))
    c.rect(20, 20, 492, 172, (0.14, 0.27, 0.44, 1.0))
    # Top faded yellow band
    c.rect(24, 96, 488, 166, (0.74, 0.58, 0.18, 1.0))
    # Hand-painted text (Y is bottom-up!)
    c.text("SHARMA KIRANA", 48, 146, 5, (0.12, 0.08, 0.06, 1.0), spacing=2)
    c.text("TEA & RATION STORE", 62, 68, 3, (0.85, 0.80, 0.68, 1.0), spacing=2)
    # Rust spots & chipped paint streaks
    import random
    rng = random.Random(51)
    for _ in range(38):
        rx, ry = rng.randint(0, 511), rng.randint(0, 191)
        rr = rng.randint(4, 18)
        c.circle(rx, ry, rr, (0.28, 0.12, 0.05, rng.uniform(0.35, 0.85)), soft=6.0)
    c.add_noise(amp=0.04, seed=11)
    c.save_image(out_path, is_png=False)


def _plastic_chair(bm, center, rot_z, mat_idx):
    """Simple monoblock white plastic chair for roadside shop."""
    cx, cy, cz = center
    b_m = Matrix.Translation((cx, cy, cz)) @ Matrix.Rotation(rot_z, 4, 'Z')

    def add_b(sx, sy, sz, loc, rot=(0, 0, 0)):
        v = ak.bmesh_box(bm, sx, sy, sz, center=loc, rot=rot, mat_idx=mat_idx)
        bmesh.ops.transform(bm, matrix=b_m, verts=v)

    # 4 splayed legs
    for lx in (-0.19, 0.19):
        for ly in (-0.19, 0.19):
            add_b(0.038, 0.038, 0.43, (lx * 1.08, ly * 1.08, 0.215),
                  rot=(ly * 0.15, -lx * 0.15, 0))
    # Seat & curved backrest + armrests
    add_b(0.42, 0.42, 0.04, (0, 0, 0.43))
    add_b(0.40, 0.04, 0.42, (0, 0.20, 0.64), rot=(math.radians(-10), 0, 0))
    for lx in (-0.21, 0.21):
        add_b(0.04, 0.36, 0.03, (lx, 0.02, 0.60))
        add_b(0.035, 0.04, 0.17, (lx, -0.14, 0.51))


def build():
    ak.reset_scene()

    sign_tex = os.path.join(ak.TEX_DIR, "_tmp_shop_sign.jpg")
    make_shop_sign_tex(sign_tex)

    mat_wall = ak.mat_plaster_brick(
        "MAT_Shop_Wall", plaster_rgb=(0.66, 0.72, 0.68), brick_rgb=(0.43, 0.16, 0.10),
        damp_h=0.65, wall_h=3.40, patch_amt=0.28, soot_top=0.40
    )
    mat_conc = ak.mat_concrete("MAT_Shop_Concrete", (0.43, 0.41, 0.38), stain_amt=0.42, damp_h=0.45)
    mat_wood = ak.mat_wood("MAT_Shop_Wood", (0.28, 0.17, 0.09), (0.16, 0.09, 0.045),
                           grain_axis='X', dirt=0.36, damp_z=0.25)
    mat_shutter = ak.mat_rusted_metal("MAT_Shop_Shutter", (0.34, 0.39, 0.43),
                                      (0.28, 0.10, 0.035), rust_amt=0.45, bare_metallic=0.65)
    mat_tin = ak.mat_rusted_metal("MAT_Shop_Awning", (0.40, 0.42, 0.44),
                                  (0.29, 0.10, 0.035), rust_amt=0.55, bare_metallic=0.72)
    mat_chair = ak.mat_plastic("MAT_Shop_Chair", (0.72, 0.70, 0.64), 0.42, 0.48)
    mat_sign = ak.mat_image_pbr("MAT_Shop_Sign", sign_tex, roughness=0.74, bump_strength=0.25, dirt_amt=0.25)

    mats = [mat_wall, mat_conc, mat_wood, mat_shutter, mat_tin, mat_chair, mat_sign]
    I_WALL, I_CONC, I_WOOD, I_SHUT, I_TIN, I_CHAIR, I_SIGN = range(7)

    bm = bmesh.new()

    # Dimensions: 5.0m wide (-2.5..+2.5), 4.0m deep (-2.0..+2.0), 3.5m tall
    # Front veranda apron extends to y = -2.75 (for plastic chairs outside!)
    W, D = 5.0, 4.0
    hx, hy = W * 0.5, D * 0.5
    wt = 0.22
    z_floor = 0.18
    z_wall_top = 3.25
    wall_h = z_wall_top - z_floor

    # 1. Floor plinth + front veranda step apron
    ak.bmesh_box(bm, W + 0.10, D + 0.10, z_floor, center=(0, 0, z_floor * 0.5), mat_idx=I_CONC)
    ak.bmesh_box(bm, W + 0.10, 0.90, z_floor * 0.7, center=(0, -hy - 0.45, z_floor * 0.35), mat_idx=I_CONC)

    # 2. Walls (back, left, right, front pillars around wide 3.4m shutter opening)
    ak.bmesh_box(bm, W, wt, wall_h, center=(0, hy - wt * 0.5, z_floor + wall_h * 0.5), mat_idx=I_WALL)
    ak.bmesh_box(bm, wt, D - 2 * wt, wall_h, center=(-hx + wt * 0.5, 0, z_floor + wall_h * 0.5), mat_idx=I_WALL)
    ak.bmesh_box(bm, wt, D - 2 * wt, wall_h, center=(hx - wt * 0.5, 0, z_floor + wall_h * 0.5), mat_idx=I_WALL)
    fw_y = -hy + wt * 0.5
    # Front side piers (x: -2.5..-1.7 and +1.7..+2.5) + header above shutter (z = 2.45..3.25)
    for px in (-2.10, 2.10):
        ak.bmesh_box(bm, 0.80, wt, wall_h, center=(px, fw_y, z_floor + wall_h * 0.5), mat_idx=I_WALL)
    ak.bmesh_box(bm, 3.40, wt, z_wall_top - 2.45, center=(0, fw_y, (2.45 + z_wall_top) * 0.5), mat_idx=I_WALL)
    # Shutter roller housing box & side guide tracks
    ak.bmesh_box(bm, 3.46, 0.28, 0.28, center=(0, -hy - 0.08, 2.52), mat_idx=I_SHUT)
    for sx in (-1.71, 1.71):
        ak.bmesh_box(bm, 0.05, 0.08, 2.30, center=(sx, -hy + 0.02, z_floor + 1.15), mat_idx=I_SHUT)

    # 3. Roof slab + Sloped Corrugated Tin Awning over Front + Support Posts
    ak.bmesh_box(bm, W + 0.24, D + 0.24, 0.16, center=(0, 0, z_wall_top + 0.08), mat_idx=I_CONC)
    # Parapet low rim
    ak.bmesh_box(bm, W + 0.16, 0.14, 0.24, center=(0, hy - 0.07, z_wall_top + 0.28), mat_idx=I_WALL)
    # Front tin awning (y: -2.0..-3.05, sloped from z=2.82 down to 2.52)
    def awning_z(u, v, vx, vy):
        return 0.015 * math.sin(u * math.pi * 16.0)
    ak.bmesh_grid_sheet(bm, nx=24, ny=2, sx=4.80, sy=1.15, z_fn=awning_z,
                        center=(0, -2.52, 2.66), rot=(math.radians(15), 0, 0),
                        mat_idx=I_TIN, thickness=0.012)
    for px in (-2.25, 2.25):
        ak.bmesh_cyl(bm, 0.032, 0.032, 2.42, segs=8, center=(px, -2.92, 1.32), mat_idx=I_SHUT)

    # 4. Hand-Painted Signboard above Awning (facing -Y)
    # Board backing
    ak.bmesh_box(bm, 3.20, 0.06, 0.72, center=(0, -2.06, 3.12), mat_idx=I_WOOD)
    # Front sign face mapped cleanly to UV_Source
    sv = ak.bmesh_box(bm, 3.12, 0.015, 0.66, center=(0, -2.095, 3.12), mat_idx=I_SIGN)
    sfaces = list({f for v in sv for f in v.link_faces})
    ak.bmesh_set_uv_planar(bm, sfaces, u_axis='X', v_axis='Z', uv_name="UV_Source", flip_u=False)

    # 5. Inside Shop: Wooden Counter & Empty Wall Shelves
    # Front-left wooden counter (x: -1.45..+0.85, y: -0.75, z: 0.18..1.05)
    ak.bmesh_box(bm, 2.30, 0.62, 0.86, center=(-0.30, -0.70, z_floor + 0.43), mat_idx=I_WOOD)
    ak.bmesh_box(bm, 2.38, 0.70, 0.05, center=(-0.30, -0.70, z_floor + 0.88), mat_idx=I_WOOD)
    # Back wall empty shelf rack (3.4m wide, 4 shelves)
    for sx in (-1.65, -0.55, 0.55, 1.65):
        ak.bmesh_box(bm, 0.05, 0.38, 2.10, center=(sx, hy - wt - 0.20, z_floor + 1.05), mat_idx=I_WOOD)
    for sz in (0.65, 1.15, 1.65, 2.15):
        ak.bmesh_box(bm, 3.36, 0.36, 0.04, center=(0, hy - wt - 0.20, sz), mat_idx=I_WOOD)
    # Side wall small shelf
    for sz in (0.85, 1.35, 1.85):
        ak.bmesh_box(bm, 0.34, 1.80, 0.04, center=(-hx + wt + 0.18, 0.45, sz), mat_idx=I_WOOD)

    # 6. Two Plastic Chairs Outside on Veranda
    _plastic_chair(bm, (-1.65, -2.52, z_floor * 0.7), math.radians(-22), I_CHAIR)
    _plastic_chair(bm, (1.58, -2.48, z_floor * 0.7), math.radians(32), I_CHAIR)

    shop_obj = ak.create_obj("shop_roadside", bm, mats=mats, sharp_deg=42.0)

    # 7. Separate Rolling Metal Shutter (`shutter`) half-open!
    bm_s = bmesh.new()
    # Shutter sits at y = -hy + 0.02, spanning x in [-1.68, +1.68], half-open z in [1.32, 2.46]
    def shut_y(u, v, vx, vy):
        return 0.015 * math.sin(v * math.pi * 14.0)
    ak.bmesh_grid_sheet(bm_s, nx=4, ny=20, sx=3.34, sy=1.14, z_fn=shut_y,
                        center=(0, 0, -0.57), rot=(math.radians(90), 0, 0),
                        mat_idx=I_SHUT, thickness=0.014)
    # Bottom T-bar handle rail on shutter
    ak.bmesh_box(bm_s, 3.36, 0.05, 0.05, center=(0, 0, -1.14), mat_idx=I_TIN)

    shutter_obj = ak.create_obj("shutter", bm_s, mats=mats, parent=shop_obj,
                                location=(0, -hy + 0.02, 2.46), sharp_deg=42.0)

    ak.finalize_and_place(shop_obj, children=[shutter_obj])
    objs = [shop_obj, shutter_obj]
    ak.unwrap_and_bake(objs, "shop_roadside", tex_size=1024)
    ak.export_and_qa(objs, "shop_roadside.glb", budget_tris=9000, qa_views=True)


if __name__ == "__main__":
    build()
