extends Node3D
## Last Harvest — They Hunt By Sound. Godot 4 port of index.html.
## The dead are blind: zombies walk to the last sound they heard and never chase you.
## Run with `-- skip` to skip the title and intro, `-- autotest` to run the headless self-test.

const World := preload("res://scripts/world.gd")
const Hud := preload("res://scripts/hud.gd")
const Synth := preload("res://scripts/synth.gd")
const Reel := preload("res://scripts/reel.gd")

const PF := World.PF
const FLARE := World.FLARE
const HOME := World.HOME
const SHIRTS := [0x5d6382, 0x7a5848, 0x5a6e58, 0x8a7a5a, 0x6a3a3a, 0x8a8a8a]
const PIECES := [
	{id = "fence", name = "Fence", cost = {wood = 2}, h = 1.2, tip = "zombies can't pass, you can climb over"},
	{id = "wall", name = "Wall", cost = {wood = 4, scrap = 1}, h = 2.6, tip = "tall: nobody climbs it, not even you"},
	{id = "spikes", name = "Spike trap", cost = {wood = 2, scrap = 1}, h = 0.0, tip = "hurts zombies that walk over it (10 hits)"},
	{id = "barrel", name = "Rain barrel", cost = {wood = 3, scrap = 2}, h = 0.0, tip = "fills with water over time, faster in rain"},
	{id = "fire", name = "Campfire", cost = {wood = 3}, h = 0.0, tip = "light at night; heals you if not hungry/thirsty (max 3)"},
	{id = "bench", name = "Workbench", cost = {wood = 6, scrap = 3}, h = 0.0, tip = "make the sharp axe and silencer here"},
]
## Item crafting (Tab). "fire" = must stand next to one of your campfires.
const CRAFT := [
	{id = "lure", name = "Lure bottle", cost = {scrap = 1}, tip = "T throws it: a clink heard 20m away pulls them off you"},
	{id = "ammo", name = "Rifle rounds x3", cost = {scrap = 2}, tip = "for the rifle (2)"},
	{id = "bandage", name = "Herbal bandage", cost = {food = 2, water = 1}, tip = "counts as a medkit (Q heals 45)"},
	{id = "meal", name = "Hot meal", cost = {food = 1, wood = 1}, fire = true, tip = "cook at a campfire; G eats it first: +80 hunger, +15 health"},
	{id = "axe", name = "Sharp axe", cost = {scrap = 3, wood = 2}, bench = true, tip = "trees fall in 2 chops instead of 4 (once)"},
	{id = "cloth_bandage", name = "Cloth bandage", cost = {cloth = 2}, tip = "rags from bodies and bags; counts as a medkit"},
	{id = "silencer", name = "Rifle silencer", cost = {scrap = 4, cloth = 3}, bench = true, tip = "a pipe stuffed with rags: shots heard 30m instead of 70m (once)"},
	{id = "bomb", name = "Drone bomb", cost = {scrap = 2, cloth = 2}, tip = "the drone carries one per flight: click in drone view to drop it. Kills within 4m, heard 40m away"},
	{id = "bag", name = "Bigger bag", cost = {cloth = 6, scrap = 2}, bench = true, tip = "carry 10 kg more before it slows you (once)"},
]
# self-tests, screenshots and reels never touch the player's own save
var save_path := "user://test_save.json" if Array(OS.get_cmdline_user_args()).any(func(a): return a.contains("autotest") or a.begins_with("shot=") or a.begins_with("reel")) else "user://farm_survive_save.json"
const P_INT := ["ammo", "med", "weapon", "shots", "noises", "wood", "water", "food", "scrap", "lures", "meals", "cloth", "bombs"]
## What Rohan carries: [name, kg each]. Story items weigh nothing.
const ITEMS := {water = ["Water", 1.0], food = ["Food", 0.5], med = ["Medkit", 0.3], ammo = ["Rifle rounds", 0.03], scrap = ["Scrap", 0.8], cloth = ["Cloth", 0.2],
	wood = ["Wood", 1.0], lures = ["Lure bottle", 0.4], meals = ["Hot meal", 0.5], bombs = ["Drone bomb", 1.0]}
const OVER := 10.0   # kg above bag_kg he can still drag along, slower and slower
## What is left of furniture and wrecks when you break them up, by place: [name, what you get].
const SALVAGE := {"Behind the shelf": ["shelf", {scrap = 2}], "Under the shelf": ["shelf", {scrap = 2}], "Behind the almirah": ["almirah", {scrap = 3}],
	"Under the bed": ["bed", {wood = 2, cloth = 1}], "Under the table": ["table", {wood = 3}], "Under the counter": ["counter", {wood = 4}],
	"Behind the trunk": ["trunk", {scrap = 2}], "Behind the cooler": ["cooler", {scrap = 3}], "wreck": ["wreck", {scrap = 3}]}
const BREAK_T := 4.0   # seconds of hammering
const FIND_T := 0.7   # seconds to find one thing
const P_FLOAT := ["x", "z", "a", "hp", "hunger", "thirst", "stam"]
const CINE := [["Three days ago, the alert came."], ["Everyone drove to the shelter in town."], ["By midnight, the shelter went silent."], ["Rohan stayed on his farm."], ["He learned one rule, fast:"], ["THEY HUNT BY SOUND.", Color("ff4a3a")]]
const C_NIGHT := Color("26345a")    # blue moonlit haze
const C_DAY := Color("c4bda6")      # late-afternoon dust
const C_WARM := Color("d8835a")
const S_NIGHT := Color("8ea6ec")
const S_DAY := Color("ffe6c4")
const S_WARM := Color("ff9656")
const RAIN_GREY := Color("7d8690")

class Player:
	var x := 10.0
	var z := 16.0
	var a := PI
	var pitch := -0.1
	var hp := 100.0
	var ammo := 5
	var med := 1
	var weapon := 0
	var cd := 0.0
	var swing := 0.0
	var walk := 0.0
	var crouch := false
	var step_snd := 0.0
	var shots := 0
	var noises := 0
	var hunger := 70.0
	var thirst := 80.0
	var wood := 0
	var water := 0
	var food := 0
	var scrap := 0
	var build := false
	var piece := 0
	var lures := 0
	var meals := 0
	var sharp := false
	var cloth := 0
	var bombs := 0
	var silencer := false
	var crowbar := false
	var bag_kg := 20.0     # carried without slowing down
	var stam := 100.0     # sprinting burns it; walking gets it back
	var winded := false
	var vx := 0.0         # smoothed velocity: you speed up and slow down instead of snapping
	var vz := 0.0
	var eye := 1.62
	var roll := 0.0

class Zombie:
	var x := 0.0
	var z := 0.0
	var a := 0.0
	var hp := 2
	var state := "idle"
	var hx := 0.0
	var hz := 0.0
	var wx := 0.0
	var wz := 0.0
	var tx := 0.0
	var tz := 0.0
	var wait := 0.0
	var inv_t := 0.0
	var cd := 0.0
	var t := 0.0
	var groan_t := 5.0
	var hit_t := 0.0
	var spike_t := 0.0
	var baldev := false
	var horde := false    # one of the crowd around the checkpoint (chapter 4)
	var P: Dictionary
	var mark: MeshInstance3D

@onready var cam: Camera3D = $Camera3D
@onready var sun: DirectionalLight3D = $Sun
@onready var env: Environment = $WorldEnvironment.environment

var W: World
var hud: Hud
var sfx: Synth
var p := Player.new()
var mode := "title"
var step := 0
var cp := 0
var cp_save = null

# game state (S in the web version)
var zs: Array = []
var dead: Array = []
var rain := 0.0
var rain_on := false
var w_t := 150.0
var lines: Array = []
var line = null
var line_t := 0.0
var gap_t := 0.0
var step_t := 0.0
var gen_on := false
var gen_t := 0.0
var alarm := 0.0
var alarm_t := 0.0
var alarm_b := 0.0
var alarm_hi := false
var heli_t := 0.0
var flare_t := 0.0
var wave2 := false
var card := 0.0
var hold_t := 0.0
var hold_it = null      # what E is being held on
var scrape_t := 0.0
var heard_t := 0.0
var kills := 0
var hour := 8.0
var day := 1
var drone_t := 0.0
var shake_v := 0.0
var muzzle_t := 0.0
var rotor_t := 0.0
var buzz_t := 0.0
var ghost_spot = null
var drone_on := false
var drone_x := 0.0
var drone_z := 0.0
var drone_bat := 40.0
var zoya: Dictionary          # the voice on the radio, once you find her
var note: Node3D              # the diary page to find in the current house
var siren: Node3D
var drone_armed := false   # one bomb per flight, loaded at take-off
var structs: Array = []
var parts: Array = []
var rings: Array = []
var inter: Array = []
var mouse_down := false
var cine_t := 0.0
var clock_t := 0.0
var cam_pos := Vector3(10, 30, 25)
var capture_ms := 0

# visuals
var PH: Dictionary                 # Rohan's body, seen from the drone
var axe_m: Node3D
var bar_m: Node3D
var hold_done := false             # finished here: E has to be let go before breaking the same thing up
var vm: Node3D                     # first-person weapons
var axe: Node3D
var fist: Node3D
var forearm: Node3D
var sway := Vector2.ZERO
var last_look := Vector2.ZERO
var rifle: Node3D
var muzzle: OmniLight3D
var torch: SpotLight3D
var ghost: MeshInstance3D
var ghost_mat: StandardMaterial3D
var drone_g: Node3D
var props: Array = []
var p_mark: MeshInstance3D
var mark_mesh: TorusMesh
var z_mark_mat: StandardMaterial3D
var rain_fx: GPUParticles3D
var rain_mat: StandardMaterial3D
var part_mesh: BoxMesh
var sky_mat: ShaderMaterial
var note_lamp: Light3D

# testing
var testing := false
var test_keys := {}
var god := false
var edge_ms := -100000
var zspeed := 1.0     # reels slow the zombies down so shots read well
var craft_open := false
var chest := {}        # at the farmhouse: item -> how many
var panel = null       # the interactable whose contents are listed: something opened, or the chest
var pick := 0          # chosen row
var find_t := 0.0
var throws: Array = []        # lure bottles in the air
var built_fences: Array = []  # [cx, cz, horiz, wall] placed by the player, for the save
var save_t := 90.0
var reel = null          # reel mode director (reel.gd)
var shooting := false   # rendering screenshots/reels: never grab focus or the mouse

# ---------- setup ----------
func _ready() -> void:
	W = World.new()
	add_child(W)
	W.build()
	hud = Hud.new()
	add_child(hud)
	hud.skip_pressed.connect(func(): if mode == "cine": start_play())
	sfx = Synth.new()
	add_child(sfx)
	_make_visuals()
	cel = Cel.new()
	add_child(cel)
	cel.setup(cam)
	_make_inter()
	assert(day_k(12) == 1.0 and day_k(0) == 0.0 and day_k(6) == 0.5 and day_k(19) == 0.5, "day_k broken")
	assert(World.lake_d(World.LAKE.x, World.LAKE.y) < 0 and World.lake_d(0, 0) > 0, "lake_d broken")
	reset_world(0)
	lines.clear()
	card = 0
	hud.card.modulate.a = 0
	hud.show_title(has_save())
	var args := OS.get_cmdline_user_args()
	if "--autotest" in args or "autotest" in args:
		testing = true
		autotest.call_deferred()
	elif "--skip" in args or "skip" in args:
		start_play()
	for a in args:
		if a.begins_with("shot=") or a.begins_with("reel"):
			shooting = true
			get_window().unfocusable = true
	for a in args:   # reel=story / reel=pov: scripted shots for vertical videos
		if a.begins_with("reel="):
			reel = Reel.new(self, a.substr(5))
			add_child(reel)
			reel.start.call_deferred()
	for a in args:   # shot=<file.png>: play a few seconds, save a screenshot, quit (for checking visuals)
		if a.begins_with("shot="):
			_shot.call_deferred(a.substr(5), args)

func _shot(path: String, args: PackedStringArray) -> void:
	if mode == "title":
		start_play()
	card = 0
	hud.card.modulate.a = 0
	for a in args:   # step=N: jump to a story step
		if a.begins_with("step="):
			go(int(a.substr(5)))
			card = 0
			hud.card.modulate.a = 0
	if "night" in args:
		step = 6
		hour = 22.0
	for a in args:   # hour=N: any time of day
		if a.begins_with("hour="):
			hour = float(a.substr(5))
	if "patel" in args:
		p.x = -92; p.z = 12; p.a = -PI / 2.0 - 0.3
	if "facesun" in args:
		p.x = 0; p.z = 36
	if "rain" in args:
		rain_on = true
		rain = 1.0
	if "build" in args:
		p.build = true
		p.wood = 10
		p.x = 0; p.z = 36
	if "gate" in args:
		p.x = 0; p.z = 30; p.pitch = -0.05
	for a in args:   # at=x,z,angle[,pitch]: stand anywhere
		if a.begins_with("at="):
			var v := a.substr(3).split_floats(",")
			p.x = v[0]; p.z = v[1]; p.a = v[2]
			if v.size() > 3: p.pitch = v[3]
	if "drone" in args:
		set_drone(true)
	if "craft" in args:   # everything on the HUD at once, and two needs running out
		craft_open = true
		hud.craft_panel.visible = true
		p.stam = 60; p.thirst = 20; p.hp = 55; p.cloth = 2; p.lures = 1; p.sharp = true; p.silencer = true
	if "loot" in args or "chest" in args:   # the list on the screen
		p.wood = 12; p.scrap = 6; p.cloth = 3; p.water = 2; p.food = 1
		chest = {wood = 20, scrap = 5, food = 4}
		open_panel({kind = "chest", x = p.x, z = p.z, r = 2.0} if "chest" in args else {kind = "loot", x = p.x, z = p.z, r = 2.0, ref = {name = "backpack", done = true, loot = {water = 2, food = 1, med = 1, scrap = 2, cloth = 2}}})
	if "forced" in args:   # almirahs dragged out and pried open
		for s in W.stash.filter(func(q): return q.has("lock")):
			W.move_spot(s, 1.0)
			W.open_lock(s.lock)
	if "bar" in args:
		p.crowbar = true
		p.weapon = 2
	if "bench" in args:
		place_struct("bench", p.x + sin(p.a) * 2.5, p.z + cos(p.a) * 2.5)
	if "ending" in args:
		ending(true)
	if "corpse" in args:   # a zombie walks up and drops dead in front of you
		var cz := spawn_zombie(p.x + sin(p.a) * 3.0, p.z + cos(p.a) * 3.0)
		cz.a = p.a + PI
		for i in 60:
			await get_tree().process_frame
		cz.hp = 0
	if "zombies" in args:   # three zombies shambling past
		for k in 3:
			var zz := spawn_zombie(p.x + sin(p.a) * (4.0 + k * 1.5) + cos(p.a) * (k - 1) * 1.6, p.z + cos(p.a) * (4.0 + k * 1.5) - sin(p.a) * (k - 1) * 1.6, false, -1, Vector2(p.x + cos(p.a) * 40, p.z - sin(p.a) * 40))
	if "ring" in args:   # a bottle breaks in front of you
		for i in 110:
			await get_tree().process_frame
		emit_sound(p.x + sin(p.a) * 9.0, p.z + cos(p.a) * 9.0, 12)
	for i in (14 if "ring" in args else 150):
		await get_tree().process_frame
	if "swing" in args:   # the whole chop in one picture, 8 moments
		var sheet := Image.create(1280, 360, false, Image.FORMAT_RGB8)
		for i in 8:
			axe_bite = not "miss" in args
			set_process(false)
			swing_axe([0.0, 0.1, 0.18, 0.24, 0.27, 0.3, 0.38, 0.55][i])
			await get_tree().process_frame
			await RenderingServer.frame_post_draw
			var im := get_viewport().get_texture().get_image()
			im.convert(Image.FORMAT_RGB8)
			im.resize(320, 180)
			sheet.blit_rect(im, Rect2i(0, 0, 320, 180), Vector2i(i % 4 * 320, i / 4 * 180))
		sheet.save_png(path)
		get_tree().quit()
		return
	var vp := get_viewport().get_viewport_rid()   # what one frame costs the graphics card, whatever else the computer is doing
	RenderingServer.viewport_set_measure_render_time(vp, true)
	var ms := []
	for i in 60:
		await get_tree().process_frame
		ms.append(RenderingServer.viewport_get_measured_render_time_gpu(vp))
	ms.sort()
	print("GPU %.1f ms" % ms[30])
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	print("SHOT fps %d  draw calls %d  primitives %d" % [Engine.get_frames_per_second(), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)])
	get_viewport().get_texture().get_image().save_png(path)
	get_tree().quit()

