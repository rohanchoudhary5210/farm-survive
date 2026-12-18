# Prompts for making 3D models (Antigravity)

Paste the **base prompt** once at the start, then one asset prompt at a time.
Put the finished files in `godot/assets/new/` and tell Claude; it will check them and put them in the game.

---

## Base prompt (paste first)

```
You are making 3D game models for a realistic post-apocalyptic zombie survival game
(Godot 4 engine, first-person, set in rural North India: farms, villages, a lake).
The world was abandoned about 3 weeks ago. Everything should look used, dusty,
weathered and a little broken, never clean or new. Style: photo-realistic, like
the game "Road to Vostok" or "DayZ". No cartoon look.

Make every model with a Python script for Blender 4.x or 5.x, run with
blender -b --python script.py. The script must build the mesh, the UVs and the
materials, and export the file itself.

Rules for every model:
- Export as .glb (glTF binary), textures embedded, Y-up (the Blender glTF exporter default).
- Real-world size in metres (1 Blender unit = 1 m). A car is about 4.2 m long, a door 2.1 m tall.
- Origin at the bottom centre of the object, object at the world origin, rotation and scale applied.
- The front of the object faces -Y in Blender (it becomes -Z, "forward", in Godot).
- PBR materials only (Principled BSDF): base colour, roughness, normal map; metallic only for bare metal.
- Textures 1024x1024 at most, JPEG for colour/normal/roughness. PNG only when alpha is needed.
- Texture with procedural Blender textures baked to image textures, or with CC0 textures from
  polyhaven.com / ambientcg.com (say which ones you used).
- Add wear: dirt in corners, rust on metal edges, faded paint, scratches, dust on top surfaces.
- Triangle budget is given per asset. Stay under it. Use bevels only where they show.
- One mesh object per model unless told otherwise. Separate parts that must move (doors,
  car doors) are separate objects named door_*, parented to the main object.
- No lights, no cameras, no ground plane in the file.
- File name: lowercase_with_underscores.glb, as given in the asset prompt.
After exporting, print the triangle count and the size (x, y, z) of each object.
```

---

## Vehicles

```
Make car_hatchback_rusted.glb: a small 5-door Indian hatchback (like a 2005 Maruti-style
city car, but no real brand names or logos). Abandoned: flat front tyre, one cracked
windscreen, driver door slightly open (separate object door_driver), faded white paint
with rust on wheel arches and door bottoms, dust on the roof and bonnet, dried leaves
on the windscreen base. Windows: dark, slightly see-through glass (alpha 0.6).
Simple interior visible through windows: seats, steering wheel, dashboard.
Size about 3.7 x 1.6 x 1.5 m. Budget 9,000 triangles.
```

```
Make pickup_truck_abandoned.glb: an old Indian farm pickup truck (open cargo bed),
no brand names. Faded dark green paint, rusty bumper, mud on the lower half, a
tarp and two sacks in the bed, one headlight broken. Separate objects door_left,
door_right. Size about 4.8 x 1.8 x 1.9 m. Budget 12,000 triangles.
```

```
Make tractor_old.glb: an old red farm tractor, big rear wheels, small front wheels,
exhaust pipe, peeling paint, rust, caked mud on tyres, a torn seat cushion.
Size about 3.4 x 1.8 x 2.4 m. Budget 12,000 triangles.
```

```
Make bus_burnt.glb: a burnt-out Indian state transport bus shell. Black and brown
scorched metal, no glass, melted seats inside, rust streaks, tyres gone (sitting on rims).
Size about 11 x 2.5 x 3.2 m. Budget 15,000 triangles.
```

```
Make motorbike_fallen.glb: a commuter motorbike lying on its side, scratched paint,
broken mirror, dusty. Size about 2.0 x 0.8 x 1.1 m (as if standing). Budget 6,000 triangles.
```

```
Make bicycle_old.glb: an old black Indian roadster bicycle with a carrier rack,
rusty chain, one flat tyre. Budget 4,000 triangles.
```

---

## Houses and buildings

```
Make house_village_01.glb: a one-storey North Indian village house, brick walls with
cracked and stained plaster (pale yellow), flat concrete roof with a low wall around it,
steel water tank on the roof, two windows with iron grills, one wooden door (separate
object door_front) on hinges at its left edge. The inside is one hollow room with
floor and inner walls (the player walks in). Doorway 1.0 m wide, 2.1 m tall.
Wall thickness 0.25 m. Size about 8 x 7 x 3.2 m. Budget 8,000 triangles.
Weathering: damp stains at the bottom of walls, plaster fallen off in patches showing
brick, black streaks under the roof edge.
```

```
Make house_village_02_damaged.glb: same style as house_village_01 but damaged: one
corner of the roof collapsed, rubble pile inside, burnt black marks above the window,
door missing. Budget 9,000 triangles.
```

```
Make shop_roadside.glb: a small roadside shop (dhaba / kirana store), rolling metal
shutter half open (separate object shutter), faded hand-painted sign board with
blank or made-up text (no real brands), plastic chairs outside, a wooden counter
inside with empty shelves. Size about 5 x 4 x 3.5 m. Budget 9,000 triangles.
```

```
Make barn_wooden_old.glb: a big old wooden barn with tin roof sheets, some sheets
missing or bent, big sliding door (separate object door_barn), hay on the floor
inside. Size about 12 x 10 x 7 m. Budget 10,000 triangles.
```

```
Make water_tower_rusty.glb: a village water tower: concrete or steel legs, round tank
on top, ladder, rust streaks. Height about 12 m. Budget 6,000 triangles.
```

