extends Node3D
## Builds the farm world and owns the box colliders.
## Every position and size comes from index.html (the web version).

const LAKE := Vector2(85, 70)
const PF := Vector2(-110, 10)        # Patel farm
const FLARE := Vector2(0, -62)       # north meadow
const HOME := Vector2(12, 13)        # your house door
const CHEST := Vector2(16.1, 12.55)   # steel trunk against the front wall
const SHOP := Vector2(24.0, -15.6)    # broken workbench against the barn front, right of the door
const CELL := 8.0                    # collider grid cell size (m)

class Col:
	var x0 := 0.0
	var x1 := 0.0
	var z0 := 0.0
	var z1 := 0.0
	var on := true
	var fence: Node3D = null   # set for fences and walls
	var wall := false
	var cx := 0.0
	var cz := 0.0
	var horiz := false

var colliders: Array = []
var grid := {}                 # Vector2i -> Array[Col]
var fences: Array = []         # Col with fence set
var gaps: Array = []           # {cx, cz, horiz}
var gap_marks: Array = []
var houses: Array = []         # {name, x, z, door: Vector2, loot: {}, searched}
var trunks: Array = []         # {x, z, s, sy, dead, hp, can: [int], col, felled}
var crops: Array = []          # {x, z, s, r, gone}
var pickups: Array = []        # {type, x, z, node, taken}
var cars: Array = []           # strip-for-scrap cars {x, z, done}

var trunk_mm: MultiMesh
var can_mm: MultiMesh
var crop_mm: MultiMesh
var barn_door: Node3D
var barn_opening: Node3D
var truck_light_mat: StandardMaterial3D
var gen: Node3D
var beacon: MeshInstance3D
var flare_light: OmniLight3D
var heli: Node3D
var rotor: Node3D
var fire_lights: Array = []

var _mats := {}
var _meshes := {}
var _models := {}
var M := {}

# ---------- small helpers ----------
static func hx(h: int) -> Color:
	return Color.hex((h << 8) | 0xff)

static func lake_d(x: float, z: float) -> float:
	var dx := x - LAKE.x
	var dz := z - LAKE.y
	var a := atan2(dz, dx)
	return sqrt(dx * dx + dz * dz) - (28.0 + 4.0 * sin(3.0 * a) + 3.0 * sin(5.0 * a + 1.0))

func std(c: int, r := 0.85) -> StandardMaterial3D:
	var k := "%d_%f" % [c, r]
	if not _mats.has(k):
		var m := StandardMaterial3D.new()
		m.albedo_color = hx(c)
		m.roughness = r
		m.metallic_specular = 0.25
		_mats[k] = m
	return _mats[k]

func unlit(c: Color, alpha := 1.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.albedo_color = Color(c, alpha)
	if alpha < 1.0:
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		m.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	return m

func box_mesh(w: float, h: float, d: float) -> BoxMesh:
	var k := "b%f,%f,%f" % [w, h, d]
	if not _meshes.has(k):
		var b := BoxMesh.new()
		b.size = Vector3(w, h, d)
		_meshes[k] = b
	return _meshes[k]

func add_mesh(mesh: Mesh, mat, x: float, y: float, z: float, parent: Node = null) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = mat if mat is Material else std(mat)
	mi.position = Vector3(x, y, z)
	(parent if parent else self).add_child(mi)
	return mi

func box(w: float, h: float, d: float, mat, x: float, y: float, z: float, parent: Node = null) -> MeshInstance3D:
	return add_mesh(box_mesh(w, h, d), mat, x, y, z, parent)

func cyl(rt: float, rb: float, h: float, segs: int, mat, x: float, y: float, z: float, parent: Node = null) -> MeshInstance3D:
	var c := CylinderMesh.new()
	c.top_radius = rt
	c.bottom_radius = rb
	c.height = h
	c.radial_segments = segs
	c.rings = 1
	return add_mesh(c, mat, x, y, z, parent)

## Gable roof: ridge along x, w long, h tall, d deep; y is the eaves height.
func prism(w: float, h: float, d: float, mat, x: float, y: float, z: float, parent: Node = null) -> MeshInstance3D:
	var p := PrismMesh.new()
	p.size = Vector3(d, h, w)
	var mi := add_mesh(p, mat, x, y + h / 2.0, z, parent)
	mi.rotation.y = PI / 2.0
	return mi

func group(x: float, z: float, parent: Node = null) -> Node3D:
	var g := Node3D.new()
	g.position = Vector3(x, 0, z)
	(parent if parent else self).add_child(g)
	return g

## Instance one of the exported .gltf models in godot/models.
func model(file: String, x: float, z: float, rot := 0.0, scl := Vector3.ONE) -> Node3D:
	if not _models.has(file):
		_models[file] = load("res://models/%s.gltf" % file)
	var n: Node3D = _models[file].instantiate()
	n.position = Vector3(x, 0, z)
	n.rotation.y = rot
	n.scale = scl
	add_child(n)
	_upgrade(n)
	return n

## Scanned CC0 models in godot/assets (Poly Haven, reduced in Blender).
## Leaf materials get their RGBA texture (alpha cut-out, both sides lit).
var _scan := {}
var _leaf_mats := {}
func scan(file: String, x: float, z: float, rot := 0.0, scl := 1.0, parent: Node = null) -> Node3D:
	if not _scan.has(file):
		var path := "res://assets/%s.gltf" % file
		if not ResourceLoader.exists(path):
			path = "res://assets/%s.glb" % file
		_scan[file] = load(path)
	var n: Node3D = _scan[file].instantiate()
	n.position = Vector3(x, 0, z)
	n.rotation.y = rot
	n.scale = Vector3.ONE * scl
	(parent if parent else self).add_child(n)
	for mi in meshes_of(n):
		_fix_leaves(mi.mesh)
	return n

func _fix_leaves(mesh: Mesh) -> void:
	for s in mesh.get_surface_count():
		var m = mesh.surface_get_material(s)
		if not (m is BaseMaterial3D):
			continue
		var id: String = m.resource_name.get_slice(".", 0).trim_suffix("_leaves").trim_suffix("_twigs")
		var tex := "res://assets/tex/%s_leaf_rgba.png" % id
		var leafy: bool = m.resource_name.contains("_leaves") or m.resource_name.contains("_twigs") or id in ["fern_02", "grass_medium_02", "shrub_02", "shrub_03", "weed_plant_02"]
		if not leafy or not ResourceLoader.exists(tex):
			continue
		if not _leaf_mats.has(m.resource_name):
			_leaf_mats[m.resource_name] = _leaf(m, load(tex), id.contains("tree"))
		mesh.surface_set_material(s, _leaf_mats[m.resource_name])

## Leaves: crown-shaped soft light, a little sun through them, and a colour of their own for every plant.
var _leaf_shader: Shader
func _leaf(m: StandardMaterial3D, tex: Texture2D, tree: bool) -> ShaderMaterial:
	if _leaf_shader == null:
		_leaf_shader = Shader.new()
		_leaf_shader.code = """shader_type spatial;
render_mode cull_disabled, diffuse_toon, specular_disabled;
uniform sampler2D tex : source_color, filter_linear_mipmap, repeat_enable;
uniform float tree;
varying vec3 vN; varying float vR; varying float vH; varying float vC;
void vertex(){
	vec3 o=MODEL_MATRIX[3].xyz;
	vN=mix(vec3(0.0,1.0,0.0),normalize(VERTEX-vec3(0.2,2.3,0.7)),tree*0.85);
	vN=normalize((MODEL_MATRIX*vec4(vN,0.0)).xyz);
	vR=fract(sin(dot(floor(o.xz*4.0),vec2(12.9898,78.233)))*43758.5453);
	vH=clamp(VERTEX.y/4.2,0.0,1.0);
	vC=fract(sin(dot(floor(VERTEX.xz*1.6+VERTEX.y),vec2(39.3,11.7))+vR*7.0)*24634.63);   // per leaf clump
	float w=sin(TIME*1.5+o.x*0.35+o.z*0.25+VERTEX.x)*0.02;
	VERTEX.xz+=vec2(w,w*0.6)*VERTEX.y*mix(1.0,0.5,tree);
}
void fragment(){
	vec4 t=texture(tex,UV);
	ALPHA=t.a; ALPHA_SCISSOR_THRESHOLD=0.16;
	float l=dot(t.rgb,vec3(0.3,0.59,0.11));
	vec3 tint=mix(vec3(0.36,0.45,0.13),vec3(0.52,0.5,0.14),smoothstep(0.0,0.7,vR));   // olive to yellow-green
	tint=mix(tint,vec3(0.72,0.36,0.1),step(0.8,vR));                                 // a few whole trees turning orange
	tint=mix(tint,vec3(0.8,0.42,0.12),step(0.88,vC)*0.85);                           // and orange clumps in the green ones
	tint=mix(vec3(0.62,0.56,0.2)*mix(0.8,1.1,vR),tint,tree);
	ALBEDO=mix(t.rgb*1.3,tint*(0.45+2.2*l),0.75)*mix(1.0,0.75+0.45*vH,tree);
	NORMAL=normalize((VIEW_MATRIX*vec4(vN,0.0)).xyz);
	BACKLIGHT=ALBEDO*0.45; ROUGHNESS=0.6;
}
"""
	var l := ShaderMaterial.new()
	l.shader = _leaf_shader
	l.set_shader_parameter("tex", tex)
	l.set_shader_parameter("tree", 1.0 if tree else 0.0)
	l.resource_name = m.resource_name
	return l

## Sky: two-tone painted clouds, a warm glow round the sun, a moon and stars at night.
func sky_material() -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = Shader.new()
	m.shader.code = """shader_type sky;
uniform vec3 top : source_color; uniform vec3 horizon : source_color; uniform vec3 lit : source_color;
uniform float night = 0.0; uniform float cover = 0.52;
""" + NOISE + """
void sky(){
	float y=max(EYEDIR.y,0.0);
	vec3 c=mix(horizon,top,smoothstep(0.02,0.55,y));
	float s=max(dot(EYEDIR,LIGHT0_DIRECTION),0.0);
	vec3 warm=mix(lit,vec3(0.5,0.6,0.95),night);
	c+=warm*(pow(s,6.0)*0.16+pow(s,40.0)*0.2)*mix(1.0,0.5,night);
	if(!AT_CUBEMAP_PASS){
		if(night>0.5){
			vec2 g=EYEDIR.xz/(y+0.3)*70.0; vec2 q=fract(g)-0.5;
			c+=vec3(0.8,0.85,1.0)*step(0.985,h21(floor(g)+0.5))*smoothstep(0.16,0.02,length(q))*(night-0.5)*smoothstep(0.1,0.4,y);
		}
		float disc=smoothstep(mix(0.9993,0.9986,night),mix(0.9995,0.99875,night),s);
		vec3 moon=vec3(0.95,0.95,0.88)*(0.75+0.35*vn(EYEDIR.xy*60.0));
		c=mix(c,mix(vec3(2.2,1.9,1.4),moon*1.3,night),disc);
		if(y>0.015){
			vec2 u=EYEDIR.xz/(y+0.22)*1.5+vec2(4.0,1.0);
			vec2 toward=normalize(LIGHT0_DIRECTION.xz)*0.16;
			float n=fbm(u*vec2(1.0,1.3)); float n2=fbm((u+toward)*vec2(1.0,1.3));
			float a=smoothstep(cover,cover+0.09,n)*smoothstep(0.015,0.16,y);
			float light=smoothstep(-0.03,0.03,n-n2);
			c=mix(c,mix(mix(horizon,top,0.45)*0.95,lit,light),a*0.85);
		}
	}
	COLOR=c;
}
"""
	return m

## Lamps and windows that people left burning: only seen after dark.
var _night_mat: StandardMaterial3D
var _night_lamps: Array = []
func set_night(k: float) -> void:
	k = smoothstep(0.35, 0.9, k)
	_night_mat.emission_energy_multiplier = k * 1.6
	for l in _night_lamps:
		l.visible = k > 0.0
		l.light_energy = 2.6 * k

## The first mesh of a scanned model, with the node transform it sits under.
func scan_mesh(file: String) -> Array:
	var n := scan(file, 0, 0)
	var mi: MeshInstance3D = meshes_of(n)[0]
	var xf := Transform3D.IDENTITY
	var p: Node = mi
	while p != n:
		xf = (p as Node3D).transform * xf
		p = p.get_parent()
	n.queue_free()
	remove_child(n)
	return [mi.mesh, xf]

## A copy of a mesh without its leaf surfaces (bare dead trees).
func bare(mesh: Mesh) -> ArrayMesh:
	var out := ArrayMesh.new()
	for s in mesh.get_surface_count():
		var m = mesh.surface_get_material(s)
		if m and (m.resource_name.contains("leaves") or m.resource_name.contains("twig")):
			continue
		out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, mesh.surface_get_arrays(s))
		out.surface_set_material(out.get_surface_count() - 1, m)
	return out

## A copy of a tree with a second, turned and slightly smaller layer of leaves inside the crown (thin scans looked bare).
func fuller(mesh: Mesh) -> ArrayMesh:
	var out := ArrayMesh.new()
	var mid := mesh.get_aabb().get_center()
	for s in mesh.get_surface_count():
		var m = mesh.surface_get_material(s)
		var arr := mesh.surface_get_arrays(s)
		out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
		out.surface_set_material(out.get_surface_count() - 1, m)
		if not (m and m.resource_name.contains("leaves")):
			continue
		var b := Basis(Vector3.UP, 1.9)
		var v: PackedVector3Array = arr[Mesh.ARRAY_VERTEX].duplicate()
		var nrm: PackedVector3Array = arr[Mesh.ARRAY_NORMAL].duplicate()
		for i in v.size():
			var p := v[i] - Vector3(mid.x, 0, mid.z)
			v[i] = b * Vector3(p.x * 0.86, p.y * 0.92 + 0.25, p.z * 0.86) + Vector3(mid.x, 0, mid.z)
			nrm[i] = b * nrm[i]
		arr[Mesh.ARRAY_VERTEX] = v
		arr[Mesh.ARRAY_NORMAL] = nrm
		arr[Mesh.ARRAY_TANGENT] = null
		out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
		out.surface_set_material(out.get_surface_count() - 1, m)
	return out

## Ground plants in 32 m chunks that are only drawn near the camera.
func _scatter(file, spots: Array, view := 60.0, shadows := false, chunk := 32.0) -> void:
	var ms: Array = [file, Transform3D.IDENTITY] if file is Mesh else scan_mesh(file)
	var chunks := {}
	for s in spots:
		var k := Vector2i(floori(s[0] / chunk), floori(s[1] / chunk))
		if not chunks.has(k):
			chunks[k] = []
		chunks[k].append(s)
	for k in chunks:
		var list: Array = chunks[k]
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = ms[0]
		mm.instance_count = list.size()
		for i in list.size():
			var s: Array = list[i]
			mm.set_instance_transform(i, Transform3D(Basis(Vector3.UP, s[3]).scaled(Vector3.ONE * s[2]), Vector3(s[0], s[4] if s.size() > 4 else 0.0, s[1])) * ms[1])
		var mmi := MultiMeshInstance3D.new()
		mmi.multimesh = mm
		mmi.visibility_range_end = view
		mmi.visibility_range_end_margin = 6
		if not shadows:
			mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mmi)

