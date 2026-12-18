extends AudioStreamPlayer
## All sound is synthesised, like the web game: noise bursts and tone sweeps, no audio files.
## Background beds: wind, rain (gain set by the game) and the generator hum.

const RATE := 22050.0

class Voice:
	var noise := true
	var t := 0.0
	var dur := 0.1
	var vol := 0.1
	var lg := 0.0          # log(.001 / vol): exponential fade like WebAudio's exponentialRamp
	var f0 := 100.0
	var lf := 0.0          # log(f1 / f0)
	var wave := 0          # 0 sine, 1 square, 2 sawtooth, 3 triangle
	var highpass := false
	var a := 0.1           # one-pole filter coefficient
	var lp := 0.0
	var ph := 0.0
	var delay := 0.0
	var pan := 0.0         # -1 left .. 1 right

var pb: AudioStreamGeneratorPlayback
var voices: Array = []
var rain_gain := 0.0
var gen_on := false
var master := 0.6
var _wind := 0.0
var _rain := 0.0
var _gph := 0.0
var _glp := 0.0
var _rng := RandomNumberGenerator.new()

func _ready() -> void:
	var g := AudioStreamGenerator.new()
	g.mix_rate = RATE
	g.buffer_length = 0.15
	stream = g
	play()
	pb = get_stream_playback() as AudioStreamGeneratorPlayback

static func _coef(freq: float) -> float:
	return 1.0 - exp(-TAU * freq / RATE)

func noise(dur: float, freq: float, vol: float, highpass := false) -> void:
	var v := Voice.new()
	v.dur = dur
	v.vol = vol
	v.lg = log(0.001 / vol)
	v.a = _coef(freq)
	v.highpass = highpass
	voices.append(v)

func tone(f0: float, f1: float, dur: float, vol: float, wave := 0, delay := 0.0, pan := 0.0) -> void:
	if vol < 0.005:
		return
	var v := Voice.new()
	v.noise = false
	v.dur = dur
	v.vol = vol
	v.lg = log(0.001 / vol)
	v.f0 = f0
	v.lf = log(f1 / f0)
	v.wave = wave
	v.delay = delay
	v.pan = pan
	voices.append(v)

# the game's sound effects
func gun() -> void: noise(0.6, 1800, 1.3); tone(160, 40, 0.3, 0.6, 1)
func thunk() -> void: noise(0.14, 700, 0.5); tone(180, 70, 0.12, 0.3)
func groan(v: float, pan := 0.0) -> void: tone(90 + randf() * 40, 55, 1.2, 0.16 * v, 2, 0.0, pan); tone(180 + randf() * 30, 120, 0.9, 0.05 * v, 3, 0.1, pan)
func beep(hi: bool) -> void: tone(920 if hi else 640, 900 if hi else 630, 0.38, 0.14, 1)
func pickup() -> void: tone(520, 980, 0.15, 0.18)
func hurt() -> void: tone(320, 90, 0.25, 0.3, 3)
func step(v: float) -> void: noise(0.06, 400, 0.12 * v)
func rotor() -> void: noise(0.12, 160, 0.7)
func chop() -> void: noise(0.12, 1200, 0.6); tone(220, 90, 0.1, 0.35)
func hammer() -> void: noise(0.08, 2000, 0.5); tone(600, 300, 0.06, 0.2, 1); tone(600, 300, 0.06, 0.2, 1, 0.18)
func drink() -> void: noise(0.3, 500, 0.25)
func click() -> void: tone(200, 150, 0.12, 0.12, 1)
# the world around you
func step_on(road: bool, v: float) -> void:
	if road: noise(0.07, 1700, 0.1 * v, true); noise(0.05, 500, 0.06 * v)   # gravel crunch
	else: noise(0.09, 320, 0.1 * v)                                          # soft grass
func crow(far: float) -> void:
	var v := 0.05 * (1.0 - far * 0.7)
	for i in randi_range(2, 3):
		tone(760, 520, 0.2, v, 2, i * 0.32)
		noise(0.15, 2200, v * 0.4, true)
func scream(far: float) -> void:   # someone, somewhere, didn't make it
	tone(620, 280, 1.4, 0.05 * (1.0 - far * 0.6), 2)
	tone(640, 300, 1.3, 0.03 * (1.0 - far * 0.6), 3, 0.05)
func cricket() -> void:
	for i in 3:
		tone(4300, 4200, 0.04, 0.015, 3, i * 0.07)
func dog() -> void:
	for i in randi_range(1, 3):
		tone(420, 240, 0.16, 0.035, 2, i * 0.45)
		noise(0.12, 900, 0.02)

func _process(_dt: float) -> void:
	if pb == null:
		return
	var n := pb.get_frames_available()
	if n <= 0:
		return
	var buf := PackedVector2Array()
	buf.resize(n)
	var dt := 1.0 / RATE
	var wa := _coef(380.0)
	var ra := _coef(1400.0)
	var ga := _coef(240.0)
	for i in n:
		var s := 0.0
		var side := 0.0   # panned part: + goes right, - goes left
		var w := _rng.randf() * 2.0 - 1.0
		_wind += wa * (w - _wind)
		s += _wind * 0.06
		if rain_gain > 0.001:
			var r := _rng.randf() * 2.0 - 1.0
			_rain += ra * (r - _rain)
			s += (r - _rain) * rain_gain
		if gen_on:
			_gph = fmod(_gph + 46.0 * dt, 1.0)
			_glp += ga * (_gph * 2.0 - 1.0 - _glp)
			s += _glp * 0.14
		for v in voices:
			if v.delay > 0.0:
				v.delay -= dt
				continue
			if v.t >= v.dur:
				continue
			var k: float = v.t / v.dur
			var g: float = v.vol * exp(v.lg * k)
			if v.noise:
				var x := _rng.randf() * 2.0 - 1.0
				v.lp += v.a * (x - v.lp)
				s += (x - v.lp if v.highpass else v.lp) * g
			else:
				v.ph = fmod(v.ph + v.f0 * exp(v.lf * k) * dt, 1.0)
				var y := 0.0
				match v.wave:
					0: y = sin(TAU * v.ph)
					1: y = 1.0 if v.ph < 0.5 else -1.0
					2: y = v.ph * 2.0 - 1.0
					_: y = 1.0 - 4.0 * absf(v.ph - 0.5)
				if v.pan == 0.0: s += y * g
				else:
					s += y * g * (1.0 - absf(v.pan) * 0.5)
					side += y * g * v.pan * 0.5
			v.t += dt
		var l := clampf((s - side) * master, -1.0, 1.0)
		var r := clampf((s + side) * master, -1.0, 1.0)
		buf[i] = Vector2(l, r)
	pb.push_buffer(buf)
	voices = voices.filter(func(v): return v.t < v.dur)