func _make_visuals() -> void:
	PH = W.make_human(false)
	zoya = W.make_human(false, -1, true, "zombie_villager_female")
	# same body as the village zombies, with living skin and clean clothes
	for m: MeshInstance3D in zoya.g.find_children("*", "MeshInstance3D", true, false):
		for i in m.mesh.get_surface_count():
			var mat: StandardMaterial3D = m.get_active_material(i).duplicate()
			mat.albedo_texture = load("res://assets/new/zoya_bc.png")
			m.set_surface_override_material(i, mat)
	note = W.group(0, 0)
	W.scan("new/notebook_diary", 0, 0, 0.5, 1.4, note)
	note_lamp = W._lamp(Color("ffd9a0"), 1.2, 3.0, Vector3(0, 0.7, 0), false, note)
	siren = W.group(SIREN.x, SIREN.y)
	W.box(0.12, 2.4, 0.12, W.std(0x5a5c58), 0, 1.2, 0, siren)
	W.box(0.5, 0.35, 0.35, W.std(0x8a2a22), 0, 0.5, 0, siren)
	for s in [-1, 1]:   # two horns
		var horn := CylinderMesh.new()
		horn.top_radius = 0.26
		horn.bottom_radius = 0.07
		horn.height = 0.5
		W.add_mesh(horn, W.std(0x8d9088), s * 0.3, 2.3, 0, siren).rotation.z = -s * PI / 2.0
	vm = Node3D.new()
	vm.position = Vector3(0.28, -0.26, -0.55)
	cam.add_child(vm)
	rifle = Node3D.new()   # scanned bolt-action rifle, barrel pointing ahead
	vm.add_child(rifle)
	W.scan("bolt_action_rifle_7_62", 0, 0, 0, 0.85, rifle).rotation = Vector3(0, PI / 2.0, 0)
	rifle.position = Vector3(-0.02, 0.0, -0.05)
	axe = Node3D.new()     # scanned wooden axe, head up and to the left
	vm.add_child(axe)
	var ah := W.scan("wooden_axe", 0, 0, 0, 1.0, axe)
	ah.rotation = Vector3(0, PI / 2.0, 0)
	ah.position = Vector3(0, -0.05, 0)
	axe_m = ah
	bar_m = W.crowbar(axe)   # same grip, same swing
	bar_m.position = Vector3(-0.073, -0.06, 0)
	# Rohan's fist round the handle, and a rolled-up sleeve
	var skin := W.std(0x7a5240, 0.3)
	fist = Node3D.new()
	fist.position = Vector3(-0.073, 0.1, 0)
	axe.add_child(fist)
	forearm = Node3D.new()
	forearm.position = fist.position
	axe.add_child(forearm)
	var limb := func(rad: float, len: float, at: Vector3, rot: Vector3, mat) -> MeshInstance3D:
		var c := CapsuleMesh.new()
		c.radius = rad
		c.height = len
		var m := W.add_mesh(c, mat, at.x, at.y, at.z, fist)
		m.rotation = rot
		return m
	var crease := W.std(0x6e4535, 0.4)
	var nail_mat := W.std(0xe6c8b4, 0.2)
	var nail_mesh := SphereMesh.new()
	nail_mesh.radius = 0.5
	nail_mesh.height = 1.0
	# a pale nail on the end of a finger segment, lying on the side away from the handle
	var nail := func(at: Vector3, rot: Vector3, len: float, rad: float) -> void:
		var ax := Basis.from_euler(rot).y
		var tip := at + ax * (len / 2.0 - rad * 1.1)
		var out := Vector3(tip.x, 0, tip.z)
		out = (out - ax * out.dot(ax)).normalized()
		var n := W.add_mesh(nail_mesh, nail_mat, 0, 0, 0, fist)
		n.transform = Transform3D(Basis(ax.cross(out) * rad * 1.7, ax * rad * 2.2, out * rad * 0.6), tip + out * rad * 0.8)
	limb.call(0.032, 0.1, Vector3(0.034, 0.0, 0.004), Vector3(0.1, 0, 0), skin).scale.z = 1.2   # palm
	for i in 4:   # thinner fingers with a gap between them: across the front, knuckle, then curled round the back
		var y := 0.036 - i * 0.023
		var r := 0.0108 - (0.0012 if i == 3 else 0.0)
		limb.call(r, 0.058, Vector3(-0.004, y, 0.036), Vector3(0.12, 0, PI / 2.0 + 0.1), skin)
		limb.call(r * 1.12, r * 2.2, Vector3(0.024, y + 0.003, 0.034), Vector3.ZERO, crease)   # knuckle
		var seg := [Vector3(-0.03, y - 0.003, 0.016), Vector3(PI / 2.0, 0.25, 0), 0.046 - i * 0.003]
		limb.call(r * 0.95, seg[2], seg[0], seg[1], skin)
		nail.call(seg[0], seg[1], seg[2], r * 0.95)
	var th := [[Vector3(0.022, 0.052, 0.03), Vector3(0.5, 0, 0.9), 0.046, 0.0135], [Vector3(-0.004, 0.066, 0.04), Vector3(0.75, 0, 1.25), 0.036, 0.012]]
	for t in th:   # thumb in two pieces over the top of the fingers
		limb.call(t[3], t[2], t[0], t[1], skin)
	nail.call(th[1][0], th[1][1], th[1][2], th[1][3])
	# forearm, a red thread on the wrist, a rolled cuff and the shirt sleeve
	var shirt := W.std(0x6d3a2e, 0.5)
	for a in [[0.031, 0.12, 0.07, skin], [0.036, 0.08, 0.12, skin], [0.033, 0.009, 0.045, W.std(0x8e1f18, 0.4)], [0.05, 0.05, 0.15, W.std(0x8a4a3a, 0.5)], [0.048, 0.34, 0.32, shirt]]:
		var am: MeshInstance3D = limb.call(a[0], maxf(a[1], a[0] * 2.0), Vector3.ZERO, Vector3(PI / 2.0, 0, 0), a[3])
		am.reparent(forearm, false)
		am.position = Vector3(0, 0, -a[2])
		if a[1] < a[0] * 2.0:   # the thread is a thin flat ring
			am.scale = Vector3(1, a[1] / (a[0] * 2.0), 1)
	for mi in World.meshes_of(vm):
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	muzzle = OmniLight3D.new()
	muzzle.light_color = Color("ffd080")
	muzzle.omni_range = 14
	muzzle.light_energy = 0
	muzzle.position = Vector3(0, 0.05, -0.7)
	vm.add_child(muzzle)
	torch = SpotLight3D.new()
	torch.light_color = Color("fff2d0")
	torch.spot_range = 32
	torch.spot_angle = 28
	torch.spot_angle_attenuation = 1.5
	torch.spot_attenuation = 1.4
	torch.light_energy = 0
	torch.shadow_enabled = true
	torch.position = Vector3(0, 0, -0.9)
	cam.add_child(torch)
	# build-mode ghost
	ghost_mat = W.unlit(Color("44ff66"), 0.3)
	ghost = W.add_mesh(W.box_mesh(4, 1.2, 0.25), ghost_mat, 0, 0, 0)
	ghost.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	ghost.visible = false
	# drone
	drone_g = W.model("drone", 0, 0)
	drone_g.visible = false
	props = World.meshes_colored(drone_g, 0x666666)
	mark_mesh = TorusMesh.new()
	mark_mesh.inner_radius = 0.55
	mark_mesh.outer_radius = 0.75
	mark_mesh.rings = 24
	z_mark_mat = W.unlit(Color("ff3020"), 0.9)
	z_mark_mat.no_depth_test = true
	p_mark = W.add_mesh(mark_mesh, W.unlit(Color("33ff66")), 0, 0.12, 0, PH.g)
	p_mark.scale.y = 0.1
	# rain
	rain_fx = GPUParticles3D.new()
	rain_fx.amount = 1400
	rain_fx.lifetime = 0.75
	rain_fx.local_coords = false
	rain_fx.visibility_aabb = AABB(Vector3(-25, -20, -25), Vector3(50, 40, 50))
	var pm := ParticleProcessMaterial.new()
	pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	pm.emission_box_extents = Vector3(22, 0.5, 22)
	pm.direction = Vector3(0, -1, 0)
	pm.spread = 0
	pm.initial_velocity_min = 24
	pm.initial_velocity_max = 24
	pm.gravity = Vector3.ZERO
	rain_fx.process_material = pm
	var drop := BoxMesh.new()
	drop.size = Vector3(0.015, 0.55, 0.015)
	rain_mat = W.unlit(Color("c0d0e0"), 0.5)
	drop.material = rain_mat
	rain_fx.draw_pass_1 = drop
	rain_fx.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	rain_fx.emitting = false
	add_child(rain_fx)
	part_mesh = W.box_mesh(0.07, 0.07, 0.07)
	# a faint light only the hands and tools catch, so they never sink into black
	for m: VisualInstance3D in vm.find_children("*", "VisualInstance3D", true, false):
		m.layers |= 2
	var fill := W._lamp(Color("ffe8cc"), 0.3, 3.0, Vector3(-0.3, 0.35, 0.2), false, cam)
	fill.light_cull_mask = 2
	# real sky, sky lighting, soft contact shadows (SSAO) and a little glow
	sky_mat = W.sky_material()
	var sky := Sky.new()
	sky.sky_material = sky_mat
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.fog_sky_affect = 0.0   # the sky shader ends in the fog colour by itself
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 1.05
	env.ssao_enabled = true
	env.ssao_radius = 1.2
	env.ssao_intensity = 1.6
	env.glow_enabled = true
	env.glow_intensity = 0.35
	env.glow_bloom = 0.04
	env.glow_hdr_threshold = 1.1
	env.adjustment_enabled = true
	env.adjustment_saturation = 0.86   # muted, natural colours
	env.adjustment_contrast = 1.06
	env.adjustment_brightness = 0.98
	env.ssil_enabled = false            # light bouncing off the ground and walls (desktop only)
	env.ssil_intensity = 0.7
	sun.light_angular_distance = 0.6   # slightly soft sun shadows
	sun.shadow_blur = 1.5

# ---------- helpers ----------
static func day_k(h: float) -> float:
	return clampf(minf((h - 5.0) / 2.0, (20.0 - h) / 2.0), 0.0, 1.0)

static func dist(a, b) -> float:
	return Vector2(a.x - b.x, a.z - b.z).length()

func dist_to(x: float, z: float) -> float:
	return Vector2(p.x - x, p.z - z).length()

func held(k: int) -> bool:
	# physical keys: WASD works whatever keyboard layout Windows is using (Hindi, AZERTY, ...)
	return test_keys.get(k, false) or (not testing and (Input.is_physical_key_pressed(k) or Input.is_key_pressed(k)))

func locked() -> bool:
	return testing or mode == "reel" or Input.mouse_mode == Input.MOUSE_MODE_CAPTURED

func facing(x: float, z: float) -> float:
	return absf(fposmod(atan2(x - p.x, z - p.z) - p.a + 9.42, 6.28) - 3.14)

func insideFarm() -> bool:
	return absf(p.x) < 39 and absf(p.z) < 39

func can_sleep() -> bool:
	return hour >= 18 or hour < 5

func in_field() -> bool:
	return absf(p.x) > 6.5 and absf(p.x) < 35.5 and p.z > 17 and p.z < 37

func zombies_close(r: float) -> bool:
	for z in zs:
		if z.state == "investigate" and dist(z, p) < r:
			return true
	return false

static func cost_txt(c: Dictionary) -> String:
	var out := []
	for k in c:
		out.append("%d %s" % [c[k], k])
	return " + ".join(out)

## How much of something you can use right now. Building and crafting go through have() and pay(), never p.wood directly.
func have(k: String) -> int:
	return p.get(k) + (chest.get(k, 0) if at_farm() else 0)

## On the farm the chest's supplies count too (a little past the fence, to build it from outside).
func at_farm() -> bool:
	return absf(p.x) < 44 and absf(p.z) < 44

func load_kg() -> float:
	var kg := 0.0
	for k in ITEMS: kg += p.get(k) * ITEMS[k][1]
	return kg

## How many of these still fit in the bag.
func room_for(k: String) -> int:
	return maxi(0, floori((p.bag_kg + OVER - load_kg()) / ITEMS[k][1] + 0.001))

func can_pay(c: Dictionary) -> bool:
	for k in c:
		if have(k) < c[k]:
			return false
	return true

func pay(c: Dictionary) -> void:
	for k in c:
		var n := mini(p.get(k), c[k])   # the bag first
		p.set(k, p.get(k) - n)
		if n < c[k]: chest[k] -= c[k] - n

func say(who: String, txt: String) -> void:
	lines.append([who, txt])

func lines_done() -> bool:
	return line == null and lines.is_empty()

func shake(v: float) -> void:
	shake_v = maxf(shake_v, v)

func nearest_gap():
	var b = null
	var bd := 1e9
	for g in W.gaps:
		if not W.fence_at(g.cx, g.cz, g.horiz):
			var d := dist_to(g.cx, g.cz)
			if d < bd:
				bd = d
				b = Vector2(g.cx, g.cz)
	return b

# ---------- sound -> zombie hearing ----------
func emit_sound(x: float, z: float, r: float, from_player := false) -> void:
	r = roundf(r * (1.0 - 0.4 * rain))   # rain covers sound
	var m := W.add_mesh(PlaneMesh.new(), Cel.ring(Color("d8402c") if r > 30 else Color("f2d9a0")), x, 0.15, z)
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	m.scale = Vector3(0.01, 0.05, 0.01)
	rings.append({m = m, r = r, t = 0.0})
	for zb in zs:
		if Vector2(zb.x - x, zb.z - z).length() < r:
			zb.state = "investigate"
			zb.tx = x + randf_range(-2, 2)
			zb.tz = z + randf_range(-2, 2)
			zb.wait = 0
			zb.inv_t = 0
	if from_player and r >= 9:
		p.noises += 1
		hud.set_heard("LOUD — anything within %dm heard that" % r if r > 30 else "They might have heard that (%dm)" % r)
		heard_t = 1.6

# ---------- zombies ----------
func spawn_zombie(x: float, z: float, baldev := false, shirt := -1, investigate = null) -> Zombie:
	var zb := Zombie.new()
	zb.P = W.make_human(true, shirt if shirt >= 0 else SHIRTS[randi() % SHIRTS.size()], randf() < 0.6)
	zb.mark = W.add_mesh(mark_mesh, z_mark_mat, 0, 0.1, 0, zb.P.g)
	zb.mark.scale.y = 0.1
	zb.mark.visible = drone_on
	zb.x = x
	zb.z = z
	zb.hx = x
	zb.hz = z
	zb.wx = x
	zb.wz = z
	zb.a = randf_range(0, 6)
	zb.t = randf_range(0, 6)
	zb.groan_t = randf_range(3, 12)
	zb.baldev = baldev
	if investigate != null:
		zb.state = "investigate"
		zb.tx = investigate.x
		zb.tz = investigate.y
	zb.P.g.position = Vector3(x, 0, z)
	zs.append(zb)
	return zb

func anim_human(P: Dictionary, _t: float, k: float, speed := 1.0) -> void:
	P.g.act("walk" if k > 0 else "idle", speed)

# ---------- story ----------
const STEPS := [
	{chap = "CHAPTER 1", title = "THE QUIET", sub = "DAY 1", tip = "The dead are blind. They only HEAR. Walking is silent. Sprinting, chopping, hammering and guns are not. Every ring on the ground shows how far a sound carried."},
	{tip = "Red rings on the drone feed are zombies. They stand around until they hear something, then walk to that spot. They never follow YOU."},
	{tip = "He walks to where the door creaked, not to you. Get close and swing. If a zombie is right next to you, it bites."},
	{tip = "Axe (1): walk up to a trunk, aim at it and click. 4 chops fell a tree for 3 wood. Each chop is heard 12m away, so scout with the drone first and move on if they start coming."},
	{tip = "Press B. A ghost fence appears in front of you. Stand at a yellow gap and face it: green means you can click to place (2 wood). Hammering is heard 14m away. Zombies can't break or climb fences. You can climb over."},
	{tip = "Walk into a house and hold E at the shelves to search it (makes a little noise). Every house on the map has something: water, food, medkits, ammo. F drinks, G eats. The lake and the well work too (the well pump needs the LOUD generator)."},
	{tip = "The map is yours. Hunger and thirst drop over time, and at zero you lose health. Hold E in your crop field to harvest food. At night your flashlight turns on, but you see much less. In build mode press R for walls, spike traps, rain barrels and campfires (scrap comes from houses and cars)."},
	{chap = "CHAPTER 2", title = "THE RADIO", sub = "DAY 2", tip = "The Patel farm is about 110m west and crowded. Crouch (C) when you get close. Search the Patel house while you are there."},
	{tip = "Check the drone. Don't sprint here."},
	{tip = "The car alarm pulls every zombie within 90m to the truck, not to you. Just get away from it."},
	{tip = ""},
	{tip = "Nothing to do but wait for the weather. Scavenge, build, harvest. Sleep after 6 PM."},
	{chap = "CHAPTER 5", title = "DAWN", sub = "DAY 4", tip = "Once the flare is lit, hold out for 90 seconds."},
	{tip = "Rifle (2): every shot is heard 70m away, but they are coming anyway."},
	{tip = "The siren stands in your farm yard. Whoever switches it on has to stay."},
	# saves store these numbers: new steps go at the end, the story jumps between them with go()
	{chap = "CHAPTER 3", title = "THE VOICE", sub = "DAY 3 · 2 AM", tip = "Your flashlight is safe: they can't see it. Your running feet are not. Read the diary page in the shack (E)."},
	{tip = "Searching the houses on the way is worth it. You will need scrap and cloth soon."},
	{tip = "The lake is on the way if you are thirsty."},
	{chap = "CHAPTER 4", title = "THE CHECKPOINT", sub = "DAY 3", tip = "Drone bomb: 2 scrap + 2 cloth (Tab, then 8). Take off with V from a safe distance, hover over the crowd, click. The blast is heard 40m away. A lure bottle (T) can also pull them off."},
	{tip = ""},
	{tip = "The blast may have called others. Check the road with the drone before you walk it."},
	{tip = "At dawn the flare will call every zombie within 250m to the meadow north of the farm. Fences around it buy you time. Houses may have more rifle rounds."},
	{tip = "Every zombie in the valley is coming to the yard. Stay on your feet."},
]

const CHECKPOINT := Vector2(0, 172)
const ZOYA_POST := Vector2(3.6, 175.2)
const SIREN := Vector2(-3, 12)
const NOTE_HOUSE := {15: 2, 16: 8, 17: 7}   # step -> index in W.houses

func horde_left() -> int:
	return zs.filter(func(z): return z.horde and Vector2(z.x - CHECKPOINT.x, z.z - CHECKPOINT.y).length() < 16).size()

## Put Zoya, the diary page and the siren where this step needs them.
func place_story(n: int) -> void:
	zoya.g.visible = n in [12, 13, 14, 18, 19, 21]
	var at := ZOYA_POST if n in [18, 19] else HOME + Vector2(1.5, 0.6)
	zoya.g.position = Vector3(at.x, 0, at.y)
	note.visible = NOTE_HOUSE.has(n)
	if note.visible:
		var s: Vector2 = W.houses[NOTE_HOUSE[n]].search
		note.position = Vector3(s.x, 0.18, s.y)
	siren.visible = n in [12, 13, 14, 21, 22]

## "Short objective|detail": the detail joins the tip and fades with it.
func step_obj(n: int) -> String:
	match n:
		0: return "Fly your drone (V)|Look around, then press V again to come back."
		1: return "Check the barn|Something is banging inside. E at the door."
		2: return "Put Baldev down|Axe: 1, then click. A gunshot carries for miles."
		3: return "Chop trees for wood  %d / 8|The fence has gaps. Go outside and find trees." % mini(have("wood"), 8)
		4: return "Close the fence gaps (B)  %d / 12" % W.gaps_closed()
		5:
			if W.house_at(p.x, p.z) == W.houses[0]: return "Search the house (hold E)  %d / %d|Move things and look behind them. Heavy things are heard outside." % [W.spots_done(W.houses[0]), W.houses[0].spots.size()]
			return "Search the %s|Thirst is getting bad. It is down the east road." % W.houses[0].name
		6: return "Sleep at home|It's dark. Get inside the fence, then E at your house door." if can_sleep() else "Get ready for the night|Free time: scavenge houses, chop wood, harvest crops. Sleep after 6 PM."
		7: return "Go to the Patel farm|The radio battery is dying. The farm is far west down the road."
		8: return "Take the pickup's battery (hold E)|Stay crouched (C)."
		9: return "RUN! Back inside your fence"
		10: return "Fix the radio|It is inside your house. E at the door."
		11: return "Sleep at home|E at your house door." if can_sleep() else "Wait for better weather|The helicopter can't fly yet. Free time: sleep after 6 PM."
		12: return "Light the signal flare (E)|It is in the north meadow."
		13: return "Hold the meadow  %ds|Until the helicopter lands." % ceili(heli_t)
		14: return "Leave, or sound the siren|Get on the helicopter (E) and leave Zoya behind... or run to the yard and switch on the siren (E) so she can make it."
		15: return "Find the page in the shack|The voice left it there. The shack is down the south road."
		16: return "Find the page in the Gill house|It is far to the south-west."
		17: return "Find the page in the lake house|The last one. Across the south road."
		18: return "Clear the checkpoint  %d left" % horde_left()
		19: return "Talk to the woman at the checkpoint (E)."
		20: return "Back inside your fence|Zoya takes the field path."
		21: return "Sleep until dawn|E at your house door." if can_sleep() else "Prepare for dawn|Fence the north meadow, stock up. Sleep after 6 PM."
		22: return "Keep them here  %ds|Until Zoya is on board." % ceili(heli_t)
	return ""