static func meshes_of(n: Node, out: Array = []) -> Array:
	if n is MeshInstance3D:
		out.append(n)
	for c in n.get_children():
		meshes_of(c, out)
	return out

static func _close(a: Color, b: Color) -> bool:
	return absf(a.r - b.r) < 0.02 and absf(a.g - b.g) < 0.02 and absf(a.b - b.b) < 0.02

## Meshes in a model whose base color is `h` (checks both sRGB and linear, whichever the importer kept).
static func meshes_colored(n: Node, h: int) -> Array:
	var want := hx(h)
	var out := []
	for mi in meshes_of(n):
		var m = mi.get_active_material(0)
		if m is BaseMaterial3D and (_close(m.albedo_color, want) or _close(m.albedo_color, want.srgb_to_linear())):
			out.append(mi)
	return out

static func recolor(n: Node, from_h: int, mat: Material) -> void:
	for mi in meshes_colored(n, from_h):
		mi.material_override = mat

## Photo texture from godot/textures (CC0, Poly Haven): colour + normal + roughness, mapped in world metres.
func pbr(id: String, scale := 0.5, tint := Color.WHITE) -> StandardMaterial3D:
	var k := "pbr_%s_%f_%s" % [id, scale, tint.to_html()]
	if _mats.has(k):
		return _mats[k]
	var m := StandardMaterial3D.new()
	m.albedo_texture = load("res://textures/%s_diff.jpg" % id)
	m.albedo_color = tint
	m.normal_enabled = true
	m.normal_texture = load("res://textures/%s_nor.jpg" % id)
	m.roughness_texture = load("res://textures/%s_rough.jpg" % id)
	m.roughness = 1.0
	m.metallic_specular = 0.35
	m.uv1_triplanar = true
	m.uv1_world_triplanar = true
	m.uv1_scale = Vector3.ONE * scale
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	_mats[k] = m
	return m

## The exported models carry small drawn textures (siding, shingles, planks). Swap each for a photo texture.
var _tex_class := {}
func _upgrade(n: Node) -> void:
	for mi in meshes_of(n):
		var m = mi.get_active_material(0)
		if not (m is BaseMaterial3D):
			continue
		if m.albedo_texture == null:
			if m.shading_mode == BaseMaterial3D.SHADING_MODE_PER_PIXEL:
				var c: BaseMaterial3D = m.duplicate()
				c.metallic_specular = 0.3
				mi.material_override = c
			continue
		var rid = m.albedo_texture.get_rid()
		if not _tex_class.has(rid):
			_tex_class[rid] = _classify(m.albedo_texture)
		mi.material_override = _tex_class[rid]

func _classify(tex: Texture2D) -> Material:
	var img := tex.get_image()
	if img == null:
		return pbr("weathered_brown_planks", 0.5)
	img = img.duplicate()
	if img.is_compressed():
		img.decompress()
	img.resize(1, 1, Image.INTERPOLATE_BILINEAR)
	var avg := img.get_pixel(0, 0)
	var looks := [
		[Color("e9e3d3"), "weathered_plank_siding", 0.45, Color(2.1, 1.95, 1.65)],   # house siding
		[Color("8a5a48"), "grey_roof_tiles", 0.5, Color(1.05, 0.6, 0.42)],          # house roof
		[Color("7a3a30"), "grey_roof_tiles", 0.5, Color(0.72, 0.5, 0.45)],           # barn roof
		[Color("a8332b"), "weathered_plank_siding", 0.45, Color(0.78, 0.22, 0.17)],  # red barn
		[Color("8a6a45"), "weathered_brown_planks", 0.5, Color(1, 1, 1)],            # planks, fences
		[Color("9a9284"), "weathered_plank_siding", 0.45, Color(0.58, 0.55, 0.5)],   # ruined house
	]
	var best: Array = looks[4]
	var bd := 1e9
	for l in looks:
		var c: Color = l[0]
		var d := Vector3(c.r - avg.r, c.g - avg.g, c.b - avg.b).length()
		if d < bd:
			bd = d
			best = l
	return pbr(best[1], best[2], best[3])

func planks(base: Color, line: Color, size := 128) -> ImageTexture:
	var img := Image.create(size, size, false, Image.FORMAT_RGB8)
	var rng := RandomNumberGenerator.new()
	rng.seed = int(base.r * 1000.0)
	for x0 in range(0, size, 16):
		var shade := base.darkened(rng.randf() * 0.12)
		for x in range(x0, x0 + 16):
			for y in size:
				var c := line if x - x0 < 2 else shade
				img.set_pixel(x, y, c.lightened(rng.randf() * 0.05))
	return ImageTexture.create_from_image(img)

# ---------- colliders ----------
func _cells(x0: float, z0: float, x1: float, z1: float) -> Array:
	var out := []
	for gx in range(floori(x0 / CELL), floori(x1 / CELL) + 1):
		for gz in range(floori(z0 / CELL), floori(z1 / CELL) + 1):
			out.append(Vector2i(gx, gz))
	return out

func add_col(cx: float, cz: float, w: float, d: float) -> Col:
	var c := Col.new()
	c.x0 = cx - w / 2.0
	c.x1 = cx + w / 2.0
	c.z0 = cz - d / 2.0
	c.z1 = cz + d / 2.0
	c.cx = cx
	c.cz = cz
	colliders.append(c)
	for k in _cells(c.x0, c.z0, c.x1, c.z1):
		if not grid.has(k):
			grid[k] = []
		grid[k].append(c)
	return c

## Colliders overlapping the rectangle (may repeat).
func cols_in(x0: float, z0: float, x1: float, z1: float) -> Array:
	var out := []
	for k in _cells(x0, z0, x1, z1):
		if grid.has(k):
			out.append_array(grid[k])
	return out

func any_col_overlaps(x0: float, z0: float, x1: float, z1: float, skip_fences: bool) -> bool:
	for c in cols_in(x0, z0, x1, z1):
		if c.on and not (skip_fences and c.fence) and c.x0 < x1 and c.x1 > x0 and c.z0 < z1 and c.z1 > z0:
			return true
	return false

## Push e (anything with x and z) out of boxes. Fences block zombies only, walls block both.
func collide(e: Object, r: float, zombie := false) -> Col:
	var hit: Col = null
	for c in cols_in(e.x - r, e.z - r, e.x + r, e.z + r):
		if not c.on or (c.fence and not c.wall and not zombie):
			continue
		if e.x < c.x0 - r or e.x > c.x1 + r or e.z < c.z0 - r or e.z > c.z1 + r:
			continue
		var nx := clampf(e.x, c.x0, c.x1)
		var nz := clampf(e.z, c.z0, c.z1)
		var dx: float = e.x - nx
		var dz: float = e.z - nz
		var d2 := dx * dx + dz * dz
		if d2 >= r * r:
			continue
		if d2 > 1e-6:
			var d := sqrt(d2)
			e.x += dx / d * (r - d)
			e.z += dz / d * (r - d)
		else:
			var l: float = e.x - c.x0
			var rr: float = c.x1 - e.x
			var t: float = e.z - c.z0
			var b: float = c.z1 - e.z
			var m := minf(minf(l, rr), minf(t, b))
			if m == l: e.x = c.x0 - r
			elif m == rr: e.x = c.x1 + r
			elif m == t: e.z = c.z0 - r
			else: e.z = c.z1 + r
		hit = c
	var ld := lake_d(e.x, e.z) + 1.5     # don't walk into the lake
	if ld < 0.0:
		var dx: float = e.x - LAKE.x
		var dz: float = e.z - LAKE.y
		var d := sqrt(dx * dx + dz * dz)
		e.x -= dx / d * ld
		e.z -= dz / d * ld
	e.x = clampf(e.x, -195, 195)
	e.z = clampf(e.z, -195, 195)
	return hit

# ---------- fences: 4 m segments on a grid, lines on even metres ----------
static func snap_fence(x: float, z: float, horiz: bool) -> Vector2:
	if horiz:
		return Vector2(floorf(x / 4.0) * 4.0 + 2.0, roundf(z / 2.0) * 2.0)
	return Vector2(roundf(x / 2.0) * 2.0, floorf(z / 4.0) * 4.0 + 2.0)

func fence_at(cx: float, cz: float, horiz: bool) -> bool:
	for f in fences:
		if f.on and f.cx == cx and f.cz == cz and f.horiz == horiz:
			return true
	return false

func fence_seg(x0: float, z0: float, x1: float, z1: float, wall := false) -> Col:
	var horiz := z0 == z1
	var ln := Vector2(x1 - x0, z1 - z0).length()
	var cx := (x0 + x1) / 2.0
	var cz := (z0 + z1) / 2.0
	var g := model("wall" if wall else "fence", cx, cz, 0.0 if horiz else PI / 2.0, Vector3(ln / 4.0, 1, 1))
	var c := add_col(cx, cz, ln if horiz else 0.35, 0.35 if horiz else ln)
	c.fence = g
	c.wall = wall
	c.horiz = horiz
	fences.append(c)
	return c

func gaps_closed() -> int:
	var n := 0
	for g in gaps:
		if fence_at(g.cx, g.cz, g.horiz):
			n += 1
	return n

# ---------- build the world ----------
func build() -> void:
	M.wood = pbr("weathered_brown_planks", 0.5)
	M.soil = pbr("farm_soil", 0.4)
	M.glass = StandardMaterial3D.new()
	M.glass.albedo_color = hx(0x9ec3d6)
	M.glass.roughness = 0.15
	M.glass.metallic = 0.3
	M.dark = std(0x1a1a1a, 0.6)
	_night_mat = M.glass.duplicate()
	_night_mat.albedo_color = hx(0x5d6f78)
	_night_mat.emission_enabled = true
	_night_mat.emission = Color("ff9c44")
	_ground()
	_farm()
	_houses()
	_fences()
	_wasteland()
	_nature()
	_hill_forest()
	_story_props()
	_outside_mood()

const NOISE := """
float h21(vec2 p){p=fract(floor(p+0.5)*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float vn(vec2 p){vec2 i=floor(p);vec2 f=fract(p);f=f*f*(3.0-2.0*f);return mix(mix(h21(i),h21(i+vec2(1.0,0.0)),f.x),mix(h21(i+vec2(0.0,1.0)),h21(i+1.0),f.x),f.y);}
float fbm(vec2 p){float v=0.0;float a=0.5;for(int i=0;i<5;i++){v+=a*vn(p);p*=2.03;a*=0.5;}return v;}
float lakeD(vec2 p){vec2 d=p-vec2(85.0,70.0);float a=atan(d.y,d.x);return length(d)-(28.0+4.0*sin(3.0*a)+3.0*sin(5.0*a+1.0));}
"""

