extends SceneTree
## Bakes the character animations into res://anim/human.tres (an AnimationLibrary).
## Run once after changing a rig or a clip:
##   Godot_console.exe --headless --path godot -s res://tools/make_anims.gd
## The game only plays these clips; nothing is posed by code at runtime.
##
## Each clip is written as "absolute" rotations in character space: for every bone we say how
## much it is turned from its rest pose (T-pose); bones we don't mention follow their parent.
## Character space: +X = the character's left, +Y up, +Z forward.

const FPS := 30.0

var sk: Skeleton3D
var names := {}       # short name -> bone index
var grest := []       # global rest basis per bone
var lrest := []       # local rest transform per bone

func _init() -> void:
	var lib := AnimationLibrary.new()
	_load_rig("res://assets/new/zombie_villager_male.glb")
	lib.add_animation("zombie_walk", _clip(1.7, true, _zombie_walk))
	lib.add_animation("zombie_idle", _clip(3.2, true, _zombie_idle))
	lib.add_animation("zombie_attack", _clip(0.9, false, _zombie_attack))
	lib.add_animation("zombie_death", _clip(1.3, false, _zombie_death))
	_load_rig("res://assets/new/survivor_rohan.glb")
	lib.add_animation("rohan_idle", _clip(3.0, true, _rohan_idle))
	lib.add_animation("rohan_walk", _clip(1.1, true, _rohan_walk))
	lib.add_animation("rohan_run", _clip(0.72, true, _rohan_run))
	lib.add_animation("rohan_crouch", _clip(1.4, true, _rohan_crouch))
	lib.add_animation("rohan_chop", _clip(0.55, false, _rohan_chop))
	DirAccess.make_dir_recursive_absolute("res://anim")
	var err := ResourceSaver.save(lib, "res://anim/human.tres")
	print("ANIMS saved: ", lib.get_animation_list(), " err ", err)
	quit()

func _load_rig(path: String) -> void:
	var s: Node = load(path).instantiate()
	sk = s.find_children("*", "Skeleton3D", true, false)[0]
	names.clear()
	grest.clear()
	lrest.clear()
	for i in sk.get_bone_count():
		names[sk.get_bone_name(i).trim_prefix("mixamorig_")] = i
		grest.append(sk.get_bone_global_rest(i).basis.orthonormalized())
		lrest.append(sk.get_bone_rest(i))

static func rx(a: float) -> Basis: return Basis(Vector3.RIGHT, a)
static func ry(a: float) -> Basis: return Basis(Vector3.UP, a)
static func rz(a: float) -> Basis: return Basis(Vector3.BACK, a)

## f(phase 0..1) -> {short bone name: absolute Basis delta, "hips_y": metres, "hips_z": metres}
func _clip(length: float, loop: bool, f: Callable) -> Animation:
	var a := Animation.new()
	a.length = length
	a.loop_mode = Animation.LOOP_LINEAR if loop else Animation.LOOP_NONE
	var tracks := {}
	for i in sk.get_bone_count():
		var t := a.add_track(Animation.TYPE_ROTATION_3D)
		a.track_set_path(t, NodePath("Armature/Skeleton3D:" + sk.get_bone_name(i)))
		a.track_set_interpolation_type(t, Animation.INTERPOLATION_CUBIC if not loop else Animation.INTERPOLATION_CUBIC_ANGLE)
		tracks[i] = t
	var pt := a.add_track(Animation.TYPE_POSITION_3D)
	a.track_set_path(pt, NodePath("Armature/Skeleton3D:" + sk.get_bone_name(0)))
	var frames := int(round(length * FPS))
	for fi in frames + 1:
		var time := minf(fi / FPS, length)
		var ph := time / length
		if loop and fi == frames:
			ph = 0.0   # seamless loop
		var d: Dictionary = f.call(ph)
		var posed := []   # posed global basis per bone
		var delta := []
		for i in sk.get_bone_count():
			var parent := sk.get_bone_parent(i)
			var short: String = sk.get_bone_name(i).trim_prefix("mixamorig_")
			var D: Basis = d.get(short, delta[parent] if parent >= 0 else Basis.IDENTITY)
			delta.append(D)
			var G: Basis = D * grest[i]
			posed.append(G)
			var L: Basis = (posed[parent].inverse() * G) if parent >= 0 else G
			a.rotation_track_insert_key(tracks[i], time, L.orthonormalized().get_rotation_quaternion())
		var o: Vector3 = lrest[0].origin + Vector3(0, d.get("hips_y", 0.0), d.get("hips_z", 0.0))
		a.position_track_insert_key(pt, time, o)
	return a

# ---------- shared pieces ----------
## Legs: thigh swing (negative = forward), knee bend (positive = shin back).
func _legs(d: Dictionary, base: Basis, l_swing: float, l_knee: float, r_swing: float, r_knee: float) -> void:
	d.LeftUpLeg = base * rx(l_swing)
	d.LeftLeg = base * rx(l_swing + l_knee)
	d.RightUpLeg = base * rx(r_swing)
	d.RightLeg = base * rx(r_swing + r_knee)
	d.LeftFoot = base * rx(l_swing + l_knee - 0.1)
	d.RightFoot = base * rx(r_swing + r_knee - 0.1)

