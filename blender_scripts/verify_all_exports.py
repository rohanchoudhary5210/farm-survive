import json
import os
import struct
import sys

OUT_DIR = r"c:\Users\Asus\Downloads\Farm survive\Farm survive\godot\assets\new"

BUDGETS = {
    # Vehicles (6)
    "car_hatchback_rusted.glb": (9000, ["door_driver"]),
    "pickup_truck_abandoned.glb": (12000, ["door_left", "door_right"]),
    "tractor_old.glb": (12000, []),
    "bus_burnt.glb": (15000, []),
    "motorbike_fallen.glb": (6000, []),
    "bicycle_old.glb": (4000, []),
    # Buildings (6)
    "house_village_01.glb": (8000, ["door_front"]),
    "house_village_02_damaged.glb": (9000, []),
    "shop_roadside.glb": (9000, ["shutter"]),
    "barn_wooden_old.glb": (10000, ["door_barn"]),
    "water_tower_rusty.glb": (6000, []),
    "police_checkpost_abandoned.glb": (8000, []),
    # Household Props (19)
    "bed_charpai.glb": (1500, []),
    "bed_metal_mattress.glb": (3000, []),
    "almirah_steel.glb": (2000, ["door_almirah"]),
    "table_wooden_kitchen.glb": (1000, []),
    "chair_plastic_white.glb": (1500, []),
    "chair_wooden.glb": (1000, []),
    "stove_gas_two_burner.glb": (2000, []),
    "gas_cylinder_red.glb": (1500, []),
    "matka_clay_pot.glb": (800, []),
    "steel_utensils_set.glb": (4000, ["pressure_cooker", "pot_large", "pot_small", "bucket_steel", "plates_stack"]),
    "tv_crt_old.glb": (1200, []),
    "ceiling_fan.glb": (1500, []),
    "trunk_metal_box.glb": (1200, ["lid"]),
    "sack_grain.glb": (1000, []),
    "mattress_rolled.glb": (1000, []),
    "clothes_pile.glb": (1500, []),
    "shoes_pair.glb": (600, []),
    "photo_frame_wall.glb": (200, []),
    "calendar_wall.glb": (200, []),
    # Survivor Supplies (13)
    "water_bottle_plastic.glb": (400, []),
    "food_tin_can.glb": (300, []),
    "biscuit_packet.glb": (200, []),
    "rice_bag_small.glb": (500, []),
    "first_aid_kit.glb": (800, []),
    "torch_flashlight.glb": (600, []),
    "radio_transistor.glb": (1000, []),
    "backpack_worn.glb": (2000, []),
    "notebook_diary.glb": (300, []),
    "rope_coil.glb": (800, []),
    "scrap_metal_pile.glb": (2000, []),
    "plank_stack.glb": (600, []),
    "jerry_can_plastic.glb": (1000, []),
    # Roads & Abandoned World (13)
    "barricade_wooden.glb": (1200, []),
    "sandbag_wall.glb": (3000, []),
    "tyre_pile.glb": (2500, []),
    "electric_pole_leaning.glb": (1500, []),
    "road_sign_bent.glb": (600, []),
    "trash_pile.glb": (3000, []),
    "debris_bricks.glb": (2500, []),
    "fence_barbed_wire.glb": (1500, []),
    "fence_wooden_broken.glb": (1200, []),
    "hand_pump_rusty.glb": (1500, []),
    "well_brick.glb": (3000, []),
    "haystack.glb": (2000, []),
    "campfire_old.glb": (1500, []),
    # Characters (3)
    "zombie_villager_male.glb": (15000, ["mixamorig:Hips", "mixamorig:Head", "mixamorig:LeftHand", "mixamorig:RightFoot"]),
    "zombie_villager_female.glb": (15000, ["mixamorig:Hips", "mixamorig:Head", "mixamorig:LeftHand", "mixamorig:RightFoot"]),
    "survivor_rohan.glb": (15000, ["mixamorig:Hips", "mixamorig:Head", "mixamorig:LeftHand", "mixamorig:RightFoot"]),
}

