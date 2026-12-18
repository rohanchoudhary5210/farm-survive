extends CanvasLayer
## HUD, title / death / end screens, chapter cards and the intro text. Built in code.

const YELLOW := Color("ffd84a")
const GREEN := Color("8dffb0")
const DIRS := ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]

var root: Control
var hud: Control
var draw: Control           # round compass, crosshair, off-screen arrow
var clock: Label
var bars := {}
var inv: RichTextLabel
var stance: Label
var hunt: RichTextLabel
var chap: Label
var obj: Label
var tip: Label
var heard: Label
var prompt: Label
var pbar: ProgressBar
var say: RichTextLabel
var help: Label
var drone_ui: Control
var hurt: ColorRect
var cine: Label
var card: Control
var card_t: Label
var card_s: Label
var screen: Control
var screen_box: VBoxContainer
var skip_btn: Button
var craft_panel: PanelContainer
var loot_panel: PanelContainer   # what is in something you opened, or in the chest
var loot: RichTextLabel
var craft: RichTextLabel
var caption: Label
signal skip_pressed

var bearing := 0.0
var goal := -1.0   # bearing of the objective in degrees, -1 = none
var arrow_on := false
var arrow_pos := Vector2.ZERO
var arrow_ang := 0.0
var cross_on := true
var obj_pulse := 0.0

## Pin a control at anchor (ax, ay) of the screen, offset by (x, y), w wide.
static func pin(c: Control, ax: float, ay: float, x: float, y: float, w := 0.0) -> void:
	c.anchor_left = ax
	c.anchor_right = ax
	c.anchor_top = ay
	c.anchor_bottom = ay
	c.offset_left = x
	c.offset_top = y
	c.offset_right = x + w
	c.offset_bottom = y

func _label(parent: Node, size: int, color := Color.WHITE) -> Label:
	var l := Label.new()
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	l.add_theme_constant_override("outline_size", 7)
	l.add_theme_color_override("font_outline_color", Color(0.07, 0.07, 0.06, 0.9))
	parent.add_child(l)
	return l

func _rich(parent: Node, size: int) -> RichTextLabel:
	var r := RichTextLabel.new()
	r.bbcode_enabled = true
	r.fit_content = true
	r.scroll_active = false
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	r.add_theme_font_size_override("normal_font_size", size)
	r.add_theme_font_size_override("bold_font_size", size)
	r.add_theme_constant_override("outline_size", 7)
	r.add_theme_color_override("font_outline_color", Color(0.07, 0.07, 0.06, 0.9))
	parent.add_child(r)
	return r

func _panel(parent: Node, alpha := 0.45) -> PanelContainer:
	var p := PanelContainer.new()
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.05, 0.08, 0.1, alpha)
	sb.set_corner_radius_all(2)
	sb.set_content_margin_all(10)
	p.add_theme_stylebox_override("panel", sb)
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(p)
	return p

var drone_txt: Label

func _bar(parent: Node, color: Color) -> ProgressBar:
	var b := ProgressBar.new()
	b.show_percentage = false
	b.custom_minimum_size = Vector2(150, 8)
	var bg := StyleBoxFlat.new()
	bg.bg_color = Color(1, 1, 1, 0.15)
	bg.set_corner_radius_all(4)
	var fg := StyleBoxFlat.new()
	fg.bg_color = color
	fg.set_corner_radius_all(4)
	b.add_theme_stylebox_override("background", bg)
	b.add_theme_stylebox_override("fill", fg)
	b.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	parent.add_child(b)
	return b