func _ground() -> void:
	var gs := Shader.new()
	gs.code = """shader_type spatial;
render_mode diffuse_toon;
uniform sampler2D grass_c : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D grass_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D grass_r : hint_roughness_r, filter_linear_mipmap, repeat_enable;
uniform sampler2D dirt_c : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D dirt_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D dirt_r : hint_roughness_r, filter_linear_mipmap, repeat_enable;
uniform sampler2D sand_c : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D sand_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
varying vec3 vW;
""" + NOISE + """
void vertex(){ vW=(MODEL_MATRIX*vec4(VERTEX,1.0)).xyz; }
float seg(vec2 p, vec2 a, vec2 b){ vec2 d=b-a; return length(p-a-d*clamp(dot(p-a,d)/dot(d,d),0.0,1.0)); }
void fragment(){
	vec2 p=vW.xz;
	float n=fbm(p*0.05); float n2=fbm(p*0.13+7.0);
	// grass at two scales so the photo doesn't visibly repeat
	vec2 ug=p/3.2; vec2 ug2=p/9.7+vec2(0.37,0.71);
	vec3 gc=mix(texture(grass_c,ug).rgb,texture(grass_c,ug2).rgb,0.4+0.3*vn(p*0.2));
	gc*=mix(vec3(1.0),vec3(0.9,0.97,0.78),smoothstep(0.35,0.62,n));
	gc*=mix(vec3(1.0),vec3(1.08,1.02,0.8),smoothstep(0.5,0.72,n2)*0.6);   // dry yellow patches
	gc*=vec3(0.92,0.84,0.56);   // dead, rain-soaked grass
	float fd=mix(0.8,1.0,smoothstep(6.0,60.0,length(vW-CAMERA_POSITION_WORLD)));   // calm the photo detail far away
	gc=mix(gc,textureLod(grass_c,ug,11.0).rgb*vec3(0.92,0.84,0.56)*mix(vec3(0.62,0.78,0.72),vec3(1.12,1.05,1.0),smoothstep(0.44,0.54,n2)),fd*0.95);
	vec3 gn=mix(texture(grass_n,ug).rgb,vec3(0.5,0.5,1.0),fd*0.6); float gr=texture(grass_r,ug).r;
	vec2 ud=p/3.0;
	vec3 dc=texture(dirt_c,ud).rgb*vec3(1.3,1.15,0.95); vec3 dn=texture(dirt_n,ud).rgb; float dr=texture(dirt_r,ud).r;
	dc=mix(dc,textureLod(dirt_c,ud,11.0).rgb*vec3(1.3,1.15,0.95),fd*0.6);
	vec2 us=p/2.5;
	vec3 sc=texture(sand_c,us).rgb; vec3 sn=texture(sand_n,us).rgb;
	gc*=mix(vec3(0.62,0.78,0.56),vec3(0.98,0.86,0.68),smoothstep(0.36,0.6,fbm(p*0.028+3.0)));   // green hollows, golden rises
	float dm=smoothstep(0.6,0.72,fbm(p*0.08+21.0))*(0.6+0.4*vn(p*0.9));
	float rd=min(abs(p.x),abs(p.y))+(vn(p*0.7)-0.5)*1.4;
	float road=1.0-smoothstep(2.3,3.3,rd);
	// trodden paths from the doors to the road, and bare ploughed fields
	float walk=min(min(seg(p,vec2(12.0,14.5),vec2(0.0,15.0)),seg(p,vec2(18.0,-16.0),vec2(12.0,0.0))),min(seg(p,vec2(-6.0,9.0),vec2(0.0,11.0)),min(seg(p,vec2(-9.0,4.0),vec2(0.0,3.0)),seg(p,vec2(-15.0,-10.0),vec2(0.0,-9.0)))));
	road=max(road,1.0-smoothstep(0.5,1.5,walk+(vn(p*1.3)-0.5)*0.9));
	vec2 fq=abs(vec2(abs(p.x)-21.0,p.y-27.0))-vec2(15.6,10.2);
	float field=1.0-smoothstep(-0.2,0.5,max(fq.x,fq.y)+(vn(p*1.1)-0.5)*0.9);
	road=max(road,field);
	float edge=vn(p*1.7)*0.35;   // ragged grass edge
	float wd=clamp(smoothstep(0.15+edge,0.65+edge,dm*0.85+road),0.0,1.0);
	float rut=smoothstep(0.25,0.0,abs(abs(min(abs(p.x),abs(p.y)))-1.0)-0.15)*road;
	dc*=mix(vec3(1.0),vec3(0.62,0.52,0.42),field);
	vec3 c=mix(gc,dc*(1.0-rut*0.18),wd);
	vec3 nm=mix(gn,dn,wd); float rg=mix(gr,dr,wd);
	// close up only: tyre tread in the ruts, dry leaves in the grass
	if(fd<0.88){
		float along=abs(p.x)<abs(p.y)?p.y:p.x; float across=abs(p.x)<abs(p.y)?p.x:p.y;
		float tyre=smoothstep(0.17,0.1,abs(abs(across)-1.0))*road*(1.0-field);
		c*=1.0-0.22*tyre*step(0.45,fract(along*5.0+across*1.5))*step(0.3,h21(floor(vec2(along*0.5,across))));
		vec2 lc=floor(p*3.0); vec2 lf=fract(p*3.0)-0.25-0.5*vec2(h21(lc+1.7),h21(lc+4.2));
		lf=h21(lc)<0.5?lf:lf.yx;   // lying one way or the other
		float leaf=smoothstep(1.0,0.75,length(lf*vec2(11.0,22.0)))*step(0.5,h21(lc+8.8))*(1.0-wd*0.7);
		c=mix(c,mix(vec3(0.55,0.3,0.1),vec3(0.42,0.33,0.16),h21(lc+2.0)),leaf*(1.0-fd));
	}
	float ld=lakeD(p);
	float shore=(1.0-smoothstep(0.0,6.0+edge*6.0,ld))*(1.0-road);
	c=mix(c,sc,shore); nm=mix(nm,sn,shore);
	float wet=1.0-smoothstep(-1.0,1.5,ld);
	c=mix(c,sc*0.5,wet); rg=mix(rg,0.35,wet);
	// wet mud and standing water in the low spots
	float low=fbm(p*0.22+40.0)+0.08*wd+0.05*rut;
	float damp=smoothstep(0.48,0.65,low)*(1.0-wet);
	float pud=smoothstep(0.65,0.672,low)*(1.0-wet)*(1.0-smoothstep(190.0,200.0,length(p)));
	c*=mix(1.0,0.62,damp); rg=mix(rg,0.45,damp*wd);
	c=mix(c,c*0.35,pud); rg=mix(rg,0.04,pud); nm=mix(nm,vec3(0.5,0.5,1.0),pud);
	float farm=1.0-smoothstep(38.0,41.0,max(abs(p.x),abs(p.y)));
	c*=mix(vec3(1.0),vec3(0.95,1.03,0.92),farm*0.5);
	// far hills: dense dark woods seen from a distance, with a few clearings
	float hill=smoothstep(215.0,300.0,length(p));
	float canopy=smoothstep(0.38,0.5,fbm(p*0.02+3.0))*(0.75+0.25*vn(p*0.4));
	vec3 woods=vec3(0.13,0.17,0.08)*(0.7+0.6*vn(p*0.15))*(0.8+0.4*vn(p*1.3));
	float rdh=1.0-smoothstep(5.0,8.0,min(abs(p.x),abs(p.y)));
	c=mix(c,woods,hill*canopy*(1.0-rdh)); rg=mix(rg,0.9,hill*canopy);
	ALBEDO=c; ROUGHNESS=mix(0.35,rg,pud); SPECULAR=0.2+0.3*max(wet,pud);
}
"""
	var gm := ShaderMaterial.new()
	gm.shader = gs
	for k in [["grass", "leafy_grass"], ["dirt", "dirt"], ["sand", "coast_sand_01"]]:
		gm.set_shader_parameter(k[0] + "_c", load("res://textures/%s_diff.jpg" % k[1]))
		gm.set_shader_parameter(k[0] + "_n", load("res://textures/%s_nor.jpg" % k[1]))
		if k[0] != "sand":
			gm.set_shader_parameter(k[0] + "_r", load("res://textures/%s_rough.jpg" % k[1]))
	# baked by tools/bake_world.gd; built here only if the baked file is missing
	var tm: Mesh = load("res://baked/terrain.res") if ResourceLoader.exists("res://baked/terrain.res") else _terrain_mesh()
	add_mesh(tm, gm, 0, 0, 0)

	var ws := Shader.new()
	ws.code = """shader_type spatial;
render_mode blend_mix, depth_draw_always, cull_disabled;
varying vec3 vW;
""" + NOISE + """
float wav(vec2 p, float t){ return vn(p*0.9+vec2(t*0.35,t*0.2))*0.6+vn(p*2.3-vec2(t*0.5,-t*0.3))*0.3+vn(p*6.0+vec2(t,t*0.7))*0.1; }
void vertex(){ vW=(MODEL_MATRIX*vec4(VERTEX,1.0)).xyz; }
void fragment(){
	float t=TIME;
	float d=lakeD(vW.xz); if(d>0.0) discard;
	float depth=clamp(-d/14.0,0.0,1.0);
	vec2 p=vW.xz; float e=0.08;
	float h=wav(p,t);
	vec2 g=vec2(wav(p+vec2(e,0.0),t)-h, wav(p+vec2(0.0,e),t)-h)/e;
	NORMAL_MAP=normalize(vec3(-g.x*0.35,-g.y*0.35,1.0))*0.5+0.5;
	vec3 c=mix(vec3(0.05,0.16,0.15),vec3(0.015,0.06,0.09),depth);
	float foam=(1.0-smoothstep(0.0,1.2,-d+sin(t*1.5+vW.x*0.3)*0.3))*smoothstep(0.35,0.6,vn(p*3.0+t*0.4));
	ALBEDO=mix(c,vec3(0.85,0.88,0.86),foam);
	ROUGHNESS=mix(0.03,0.6,foam); METALLIC=0.0; SPECULAR=0.6;
	ALPHA=clamp(mix(0.72,0.97,depth)+foam,0.0,1.0);
}
"""
	var wm := ShaderMaterial.new()
	wm.shader = ws
	var wp := PlaneMesh.new()
	wp.size = Vector2(90, 90)
	add_mesh(wp, wm, LAKE.x, 0.06, LAKE.y)

## The valley floor is flat (everything in the game stands at y = 0); outside 195 m the
## ground rises into wooded hills that close the horizon.
var _hn: FastNoiseLite
func terrain_h(x: float, z: float) -> float:
	if not _hn:
		_hn = FastNoiseLite.new()
		_hn.seed = 9
		_hn.frequency = 0.0035
		_hn.fractal_octaves = 4
	var r := Vector2(x, z).length()
	if r < 195:
		return 0.0
	var k := smoothstep(195.0, 340.0, r)
	return k * k * (14.0 + 70.0 * (_hn.get_noise_2d(x, z) * 0.5 + 0.5)) + smoothstep(500.0, 900.0, r) * 60.0

func _terrain_mesh() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var half := 900.0
	var step := 7.5
	var n := int(half * 2 / step)
	for iz in n + 1:
		for ix in n + 1:
			var x := -half + ix * step
			var z := -half + iz * step
			st.set_uv(Vector2(x, z))
			st.add_vertex(Vector3(x, terrain_h(x, z), z))
	for iz in n:
		for ix in n:
			var a := iz * (n + 1) + ix
			st.add_index(a); st.add_index(a + 1); st.add_index(a + n + 1)
			st.add_index(a + 1); st.add_index(a + n + 2); st.add_index(a + n + 1)
	st.generate_normals()
	st.generate_tangents()
	return st.commit()

## Forest on the hills: scanned trees, drawn only out to the fog.
func _hill_forest() -> void:
	terrain_h(0, 0)   # makes sure the hill noise exists (the terrain itself may come from the baked file)
	var R := RandomNumberGenerator.new()
	R.seed = 21
	var spots := [[], []]
	var tries := 0
	while tries < 20000 and spots[0].size() + spots[1].size() < 900:
		tries += 1
		var a := R.randf() * TAU
		var r := 203.0 + pow(R.randf(), 1.6) * 140.0
		var x := cos(a) * r
		var z := sin(a) * r
		if absf(x) < 8 or absf(z) < 8:   # roads run out through the hills
			continue
		if _hn.get_noise_2d(x * 3.0, z * 3.0) < -0.25:   # clearings
			continue
		var kind := 1 if R.randf() < 0.3 else 0
		spots[kind].append([x, z, (1.4 + R.randf() * 0.9) * (1.0 if kind == 0 else 1.2), R.randf() * TAU, terrain_h(x, z) - 0.3])
	_scatter("tree_small_02", spots[0], 420, true, 60.0)
	_scatter("island_tree_02", spots[1], 420, true, 60.0)

## Old limewash over brick: yellowed, damp near the ground, rain streaks, peeled patches showing the bricks, a grey plinth.
const PLASTER := """
shader_type spatial;
render_mode diffuse_toon, specular_disabled;
varying vec3 wp; varying vec3 wn;
float h2(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float ns(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
	return mix(mix(h2(i), h2(i + vec2(1, 0)), f.x), mix(h2(i + vec2(0, 1)), h2(i + vec2(1, 1)), f.x), f.y); }
float fbm(vec2 p){ return ns(p) * 0.55 + ns(p * 2.3) * 0.3 + ns(p * 5.7) * 0.15; }
void vertex(){ wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; wn = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz); }
void fragment(){
	vec2 p = vec2(abs(wn.z) > 0.5 ? wp.x : wp.z, wp.y);   // across the wall, up
	vec3 col = vec3(0.74, 0.67, 0.53) * (0.92 + 0.12 * ns(p * 9.0));
	col = mix(col, vec3(0.68, 0.6, 0.44), smoothstep(0.45, 0.8, fbm(p * vec2(0.8, 0.25) + 3.0)) * 0.55);
	col *= 1.0 - 0.38 * smoothstep(1.3, 0.2, wp.y) * (0.6 + 0.4 * ns(p * vec2(3.0, 1.0)));
	col *= 1.0 - 0.2 * smoothstep(0.6, 0.9, ns(vec2(p.x * 6.0, 0.0))) * smoothstep(3.3, 1.2, wp.y);
	float e = fbm(p * 1.3 + 7.0) + 0.12 * smoothstep(1.5, 0.3, wp.y);
	float peel = smoothstep(0.64, 0.66, e);
	float rim = smoothstep(0.6, 0.64, e) * (1.0 - peel);
	vec2 b = vec2(p.x / 0.23 + 0.5 * mod(floor(p.y / 0.075), 2.0), p.y / 0.075);
	vec3 brick = mix(vec3(0.5, 0.24, 0.15), vec3(0.64, 0.34, 0.21), h2(floor(b)));
	brick = mix(brick, vec3(0.58, 0.54, 0.48), min(step(0.9, fract(b.x)) + step(0.8, fract(b.y)), 1.0));
	col = mix(col * (1.0 - 0.4 * rim), brick, peel);
	col = mix(col, vec3(0.42, 0.41, 0.38) * (0.85 + 0.3 * ns(p * 7.0)), step(wp.y, 0.45));
	ALBEDO = col;
}
"""