func step_target(n: int):
	match n:
		1: return Vector2(18, -15.5)
		4: return nearest_gap()
		5:
			if W.house_at(p.x, p.z) != W.houses[0]: return W.houses[0].door
			var near = null   # the nearest thing not moved yet
			for s in W.houses[0].spots:
				if not s.done and (near == null or dist_to(s.x, s.z) < dist_to(near.x, near.y)): near = Vector2(s.x, s.z)
			return near
		6: return HOME if can_sleep() else null
		7: return PF
		8: return Vector2(-100, 19)
		9: return Vector2(0, 0)
		10: return HOME
		11: return HOME if can_sleep() else null
		15, 16, 17:
			var h: Dictionary = W.houses[NOTE_HOUSE[n]]
			return h.search if W.house_at(p.x, p.z) == h else h.door
		18: return CHECKPOINT
		19: return ZOYA_POST
		20: return Vector2(0, 0)
		21: return HOME if can_sleep() else FLARE
		12: return FLARE
		14: return Vector2(FLARE.x + 9, FLARE.y)
	return null

func step_enter(n: int) -> void:
	match n:
		0:
			say("ROHAN", "Three days of silence. Not even the crows came back.")
			say("ROHAN", "Baldev went to feed the animals yesterday... he never came in for dinner.")
			say("ROHAN", "Let me get the drone up and see what's out there.")
		1:
			say("ROHAN", "Dozens of them out past the fence. Just... standing there.")
			say("ROHAN", "...that banging. It's coming from the barn.")
		2:
			W.barn_door.visible = false
			W.barn_opening.visible = true
			spawn_zombie(18, -16.5, true, 0xc8b48a)
			emit_sound(18, -15.5, 14, true)
			say("ROHAN", "Baldev...? No. Not anymore.")
			say("ROHAN", "The door creaked. He heard it.")
		3:
			say("ROHAN", "I'm sorry, old friend.")
			say("ROHAN", "The gates are wide open and the fence is broken in places. Anything that hears me in here walks right in.")
			say("ROHAN", "I need wood. The trees just past the fence will do.")
		4:
			say("ROHAN", "Enough for a start. Now close every gap — the yellow marks.")
			say("ROHAN", "Baldev's workbench by the barn door is broken too. 4 wood and 2 scrap would fix it.")
		5:
			say("ROHAN", "Fence is shut. First time I can breathe in three days.")
			say("ROHAN", "But the water tank is dry. The Sharmas kept bottled water. Their house is east, along the road.")
			if not p.crowbar: say("ROHAN", "They kept a crowbar by the front door. That would open a lot.")
		6:
			if hour < 14: hour = 14
			say("ROHAN", "Water. Food. Enough for a while.")
			say("ROHAN", "There are more houses out there. Everyone left in a hurry.")
			if not p.crowbar: say("ROHAN", "I should still get that crowbar from the Sharmas' front door.")
		7:
			say("RADIO", "*static* ...anyone out there... this is Ridge Station... evacuation... *static*")
			say("ROHAN", "Survivors! But the radio is almost dead.")
			say("ROHAN", "The Patels had a pickup truck. Its battery will do.")
		8: say("ROHAN", "So many of them. Slow. Crouched. Not a sound.")
		9:
			alarm = 14
			say("ROHAN", "THE ALARM! No no no — RUN!")
		10: say("ROHAN", "Made it. Now the radio.")
		11:
			p.ammo += 10
			say("RADIO", "Farm, this is Ridge Station. We hear you.")
			say("RADIO", "We have one helicopter and bad weather. Keep this channel open. We will call.")
			say("ROHAN", "Someone answered. Someone actually answered.")
			say("ROHAN", "Found Dad's old box of rifle rounds. Ten of them.")
		12: hour = 5.3
		13:
			heli_t = 90
			W.flare_light.light_energy = 8
			say("ROHAN", "Here they come...")
			for i in 22:
				var a := randf_range(0, TAU)
				var r := randf_range(55, 85)
				spawn_zombie(FLARE.x + cos(a) * r, FLARE.y + sin(a) * r, false, -1, FLARE)
		14:
			say("RADIO", "We're down! One minute, then we lift!")
			say("ZOYA", "Rohan, I'm still at the house. They are all between us. Don't wait for me. Go.")
			say("ROHAN", "The siren. If it sounds, they turn around.")
		15:
			hour = 2
			say("RADIO", "*static* ...")
			say("VOICE", "Farm by the crossroads. Don't answer. Just listen.")
			say("VOICE", "The siren on the first night was no warning. I wrote down what it was. I can't say it on an open channel.")
			say("VOICE", "The roadside shack, south of you. On the floor by the shelves. Walk. Don't run.")
			say("ROHAN", "That's not Ridge Station. That's someone close.")
		16:
			say("NOTE", "\"You came quietly. Good. Then you already know the rule they never told us.\"")
			say("NOTE", "\"The dead were on the town road that night. Thousands. Then the siren started, and they all turned to the fields.\"")
			say("NOTE", "\"Next page: Gill house, west of here. I knocked on that door to warn them. I was too late.  — Z.\"")
			say("ROHAN", "They turned to the fields. To us.")
		17:
			say("NOTE", "\"The siren was not broken and it was not an accident. A person pressed the button.\"")
			say("NOTE", "\"Last page: the lake house. After that you can decide if you still want to find me.  — Z.\"")
			say("ROHAN", "Baldev heard that siren. He went out to see to the animals.")
		18:
			say("NOTE", "\"I'm at the army checkpoint on the south road. I locked myself in, and now they stand at my door.\"")
			say("NOTE", "\"Don't shoot, it brings more. If you have anything that flies, use it.  — Zoya\"")
			say("ROHAN", "The drone can carry a little weight. Scrap, rags, a spark. That would do it.")
			for i in 12:
				var a := i * TAU / 12.0
				var r := 1.2 + (i % 3) * 1.1
				spawn_zombie(CHECKPOINT.x + cos(a) * r, CHECKPOINT.y + sin(a) * r).horde = true
		19: say("ROHAN", "Quiet again. Somebody is standing by the sandbags. Breathing.")
		20:
			say("ZOYA", "You're the farm. I'm Zoya. I ran the radio here.")
			say("ZOYA", "The order was to clear the town road for one convoy. Pull the dead into the fields. They told me the village was empty.")
			say("ROHAN", "It wasn't.")
			say("ZOYA", "I know. I pressed the button. Then I went to every door.")
			say("ROHAN", "...A helicopter is coming to my farm. There's room for two.")
			say("ZOYA", "You go by the road. I'll take the fields, and I'm bringing the siren. I won't leave it for them to use again.")
		21:
			say("RADIO", "Farm, Ridge Station. The weather clears at dawn. North meadow. Light a flare so the pilot finds you.")
			say("ROHAN", "A flare. Light and noise. Every one of them will come.")
			say("ZOYA", "Then they come to the flare. I set the siren up in your yard. If it goes wrong, it calls them back here.")
			say("ROHAN", "And whoever switches it on stays here with them.")
		22:
			heli_t = 30
			flare_t = 0
			say("ZOYA", "Rohan, what are you doing?")
			say("ROHAN", "Clearing the road. For one person this time. RUN!")

func step_tick(n: int, dt: float) -> void:
	match n:
		0:
			if drone_t > 4 and not drone_on and lines_done(): go(1)
		2:
			var alive := false
			for z in zs:
				if z.baldev: alive = true
			if not alive: go(3)
		3:
			if have("wood") >= 8 and lines_done(): go(4)
		4:
			if W.gaps_closed() >= 12: go(5)
		5:
			if W.loot_left(W.houses[0]) == 0: go(6)
		7:
			if dist_to(PF.x, PF.y) < 22: go(8)
		9:
			if insideFarm(): go(10)
		18:
			if horde_left() == 0 and dist_to(CHECKPOINT.x, CHECKPOINT.y) < 75: go(19)
		20:
			if insideFarm() and lines_done(): go(21)
		22:
			heli_t -= dt
			flare_t -= dt
			if flare_t <= 0:
				flare_t = 3
				sfx.tone(420, 880, 1.4, 0.22, 2)
				sfx.tone(880, 420, 1.4, 0.22, 2, 1.4)
				emit_sound(SIREN.x, SIREN.y, 250)
			W.heli.position.y = maxf(0, 12 - heli_t) * 3.0
			if heli_t <= 0: ending(true)
		13:
			heli_t -= dt
			flare_t -= dt
			if flare_t <= 0:
				flare_t = 5
				emit_sound(FLARE.x, FLARE.y, 250)
			if heli_t < 55 and not wave2:
				wave2 = true
				say("ROHAN", "More of them! From the trees!")
				for i in 14:
					var a := randf_range(0, TAU)
					var r := randf_range(45, 70)
					spawn_zombie(FLARE.x + cos(a) * r, FLARE.y + sin(a) * r, false, -1, FLARE)
			if heli_t < 22:
				W.heli.visible = true
				W.heli.position = Vector3(FLARE.x + 9, maxf(0, heli_t - 2) * 2.2, FLARE.y)
			if heli_t <= 0: go(14)

func go(n: int) -> void:
	step = n
	step_t = 0
	var s: Dictionary = STEPS[n]
	if s.has("chap"):
		cp = n
		show_card("%s — %s" % [s.chap, s.title], s.sub)
		hud.chap.text = "%s · %s" % [s.chap, s.title]
		cp_save = {hour = hour, ammo = p.ammo, med = p.med, wood = p.wood, scrap = p.scrap, water = p.water, food = p.food, hunger = p.hunger, thirst = p.thirst,
			cloth = p.cloth, lures = p.lures, meals = p.meals, bombs = p.bombs, chest = chest.duplicate()}
	hud.pulse_obj()
	place_story(n)
	step_enter(n)
	if s.has("chap") and mode == "play" and not testing:
		save_game()

func show_card(t: String, s: String) -> void:
	hud.show_card(t, s)
	card = 4

func sleep_now() -> void:
	if zombies_close(25):
		say("ROHAN", "Not with them this close.")
		return
	p.hp = 100
	p.hunger = maxf(5, p.hunger - 20)
	p.thirst = maxf(5, p.thirst - 25)
	p.x = 12
	p.z = 14.5
	hour = 6
	day += 1
	for z in zs:
		if z.state != "idle":
			z.state = "idle"
			z.hx = z.x
			z.hz = z.z
	save_game()
	if step == 6: go(7)
	elif step == 11: go(15)
	elif step == 21: go(12)
	else: show_card("DAY %d" % day, "MORNING")

# ---------- interactables ----------
func _make_inter() -> void:
	inter = [
		{kind = "barn", x = 18, z = -15.5, r = 3},
		{kind = "gen", x = -9, z = 3, r = 2.6},
		{kind = "well", x = -6, z = 8, r = 2.8, hold = 2.5},
		{kind = "home", x = HOME.x, z = HOME.y, r = 2.6},
		{kind = "battery", x = -100, z = 19.2, r = 3, hold = 3},
		{kind = "flare", x = FLARE.x, z = FLARE.y, r = 3},
		{kind = "heli", x = FLARE.x + 9, z = FLARE.y, r = 5},
		{kind = "lake", r = 1, hold = 2},
		{kind = "crops", r = 1, hold = 1.2},
	]
	inter.append({kind = "note", x = 0, z = 0, r = 1.8})   # before the houses: at the same spot the page comes first
	inter.append({kind = "zoya", x = ZOYA_POST.x, z = ZOYA_POST.y, r = 2.6})
	inter.append({kind = "siren", x = SIREN.x, z = SIREN.y, r = 2.6})
	for pk in W.pickups:
		inter.append({kind = "pickup", x = pk.x, z = pk.z, r = 2, ref = pk})
	for h in W.houses:
		if h.spots.size(): continue   # searched piece by piece, see W.stash
		inter.append({kind = "house", x = h.search.x, z = h.search.y, r = 2.4, hold = 2.5, ref = h})
	for car in W.cars:
		inter.append({kind = "car", x = car.x, z = car.z, r = 3.2, hold = 3, ref = car})
	inter.append({kind = "chest", x = World.CHEST.x, z = World.CHEST.y, r = 2.2})
	inter.append({kind = "shop", x = World.SHOP.x, z = World.SHOP.y, r = 2.6})
	for s in W.stash:
		inter.append({kind = "loot", x = s.x, z = s.z, r = 1.8 if s.has("house") else 2.0, hold = s.get("hold", 1.8), ref = s})

func inter_pos(it: Dictionary):
	match it.kind:
		"note": return Vector2(note.position.x, note.position.z) if note.visible else null
		"lake": return Vector2(p.x, p.z) if World.lake_d(p.x, p.z) < 3.5 else null
		"crops": return Vector2(p.x, p.z) if in_field() and not W.crops_near(p.x, p.z).is_empty() else null
		"pickup": if W.house_at(p.x, p.z) != null: return null   # not through the wall
		"loot":
			if it.ref.has("behind") and not it.ref.behind.done: return null   # the almirah has to come out first
			if it.ref.has("house") and W.house_at(p.x, p.z) != it.ref.house: return null   # not through the wall
	return Vector2(it.x, it.z)

func inter_label(it: Dictionary) -> String:
	match it.kind:
		"barn": return "E — Open the barn" if step == 1 else ""
		"gen":
			if step < 3: return ""
			return "E — Shut the generator off" if gen_on else "E — Start the generator (LOUD — heard 55m)"
		"well":
			if step < 3: return ""
			return "Hold E — Fill water bottles at the well (+3)" if gen_on else "Well pump is dead — start the generator first"
		"home":
			if step == 10: return "E — Fix the radio"
			return "E — Sleep until morning" if not step in [12, 13, 14, 15, 22] and can_sleep() else ""
		"battery": return "Hold E — Take the battery" if step == 8 else ""
		"flare": return "E — Light the flare" if step == 12 else ""
		"heli": return "E — Get on the helicopter (leave Zoya)" if step == 14 else ""
		"note": return "E — Read the page"
		"zoya": return "E — Talk" if step == 19 else ""
		"siren": return "E — Switch on the siren (you stay behind)" if step == 14 else ""
		"lake": return "Hold E — Drink from the lake"
		"crops": return "Hold E — Harvest crops"
		"pickup":
			if it.ref.taken: return ""
			if it.ref.type == "bar": return "E — Take the crowbar"
			return "E — Take medkit" if it.ref.type == "med" else "E — Take rifle rounds"
		"house": return "" if it.ref.searched else "Hold E — Search the %s" % it.ref.name
		"car": return "" if it.ref.done else "Hold E — Strip the car for scrap (noisy)"
		"loot":
			if not salvage(it.ref).is_empty(): return "Hold E — Break up the %s (%s, noisy)" % [salvage(it.ref)[0], cost_txt(salvage(it.ref)[1])]
			if it.ref.get("locked", false) and not it.ref.done:
				return "Hold E — Force the %s open (LOUD)" % it.ref.name if p.crowbar else "E — The %s is locked" % it.ref.name
			if it.ref.done: return "" if it.ref.loot.is_empty() else "E — Look again: %s" % (it.ref.place.to_lower() if it.ref.has("house") else it.ref.name)
			if it.ref.has("house"): return "Hold E — " + it.ref.act
			return "Hold E — Search the body" if it.ref.name == "body" else "Hold E — Search the %s" % it.ref.name
		"chest": return "E — Open the chest"
		"shop": return "" if shop_fixed() else "E — Fix the workbench (4 wood, 2 scrap)"
		"barrel":
			var st: Dictionary = it.ref
			return "E — Take water from the barrel (%d)" % int(st.water) if st.water >= 1 else "Rain barrel — empty, fills over time"
	return ""