func _ready() -> void:
	root = Control.new()
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var th := Theme.new()   # a handwritten face, like Rohan's own notes
	th.default_font = load("res://fonts/Kalam-Bold.ttf")
	th.set_font("bold_font", "RichTextLabel", load("res://fonts/Kalam-Bold.ttf"))
	root.theme = th
	add_child(root)

	hud = Control.new()
	hud.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	hud.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(hud)

	hurt = ColorRect.new()
	hurt.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	hurt.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var hs := Shader.new()
	hs.code = """shader_type canvas_item;
uniform float amount = 0.0;
void fragment(){ float d = distance(UV, vec2(0.5)); COLOR = vec4(0.8, 0.0, 0.0, smoothstep(0.3, 0.75, d) * amount); }"""
	hurt.material = ShaderMaterial.new()
	hurt.material.shader = hs
	hurt.material.set_shader_parameter("amount", 0.0)
	root.add_child(hurt)

	draw = Control.new()
	draw.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	draw.mouse_filter = Control.MOUSE_FILTER_IGNORE
	draw.draw.connect(_on_draw)
	hud.add_child(draw)

	# needs, bottom-left: an icon and a thin bar each
	var grid := GridContainer.new()
	grid.columns = 2
	grid.add_theme_constant_override("h_separation", 8)
	grid.add_theme_constant_override("v_separation", 5)
	pin(grid, 0, 1, 18, -118)
	hud.add_child(grid)
	for k in [["STAMINA", Color("e8e4cc")], ["HEALTH", Color("c9453f")], ["THIRST", Color("4a9fe0")], ["HUNGER", Color("e0a030")]]:
		var ic := Control.new()
		ic.custom_minimum_size = Vector2(16, 16)
		ic.mouse_filter = Control.MOUSE_FILTER_IGNORE
		ic.draw.connect(_icon.bind(ic, k[0]))
		grid.add_child(ic)
		bars[k[0]] = _bar(grid, k[1])
	bars.STAMINA.modulate.a = 0.0

	# clock and what you carry, under the compass
	var sp := _panel(hud, 0.0)
	pin(sp, 0, 0, 8, 128)
	var sv := VBoxContainer.new()
	sv.add_theme_constant_override("separation", 2)
	sp.add_child(sv)
	clock = _label(sv, 14, Color("fff3c4"))
	inv = _rich(sv, 13)
	inv.custom_minimum_size = Vector2(300, 0)
	stance = _label(sv, 13)
	hunt = _rich(sv, 13)

	# objective, top-right
	var ob := VBoxContainer.new()
	pin(ob, 1, 0, -376, 16, 360)
	ob.custom_minimum_size = Vector2(360, 0)
	ob.alignment = BoxContainer.ALIGNMENT_BEGIN
	hud.add_child(ob)
	chap = _label(ob, 11, Color(1, 1, 1, 0.6))
	chap.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	var op := _panel(ob, 0.6)
	op.size_flags_horizontal = Control.SIZE_SHRINK_END
	op.get_theme_stylebox("panel").set_content_margin_all(5)
	var oh := HBoxContainer.new()
	op.add_child(oh)
	var dia := Control.new()
	dia.custom_minimum_size = Vector2(20, 20)
	dia.mouse_filter = Control.MOUSE_FILTER_IGNORE
	dia.draw.connect(func(): _diamond(dia, dia.size / 2.0, 7.0))
	oh.add_child(dia)
	obj = _label(oh, 16, Color("f6efdc"))
	obj.add_theme_constant_override("outline_size", 3)
	var tp := _panel(ob, 0.0)
	tip = _label(tp, 13, Color("e8ecdc"))
	tip.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	tip.custom_minimum_size = Vector2(336, 0)
	tip.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT

	heard = _label(hud, 16, Color("ff5b4a"))
	pin(heard, 0.5, 0, -300, 110, 600)
	heard.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	heard.custom_minimum_size = Vector2(600, 0)
	heard.modulate.a = 0

	prompt = _label(hud, 17)
	pin(prompt, 0.5, 1, -300, -175, 600)
	prompt.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	prompt.custom_minimum_size = Vector2(600, 0)
	pbar = _bar(hud, YELLOW)
	pbar.custom_minimum_size = Vector2(160, 6)
	pin(pbar, 0.5, 1, -80, -144, 160)
	pbar.max_value = 1.0

	say = _rich(hud, 22)
	say.custom_minimum_size = Vector2(760, 0)
	pin(say, 0.5, 1, -380, -110, 760)

	help = _label(hud, 11, Color(1, 1, 1, 0.55))
	pin(help, 0, 1, 14, -24)
	help.text = "Tab craft · T throw lure · K save · WASD move · Mouse look · Click swing/shoot · Shift sprint (loud) · C crouch · V drone · 1 axe · 2 rifle (LOUD) · 3 crowbar · B build · R/wheel change piece · E interact/search · F drink · G eat · Q medkit · Esc free mouse"

	craft_panel = _panel(hud, 0.7)
	pin(craft_panel, 0, 0.5, 330, -260)   # beside the inventory, clear of the bars
	craft = _rich(craft_panel, 14)
	craft.custom_minimum_size = Vector2(380, 0)
	craft_panel.visible = false

	loot_panel = _panel(hud, 0.7)
	pin(loot_panel, 0.5, 0.5, 120, -120)   # right of the crosshair
	loot = _rich(loot_panel, 16)
	loot.custom_minimum_size = Vector2(330, 0)
	loot_panel.visible = false

	drone_ui = Control.new()
	drone_ui.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	drone_ui.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var frame := Panel.new()
	frame.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	frame.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var fsb := StyleBoxFlat.new()
	fsb.bg_color = Color(0, 0.16, 0.04, 0.12)
	fsb.border_color = Color(0.47, 1, 0.63, 0.35)
	fsb.set_border_width_all(2)
	frame.add_theme_stylebox_override("panel", fsb)
	drone_ui.add_child(frame)
	drone_txt = _label(drone_ui, 13, GREEN)
	pin(drone_txt, 0.5, 0, -350, 52, 700)
	drone_txt.custom_minimum_size = Vector2(700, 0)
	drone_txt.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	drone_ui.visible = false
	hud.add_child(drone_ui)

	cine = _label(root, 46)
	pin(cine, 0.5, 0.84, -600, -30, 1200)
	cine.custom_minimum_size = Vector2(1200, 0)
	cine.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	cine.modulate.a = 0

	card = ColorRect.new()
	card.color = Color(0, 0, 0, 0.85)
	card.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	card.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var cv := VBoxContainer.new()
	cv.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	cv.alignment = BoxContainer.ALIGNMENT_CENTER
	card.add_child(cv)
	card_t = _label(cv, 54)
	card_t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	card_s = _label(cv, 16, Color(0.67, 0.67, 0.67))
	card_s.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	card.modulate.a = 0
	root.add_child(card)

	screen = ColorRect.new()
	screen.color = Color(0, 0, 0, 0.75)
	screen.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	screen.mouse_filter = Control.MOUSE_FILTER_IGNORE
	screen_box = VBoxContainer.new()
	screen_box.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	screen_box.alignment = BoxContainer.ALIGNMENT_CENTER
	screen_box.add_theme_constant_override("separation", 14)
	screen.add_child(screen_box)
	root.add_child(screen)

	# "Skip intro" button, shown only during the opening cinematic
	skip_btn = Button.new()
	skip_btn.text = "Skip intro  >>   (Space)"
	skip_btn.add_theme_font_size_override("font_size", 16)
	skip_btn.focus_mode = Control.FOCUS_NONE
	pin(skip_btn, 1, 1, -250, -64, 220)
	skip_btn.offset_bottom = -24
	skip_btn.visible = false
	skip_btn.pressed.connect(func(): skip_pressed.emit())
	root.add_child(skip_btn)

	# big reel caption (reel mode only)
	caption = _label(root, 72)
	caption.add_theme_constant_override("outline_size", 14)
	caption.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.9))
	caption.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	caption.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	pin(caption, 0.5, 0.22, -500, 0, 1000)
	caption.modulate.a = 0
	hud.visible = false

