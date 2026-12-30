class_name LloydRoom
extends Node3D
## Lloyd's bedroom in the manor: the furnished room (asset-src/realism/bedroom.py), light
## that falls in by the windows, dust turning in it, and a mirror that really reflects.
## The parent's frame is the manor's: the middle of its ground floor.

const FLOOR := 3.62
const GLASS := Vector3(-16.29, 4.625, -1.2)        ## the mirror's middle; it faces +X
const GLASS_SIZE := Vector2(.79, 1.63)
const SEEN := 26.0                                 ## how far off the room is drawn
const NEAR_GLASS := 6.0                            ## it only works while someone is this close
const PIXELS := 640                                ## height of the reflection
## Windows: middle on the inner wall, way into the room, width, height.
const WINDOWS := [[Vector3(-18.225, 5.44, 10.6), Vector3(0, 0, -1), 1.3, 1.6], [Vector3(-14.675, 5.44, 10.6), Vector3(0, 0, -1), 1.3, 1.6],
	[Vector3(-11.125, 5.44, 10.6), Vector3(0, 0, -1), 1.3, 1.6], [Vector3(-19.6, 5.5, 3.74), Vector3(1, 0, 0), 1.6, 1.6]]

const BEAM := """
shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, fog_disabled, shadows_disabled;
#include "res://assets/shaders/estate_light.gdshaderinc"
varying vec3 at;
void vertex() { at = VERTEX; }
float speck(vec2 p) { vec3 q = fract(p.xyx * vec3(.1031, .1030, .0973)); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float cloud(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(speck(i), speck(i + vec2(1, 0)), f.x), mix(speck(i + vec2(0, 1)), speck(i + vec2(1, 1)), f.x), f.y); }
void fragment() {
	float side = smoothstep(0.0, 0.30, UV.x) * smoothstep(1.0, 0.70, UV.x);
	float along = smoothstep(0.0, 0.06, UV.y) * pow(1.0 - UV.y, 1.7);
	float smoke = 0.65 + 0.7 * cloud(at.xz * 1.3 + vec2(TIME * 0.05, at.y * 1.7 - TIME * 0.03));
	vec3 light = to_screen(film((sky_horizon + sky_glow * 0.5) * 0.075 * smoke));
	ALBEDO = light * side * along * smoothstep(0.3, 1.6, length(VERTEX)) * 0.55;
}
"""
const MOTES := """
shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, fog_disabled, shadows_disabled;
#include "res://assets/shaders/estate_light.gdshaderinc"
uniform vec3 low;
uniform vec3 size;
varying float seen;
void vertex() {
	vec3 s = MODEL_MATRIX[3].xyz;                 // the instance's place is only a seed
	vec3 drift = vec3(0.021, -0.013, 0.017) * TIME + 0.10 * vec3(sin(TIME * 0.31 + s.y * 9.0), sin(TIME * 0.23 + s.z * 7.0), sin(TIME * 0.27 + s.x * 8.0));
	vec3 p = low + mod(INSTANCE_CUSTOM.xyz * size + drift, size);
	vec3 w = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz + p;
	vec4 v = VIEW_MATRIX * vec4(w, 1.0);
	float far = length(v.xyz), big = max(0.0016 + 0.0020 * INSTANCE_CUSTOM.w, far * 0.0007);
	v.xy += VERTEX.xy * big;
	POSITION = PROJECTION_MATRIX * v;
	float turn = 0.5 + 0.5 * sin(TIME * (0.6 + INSTANCE_CUSTOM.w) + INSTANCE_CUSTOM.x * 40.0);
	float lit = exp(-pow((p.z - low.z - size.z) / 3.4, 2.0)) + 0.35 * exp(-pow((p.x - low.x) / 2.6, 2.0));
	seen = lit * (0.25 + 0.75 * turn) * smoothstep(0.25, 0.8, far) * smoothstep(7.0, 3.0, far) * min(1.0, pow((0.0016 + 0.0020 * INSTANCE_CUSTOM.w) / big, 1.4));
}
void fragment() {
	vec2 q = UV * 2.0 - 1.0;
	ALBEDO = to_screen(film(sky_horizon * 0.9)) * seen * smoothstep(1.0, 0.1, dot(q, q)) * 0.75;
}
"""
const REFLECTION := """
shader_type spatial;
render_mode unshaded, fog_disabled, shadows_disabled;
uniform sampler2D seen_ : filter_linear, repeat_disable;
uniform float on = 0.0;
#include "res://assets/shaders/estate_light.gdshaderinc"
float speck(vec2 p) { vec3 q = fract(p.xyx * vec3(.1031, .1030, .0973)); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float cloud(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(speck(i), speck(i + vec2(1, 0)), f.x), mix(speck(i + vec2(0, 1)), speck(i + vec2(1, 1)), f.x), f.y); }
void fragment() {
	vec2 q = UV - 0.5;
	float rim = 1.0 - smoothstep(0.0, 0.10, min(0.5 - abs(q.x), (0.5 - abs(q.y)) * 2.0));
	float fox = smoothstep(0.62, 0.86, cloud(UV * vec2(9.0, 18.0)) * 0.6 + rim * 0.62);          // old silver goes first at the edge
	vec3 c = texture(seen_, vec2(1.0 - UV.x, UV.y)).rgb;
	vec3 idle = to_screen(film(sky_horizon * mix(0.05, 0.16, cloud(UV * vec2(2.0, 3.0)))));
	c = mix(idle, c, on) * vec3(0.93, 0.96, 0.94);
	ALBEDO = mix(c, vec3(0.10, 0.095, 0.08), fox * 0.8);
}
"""