func inter_act(it: Dictionary) -> void:
	match it.kind:
		"barn": go(2)
		"gen":
			gen_on = not gen_on
			sfx.gen_on = gen_on
			if gen_on: say("ROHAN", "That noise... everything for half a kilometre just heard it.")
		"well":
			if gen_on:
				if give({water = 3}) == "nothing": say("ROHAN", "I can't carry any more.")
				else: sfx.drink()
		"home":
			if step == 10:
				if zombies_close(25):
					say("ROHAN", "Not with them this close.")
					return
				lines.clear()
				go(11)
			else:
				sleep_now()
		"battery": go(9)
		"flare": go(13)
		"heli": ending(false)
		"note":
			lines.clear()
			sfx.pickup()
			go(step + 1)
		"zoya":
			lines.clear()
			go(20)
		"siren":
			lines.clear()
			go(22)
		"lake":
			p.thirst = minf(100, p.thirst + 60)
			sfx.drink()
		"crops":
			if give({food = 1}) == "nothing":
				say("ROHAN", "I can't carry any more.")
				return
			W.harvest(W.crops_near(p.x, p.z))
			sfx.pickup()
		"pickup":
			var pk: Dictionary = it.ref
			pk.taken = true
			pk.node.visible = false
			sfx.pickup()
			if pk.type == "med": p.med += 1
			elif pk.type == "bar":
				p.crowbar = true
				p.weapon = 2
				p.build = false
				say("ROHAN", "A crowbar. Locked cupboards, car boots... and heads. (3 to hold it)")
			else: p.ammo += 6
		"house":
			var h: Dictionary = it.ref
			var L: Dictionary = h.loot
			sfx.pickup()
			emit_sound(h.search.x, h.search.y, 6, true)
			say("ROHAN", "%s: %s." % [h.name, give(L)])
			h.searched = L.is_empty()
			if not h.searched: say("ROHAN", "That's all I can carry. The rest stays here.")
		"loot":
			var s: Dictionary = it.ref
			if s.done:
				var junk := salvage(s)
				if junk.is_empty():
					open_panel(it)
					return
				W.break_spot(s)
				sfx.thunk()
				shake(0.08)
				burst(s.x, 0.6, s.z, 0x8a6a48, 14, 3)
				take_or_drop(junk[1].duplicate(), p.x, p.z, "scrap")
				return
			if s.get("locked", false):
				if not p.crowbar:
					sfx.click()
					say("ROHAN", "Locked. I need something to pry it open.")
					return
				W.open_lock(s)
				sfx.thunk()
				sfx.hammer()
				shake(0.08)
			s.done = true
			for k in s.loot.keys():
				if s.loot[k] <= 0: s.loot.erase(k)
			if s.has("house"):
				var sh: Dictionary = s.house
				W.move_spot(s, 1.0)
				emit_sound(s.x, s.z, s.loud, true)
				sh.searched = W.spots_done(sh) == sh.spots.size()
				hud.set_heard("%s: %s  (%d/%d moved)" % [s.place, "something is there" if s.loot.size() else "nothing", W.spots_done(sh), sh.spots.size()])
				heard_t = 3.0
			else:
				emit_sound(s.x, s.z, s.get("loud", 4), true)
				if s.name == "body": say("ROHAN", "Sorry, friend." if s.loot.size() else "Nothing on him. Not even a name.")
				elif s.loot.is_empty(): say("ROHAN", "%s: nothing." % s.name.capitalize())
			if s.loot.size(): open_panel(it)
		"chest": open_panel(it)
		"shop":
			if shop_fixed(): return
			if not can_pay({wood = 4, scrap = 2}):
				say("ROHAN", "To fix the bench I need 4 wood and 2 scrap. I have %d and %d." % [p.wood, p.scrap])
				return
			pay({wood = 4, scrap = 2})
			place_struct("bench", World.SHOP.x, World.SHOP.y)
			sfx.hammer()
			emit_sound(World.SHOP.x, World.SHOP.y, 14, true)
			say("ROHAN", "Good as new. Now I can make the sharp axe and the silencer here.")
		"car":
			var car: Dictionary = it.ref
			car.done = true
			sfx.hammer()
			emit_sound(car.x, car.z, 10, true)
			say("ROHAN", "4 scrap. Metal for walls, traps and barrels.")
			take_or_drop({scrap = 4}, car.x, car.z, "scrap")
		"barrel":
			var st: Dictionary = it.ref
			if st.water >= 1:
				var n := mini(int(st.water), room_for("water"))
				p.water += n
				st.water -= n
				if n: sfx.drink()
				else: say("ROHAN", "I can't carry any more.")

## Put a loot table in the bag; returns "2 water, a medkit" (or "nothing"). What is too heavy stays in L.
func give(L: Dictionary) -> String:
	var got := []
	for k in L.keys():
		var n := mini(L[k], room_for(k))
		L[k] -= n
		if L[k] <= 0: L.erase(k)
		if n <= 0:
			continue
		p.set(k, p.get(k) + n)
		match k:
			"med": got.append("a medkit" if n == 1 else "%d medkits" % n)
			"ammo": got.append("%d rifle rounds" % n)
			_: got.append("%d %s" % [n, k])
	return ", ".join(got) if got.size() else "nothing"

## Like give(), but what is too heavy stays lying there.
## shortcut: not in the save, like bodies; save them if players lose much that way.
func take_or_drop(L: Dictionary, x: float, z: float, what: String) -> void:
	give(L)
	if L.size():
		say("ROHAN", "Too heavy. I'll leave the rest here.")
		inter.append({kind = "loot", x = x, z = z, r = 3.2, ref = {name = what, x = x, z = z, done = true, loot = L}})

## ---- the list of what is in something (or in the chest). The world goes on while it is open.
func open_panel(it: Dictionary) -> void:
	panel = it
	pick = 0
	find_t = 0.0
	craft_open = false
	hud.craft_panel.visible = false
	p.build = false
	if it.kind == "loot" and not it.ref.has("seen"): it.ref.seen = {}
	sfx.pickup()

func close_panel() -> void:
	panel = null

## Rows of the open list: what was found so far, or everything in the bag and the chest.
func rows() -> Array:
	if panel.kind == "chest": return ITEMS.keys().filter(func(k): return p.get(k) + chest.get(k, 0) > 0)
	return ITEMS.keys().filter(func(k): return panel.ref.seen.get(k, 0) > 0)

func _update_panel(dt: float) -> void:
	if panel == null: return
	if drone_on or p.hp <= 0 or mode != "play" or dist_to(panel.x, panel.z) > 2.8 + (0.8 if panel.r > 3 else 0.0):
		close_panel()
		return
	if panel.kind == "chest": return
	var s: Dictionary = panel.ref
	for k in ITEMS:   # one more thing turns up
		if s.seen.get(k, 0) < s.loot.get(k, 0):
			find_t += dt
			if find_t >= FIND_T:
				find_t = 0.0
				s.seen[k] = s.loot[k] if k == "ammo" or s.name in ["logs", "scrap"] else s.seen.get(k, 0) + 1
				sfx.noise(0.12, 900, 0.04)
			return
	if s.loot.is_empty(): close_panel()

## Move n of k from what is open into the bag; n < 0 puts them in the chest.
func shift_item(k: String, n: int) -> bool:
	var is_chest: bool = panel.kind == "chest"
	var box: Dictionary = chest if is_chest else panel.ref.loot
	if n > 0:
		n = mini(n, box.get(k, 0) if is_chest else panel.ref.seen.get(k, 0))
		n = mini(n, room_for(k))
	else:
		n = -mini(-n, p.get(k))
	if n == 0: return false
	p.set(k, p.get(k) + n)
	box[k] = box.get(k, 0) - n
	if box[k] <= 0: box.erase(k)
	if not is_chest: panel.ref.seen[k] -= n
	return true

## Keys while a list is open. Returns false for keys it does not use.
func panel_key(k: int) -> bool:
	var list := rows()
	var all := 999 if held(KEY_SHIFT) else 1
	pick = clampi(pick, 0, maxi(0, list.size() - 1))
	if k >= KEY_1 and k <= KEY_9:
		if k - KEY_1 < list.size(): pick = k - KEY_1
		return true
	var ok := false
	match k:
		KEY_Q, KEY_TAB:
			close_panel()
			return true
		KEY_E:
			if list.size():
				ok = shift_item(list[pick], -all if panel.kind == "chest" else (999 if list[pick] == "ammo" else all))
		KEY_R:
			if panel.kind == "chest": ok = list.size() > 0 and shift_item(list[pick], all)
			else:
				for i in list: ok = shift_item(i, 999) or ok
		KEY_F:
			if panel.kind != "chest": return false
			for i in ["wood", "scrap", "cloth"]: ok = shift_item(i, -999) or ok
		_: return false
	if ok: sfx.pickup()
	else:
		sfx.click()
		if panel.kind != "chest" and list.size(): say("ROHAN", "I can't carry any more.")
	if panel.kind == "loot" and panel.ref.loot.is_empty(): close_panel()
	return true

func panel_text() -> String:
	var list := rows()
	pick = clampi(pick, 0, maxi(0, list.size() - 1))
	var kg := load_kg()
	var t := ""
	if panel.kind == "chest":
		t = "[b]CHEST[/b]  bag / chest\n"
	else:
		t = "[b]%s[/b]\n" % (panel.ref.place if panel.ref.has("house") else panel.ref.name).to_upper()
	for i in list.size():
		var k: String = list[i]
		var n := "%d / %d" % [p.get(k), chest.get(k, 0)] if panel.kind == "chest" else "x%d" % panel.ref.seen[k]
		t += "[color=#%s]%s%d  %s  %s[/color]  [font_size=11]%s kg each[/font_size]\n" % ["8dffb0" if i == pick else "dddddd", "> " if i == pick else "   ", i + 1, ITEMS[k][0], n, ITEMS[k][1]]
	if panel.kind == "chest" and list.is_empty(): t += "Empty.\n"
	if panel.kind == "loot" and ITEMS.keys().any(func(k): return panel.ref.seen.get(k, 0) < panel.ref.loot.get(k, 0)): t += "[color=#aaaaaa]   searching...[/color]\n"
	t += "Bag [color=#%s]%.1f kg[/color]  (slow above %d, full at %d)\n" % ["ffb35a" if kg > p.bag_kg else "8dffb0", kg, p.bag_kg, p.bag_kg + OVER]
	return t + "[font_size=11]%s[/font_size]" % ("Wheel choose · E put in · R take out · Shift all of it · F put away wood, scrap, cloth · Q close" if panel.kind == "chest" else "Wheel choose · E take one · R take all · Q close")

## Test helper: wait until everything is found, then take it.
func take_all() -> void:
	if panel == null: return
	for i in 200:
		frame(0.05)
		if panel == null or ITEMS.keys().all(func(k): return panel.ref.seen.get(k, 0) >= panel.ref.loot.get(k, 0)): break
	if panel != null: key(KEY_R)

## Test helper: room cells (0.2 m) you can walk to from the doorway.
func walkable(h: Dictionary) -> Dictionary:
	var seen := {Vector2i(0, 17): true}
	var todo: Array = [Vector2i(0, 17)]
	var b := Player.new()
	while todo.size():
		var c: Vector2i = todo.pop_back()
		for o in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
			var n: Vector2i = c + o
			if seen.has(n) or absi(n.x) > 18 or n.y > 17 or n.y < -16: continue
			b.x = h.x + n.x * 0.2; b.z = h.z + n.y * 0.2
			var at := Vector2(b.x, b.z)
			W.collide(b, 0.4)
			if at.distance_to(Vector2(b.x, b.z)) < 0.02:
				seen[n] = true
				todo.append(n)
	return seen

## Test helper: stand on a walkable cell where looking at the thing offers to move it.
func reach_spot(s: Dictionary, cells: Dictionary) -> bool:
	for c in cells:
		p.x = s.house.x + c.x * 0.2; p.z = s.house.z + c.y * 0.2
		if dist_to(s.x, s.z) > 1.7: continue
		face(s.x, s.z)
		var it = near_inter()
		if it and it.kind == "loot" and is_same(it.ref, s): return true
	return false

## Has to be held? Something already opened only needs a tap.
func holds(it: Dictionary) -> bool:
	if it.kind != "loot": return it.has("hold")
	return not salvage(it.ref).is_empty() or not (it.ref.done or it.ref.get("locked", false) and not p.crowbar)

func hold_time(it: Dictionary) -> float:
	return BREAK_T if it.kind == "loot" and it.ref.done else it.hold

## Searched and emptied: [name, loot] for breaking it up, or [] when there is nothing to break.
func salvage(s: Dictionary) -> Array:
	if not s.done or s.loot.size() or s.get("broken", false) or (s.has("lock") and not (s.lock.done and s.lock.loot.is_empty())): return []
	return SALVAGE.get(s.get("place", s.name), [])

func near_inter():
	var best = null
	var bd := 1e9
	for it in inter:
		var q = inter_pos(it)
		if q == null:
			continue
		var d := dist_to(q.x, q.y)
		if it.kind == "loot" and it.ref.has("house"):   # a room is full of things: you move the one you look at
			var f := facing(q.x, q.y)
			if f > 0.9: continue
			d += f
		if d < it.r + (0.9 if it.kind == "loot" and it.ref.has("house") else 0.0) and d < bd and inter_label(it) != "":
			if it.kind in ["note", "zoya", "siren", "heli"]:   # bodies lying around never hide the story
				return it
			best = it
			bd = d
	return best

# ---------- item crafting ----------
func near_fire() -> bool:
	for s in structs:
		if s.id == "fire" and dist(s, p) < 4:
			return true
	return false

func shop_fixed() -> bool:
	return structs.any(func(s): return s.id == "bench" and s.x == World.SHOP.x and s.z == World.SHOP.y)

func near_bench() -> bool:
	for s in structs:
		if s.id == "bench" and dist(s, p) < 4:
			return true
	return false

func can_craft(c: Dictionary) -> bool:
	if (c.id == "axe" and p.sharp) or (c.id == "silencer" and p.silencer) or (c.id == "bag" and p.bag_kg > 20):
		return false
	return can_pay(c.cost) and (not c.get("fire", false) or near_fire()) and (not c.get("bench", false) or near_bench())

func craft(i: int) -> void:
	var c: Dictionary = CRAFT[i]
	if not can_craft(c):
		sfx.click()
		if c.get("fire", false) and not near_fire(): say("ROHAN", "I need a campfire to cook on.")
		elif c.get("bench", false) and not near_bench(): say("ROHAN", "I need a workbench for that.")
		elif c.id == "axe" and p.sharp: say("ROHAN", "The axe is already sharp.")
		elif c.id == "silencer" and p.silencer: say("ROHAN", "The rifle already has one.")
		elif c.id == "bag" and p.bag_kg > 20: say("ROHAN", "I already have the bigger bag.")
		else: say("ROHAN", "Not enough for that: %s." % cost_txt(c.cost))
		return
	pay(c.cost)
	match c.id:
		"lure": p.lures += 1
		"ammo": p.ammo += 3
		"bandage": p.med += 1
		"meal": p.meals += 1
		"axe": p.sharp = true
		"cloth_bandage": p.med += 1
		"silencer": p.silencer = true
		"bag": p.bag_kg = 30.0
		"bomb": p.bombs += 1
	sfx.hammer()
	emit_sound(p.x, p.z, 4, true)   # crafting is quiet, but not silent

## T: throw a lure bottle. Where it lands, a clink is heard 20 m around — zombies go there, not to you.
func throw_lure() -> void:
	if p.lures <= 0:
		say("ROHAN", "No lure bottles. Craft one (Tab): 1 scrap.")
		return
	p.lures -= 1
	if drone_on:
		drop_from_drone(false)
		return
	var fwd := Vector3(sin(p.a) * cos(p.pitch), sin(p.pitch), cos(p.a) * cos(p.pitch))
	var b := W.add_mesh(W.box_mesh(0.08, 0.22, 0.08), W.M.glass, p.x, 1.5, p.z)
	throws.append({m = b, v = fwd * 11.0 + Vector3(0, 4.5, 0)})
	sfx.tone(300, 500, 0.15, 0.05)

func drop_from_drone(bomb: bool) -> void:
	var m := W.add_mesh(W.box_mesh(0.25, 0.45, 0.25) if bomb else W.box_mesh(0.08, 0.22, 0.08), W.std(0x5a2a20) if bomb else W.M.glass, drone_x, 8.6, drone_z)
	throws.append({m = m, v = Vector3.ZERO, bomb = bomb})
	sfx.click()

func explode(x: float, z: float) -> void:
	for zb in zs:
		if Vector2(zb.x - x, zb.z - z).length() < 4:
			zb.hp = 0
	if dist_to(x, z) < 4:
		p.hp -= 60
		hud.flash_hurt()
	sfx.gun()
	sfx.noise(1.2, 250, 1.0)
	burst(x, 0.4, z, 0xff9a3a, 18, 5)
	burst(x, 0.3, z, 0x3a342c, 22, 4)
	shake(0.3 * clampf(1 - dist_to(x, z) / 60, 0, 1))
	emit_sound(x, z, 40, true)

func _update_throws(dt: float) -> void:
	for i in range(throws.size() - 1, -1, -1):
		var t: Dictionary = throws[i]
		t.v.y -= 12 * dt
		t.m.position += t.v * dt
		t.m.rotation.x += dt * 12
		if t.m.position.y <= 0.05:
			var x: float = t.m.position.x
			var z: float = t.m.position.z
			if t.get("bomb", false):
				explode(x, z)
			else:
				sfx.noise(0.25, 3500, 0.5, true)
				sfx.tone(2400, 1800, 0.2, 0.15)
				burst(x, 0.2, z, 0x9ec3d6, 8)
				emit_sound(x, z, 20)
			t.m.queue_free()
			throws.remove_at(i)

# ---------- save / load (user:// is the browser's storage in the web build) ----------
func has_save() -> bool:
	return FileAccess.file_exists(save_path)

func save_game(manual := false) -> void:
	if mode != "play" or testing and not manual:
		return
	var pd := {}
	for k in P_INT + P_FLOAT:
		pd[k] = p.get(k)
	pd.sharp = p.sharp
	pd.silencer = p.silencer
	pd.bag_kg = p.bag_kg
	pd.crowbar = p.crowbar
	var d := {v = 1, stash = [], step = step, cp = cp, cp_save = cp_save, hour = hour, day = day, kills = kills, drone_bat = drone_bat, p = pd,
		fences = built_fences, chest = chest, left = {}, broken = [], structs = [], felled = [], crops = [], houses = [], pickups = [], cars = []}
	for s in structs:
		d.structs.append([s.id, s.x, s.z, s.get("water", 0.0), s.get("uses", 0)])
	for i in W.trunks.size():
		if W.trunks[i].felled: d.felled.append(i)
	for i in W.crops.size():
		if W.crops[i].gone: d.crops.append(i)
	for i in W.houses.size():
		if W.houses[i].searched: d.houses.append(i)
	for i in W.pickups.size():
		if W.pickups[i].taken: d.pickups.append(i)
	for i in W.cars.size():
		if W.cars[i].done: d.cars.append(i)
	for i in W.stash.size():
		if W.stash[i].done:
			d.stash.append(i)
			if W.stash[i].get("broken", false): d.broken.append(i)
			if W.stash[i].loot.size(): d.left[str(i)] = W.stash[i].loot   # opened, but not emptied
	var f := FileAccess.open(save_path, FileAccess.WRITE)
	if f == null:
		return
	f.store_string(JSON.stringify(d))
	f.close()
	hud.set_heard("Game saved")
	heard_t = 1.2

## JSON turns every number into a float.
static func ints(L: Dictionary) -> Dictionary:
	var out := {}
	for k in L: out[k] = int(L[k])
	return out