## Only show what just changed or needs attention. Tab brings everything back.
var _seen := {}
var hint_t := 12.0   # the key list shows once at the start, later with Tab
func _quiet(dt: float) -> void:
	var all := craft_panel.visible
	for k in bars:
		var b: ProgressBar = bars[k]
		if k == "STAMINA": _fade(b, all or b.value < 98.0, dt)
		else: b.modulate.a = 1.0 if b.value > 25.0 else 0.65 + 0.35 * sin(Time.get_ticks_msec() * 0.006)   # nearly empty: pulses
		b.get_parent().get_child(b.get_index() - 1).modulate.a = b.modulate.a
	for l in [inv, stance, hunt, tip, clock]:
		var s: Array = _seen.get_or_add(l, ["", 0.0])
		var txt: String = l.text.left(5) if l == clock else l.text
		if s[0] != txt:
			var first: bool = s[0] == "" and l in [inv, stance, hunt]   # nothing changed yet: stay out of the way
			s[0] = txt
			s[1] = 0.0 if first else 30.0 if l == tip else 5.0
		s[1] -= dt
		_fade(l, all or s[1] > 0.0, dt)
	_fade(help, all or hint_t > 0.0, dt)
	hint_t -= dt if hud.visible else 0.0
	if hint_t <= 0.0 and not all and help.modulate.a == 0.0:
		help.text = help.text.replace("Tab craft", "Tab craft + all info")