## Rohan's house (10 x 8 m, door to +z), built from parts so it has real windows, a door and wear.
func _home() -> void:
	var g := group(0, 0)
	var plaster := ShaderMaterial.new()
	plaster.shader = Shader.new()
	plaster.shader.code = PLASTER
	var wood := std(0x5b3e26, 0.8)
	var iron := std(0x2b2724, 0.5)
	var cement := std(0x8d887d, 0.9)
	var paint := std(0x3e6866, 0.7)
	box(10, 3.2, 8, plaster, 12, 1.6, 8, g)
	# roof: plaster gables under two tiled slopes, ridge cap, fascia
	prism(10.0, 2.3, 9.0, plaster, 12, 3.2, 8, g)
	var tiles := pbr("grey_roof_tiles", 0.5, Color(1.05, 0.6, 0.42))
	var th := atan2(2.3, 4.5)
	for sd in [1, -1]:
		var n := Vector3(0, cos(th), sin(th) * sd)
		var s := box(10.8, 0.12, 5.12, tiles, 12, 0, 0, g)
		s.position = Vector3(12, 3.2 + 1.15, 8 + 2.25 * sd) + n * 0.07
		s.rotation.x = th * sd
		box(10.9, 0.2, 0.05, wood, 12, 3.15, 8 + 4.55 * sd, g)
	box(11.0, 0.14, 0.34, std(0x6a3121, 0.8), 12, 5.56, 8, g)
	# broken tiles: holes and slipped tiles on the slopes, pieces on the ground
	var hole := std(0x17110e, 1.0)
	var tile := std(0x93472f, 0.8)
	for t in [[8.6, 0.35, 1, 0.7, 0.5], [14.9, 0.6, 1, 0.5, 0.45], [10.8, 0.25, -1, 0.9, 0.55], [15.6, 0.7, -1, 0.45, 0.4], [9.3, 0.8, 1, 0.35, 0.3]]:
		var n := Vector3(0, cos(th), sin(th) * t[2])
		var at := Vector3(t[0], 3.2 + 2.3 * t[1], 8 + 4.5 * (1.0 - t[1]) * t[2])
		var h := box(t[3], 0.02, t[4], hole, 0, 0, 0, g)
		h.position = at + n * 0.14
		h.rotation.x = th * t[2]
		var sl := box(0.32, 0.04, 0.42, tile, 0, 0, 0, g)
		sl.position = at + n * 0.17 + Vector3(t[3] * 0.6, 0, 0)
		sl.rotation = Vector3(th * t[2], 0.5, 0.15)
	for p in [[8.2, 13.6, 0.4], [8.9, 14.2, 2.1], [15.6, 13.4, 1.0], [7.6, 13.1, 2.7], [16.4, 14.0, 0.2]]:
		box(0.26, 0.03, 0.2, tile, p[0], 0.015, p[1], g).rotation = Vector3(0.1, p[2], 0.08)
	# chimney with soot
	box(0.8, 2.0, 0.8, plaster, 15, 4.8, 6, g)
	box(0.9, 0.12, 0.9, std(0x2a2623, 0.9), 15, 5.86, 6, g)
	# windows: frame, cross bars, sill, lintel, iron grill, shutters (glass glows at night)
	var shutter := std(0x52705a, 0.8)
	for w in [[9.2, 12, 0.0, 1], [14.8, 12, 0.0, 2], [10, 4, PI, 0], [14, 4, PI, 1], [7, 8, -PI / 2, 2], [17, 8, PI / 2, 1]]:
		var wg := Node3D.new()
		wg.position = Vector3(w[0], 0, w[1])
		wg.rotation.y = w[2]
		g.add_child(wg)
		box(1.0, 1.0, 0.03, _night_mat, 0, 1.5, 0.02, wg)
		for f in [[1.2, 0.09, 0, 2.04], [1.2, 0.09, 0, 0.96], [0.09, 1.1, -0.56, 1.5], [0.09, 1.1, 0.56, 1.5], [0.05, 1.0, 0, 1.5], [1.0, 0.05, 0, 1.75]]:
			box(f[0], f[1], 0.1, wood, f[2], f[3], 0.05, wg)
		box(1.45, 0.07, 0.24, cement, 0, 0.88, 0.1, wg)
		box(1.45, 0.14, 0.06, cement, 0, 2.16, 0.03, wg)
		for i in 6:
			box(0.022, 1.04, 0.022, iron, -0.45 + i * 0.18, 1.5, 0.14, wg)
		for y in [1.2, 1.8]:
			box(1.1, 0.03, 0.012, iron, 0, y, 0.15, wg)
		if w[3] >= 1:   # one shutter open flat against the wall
			box(0.5, 1.05, 0.04, shutter, -0.88, 1.5, 0.04, wg)
		if w[3] == 2:   # the other hangs off one hinge
			var hs := box(0.5, 1.05, 0.04, shutter, 0.9, 1.45, 0.12, wg)
			hs.rotation = Vector3(0, -0.5, 0.12)
	# door: frame, two painted leaves with panels, iron latch, bare wood where the paint flaked off
	var dg := group(12, 12, g)
	for f in [[0.11, 2.3, -0.72, 1.35], [0.11, 2.3, 0.72, 1.35], [1.55, 0.12, 0, 2.5]]:
		box(f[0], f[1], 0.16, wood, f[2], f[3], 0.05, dg)
	box(1.32, 2.2, 0.05, paint, 0, 1.3, 0.03, dg)
	box(0.02, 2.2, 0.07, std(0x1d2524), 0, 1.3, 0.04, dg)
	for p in [[-0.33, 0.8], [0.33, 0.8], [-0.33, 1.75], [0.33, 1.75]]:
		box(0.44, 0.7, 0.03, std(0x34595a, 0.7), p[0], p[1], 0.065, dg)
	box(0.2, 0.035, 0.03, iron, 0.06, 1.3, 0.08, dg)
	box(0.05, 0.08, 0.03, iron, 0.14, 1.24, 0.09, dg)
	for p in [[-0.5, 0.45, 0.2, 0.14], [0.42, 2.15, 0.26, 0.1], [0.55, 1.1, 0.12, 0.2]]:
		box(p[2], p[3], 0.006, std(0x7a6247, 0.9), p[0], p[1], 0.083, dg)
	box(0.1, 0.12, 0.08, std(0xdad2b2, 0.5), 0.0, 2.75, 0.06, dg)   # bulb holder over the door
	# porch: cracked slab and step, wooden posts, rusty tin sheet on a beam
	box(5.5, 0.2, 2.0, cement, 12, 0.1, 13, g)
	box(1.6, 0.1, 0.4, cement, 12, 0.05, 14.2, g)
	for c in [[10.6, 13.3, 0.7], [13.4, 12.6, -0.4]]:
		box(c[2] * 1.2, 0.005, 0.02, std(0x3e3a35), c[0], 0.203, c[1], g).rotation.y = c[2]
	for x in [9.5, 14.5]:
		box(0.14, 2.6, 0.14, wood, x, 1.5, 13.85, g)
	box(6.0, 0.1, 0.12, wood, 12, 2.82, 13.85, g)
	var tin := Node3D.new()
	tin.position = Vector3(12, 2.95, 13.05)
	tin.rotation.x = 0.1
	g.add_child(tin)
	box(6.0, 0.03, 2.3, std(0x7b6c5e, 0.6), 0, 0, 0, tin)
	for i in 15:
		box(0.05, 0.03, 2.3, std(0x6e5f52, 0.6), -2.8 + i * 0.4, 0.025, 0, tin)
	for r in [[-1.6, 0.4, 1.2], [1.9, -0.6, 0.8]]:
		box(r[2], 0.01, r[2] * 0.6, std(0x7a3d22, 0.9), r[0], 0.045, r[1], tin)
	# things on the porch and around the house
	for t in [["chair_wooden", 10.3, 13.1, 0.5, 0.2], ["matka_clay_pot", 14.2, 12.35, 0.0, 0.2], ["sack_grain", 9.0, 12.45, 0.3, 0.2],
			["sack_grain", 9.6, 12.35, 1.3, 0.2], ["bed_charpai", 16.2, 14.6, 0.25, 0.0], ["bicycle_old", 6.35, 10.2, PI / 2, 0.0]]:
		scan("new/" + t[0], t[1], t[2], t[3], 1.0, g).position.y = t[4]
	# washing line beside the house: sun-faded clothes left out, one blown down into the dirt
	for x in [18.6, 23.0]:
		box(0.08, 2.0, 0.08, wood, x, 1.0, 9.0, g).rotation.z = 0.04 if x < 20 else -0.06
	box(4.4, 0.012, 0.012, iron, 20.8, 1.93, 9.0, g)
	for c in [[19.3, 0.55, 0.75, 0xa8506a], [20.2, 0.6, 0.55, 0x55708a], [21.1, 0.45, 0.9, 0xc9b98a], [22.2, 0.5, 0.42, 0xd8d0b8]]:
		box(c[1], c[2], 0.012, std(c[3], 0.95), c[0], 1.93 - c[2] / 2.0, 9.0, g).rotation = Vector3(0.08, 0.05, 0.03)
	box(0.6, 0.012, 0.5, std(0x6f6a3e, 0.95), 21.6, 0.02, 9.9, g).rotation.y = 0.6
	# warning board leant on the front wall, painted by hand
	var bd := box(1.0, 0.55, 0.03, wood, 16.2, 0.4, 12.2, g)
	bd.rotation.x = -0.25
	var txt := Label3D.new()
	txt.text = "GAON MAT JAANA\nKHATRA !"
	txt.font_size = 40
	txt.pixel_size = 0.003
	txt.modulate = Color("8e1f18")
	txt.outline_size = 0
	txt.position = Vector3(0, 0, 0.02)
	txt.rotation.z = 0.04
	bd.add_child(txt)
	for mi in meshes_of(g):
		mi.visibility_range_end = 220

## Work corner on the barn front, scanned models only: the workbench itself comes from main.gd once fixed.
func _workshop() -> void:
	var g := group(SHOP.x, SHOP.y)
	scan("new/plank_stack", -1.6, -0.3, 0.1, 1.0, g)
	scan("new/scrap_metal_pile", 1.4, -0.1, 0.6, 1.0, g)
	scan("new/rope_coil", -1.4, 0.4, 0.8, 1.0, g)
	var lamp := _lamp(Color("ffab58"), 0.0, 7.0, Vector3(SHOP.x, 2.6, SHOP.y - 0.4), false, self)
	_night_lamps.append(lamp)
	shop_broken = group(SHOP.x, SHOP.y)   # main.gd hides it once the bench is fixed
	var t := scan("new/table_wooden_kitchen", 0, 0, 0.5, 1.0, shop_broken)
	t.rotation.z = 1.45
	t.position.y = 0.6
	name_tag("Broken workbench", 1.5, shop_broken)

var shop_broken: Node3D

## A floating name that can be read from far off and through walls, for things the player has to find.
func name_tag(text: String, y: float, parent: Node) -> void:
	var l := Label3D.new()
	l.text = text
	l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	l.fixed_size = true
	l.no_depth_test = true
	l.pixel_size = 0.0011
	l.font_size = 28
	l.outline_size = 8
	l.modulate = Color("ffd75a")
	l.position.y = y
	l.visibility_range_end = 90
	parent.add_child(l)

func _farm() -> void:
	_home()
	scan("new/trunk_metal_box", CHEST.x, CHEST.y, 0, 1.3)
	add_col(CHEST.x, CHEST.y, 1.1, 0.7)
	_workshop()
	var porch := _lamp(Color("ffab58"), 0.0, 11.0, Vector3(12, 2.5, 13.2), true, self)
	porch.distance_fade_begin = 70
	porch.distance_fade_shadow = 30
	_night_lamps.append(porch)
	add_col(12, 8, 10, 8)
	var barn := model("barn", 18, -22)
	for n in barn.find_children("*", "Node3D", true, false):
		if not (n is MeshInstance3D) and n.get_child_count() >= 5:
			barn_door = n
	barn_opening = box(3.8, 3.2, 0.05, 0x050403, 18, 1.6, -22 + 5.04)
	barn_opening.visible = false
	add_col(18, -22, 12, 10)
	# silo
	cyl(2.5, 2.5, 9, 20, std(0xb4b4ac, 0.5), 27.5, 4.5, -23)
	var dome := SphereMesh.new()
	dome.radius = 2.5
	dome.height = 2.5
	dome.is_hemisphere = true
	add_mesh(dome, std(0x9a9a92, 0.4), 27.5, 9, -23)
	add_col(27.5, -23, 5, 5)
	# coop + chicken pen
	box(5, 2.2, 4, M.wood, -22, 1.1, -22)
	prism(5.6, 1.4, 4.6, 0x5a4030, -22, 2.2, -22)
	add_col(-22, -22, 5, 4)
	for s in [[-29, -18, -15, -18], [-29, -8, -15, -8], [-29, -18, -29, -8], [-15, -18, -15, -13]]:
		var h: bool = s[1] == s[3]
		var l := Vector2(s[2] - s[0], s[3] - s[1]).length()
		box(l if h else 0.06, 0.5, 0.06 if h else l, 0xc8b48a, (s[0] + s[2]) / 2.0, 0.3, (s[1] + s[3]) / 2.0)
	# well
	cyl(1, 1.1, 0.9, 16, 0x8a8a82, -6, 0.45, 8)
	var wellw := std(0x1e3a48, 0.1)
	cyl(0.75, 0.75, 0.05, 16, wellw, -6, 0.88, 8)
	for s in [-1, 1]:
		box(0.15, 2, 0.15, M.wood, -6 + s * 0.95, 1, 8)
	prism(2.4, 0.7, 1.6, 0x5a4030, -6, 2, 8)
	add_col(-6, 8, 2.2, 2.2)
	# generator
	gen = group(-9, 3)
	scan("portable_generator", 0, 0, PI, 1.6, gen)
	scan("metal_jerrycan", 1.3, 0.2, 0.4, 1.0)
	scan("metal_jerrycan", -7.4, 3.5, 2.0)
	add_col(-9, 3, 1.5, 1)
	# farmyard clutter
	scan("wooden_barrels_01", 25.5, -15.5, 0.3, 0.7)
	scan("wooden_crate_01", 11.5, -16.2, 0.2)
	scan("wooden_crate_01", 12.3, -16.0, 1.4)
	scan("old_military_crate", -20, -17.6, 0.1, 0.8)
	scan("barrel_03", 7, 12.6, 0)
	scan("barrel_03", 7.7, 12.9, 1.0)
	scan("propane_tank", 17.6, 12.4, 0)
	scan("covered_car", -104, -6, 1.2)
	add_col(-104, -6, 4.2, 4.2)
	# tractor
	_wreck(scan("new/tractor_old", 26, -8, 0.15, 1.1), Color(0, 0, 0, 0), 0.5)
	add_col(26, -8, 2.4, 4)
	# landmarks: a water tower you can steer by and one huge old tree that shades the yard
	scan("new/water_tower_rusty", -33, -32, 0.5)
	add_col(-33, -32, 4.7, 4.7)
	scan("island_tree_02", -17, 7, 2.2, 3.1).position.y = -0.3
	add_col(-17, 7, 2.2, 2.2)
	# crop fields
	var rng := RandomNumberGenerator.new()
	rng.seed = 11
	var dirt: Material = M.soil
	for side in [-1, 1]:
		var z := 18.0
		while z <= 36.0:
			prism(30, 0.16, 1.3, dirt, side * 21, 0, z)   # a ploughed ridge
			var x := 7.0
			while x <= 35.0:
				crops.append({x = side * x + rng.randf_range(-0.1, 0.1), z = z + rng.randf_range(-0.1, 0.1), s = rng.randf_range(0.7, 1.2), r = rng.randf_range(0, 6), gone = false})
				x += 1.1
			z += 2.2
	crop_mm = _multi(_plant_mesh(), _wind_mat(), crops.size())
	for i in crops.size():
		var c: Dictionary = crops[i]
		crop_mm.set_instance_transform(i, Transform3D(Basis(Vector3.UP, c.r).scaled(Vector3(1.25, 1.5, 1.25) * c.s), Vector3(c.x, 0.08, c.z)))
		crop_mm.set_instance_color(i, (hx(0x8f8f42) if rng.randf() < 0.15 else hx(0x55783a)).srgb_to_linear())
	# Patel farm (abandoned, west)
	model("house_ruined", -112, 2)
	add_col(-112, 2, 10, 8)
	model("barn", -124, 14, 0, Vector3(8.0 / 12.0, 0.82, 0.8))
	add_col(-124, 14, 8, 8)
	var patel := _pickup(-100, 16, 0x4a6a8a, 0)
	truck_light_mat = unlit(hx(0x666655))
	for sx in [-0.64, 0.64]:   # headlights the car alarm flashes
		box(0.2, 0.12, 0.05, truck_light_mat, sx, 0.9, 2.36, patel)
	_pickup(2, 62, 0x8a2a22, 0)
	_pickup(-62, -1.5, 0xd8d8d0, PI / 2.0)
	cars = [{x = 2.0, z = 62.0, done = false}, {x = -62.0, z = -1.5, done = false}]
	for i in 6:
		box(4, 0.12, 0.1, M.wood, PF.x + 8 + i * 4, 0.5 + (i % 2) * 0.3, PF.y - 12).rotation.z = rng.randf_range(-0.3, 0.3)

func _pickup(x: float, z: float, color: int, rot: float) -> Node3D:
	var g := scan("new/pickup_truck_abandoned", x, z, rot)   # the scanned truck, repainted; was a box model
	_wreck(g, hx(color))
	add_col(x, z, 4.8 if rot else 2.2, 2.2 if rot else 4.8)
	return g