const POLISH := """
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, fog_disabled, shadows_disabled;
#include "res://assets/shaders/estate_light.gdshaderinc"
// Waxed boards: the windows shine back from the floor, smeared by a hundred years of feet.
varying vec3 at;
varying vec3 eye;
float speck(vec2 p) { vec3 q = fract(p.xyx * vec3(.1031, .1030, .0973)); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float cloud(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(speck(i), speck(i + vec2(1, 0)), f.x), mix(speck(i + vec2(0, 1)), speck(i + vec2(1, 1)), f.x), f.y); }
void vertex() { at = VERTEX; eye = (inverse(MODEL_MATRIX) * vec4(CAMERA_POSITION_WORLD, 1.0)).xyz; }
float pane(vec2 p, vec2 middle, vec2 half_, vec2 soft) { vec2 d = abs(p - middle); return smoothstep(half_.x + soft.x, half_.x - soft.x, d.x) * smoothstep(half_.y + soft.y, half_.y - soft.y, d.y); }
void fragment() {
	vec3 to = normalize(at - eye);
	float board = speck(floor(vec2(at.z / 0.19, 3.0)));
	vec3 r = vec3(to.x + (cloud(at.xz * vec2(3.0, 40.0)) - 0.5) * 0.030, -to.y, to.z + (board - 0.5) * 0.020 + (cloud(at.xz * vec2(1.7, 5.0)) - 0.5) * 0.05);
	float lit = 0.0;
	if (r.z > 0.02) { float t = (10.7 - at.z) / r.z; vec3 h = at + r * t; vec2 s = vec2(0.03, 0.12) * (0.5 + t * 0.55);
		for (int i = 0; i < 3; i++) lit += pane(h.xy, vec2(-18.225 + 3.55 * float(i), 5.44), vec2(0.62, 0.76), s) / (1.0 + s.y * 1.5); }
	if (r.x < -0.02) { float t = (-19.7 - at.x) / r.x; vec3 h = at + r * t; vec2 s = vec2(0.03, 0.12) * (0.5 + t * 0.55); lit += pane(h.zy, vec2(3.74, 5.5), vec2(0.78, 0.78), s) / (1.0 + s.y * 1.5); }
	float shine = 0.045 + 0.55 * pow(1.0 - clamp(-to.y, 0.0, 1.0), 5.0);
	float worn = 0.35 + 0.9 * cloud(at.xz * 0.9) * (0.6 + 0.8 * board);
	ALBEDO = to_screen(film(sky_horizon * 1.1)) * lit * shine * worn * 0.9;
}
"""

var _eye := Camera3D.new()
var _view := SubViewport.new()
var _glass := MeshInstance3D.new()
var _on := 0.0


func _ready() -> void:
	name = "LloydRoom"
	var room := EstateSkin.put(self, "lloyd_in", Transform3D.IDENTITY, SEEN, null, false)
	if room: room.layers = 2
	_beams()
	_motes()
	_floor_shine()
	_mirror()


static func _shader(code: String) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = Shader.new()
	m.shader.code = code
	return m


## Slices of lit air: cold daylight slanting down from each window.
func _beams() -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var quad := func(a: Vector3, b: Vector3, c: Vector3, d: Vector3) -> void:
		for v in [[a, Vector2(0, 0)], [b, Vector2(1, 0)], [c, Vector2(1, 1)], [a, Vector2(0, 0)], [c, Vector2(1, 1)], [d, Vector2(0, 1)]]:
			st.set_uv(v[1])
			st.add_vertex(v[0])
	for w in WINDOWS:
		var into: Vector3 = w[1]
		var right := Vector3.UP.cross(into)
		var fall := (into + Vector3.DOWN * .62).normalized() * 3.7
		for i in 5:
			var y := (i / 4.0 - .5) * float(w[3]) * .9
			var p: Vector3 = w[0] + Vector3.UP * y
			quad.call(p - right * w[2] * .5, p + right * w[2] * .5, p + right * w[2] * .72 + fall, p - right * w[2] * .72 + fall)
		for i in 5:
			var x := (i / 4.0 - .5) * float(w[2]) * .9
			var p: Vector3 = w[0] + right * x
			quad.call(p - Vector3.UP * w[3] * .5, p + Vector3.UP * w[3] * .5, p + Vector3.UP * w[3] * .62 + right * x * .4 + fall, p - Vector3.UP * w[3] * .62 + right * x * .4 + fall)
	var node := MeshInstance3D.new()
	node.mesh = st.commit()
	node.material_override = _shader(BEAM)
	_quiet(node, 18.0)