func load_game() -> bool:
	var f := FileAccess.open(save_path, FileAccess.READ)
	if f == null:
		return false
	var d = JSON.parse_string(f.get_as_text())
	f.close()
	if not (d is Dictionary) or not d.has("p"):
		return false
	hud.screen.visible = false
	hud.hud.visible = true
	mode = "play"
	cp_save = d.cp_save
	if cp_save is Dictionary:
		for k in cp_save:
			if k != "hour" and k in P_INT: cp_save[k] = int(cp_save[k])
		cp_save.chest = ints(cp_save.get("chest", {}))
	reset_world(int(d.cp))
	if int(d.step) != step:
		go(int(d.step))
		for z in zs.filter(func(q): return q.horde):   # the checkpoint was already cleared
			z.P.g.queue_free()
			zs.erase(z)
	lines.clear()
	card = 0
	hud.card.modulate.a = 0
	# the world as you left it
	for fe in d.fences:
		if not W.fence_at(fe[0], fe[1], fe[2]):
			if fe[2]: W.fence_seg(fe[0] - 2, fe[1], fe[0] + 2, fe[1], fe[3])
			else: W.fence_seg(fe[0], fe[1] - 2, fe[0], fe[1] + 2, fe[3])
			built_fences.append(fe)
	for s in d.structs:
		if structs.any(func(o): return o.x == s[1] and o.z == s[2]): continue   # already standing
		var st := place_struct(s[0], s[1], s[2])
		if st.has("water"): st.water = s[3]
		if st.has("uses"): st.uses = int(s[4])
	for i in d.felled:
		if not W.trunks[int(i)].felled: W.fell_tree(W.trunks[int(i)])
	var gone := []
	for i in d.crops:
		gone.append(W.crops[int(i)])
	W.harvest(gone)
	for i in d.houses:
		W.houses[int(i)].searched = true
		for s in W.houses[int(i)].spots: s.done = true   # saves from before houses were searched piece by piece
	for i in d.pickups:
		W.pickups[int(i)].taken = true
		W.pickups[int(i)].node.visible = false
	for i in d.cars: W.cars[int(i)].done = true
	for i in d.get("stash", []): W.stash[int(i)].done = true
	for i in W.stash.size():
		if W.stash[i].done:
			W.stash[i].loot = ints(d.get("left", {}).get(str(i), {}))
			W.stash[i].erase("seen")
			W.open_lock(W.stash[i])
	chest = ints(d.get("chest", {}))
	for h in W.houses:
		for s in h.spots:
			if s.done: W.move_spot(s, 1.0)
	for i in d.get("broken", []): W.break_spot(W.stash[int(i)])
	for k in P_INT: p.set(k, int(d.p.get(k, 0)))
	for k in P_FLOAT: p.set(k, float(d.p.get(k, 100.0)))
	p.sharp = d.p.sharp
	p.silencer = d.p.get("silencer", false)
	p.bag_kg = d.p.get("bag_kg", 20.0)
	p.crowbar = d.p.get("crowbar", false)
	hour = d.hour
	day = int(d.day)
	kills = int(d.kills)
	drone_bat = d.drone_bat
	W.barn_door.visible = step < 2
	W.barn_opening.visible = step >= 2
	if not testing:
		capture()
	hud.set_heard("Saved game loaded")
	heard_t = 1.5
	return true

# ---------- base pieces ----------
func place_struct(id: String, x: float, z: float) -> Dictionary:
	var st := {id = id, x = x, z = z}
	match id:
		"spikes":
			st.g = W.model("spike_trap", x, z)
			st.uses = 10
		"barrel":
			st.g = W.model("rain_barrel", x, z)
			st.water = 0.0
			var wn := World.meshes_colored(st.g, 0x9ec3d6)
			st.water_node = wn[0] if wn.size() else null
			W.add_col(x, z, 0.9, 0.9)
			inter.append({kind = "barrel", x = x, z = z, r = 1.8, ref = st})
		"fire":
			st.g = W.model("campfire", x, z)
			W.scan("stone_fire_pit", 0, 0, 0, 0.75, st.g)
			var fl := World.meshes_colored(st.g, 0xffa030)
			st.flame = fl[0] if fl.size() else null
			st.light = W.fire_lights[fires()]
			st.light.position = Vector3(x, 1, z)
		"bench":
			st.g = W.scan("new/table_wooden_kitchen", x, z, 0)
			W.add_col(x, z, 1.2, 0.8)
	structs.append(st)
	W.shop_broken.visible = not shop_fixed()
	return st

func fires() -> int:
	var n := 0
	for o in structs:
		if o.id == "fire": n += 1
	return n

# ---------- reset to a checkpoint (built fences and felled trees stay — that's your work) ----------
func reset_world(c: int) -> void:
	for z in zs:
		z.P.g.queue_free()
	for d in dead:
		d.z.P.g.queue_free()
		inter.erase(d.get("it"))
	zs.clear()
	dead.clear()
	var sv = cp_save if c and cp_save else null
	rain = 0
	rain_on = false
	w_t = 150
	lines.clear()
	line = null
	line_t = 0
	gap_t = 0
	step_t = 0
	gen_on = false
	sfx.gen_on = false
	gen_t = 0
	alarm = 0
	alarm_t = 0
	alarm_b = 0
	heli_t = 0
	flare_t = 0
	wave2 = false
	card = 0
	hold_t = 0
	heard_t = 0
	kills = 0
	hour = sv.hour if sv else 8.0
	day = {0: 1, 7: 2, 12: 4}.get(c, 3)
	drone_t = 0
	shake_v = 0
	p.x = 12.0 if c else 10.0
	p.z = 14.5 if c else 16.0
	p.a = -PI / 2.0 - 0.4   # face north-west, toward the barn, not into the house wall
	p.pitch = -0.1
	p.hp = 100
	p.cd = 0
	axe_due = false
	close_panel()
	p.crouch = false
	p.build = false
	if sv:
		for k in ["ammo", "med", "wood", "scrap", "water", "food", "hunger", "thirst", "cloth", "lures", "meals", "bombs"]:
			if sv.has(k): p.set(k, sv[k])
		chest = sv.get("chest", {}).duplicate()
	else:
		chest = {}
		p.ammo = 5; p.med = 1; p.wood = 0; p.scrap = 0; p.water = 0; p.food = 0; p.hunger = 70; p.thirst = 80
	p.hunger = maxf(p.hunger, 50)
	p.thirst = maxf(p.thirst, 50)
	set_drone(false)
	drone_bat = 40
	W.barn_door.visible = c == 0
	W.barn_opening.visible = c != 0
	W.heli.visible = false
	W.flare_light.light_energy = 0
	W.truck_light_mat.albedo_color = Color("666655")
	# fixed zombie population: same every time for a fair checkpoint
	var r := RandomNumberGenerator.new()
	r.seed = 99
	seed(99)
	for i in 10:
		var a := r.randf() * TAU
		var d := 4 + r.randf() * 12
		spawn_zombie(PF.x + cos(a) * d, PF.y + sin(a) * d)
	for i in 8:
		var a := r.randf() * TAU
		var d := 50 + r.randf() * 14
		spawn_zombie(cos(a) * d, sin(a) * d)
	for i in 30:
		var a := r.randf() * TAU
		var d := 65 + r.randf() * 120
		if World.lake_d(cos(a) * d, sin(a) * d) > 3:
			spawn_zombie(cos(a) * d, sin(a) * d)
	for h in W.houses:
		for i in 2:
			var a := r.randf() * TAU
			var d := 7 + r.randf() * 8
			spawn_zombie(h.x + cos(a) * d, h.z + sin(a) * d)
	randomize()
	go(c)

func set_drone(on: bool) -> void:
	drone_on = on
	drone_armed = on and p.bombs > 0
	drone_g.visible = on
	drone_x = p.x
	drone_z = p.z
	for z in zs:
		z.mark.visible = on
	p_mark.visible = on
	hud.drone_ui.visible = on
	hud.cross_on = not on
	cam.fov = 45 if on else 72

# ---------- modes ----------
func start_cine() -> void:
	mode = "cine"
	cine_t = 0
	hud.screen.visible = false
	reset_world(0)
	lines.clear()
	card = 0
	hud.card.modulate.a = 0
	hud.skip_btn.visible = true

func start_play() -> void:
	hud.skip_btn.visible = false
	hud.cine.modulate.a = 0
	hud.hud.visible = true
	hud.screen.visible = false
	mode = "play"
	reset_world(0)
	if not testing and not shooting:
		get_window().grab_focus()
		capture()

func update_cine(dt: float) -> void:
	cine_t += dt
	var i := floori(cine_t / 3.4)
	if i >= CINE.size():
		start_play()
		return
	var c: Array = CINE[i]
	hud.cine.text = c[0]
	hud.cine.add_theme_color_override("font_color", c[1] if c.size() > 1 else Color.WHITE)
	hud.cine.modulate.a = 1.0 if fmod(cine_t, 3.4) < 2.9 else 0.0
	var a := cine_t * 0.06 + 0.6
	cam.look_at_from_position(Vector3(cos(a) * 70, 48, sin(a) * 70), Vector3.ZERO)

func ending(stayed: bool) -> void:
	mode = "end"
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	gen_on = false
	sfx.gen_on = false
	hud.hud.visible = false
	hud.show_screen([["THE SIREN" if stayed else "THE EMPTY SEAT", 84, Color.WHITE],
		["The helicopter left with Zoya on board, and every dead thing in the valley walked to the farm.\nBy noon the battery ran out. In the quiet, behind his fence, Rohan heard the radio say his name." if stayed
			else "The farm shrank beneath the helicopter until it was a green square in a grey world.\nThere was an empty seat beside him. Some nights, in the quiet, Rohan still listens for a voice on the radio.", 18],
		["Zombies put down: %d · Shots fired: %d · Times you made noise: %d" % [kills, p.shots, p.noises], 13, Color(0.53, 0.53, 0.53)],
		["Click to play again", 13, Color(0.53, 0.53, 0.53)]])

func die() -> void:
	mode = "dead"
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	gen_on = false
	sfx.gen_on = false
	alarm = 0
	hud.show_screen([["ROHAN DIDN'T MAKE IT", 72, Color("ee3333")], ["%s — %s" % [STEPS[cp].chap, STEPS[cp].title], 18], ["Click to retry from the start of the chapter", 13, Color(0.53, 0.53, 0.53)]])

func screen_click() -> void:
	if mode == "title":
		start_cine()
	elif mode == "dead":
		hud.screen.visible = false
		mode = "play"
		reset_world(cp)
		capture()
	elif mode == "end":
		get_tree().reload_current_scene()

# ---------- input ----------
func capture() -> void:
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	capture_ms = Time.get_ticks_msec()

func _unhandled_input(e: InputEvent) -> void:
	if shooting: return
	if e is InputEventMouseMotion:
		# skip the jump the OS reports right after the mouse is captured
		if Input.mouse_mode == Input.MOUSE_MODE_CAPTURED and not drone_on and mode == "play" and Time.get_ticks_msec() > capture_ms + 150:
			p.a -= e.relative.x * 0.0025
			p.pitch = clampf(p.pitch - e.relative.y * 0.0025, -1.3, 1.2)
	elif e is InputEventMouseButton:
		if e.pressed:
			if mode in ["title", "dead", "end"] and e.button_index == MOUSE_BUTTON_LEFT:
				screen_click()
				return
			if mode == "cine" and e.button_index == MOUSE_BUTTON_LEFT:   # click anywhere skips the intro
				start_play()
				return
			if mode != "play":
				return
			if Input.mouse_mode != Input.MOUSE_MODE_CAPTURED:
				capture()   # first click only grabs the mouse
				return
			if e.button_index == MOUSE_BUTTON_LEFT:
				mouse_down = true
			elif panel != null and e.button_index in [MOUSE_BUTTON_WHEEL_DOWN, MOUSE_BUTTON_WHEEL_UP]:
				pick = posmod(pick + (1 if e.button_index == MOUSE_BUTTON_WHEEL_DOWN else -1), maxi(1, rows().size()))
			elif p.build and e.button_index == MOUSE_BUTTON_WHEEL_DOWN:
				p.piece = (p.piece + 1) % PIECES.size()
			elif p.build and e.button_index == MOUSE_BUTTON_WHEEL_UP:
				p.piece = (p.piece + PIECES.size() - 1) % PIECES.size()
		elif e.button_index == MOUSE_BUTTON_LEFT:
			mouse_down = false
	elif e is InputEventKey and e.pressed and not e.echo:
		key(e.physical_keycode if e.physical_keycode != KEY_NONE else e.keycode)

func key(k: int) -> void:
	if k == KEY_ESCAPE:
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
		mouse_down = false
		return
	if mode == "cine" and k in [KEY_ENTER, KEY_SPACE]:
		start_play()
		return
	if mode == "title" and k == KEY_L and has_save():
		load_game()
		return
	if mode != "play":
		return
	if panel != null and panel_key(k):
		return
	if craft_open and k >= KEY_1 and k <= KEY_9:
		craft(k - KEY_1)
		return
	match k:
		KEY_TAB:
			craft_open = not craft_open
			hud.craft_panel.visible = craft_open
		KEY_T: throw_lure()
		KEY_K: save_game(true)
		KEY_ENTER, KEY_KP_ENTER:   # skip the current dialogue line
			if line != null:
				line_t = 0
				gap_t = 0
		KEY_C: p.crouch = not p.crouch
		KEY_V:
			if drone_on: set_drone(false)
			elif drone_bat > 5: set_drone(true)
			else: say("ROHAN", "Drone battery is too low. Give it a moment.")
		KEY_1: p.weapon = 0
		KEY_2:
			p.weapon = 1
			p.build = false
		KEY_3:
			if p.crowbar:
				p.weapon = 2
				p.build = false
		KEY_Q:
			if p.med > 0 and p.hp < 100:
				p.med -= 1
				p.hp = minf(100, p.hp + 45)
				sfx.pickup()
		KEY_F:
			if p.water > 0 and p.thirst < 98:
				p.water -= 1
				p.thirst = minf(100, p.thirst + 40)
				sfx.drink()
			elif not p.water: say("ROHAN", "No water left. Search a house, or drink at the lake.")
		KEY_G:
			if p.meals > 0 and p.hunger < 98:
				p.meals -= 1
				p.hunger = minf(100, p.hunger + 80)
				p.hp = minf(100, p.hp + 15)
				sfx.pickup()
			elif p.food > 0 and p.hunger < 98:
				p.food -= 1
				p.hunger = minf(100, p.hunger + 40)
				sfx.pickup()
			elif not p.food: say("ROHAN", "Nothing to eat. Houses or the crop field.")
		KEY_R:
			if p.build: p.piece = (p.piece + 1) % PIECES.size()
		KEY_B:
			p.build = not p.build
			if p.build: p.weapon = 0
		KEY_E:
			var it = near_inter()
			if it and not holds(it):
				inter_act(it)

const AXE_T := 0.7      # one full swing
const AXE_HIT := 0.3    # when the blade lands
var axe_due := false    # swinging, not landed yet
var axe_bite := false   # it hit something: the blade sticks for a moment

## The blade lands: zombies first, then the nearest tree you face.
func axe_lands() -> void:
	var hit := false
	for z in zs:
		var d := dist(z, p)
		if d < 1.9 and facing(z.x, z.z) < 0.9:
			z.hp -= 1
			z.hit_t = 0.15
			var push := 1.6 if p.weapon == 2 else 0.8   # the crowbar shoves them back further
			z.x += (z.x - p.x) / d * push
			z.z += (z.z - p.z) / d * push
			hit = true
			burst(z.x, 1.3, z.z, 0x5a1010, 7)
	axe_bite = hit
	if hit:
		sfx.thunk()
		emit_sound(p.x, p.z, 5, true)
		shake(0.06)
	elif p.weapon == 0:
		var t = null
		var td := 1e9
		for c in W.trunks:
			var d := dist_to(c.x, c.z)
			if not c.felled and d < 1.4 + 0.35 * c.s and d < td and facing(c.x, c.z) < 0.8:
				t = c
				td = d
		if t:
			axe_bite = true
			t.hp -= 2 if p.sharp else 1
			sfx.chop()
			emit_sound(t.x, t.z, 12, true)
			shake(0.04)
			burst(t.x - sin(p.a) * 0.35 * t.s, 1.1, t.z - cos(p.a) * 0.35 * t.s, 0xc8a070, 6)
			if t.hp <= 0:
				W.fell_tree(t, true, Vector2(t.x - p.x, t.z - p.z))
				take_or_drop({wood = 3}, t.x, t.z, "logs")
				sfx.noise(0.8, 300, 0.6)
				shake(0.1)
				burst(t.x, 2.6 * t.s, t.z, 0x6e6a62 if t.dead else 0x6fae42, 16, 3)

## Where the axe is held (grip) and how: `up` runs along the handle to the head, `edge` is where the blade points.
func axe_pose(grip: Vector3, up: Vector3, edge: Vector3) -> Transform3D:
	var y := up.normalized()
	var x := (edge - y * edge.dot(y)).normalized()
	return Transform3D(Basis(x, y, x.cross(y)), grip)

## A real chop: back over the right shoulder, then the head comes round in an arc with the edge leading,
## bites (or swings through on a miss), and is pulled back to rest.
func swing_axe(t: float) -> void:
	var rest := axe_pose(Vector3(-0.03, -0.03, 0.0), Vector3(-0.22, 0.92, -0.3), Vector3(-0.6, -0.1, -0.6))
	var back := axe_pose(Vector3(0.08, 0.12, 0.02), Vector3(0.5, 0.75, 0.35), Vector3(-0.6, 0.5, -0.35))
	var land := axe_pose(Vector3(-0.1, -0.02, -0.06), Vector3(-0.62, 0.42, -0.66), Vector3(-0.6, -0.8, 0.0))
	var past := land if axe_bite else axe_pose(Vector3(-0.26, -0.16, -0.04), Vector3(-0.88, -0.1, -0.45), Vector3(-0.2, -0.95, 0.1))
	var q := rest
	if t < 0.2: q = rest.interpolate_with(back, smoothstep(0.0, 0.2, t))
	elif t < AXE_HIT: q = back.interpolate_with(land, pow((t - 0.2) / (AXE_HIT - 0.2), 1.8))
	elif t < 0.42: q = land.interpolate_with(past, 1.0 - pow(1.0 - (t - AXE_HIT) / 0.12, 2.0))
	elif t < AXE_T: q = past.interpolate_with(rest, smoothstep(0.42, AXE_T, t))
	if axe_bite and t < 0.42: q.basis = Basis(Vector3.FORWARD, sin(t * 110.0) * 0.05 * (0.42 - t) / 0.12) * q.basis
	axe.transform = Transform3D(q.basis, q.origin - q.basis * fist.position)
	# the forearm always runs from the fist back to the elbow, whatever the wrist does
	forearm.basis = q.basis.inverse() * Basis.looking_at(Vector3(0.14, -0.42, 0.34) + q.origin * 0.4 - q.origin)

# ---------- game feel ----------
func burst(x: float, y: float, z: float, color: int, n: int, spd := 2.5) -> void:
	for i in n:
		if parts.size() >= 160:
			return
		var m := W.add_mesh(part_mesh, W.std(color), x, y, z)
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		parts.append({m = m, v = Vector3(randf_range(-1, 1) * spd, randf_range(1, 3.5), randf_range(-1, 1) * spd), t = 0.0})