func _fade(c: Control, on: bool, dt: float) -> void:
	c.modulate.a = move_toward(c.modulate.a, 1.0 if on else 0.0, dt * (4.0 if on else 1.2))

## Full-screen message: [[text, size, color], ...]
func show_screen(lines: Array) -> void:
	for c in screen_box.get_children():
		c.queue_free()
	for l in lines:
		var lb := _label(screen_box, l[1], l[2] if l.size() > 2 else Color(0.8, 0.8, 0.8))
		lb.text = l[0]
		lb.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		lb.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		lb.custom_minimum_size = Vector2(700, 0)
		lb.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	screen.visible = true

func show_title(has_save := false) -> void:
	var l := [["LAST HARVEST", 84, Color.WHITE], ["The dead are blind. But they hear everything.", 18], ["Click to begin a new game · headphones recommended", 13, Color(0.53, 0.53, 0.53)]]
	if has_save:
		l.append(["Press L to continue your saved game", 16, YELLOW])
	show_screen(l)

func show_card(t: String, s: String) -> void:
	card_t.text = t
	card_s.text = s
	card.modulate.a = 1

func pulse_obj() -> void:
	obj_pulse = 1.2

func set_heard(t: String) -> void:
	heard.text = t
	heard.modulate.a = 1

func flash_hurt() -> void:
	hurt.material.set_shader_parameter("amount", 0.9)

func say_line(who: String, txt: String) -> void:
	if who == "":
		say.text = ""
		return
	var col := "7fd4ff" if who in ["RADIO", "VOICE", "ZOYA"] else "e8dcc0" if who == "NOTE" else "f0b860"
	say.text = "[center][b][color=#%s]%s[/color][/b]  %s[/center]" % [col, who, txt]

func _process(dt: float) -> void:
	_quiet(dt)
	var a: float = hurt.material.get_shader_parameter("amount")
	if a > 0.0:
		hurt.material.set_shader_parameter("amount", maxf(0.0, a - dt * 4.0))
	if obj_pulse > 0.0:
		obj_pulse -= dt
		obj.scale = Vector2.ONE * (1.0 + 0.06 * sin(obj_pulse / 1.2 * TAU * 2.0) * signf(obj_pulse))
	draw.queue_redraw()

