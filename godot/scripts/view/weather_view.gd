class_name WeatherView
extends Node3D
## Rain around the camera while the sim says it is raining: thin streaks that hang in the
## world as you walk through them, and small splashes where drops land, on roofs as well as
## on the ground. Everything moves in the vertex shader; the cost is two draws.

const BOX := Vector3(20.0, 11.0, 20.0)
const STREAKS := 2600
const SPLASHES := 110

const STREAK := """
shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never, fog_disabled, shadows_disabled;
#include "res://assets/shaders/estate_light.gdshaderinc"
uniform vec3 box = vec3(20.0, 11.0, 20.0);
uniform float amount = 0.0;
uniform float dry = 0.0;                 // metres of shelter round the camera
uniform vec3 wind = vec3(1.1, -8.6, 0.5);
uniform float clock = 0.0;
varying float seen;
void vertex() {
	vec3 seed = MODEL_MATRIX[3].xyz;
	float speed = 0.86 + 0.28 * fract(seed.x * 7.3 + seed.z * 3.1);
	vec3 fall = wind * speed;
	vec3 eye = CAMERA_POSITION_WORLD;
	vec3 p = eye + mod(seed + fall * clock - eye, box) - box * 0.5;
	vec3 way = normalize(fall), to = p - eye;
	float far = length(to);
	vec3 side = normalize(cross(way, to));
	float wide = max(0.0034, far * 0.0010);         // never thinner than about a pixel
	p += side * VERTEX.x * wide + way * VERTEX.y * 0.42 * speed;
	float here = step(fract(seed.y * 3.7 + seed.x), amount);
	seen = here * smoothstep(dry, dry + 1.5, far) * smoothstep(0.5, 1.6, far) * (1.0 - smoothstep(0.42, 0.5, max(abs(to.x) / box.x, abs(to.z) / box.z))) * min(0.0034 / wide * 2.3, 1.0);
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(p, 1.0);
}
void fragment() {
	ALBEDO = to_screen(film((sky_horizon + sky_zenith) * 0.62 + vec3(1.0, 0.6, 0.3) * 0.05 * air_more.w));
	ALPHA = seen * 0.52 * (1.0 - UV.y * UV.y) * smoothstep(0.0, 0.25, UV.y);
}
"""
const SPLASH := """
shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never, fog_disabled, shadows_disabled;
#include "res://assets/shaders/estate_light.gdshaderinc"
uniform float clock = 0.0;
varying float age;
void vertex() {
	age = clamp((clock - INSTANCE_CUSTOM.x) / 0.26, 0.0, 1.0);
	vec3 at = MODEL_MATRIX[3].xyz;
	vec3 side = normalize(cross(vec3(0.0, 1.0, 0.0), at - CAMERA_POSITION_WORLD));
	float s = INSTANCE_CUSTOM.y * (0.5 + 0.9 * age);
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(at + side * VERTEX.x * s + vec3(0.0, 1.0, 0.0) * (VERTEX.y + 0.42) * s * 0.8, 1.0);
}
void fragment() {
	vec2 p = (UV - vec2(0.5, 0.92)) * vec2(2.0, 1.6);
	float crown = length(p), a = atan(p.x, -p.y);
	float drops = smoothstep(0.35, 0.95, abs(sin(a * 5.5 + 1.2)));
	float ring = exp(-pow((crown - 0.25 - 0.7 * age) * 9.0, 2.0)) * drops + exp(-crown * crown * 40.0) * (1.0 - age);
	ALBEDO = to_screen(film((sky_horizon + sky_zenith) * 0.75));
	ALPHA = ring * (1.0 - age) * 0.8 * step(p.y, 0.05) * step(age, 0.999);
}
"""

var _rain: MultiMeshInstance3D
var _splash: MultiMeshInstance3D
var _next := 0
var _owed := 0.0
var _amount := 0.0
var _dry := 0.0
var _look := 0.0
var _sheltered := false
var _clock := 0.0
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	_rng.seed = 7
	_rain = _batch("Rain", STREAK, STREAKS, false)
	for i in STREAKS:
		_rain.multimesh.set_instance_transform(i, Transform3D(Basis.IDENTITY, Vector3(_rng.randf(), _rng.randf(), _rng.randf()) * BOX))
	_splash = _batch("Splashes", SPLASH, SPLASHES, true)
	for i in SPLASHES:
		_splash.multimesh.set_instance_transform(i, Transform3D(Basis.IDENTITY, Vector3(0, -900, 0)))
		_splash.multimesh.set_instance_custom_data(i, Color(-9, .1, 0, 0))


func _batch(id: String, code: String, count: int, custom: bool) -> MultiMeshInstance3D:
	var quad := QuadMesh.new()
	var mat := ShaderMaterial.new()
	mat.shader = Shader.new()
	mat.shader.code = code
	quad.material = mat
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = custom
	mm.mesh = quad
	mm.instance_count = count
	mm.custom_aabb = AABB(Vector3.ONE * -4000, Vector3.ONE * 8000)
	var node := MultiMeshInstance3D.new()
	node.name = id
	node.multimesh = mm
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	node.visible = false
	add_child(node)
	return node


func raining() -> bool:
	return Sim.world != null and WeatherSystem.raining(Sim.world)


func _process(delta: float) -> void:
	show_rain(raining(), delta)


## Kept apart from _process so pictures can be taken without a running estate.
func show_rain(on: bool, delta: float) -> void:
	_clock += delta
	_amount = move_toward(_amount, 1.0 if on else 0.0, delta / 5.0)
	_rain.visible = _amount > .01
	_splash.visible = _rain.visible
	var camera := get_viewport().get_camera_3d()
	if camera == null or not _rain.visible: return
	var eye := camera.global_position
	_look -= delta
	if _look <= 0.0:
		_look = .2
		_sheltered = not _down(eye + Vector3.UP * 14.0, eye + Vector3.UP * .4).is_empty()
	_dry = move_toward(_dry, (16.0 if MineDressing.UNDER.has_point(eye) else 9.0) if _sheltered else 0.0, delta * 14.0)
	var mat := (_rain.multimesh.mesh as QuadMesh).material as ShaderMaterial
	mat.set_shader_parameter("amount", _amount)
	mat.set_shader_parameter("dry", _dry)
	_owed = minf(_owed + delta * 380.0 * _amount, 24.0)
	mat.set_shader_parameter("clock", _clock)
	((_splash.multimesh.mesh as QuadMesh).material as ShaderMaterial).set_shader_parameter("clock", _clock)
	while _owed >= 1.0:
		_owed -= 1.0
		var r := sqrt(_rng.randf()) * 9.0
		var a := _rng.randf() * TAU
		var ahead := -camera.global_basis.z * 4.5
		var p := eye + Vector3(ahead.x + cos(a) * r, 0, ahead.z + sin(a) * r)
		var hit := _down(p + Vector3.UP * 12.0, p - Vector3.UP * 12.0)
		if hit.is_empty(): continue
		_splash.multimesh.set_instance_transform(_next, Transform3D(Basis.IDENTITY, hit.position))
		_splash.multimesh.set_instance_custom_data(_next, Color(_clock, _rng.randf_range(.06, .15), 0, 0))
		_next = (_next + 1) % SPLASHES


func _down(from: Vector3, to: Vector3) -> Dictionary:
	var q := PhysicsRayQueryParameters3D.create(from, to, 1)
	return get_world_3d().direct_space_state.intersect_ray(q)