# ---------- update ----------
func update(dt: float) -> void:
	step_t += dt
	step_tick(step, dt)
	if mode != "play" and mode != "reel":
		return
	# clock: 40 s per hour. The story's daytime tasks never run into the night.
	hour += dt / 40.0
	if hour >= 24:
		hour -= 24
		day += 1
	if step < 6 or (step >= 7 and step <= 10) or (step >= 16 and step <= 20):
		hour = minf(hour, 16)
	elif step == 15:
		hour = minf(hour, 4.5)
	# weather: rain comes and goes. It covers noise (emit_sound) and fills rain barrels.
	w_t -= dt
	if w_t <= 0:
		rain_on = not rain_on and randf() < 0.5
		w_t = randf_range(90, 200) if rain_on else randf_range(120, 300)
		if rain_on: say("ROHAN", "Rain. Good — it covers my noise.")
	rain = clampf(rain + (dt if rain_on else -dt) * 0.15, 0, 1)
	# needs
	p.thirst = maxf(0, p.thirst - dt * 0.1)
	p.hunger = maxf(0, p.hunger - dt * 0.07)
	if p.thirst <= 0 or p.hunger <= 0:
		p.hp -= dt * 0.8
	# movement
	var want_sprint := held(KEY_SHIFT) and not p.crouch and not drone_on
	if p.stam <= 1: p.winded = true
	elif p.stam > 30: p.winded = false
	var sprint := want_sprint and not p.winded
	var moving_now := held(KEY_W) or held(KEY_S) or held(KEY_A) or held(KEY_D) or held(KEY_UP) or held(KEY_DOWN) or held(KEY_LEFT) or held(KEY_RIGHT)
	p.stam = clampf(p.stam + (-20.0 if sprint and moving_now else (6.0 if moving_now else 14.0)) * dt, 0, 100)
	if p.winded and moving_now and int(clock_t * 2.0) != int((clock_t - dt) * 2.0):
		sfx.noise(0.35, 300, 0.05)   # out of breath
	var sp := 2.1 if p.crouch else 7.0 if sprint else 4.2
	sp *= lerpf(1.0, 0.55, clampf((load_kg() - p.bag_kg) / OVER, 0.0, 1.0))   # too much in the bag
	var fw := (1.0 if held(KEY_W) or held(KEY_UP) else 0.0) - (1.0 if held(KEY_S) or held(KEY_DOWN) else 0.0)
	var st := (1.0 if held(KEY_D) or held(KEY_RIGHT) else 0.0) - (1.0 if held(KEY_A) or held(KEY_LEFT) else 0.0)
	var l := Vector2(fw, st).length()
	var fx := sin(p.a)
	var fz := cos(p.a)    # forward; right = (-fz, fx)
	if drone_on:
		# WASD flies the drone (screen up = -z); Rohan stands still and is exposed
		drone_t += dt
		if l > 0:
			drone_x += st / l * 12 * dt
			drone_z -= fw / l * 12 * dt
		var dd := Vector2(drone_x - p.x, drone_z - p.z).length()
		if dd > 70:
			drone_x = p.x + (drone_x - p.x) / dd * 70
			drone_z = p.z + (drone_z - p.z) / dd * 70
		drone_bat -= dt
		if drone_bat <= 0:
			set_drone(false)
			say("ROHAN", "Drone battery dead — it's flying itself home.")
	else:
		drone_bat = minf(40, drone_bat + dt * 0.5)
		var tvx := (fx * fw - fz * st) / l * sp if l > 0 else 0.0
		var tvz := (fz * fw + fx * st) / l * sp if l > 0 else 0.0
		var acc := 1.0 - exp(-dt * (10.0 if l > 0 else 8.0))
		p.vx = lerpf(p.vx, tvx, acc)
		p.vz = lerpf(p.vz, tvz, acc)
		p.x += p.vx * dt
		p.z += p.vz * dt
		var spd_now := Vector2(p.vx, p.vz).length()
		p.walk += dt * spd_now * 2.2
		p.roll = lerpf(p.roll, -st * 0.018 * spd_now / 4.2, 1.0 - exp(-dt * 6.0))
		# only sprinting makes footstep noise (10 m); walking and crouching are silent
		if l > 0 and not p.crouch:
			p.step_snd -= dt
			if p.step_snd <= 0:
				p.step_snd = 0.4 if sprint else 0.55
				sfx.step_on(absf(p.x) < 3.2 or absf(p.z) < 3.2, 1.0 if sprint else 0.35)
				if sprint: emit_sound(p.x, p.z, 10, true)
	W.collide(p, 0.4)
	var edge := Vector2(p.x, p.z)   # the hills around the valley are the edge of the map
	if edge.length() > 200:
		edge = edge.normalized() * 200
		p.x = edge.x; p.z = edge.y
		if Time.get_ticks_msec() - edge_ms > 15000:
			edge_ms = Time.get_ticks_msec()
			say("ROHAN", "Too far from home. The hills are full of them.")
	# build mode: ghost 3 m ahead, snapped to the fence grid, running across your view
	ghost_spot = null
	var pc: Dictionary = PIECES[p.piece]
	if p.build and not drone_on:
		var ok := false
		if pc.h > 0:
			var horiz := absf(fz) >= absf(fx)
			var g := World.snap_fence(p.x + fx * 3, p.z + fz * 3, horiz)
			var x0 := g.x - (2.0 if horiz else 0.2)
			var x1 := g.x + (2.0 if horiz else 0.2)
			var z0 := g.y - (0.2 if horiz else 2.0)
			var z1 := g.y + (0.2 if horiz else 2.0)
			var blocked: bool = W.fence_at(g.x, g.y, horiz) or W.any_col_overlaps(x0, z0, x1, z1, true) or World.lake_d(g.x, g.y) < 2
			ok = not blocked and can_pay(pc.cost)
			ghost.position = Vector3(g.x, pc.h / 2.0, g.y)
			ghost.rotation.y = 0.0 if horiz else PI / 2.0
			ghost.scale = Vector3(1, pc.h / 1.2, 1)
			if ok: ghost_spot = {cx = g.x, cz = g.y, horiz = horiz}
		else:      # small pieces: 2.5 m ahead on a 1 m grid
			var gx := roundf(p.x + fx * 2.5)
			var gz := roundf(p.z + fz * 2.5)
			var blocked: bool = W.any_col_overlaps(gx - 0.6, gz - 0.6, gx + 0.6, gz + 0.6, false) or World.lake_d(gx, gz) < 2 or (pc.id == "fire" and fires() >= W.fire_lights.size())
			for o in structs:
				if Vector2(o.x - gx, o.z - gz).length() < 1.4: blocked = true
			ok = not blocked and can_pay(pc.cost)
			ghost.position = Vector3(gx, 0.3, gz)
			ghost.rotation.y = 0
			ghost.scale = Vector3(0.3, 0.5, 4.8)
			if ok: ghost_spot = {cx = gx, cz = gz}
		ghost.visible = true
		ghost_mat.albedo_color = Color(0.27, 1, 0.4, 0.3) if ok else Color(1, 0.27, 0.27, 0.3)
	else:
		ghost.visible = false
	# attacks / chopping / building
	p.cd -= dt * (1.4 if p.weapon == 2 else 1.0)   # lighter than the axe
	p.swing -= dt
	if axe_due and p.cd <= AXE_T - AXE_HIT:
		axe_due = false
		if p.weapon != 1 and not drone_on: axe_lands()
	if mouse_down and locked() and drone_on and drone_armed:
		drone_armed = false
		p.bombs -= 1
		drop_from_drone(true)
	if mouse_down and p.cd <= 0 and locked() and not drone_on:
		if p.build:
			p.cd = 0.6
			if ghost_spot:
				var g: Dictionary = ghost_spot
				if pc.h > 0:
					built_fences.append([g.cx, g.cz, g.horiz, pc.id == "wall"])
					if g.horiz: W.fence_seg(g.cx - 2, g.cz, g.cx + 2, g.cz, pc.id == "wall")
					else: W.fence_seg(g.cx, g.cz - 2, g.cx, g.cz + 2, pc.id == "wall")
				else:
					place_struct(pc.id, g.cx, g.cz)
				pay(pc.cost)
				p.swing = 0.25
				sfx.hammer()
				emit_sound(g.cx, g.cz, 14, true)
				shake(0.03)
				burst(g.cx, 0.8, g.cz, 0xc8a070, 6)
			else:
				sfx.click()
		elif p.weapon != 1:
			p.cd = AXE_T
			p.swing = 0.25
			axe_due = true
			axe_bite = false
		elif p.ammo > 0:
			p.cd = 0.55
			p.ammo -= 1
			p.shots += 1
			muzzle.light_energy = 5
			muzzle_t = 0.06
			if p.silencer: sfx.noise(0.25, 900, 0.5); sfx.tone(140, 60, 0.12, 0.3, 1)
			else: sfx.gun()
			var best = null
			var bt := 45.0
			for z in zs:
				var rx: float = z.x - p.x
				var rz: float = z.z - p.z
				var t := rx * fx + rz * fz
				var perp := absf(rx * fz - rz * fx)
				if t > 0 and t < bt and perp < 0.6:
					best = z
					bt = t
			if best:
				best.hp -= 2
				best.hit_t = 0.15
				burst(best.x, 1.3, best.z, 0x5a1010, 10)
			shake(0.12)
			emit_sound(p.x, p.z, 30 if p.silencer else 70, true)
		else:
			p.cd = 0.4
			sfx.tone(1200, 1100, 0.05, 0.1, 1)
	if muzzle_t > 0:
		muzzle_t -= dt
		if muzzle_t <= 0: muzzle.light_energy = 0
	# generator: loud, keeps calling them in
	if gen_on:
		gen_t -= dt
		if gen_t <= 0:
			gen_t = 2
			emit_sound(-9, 3, 55)
		W.gen.position.x = -9 + randf_range(-0.02, 0.02)
	# car alarm
	if alarm > 0:
		alarm -= dt
		alarm_b -= dt
		alarm_t -= dt
		if alarm_b <= 0:
			alarm_b = 0.45
			alarm_hi = not alarm_hi
			sfx.beep(alarm_hi)
			W.truck_light_mat.albedo_color = Color("fff4c0") if alarm_hi else Color("555544")
		if alarm_t <= 0:
			alarm_t = 2.5
			emit_sound(-100, 16, 90)
		if alarm <= 0: W.truck_light_mat.albedo_color = Color("666655")
	if W.heli.visible:
		W.rotor.rotation.y += dt * 25
		rotor_t -= dt
		if rotor_t <= 0:
			rotor_t = 0.11
			sfx.rotor()
	_update_zombies(dt)
	# base pieces
	var night := 1.0 - day_k(hour)
	for s in structs:
		match s.id:
			"spikes":
				for z in zs:
					if absf(z.x - s.x) < 0.7 and absf(z.z - s.z) < 0.7:
						z.spike_t -= dt
						if z.spike_t <= 0:
							z.spike_t = 1
							z.hp -= 1
							z.hit_t = 0.15
							s.uses -= 1
							sfx.thunk()
							burst(z.x, 1, z.z, 0x5a1010, 5)
			"barrel":
				s.water = minf(4, s.water + dt / 80.0 * (1 + 3 * rain))
				if s.water_node: s.water_node.visible = s.water >= 1
			"fire":
				s.light.light_energy = (3 + 27 * night) / 12.0 * (1 - 0.5 * rain) * randf_range(0.85, 1.15)
				if s.flame: s.flame.scale.y = randf_range(0.8, 1.2)
				if dist(s, p) < 3.5 and p.hunger > 30 and p.thirst > 30 and p.hp < 100:
					p.hp = minf(100, p.hp + dt * 2)
	for i in range(structs.size() - 1, -1, -1):
		if structs[i].get("uses", 1) <= 0:
			structs[i].g.queue_free()
			structs.remove_at(i)
	for q in parts:
		q.t += dt
		var m: MeshInstance3D = q.m
		if m.position.y > 0.04:
			q.v.y -= 12 * dt
			m.position += q.v * dt
			m.position.y = maxf(0.04, m.position.y)
			m.rotation.x += dt * 8
	for i in range(parts.size() - 1, -1, -1):
		if parts[i].t > 2.5:
			parts[i].m.queue_free()
			parts.remove_at(i)
	# dead zombies fall over and lie there a while
	for z in zs:
		if z.hp <= 0:
			z.mark.visible = false
			z.P.g.once("death", true)
			var body := {name = "body", x = z.x, z = z.z, done = false, loot = {
				cloth = 1 + (1 if randf() < 0.4 else 0), scrap = 1 if randf() < 0.35 else 0, food = 1 if randf() < 0.25 else 0,
				water = 1 if randf() < 0.2 else 0, ammo = 2 if randf() < 0.1 else 0, med = 1 if randf() < 0.07 else 0}}
			var body_it := {kind = "loot", x = z.x, z = z.z, r = 1.8, hold = 1.5, ref = body}
			inter.append(body_it)
			dead.append({z = z, t = 0.0, it = body_it})
			kills += 1
			sfx.groan(0.6)
	for d in dead:
		d.t += dt
	for i in range(dead.size() - 1, -1, -1):
		if dead[i].t > 240:   # bodies lie there a long while
			dead[i].z.P.g.queue_free()
			inter.erase(dead[i].it)
			dead.remove_at(i)
	zs = zs.filter(func(z): return z.hp > 0)
	# player visuals
	zoya.g.rotation.y = atan2(p.x - zoya.g.position.x, p.z - zoya.g.position.z)   # she keeps her eyes on you
	PH.g.position = Vector3(p.x, W.floor_y(p.x, p.z), p.z)
	PH.g.rotation.y = p.a
	if l <= 0: PH.g.act("crouch", 0.0) if p.crouch else PH.g.act("idle")
	elif p.crouch: PH.g.act("crouch")
	elif sprint: PH.g.act("run")
	else: PH.g.act("walk")
	PH.g.visible = drone_on
	var moving := 1.0 if l > 0 and not drone_on else 0.0
	rifle.visible = p.weapon == 1
	axe.visible = p.weapon != 1
	axe_m.visible = p.weapon == 0
	bar_m.visible = p.weapon == 2
	vm.position = Vector3(0.28 + sin(p.walk * 0.5) * 0.015 * moving, -0.26 + absf(cos(p.walk * 0.5)) * 0.012 * moving, -0.48 if p.weapon == 1 and p.cd > 0.4 else -0.55)
	swing_axe(clampf(AXE_T - p.cd, 0.0, AXE_T) if p.weapon != 1 and not p.build else AXE_T)
	# it drags behind when you turn
	sway = sway.lerp(Vector2(wrapf(p.a - last_look.x, -PI, PI), p.pitch - last_look.y) / maxf(dt, 0.001), 1 - exp(-dt * 10))
	last_look = Vector2(p.a, p.pitch)
	vm.rotation.y = clampf(-sway.x * 0.035, -0.16, 0.16)
	vm.position.y += clampf(-sway.y * 0.02, -0.05, 0.05)
	clock_t += dt
	drone_g.position = Vector3(drone_x, 9 + sin(clock_t * 2) * 0.15, drone_z)
	for pr in props:
		pr.rotation.y += dt * 40
	if drone_on:
		buzz_t -= dt
		if buzz_t <= 0:
			buzz_t = 0.09
			sfx.tone(210, 205, 0.09, 0.025, 2)
	for r in rings:
		r.t += dt
		var k := minf(1, r.t / 0.9)
		var s := maxf(0.01, k * r.r)
		r.m.scale = Vector3(s, 0.05, s)
		r.m.material_override.set_shader_parameter("a", 1 - k * k)
		r.m.material_override.set_shader_parameter("rad", s)
	for i in range(rings.size() - 1, -1, -1):
		if rings[i].t > 0.9:
			rings[i].m.queue_free()
			rings.remove_at(i)
	# dialogue: slow enough to read, with a short pause between lines
	if line == null and not lines.is_empty():
		gap_t -= dt
		if gap_t <= 0:
			line = lines.pop_front()
			line_t = 3 + line[1].length() * 0.06
			hud.say_line(line[0], line[1])
	if line != null:
		line_t -= dt
		if line_t <= 0:
			line = null
			gap_t = 0.6
			hud.say_line("", "")
	if heard_t > 0:
		heard_t -= dt
		if heard_t <= 0: hud.heard.modulate.a = 0
	# hold-to-interact
	var it = near_inter()
	var shove: bool = it != null and it.kind == "loot" and it.ref.has("house") and not it.ref.done
	if not held(KEY_E): hold_done = false
	if it != hold_it:
		hold_it = it
		hold_t = 0
		hold_done = false
	if it and holds(it) and held(KEY_E) and panel == null and not hold_done:
		if shove and hold_t == 0: hold_t = it.ref.k * it.hold   # let go halfway and it stays halfway
		hold_t += dt
		if shove:
			W.move_spot(it.ref, smoothstep(0.0, 1.0, minf(hold_t / it.hold, 1.0)))
			it.ref.k = minf(hold_t / it.hold, 1.0)
			scrape_t -= dt
			if scrape_t <= 0:
				scrape_t = 0.16
				sfx.noise(0.2, 260 + randf() * 160, 0.03 * it.ref.loud)
		elif it.kind == "loot" and it.ref.done and p.cd <= 0:   # breaking it up: blow after blow
			p.cd = AXE_T
			axe_bite = true
			if p.weapon == 1: p.weapon = 0
			sfx.chop()
			emit_sound(p.x, p.z, 12, true)
			shake(0.03)
		if hold_t >= hold_time(it):
			hold_t = 0
			hold_done = it.kind == "loot"
			inter_act(it)
	else:
		hold_t = 0
	_update_panel(dt)
	_update_throws(dt)
	save_t -= dt
	if save_t <= 0 and mode == "play" and not testing:
		save_t = 90
		save_game()
	if god:
		p.hp = 100
	if p.hp <= 0:
		die()

## Zombies are blind: they walk to the last sound they heard, never after Rohan himself.
## Fences stop them; after 25 s of trying they lose interest.
func _update_zombies(dt: float) -> void:
	for z in zs:
		var d := dist(z, p)
		var tx: float
		var tz: float
		var spd: float
		if z.state == "investigate":
			tx = z.tx
			tz = z.tz
			spd = 2.6
			z.inv_t += dt
			if Vector2(z.x - tx, z.z - tz).length() < 1.5:
				z.wait += dt
				spd = 0
			if z.wait > 6 or z.inv_t > 25:
				z.state = "idle"
				z.hx = z.x
				z.hz = z.z
		else:
			if Vector2(z.x - z.wx, z.z - z.wz).length() < 0.5 or randf() < dt * 0.1:
				z.wx = z.hx + randf_range(-4, 4)
				z.wz = z.hz + randf_range(-4, 4)
			tx = z.wx
			tz = z.wz
			spd = 0.5
		spd *= zspeed
		var dx: float = tx - z.x
		var dz: float = tz - z.z
		var dl := Vector2(dx, dz).length()
		if dl > 0.05 and spd > 0:
			z.x += dx / dl * spd * dt
			z.z += dz / dl * spd * dt
			z.a = atan2(dx, dz)
		for o in zs:
			if o != z:
				var ox: float = z.x - o.x
				var oz: float = z.z - o.z
				var od := ox * ox + oz * oz
				if od < 0.5 and od > 1e-4:
					var k := (0.7 - sqrt(od)) * 0.5
					z.x += ox * k
					z.z += oz * k
		W.collide(z, 0.38, true)
		z.cd -= dt
		if d < 2.2 and z.cd <= 0.3 and mode != "reel": z.P.g.once("attack")
		if d < 1.2 and z.cd <= 0 and mode != "reel" and not W.wall_between(z.x, z.z, p.x, p.z):    # bumped into you: bites
			z.cd = 0.9
			z.a = atan2(p.x - z.x, p.z - z.z)
			p.hp -= 14
			sfx.hurt()
			shake(0.25)
			hud.flash_hurt()
		z.groan_t -= dt
		if z.groan_t <= 0:
			z.groan_t = randf_range(6, 14)
			if d < 25:   # you hear where they are: louder in the ear that faces them
				var gd := maxf(d, 0.01)
				sfx.groan(clampf(1 - d / 25, 0, 1), clampf(((z.x - p.x) * -cos(p.a) + (z.z - p.z) * sin(p.a)) / gd, -1, 1))
		z.t += dt * spd * 2.4
		var g: Node3D = z.P.g
		g.position = Vector3(z.x, W.floor_y(z.x, z.z), z.z)
		g.rotation = Vector3(0, z.a, sin(z.t * 0.5) * 0.06)
		anim_human(z.P, z.t, 1.0 if spd > 0 else 0.0, clampf(spd * 0.9, 0.5, 1.8))
		z.hit_t -= dt
		g.scale = Vector3.ONE * (1.08 if z.hit_t > 0 else 1.0)