func _on_draw() -> void:
	var font := root.theme.default_font
	var w := draw.size.x
	# compass: the dial turns, you always face up, the diamond on the rim is the objective
	var c := Vector2(70, 70)
	draw.draw_circle(c, 52.0, Color(0.05, 0.08, 0.1, 0.5), true, -1.0, true)
	draw.draw_arc(c, 52.0, 0, TAU, 64, Color(0.93, 0.9, 0.82, 0.7), 1.5, true)
	for i in 24:
		var d := _dial(i * 15.0)
		draw.draw_line(c + d * (46.0 if i % 6 else 43.0), c + d * 50.0, Color(0.93, 0.9, 0.82, 0.35 if i % 6 else 0.8), 1.0, true)
	for i in DIRS.size():
		var sz := 12 if DIRS[i].length() > 1 else 16
		var at := c + _dial(i * 45.0) * 33.0 + Vector2(-font.get_string_size(DIRS[i], HORIZONTAL_ALIGNMENT_LEFT, -1, sz).x / 2.0, sz * 0.35)
		draw.draw_string(font, at, DIRS[i], HORIZONTAL_ALIGNMENT_LEFT, -1, sz, Color("ff8a6a") if i == 0 else Color(0.96, 0.94, 0.88, 0.9 if sz == 16 else 0.5))
	draw.draw_colored_polygon(PackedVector2Array([c + Vector2(0, -9), c + Vector2(6, 7), c + Vector2(0, 3), c + Vector2(-6, 7)]), Color.WHITE)
	if goal >= 0.0:
		_diamond(draw, c + _dial(goal) * 52.0, 7.0)
	# crosshair
	if cross_on:
		var m := draw.size / 2.0
		draw.draw_circle(m, 4.0, Color(0, 0, 0, 0.6))
		draw.draw_circle(m, 3.0, Color(1, 1, 1, 0.85))
	# objective arrow at the screen edge
	if arrow_on:
		var fwd := Vector2(cos(arrow_ang), sin(arrow_ang))
		var side := Vector2(-fwd.y, fwd.x)
		var pts := PackedVector2Array([arrow_pos + fwd * 14, arrow_pos - fwd * 8 + side * 12, arrow_pos - fwd * 8 - side * 12])
		draw.draw_colored_polygon(pts, YELLOW)

## Where a bearing sits on the dial: straight ahead is up.
func _dial(deg: float) -> Vector2:
	return Vector2.UP.rotated(deg_to_rad(deg - bearing))

func _diamond(on: Control, at: Vector2, r: float) -> void:
	for s in [[r + 2.0, Color(0.07, 0.07, 0.06, 0.9)], [r, YELLOW]]:
		on.draw_colored_polygon(PackedVector2Array([at + Vector2(0, -s[0]), at + Vector2(s[0], 0), at + Vector2(0, s[0]), at + Vector2(-s[0], 0)]), s[1])

## Heart, drop, drumstick and bolt, 16x16: first a dark edge, then the shape.
func _icon(ic: Control, k: String) -> void:
	for s in [[1.5, Color(0.07, 0.07, 0.06, 0.9)], [0.0, Color("f6f2e6")]]:
		var g: float = s[0]
		var col: Color = s[1]
		match k:
			"HEALTH":
				ic.draw_circle(Vector2(4.8, 5.5), 3.6 + g, col, true, -1.0, true)
				ic.draw_circle(Vector2(11.2, 5.5), 3.6 + g, col, true, -1.0, true)
				ic.draw_colored_polygon(PackedVector2Array([Vector2(1.6 - g, 7), Vector2(8, 5), Vector2(14.4 + g, 7), Vector2(8, 14.5 + g)]), col)
			"THIRST":
				ic.draw_circle(Vector2(8, 10), 4.6 + g, col, true, -1.0, true)
				ic.draw_colored_polygon(PackedVector2Array([Vector2(8, 1 - g), Vector2(12.2 + g, 8.4), Vector2(3.8 - g, 8.4)]), col)
			"HUNGER":
				ic.draw_line(Vector2(8, 8), Vector2(2.6, 13.4), col, 2.4 + g * 2.0, true)
				ic.draw_circle(Vector2(2, 12.4), 1.6 + g, col, true, -1.0, true)
				ic.draw_circle(Vector2(3.6, 14), 1.6 + g, col, true, -1.0, true)
				ic.draw_circle(Vector2(10, 6), 4.8 + g, col, true, -1.0, true)
			"STAMINA":
				ic.draw_colored_polygon(PackedVector2Array([Vector2(10 + g, 1 - g), Vector2(3 - g, 9 + g), Vector2(7, 9 + g), Vector2(6 - g, 15 + g), Vector2(13 + g, 7 - g), Vector2(9, 7 - g)]), col)
