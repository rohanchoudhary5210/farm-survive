extends Node
## Reel mode: plays a scripted sequence of shots for vertical (9:16) social videos.
## Run through render_reels.bat, which uses Godot's Movie Maker to write the video.
## Reels: "story" (about 33 s, the game's idea told in shots) and "pov" (about 16 s, first person).

var m                 # main.gd
var kind := "story"
var shots: Array = [] # [seconds, caption]
var i := -1
var lt := 0.0         # time in the current shot
var tree: Dictionary
var G := Vector3.ZERO # the tree we chop
var cast: Array = []  # zombies placed for the shots
var fp := false       # first-person camera (axe visible)
var cam_from := Vector3.ZERO

const STORY := [
	[4.0, "DAY 3 OF THE OUTBREAK"],
	[4.0, "THE DEAD ARE BLIND"],
	[4.0, "BUT THEY HEAR\nEVERYTHING"],
	[6.0, "ONE AXE SWING\nIS HEARD 12 METRES AWAY"],
	[5.5, "THEY WALK TO THE SOUND\nNOT TO YOU"],
	[6.0, "NIGHT 3.\nTHE FLARE CALLS THEM ALL"],
	[4.0, ""],
]
const POV := [
	[5.0, "POV: THE DEAD\nCAN'T SEE YOU"],
	[5.0, "BUT THEY HEARD THAT"],
	[6.0, "WALK. DON'T RUN."],
]

func _init(main, which: String) -> void:
	m = main
	kind = which
	shots = POV if kind == "pov" else STORY

func start() -> void:
	m.reset_world(0)
	m.lines.clear()
	m.card = 0
	m.hud.card.modulate.a = 0
	m.hud.screen.visible = false
	m.hud.hud.visible = false
	m.god = true
	m.step = 6          # free-roam step: no story triggers
	m.mode = "reel"
	m.W.beacon.visible = false
	for g in m.W.gap_marks:
		g.visible = false
	m.hud.card_t.add_theme_font_size_override("font_size", 120)
	m.hud.card_s.add_theme_font_size_override("font_size", 42)
	# the tree we chop, in the grove east of the farm
	var bd := 1e9
	for t in m.W.trunks:
		var d := Vector2(t.x - 54, t.z - 22).length()
		if t.dead or d >= bd or maxf(absf(t.x), absf(t.z)) < 48:
			continue
		var lonely := true
		for o in m.W.trunks:
			if o != t and Vector2(o.x - t.x, o.z - t.z).length() < 9:
				lonely = false
				break
		if lonely:
			bd = d
			tree = t
	G = Vector3(tree.x, 0, tree.z)
	# clear the grove and place a few zombies within hearing range of the axe
	for z in m.zs:
		if Vector2(z.x - G.x, z.z - G.z).length() < 30:
			z.x += 60
	for o in [Vector2(7, 3), Vector2(-6, 8), Vector2(4, -9), Vector2(10, -4), Vector2(-9, -5)]:
		var z = m.spawn_zombie(G.x + o.x, G.z + o.y)
		z.a = atan2(-o.x, -o.y) + 0.8
		cast.append(z)
	# Rohan holds the axe in third person too
	var axe := Node3D.new()
	m.PH.handR.add_child(axe)
	m.W.scan("wooden_axe", 0, 0, PI / 2.0, 1.0, axe)
	axe.position = Vector3(0, 0.08, 0.02)
	axe.rotation = Vector3(1.5, 0, 0)
	_place_rohan()
	_next()

func _place_rohan() -> void:
	m.p.x = G.x - 1.0
	m.p.z = G.z
	m.p.a = PI / 2.0      # facing the trunk (+x)
	m.p.pitch = -0.05
	m.p.weapon = 0

func _next() -> void:
	i += 1
	lt = 0.0
	m.mouse_down = false
	if i >= shots.size():
		m.get_tree().quit()
		return
	m.hud.caption.text = shots[i][1]
	m.hud.caption.modulate.a = 0
	if kind == "pov":
		_setup_pov(i)
	else:
		_setup_story(i)

func _setup_story(n: int) -> void:
	m.cam.fov = 50
	fp = false
	m.zspeed = 0.4 if n in [2, 3] else 1.0
	match n:
		0:
			m.hour = 6.4
		1:
			m.set_drone(true)
			m.cam.fov = 45
		2:
			m.set_drone(false)
			m.cam.fov = 40
			cam_from.x = cast[0].a + 0.7   # in front of the zombie, a little to the side
		3:
			tree.hp = 99           # keep chopping for the whole shot
			m.mouse_down = true
		4:
			tree.hp = 1            # the last chop fells it
			m.mouse_down = true
			m.set_drone(true)      # red rings make the zombies easy to follow
			m.cam.fov = 55
		5:
			m.set_drone(false)
			m.hour = 21.5
			for z in cast:
				z.hp = 0
			m.W.flare_light.light_energy = 12
			m.p.x = World_FLARE().x
			m.p.z = World_FLARE().y + 2.0
			m.p.a = PI
			m.p.crouch = false
			for k in 34:
				var a := randf_range(-PI * 0.9, -PI * 0.1)
				var r := randf_range(16, 42)
				m.spawn_zombie(World_FLARE().x + cos(a) * r, World_FLARE().y + sin(a) * r, false, -1, World_FLARE())
			m.emit_sound(World_FLARE().x, World_FLARE().y, 250)
			m.cam.fov = 55
		6:
			m.hud.show_card("LAST HARVEST", "Can you survive 3 days?\nPlay free — link in bio")

