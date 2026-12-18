extends CanvasLayer
## HUD, title / death / end screens, chapter cards and the intro text. Built in code.

const YELLOW := Color("ffd84a")
const GREEN := Color("8dffb0")
const DIRS := ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]

var root: Control
var hud: Control
var draw: Control           # compass, crosshair, off-screen arrow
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
var craft: RichTextLabel
var caption: Label
signal skip_pressed

var bearing := 0.0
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

	# stats, top-left
	var sp := _panel(hud, 0.0)
	pin(sp, 0, 0, 16, 16)
	var sv := VBoxContainer.new()
	sv.add_theme_constant_override("separation", 2)
	sp.add_child(sv)
	clock = _label(sv, 14, Color("fff3c4"))
	var grid := GridContainer.new()
	grid.columns = 2
	grid.add_theme_constant_override("h_separation", 8)
	sv.add_child(grid)
	for k in [["HEALTH", Color("e74c3c")], ["HUNGER", Color("e0a040")], ["THIRST", Color("4ab0e8")], ["STAMINA", Color("d8d8c0")]]:
		_label(grid, 11).text = k[0]
		bars[k[0]] = _bar(grid, k[1])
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
	var op := _panel(ob, 0.0)
	obj = _label(op, 17, Color("f2e3bd"))
	obj.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	obj.custom_minimum_size = Vector2(336, 0)
	obj.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	var tp := _panel(ob, 0.0)
	tip = _label(tp, 13, Color("e8ecdc"))
	tip.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	tip.custom_minimum_size = Vector2(336, 0)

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
	help.text = "Tab craft · T throw lure · K save · WASD move · Mouse look · Click swing/shoot · Shift sprint (loud) · C crouch · V drone · 1 axe · 2 rifle (LOUD) · B build · R/wheel change piece · E interact/search · F drink · G eat · Q medkit · Esc free mouse"

	craft_panel = _panel(hud, 0.7)
	pin(craft_panel, 0, 0.5, 16, -140)
	craft = _rich(craft_panel, 14)
	craft.custom_minimum_size = Vector2(380, 0)
	craft_panel.visible = false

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
		_fade(b, all or b.value < (98.0 if k == "STAMINA" else 40.0), dt)
		b.get_parent().get_child(b.get_index() - 1).modulate.a = b.modulate.a
	for l in [inv, stance, hunt, tip, clock, obj]:
		var s: Array = _seen.get_or_add(l, ["", 0.0])
		var txt: String = l.text.left(5) if l == clock else l.text
		if s[0] != txt:
			var first: bool = s[0] == "" and l in [inv, stance, hunt]   # nothing changed yet: stay out of the way
			s[0] = txt
			s[1] = 0.0 if first else {tip: 30.0, obj: 30.0}.get(l, 5.0)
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
	# compass
	var c := Vector2(w / 2.0, 10)
	draw.draw_rect(Rect2(c.x - 1, c.y, 2, 7), Color.WHITE)
	for i in DIRS.size():
		var diff := fposmod(i * 45.0 - bearing + 540.0, 360.0) - 180.0
		if absf(diff) < 70.0:
			var s: String = DIRS[i]
			var tw := font.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, 12).x
			draw.draw_string_outline(font, Vector2(c.x + diff * 1.6 - tw / 2.0, c.y + 22), s, HORIZONTAL_ALIGNMENT_LEFT, -1, 12, 7, Color(0.07, 0.07, 0.06, 0.9))
			draw.draw_string(font, Vector2(c.x + diff * 1.6 - tw / 2.0, c.y + 22), s, HORIZONTAL_ALIGNMENT_LEFT, -1, 12, Color(1, 1, 1, 0.75))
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
