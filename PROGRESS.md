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

## Godot port (done 2026-12-18)
Godot on the home PC: `C:\Users\Asus\Downloads\Godot_v4.7-stable_win64.exe\` (plain build, GDScript).
Open `godot/project.godot` in Godot 4.7 and press F5. The whole game is ported: all 15 story steps, 3 chapters, ending.

Files:
- `godot/project.godot`, `godot/main.tscn` (Main + WorldEnvironment with depth fog + Sun + Camera3D)
- `godot/scripts/world.gd`: ground + lake shaders, farm, houses, barns, trucks, fences/gaps, trees/rocks/grass (MultiMesh), colliders (8 m grid), story props
- `godot/scripts/main.gd`: player, zombies (hearing only), sound rings, build mode + pieces, chopping, rifle, interactables, story, drone, day/night, rain, particles, camera shake, checkpoints, death/ending
- `godot/scripts/hud.gd`: HUD, compass, objective arrow, dialogue, chapter cards, title/death/end screens
- `godot/scripts/synth.gd`: synthesised sound (noise + tone sweeps, wind, rain, generator hum), no audio files

Run options (after `--`): `skip` skips the title and intro. `autotest` plays the whole story headless and prints PASS/FAIL (50 checks, all pass):
`Godot_v4.7-stable_win64_console.exe --headless --path godot -- autotest`
`shot=<file.png>` (+ `drone`, `night`, `rain`, `build`, `patel`) plays 150 frames and saves a screenshot. This opens a window.

Skipping the story: the intro has a "Skip intro" button (or Space / Enter / click anywhere). In game, Enter skips the current dialogue line.

Differences from the web game:
- Random numbers use Godot's RNG, so tree, loot and zombie positions are not the same as in the web game (still fixed each run)
- Houses use the exported models scaled to 8x7; the small Patel barn is the big barn scaled down
- Emoji in the HUD were replaced with words (Godot's default font has no emoji)
- Esc frees the mouse; click to grab it again
- Keys are read by physical position, so WASD works with any Windows keyboard layout. Arrow keys also move.
- Rohan starts facing north-west (toward the barn), not into the house wall

Not tested yet: a full playthrough with real mouse and keyboard, and the sound (the headless test has no audio device).
Lighting was checked from screenshots (day, drone, rain, night, Patel farm); night lighting was tuned once more after the last night screenshot and has not been looked at since.

## Done 2026-12-18: realistic look, reels, crafting, save, web build
- Semi-realistic look: CC0 photo textures from Poly Haven in `godot/textures/` (grass, soil, dirt road, sand, bark, planks, siding, roof tiles, rock)
  - Ground shader blends grass / dirt patches / roads / lake shore with anti-tiling and distance fade
  - Lit water with moving ripples, sky reflections and shore foam
  - Procedural sky (day/night/rain), sky lighting, SSAO, a little glow
  - Grass and crops sway in the wind; crops are leafy plants; tree canopies are lumpy with ragged leafy edges
  - House, barn and fence models get the photo textures automatically (world.gd `_upgrade`); truck paint is glossy
- Reel mode (`scripts/reel.gd`): scripted 9:16 shots with big captions. `godot/render_reels.bat` renders `reels/story.mp4` (~34 s) and `reels/pov.mp4` (~16 s) with Godot's Movie Maker (1080x1920, 30 fps, game audio, loudness normalised) and ffmpeg
  - The window opens tiny and off screen while rendering (`reel_override.cfg` is copied to `override.cfg` only during the render)
- Item crafting (Tab, then 1-5): lure bottle, rifle rounds x3, herbal bandage, hot meal (at a campfire), sharp axe
  - T throws a lure bottle: where it lands, a clink is heard 20 m around and pulls zombies there
- Save game: autosave at each chapter, on sleep and every 90 s; K saves; L on the title screen continues. Saves inventory, story step, time, built fences/pieces, felled trees, harvested crops, searched houses, pickups, stripped cars
- Web build: `web/` folder and `farm_survive_web.zip` (upload this to itch.io as an HTML game, see the zip size in the latest report). Re-export: `Godot_console.exe --headless --path godot --export-release "Web" ../web/index.html`. Not yet tested in a real browser.
- `export_presets.cfg` has the "Web" preset (no threads, so it runs on itch.io without special headers). Web audio uses Stream playback so the synth works

## Done 2026-12-18 (later): scanned 3D models (towards a Road to Vostok look)
- 30 CC0 photo-scanned models from Poly Haven in `godot/assets/` (credits in `assets/CREDITS.txt`), reduced in headless Blender 5.3 (e.g. a tree from 2 million to 33 thousand triangles)
  - Trees: every tree is now a real scanned tree (two broadleaf kinds); dead trees are the same trees without leaves. Felled trees topple away from you and leave a scanned stump
  - Ground: scanned grass clumps, ferns at the foot of trees, weeds, small shrubs, bushes, fallen logs, twigs, mossy rocks. Plants are drawn in 32 m chunks only near the camera
  - Props: generator, jerry cans, crates, barrels, propane tank, covered car, medkit/ammo pickups, stone ring around campfires
  - First-person axe and rifle are the scanned models
- Muted colour grade (less saturation, more contrast), paler sky, fog starts further away, SSIL bounce light, soft sun shadows
- World helpers: `scan()` loads a model and fixes leaf materials, `scan_mesh()`, `bare()`, `_scatter()` in world.gd. Screenshots can stand anywhere: `shot=file.png at=x,z,angle[,pitch]`
- Still simple: the people (Rohan, zombies) and the pickup trucks/houses are the old models

## Done 2026-12-18 (post-apocalyptic world, step 1)
- Terrain: the ground is now a 1.8 km mesh (`world.gd` `terrain_h`, `_terrain_mesh`). The valley (radius 195 m) stays flat at y = 0, so nothing in the game changed; outside it wooded hills rise up to ~80 m, and the roads run out into them
  - Near slopes have ~900 scanned trees (`_hill_forest`); the far hills are painted as dense dark woods by the ground shader (cheap)
  - The player can't go past 200 m ("Too far from home. The hills are full of them.")
- Mood: hazy grey-green overcast day instead of bright blue sky, weaker sun and stronger soft ambient light, long haze, drier olive grass
- `shot=` prints fps / draw calls / primitives. The thickest grove is ~11 M primitives at ~48 fps (desktop); the open farm ~3-5 M at ~70 fps
- `MODEL_PROMPTS.md`: prompts for making the missing models (cars, village houses, things inside houses, road debris, decals, characters) with Antigravity; finished files go in `godot/assets/new/`
- Next: abandoned props (waiting for those models), sounds and atmosphere (wind, crows, distant screams, radio), player controls

## Done 2026-12-18 night: Antigravity models, people, scavenging, feel
- 60 models + 8 decals made in Antigravity/Blender are in `godot/assets/new/` (scripts in `blender_scripts/`)
  - Village houses replace the old loot houses (damaged / intact). Wrecks on the roads (hatchbacks, burnt bus, motorbike, bicycle, pickup, tractor), an army checkpoint on the south road (sandbags, barricades, barbed wire), a roadside dhaba, a water tower, a hand pump, haystacks, leaning electric poles, bent road signs
  - Junk outside every house (charpai, chairs, clothes, pots, sacks, trash, bricks...), graffiti ("ZINDA HAIN", "GONE TO LAKE") and blood decals on the walls (decals only show in the desktop renderer)
- People: Rohan and the zombies (male / female villager) are the rigged models. Their movement is baked clips in `godot/anim/human.tres`, made by `tools/make_anims.gd` (run it again after changing a clip): zombie walk/idle/attack/death, Rohan idle/walk/run/crouch/chop. The game only picks the clip (`World.Human.act()` / `once()`)
- Scavenging: Hold E to search glove boxes of wrecks, the army checkpoint, the dhaba counter, a jerry can, and the bags/trunks/first-aid kits outside houses (`World.stash`). Dead zombies stay on the ground for 4 minutes and can be searched (cloth, sometimes scrap/food/water/rounds/a medkit)
- New material: cloth. New recipes (Tab, keys 6 and 7): cloth bandage (2 cloth), rifle silencer (4 scrap + 3 cloth: shots heard 30 m instead of 70 m)
- Survival: stamina bar. Sprinting burns it; at zero you're winded (can't sprint until 30, you hear yourself panting)
- Feel: smoothed movement (you speed up and slow down), smooth crouch, head bob scaled by speed, a slight camera lean when strafing
- Sound: zombie groans are stereo (you hear which side they're on); footsteps crunch on the road and are soft on grass; crows by day, crickets at night, a dog or a far scream now and then
- Speed: tree models halved again (19k / 25k triangles); thickest grove ~7 M primitives at ~59 fps, farm ~4.7 M at ~72 fps (desktop). The terrain is baked to `godot/baked/terrain.res` by `tools/bake_world.gd`
- Screenshots: `shot=file.png at=x,z,angle[,pitch]` plus `zombies` (three walking past) and `corpse` (one drops dead in front of you)
- Self-test: all checks pass, including searching a body, the checkpoint, crafting the silencer, and saving/loading searched places and the silencer
- House interiors (2026-12-18): all 9 village houses can be walked into (`World._interior`). Dark room, one flickering greenish tube light, one dead one, a red/green drinks cooler, checkered worn floor, half-looted racks, papers, furniture. The roadside shack is a shop with a counter. Loot is at the racks inside, not at the door. Zombies can't bite through walls. Self-test: 50 checks. Home and Patel houses are still closed
- Outside look (2026-12-18), matching the rooms: heavy grey-green overcast, washed-out colours, closer fog, wet mud and puddles, 8 flickering solar street tubes on the roads, red/green neon at the dhaba, papers and cans around houses and wrecks (`World._outside_mood`, colours at the top of `main.gd`). Nights are a bit more readable and the flashlight is stronger
- `autotest`, `shot=` and `reel` now use their own save file (`test_save.json`), never the player's
- Not done: the browser build was not re-exported (it will be big, ~200 MB, until textures are made smaller for web); no real recorded sounds yet (the Kenney download needs a browser)

## Done 2026-12-18 (story chapters 3-5, drone bomb)
- Names: the old farmhand is now Baldev (was Mohan; the old web `index.html` still says Mohan). New character Zoya, radio operator at the army checkpoint
- Story: chapter 3 The Voice (2 AM, three diary pages: roadside shack, Gill house, lake house), chapter 4 The Checkpoint (clear a crowd of 12, meet Zoya), chapter 5 Dawn with two endings: board the helicopter alone, or switch on the siren in the yard and stay so Zoya gets out
- Step numbers are stored in saves: new steps are 15-22 at the end of `STEPS`, and `go()` jumps 11 -> 15 ... 21 -> 12 -> 13 -> 14 (-> 22)
- Drone bomb (Tab, 8): 2 scrap + 2 cloth. One per flight, click in drone view drops it: kills within 4 m, heard 40 m. T in drone view drops a lure bottle
- Zoya uses the female villager body with her own texture `assets/new/zoya_bc.png` (recoloured: living skin, blue kurta, no blood)
- `shot=` also takes `step=N` and `ending`. `autotest`: 71 checks

## Done 2026-12-18 (cel-shaded look)
- The smooth cel-shading trial is now the real look: two-step light, ink outlines, painted surfaces, pale warm sky, dry golden grass (`scripts/cel.gd`, plus colours in `main.gd` / `world.gd`)
- Colours stay as they are (decided 2026-12-18); only the daytime haze was thinned: fog now runs 90-520 m instead of 40-310 m (`set_time` in `main.gd`), so the hills show. Night fog is unchanged
- First person is crisper: the paint brush keeps edges sharp and only smooths the ground (`clear` in `cel.gd`, 1 for Rohan, 0 for the drone, whose look is unchanged); daytime haze gathers on the hills (`fog_depth_curve`)
- Modelled hand on the axe, heavier axe swing, hand-drawn sound rings, Kalam handwriting font (`fonts/`)
- Quiet HUD: bars, tips and the objective fade out when they don't matter; Tab shows everything
- `shot=` also takes `ring` and `swing`

## Done 2026-12-18 (axe swing, searching houses)
- [x] The axe swings in a diagonal arc from over the right shoulder and bites, instead of going up and down
- [x] Whole houses can be searched by moving the furniture; things are hidden behind and under it

## Done 2026-12-18 (art upgrade, merged into `main`)
The old look is commit `73d7c51`.
- [x] Painted sky: clouds, orange-pink dusk, blue night with moon and stars. Low warm sun, long shadows
- [x] Leaves and crops are lit from both sides (they were almost black); trees differ in colour and build
- [x] Ploughed fields, trodden paths, greener hollows, grass tufts
- [x] Pale farmhouse with a red-orange roof; windows and porch lamp glow at night; old tractor, water tower, one huge tree
- [x] Lantern on the table in searchable houses; browner hand; a faint light keeps tools readable in the dark; thinner outlines
- [x] Drone: less blown out, no white blot from the diary lamp
- Cost: about 48 fps against 51 (GTX 1650, 720p). `shot=` now prints the GPU time and takes `hour=N`
- Not touched: the HUD from the reference picture, zombie models, the web build

## To do: detailing (list made 2026-12-18 from the reference picture)
Done:
- [x] 1. Trees: full and leafy instead of mostly bare, a few orange. `fuller()` in world.gd adds a second, turned copy of each canopy; fewer bare trees (same R draws, so nothing else moves); the leaf shader makes some whole trees and some clumps orange
- [x] 2. Rohan's house outside: `_home()` in world.gd builds it in place of the old box model. PLASTER shader (limewash, damp, peeling patches showing brick), tiled roof with holes and fallen tiles, 6 windows with frames, iron grilles and green shutters, painted door with padlock, porch with a tin roof, charpai, chair, matka, sacks and bicycle
- [x] 3. Hand: thinner fingers with knuckles, pale nails, a two-piece thumb, a red thread on the wrist, a rolled cuff and a shirt sleeve (main.gd `_make_visuals`)
- [x] 4. Zombies: `tools/dirty_zombies.py` makes `*_dirty_bc.png` (grey-olive skin, mud, blood running down); zombies use it, Zoya keeps her clean texture
- [x] 8. Vehicles: `_wreck()` in world.gd gives every scanned car, the bus and the tractor the WRECK shader (rust patches and streaks, dust rising from the wheels) and the GLASS shader (crazed cracks round an impact, some with a hole). The three story pickups are now the scanned pickup, repainted through the `paint` instance uniform (same places and colliders; Patel's truck has two headlight boxes on `truck_light_mat`, so the car alarm still flashes). `models/pickup_truck.gltf` stays for the autotest
- [x] 5. Ground (part): tyre tread in the road ruts and dry leaves in the grass, drawn in the ground shader only within ~28 m. Pebbles were tried and dropped (cost 1 fps)
- [x] 7. Abandoned farm (part): washing line with faded clothes beside Rohan's house (one blown down) and a hand-painted "GAON MAT JAANA / KHATRA !" board leant on the front wall
  FPS bench (GTX 1650, 1280x720, one game at a time, before → after): house 40/39 → 40/39, road 37/37 → 37/36, forest 33/34 → 33/33, farm 40/40 → 39/40 (within ±1 noise)

Done:
- [x] 12. HUD: round compass with the objective marked on its rim (north up in the drone view), short objective that stays on screen (details and tip below it fade after 30 s), health / water / food bars with icons (stamina only while it is used), craft menu clear of the other text. Picture of everything at once: `shot=... craft`

Not started:
- [ ] 6. Crops: veins, different sizes, some wilted
- [ ] 7. Abandoned farm, rest: broken fence, more scattered things
- [ ] 5. Ground, rest: stones
- [ ] 9. Indoors: old TV, calendar, photos, curtains, light through the windows
- [ ] 10. Night: moonlight on the wet road, red or warm light in a few far houses
- [ ] 11. Air: dust, drifting leaves, morning mist
- [ ] 13. The yellow objective beam: a small marker instead
- [ ] 14. Drone view: house, fields and paths easier to read from above

## To do: scavenging (plan made 2026-12-18, two Claude sessions)
Ideas from As One We Survive, The Long Dark and Rooted; original content only. The loop: search quietly → choose by weight →
force things open (loud) → carry a heavy bag home → workbench → a new tool opens new places.
Zombies stay blind and only follow sounds. Nothing the story needs may be locked or too heavy, and old saves must still load.

Branches: `scavenge` = shared base. A works on `scavenge-a` (own worktree), B on `scavenge-b` (main folder). Commit there; neither merges into the other.

Part A (searching and carrying):
- [x] A1. Slow search: after opening something, things turn up one at a time (0.7 s each); walk away or Q and the rest stays
- [x] A2. Choose: small list, E takes one, R takes all, Q closes; the game keeps running
- [x] A3. Weight: fine to 20 kg, slower above, nothing more above 30 kg. Story items weigh nothing
- [x] A4. Chest at Rohan's house; building and crafting on the farm use it too

Then, also by A, after A1-A4:
- [x] A5. Crowbar (key 3), leaning by the Sharma house door. Quicker than the axe, shoves zombies further, cannot chop trees. Opens locked cupboards and car boots (better loot) with a loud crack
- [x] A6. Salvage (hold E 4 s on something searched and empty): break emptied furniture and wrecks for wood and scrap; takes time, makes noise
- [ ] A7. Two new tools made at the workbench, each with a real use (hacksaw, bigger bag)
  - bigger bag done: craft item 9 at the workbench (6 cloth + 2 scrap), once; bag_kg 20 -> 30. Hacksaw still to do
- [ ] A8. More weapons (there are three now: axe, rifle, crowbar); the user picks which
- [x] A9. Real models instead of shapes built in code: crowbar, helicopter, silo, coop, well, cooler, lantern, siren, shop counter, racks, tube lights, flare, washing line (Rohan's house stays built in code: `rohan_house.glb` was plainer)

Part B (one small job, that account has little usage left):
- [x] B1. Workbench: a build piece. Sharp axe and silencer are made only beside it, everything else anywhere
- [x] B3. Crafting shed beside the house: built as a work corner on the barn front (planks, scrap, rope, warm lamp); E fixes the broken workbench for 4 wood + 2 scrap

Who touches what:
- B touches only, in main.gd: `PIECES`, `CRAFT`, `can_craft()`, `craft()`, `place_struct()`, a new `near_bench()` beside `near_fire()`, the craft text in `hud_update()`, and the two crafting tests
- A owns everything else

Shared rules:
- Costs: always `have(k)`, `can_pay(cost)`, `pay(cost)`
- `give(L)` puts loot in the bag and returns its text. After A it takes only what can be carried and leaves the rest in `L`
- `W.stash` entry: `done` = opened, `loot` = what is still in it. `locked = true` hides it from searching; a separate "pry" interaction sets `locked = false`
- Salvage only what is `done` with empty `loot`
- New `W.stash` entries go at the very end: saves store their index. Do not use the shared `R` random generator for new things, it moves everything after it
- New player values must be saved and have a default when an old save lacks them

Later, once A and B have been played: safe houses, dangerous places that need a mask.

## Ideas / later
- More story: new survivors, side quests
- More zombie types (runner, heavy, screamer)
- Save game to localStorage
- Sound effects from real audio files instead of synthesised ones

## Testing notes
- Headless test: copy `index.html` and patch `locked = () => true`, then step `update(.05)` by hand (rAF doesn't run under virtual time).
- Not yet tested: a full playthrough with real mouse and keyboard, and speed on a real GPU.
- Godot imports all 17 `godot/models` files fine (4.7). Not yet tested: the web game after the limb-name change.
- Models were written to disk with headless Chrome `--dump-dom` (each export placed in the page as base64, then decoded).