func _setup_pov(n: int) -> void:
	m.cam.fov = 72
	m.zspeed = 0.3 if n < 2 else 1.0
	if n == 0:   # stand back from the trunk so it doesn't fill the frame
		m.p.x = G.x - 1.45
		m.p.z = G.z - 0.45
		m.p.a = atan2(G.x - m.p.x, G.z - m.p.z) - 0.2
	match n:
		0:
			fp = true
			m.hour = 7.5
			tree.hp = 99
			m.mouse_down = true
		1:
			fp = true
			tree.hp = 1
			m.mouse_down = true
		2:
			fp = false
			m.set_drone(true)
			m.cam.fov = 55

static func World_FLARE() -> Vector2:
	return Vector2(0, -62)

func tick(dt: float) -> void:
	lt += dt
	if i >= shots.size():
		return
	var dur: float = shots[i][0]
	var u := clampf(lt / dur, 0.0, 1.0)
	# script the actors, then let the game simulate (zombie hearing, rings, particles, sound)
	if kind == "pov": _act_pov(i, u, dt)
	else: _act_story(i, u, dt)
	m.update(dt)
	m.PH.g.visible = not fp
	if m.p.swing > 0.15:   # third-person chop swing
		m.PH.g.once("chop")
	if kind == "pov": _cam_pov(i, u)
	else: _cam_story(i, u)
	# caption: fade in, hold, fade out
	var a := minf(lt / 0.3, 1.0) * minf((dur - lt) / 0.3, 1.0)
	m.hud.caption.modulate.a = clampf(a, 0, 1)
	if lt >= dur:
		_next()

func _act_story(n: int, u: float, dt: float) -> void:
	match n:
		2:
			if lt > 2.0 and lt < 2.1:
				m.mouse_down = true     # one chop, heard off screen
			elif lt > 2.2:
				m.mouse_down = false
		4:
			if lt > 0.8:
				m.mouse_down = false
				m.p.crouch = true       # sneak away, silent
				m.p.a = -PI / 2.0
				m.p.x -= 2.1 * dt
				m.p.walk += dt * 2.1 * 2.2

func _act_pov(n: int, u: float, dt: float) -> void:
	match n:
		1:
			if lt > 0.6:
				m.mouse_down = false
			if lt > 1.2:   # turn to see them coming
				var z = cast[0]
				var want := atan2(z.x - m.p.x, z.z - m.p.z)
				m.p.a = lerp_angle(m.p.a, want, minf(1.0, (lt - 1.2) * 1.5))
		2:
			m.p.crouch = true
			m.p.a = -PI / 2.0
			m.p.x -= 2.1 * dt
			m.p.walk += dt * 2.1 * 2.2

func _look(from: Vector3, to: Vector3) -> void:
	m.cam.look_at_from_position(from, to)

func _cam_story(n: int, u: float) -> void:
	var e := u * u * (3.0 - 2.0 * u)   # ease in-out
	match n:
		0: _look(Vector3(85, 46, 100).lerp(Vector3(48, 20, 52), e), Vector3(12, 0, 0))
		1: _look(Vector3(G.x - 2 + 4 * e, 30, G.z + 8), G + Vector3(1, 0, 0))
		2:
			var z = cast[0]
			var a: float = cam_from.x + e * 0.35       # angle fixed at the start of the shot
			_look(Vector3(z.x, 0, z.z) + Vector3(sin(a) * 3.6, 1.35 + e * 0.2, cos(a) * 3.6), Vector3(z.x, 1.55, z.z))
		3:
			var p := Vector3(m.p.x, 0, m.p.z)
			_look(p + Vector3(-3.2 + e * 0.8, 1.9, 2.2 - e * 0.5), G + Vector3(0, 1.1, 0))
		4: _look(G + Vector3(-9 - 3 * e, 15, 13), G + Vector3(-5 - 2 * e, 0, 0))
		5, 6:
			var f := Vector3(World_FLARE().x, 0, World_FLARE().y)
			_look(f + Vector3(3.5 - e, 1.3 + 0.5 * e, 8.0 - 2.5 * e), f + Vector3(-1.0, 1.4, -18))

func _cam_pov(n: int, u: float) -> void:
	if fp:
		var p = m.p
		var eye := (1.05 if p.crouch else 1.62) + sin(p.walk) * 0.035
		var pc := cos(p.pitch)
		var from := Vector3(p.x, eye, p.z)
		_look(from, from + Vector3(sin(p.a) * pc, sin(p.pitch), cos(p.a) * pc))
		if m.shake_v > 0:
			m.cam.position += Vector3(randf_range(-m.shake_v, m.shake_v), randf_range(-m.shake_v, m.shake_v), 0)
			m.shake_v = m.shake_v * 0.7 if m.shake_v > 0.002 else 0.0
	else:
		var e := u * u * (3.0 - 2.0 * u)
		_look(G + Vector3(-8 - 3 * e, 14, 12), G + Vector3(-5 - 2 * e, 0, 0))
		if lt > 4.5 and m.hud.card.modulate.a == 0:
			m.hud.show_card("LAST HARVEST", "Play free — link in bio")
