# Farm Survive — Progress

Single-file 3D browser game: `index.html` (three.js 0.160 from CDN, needs internet).
Open `index.html` in Chrome. Dev shortcut: `index.html#skip` skips the title and intro.

## Done
- [x] 3D first-person view (pointer lock) + drone top view (V) with red rings on zombies
- [x] Rohan on a big farm, light semi-realistic art style, procedural ground, lake, trees, crops
- [x] Zombies are blind: they go only to sounds (sound rings show how far a sound carried), never chase the player, and give up after about 25 s
- [x] Walking is silent; sprinting, chopping, hammering, guns, the generator and the car alarm make noise
- [x] Open world: 10 searchable houses (water, food, medkit, ammo), the lake, well + generator, crop field
- [x] Hunger, thirst, day/night clock, flashlight at night, sleep at your house door
- [x] Axe: chop trees for wood (4 hits = 3 wood)
- [x] Build mode (B): fences on a grid; zombies can't break or climb them, the player can climb over
- [x] Slow story with on-screen tips, 3 chapters (The Quiet → The Radio → Dawn), checkpoint saves
- [x] No dog; all names, dialogue and assets are original and drawn in code

## Done 2026-12-17
- [x] Crafting + base: in build mode press R (or the mouse wheel) to pick a piece:
  - Fence: 2 wood
  - Wall: 4 wood + 1 scrap. Nobody can climb it.
  - Spike trap: 2 wood + 1 scrap. Hurts zombies, lasts 10 hits.
  - Rain barrel: 3 wood + 2 scrap. Fills with water, faster in rain.
  - Campfire: 3 wood. Gives light and heals you if you're fed. Up to 3.
- [x] Scrap is a new resource. Search houses for 1-3, or strip the 2 abandoned cars for 4 each (noisy).
- [x] Graphics + feel:
  - Camera shake on hits, chops, gunshots and bites
  - Wood chips, leaves and blood particles
  - Zombies fall over when they die
  - Rain weather: darker sky, rain sound, and every sound carries 40% less
- [x] Godot export: press F9 in the game to download 17 models as .gltf files:
  - Characters: rohan, zombie
  - Buildings: house, house_ruined, barn, pickup_truck
  - Build pieces: fence, wall, spike_trap, rain_barrel, campfire
  - Nature: tree, rock, crop
  - Gear: axe, rifle, drone

## Using the models in Godot 4
1. In the game, press F9. If Chrome asks about downloading multiple files, click Allow.
2. Copy the .gltf files into your Godot project folder (for example `res://models/`). Godot imports them on its own.
3. Drag a model into a scene, or right-click it and choose New Inherited Scene to edit it.
4. Sizes are in meters (Rohan is about 1.9 m tall). Each model stands on y=0, centred at the origin.
5. Not exported: the ground and water (they use custom shaders), the sky and lights, and the animations (in the game, arms and legs are moved by code; in Godot, use an AnimationPlayer on the limb nodes).

## Godot port (paused 2026-12-17, continue at home)
Godot on this PC: `C:\Users\orcas\Downloads\Godot_v4.7.1-stable_win64.exe` (plain build, not mono; use GDScript).

Done:
- [x] All 17 models are already in `godot/models/*.gltf` (no need to press F9)
- [x] Rohan and zombie limbs are named nodes: legL, legR, armL, armR (rotate .x to walk)
- [x] `index.html` only changed by one line (limb names); the web game is otherwise the same

To do, in order:
1. [ ] `godot/project.godot` + `main.tscn` (Node3D, Camera3D, DirectionalLight3D, WorldEnvironment with fog)
2. [ ] Ground (420 m plane, grass/road shader), lake (centre 85,70, radius ~28), roads along x=0 and z=0
3. [ ] World: place houses, barn, trucks, trees, rocks, crops from the models. Positions are in `index.html` (`HOUSES`, `buildHouse(12, 8…)`, `buildBarn(18, -22…)`, tree loop)
4. [ ] Player: first person, mouse look, WASD, sprint (Shift), crouch (C). Same box-collision idea as `collide()` (fences block zombies only, walls block both)
5. [ ] Zombies: idle wander / walk to the last sound / give up after 25 s; bite when within 1.2 m
6. [ ] Sound → hearing: `emitSound(x, z, radius)`, radius drops 40% in rain
7. [ ] Axe chop, build mode (fence grid every 4 m, 12 gaps), crafting pieces, scavenging houses
8. [ ] HUD: health/hunger/thirst bars, inventory, objective, interact prompt
9. [ ] Story: port the 15 `STEPS` (dialogue + objectives) and checkpoints
10. [ ] Drone view (V), day/night, rain, sound effects

Port note: three.js and Godot both use Y-up with the same axes. Player forward in the web game is (sin a, cos a), so the Godot camera yaw is `a + PI`.

## Ideas / later
- More story: new survivors, side quests, a second ending
- More zombie types (runner, heavy, screamer)
- Save game to localStorage
- Sound effects from real audio files instead of synthesised ones

## Testing notes
- Headless test: copy `index.html` and patch `locked = () => true`, then step `update(.05)` by hand (rAF doesn't run under virtual time).
- Not yet tested: a full playthrough with real mouse and keyboard, and speed on a real GPU.
- Not yet tested: opening the `godot/models` files in real Godot; the web game after the limb-name change.
- Models were written to disk with headless Chrome `--dump-dom` (each export placed in the page as base64, then decoded).