# ---------- HUD ----------
func hud_update() -> void:
	hud.bars.HEALTH.value = maxf(0, p.hp)
	hud.bars.HUNGER.value = p.hunger
	hud.bars.THIRST.value = p.thirst
	hud.bars.STAMINA.value = p.stam
	var hh := floori(hour)
	var mm := floori((hour - hh) * 6) * 10
	hud.clock.text = "DAY %d · %02d:%02d%s%s" % [day, hh, mm, " · NIGHT" if can_sleep() else "", " · RAIN (sounds carry less)" if rain > 0.3 else ""]
	var pc: Dictionary = PIECES[p.piece]
	var head := ""
	if p.build:
		head = "[color=#8dffb0][b]BUILD: %s[/b][/color] (%s) · R next · B exit\n[font_size=11]%s[/font_size]" % [pc.name, cost_txt(pc.cost), pc.tip]
	elif p.weapon == 2:
		head = "[b]> Crowbar[/b] (quick, opens locks)"
	elif p.weapon == 0:
		head = "[b]> Axe[/b] (quiet, chops trees)"
	else:
		head = "[b]> Rifle[/b] (LOUD)"
	hud.inv.text = head + "\nWood %d · Scrap %d · Water %d · Food %d · Ammo %d · Medkit %d" % [p.wood, p.scrap, p.water, p.food, p.ammo, p.med]
	var kg := load_kg()
	hud.inv.text += "\nBag %.1f / %d kg%s" % [kg, p.bag_kg + OVER, "  [color=#ffb35a]heavy: you are slower[/color]" if kg > p.bag_kg else ""]
	if p.lures or p.meals or p.sharp or p.cloth or p.silencer or p.bombs:
		hud.inv.text += "\nCloth %d · Lures %d · Hot meals %d · Drone bombs %d%s%s" % [p.cloth, p.lures, p.meals, p.bombs, " · Sharp axe" if p.sharp else "", " · Silencer" if p.silencer else ""]
	if craft_open:
		var t := "[b]CRAFT[/b]  (number to make · Tab close)\n"
		for i in CRAFT.size():
			var c: Dictionary = CRAFT[i]
			var ok := can_craft(c)
			t += "[color=#%s]%d  %s[/color]  (%s%s)\n[font_size=11]%s[/font_size]\n" % ["8dffb0" if ok else "888888", i + 1, c.name, cost_txt(c.cost), ", at a campfire" if c.get("fire") else (", at a workbench" if c.get("bench") else ""), c.tip]
		hud.craft.text = t
	hud.stance.text = "Crouched — silent steps" if p.crouch else "Sprinting — heard within 10m!" if held(KEY_SHIFT) else "Walking — silent"
	var coming := 0
	for z in zs:
		if z.state == "investigate": coming += 1
	hud.hunt.text = "Drone %d%%" % roundi(drone_bat / 40 * 100) + (" · [color=#ffb35a]%d following a sound[/color]" % coming if coming else "")
	var o := step_obj(step).split("|")
	hud.obj.text = o[0]
	hud.tip.text = ((o[1] + "\n" if o.size() > 1 else "") + STEPS[step].tip).strip_edges()
	hud.drone_txt.text = "● DRONE FEED — WASD fly · %s · T drop lure (%d) · V back to Rohan" % ["CLICK DROP BOMB" if drone_armed else "no bomb loaded", p.lures]
	hud.bearing = 0.0 if drone_on else fposmod(180 - p.a * 180 / PI + 720, 360)   # the drone feed has north up
	var it = near_inter()
	hud.loot_panel.visible = panel != null
	if panel != null: hud.loot.text = panel_text()
	hud.prompt.text = "" if panel != null else inter_label(it) if it else ("" if locked() or drone_on or shooting else "Click to look around")
	hud.pbar.visible = it != null and holds(it) and panel == null
	hud.pbar.value = hold_t / hold_time(it) if it and holds(it) else 0.0
	for i in W.gaps.size():
		var g: Dictionary = W.gaps[i]
		W.gap_marks[i].visible = not W.fence_at(g.cx, g.cz, g.horiz)
	# objective beacon + off-screen arrow
	var tg = step_target(step)
	W.beacon.visible = tg != null and dist_to(tg.x, tg.y) > 6   # up close it would hide what you came for
	hud.arrow_on = false
	hud.goal = -1.0
	if tg != null:
		var from := Vector2(drone_x, drone_z) if drone_on else Vector2(p.x, p.z)
		hud.goal = fposmod(rad_to_deg(atan2(tg.x - from.x, from.y - tg.y)), 360)
		W.beacon.position = Vector3(tg.x, 20, tg.y)
		var local := cam.global_transform.affine_inverse() * Vector3(tg.x, 1, tg.y)
		var vp := get_viewport().get_visible_rect().size
		var on_screen := false
		if local.z < 0:
			var sp := cam.unproject_position(Vector3(tg.x, 1, tg.y))
			on_screen = sp.x > vp.x * 0.05 and sp.x < vp.x * 0.95 and sp.y > vp.y * 0.05 and sp.y < vp.y * 0.95
		if not on_screen:
			var a := atan2(-local.y, local.x)   # camera space: +x right, -y down the screen
			var r := minf(vp.x, vp.y) / 2.0 - 50
			hud.arrow_on = true
			hud.arrow_pos = vp / 2.0 + Vector2(cos(a), sin(a)) * r
			hud.arrow_ang = a

# ---------- frame ----------
## Background life: crows by day, crickets at night, a dog or a scream far away now and then.
var cel: Cel
var amb_t := 6.0
var cricket_t := 0.0
func ambience(dt: float) -> void:
	var k := day_k(hour)
	amb_t -= dt
	if amb_t <= 0:
		amb_t = randf_range(9, 24)
		var r := randf()
		if k > 0.4 and r < 0.55 and rain < 0.3: sfx.crow(randf())
		elif r < 0.75: sfx.dog()
		elif r < 0.9 or k < 0.4: sfx.scream(randf())
	if k < 0.35 and rain < 0.3:
		cricket_t -= dt
		if cricket_t <= 0:
			cricket_t = randf_range(0.6, 2.2)
			sfx.cricket()

func play_tick(dt: float) -> void:
	if mode == "play" and card <= 0:
		ambience(dt)
	if card > 0:
		card -= dt
		if card <= 0: hud.card.modulate.a = 0
	else:
		update(dt)
	if mode == "play":
		hud_update()

func set_time(h: float) -> float:
	var k := day_k(h)
	var warm := 1.0 - absf(k - 0.5) * 2.0
	var bg := C_NIGHT.lerp(C_DAY, k).lerp(C_WARM, warm * 0.6)
	var near := 14 + 76 * k
	var far := 60 + 460 * k   # clear by day; past 420 m (where the hill trees stop) it must still be thick
	sun.light_color = S_NIGHT.lerp(S_DAY, k).lerp(S_WARM, warm * 0.7)
	var sun_e := 0.9 + 0.15 * k
	var amb_e := 2.2 - 1.15 * k   # the night sky is dark itself: lift it to moonlight
	if rain > 0:
		bg = bg.lerp(RAIN_GREY * (0.25 + 0.75 * k), rain * 0.7)
		near *= 1 - 0.5 * rain
		far *= 1 - 0.4 * rain
		sun_e *= 1 - 0.6 * rain
		amb_e *= 1 - 0.25 * rain
	env.background_color = bg
	env.fog_light_color = bg
	var top := Color("131d42").lerp(Color("5f87a8"), k).lerp(Color("6a5a8c"), warm * 0.6)
	var lit := Color("46527e").lerp(Color("fff0d2"), k).lerp(Color("ff9c6c"), warm * 0.8)
	if rain > 0:
		top = top.lerp(RAIN_GREY * (0.2 + 0.6 * k), rain * 0.8)
		lit = lit.lerp(RAIN_GREY * (0.3 + 0.6 * k), rain * 0.8)
	sky_mat.set_shader_parameter("top", top)
	sky_mat.set_shader_parameter("horizon", bg)
	sky_mat.set_shader_parameter("lit", lit)
	sky_mat.set_shader_parameter("night", 1.0 - k)
	sky_mat.set_shader_parameter("cover", 0.52 - 0.3 * rain)
	W.set_night(1.0 - k)
	env.fog_depth_begin = near
	env.fog_depth_end = far
	env.fog_depth_curve = 1.0 + 0.7 * k   # by day the haze gathers on the hills, not on the middle ground
	env.ambient_light_energy = amb_e
	sun.light_energy = sun_e
	return k

func _process(delta: float) -> void:
	if testing:
		return
	frame(minf(0.05, delta))

func frame(dt: float) -> void:
	if mode == "reel":
		reel.tick(dt)
	elif mode == "cine":
		update_cine(dt)
	elif mode in ["play", "dead", "end"]:
		if mode == "play":
			play_tick(dt)
		if drone_on:   # drone feed: high top-down view
			cam_pos = cam_pos.lerp(Vector3(drone_x, 36, drone_z + 11), 1 - exp(-dt * 6))
			cam.look_at_from_position(cam_pos, Vector3(drone_x, 0, drone_z))
		else:          # first person
			p.eye = lerpf(p.eye, (1.05 if p.crouch else 1.62) + W.floor_y(p.x, p.z), 1.0 - exp(-dt * 9.0))
			var bob := clampf(Vector2(p.vx, p.vz).length() / 4.2, 0.0, 1.6)
			var eye := p.eye + sin(p.walk) * 0.03 * bob
			cam_pos = Vector3(p.x + cos(p.a) * sin(p.walk * 0.5) * 0.015 * bob, eye, p.z - sin(p.a) * sin(p.walk * 0.5) * 0.015 * bob)
			var pc := cos(p.pitch)
			cam.look_at_from_position(cam_pos, Vector3(cam_pos.x + sin(p.a) * pc, eye + sin(p.pitch), cam_pos.z + cos(p.a) * pc))
			cam.rotate_object_local(Vector3.BACK, p.roll)
			if shake_v > 0:
				cam.position += Vector3(randf_range(-shake_v, shake_v), randf_range(-shake_v, shake_v), 0)
				shake_v = shake_v * exp(-dt * 10) if shake_v > 0.002 else 0.0
	else:
		var a := Time.get_ticks_msec() * 0.00003
		cam.look_at_from_position(Vector3(cos(a) * 70, 48, sin(a) * 70), Vector3.ZERO)
	var fx := drone_x if drone_on else p.x
	var fz := drone_z if drone_on else p.z
	var k := set_time(hour if mode != "title" and mode != "cine" else 8.0)
	# low sun from the south-west: it lights the house fronts and throws long shadows; lower still at dawn and dusk
	sun.look_at_from_position(Vector3(fx - 26, lerpf(26, 12, 1.0 - absf(k - 0.5) * 2.0), fz + 22), Vector3(fx, 0, fz))
	if mode == "reel":   # reels: see further
		env.fog_depth_begin += 60
		env.fog_depth_end += 220
	torch.light_energy = 18.0 if k < 0.45 and not drone_on and mode == "play" else 0.0
	cel.paint.set_shader_parameter("clear", 0.0 if drone_on else 1.0)
	var indoors: bool = not drone_on and W.house_at(p.x, p.z) != null
	env.adjustment_saturation = 0.95 if indoors else 0.8   # muted, earthy world outside
	env.tonemap_exposure = lerpf(env.tonemap_exposure, 0.62 if indoors else (1.25 if drone_on else 0.95), 1 - exp(-dt * 2.5))   # eyes adjust
	sfx.rain_gain = (0.08 if indoors else 0.22) * rain if mode == "play" or mode == "reel" else 0.0
	rain_fx.emitting = rain > 0.02 and not indoors
	rain_fx.visible = not indoors
	rain_fx.amount_ratio = maxf(0.05, rain)
	rain_mat.albedo_color.a = 0.5 * rain
	rain_fx.global_position = cam.global_position + Vector3(0, 18, 0)
	note_lamp.visible = not drone_on   # blows out to a white blot from above
	vm.visible = (mode == "play" or (mode == "reel" and reel.fp)) and not drone_on

# ---------- headless self-test: godot --headless -- autotest ----------
var _fails := 0
func check(ok: bool, what: String) -> void:
	print(("PASS  " if ok else "FAIL  ") + what)
	if not ok: _fails += 1

func run(sec: float) -> void:
	var n := int(sec / 0.05)
	for i in n:
		frame(0.05)

func face(x: float, z: float) -> void:
	p.a = atan2(x - p.x, z - p.z)