# old paint on a wreck: dust rising from the wheels, rust blooming at the seams and running down.
# `paint` (instance) repaints the green body panels of the scanned pickup
const WRECK := """
shader_type spatial;
render_mode diffuse_toon, specular_disabled;
uniform sampler2D tex : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D nrm : hint_normal, filter_linear_mipmap_anisotropic;
uniform float rusty = 1.0;
instance uniform vec4 paint = vec4(0.0);
varying vec3 lp; varying vec3 ln;
float h3(vec3 p){ return fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5453); }
float ns(vec3 p){ vec3 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(h3(i), h3(i + vec3(1,0,0)), f.x), mix(h3(i + vec3(0,1,0)), h3(i + vec3(1,1,0)), f.x), f.y),
		mix(mix(h3(i + vec3(0,0,1)), h3(i + vec3(1,0,1)), f.x), mix(h3(i + vec3(0,1,1)), h3(i + vec3(1,1,1)), f.x), f.y), f.z); }
void vertex(){ lp = VERTEX + NODE_POSITION_WORLD * 0.37; ln = NORMAL; }
void fragment(){
	vec3 c = texture(tex, UV).rgb;
	float lum = dot(c, vec3(0.3, 0.59, 0.11));
	float green = smoothstep(0.015, 0.06, c.g - max(c.r, c.b));
	c = mix(c, paint.rgb * (0.45 + lum * 1.3), green * paint.a);
	float n = ns(lp * 2.2) * 0.6 + ns(lp * 6.5) * 0.4;
	float y = lp.y - NODE_POSITION_WORLD.y * 0.37;
	float rust = smoothstep(0.69, 0.74, n + 0.16 * smoothstep(0.9, 0.2, y)) * rusty;
	float run = smoothstep(0.8, 0.95, ns(vec3(lp.x * 9.0, lp.y * 0.6, lp.z * 9.0))) * smoothstep(0.55, 0.7, ns(lp * 2.2 + vec3(0.0, 0.7, 0.0)));
	vec3 rc = mix(vec3(0.3, 0.13, 0.06), vec3(0.56, 0.27, 0.1), ns(lp * 24.0));
	c = mix(c, rc, max(rust, run * 0.7 * rusty));
	float dust = smoothstep(0.75, 0.05, y) * 0.6 + smoothstep(0.55, 0.95, ln.y) * 0.3;
	c = mix(c, vec3(0.52, 0.44, 0.33) * (0.85 + 0.3 * n), clamp(dust * (0.5 + 0.6 * n), 0.0, 0.8));
	ALBEDO = c;
	NORMAL_MAP = texture(nrm, UV).rgb;
	ROUGHNESS = 0.9;
}
"""
# windows: smoked glass crazed with cracks round an impact, and a hole punched where it hit
const GLASS := """
shader_type spatial;
render_mode diffuse_toon, specular_disabled, cull_disabled, depth_draw_always;
varying vec3 lp;
float h3(vec3 p){ return fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5453); }
vec2 h2(vec2 p){ return fract(sin(vec2(dot(p, vec2(127.1, 311.7)), dot(p, vec2(269.5, 183.3)))) * 43758.5453); }
void vertex(){ lp = VERTEX; }
void fragment(){
	vec3 o = NODE_POSITION_WORLD;
	vec2 p = vec2(lp.x + lp.z, lp.y);
	vec2 hit = vec2(h3(o) - 0.5, h3(o + 3.1) * 0.5 + 0.95) ;
	vec2 d = p - hit;
	float r = length(d);
	// cells stretch outwards from the hit, so the cracks run like spokes with rings between
	vec2 q = vec2(atan(d.y, d.x) * 2.2, log(r + 0.03) * 3.0);
	vec2 g = floor(q); float f1 = 9.0, f2 = 9.0;
	for (int i = -1; i <= 1; i++) for (int j = -1; j <= 1; j++) {
		vec2 c = g + vec2(float(i), float(j)); float l = length(c + h2(c) - q);
		if (l < f1) { f2 = f1; f1 = l; } else if (l < f2) f2 = l;
	}
	float crack = (1.0 - smoothstep(0.03, 0.09, f2 - f1)) * smoothstep(1.1, 0.25, r);
	if (h3(o + 7.0) < 0.6 && r < 0.12 + 0.22 * h2(g).x) discard;
	ALBEDO = mix(vec3(0.05, 0.08, 0.07), vec3(0.75, 0.78, 0.76), crack);
	ALPHA = mix(0.62, 0.92, crack);
	ROUGHNESS = 0.3;
}
"""
## Weather a scanned vehicle: rust and dust on the body, cracked or holed glass.
func _wreck(n: Node3D, paint := Color(0, 0, 0, 0), rusty := 1.0) -> void:
	for mi in meshes_of(n):
		if paint.a > 0:
			mi.set_instance_shader_parameter("paint", paint)
		for i in mi.mesh.get_surface_count():
			var m = mi.mesh.surface_get_material(i)
			if not (m is BaseMaterial3D):
				continue
			var nm: String = m.resource_name
			var key := "wreck_glass" if nm.contains("Glass") or nm.contains("Windscreen") else "wreck_%d_%.2f" % [m.get_instance_id(), rusty]
			if not _mats.has(key):
				if key == "wreck_glass":
					_mats[key] = _shader_mat(GLASS)
				elif m.albedo_texture and not nm.contains("Headlight"):
					var s := _shader_mat(WRECK)
					s.set_shader_parameter("tex", m.albedo_texture)
					s.set_shader_parameter("nrm", m.normal_texture)
					s.set_shader_parameter("rusty", rusty)
					_mats[key] = s
				else:
					_mats[key] = m
			mi.set_surface_override_material(i, _mats[key])

var _shaders := {}
func _shader_mat(code: String) -> ShaderMaterial:
	if not _shaders.has(code):
		_shaders[code] = Shader.new()
		_shaders[code].code = code
	var s := ShaderMaterial.new()
	s.shader = _shaders[code]
	return s

func _houses() -> void:
	houses = [
		{name = "Sharma house", x = 64, z = -16}, {name = "Verma house", x = 132, z = 12}, {name = "roadside shack", x = -16, z = 96},
		{name = "old school", x = 16, z = -126}, {name = "Singh farmhouse", x = -152, z = -14}, {name = "hill cottage", x = 112, z = -112},
		{name = "burnt house", x = -100, z = -104}, {name = "lake house", x = 34, z = 136}, {name = "Gill house", x = -122, z = 112},
		{name = "Patel house", x = -112, z = 2, d = 8, built = true},
	]
	var lr := RandomNumberGenerator.new()
	lr.seed = 42
	for h in houses:
		if not h.has("built"):
			h.damaged = lr.randf() < 0.5
			h.node = scan("new/house_village_02_damaged" if h.damaged else "new/house_village_01", h.x, h.z)
		h.door = Vector2(h.x, h.z + h.get("d", 7) / 2.0 + 1.3)
		h.search = h.door
		h.spots = []
		if not h.has("built"):
			_interior(h)
		h.loot = {water = 1 + lr.randi() % 3, food = lr.randi() % 3, med = 1 if lr.randf() < 0.35 else 0, ammo = 4 if lr.randf() < 0.3 else 0, scrap = 1 + lr.randi() % 3}
		h.searched = false
	houses[0].loot = {water = 3, food = 2, med = 0, ammo = 0, scrap = 2}   # the first house the story sends you to is never empty
	for h in houses:
		if h.spots.size(): _hide_loot(h)

## The walk-in village house (8 x 7 m) at x, z, or null.
func house_at(x: float, z: float, grow := 0.0):
	for h in houses:
		if not h.has("built") and absf(x - h.x) < 4.08 + grow and absf(z - h.z) < 3.58 + grow:
			return h
	return null

func floor_y(x: float, z: float) -> float:
	return 0.16 if house_at(x, z) != null else 0.0

## Is there a solid wall (not a fence) halfway between two people standing close together?
func wall_between(x0: float, z0: float, x1: float, z1: float) -> bool:
	var mx := (x0 + x1) / 2.0
	var mz := (z0 + z1) / 2.0
	for c in cols_in(mx, mz, mx, mz):
		if c.on and not c.fence and mx > c.x0 and mx < c.x1 and mz > c.z0 and mz < c.z1:
			return true
	return false

const FLOOR_TILES := """
shader_type spatial;
render_mode diffuse_toon;
varying vec2 pos;
float h2(vec2 p) { return fract(sin(dot(floor(p + 0.5), vec2(127.1, 311.7))) * 43758.5453); }
float ns(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(h2(i), h2(i + vec2(1, 0)), f.x), mix(h2(i + vec2(0, 1)), h2(i + vec2(1, 1)), f.x), f.y);
}
void vertex() { pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz; }
void fragment() {
	vec2 t = pos / 0.55;
	vec2 id = floor(t);
	float r = h2(id);
	vec3 c = mod(id.x + id.y, 2.0) < 0.5 ? vec3(0.36, 0.34, 0.27) : (r < 0.5 ? vec3(0.27, 0.07, 0.05) : vec3(0.07, 0.15, 0.15));
	vec2 e = abs(fract(t) - 0.5);
	c *= 1.0 - 0.6 * smoothstep(0.48, 0.495, max(e.x, e.y));
	float dirt = ns(pos * 1.7) * 0.6 + ns(pos * 7.0) * 0.4;
	float wet = smoothstep(0.5, 0.68, ns(pos * 0.8 + 9.0));
	ALBEDO = c * mix(0.45, 1.0, dirt) * mix(1.0, 0.6, wet);
	ROUGHNESS = mix(0.45 + 0.4 * dirt, 0.12, wet);
	SPECULAR = 0.5;
}
"""
var _floor_mat: ShaderMaterial
const TUBE := 1.0
var _tubes: Array = []   # flickering tube lights {light, mat, seed, bad}

func _glow(c: Color, e: float) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c * 0.3
	m.emission_enabled = true
	m.emission = c
	m.emission_energy_multiplier = e
	return m

func _lamp(c: Color, e: float, reach: float, at: Vector3, shadow: bool, parent: Node) -> OmniLight3D:
	var l := OmniLight3D.new()
	l.light_color = c
	l.light_energy = e
	l.omni_range = reach
	l.omni_attenuation = 1.5
	l.position = at
	l.shadow_enabled = shadow
	l.distance_fade_enabled = true   # far houses cost nothing
	l.distance_fade_begin = 18
	l.distance_fade_shadow = 14
	l.distance_fade_length = 6
	parent.add_child(l)
	return l

## Steel rack, half looted: 4 shelves with a few tins, packets and bottles left.
func _rack(x: float, z: float, rot: float, r: RandomNumberGenerator, room: Node3D) -> Node3D:
	var g := group(x, z, room)
	g.rotation.y = rot
	var steel := std(0x6f746c, 0.5)
	for sx in [-0.62, 0.62]:
		for sz in [-0.19, 0.19]:
			box(0.04, 1.8, 0.04, steel, sx, 0.9, sz, g)
	for i in 4:
		var y := 0.15 + i * 0.5
		box(1.28, 0.03, 0.42, steel, 0, y, 0, g).rotation.z = r.randf_range(-0.05, 0.05) if i == 2 else 0.0
		for k in r.randi_range(1, 4):
			var what: String = ["food_tin_can", "food_tin_can", "biscuit_packet", "water_bottle_plastic", "rice_bag_small"][r.randi() % 5]
			var n := scan("new/" + what, -0.5 + k * 0.24 + r.randf() * 0.06, r.randf_range(-0.08, 0.08), r.randf() * TAU, 1.15, g)
			n.position.y = y + 0.02
	return g

## Something in a house you can shove aside to look behind or under it (hold E). `to` and `rot` say where it
## ends up, `size` is its footprint (zero = no collider), `fits` is what could be hidden there.
func _spot(h: Dictionary, act: String, place: String, nodes: Array, at: Vector2, size: Vector2, to: Vector3, rot: Vector3, loud: float, hold: float, fits: Array) -> void:
	var s := {name = "spot", house = h, act = act, place = place, x = h.x + at.x, z = h.z + at.y, to = to, rot = rot, loud = loud, hold = hold, fits = fits, k = 0.0, loot = {}, nodes = [], size = size}
	for n in nodes:
		s.nodes.append([n, n.position, n.rotation])
	if size.x > 0:
		s.col = add_col(s.x, s.z, size.x, size.y)
		for c in _cells(s.col.x0 + to.x, s.col.z0 + to.z, s.col.x1 + to.x, s.col.z1 + to.z):   # it slides, so the grid must know both ends
			if not grid.has(c): grid[c] = []
			if not s.col in grid[c]: grid[c].append(s.col)
	h.spots.append(s)

## Shove a piece of furniture: k = 0 where it stood, 1 fully moved.
func move_spot(s: Dictionary, k: float) -> void:
	s.k = k
	for n in s.nodes:
		n[0].position = n[1] + s.to * k
		n[0].rotation = n[2] + s.rot * k
	if s.has("col"):
		s.col.cx = s.x + s.to.x * k
		s.col.cz = s.z + s.to.z * k
		s.col.x0 = s.col.cx - s.size.x / 2.0
		s.col.x1 = s.col.cx + s.size.x / 2.0
		s.col.z0 = s.col.cz - s.size.y / 2.0
		s.col.z1 = s.col.cz + s.size.y / 2.0

## Hide the house's loot in places where it makes sense, spread out: some places stay empty.
func _hide_loot(h: Dictionary) -> void:
	var r := RandomNumberGenerator.new()
	r.seed = hash(h.name) + 1
	for k in ["med", "ammo", "water", "food", "scrap"]:
		var pack: int = h.loot[k] if k == "ammo" else 1
		for i in (mini(h.loot[k], 1) if k == "ammo" else h.loot[k]):
			var fit: Array = h.spots.filter(func(s): return k in s.fits)
			var free := fit.filter(func(s): return s.loot.is_empty())
			var s: Dictionary = (free if free.size() else fit)[r.randi() % (free if free.size() else fit).size()]
			s.loot[k] = s.loot.get(k, 0) + pack

## Locked places with better loot: the almirah in every home and the boots of the small cars. Needs the crowbar.
func _locks() -> void:
	var r := RandomNumberGenerator.new()
	r.seed = 36
	for h in houses:
		for s in h.spots.filter(func(q): return q.place == "Behind the almirah"):
			var door := s.nodes[0][0].find_child("door_almirah", true, false) as Node3D
			door.rotation.y = 0.9
			s.lock = {name = "almirah", house = h, locked = true, act = "Force the almirah open", place = "In the almirah", x = s.x, z = s.z + s.to.z, door = door, behind = s,
				nodes = [], to = Vector3.ZERO, rot = Vector3.ZERO, k = 0.0, loud = 18, hold = 2.2,
				loot = {cloth = 1 + r.randi() % 2, scrap = 1 + r.randi() % 2, med = 1 if r.randf() < 0.5 else 0, ammo = 3 + r.randi() % 3 if r.randf() < 0.6 else 0}}
			stash.append(s.lock)
	for c in [[1.7, 74, 0.15], [128, -1.8, -PI / 2.0 + 0.3], [-2.0, -64, PI + 0.4]]:   # the hatchbacks in _wasteland()
		stash.append({name = "car boot", locked = true, x = c[0] - sin(c[2]) * 2.2, z = c[1] - cos(c[2]) * 2.2, loud = 18, hold = 2.2,
			loot = {scrap = 2, cloth = 2, water = 1, food = 1, med = 1 if r.randf() < 0.5 else 0, ammo = 4 if r.randf() < 0.6 else 0}})

func open_lock(s: Dictionary) -> void:
	if s.has("door"): s.door.rotation.y = 2.4

## Broken up for wood and scrap: gone for good.
func break_spot(s: Dictionary) -> void:
	s.broken = true
	for n in s.get("nodes", []): n[0].visible = false
	if s.has("col"): s.col.on = false

## A crowbar standing upright at y 0, hook towards +x.
func crowbar(parent: Node) -> Node3D:
	var g := group(0, 0, parent)
	var paint := std(0x5e2019, 0.7)
	var steel := std(0x8d9088, 0.35)
	cyl(0.013, 0.013, 0.56, 8, paint, 0, 0.28, 0, g)
	box(0.034, 0.1, 0.012, steel, 0, -0.03, 0, g)
	for i in 5:
		var a := PI - (i + 0.5) * 0.55
		cyl(0.013, 0.013, 0.034, 8, paint if i < 3 else steel, 0.05 + cos(a) * 0.05, 0.56 + sin(a) * 0.05, 0, g).rotation.z = a - PI
	box(0.014, 0.1, 0.034, steel, 0.094, 0.55, 0, g).rotation.z = 0.1
	return g

func spots_done(h: Dictionary) -> int:
	return h.spots.filter(func(s): return s.done).size()

## Places in the house that still hide something.
func loot_left(h: Dictionary) -> int:
	return h.spots.filter(func(s): return not s.done and not s.loot.is_empty()).size()

