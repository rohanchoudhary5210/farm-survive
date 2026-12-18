class_name Cel
extends Node
## The drawn look: soft two-tone light, ink lines, flat painted colour, one palette.

# ink where the depth bends. Raw depth is straight across any flat surface, so flat ground never gets lines
const INK := """shader_type spatial;
render_mode unshaded, depth_test_disabled, depth_draw_never, cull_disabled, fog_disabled, shadows_disabled;
uniform sampler2D depth_tex : hint_depth_texture, filter_nearest;
uniform vec3 ink : source_color = vec3(0.045, 0.06, 0.075);
float h(vec3 p) { return fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5453); }
float ns(vec3 p) {
	vec3 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(h(i), h(i + vec3(1,0,0)), f.x), mix(h(i + vec3(0,1,0)), h(i + vec3(1,1,0)), f.x), f.y),
		mix(mix(h(i + vec3(0,0,1)), h(i + vec3(1,0,1)), f.x), mix(h(i + vec3(0,1,1)), h(i + vec3(1,1,1)), f.x), f.y), f.z);
}
void vertex() { POSITION = vec4(VERTEX.xy, 1.0, 1.0); }
void fragment() {
	float c = textureLod(depth_tex, SCREEN_UV, 0.0).r;
	vec4 v = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, c, 1.0);
	vec3 vp = v.xyz / v.w;
	float dist = length(vp);
	vec3 wp = (INV_VIEW_MATRIX * vec4(vp, 1.0)).xyz;
	// the pen presses harder in some places: thickness belongs to the object, not the screen
	float press = dist < 1.3 ? 0.8 : mix(0.45, 1.25, ns(wp * 1.6));
	vec2 px = press * mix(1.9, 0.9, smoothstep(3.0, 45.0, dist)) * (VIEWPORT_SIZE.y / 720.0) / VIEWPORT_SIZE;
	float l = textureLod(depth_tex, SCREEN_UV - vec2(px.x, 0.0), 0.0).r;
	float r = textureLod(depth_tex, SCREEN_UV + vec2(px.x, 0.0), 0.0).r;
	float u = textureLod(depth_tex, SCREEN_UV - vec2(0.0, px.y), 0.0).r;
	float d = textureLod(depth_tex, SCREEN_UV + vec2(0.0, px.y), 0.0).r;
	float e = max(abs(l + r - 2.0 * c), abs(u + d - 2.0 * c)) / max(max(c, max(l, r)), max(u, d));
	float near = 0.05 / max(max(c, max(l, r)), max(u, d));
	vec2 b = min(SCREEN_UV, 1.0 - SCREEN_UV) / px;
	ALBEDO = ink;
	ALPHA = step(1.5, min(b.x, b.y)) * smoothstep(0.02, 0.07, e) * mix(0.9, 0.0, smoothstep(22.0, 95.0, near));
}
"""

# brush: each pixel takes the calmest of its four neighbourhoods (Kuwahara), which turns photo grain into flat dabs.
# then one palette: teal ink in the darks, dusty cream in the lights, red kept for danger
const PAINT := """shader_type canvas_item;
uniform sampler2D scr : hint_screen_texture, filter_nearest;
uniform float brush = 1.0;
uniform float clear = 0.0;   // 0: full dabs (drone), 1: crisp and smooth (Rohan's eyes)
void fragment() {
	vec2 px = SCREEN_PIXEL_SIZE * max(1.0, brush / (SCREEN_PIXEL_SIZE.y * 720.0));
	vec3 best = vec3(0.0); float bv = 1e9;
	vec3 soft = vec3(0.0); float sw = 0.0; float busy = 0.0;
	for (int q = 0; q < 4; q++) {
		vec2 s = vec2(q % 2 == 0 ? 1.0 : -1.0, q < 2 ? 1.0 : -1.0);
		vec3 m = vec3(0.0), m2 = vec3(0.0);
		for (int i = 0; i <= 3; i++) for (int j = 0; j <= 3; j++) {
			vec3 t = textureLod(scr, SCREEN_UV + vec2(float(i), float(j)) * s * px, 0.0).rgb;
			m += t; m2 += t * t;
		}
		m /= 16.0; m2 = abs(m2 / 16.0 - m * m);
		float v = m2.r + m2.g + m2.b;
		if (v < bv) { bv = v; best = m; }
		float w = 1.0 / (0.0004 + v * v * 40.0 + v * 0.05);   // blend the calm sides instead of picking one: no jagged dab edges
		soft += m * w; sw += w; busy += v * 0.25;
	}
	vec3 c = mix(best, mix(soft / sw, textureLod(scr, SCREEN_UV, 0.0).rgb, mix(0.12, 0.8, smoothstep(0.02, 0.06, busy))), clear);   // real edges stay sharp, ground grain is smoothed away
	float l = dot(c, vec3(0.3, 0.59, 0.11));
	float red = smoothstep(0.08, 0.3, c.r - max(c.g, c.b) * 1.25);
	float k = l * 7.0;
	float step_l = (floor(k) + smoothstep(0.3, 0.7, fract(k))) / 7.0;
	c *= mix(1.0, (step_l + 0.02) / (l + 0.02), 0.4 * smoothstep(0.02, 0.12, l) * (1.0 - smoothstep(0.55, 0.7, l)));
	c = mix(vec3(l), c, mix(0.78, 1.25, red));
	c = c * mix(vec3(0.86, 1.0, 1.08), vec3(1.02, 1.0, 0.94), smoothstep(0.15, 0.6, l));
	c += vec3(0.035, 0.07, 0.09) * pow(1.0 - clamp(l, 0.0, 1.0), 5.0) * (1.0 - red);
	COLOR = vec4(c, 1.0);
}
"""