func autotest() -> void:
	god = true
	check(day_k(12) == 1.0 and day_k(6) == 0.5, "day/night curve")
	check(World.snap_fence(-1.3, -40.6, true) == Vector2(-2, -40), "fence grid snap")
	check(W.gaps.size() == 12 and W.gaps_closed() == 0, "12 open fence gaps")
	check(W.trunks.size() > 300, "trees placed: %d" % W.trunks.size())
	check(W.barn_door != null, "barn door node found in barn.gltf")
	check(PH.legL != null and PH.armR != null, "rohan.gltf limbs found")
	check(World.meshes_colored(W.model("pickup_truck", 0, 300), 0x666655).size() == 2, "truck lights found by colour")
	start_cine()
	check(mode == "cine" and hud.skip_btn.visible, "intro shows the skip button")
	hud.skip_btn.pressed.emit()
	check(mode == "play" and not hud.skip_btn.visible, "skip button skips the intro")
	run(4.5)
	run(0.2)
	var l0 = line
	key(KEY_ENTER)
	run(0.7)
	check(l0 != null and line != l0, "Enter skips a dialogue line")
	start_play()
	check(mode == "play" and step == 0 and zs.size() > 50, "start: %d zombies" % zs.size())
	run(4.5)                         # chapter card
	key(KEY_V)
	check(drone_on, "drone on")
	run(5)
	key(KEY_V)
	run(30)
	check(step == 1, "step 1 after drone flight (step %d)" % step)
	p.x = 0; p.z = -15.5; p.a = PI / 2.0   # the barn is straight ahead, to the east
	hud_update()
	check(absf(hud.goal - 90) < 1 and absf(hud.bearing - 90) < 1 and hud.obj.text == "Check the barn" and hud.tip.text.begins_with("Something is banging"), "compass points at the objective, short objective on top (goal %.0f, facing %.0f)" % [hud.goal, hud.bearing])
	p.x = 18; p.z = -14.5
	var it = near_inter()
	check(it != null and it.kind == "barn", "barn door prompt")
	key(KEY_E)
	check(step == 2 and zs.any(func(z): return z.baldev), "barn opened, Baldev spawned")
	var mo = zs.filter(func(z): return z.baldev)[0]
	mouse_down = true
	for i in 200:
		if step != 2: break
		if is_instance_valid(mo.P.g) and mo.hp > 0:
			p.x = mo.x; p.z = mo.z + 1.3
			face(mo.x, mo.z)
		frame(0.05)
	mouse_down = false
	check(step == 3, "Baldev put down with the axe -> step 3")
	# chop a tree
	var tree = null
	for t in W.trunks:
		if not t.felled and Vector2(t.x - 58, t.z - 22).length() < 12:
			tree = t
			break
	p.x = tree.x - 1.0; p.z = tree.z
	face(tree.x, tree.z)
	var w0 := p.wood
	mouse_down = true
	for i in 60:
		p.x = tree.x - 1.0; p.z = tree.z
		face(tree.x, tree.z)
		frame(0.05)
		if tree.felled: break
	mouse_down = false
	check(tree.felled and p.wood == w0 + 3 and not tree.col.on, "tree felled for 3 wood")
	check(rings.size() > 0, "sound rings shown")
	# a chop makes nearby zombies investigate
	var zb := spawn_zombie(tree.x + 6, tree.z)
	emit_sound(tree.x, tree.z, 12, true)
	check(zb.state == "investigate", "zombie within 12 m heard the chop")
	var zfar := spawn_zombie(tree.x + 40, tree.z)
	emit_sound(tree.x, tree.z, 12, true)
	check(zfar.state == "idle", "zombie 40 m away did not")
	p.wood = 40
	p.x = 0; p.z = 0
	run(40)
	check(step == 4, "step 4 with 8 wood (step %d)" % step)
	# close every gap with the build tool
	key(KEY_B)
	for g in W.gaps.duplicate():
		if W.fence_at(g.cx, g.cz, g.horiz): continue
		if g.horiz:
			p.x = g.cx; p.z = g.cz - 3 * signf(g.cz)
		else:
			p.x = g.cx - 3 * signf(g.cx); p.z = g.cz
		face(g.cx, g.cz)
		p.a += 0.01
		mouse_down = true
		frame(0.05)
		mouse_down = false
		run(0.7)
	check(W.gaps_closed() == 12, "gaps closed by building: %d/12" % W.gaps_closed())
	run(1)
	check(step == 5, "step 5 after closing the fence")
	key(KEY_B)
	# fences block zombies, not the player
	var f = W.fences[0]
	var dummy := Zombie.new()
	dummy.x = f.cx; dummy.z = f.cz
	W.collide(dummy, 0.38, true)
	check(Vector2(dummy.x - f.cx, dummy.z - f.cz).length() > 0.3, "fence pushes a zombie out")
	var dp := Player.new()
	dp.x = f.cx; dp.z = f.cz
	W.collide(dp, 0.4)
	check(dp.x == f.cx and dp.z == f.cz, "player can climb over a fence")
	# search the Sharma house
	var h: Dictionary = W.houses[0]
	p.x = h.door.x; p.z = h.door.y
	check(near_inter() == null or near_inter().kind != "house", "a house can't be searched from outside")
	for i in 40:   # walk in through the doorway and up to the shelves
		p.z -= 0.15
		W.collide(p, 0.4)
	check(W.house_at(p.x, p.z) == h and dist_to(h.search.x, h.search.y) < 1.2, "walked into the %s to the shelves" % h.name)
	var wp := Player.new()
	wp.x = h.x + 2.3; wp.z = h.z + 3.8
	for i in 40:
		wp.z -= 0.15
		W.collide(wp, 0.4)
	check(wp.z > h.z + 3.5, "house walls are solid")
	check(W.wall_between(h.x + 2.3, h.z + 3.9, h.x + 2.3, h.z + 2.85) and not W.wall_between(h.x, h.z + 3.9, h.x, h.z + 2.85), "no biting through a house wall, only through the doorway")
	var water0 := p.water
	for th in W.houses:
		if th.spots.size() == 0: continue
		var sum := {}
		for s in th.spots:
			for k in s.loot: sum[k] = sum.get(k, 0) + s.loot[k]
		check(th.loot.keys().all(func(k): return sum.get(k, 0) == th.loot[k]), "%s: all its loot is hidden in %d places" % [th.name, th.spots.size()])
		var cells := walkable(th)
		var lost: Array = th.spots.filter(func(s): return not s.done and not reach_spot(s, cells))
		check(lost.is_empty(), "%s: everything can be reached %s" % [th.name, lost.map(func(s): return s.act)])
	reach_spot(h.spots[0], walkable(h))
	test_keys[KEY_E] = true
	run(0.6)
	test_keys[KEY_E] = false
	run(0.2)
	var half: float = h.spots[0].k
	check(half > 0.2 and half < 0.6 and not h.spots[0].done, "let go halfway: the shelf stays halfway (%.2f)" % half)
	for s in h.spots:   # shove everything in turn, walking round what was already moved
		check(reach_spot(s, walkable(h)), "can get to: " + s.act)
		test_keys[KEY_E] = true
		for i in 60:
			if s.done: break
			frame(0.05)
		test_keys[KEY_E] = false
		take_all()
	check(h.searched and p.water == water0 + 3, "searched the whole %s (+%d water)" % [h.name, p.water - water0])
	for th in W.houses:
		for s in th.spots: W.move_spot(s, 1.0)
		if th.spots.size():
			var after := walkable(th)
			check(after.size() > 60 and after.has(Vector2i(roundi((th.search.x - th.x) / 0.2), ceili((th.search.y - th.z) / 0.2))), "%s: still walkable with everything moved (%d)" % [th.name, after.size()])
		for s in th.spots:
			if not s.done: W.move_spot(s, 0.0)
	run(0.1)
	check(step == 6, "step 6 free time")
	# build pieces
	p.scrap = 20; p.wood = 40
	p.x = 0; p.z = -20; p.a = PI
	key(KEY_B)
	for i in [2, 3, 4]:
		p.piece = i
		p.x = -10 + i * 4
		mouse_down = true
		frame(0.05)
		mouse_down = false
		run(0.7)
	key(KEY_B)
	check(structs.size() == 3, "spike trap, rain barrel and campfire placed (%d)" % structs.size())
	# sleep -> chapter 2
	for z in zs: z.state = "idle"
	hour = 19
	p.x = HOME.x; p.z = HOME.y
	key(KEY_E)
	check(step == 7 and day == 2, "slept -> chapter 2")
	run(4.5)
	p.x = PF.x + 10; p.z = PF.y
	run(0.1)
	check(step == 8, "reached the Patel farm")
	p.x = -100; p.z = 19.5
	test_keys[KEY_E] = true
	run(3.3)
	test_keys[KEY_E] = false
	check(step == 9 and alarm > 0, "battery taken, car alarm on")
	run(3)
	var hunting := zs.filter(func(z): return z.state == "investigate" and Vector2(z.x + 100, z.z - 16).length() < 90).size()
	check(hunting >= 8, "alarm pulls zombies to the truck (%d)" % hunting)
	p.x = 10; p.z = 10
	run(0.1)
	check(step == 10, "back inside the fence")
	for z in zs: z.state = "idle"
	p.x = HOME.x; p.z = HOME.y
	key(KEY_E)
	check(step == 11 and p.ammo >= 10, "radio fixed")
	hour = 20
	for z in zs: z.state = "idle"
	key(KEY_E)
	check(step == 15 and day == 3 and hour < 3, "woken at 2 AM -> chapter 3")
	run(4.5)
	for n in [15, 16, 17]:
		var nh: Dictionary = W.houses[NOTE_HOUSE[n]]
		p.x = nh.search.x; p.z = nh.search.y
		W.collide(p, 0.4)
		var ni = near_inter()
		check(ni != null and ni.kind == "note", "diary page can be reached in the %s" % nh.name)
		key(KEY_E)
		check(step == n + 1 and near_inter() == null or near_inter().kind != "note", "page read -> step %d, then the house can still be searched" % (n + 1))
	run(4.5)
	check(cp == 18 and horde_left() == 12, "chapter 4: a crowd at the checkpoint (%d)" % horde_left())
	run(5)
	check(step == 18, "the crowd does not count as cleared from far away")
	p.x = 0; p.z = 130
	for z in zs: if z.horde: z.hp = 0
	run(0.2)
	check(step == 19 and zoya.g.visible, "crowd cleared, Zoya comes out")
	p.x = ZOYA_POST.x - 1.2; p.z = ZOYA_POST.y
	W.collide(p, 0.4)
	check(near_inter() != null and near_inter().kind == "zoya", "Zoya can be talked to")
	key(KEY_E)
	p.x = 0; p.z = 0
	run(60)
	check(step == 21, "back at the farm with Zoya (step %d)" % step)
	check(not W.any_col_overlaps(SIREN.x - 1, SIREN.y - 1, SIREN.x + 1, SIREN.y + 1, false), "the siren stands in the open")
	hour = 20
	for z in zs: z.state = "idle"; z.x += 300 if dist(z, p) < 60 else 0
	p.x = HOME.x; p.z = HOME.y
	key(KEY_E)
	check(step == 12 and day == 4, "slept -> chapter 5 (step %d, day %d)" % [step, day])
	run(4.5)
	p.x = FLARE.x; p.z = FLARE.y + 1
	key(KEY_E)
	check(step == 13, "flare lit")
	var n0 := zs.size()
	run(91)
	check(step == 14 and W.heli.visible, "held the meadow, helicopter landed (zombies %d -> %d, kills %d)" % [n0, zs.size(), kills])
	p.x = FLARE.x + 8; p.z = FLARE.y
	key(KEY_E)
	check(mode == "end", "ending 1: leave alone")
	mode = "play"
	hud.screen.visible = false
	p.x = SIREN.x + 1; p.z = SIREN.y
	key(KEY_E)
	check(step == 22, "siren switched on")
	run(10)
	check(mode == "play" and zs.filter(func(z): return z.state == "investigate" and Vector2(z.tx - SIREN.x, z.tz - SIREN.y).length() < 4).size() > 10, "the siren turns them to the yard")
	run(21)
	check(mode == "end", "ending 2: stay and save Zoya")
	mode = "play"
	var bad := []
	for pair in [[15, 15], [15, 17], [18, 18], [18, 19], [18, 21], [12, 12]]:   # [checkpoint, step]
		reset_world(pair[0])
		if step != pair[1]: go(pair[1])
		hour = 9.5 if step > 15 else 3.0
		var h0 := hour
		save_game(true)
		reset_world(0)
		load_game()
		if step != pair[1] or cp != pair[0] or absf(hour - h0) > 0.1 or (horde_left() > 0) != (step == 18) or zoya.g.visible != (step in [12, 18, 19, 21]):
			bad.append([pair, step, cp, hour, horde_left()])
	check(bad.is_empty(), "save and load in every new chapter %s" % str(bad))
	reset_world(12)
	p.x = FLARE.x + 8; p.z = FLARE.y
	mode = "play"
	go(14)
	card = 0
	lines.clear()
	# crafting, lures, save/load
	mode = "play"
	hud.screen.visible = false
	p.scrap = 10; p.wood = 10; p.food = 5; p.water = 5
	check(not can_craft(CRAFT[4]), "no sharp axe without a workbench")
	place_struct("bench", p.x + 1.5, p.z)
	craft_open = true
	key(KEY_1)
	key(KEY_5)
	key(KEY_3)
	craft_open = false
	check(p.lures == 1 and p.sharp and p.med >= 1 and p.scrap == 6 and p.wood == 8, "crafted lure, sharp axe, bandage")
	rain = 0
	rain_on = false
	var lz := spawn_zombie(p.x + 24, p.z)
	p.pitch = 0.1
	p.a = PI / 2.0
	key(KEY_T)
	run(1.5)
	check(p.lures == 0 and throws.is_empty() and lz.state == "investigate", "lure bottle landed and pulled a zombie (lures %d, flying %d, zombie %s, rain %.2f, card %.1f, mode %s)" % [p.lures, throws.size(), lz.state, rain, card, mode])
	# drone bomb: kills what it lands on, calls what it doesn't
	p.scrap = 2
	p.cloth = 2
	craft_open = true
	key(KEY_8)
	craft_open = false
	check(p.bombs == 1 and p.scrap == 0 and p.cloth == 0, "crafted a drone bomb")
	drone_bat = 40
	key(KEY_V)
	drone_x = p.x + 30; drone_z = p.z
	var b1 := spawn_zombie(drone_x + 1, drone_z)
	var b2 := spawn_zombie(drone_x + 12, drone_z)
	mouse_down = true
	run(0.2)
	mouse_down = false
	check(p.bombs == 0 and not drone_armed and throws.size() == 1, "one click drops exactly one bomb")
	run(1.5)
	check(b1.hp <= 0 and b2.hp > 0 and b2.state == "investigate", "bomb kills within 4 m and pulls the rest to the blast")
	p.lures = 1
	key(KEY_T)
	check(p.lures == 0 and throws.size() == 1, "T drops a lure from the drone")
	run(1.5)
	key(KEY_V)
	# scavenging: a body, a stash, then craft a silencer from the rags
	var bz := spawn_zombie(p.x + 3, p.z)
	bz.hp = 0
	frame(0.05)
	var body_it = null
	for ii in inter:
		if ii.kind == "loot" and ii.ref.name == "body" and not ii.ref.done: body_it = ii
	var cloth0 := p.cloth
	p.x = body_it.x; p.z = body_it.z
	inter_act(body_it)
	check(panel != null and rows().is_empty(), "a search starts with nothing found yet")
	take_all()
	check(body_it != null and body_it.ref.done and p.cloth > cloth0, "a dead zombie leaves a body you can search (cloth %d -> %d)" % [cloth0, p.cloth])
	var ck = null
	for ii in inter:
		if ii.kind == "loot" and ii.ref.name == "army checkpoint": ck = ii
	var ammo0 := p.ammo
	p.x = ck.x; p.z = ck.z
	inter_act(ck)
	take_all()
	check(ck.ref.done and p.ammo == ammo0 + 6 and inter_label(ck) == "", "searched the army checkpoint (+6 rounds)")
	p.scrap = 4
	p.cloth = 3
	place_struct("bench", p.x + 1.5, p.z)
	craft(6)
	check(p.silencer and p.cloth == 0 and p.scrap == 0, "crafted a rifle silencer from scrap and cloth")
	p.cloth = 6; p.scrap = 2
	craft(8)
	check(p.bag_kg == 30.0 and p.cloth == 0 and p.scrap == 0, "crafted the bigger bag (30 kg)")
	p.cloth = 6; p.scrap = 2
	craft(8)
	check(p.bag_kg == 30.0 and p.cloth == 6 and p.scrap == 2, "the bigger bag is made only once")
	var sx0: float = p.x
	var sz0: float = p.z
	var sw0: int = p.wood
	var ss0: int = p.scrap
	var shop: Dictionary = inter.filter(func(i): return i.kind == "shop")[0]
	p.x = World.SHOP.x; p.z = World.SHOP.y + 1.5
	p.wood = 3; p.scrap = 2
	inter_act(shop)
	check(not shop_fixed() and p.wood == 3 and inter_label(shop) != "", "the barn workbench stays broken without 4 wood")
	p.wood = 4
	inter_act(shop)
	check(not W.shop_broken.visible and shop_fixed() and p.wood == 0 and p.scrap == 0 and near_bench() and inter_label(shop) == "", "fixed the barn workbench with 4 wood and 2 scrap")
	p.x = sx0; p.z = sz0; p.wood = sw0; p.scrap = ss0
	p.cloth = 0; p.scrap = 0; p.bag_kg = 20.0
	# the list, the weight and the chest
	var box = {kind = "loot", x = p.x, z = p.z, r = 2.0, ref = {name = "crate", x = p.x, z = p.z, done = false, loot = {water = 2, food = 1}}}
	for k in ITEMS: p.set(k, 0)
	inter_act(box)
	run(0.8)
	check(rows().size() == 1 and box.ref.seen.water == 1, "things turn up one at a time")
	key(KEY_E)
	check(p.water == 1 and box.ref.loot == {water = 1, food = 1}, "E takes one, the rest stays (%s)" % box.ref.loot)
	key(KEY_Q)
	check(panel == null and inter_label(box) != "", "closed early: it can be looked at again")
	p.wood = 28
	inter_act(box)
	run(2.5)
	key(KEY_R)
	check(load_kg() <= p.bag_kg + OVER and box.ref.loot.size() == 1, "a full bag leaves the rest (%.1f kg, %s left)" % [load_kg(), box.ref.loot])
	close_panel()
	p.wood = 30; p.water = 0; p.food = 0
	var n_inter := inter.size()
	take_or_drop({wood = 3}, p.x, p.z, "logs")
	check(p.wood == 30 and inter.size() == n_inter + 1 and inter[-1].ref.loot.wood == 3, "wood you can't carry stays by the tree")
	inter.pop_back()
	var at_x := p.x
	var at_z := p.z
	for sd in [[0, 4], [2, 0]]:   # open ground beside the chest
		p.x = World.CHEST.x + sd[0] * 0.5; p.z = World.CHEST.y + sd[1] * 0.35
		W.collide(p, 0.4)
	check(near_inter() != null and near_inter().kind == "chest", "the chest by the house can be reached")
	p.silencer = true
	key(KEY_E)
	key(KEY_F)
	check(p.wood == 0 and chest == {wood = 30} and have("wood") == 30, "put the wood in the chest, it still counts on the farm")
	pay({wood = 5})
	test_keys[KEY_SHIFT] = true
	key(KEY_R)
	test_keys[KEY_SHIFT] = false
	check(p.wood == 25 and chest.is_empty(), "paid from the chest and took the rest out (%d, %s)" % [p.wood, chest])
	key(KEY_Q)
	p.wood = 4
	chest = {wood = 7, scrap = 2}
	p.x = 0; p.z = 90
	check(have("wood") == 4, "far from home only the bag counts")
	p.x = at_x; p.z = at_z
	# the crowbar: locked places, then breaking up what is empty
	var sh: Dictionary = W.houses[0]
	var alm: Dictionary = sh.spots.filter(func(s): return s.has("lock"))[0]
	var kept := {}
	for k in ITEMS:
		kept[k] = p.get(k)
		p.set(k, 0)
	p.crowbar = false
	check(reach_spot(alm.lock, walkable(sh)) and not holds(near_inter()) and salvage(alm).is_empty(), "the almirah is locked")
	key(KEY_E)
	check(not alm.lock.done, "no crowbar, no way in")
	p.x = 65.3; p.z = -11.4
	key(KEY_E)
	check(p.crowbar and p.weapon == 2 and (near_inter() == null or near_inter().kind != "pickup"), "took the crowbar by the door")
	reach_spot(alm.lock, walkable(sh))
	test_keys[KEY_E] = true
	run(2.6)
	test_keys[KEY_E] = false
	check(alm.lock.done and panel != null, "forced the almirah open")
	take_all()
	check(p.cloth > 0 and alm.lock.loot.is_empty(), "it held something")
	var scrap1 := p.scrap
	test_keys[KEY_E] = true
	run(3.0)
	check(not alm.get("broken", false), "breaking it up takes time")
	run(1.5)
	test_keys[KEY_E] = false
	check(alm.get("broken", false) and p.scrap == scrap1 + 3 and not alm.col.on, "broke up the almirah (+3 scrap)")
	run(0.1)
	p.weapon = 2
	var tr: Dictionary = W.trunks.filter(func(q): return not q.felled)[0]
	var tr_hp: int = tr.hp
	p.x = tr.x; p.z = tr.z + 1.0
	face(tr.x, tr.z)
	axe_lands()
	check(tr.hp == tr_hp, "the crowbar does not chop trees")
	for s in W.stash.filter(func(q): return q.get("locked", false) and not q.has("house")):
		var stuck := Player.new()
		var ok := false
		for a in 16:   # somewhere round the car you can stand and reach the boot
			stuck.x = s.x + cos(a * PI / 8.0) * 1.2; stuck.z = s.z + sin(a * PI / 8.0) * 1.2
			W.collide(stuck, 0.4)
			p.x = stuck.x; p.z = stuck.z
			var bi = near_inter()
			ok = ok or bi != null and is_same(bi.ref if bi.has("ref") else null, s)
		check(ok, "car boot at %d, %d can be reached" % [s.x, s.z])
	for k in kept: p.set(k, kept[k])
	p.x = at_x; p.z = at_z
	ck.ref.loot = {food = 2}
	p.wood = 13
	save_game(true)
	chest = {}
	ck.ref.loot = {}
	alm.broken = false
	p.crowbar = false
	var w_saved := p.wood
	var step_saved := step
	p.wood = 0
	check(has_save() and load_game() and p.wood == w_saved and step == step_saved and p.sharp and p.silencer and ck.ref.done and ck.ref.loot == {food = 2} and chest == {wood = 7, scrap = 2}, "save then load restores inventory, story step, silencer, chest, searched places and what was left in them")
	check(alm.broken and p.crowbar, "the crowbar and the broken almirah are in the save")
	ck.ref.loot = {}
	DirAccess.remove_absolute(ProjectSettings.globalize_path(save_path))
	# death and checkpoint
	god = false
	mode = "play"
	hud.screen.visible = false
	reset_world(7)
	run(4.5)
	p.hp = 0
	frame(0.05)
	check(mode == "dead", "death screen")
	screen_click()
	check(mode == "play" and step == 7 and p.hp == 100, "retry from chapter 2 checkpoint")
	print("AUTOTEST DONE: %d failure(s)" % _fails)
	get_tree().quit(1 if _fails else 0)