## Inside a village house: dark, one sick tube light, a red glow in the corner, whatever was left behind.
## The roadside shack is a small shop instead of a home.
func _interior(h: Dictionary) -> void:
	var r := RandomNumberGenerator.new()
	r.seed = hash(h.name)
	var room := group(h.x, h.z)
	room.position.y = 0.16
	# walls, with a doorway in the middle of the front
	for c in [[0, -3.375, 8, 0.25], [-3.875, 0, 0.25, 7], [3.875, 0, 0.25, 7], [-2.325, 3.375, 3.35, 0.25], [2.325, 3.375, 3.35, 0.25]]:
		add_col(h.x + c[0], h.z + c[1], c[2], c[3])
	var door := h.node.find_child("door_front", true, false) as Node3D
	if door:
		door.rotation.y = 1.55
		add_col(h.x - 0.5, h.z + 2.7, 0.08, 1.0)
	if _floor_mat == null:
		_floor_mat = ShaderMaterial.new()
		_floor_mat.shader = Shader.new()
		_floor_mat.shader.code = FLOOR_TILES
	box(7.5, 0.01, 6.5, _floor_mat, 0, 0.005, 0, room)
	var red := std(0x93301f, 0.75)   # painted bands along the walls
	var navy := std(0x34506a, 0.75)
	for b in [[2.5, 0.22, red], [2.3, 0.14, navy]]:
		box(7.5, b[1], 0.02, b[2], 0, b[0], -3.24, room)
		box(0.02, b[1], 6.5, b[2], -3.74, b[0], 0, room)
	# daylight stays outside: this box has its own dim ambient light
	var probe := ReflectionProbe.new()
	probe.size = Vector3(7.5, 2.9, 6.5)
	probe.position.y = 1.45
	probe.interior = true
	probe.cull_mask = 0
	probe.ambient_mode = ReflectionProbe.AMBIENT_COLOR
	probe.ambient_color = Color("3b4a42")
	probe.ambient_color_energy = 0.12
	room.add_child(probe)
	# tube lights: one flickers, one is dead
	var tube := _glow(Color("d2ffd8"), 5.0)
	for t in [[-1.3, 0.5, tube], [2.0, -1.2, std(0x50564e, 0.4)]]:
		box(1.3, 0.05, 0.12, std(0x23271f, 0.6), t[0], 2.86, t[1], room)
		box(1.2, 0.04, 0.05, t[2], t[0], 2.82, t[1], room)
	_tubes.append({light = _lamp(Color("c4f5c8"), TUBE, 7.0, Vector3(-1.3, 2.6, 0.5), true, room), mat = tube, seed = r.randi() % 1000, bad = 0.3 if h.damaged else 0.1, e = TUBE})

	var shop: bool = h.name == "roadside shack"
	var eats := ["food", "water"]
	for rx in [-0.9, 0.6]:
		_spot(h, "Pull the shelf away from the wall", "Behind the shelf", [_rack(rx, -2.95, 0, r, room)], Vector2(rx, -2.95), Vector2(1.3, 0.45), Vector3(0, 0, 0.35), Vector3(0, 0.1 * signf(rx), 0), 8, 1.6, eats)
	h.search = Vector2(h.x - 0.2, h.z - 1.9)
	# [model, x, y, z, rot, collider w, d]
	var things: Array
	var counter: Array
	if shop:
		_spot(h, "Shove the shelf aside", "Under the shelf", [_rack(1.3, -0.7, 0, r, room)], Vector2(1.3, -0.7), Vector2(1.3, 0.45), Vector3(0, 0, -0.35), Vector3(0, 0.08, 0), 8, 1.6, eats)
		_spot(h, "Shove the shelf aside", "Under the shelf", [_rack(1.3, -0.25, PI, r, room)], Vector2(1.3, -0.25), Vector2(1.3, 0.45), Vector3(0, 0, 0.4), Vector3(0, 0.08, 0), 8, 1.6, eats)
		counter = [box(0.6, 0.95, 2.6, M.wood, -2.3, 0.475, -0.6, room), box(0.72, 0.05, 2.7, std(0x8c8672, 0.5), -2.3, 0.97, -0.6, room)]
		things = [["radio_transistor", -2.3, 1.0, -1.5, 1.4, 0, 0], ["biscuit_packet", -2.25, 1.0, -0.2, 0.5, 0, 0], ["notebook_diary", -2.3, 1.0, 0.2, 1.2, 0, 0],
			["chair_plastic_white", -3.2, 0, -0.6, 1.5, 0.5, 0.5], ["sack_grain", -3.3, 0, 2.7, 0.4, 0, 0], ["sack_grain", -2.75, 0, 2.85, 1.4, 0, 0],
			["calendar_wall", -3.73, 1.45, 0.6, PI / 2.0, 0, 0]]
	else:
		things = [["almirah_steel", 2.1, 0, -2.95, 0, 0, 0], ["bed_metal_mattress" if r.randf() < 0.5 else "bed_charpai", -3.1, 0, -1.7, 0, 0, 0],
			["table_wooden_kitchen", -3.3, 0, 1.6, PI / 2.0, 0, 0], ["stove_gas_two_burner", -3.35, 0.76, 1.6, PI / 2.0, 0, 0], ["gas_cylinder_red", -3.4, 0, 2.6, 0, 0, 0],
			["steel_utensils_set", -2.5, 0, 2.75, 0.5, 0, 0], ["matka_clay_pot", -3.4, 0, 0.65, 0, 0, 0], ["chair_wooden", -2.4, 0, 1.1, 2.2, 0.4, 0.4],
			["trunk_metal_box", 3.35, 0, -0.5, -PI / 2.0, 0, 0], ["tv_crt_old", 3.4, 0.41, -0.5, -PI / 2.0, 0, 0],
			["photo_frame_wall", -3.73, 1.5, -1.2, PI / 2.0, 0, 0], ["photo_frame_wall", -3.73, 1.42, -1.75, PI / 2.0, 0, 0], ["calendar_wall", -2.4, 1.5, -3.22, 0, 0, 0]]
	things += [["ceiling_fan", 0.4, 2.34, 0.5, r.randf(), 0, 0], ["clothes_pile", 0.9, 0, 0.9, r.randf() * TAU, 0, 0], ["shoes_pair", -0.9, 0, 2.7, r.randf() * TAU, 0, 0],
		["food_tin_can", 0.3, 0, -1.3, 1.0, 0, 0], ["water_bottle_plastic", -1.2, 0, -0.9, 2.0, 0, 0]]
	var put := {}   # model name -> its nodes
	for v in things:
		var n := scan("new/" + v[0], v[1], v[3], v[4], 1.0, room)
		n.position.y = v[2]
		if not put.has(v[0]): put[v[0]] = []
		put[v[0]].append(n)
		if v[5] > 0:
			add_col(h.x + v[1], h.z + v[3], v[5], v[6])
	if not shop:   # a lantern still burning on the table: warm light against the cold tube
		var lan := group(-3.3, 1.12, room)
		lan.position.y = 0.76
		cyl(0.07, 0.085, 0.06, 10, std(0x2a2622, 0.5), 0, 0.03, 0, lan)
		cyl(0.05, 0.05, 0.14, 10, _glow(Color("ffa040"), 3.0), 0, 0.13, 0, lan)
		cyl(0.03, 0.075, 0.06, 10, std(0x2a2622, 0.5), 0, 0.23, 0, lan)
		_lamp(Color("ff9a40"), 1.5, 4.5, Vector3(0.25, 0.4, 0), false, lan)
		put.stove_gas_two_burner.append(lan)
	var tools := ["scrap", "med", "ammo"]
	if shop:
		_spot(h, "Push the counter", "Under the counter", counter + put.radio_transistor + put.biscuit_packet + put.notebook_diary, Vector2(-2.3, -0.6), Vector2(0.7, 2.7), Vector3(0.35, 0, 0), Vector3.ZERO, 9, 2.0, tools + eats)
		_spot(h, "Drag the sack", "Under the sack", [put.sack_grain[0]], Vector2(-3.3, 2.7), Vector2(0.5, 0.5), Vector3(0, 0, -0.45), Vector3(0, 0.7, 0), 3, 1.0, eats + ["scrap"])
		_spot(h, "Drag the sack", "Under the sack", [put.sack_grain[1]], Vector2(-2.75, 2.85), Vector2(0.5, 0.5), Vector3(0.45, 0, -0.1), Vector3(0, -0.7, 0), 3, 1.0, eats + ["scrap"])
	else:
		_spot(h, "Drag the almirah out", "Behind the almirah", put.almirah_steel, Vector2(2.1, -2.95), Vector2(0.95, 0.55), Vector3(0, 0, 0.5), Vector3(0, -0.12, 0), 9, 2.0, tools)
		_spot(h, "Pull the bed aside", "Under the bed", put.get("bed_charpai", []) + put.get("bed_metal_mattress", []), Vector2(-3.1, -1.7), Vector2(1.1, 2.0), Vector3(0.6, 0, 0), Vector3(0, 0.06, 0), 7, 1.8, tools)
		_spot(h, "Push the table", "Under the table", put.table_wooden_kitchen + put.stove_gas_two_burner, Vector2(-3.3, 1.6), Vector2(0.75, 1.15), Vector3(0.3, 0, 0), Vector3.ZERO, 6, 1.4, eats + ["scrap"])
		_spot(h, "Roll the gas cylinder away", "Behind the cylinder", put.gas_cylinder_red, Vector2(-3.4, 2.6), Vector2(0.35, 0.35), Vector3(0.35, 0, 0.1), Vector3(0, 2.0, 0), 7, 1.0, ["scrap"])
		_spot(h, "Tip the matka", "In the matka", put.matka_clay_pot, Vector2(-3.4, 0.65), Vector2(0.4, 0.4), Vector3(0.15, 0.17, -0.1), Vector3(0, 0, -1.45), 4, 1.0, ["water"])
		_spot(h, "Move the pots and pans", "Behind the pots", put.steel_utensils_set, Vector2(-2.5, 2.75), Vector2.ZERO, Vector3(0.45, 0, -0.05), Vector3(0, 0.8, 0), 8, 0.9, eats + ["scrap"])
		_spot(h, "Pull out the trunk", "Behind the trunk", put.trunk_metal_box + put.tv_crt_old, Vector2(3.35, -0.5), Vector2(0.55, 0.95), Vector3(-0.45, 0, 0), Vector3.ZERO, 7, 1.6, tools)
	_spot(h, "Kick the clothes aside", "Under the clothes", put.clothes_pile, Vector2(0.9, 0.9), Vector2.ZERO, Vector3(0.6, 0, 0.35), Vector3(0, 1.1, 0), 2, 0.7, ["scrap", "med", "ammo"])
	# the one other thing still running on the battery: a drinks cooler, red and green
	var fridge := group(0, 0, room)
	box(0.75, 1.8, 0.8, std(0x8a2a1e, 0.45), 3.35, 0.9, -2.3, fridge)
	box(0.02, 0.2, 0.7, _glow(Color("e02a14"), 1.3), 2.97, 1.64, -2.3, fridge)
	box(0.02, 1.0, 0.7, _glow(Color("6e1408"), 0.7), 2.97, 0.98, -2.3, fridge)
	var can := [_glow(Color("c03018"), 0.5), _glow(Color("2f9a4a"), 0.8), std(0x14100e, 0.5)]
	for i in 3:
		box(0.03, 0.025, 0.7, can[2], 2.955, 0.52 + i * 0.32, -2.3, fridge)
		for k in 6:   # cans behind the glass, some gone
			if r.randf() < 0.65: cyl(0.04, 0.04, 0.17, 8, can[1 if r.randf() < 0.4 else 0], 2.955, 0.62 + i * 0.32, -2.57 + k * 0.11, fridge)
	_lamp(Color("ff3818"), 0.7, 3.8, Vector3(2.6, 1.1, -2.2), false, fridge)
	_spot(h, "Pull the cooler out", "Behind the cooler", [fridge], Vector2(3.35, -2.3), Vector2(0.75, 0.8), Vector3(-0.35, 0, 0), Vector3.ZERO, 9, 2.0, eats + ["scrap"])
	# papers all over the floor
	_papers(34, Vector3(0.2, 0.02, 0.2), Vector2(1.35, 1.35), Vector2(3.5, 3), r, room)
	for mi in room.find_children("*", "GeometryInstance3D", true, false):
		mi.visibility_range_end = 26.0
		if mi.get_aabb().size.length() < 0.6:
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

## Loose papers on the floor or the ground, thickest around `at`.
func _papers(n: int, at: Vector3, spread: Vector2, reach: Vector2, r: RandomNumberGenerator, parent: Node) -> void:
	var sheet := PlaneMesh.new()
	sheet.size = Vector2(0.2, 0.28)
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.mesh = sheet
	mm.instance_count = n
	for i in n:
		var b := Basis(Vector3.UP, r.randf() * TAU).rotated(Vector3.RIGHT, r.randf_range(-0.04, 0.04))
		var off := Vector3(clampf(r.randfn(0, spread.x), -reach.x, reach.x), i * 0.0006, clampf(r.randfn(0, spread.y), -reach.y, reach.y))
		mm.set_instance_transform(i, Transform3D(b, at + off))
		mm.set_instance_color(i, [Color("cfc8ae"), Color("b9b294"), Color("c9a83e")][0 if i % 3 else 1 + i % 2])
	var papers := MultiMeshInstance3D.new()
	papers.multimesh = mm
	papers.material_override = _flat_mat(0.9)
	papers.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	papers.visibility_range_end = 45
	parent.add_child(papers)

## Solar street light, half dead: the same sick tube as inside the houses, on an arm 3.4 m up.
func _street_tube(x: float, z: float, rot: float, r: RandomNumberGenerator) -> void:
	var g := group(x, z)
	g.rotation.y = rot
	var mat := _glow(Color("d2ffd8"), 5.0)
	box(0.06, 0.06, 1.3, std(0x3a3f3a, 0.6), 0, 3.5, 0.6, g)
	box(0.2, 0.06, 0.9, std(0x23271f, 0.6), 0, 3.46, 1.2, g)
	box(0.08, 0.04, 0.8, mat, 0, 3.41, 1.2, g)
	box(0.7, 0.03, 0.5, std(0x10182a, 0.25), 0, 3.75, 0.15, g).rotation.x = 0.4
	var l := _lamp(Color("c4f5c8"), 6.0, 16, Vector3(0, 3.2, 1.2), false, g)
	l.distance_fade_begin = 60
	l.distance_fade_length = 20
	_tubes.append({light = l, mat = mat, seed = r.randi() % 1000, bad = r.randf_range(0.05, 0.4), e = 6.0})

## The look of the rooms carried outside: dying lights, papers, cans and bottles everywhere people were.
func _outside_mood() -> void:
	var r := RandomNumberGenerator.new()
	r.seed = 35
	for v in [[4.6, 50], [-4.6, -50], [50, -4.6], [-50, 4.6], [4.6, 118], [-4.6, -118], [118, -4.6], [-118, 4.6]]:
		_street_tube(v[0], v[1], atan2(-v[0], 0) if absf(v[0]) < 5 else atan2(0, -v[1]), r)
	var spots := [[2, 74], [0, -140], [-140, 0], [126, 0], [0, -62], [5.5, -82], [3, 170], [2, 41], [-2, 8]]
	for h in houses:
		if not h.has("built"):
			spots.append([h.x, h.z + 6.0])
	for s in spots:
		_papers(40, Vector3(s[0], 0.03, s[1]), Vector2(3.2, 1.8), Vector2(8, 4.5 if absf(s[0]) > 8 else 8.0) if s[1] != 8 else Vector2(6, 3), r, self)
		for k in 5:
			var n := scan("new/" + ["food_tin_can", "water_bottle_plastic", "biscuit_packet"][r.randi() % 3], s[0] + r.randfn(0, 3), s[1] + r.randfn(0, 1.2), r.randf() * TAU, 1.2)
			n.position.y = 0.02
			for m in meshes_of(n):
				m.visibility_range_end = 35
				m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	# neon strips over the dhaba counter, red and green
	box(0.05, 0.05, 3.2, _glow(Color("e02a14"), 2.0), 7.35, 2.5, -82)
	box(0.05, 0.05, 3.2, _glow(Color("35d060"), 1.2), 7.35, 2.38, -82)
	var l := _lamp(Color("ff3818"), 0.8, 9, Vector3(6.6, 2.2, -82), false, self)
	l.distance_fade_begin = 60
	l.distance_fade_length = 20