## Arms hanging down from the T-pose, then swung (negative = forward) with elbow bend (negative = forearm up/forward).
func _arms_down(d: Dictionary, chest: Basis, l_swing: float, l_elbow: float, r_swing: float, r_elbow: float, spread := 0.12) -> void:
	d.LeftArm = chest * rx(l_swing) * rz(-1.42 + spread)
	d.LeftForeArm = chest * rx(l_swing + l_elbow) * rz(-1.42 + spread)
	d.RightArm = chest * rx(r_swing) * rz(1.42 - spread)
	d.RightForeArm = chest * rx(r_swing + r_elbow) * rz(1.42 - spread)

## Arms reaching forward (zombie), droop positive = lower, elbow positive = forearm lower.
func _arms_forward(d: Dictionary, chest: Basis, l_droop: float, r_droop: float, l_elbow := 0.15, r_elbow := 0.2, inward := 0.12) -> void:
	d.LeftArm = chest * rx(l_droop) * ry(-PI / 2.0 + inward)
	d.LeftForeArm = chest * rx(l_droop + l_elbow) * ry(-PI / 2.0 + inward * 1.5)
	d.RightArm = chest * rx(r_droop) * ry(PI / 2.0 - inward)
	d.RightForeArm = chest * rx(r_droop + r_elbow) * ry(PI / 2.0 - inward * 1.5)

func _spine(d: Dictionary, hips: Basis, lean: float, twist := 0.0, side := 0.0) -> Basis:
	d.Hips = hips
	d.Spine = hips * rx(lean * 0.4) * ry(twist * 0.4) * rz(side * 0.4)
	d.Spine1 = hips * rx(lean * 0.7) * ry(twist * 0.7) * rz(side * 0.7)
	d.Spine2 = hips * rx(lean) * ry(twist) * rz(side)
	return d.Spine2

# ---------- zombies ----------
func _zombie_walk(ph: float) -> Dictionary:
	var p := ph * TAU
	var d := {}
	# a limping shamble: the left leg drags, the body rolls over it
	var hips := ry(0.12 * sin(p)) * rz(0.09 * sin(p)) * rx(0.06)
	d.hips_y = -0.04 - 0.035 * absf(sin(p))
	var chest := _spine(d, hips, 0.32 + 0.05 * sin(p * 2.0), -0.15 * sin(p), 0.06 * sin(p))
	var ls := -0.32 * sin(p)
	var rs := 0.48 * sin(p)
	_legs(d, hips, ls, 0.12 + 0.25 * maxf(0.0, sin(p + 0.6)), rs, 0.2 + 0.7 * maxf(0.0, -sin(p - 0.5)))
	_arms_forward(d, chest, 0.28 + 0.1 * sin(p + 0.4), 0.15 + 0.12 * sin(p + 2.1), 0.25, 0.35)
	d.Neck = chest * rx(0.15) * rz(0.18)
	d.Head = chest * rx(0.2 + 0.06 * sin(p * 2.0)) * rz(0.32 + 0.05 * sin(p)) * ry(0.1 * sin(p))
	return d

func _zombie_idle(ph: float) -> Dictionary:
	var p := ph * TAU
	var d := {}
	var hips := rz(0.05 * sin(p)) * ry(0.06 * sin(p * 0.5))
	d.hips_y = -0.03
	var chest := _spine(d, hips, 0.38 + 0.06 * sin(p), 0.1 * sin(p * 0.5), 0.08 * sin(p))
	_legs(d, hips, -0.05, 0.12, 0.08, 0.1)
	_arms_forward(d, chest, 0.75 + 0.1 * sin(p), 0.95 + 0.1 * sin(p + 1.5), 0.3, 0.25)
	d.Neck = chest * rx(0.2)
	d.Head = chest * rx(0.35 + 0.08 * sin(p)) * rz(0.4 * sin(p * 0.5)) * ry(0.25 * sin(p * 0.5 + 1.0))
	return d

func _zombie_attack(ph: float) -> Dictionary:
	var d := {}
	# wind up (0..0.35), lunge and grab (0.35..0.6), pull back
	var lunge := smoothstep(0.25, 0.55, ph) * (1.0 - smoothstep(0.65, 1.0, ph))
	var wind := smoothstep(0.0, 0.3, ph) * (1.0 - smoothstep(0.3, 0.5, ph))
	var hips := rx(0.05 + 0.2 * lunge)
	d.hips_z = 0.18 * lunge
	d.hips_y = -0.05 - 0.06 * lunge
	var chest := _spine(d, hips, 0.25 - 0.25 * wind + 0.45 * lunge)
	_legs(d, hips, -0.1 - 0.4 * lunge, 0.15 + 0.3 * lunge, 0.25 + 0.2 * lunge, 0.25)
	_arms_forward(d, chest, 0.2 - 0.8 * wind + 0.15 * lunge, 0.2 - 0.9 * wind + 0.1 * lunge, 0.1 + 0.5 * lunge, 0.1 + 0.5 * lunge, 0.12 + 0.2 * lunge)
	d.Head = chest * rx(0.1 + 0.3 * lunge)
	return d