func _floor_shine() -> void:
	var node := MeshInstance3D.new()
	node.mesh = PlaneMesh.new()
	(node.mesh as PlaneMesh).size = Vector2(1, 1)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for q in [Rect2(-19.7, .15, 11.0, 10.55), Rect2(-16.68, -4.04, 8.0, 4.19)]:
		for c in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 0), Vector2(1, 1), Vector2(0, 1)]:
			st.add_vertex(Vector3(q.position.x + q.size.x * c.x, FLOOR + .008, q.position.y + q.size.y * c.y))
	node.mesh = st.commit()
	node.material_override = _shader(POLISH)
	_quiet(node, 18.0)


func _motes() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 41
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = QuadMesh.new()
	(mm.mesh as QuadMesh).size = Vector2(2, 2)
	mm.instance_count = 260
	for i in mm.instance_count:
		mm.set_instance_transform(i, Transform3D.IDENTITY)
		mm.set_instance_custom_data(i, Color(rng.randf(), rng.randf(), rng.randf(), rng.randf()))
	mm.custom_aabb = AABB(Vector3(-19.7, FLOOR, 0), Vector3(11, 3.3, 10.7))
	var node := MultiMeshInstance3D.new()
	node.multimesh = mm
	var m := _shader(MOTES)
	m.set_shader_parameter("low", Vector3(-19.5, FLOOR, 1.5))
	m.set_shader_parameter("size", Vector3(10.6, 2.9, 9.0))
	node.material_override = m
	_quiet(node, 14.0)


func _quiet(node: GeometryInstance3D, far: float) -> void:
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.visibility_range_end = far
	node.layers = 2
	node.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	add_child(node)


# --- the mirror -------------------------------------------------------------------

func _mirror() -> void:
	_view.size = Vector2i(int(PIXELS * GLASS_SIZE.x / GLASS_SIZE.y), PIXELS)
	_view.render_target_update_mode = SubViewport.UPDATE_DISABLED
	_view.positional_shadow_atlas_size = 0
	add_child(_view)
	_eye.projection = Camera3D.PROJECTION_FRUSTUM
	_eye.cull_mask = 3
	_view.add_child(_eye)
	var q := QuadMesh.new()
	q.size = GLASS_SIZE
	_glass.mesh = q
	var m := _shader(REFLECTION)
	m.set_shader_parameter("seen_", _view.get_texture())
	_glass.material_override = m
	_glass.transform = Transform3D(Basis(Vector3.UP, PI / 2), GLASS)
	_quiet(_glass, 18.0)
	_glass.layers = 4                              # it does not see itself


func _process(_delta: float) -> void:
	var cam := get_viewport().get_camera_3d()
	if cam == null: return
	var out := _glass.global_basis.z.normalized()
	var middle := _glass.global_position
	var eye := cam.global_position
	var off := (eye - middle).dot(out)
	var use := off > .08 and eye.distance_to(middle) < NEAR_GLASS and _in_sight(cam, middle)
	_on = move_toward(_on, 1.0 if use else 0.0, _delta * 5.0)
	(_glass.material_override as ShaderMaterial).set_shader_parameter("on", _on if use or _on > 0.0 else 0.0)
	_view.render_target_update_mode = SubViewport.UPDATE_ALWAYS if use else SubViewport.UPDATE_DISABLED
	if not use: return
	# Seen from behind the glass, through a frustum that is exactly the glass.
	var from := eye - out * off * 2.0
	var right := Vector3.UP.cross(-out).normalized()
	_eye.global_transform = Transform3D(Basis(right, Vector3.UP, -out), from)
	var to := middle - from
	_eye.set_frustum(GLASS_SIZE.y, Vector2(to.dot(right), to.dot(Vector3.UP)), maxf(off, .05), off + 16.0)


func _in_sight(cam: Camera3D, middle: Vector3) -> bool:
	for y in [-.8, 0.0, .8]:
		if cam.is_position_in_frustum(middle + Vector3.UP * y): return true
	return false