func _process(_dt: float) -> void:
	var cam := get_viewport().get_camera_3d()
	var tick := Time.get_ticks_msec() / 70
	for t in _tubes:
		if cam and cam.global_position.distance_squared_to(t.light.global_position) < 8100:
			# bursts of flicker with calm in between
			var burst_on: bool = hash(tick / 16 + t.seed) % 100 < 35
			var k := 0.12 if burst_on and hash(tick + t.seed) % 100 < 100 * (t.bad + 0.25) else 1.0
			t.light.light_energy = t.e * k
			t.mat.emission_energy_multiplier = 5.0 * k

func _fences() -> void:
	# open slots in the farm fence (gates + broken bits): the player must close these
	var broken := ["-28,-40", "20,40", "-40,16", "40,-32"]
	var gm := unlit(hx(0xf0c850), 0.8)
	for t in range(-40, 40, 4):
		for s in [[t, -40, t + 4, -40], [t, 40, t + 4, 40], [-40, t, -40, t + 4], [40, t, 40, t + 4]]:
			var horiz: bool = s[1] == s[3]
			var gate := t >= -4 and t < 4
			if gate or broken.has("%d,%d" % [s[0], s[1]]):
				var g := {cx = (s[0] + s[2]) / 2.0, cz = (s[1] + s[3]) / 2.0, horiz = horiz}
				gaps.append(g)
				if not gate:   # fallen boards
					box(3.6 if horiz else 0.12, 0.1, 0.12 if horiz else 3.6, M.wood, g.cx + 0.4, 0.06, g.cz + 0.6).rotation.y = 0.3
				var m := box(3.7 if horiz else 0.14, 0.06, 0.14 if horiz else 3.7, gm, g.cx, 0.07, g.cz)   # a chalk line where a fence is missing
				m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				gap_marks.append(m)
			else:
				fence_seg(s[0], s[1], s[2], s[3])
	assert(gaps.size() == 12, "fence gaps broken")
	assert(snap_fence(-1.3, -40.6, true) == Vector2(-2, -40) and snap_fence(3.9, 0, true).x == 2 and snap_fence(-40.4, 17, false).y == 18, "fence grid broken")

var stash: Array = []        # things to search: {name, x, z, loot, done}
var keep_clear: Array = []   # [x, z, r]: no trees or bushes here (wasteland props)
## The abandoned world: wrecks on the roads, an army checkpoint, a dhaba, and the
## things people dropped when they ran (models made in Blender, godot/assets/new).
func _wasteland() -> void:
	var R := RandomNumberGenerator.new()
	R.seed = 33
	# wrecks: [model, x, z, rot, collider w, d]
	for v in [["car_hatchback_rusted", 1.7, 74, 0.15, 2.0, 3.8], ["bus_burnt", -0.6, -150, 0.35, 4.5, 11],
			["motorbike_fallen", -2.2, 112, 1.2, 0, 0], ["bicycle_old", 62, -2.4, 1.4, 0, 0],
			["pickup_truck_abandoned", -150, 1.9, PI / 2.0 + 0.15, 4.9, 2.1], ["car_hatchback_rusted", 128, -1.8, -PI / 2.0 + 0.3, 3.8, 2.0],
			["tractor_old", -96, 30, 2.4, 2.4, 3.5], ["car_hatchback_rusted", -2.0, -64, PI + 0.4, 2.0, 3.8]]:
		var n := scan("new/" + v[0], v[1], v[2], v[3])
		if v[4] > 0:   # the cars, not the bikes
			_wreck(n)
		if v[0] == "car_hatchback_rusted":
			var d := n.find_child("door_driver", true, false) as Node3D
			if d: d.rotation.y = 0.6
		if v[4] > 0:
			add_col(v[1], v[2], v[4], v[5])
		keep_clear.append([v[1], v[2], 6.0])
	# army checkpoint on the south road: they left in a hurry
	scan("new/police_checkpost_abandoned", 7, 172, -PI / 2.0)
	add_col(7, 172, 4.4, 4.4)
	for s in [[-3.4, 166, 0.1], [3.2, 165.6, -0.1], [-1.2, 178, 0.0]]:
		scan("new/sandbag_wall", s[0], s[1], s[2])
		add_col(s[0], s[1], 2.3, 0.6)
	scan("new/barricade_wooden", 0.6, 168, 0.2)
	scan("new/barricade_wooden", -6, 170, 1.4)
	for i in 4:
		scan("new/fence_barbed_wire", -8 - i * 3.9, 168.5 + i * 0.3, 0.05)
	scan("new/tyre_pile", 10, 165, 0.7)
	scan("new/scrap_metal_pile", 4, 178, 0.2)
	keep_clear.append([0, 171, 16.0])
	# dhaba by the north road, a water tower, a well and a hand pump
	scan("new/shop_roadside", 9.5, -82, -PI / 2.0)
	add_col(9.5, -82, 5.2, 5.2)
	for s in [[6.2, -80.5, 2.6], [6.0, -83.6, 0.8]]:
		scan("new/chair_plastic_white", s[0], s[1], s[2])
	scan("new/trash_pile", 7, -86.5, 0.4)
	keep_clear.append([9.5, -82, 9.0])
	scan("new/water_tower_rusty", -58, 56, 0.5)
	add_col(-58, 56, 4.7, 4.7)
	keep_clear.append([-58, 56, 7.0])
	scan("new/hand_pump_rusty", 58, -9, 0.3)
	scan("new/haystack", -90, 22, 0.4)
	scan("new/haystack", -86, 26, 2.0)
	add_col(-90, 22, 2.2, 2.2)
	add_col(-86, 26, 2.2, 2.2)
	# leaning electric poles along both roads, wires long gone
	var p := 50.0
	while p < 195:
		for s in [[4.6, p], [-4.6, -p], [p, -4.6], [-p, 4.6]]:
			if R.randf() < 0.8:
				var n := scan("new/electric_pole_leaning", s[0], s[1], R.randf() * TAU)
				n.rotation.z = R.randf_range(-0.05, 0.05)
		p += 34.0
	for s in [[5.5, 52, 0.0], [-5.5, -52, PI], [52, -5.5, -PI / 2.0], [-52, 5.5, PI / 2.0]]:
		scan("new/road_sign_bent", s[0], s[1], s[2])
	# places worth searching (Hold E): glove boxes, the checkpoint, the dhaba, bags people left
	var S := RandomNumberGenerator.new()
	S.seed = 34
	for v in [[1.7, 74], [-0.6, -150], [-150, 1.9], [128, -1.8], [-2.0, -64]]:
		stash.append({name = "wreck", x = v[0] + 1.6, z = v[1], loot = {scrap = 1 + S.randi() % 2, cloth = S.randi() % 2, water = S.randi() % 2, food = 1 if S.randf() < 0.3 else 0}})
	stash.append({name = "army checkpoint", x = 4.2, z = 172, loot = {ammo = 6, med = 1, cloth = 2, food = 1}})
	scan("new/first_aid_kit", 4.6, 170.6, 0.4)
	scan("new/backpack_worn", 3.8, 173.2, 1.8)
	stash.append({name = "dhaba counter", x = 6.4, z = -82, loot = {food = 3, water = 2}})
	scan("new/biscuit_packet", 6.9, -81.6, 0.3)
	scan("new/water_bottle_plastic", 6.8, -82.4, 0)
	stash.append({name = "jerry can", x = -55.5, z = 58, loot = {water = 3}})
	scan("new/jerry_can_plastic", -55.5, 58, 0.6)
	for h in houses:
		if h.has("built"):
			continue
		var bag: String = ["backpack_worn", "trunk_metal_box", "rice_bag_small", "first_aid_kit"][S.randi() % 4]
		var bx: float = h.x - 3.0 + S.randf() * 6.0
		var bz: float = h.z + 5.2 + S.randf() * 1.5
		if absf(bx - h.x) < 1.6: bx += 2.2
		scan("new/" + bag, bx, bz, S.randf() * TAU)
		var L := {food = S.randi() % 2, water = S.randi() % 2, cloth = 1 + S.randi() % 2, scrap = S.randi() % 2}
		if bag == "first_aid_kit": L.med = 1
		if bag == "rice_bag_small": L.food += 2
		stash.append({name = bag.replace("_", " ").replace(" worn", "").replace(" small", ""), x = bx, z = bz, loot = L})
	for h in houses:   # last, so places in older saves keep their numbers
		stash.append_array(h.spots)
	_locks()   # after those, same reason
	for s in stash:
		s.done = false
	# what people dropped outside their houses
	var junk := ["trash_pile", "debris_bricks", "clothes_pile", "chair_plastic_white", "chair_wooden", "bed_charpai",
			"matka_clay_pot", "sack_grain", "tyre_pile", "plank_stack", "mattress_rolled", "steel_utensils_set", "gas_cylinder_red", "shoes_pair"]
	for h in houses:
		if h.has("built"):
			continue
		for k in 5:
			var side := R.randf_range(-1, 1)
			var x: float = h.x + side * 5.5 + R.randf_range(-0.8, 0.8)
			var z: float = h.z + 4.6 + R.randf_range(0.3, 3.5)
			if absf(x - h.x) < 1.6:   # keep the doorway free
				x += 2.0 * signf(side + 0.01)
			scan("new/" + junk[R.randi() % junk.size()], x, z, R.randf() * TAU)
		if R.randf() < 0.5:
			scan("new/debris_bricks", h.x - 4.6, h.z - 2.0, R.randf() * TAU)
		_decal("graffiti_decal_0%d" % (1 + R.randi() % 4), h.x + R.randf_range(-2.6, 2.6), 2.0, h.z + 3.84, Vector2(2.4, 1.2))
		if R.randf() < 0.6:
			_decal("blood_decal_0%d" % (1 + R.randi() % 4), h.x + R.randf_range(-1.8, 1.8), 1.0, h.z + 3.84, Vector2(1.2, 1.2))

## A wall decal facing +Z (spray paint, blood). Only shows with the desktop renderer.
func _decal(file: String, x: float, y: float, z: float, size: Vector2) -> void:
	var d := Decal.new()
	d.texture_albedo = load("res://assets/new/%s.png" % file)
	d.size = Vector3(size.x, 0.6, size.y)
	d.position = Vector3(x, y, z)
	d.rotation.x = PI / 2.0
	d.cull_mask = 1
	add_child(d)

func _clear(x: float, z: float) -> bool:
	for k in keep_clear:
		if Vector2(x - k[0], z - k[1]).length() < k[2]: return true
	if (absf(x) < 46 and absf(z) < 46) or absf(x) < 6 or absf(z) < 6: return true
	if Vector2(x, z).distance_to(PF) < 24 or Vector2(x, z + 62).length() < 24 or lake_d(x, z) < 6: return true
	for h in houses:
		if Vector2(x - h.x, z - h.z).length() < 13: return true
	return false

func _flat_mat(rough: float) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.vertex_color_use_as_albedo = true
	m.vertex_color_is_srgb = true
	m.roughness = rough
	m.metallic_specular = 0.2
	return m

func _multi(mesh: Mesh, mat: Material, n: int, shadows := true) -> MultiMesh:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.mesh = mesh
	mm.instance_count = n
	var mmi := MultiMeshInstance3D.new()
	mmi.multimesh = mm
	mmi.material_override = mat
	if not shadows:
		mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mmi)
	return mm