func _zombie_death(ph: float) -> Dictionary:
	var d := {}
	# knees give, the body folds and topples backwards to the ground
	var buckle := smoothstep(0.0, 0.35, ph)
	var fall := smoothstep(0.2, 0.85, ph)
	var hips := rx(-1.45 * fall + 0.2 * buckle * (1.0 - fall))
	d.hips_y = -0.75 * fall - 0.25 * buckle * (1.0 - fall)
	d.hips_z = -0.35 * fall
	var chest := _spine(d, hips, 0.2 * buckle - 0.15 * fall, 0.2 * fall, 0.15 * fall)
	_legs(d, hips, -0.6 * buckle + 0.3 * fall, 1.1 * buckle - 0.6 * fall, -0.3 * buckle + 0.2 * fall, 0.8 * buckle - 0.5 * fall)
	d.LeftArm = chest * rz(-0.4 - 0.6 * fall) * rx(-0.6 * (1.0 - fall))
	d.LeftForeArm = chest * rz(-0.3 - 0.6 * fall)
	d.RightArm = chest * rz(0.3 + 0.9 * fall) * rx(-0.5 * (1.0 - fall))
	d.RightForeArm = chest * rz(0.6 + 0.9 * fall)
	d.Head = chest * rx(-0.4 * fall) * rz(0.5 * fall)
	return d

# ---------- Rohan ----------
func _rohan_idle(ph: float) -> Dictionary:
	var p := ph * TAU
	var d := {}
	var hips := rz(0.015 * sin(p))
	var chest := _spine(d, hips, 0.04 + 0.025 * sin(p))   # breathing
	_legs(d, hips, -0.04, 0.06, 0.05, 0.05)
	_arms_down(d, chest, -0.05 + 0.03 * sin(p), -0.15, 0.02 + 0.03 * sin(p + 0.5), -0.2)
	d.Head = chest * rx(-0.03 + 0.02 * sin(p)) * ry(0.15 * sin(p * 0.5))
	return d

func _rohan_walk(ph: float) -> Dictionary:
	var p := ph * TAU
	var d := {}
	var hips := ry(0.08 * sin(p)) * rz(0.03 * sin(p * 2.0))
	d.hips_y = -0.015 + 0.025 * absf(cos(p))
	var chest := _spine(d, hips, 0.08, -0.1 * sin(p))
	_legs(d, hips, -0.5 * sin(p), 0.1 + 0.6 * maxf(0.0, sin(p + PI * 0.6)), 0.5 * sin(p), 0.1 + 0.6 * maxf(0.0, -sin(p + PI * 0.6)))
	_arms_down(d, chest, 0.38 * sin(p), -0.25, -0.38 * sin(p), -0.25)
	return d

func _rohan_run(ph: float) -> Dictionary:
	var p := ph * TAU
	var d := {}
	var hips := ry(0.14 * sin(p)) * rx(0.12)
	d.hips_y = -0.05 + 0.06 * absf(cos(p))
	var chest := _spine(d, hips, 0.22, -0.18 * sin(p))
	_legs(d, hips, -0.85 * sin(p), 0.25 + 1.2 * maxf(0.0, sin(p + PI * 0.55)), 0.85 * sin(p), 0.25 + 1.2 * maxf(0.0, -sin(p + PI * 0.55)))
	_arms_down(d, chest, 0.85 * sin(p), -1.25, -0.85 * sin(p), -1.25, 0.2)
	return d

func _rohan_crouch(ph: float) -> Dictionary:
	var p := ph * TAU
	var d := {}
	var hips := rx(0.35) * ry(0.05 * sin(p))
	d.hips_y = -0.32
	var chest := _spine(d, hips, 0.25)
	_legs(d, hips, -0.95 - 0.3 * sin(p), 1.6, -0.6 + 0.3 * sin(p), 1.5)
	_arms_down(d, chest, -0.5, -0.9, -0.45, -1.0, 0.25)
	d.Head = chest * rx(-0.35)
	return d

func _rohan_chop(ph: float) -> Dictionary:
	var d := {}
	# raise the axe over the right shoulder, then bring it down hard
	var up := smoothstep(0.0, 0.4, ph)
	var down := smoothstep(0.4, 0.62, ph)
	var back := smoothstep(0.75, 1.0, ph)
	var swing := (-2.7 * up + 2.2 * down) * (1.0 - back) + (-0.5) * back * 0.0
	var hips := ry(-0.25 * up + 0.35 * down)
	var chest := _spine(d, hips, 0.05 - 0.15 * up + 0.4 * down * (1.0 - back), -0.35 * up + 0.5 * down * (1.0 - back))
	_legs(d, Basis.IDENTITY, -0.25, 0.2, 0.25, 0.15)
	_arms_down(d, chest, swing - 0.2, -0.4, swing, -0.3, 0.35)
	return d