DECALS = [
    "blood_decal_01.png", "blood_decal_02.png", "blood_decal_03.png", "blood_decal_04.png",
    "graffiti_decal_01.png", "graffiti_decal_02.png", "graffiti_decal_03.png", "graffiti_decal_04.png",
]


def inspect_glb(path):
    with open(path, "rb") as f:
        data = f.read()
    magic, ver, length = struct.unpack("<III", data[:12])
    assert magic == 0x46546C67, f"Invalid GLB magic in {path}"
    clen, ctype = struct.unpack("<II", data[12:20])
    j = json.loads(data[20:20 + clen].decode("utf-8"))

    accessors = j.get("accessors", [])
    tris = 0
    for mesh in j.get("meshes", []):
        for prim in mesh.get("primitives", []):
            if "indices" in prim:
                tris += accessors[prim["indices"]]["count"] // 3
            else:
                pos_idx = prim["attributes"]["POSITION"]
                tris += accessors[pos_idx]["count"] // 3

    node_names = [n.get("name", "") for n in j.get("nodes", [])]
    mimes = [im.get("mimeType", "") for im in j.get("images", [])]
    has_cams = len(j.get("cameras", [])) > 0
    has_lights = "KHR_lights_punctual" in j.get("extensions", {})

    # Y-up bounding box across mesh nodes (positions min/max)
    ymins, ymaxs = [], []
    for m in j.get("meshes", []):
        for prim in m.get("primitives", []):
            acc = accessors[prim["attributes"]["POSITION"]]
            if "min" in acc and "max" in acc:
                ymins.append(acc["min"][1])
                ymaxs.append(acc["max"][1])

    return {
        "tris": tris,
        "nodes": node_names,
        "mimes": mimes,
        "has_cams": has_cams,
        "has_lights": has_lights,
        "skins": len(j.get("skins", [])),
        "bytes": len(data),
    }


def main():
    failures = []
    total_bytes = 0
    print(f"Checking {len(BUDGETS)} GLB models and {len(DECALS)} decal PNGs in {OUT_DIR}...\n")

    for fname, (budget, req_nodes) in BUDGETS.items():
        p = os.path.join(OUT_DIR, fname)
        if not os.path.exists(p):
            failures.append(f"MISSING: {fname}")
            continue
        info = inspect_glb(p)
        total_bytes += info["bytes"]
        errs = []
        if info["tris"] > budget:
            errs.append(f"tris {info['tris']} > {budget}")
        if info["tris"] == 0:
            errs.append("0 triangles")
        if info["has_cams"]:
            errs.append("contains camera")
        if info["has_lights"]:
            errs.append("contains light")
        for rn in req_nodes:
            if rn not in info["nodes"]:
                errs.append(f"missing node '{rn}'")
        for mt in info["mimes"]:
            if mt != "image/jpeg":
                errs.append(f"non-JPEG texture {mt}")
        if fname.startswith(("zombie_", "survivor_")) and info["skins"] == 0:
            errs.append("missing skin/armature")

        status = "PASS" if not errs else "FAIL: " + ", ".join(errs)
        if errs:
            failures.append(f"{fname}: {status}")
        kb = info["bytes"] / 1024.0
        print(f"[{status[:4]}] {fname:32s} tris={info['tris']:5d}/{budget:5d}  {kb:6.1f} KB  imgs={len(info['mimes'])}  {'' if not errs else status}")

    print()
    for d in DECALS:
        p = os.path.join(OUT_DIR, d)
        if not os.path.exists(p):
            failures.append(f"MISSING DECAL: {d}")
        else:
            sz = os.path.getsize(p)
            total_bytes += sz
            print(f"[PASS] {d:32s} {sz/1024.0:6.1f} KB")

    print(f"\nTotal size: {total_bytes / (1024*1024):.2f} MB")
    if failures:
        print("\nFAILURES:")
        for fl in failures:
            print("  -", fl)
        sys.exit(1)
    else:
        print("\nALL 68 ASSETS PASSED VALIDATION!")


if __name__ == "__main__":
    main()