func _nature() -> void:
	var R := RandomNumberGenerator.new()
	R.seed = 7
	# a few groves just outside the farm fence so the first wood run is short but still risky
	var grove := [Vector2(-58, -26), Vector2(58, 22), Vector2(-24, 58), Vector2(30, -58)]
	var canopy := []
	var i := 0
	while i < 2400 and trunks.size() < 360:
		var x: float
		var z: float
		if i % 3 == 0:
			var g: Vector2 = grove[(i / 3) % 4]
			x = g.x + (R.randf() - 0.5) * 18
			z = g.y + (R.randf() - 0.5) * 18
		else:
			x = (R.randf() - 0.5) * 390
			z = (R.randf() - 0.5) * 390
		i += 1
		if _clear(x, z):
			continue
		var s := 0.8 + R.randf() * 0.6
		var dead := R.randf() < 0.15
		var r_dead := dead   # the canopy draws below follow the first roll, so R stays in step
		if dead and fposmod(x * 3.7 + z * 1.3, 1.0) < 0.55:   # fewer bare trees; same R draws so nothing else moves
			dead = false
		var tree := {x = x, z = z, s = s, sy = s * (1.6 if dead else 1.0), dead = dead, hp = 4, can = [], felled = false}
		trunks.append(tree)
		if not r_dead:
			for k in 3:
				tree.can.append(canopy.size())
				canopy.append({x = x + (R.randf() - 0.5) * 1.6 * s, y = (3 + R.randf() * 1.2) * s, z = z + (R.randf() - 0.5) * 1.6 * s, s = s * (1.3 + R.randf() * 0.6), r = R.randf() * 6})
		tree.col = add_col(x, z, 0.7 * s, 0.7 * s)
	# real scanned trees: two broadleaf kinds, dead ones are the same trees without leaves
	var kinds := [scan_mesh("tree_small_02"), scan_mesh("island_tree_02")]
	var dead_mesh := bare(kinds[0][0])
	for k in kinds:
		k[0] = fuller(k[0])
	for t in trunks:
		var kind: int = 1 if R.randf() < 0.35 else 0
		var mi := MeshInstance3D.new()
		mi.mesh = dead_mesh if t.dead else kinds[kind][0]
		var sc: float = t.s * (1.55 if kind == 0 else 1.75) * (1.15 if t.dead else 1.0)
		# from its place, not from R: every tree gets its own build and nothing else in the world moves
		var wide := 0.8 + fposmod(t.x * 7.31 + t.z * 3.17, 1.0) * 0.6
		var tall := 0.85 + fposmod(t.x * 2.93 - t.z * 5.41, 1.0) * 0.55
		mi.transform = Transform3D(Basis(Vector3.UP, R.randf() * TAU).scaled(Vector3(wide, tall, wide) * sc), Vector3(t.x, -0.18 if kind == 1 else 0.0, t.z)) * kinds[kind if not t.dead else 0][1]
		mi.visibility_range_end = 260
		mi.lod_bias = 1.0
		add_child(mi)
		t.node = mi
		t.can = []
	canopy.clear()
	stump_mesh = scan_mesh("tree_stump_01")
	# rocks
	var rocks := []
	for j in 120:
		var x := (R.randf() - 0.5) * 380
		var z := (R.randf() - 0.5) * 380
		if not _clear(x, z):
			rocks.append([x, z, 0.3 + R.randf() * 0.6, R.randf() * 6])
	for v in 7:   # scanned mossy rocks, seven shapes
		var part := []
		for j in range(v, rocks.size(), 7):
			var r: Array = rocks[j]
			part.append([r[0], r[1], r[2] * 1.6, r[3]])
		_scatter("rock_moss_set_02_%d" % v, part, 220, true)
	# ground plants (only drawn near you): grass clumps, ferns and nettles by the trees, weeds, small shrubs
	var plants := {grass = [], fern = [], nettle = [], weed = [], shrub = [], bush = [], logs = [], twigs = []}
	var q := 0
	while q < 40000 and plants.grass.size() < 14000:
		q += 1
		var x := (R.randf() - 0.5) * 300
		var z := (R.randf() - 0.5) * 300
		var in_farm := absf(x) < 39 and absf(z) < 39
		if absf(x) < 4.5 or absf(z) < 4.5 or lake_d(x, z) < 2 or (in_farm and R.randf() < 0.85):
			continue
		if in_farm and (z > 15 and z < 38 and absf(x) > 5):   # crop rows
			continue
		plants.grass.append([x, z, 1.4 + R.randf() * 1.4, R.randf() * TAU])
		var roll := R.randf()
		if in_farm:
			continue
		if roll < 0.06: plants.weed.append([x + 1, z, 1.2 + R.randf(), R.randf() * TAU])
		elif roll < 0.09: plants.shrub.append([x, z + 1, 2.0 + R.randf() * 1.5, R.randf() * TAU])
		elif roll < 0.095 and not _clear(x, z): plants.bush.append([x, z, 0.6 + R.randf() * 0.4, R.randf() * TAU])
		elif roll < 0.1 and not _clear(x, z): plants.logs.append([x, z, 0.9 + R.randf() * 0.5, R.randf() * TAU])
		elif roll < 0.11: plants.twigs.append([x, z, 1.0 + R.randf() * 0.6, R.randf() * TAU])
	for t in trunks:   # ferns and nettles at the foot of trees
		for k in 3:
			var a := R.randf() * TAU
			var d := 1.2 + R.randf() * 3.0
			var spot := [t.x + cos(a) * d, t.z + sin(a) * d, 1.0 + R.randf() * 0.8, R.randf() * TAU]
			plants.fern.append(spot)
	for k in plants:   # nothing grows through a house floor
		plants[k] = plants[k].filter(func(s): return house_at(s[0], s[1], 0.5) == null)
	# thick grass in drifts between the trodden ground
	var G := RandomNumberGenerator.new()
	G.seed = 77
	var clump := FastNoiseLite.new()
	clump.seed = 4
	clump.frequency = 0.05
	var tufts := []
	for j in 90000:
		var x := (G.randf() - 0.5) * 320
		var z := (G.randf() - 0.5) * 320
		if minf(absf(x), absf(z)) < 3.4 or clump.get_noise_2d(x, z) < -0.4 + G.randf() * 0.6 or lake_d(x, z) < 1.5:
			continue
		if (absf(x) > 4.5 and absf(x) < 37 and z > 16.5 and z < 37.5) or (x > 6 and x < 18 and z > 3 and z < 16) or house_at(x, z, 1.0) != null:
			continue
		tufts.append([x, z, 0.25 + G.randf() * 0.35, G.randf() * TAU])
	var tuft := _tuft_mesh()
	tuft.surface_set_material(0, _wind_mat())
	_scatter(tuft, tufts, 48)
	for v in 5:
		_scatter("grass_medium_02_%d" % v, plants.grass.filter(func(s): return hash(s[0]) % 5 == v), 32)   # heavy scans only close by; the light tufts carry the distance
	for v in 4:
		_scatter("fern_02_%d" % v, plants.fern.filter(func(s): return hash(s[1]) % 4 == v), 70)
		_scatter("shrub_03_%d" % v, plants.shrub.filter(func(s): return hash(s[1]) % 4 == v), 60)
	for v in 5:
		_scatter("weed_plant_02_%d" % v, plants.weed.filter(func(s): return hash(s[1]) % 5 == v), 50)
	_scatter("shrub_02", plants.bush, 160, true)
	_scatter("dead_tree_trunk", plants.logs, 120, true)
	_scatter("dry_branches_medium_01", plants.twigs, 50)

## Grass and crops: vertex-coloured blades that bend in the wind.
var _wind: ShaderMaterial
func _wind_mat() -> ShaderMaterial:
	if _wind:
		return _wind
	var ts := Shader.new()
	ts.code = """shader_type spatial;
render_mode cull_disabled;
varying float vR;
void vertex(){
	vec3 o=MODEL_MATRIX[3].xyz;
	float w=sin(TIME*1.8+o.x*0.35+o.z*0.25)*0.5+sin(TIME*3.1+o.x*0.9)*0.15;
	VERTEX.xz+=vec2(w,w*0.5)*VERTEX.y*0.22;
	vR=fract(sin(dot(o.xz,vec2(12.9898,78.233)))*43758.5453);
}
void fragment(){
	ALBEDO=COLOR.rgb*mix(0.8,1.15,vR)*vec3(1.0,1.0,0.9);
	NORMAL=normalize((VIEW_MATRIX*vec4(0.0,1.0,0.0,0.0)).xyz);   // both sides of a leaf catch the sky
	ROUGHNESS=0.8; SPECULAR=0.2;
}
"""
	_wind = ShaderMaterial.new()
	_wind.shader = ts
	return _wind

## A leafy crop plant: a rosette of broad, drooping leaves.
func _plant_mesh() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var r := RandomNumberGenerator.new()
	r.seed = 5
	for i in 11:
		var a := i * 2.4 + r.randf() * 0.4
		var L := 0.28 + r.randf() * 0.18
		var wd := 0.07 + r.randf() * 0.05
		var up := 0.18 + r.randf() * 0.2 * (1.0 - i / 11.0)
		var dir := Vector3(cos(a), 0, sin(a))
		var side := Vector3(-dir.z, 0, dir.x)
		var base := Vector3(0, 0.03, 0)
		var mid := dir * L * 0.55 + Vector3(0, up, 0)
		var tip := dir * L + Vector3(0, up * 0.6, 0)
		var dark := Color(0.5, 0.62, 0.45)
		var light := Color(1, 1, 1)
		var low := base.lerp(mid, 0.55) + Vector3(0, up * 0.12, 0)
		var out := mid.lerp(tip, 0.6) + Vector3(0, up * 0.08, 0)
		var edge := [[base, 0.012, dark], [low, wd * 0.8, dark.lerp(light, 0.5)], [mid, wd, light], [out, wd * 0.65, light], [tip, 0.004, light]]
		var quads := []
		for q in 4:   # a rounded leaf, darker towards the stem
			var n0: Array = edge[q]
			var n1: Array = edge[q + 1]
			var a0 := [n0[0] + side * n0[1], n0[2]]
			var a1 := [n0[0] - side * n0[1], n0[2]]
			var b0 := [n1[0] + side * n1[1], n1[2]]
			var b1 := [n1[0] - side * n1[1], n1[2]]
			quads.append_array([a0, b0, a1, b0, b1, a1])
		for v in quads:
			st.set_color(v[1])
			st.set_normal((Vector3.UP + dir * 0.3).normalized())
			st.add_vertex(v[0])
	return st.commit()

func _tuft_mesh() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var r := RandomNumberGenerator.new()
	r.seed = 3
	for i in 11:
		var a := r.randf() * TAU
		var rr := r.randf() * 0.15
		var h := 0.45 + r.randf() * 0.55
		var w := 0.045
		var lean := 0.15 + r.randf() * 0.35
		var bx := cos(a) * rr
		var bz := sin(a) * rr
		var px := -sin(a) * w
		var pz := cos(a) * w
		var base := Color(0.13, 0.15, 0.045)
		for v in [[bx - px, 0.0, bz - pz, base], [bx + px, 0.0, bz + pz, base], [bx + cos(a) * lean, h, bz + sin(a) * lean, Color(0.42, 0.4, 0.16)]]:
			st.set_color(v[3])
			st.set_normal(Vector3.UP)
			st.add_vertex(Vector3(v[0], v[1], v[2]))
	return st.commit()

func _story_props() -> void:
	var bm := CylinderMesh.new()
	bm.top_radius = 0.5
	bm.bottom_radius = 0.5
	bm.height = 40
	bm.radial_segments = 12
	bm.cap_top = false
	bm.cap_bottom = false
	beacon = add_mesh(bm, unlit(hx(0xffd84a), 0.22), 0, 20, 0)
	beacon.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var flare := group(FLARE.x, FLARE.y)
	box(0.12, 0.6, 0.12, 0xc0392b, 0, 0.3, 0, flare)
	flare_light = OmniLight3D.new()
	flare_light.light_color = hx(0xff3020)
	flare_light.omni_range = 40
	flare_light.light_energy = 0
	flare_light.position.y = 1.2
	flare.add_child(flare_light)
	heli = group(0, 0)
	heli.visible = false
	var hg := std(0x4a5a3a, 0.6)
	box(2.6, 2, 5.5, hg, 0, 1.6, 0, heli)
	box(2.2, 1.2, 1.4, M.glass, 0, 1.9, 2.6, heli)
	box(0.5, 0.5, 5, hg, 0, 2, -5, heli)
	box(0.1, 1.4, 0.8, hg, 0, 2.6, -7.3, heli)
	for s in [-1, 1]:
		box(0.12, 0.12, 5, M.dark, s * 1.2, 0.1, 0, heli)
	rotor = Node3D.new()
	rotor.position.y = 2.9
	heli.add_child(rotor)
	box(11, 0.06, 0.35, M.dark, 0, 0, 0, rotor)
	box(0.35, 0.06, 11, M.dark, 0, 0, 0, rotor)
	pickups = [{type = "med", x = -20, z = -19.5}, {type = "med", x = -108, z = 7.5}, {type = "ammo", x = -124, z = 19}, {type = "med", x = 21, z = 13.5},
		{type = "bar", x = 65.3, z = -12.25}]   # by the Sharmas' door. New ones go at the end: saves store the numbers
	for pk in pickups:
		pk.taken = false
		pk.node = group(pk.x, pk.z)
		if pk.type == "med":
			scan("medical_box", 0, 0, 0.3, 1.3, pk.node)
		elif pk.type == "bar":
			var cb := crowbar(pk.node)
			cb.position.y = 0.07
			cb.rotation.x = -0.22
			name_tag("Crowbar", 1.0, pk.node)
		else:
			scan("ammo_box", 0, 0, 0.5, 2.2, pk.node)
	# campfire lights made up front so placing a fire never hitches
	for k in 3:
		var l := OmniLight3D.new()
		l.light_color = hx(0xff9040)
		l.omni_range = 16
		l.light_energy = 0
		add_child(l)
		fire_lights.append(l)

# ---------- trees and crops ----------
var stump_mesh: Array
func fell_tree(t: Dictionary, animate := false, away := Vector2.ZERO) -> void:
	t.felled = true
	t.col.on = false
	var st := MeshInstance3D.new()
	st.mesh = stump_mesh[0]
	st.transform = Transform3D(Basis(Vector3.UP, t.x).scaled(Vector3.ONE * t.s * 0.55), Vector3(t.x, -0.05, t.z)) * stump_mesh[1]
	add_child(st)
	var n: Node3D = t.node
	if not animate or not is_inside_tree():
		n.visible = false
		return
	# topple away from the player, bounce once, then sink out of sight
	var dir := away.normalized() if away.length() > 0.01 else Vector2(1, 0)
	var axis := Vector3(dir.y, 0, -dir.x)
	var start := n.transform
	var tw := create_tween()
	tw.tween_method(func(k: float):
		n.transform = Transform3D(Basis(axis, k * PI * 0.47), Vector3(t.x, 0, t.z)) * Transform3D(start.basis, Vector3.ZERO)
		, 0.0, 1.0, 1.6).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	tw.tween_interval(2.5)
	tw.tween_property(n, "position:y", -3.0, 2.0)
	tw.tween_callback(func(): n.visible = false)

func crops_near(x: float, z: float, r := 1.6) -> Array:
	var out := []
	for c in crops:
		if not c.gone and Vector2(c.x - x, c.z - z).length() < r:
			out.append(c)
	return out

func harvest(list: Array) -> void:
	for c in list:
		c.gone = true
		crop_mm.set_instance_transform(crops.find(c), Transform3D(Basis.from_scale(Vector3.ZERO), Vector3.ZERO))

# ---------- characters (rigged models made in Blender, godot/assets/new) ----------
## A rigged person. All movement comes from the baked clips in res://anim/human.tres
## (made by tools/make_anims.gd); the game only picks which clip plays.
class Human extends Node3D:
	const LIB := preload("res://anim/human.tres")
	var ap: AnimationPlayer
	var prefix := "rohan_"
	var cur := ""
	var locked := false
	var hold := false
	func setup(body: Node3D, zombie: bool, P: Dictionary) -> void:
		for k in ["legL", "legR", "armL", "armR"]:   # kept so old code that looks them up still works
			var n := Node3D.new()
			n.name = k
			add_child(n)
			P[k] = n
		prefix = "zombie_" if zombie else "rohan_"
		ap = AnimationPlayer.new()
		body.add_child(ap)
		ap.add_animation_library("", LIB)
		ap.animation_finished.connect(func(_a): if not hold: locked = false; cur = "")
		act("idle")
		if zombie:   # don't let a crowd step in time
			ap.seek(randf() * 1.5, true)
	## A looping clip (idle / walk / run / crouch); speed scales it.
	func act(n: String, speed := 1.0) -> void:
		if locked:
			return
		ap.speed_scale = speed
		if cur != n:
			cur = n
			ap.play(prefix + n, 0.25)
	## A one-off clip (attack / chop / death). keep = stay in the last pose (death).
	func once(n: String, keep := false) -> void:
		if locked and cur == n:
			return
		cur = n
		locked = true
		hold = keep
		ap.speed_scale = 1.0
		ap.play(prefix + n, 0.1)

var _zombie_flip := false
func make_human(zombie: bool, _shirt := -1, _hair := true, file := "survivor_rohan") -> Dictionary:
	if zombie:
		_zombie_flip = not _zombie_flip
		file = "zombie_villager_female" if _zombie_flip else "zombie_villager_male"
	var g := Human.new()
	add_child(g)
	var body := scan("new/" + file, 0, 0, 0, 1.0, g)
	if zombie:   # grimy, bloody texture (tools/dirty_zombies.py); the clean one read as white in the sun
		var key: String = file + "_dirty"
		for m: MeshInstance3D in body.find_children("*", "MeshInstance3D", true, false):
			for i in m.mesh.get_surface_count():
				if not _mats.has(key):
					var mat: StandardMaterial3D = m.get_active_material(i).duplicate()
					mat.albedo_texture = load("res://assets/new/%s_dirty_bc.png" % file)
					_mats[key] = mat
				m.set_surface_override_material(i, _mats[key])
	var sk: Skeleton3D = body.find_children("*", "Skeleton3D", true, false)[0]
	var P := {g = g}
	g.setup(body, zombie, P)
	var hand := BoneAttachment3D.new()
	hand.bone_name = "mixamorig_RightHand"
	sk.add_child(hand)
	P.handR = hand
	return P