# a sound: three broken chalk strokes spreading over the ground
const RING := """shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled;
uniform vec3 col : source_color; uniform float a = 1.0; uniform float rad = 1.0;
float h(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float ns(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
	return mix(mix(h(i), h(i + vec2(1, 0)), f.x), mix(h(i + vec2(0, 1)), h(i + vec2(1, 1)), f.x), f.y); }
void fragment() {
	vec2 p = UV * 2.0 - 1.0; vec2 w = p * rad;
	float d = (1.0 - length(p)) * rad + (ns(w * 0.9) - 0.5) * 0.5;
	float s = 0.0;
	for (int i = 0; i < 3; i++) {
		float fi = float(i);
		float wide = (0.24 - 0.07 * fi) * (0.4 + ns(w * 0.7 + fi * 9.0));
		float st = 1.0 - smoothstep(wide * 0.7, wide, abs(d - 0.5 - fi * 0.9));
		s = max(s, st * smoothstep(0.28 + 0.12 * fi, 0.36 + 0.12 * fi, ns(w * 0.5 + fi * 17.0)) * (1.0 - 0.25 * fi));
	}
	ALBEDO = col; ALPHA = s * a * smoothstep(0.25, 0.45, ns(w * 9.0) + 0.15);
}
"""
static var _ring_shader: Shader
static func ring(c: Color) -> ShaderMaterial:
	if _ring_shader == null:
		_ring_shader = Shader.new()
		_ring_shader.code = RING
	var m := ShaderMaterial.new()
	m.shader = _ring_shader
	m.set_shader_parameter("col", c)
	return m

var paint: ShaderMaterial
var _done := {}

func setup(cam: Camera3D) -> void:
	get_tree().node_added.connect(func(n): if n is GeometryInstance3D: _flat.call_deferred(n))
	for n in get_parent().find_children("*", "GeometryInstance3D", true, false):
		_flat(n)
	var q := MeshInstance3D.new()
	q.mesh = QuadMesh.new()
	q.mesh.size = Vector2(2, 2)
	q.material_override = _sm(INK)
	q.material_override.render_priority = 127
	q.extra_cull_margin = 16384
	q.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	cam.add_child(q)
	q.position.z = -1
	var layer := CanvasLayer.new()
	layer.layer = 0
	add_child(layer)
	var r := ColorRect.new()
	r.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	paint = _sm(PAINT)
	r.material = paint
	layer.add_child(r)

func _sm(code: String) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = Shader.new()
	m.shader.code = code
	return m

func _flat(n) -> void:
	if not is_instance_valid(n):
		return
	_mat(n.material_override)
	var mesh: Mesh = null
	if n is MeshInstance3D:
		mesh = n.mesh
		for i in n.get_surface_override_material_count():
			_mat(n.get_surface_override_material(i))
	elif n is MultiMeshInstance3D and n.multimesh:
		mesh = n.multimesh.mesh
	if mesh:
		for i in mesh.get_surface_count():
			_mat(mesh.surface_get_material(i))

func _mat(m) -> void:
	if not (m is BaseMaterial3D) or _done.has(m):
		return
	_done[m] = true
	if m.shading_mode == BaseMaterial3D.SHADING_MODE_UNSHADED:
		return
	m.diffuse_mode = BaseMaterial3D.DIFFUSE_TOON
	m.specular_mode = BaseMaterial3D.SPECULAR_DISABLED
	m.roughness_texture = null
	m.roughness = 0.3       # with toon light this is the softness of the shadow edge
	m.metallic = 0.0
	m.normal_enabled = false
	m.backlight_enabled = false