```
Make police_checkpost_abandoned.glb: a small roadside police post booth with a
barrier pole (raised), sandbags in front, a torn tarp roof extension, papers on the
floor. Budget 8,000 triangles.
```

---

## Things inside houses

```
Make a set of household props, one .glb file each, all dusty and used:
- bed_charpai.glb: a woven rope cot (charpai), one rope broken and hanging. 1,500 tris.
- bed_metal_mattress.glb: a metal bed with a stained thin mattress and a crumpled sheet. 3,000 tris.
- almirah_steel.glb: a steel cupboard (Godrej-style but no logo), one door open
  (separate object door_almirah), dents, rust spots. 2,000 tris.
- table_wooden_kitchen.glb: a small wooden table with scratched top. 1,000 tris.
- chair_plastic_white.glb: a white plastic chair, dirty, one leg cracked. 1,500 tris.
- chair_wooden.glb: a wooden chair. 1,000 tris.
- stove_gas_two_burner.glb: a two-burner steel gas stove with a rubber pipe. 2,000 tris.
- gas_cylinder_red.glb: a red LPG cylinder (no brand text), scratched. 1,500 tris.
- matka_clay_pot.glb: a clay water pot, one chipped. 800 tris.
- steel_utensils_set.glb: plates, a pressure cooker, two pots, a bucket, together
  in one file but as separate objects. 4,000 tris total.
- tv_crt_old.glb: an old box TV, cracked screen. 1,200 tris.
- ceiling_fan.glb: a ceiling fan, one blade bent, dusty. 1,500 tris.
- trunk_metal_box.glb: an old metal storage trunk, lid closed (separate object lid). 1,200 tris.
- sack_grain.glb: a jute grain sack, half full, slumped. 1,000 tris.
- mattress_rolled.glb: a rolled thin mattress tied with rope. 1,000 tris.
- clothes_pile.glb: a pile of clothes on the floor. 1,500 tris.
- shoes_pair.glb: a pair of worn sandals. 600 tris.
- photo_frame_wall.glb: a framed family photo (made-up people, blurred), glass cracked. 200 tris.
- calendar_wall.glb: a paper wall calendar, page curled. 200 tris.
```

```
Make survivor supplies, one .glb each, realistic and used:
- water_bottle_plastic.glb (1 litre, half full, label torn, no real brand). 400 tris.
- food_tin_can.glb (dented can, faded made-up label). 300 tris.
- biscuit_packet.glb (torn wrapper, made-up brand). 200 tris.
- rice_bag_small.glb (5 kg cloth bag). 500 tris.
- first_aid_kit.glb (cloth pouch with a red cross). 800 tris.
- torch_flashlight.glb. 600 tris.
- radio_transistor.glb (old portable radio with antenna). 1,000 tris.
- backpack_worn.glb (school-style backpack, dirty). 2,000 tris.
- notebook_diary.glb (open diary with handwritten-looking scribbles, no readable text). 300 tris.
- rope_coil.glb. 800 tris.
- scrap_metal_pile.glb (sheets, pipes, nails). 2,000 tris.
- plank_stack.glb (5 wooden planks). 600 tris.
- jerry_can_plastic.glb (yellow, scratched). 1,000 tris.
```

---

## Roads and the abandoned world

```
Make one .glb each:
- barricade_wooden.glb: wooden road barricade with a torn cloth "STOP"-style sign
  (plain red, no words). 1,200 tris.
- sandbag_wall.glb: a 2 m curved wall of stacked sandbags, some torn. 3,000 tris.
- tyre_pile.glb: 5 old tyres stacked and fallen. 2,500 tris.
- electric_pole_leaning.glb: a concrete electric pole, leaning, with snapped wires
  hanging. 9 m tall. 1,500 tris.
- road_sign_bent.glb: a bent metal road sign on a pole, blank arrow, rusty. 600 tris.
- trash_pile.glb: plastic bags, bottles, paper and cloth in a heap. 3,000 tris.
- debris_bricks.glb: a pile of broken bricks and concrete chunks. 2,500 tris.
- fence_barbed_wire.glb: a 4 m section of barbed wire fence on wooden posts,
  one post leaning. 1,500 tris.
- fence_wooden_broken.glb: a 4 m wooden fence section with two boards missing. 1,200 tris.
- hand_pump_rusty.glb: an Indian village hand pump on a cement base. 1,500 tris.
- well_brick.glb: a round brick well with a pulley frame. 3,000 tris.
- haystack.glb: a round haystack, partly collapsed. 2,000 tris.
- campfire_old.glb: a burnt-out campfire ring with ash and charred logs. 1,500 tris.
- blood_decals.png set: 4 dried blood stain textures, 512x512 PNG with alpha (not a model).
- graffiti_decals.png set: 4 spray-painted wall messages in English and Hindi
  ("ZINDA HAIN", "DO NOT ENTER", "GONE TO LAKE", an arrow), 1024x512 PNG with alpha.
```

---

## Characters (only if Antigravity can make rigged characters)

```
Make zombie_villager_male.glb: a realistic human zombie, an Indian village man in
torn kurta-pyjama, grey skin, dark eyes, wounds and dried blood, dirt. Rigged with
a Mixamo-compatible humanoid skeleton (same bone names as Mixamo), T-pose,
1.72 m tall. Budget 15,000 triangles. Textures 2048 at most.
Also zombie_villager_female.glb (torn salwar suit) and survivor_rohan.glb
(young Indian man, jacket, jeans, backpack, alive and healthy).
```

If it can't rig them, download zombies and animations from mixamo.com instead
(walk, run, attack, idle, death, hit) as FBX for Godot, and give the files to Claude.
