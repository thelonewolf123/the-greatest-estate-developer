class_name Grass
extends MultiMeshInstance3D
## Meadow grass that follows the eye: fine tufts in a small square underfoot, simpler
## ones in wider squares beyond. Every tuft keeps its world position and wraps to the
## far edge when it is left behind. Height and thickness come from World.height_map(),
## so blades and ground always agree; the shader is assets/shaders/grass.gdshader.

const SQUARES := [18.0, 34.0]             ## sides of the squares the fine tufts live in
const FAR_SQUARES := [58.0, 116.0]
const SEED := 0x6a55

## Blade budget for a draw-distance setting (350 = low, 700 = high).
static func count_for(draw_distance: float) -> int:
	return 50000 if draw_distance < 500.0 else 110000


var _material: ShaderMaterial = null
var _far_material: ShaderMaterial = null
var _far: MultiMeshInstance3D = null
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	_apply_static_settings()


## Builds the grass field for `world` with a budget of `blade_count` blades near by.
func setup(world: World, blade_count: int = 100000) -> void:
	_apply_static_settings()
	position = Vector3.ZERO
	if _far == null:
		_far = MultiMeshInstance3D.new()
		_far.name = "Far"
		add_child(_far)
		_far.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_far.custom_aabb = custom_aabb
	_material = _dress(world, 0.0)
	_far_material = _dress(world, 1.0)
	material_override = _material
	_far.material_override = _far_material
	set_blade_count(blade_count)


func _dress(world: World, coarse: float) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = preload("res://assets/shaders/grass.gdshader")
	m.set_shader_parameter("center", Vector2.ZERO)
	m.set_shader_parameter("player_pos", Vector3(0.0, -1000.0, 0.0))
	m.set_shader_parameter("half_size", world.half)
	m.set_shader_parameter("grid_step", world.step)
	m.set_shader_parameter("grid_size", float(world.size))
	m.set_shader_parameter("height_map", world._height_map if world._height_map else world.height_map())
	m.set_shader_parameter("clouds_", Plants.clouds())
	m.set_shader_parameter("roads", World.roads())
	m.set_shader_parameter("coarse", coarse)
	m.set_shader_parameter("inner", 13.0 * coarse)
	return m


## Re-seeds the tufts for a new budget.
func set_blade_count(count: int) -> void:
	_rng.seed = SEED
	multimesh = _field(_tuft(6, 2, .0085, .52), int(count * .13), SQUARES, [.62, .38], Vector2(.20, .46))
	if _far: _far.multimesh = _field(_tuft(6, 1, .021, .62), int(count * .25), FAR_SQUARES, [.45, .55], Vector2(.24, .50))


## One buffer write instead of a call per tuft (slow in web builds).
## Per instance: 12 floats of row-major 3x4 transform, then chance, height, turn, square.
func _field(shape: Mesh, total: int, squares: Array, share: Array, height: Vector2) -> MultiMesh:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = shape
	mm.instance_count = maxi(total, 0)
	var buf := PackedFloat32Array()
	buf.resize(mm.instance_count * 16)
	for k in mm.instance_count:
		var square: float = squares[0] if k < total * share[0] else squares[1]
		var o: int = k * 16
		buf[o] = 1.0
		buf[o + 3] = _rng.randf_range(-square * .5, square * .5)
		buf[o + 5] = 1.0
		buf[o + 10] = 1.0
		buf[o + 11] = _rng.randf_range(-square * .5, square * .5)
		buf[o + 12] = _rng.randf()
		buf[o + 13] = _rng.randf_range(height.x, height.y)
		buf[o + 14] = _rng.randf_range(0.0, TAU)
		buf[o + 15] = square
	if mm.instance_count > 0: mm.buffer = buf
	return mm


## A tuft of curved blades, one unit tall; UV.y runs 0 (root) to 1 (tip).
func _tuft(blades: int, segments: int, half_width: float, lean: float) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for b in blades:
		var a := b * 2.39996 + _rng.randf() * .8
		var out := Vector3(cos(a), 0, sin(a))
		var side := Vector3(-out.z, 0, out.x)
		var root := out * _rng.randf_range(.01, .07) + side * _rng.randf_range(-.03, .03)
		var bend := lean * _rng.randf_range(.25, 1.0)
		var tall := _rng.randf_range(.62, 1.0)
		var last: Array[Vector3] = []
		for i in segments + 1:
			var t := float(i) / segments
			var at := root + out * bend * t * t * .8 + Vector3.UP * tall * (t - .16 * bend * t * t)
			var w := half_width * (1.0 - pow(t, 1.8)) * (.75 + .5 * minf(t * 3.0, 1.0))
			var n := (out * -.35 + Vector3.UP * bend * t + out.cross(Vector3.UP) * 0.0).normalized()
			var pair: Array[Vector3] = [at - side * w, at + side * w]
			if i > 0:
				var u := float(i - 1) / segments
				var order := [[last[0], u, -1], [last[1], u, 1], [pair[1], t, 1], [last[0], u, -1], [pair[1], t, 1], [pair[0], t, -1]]
				if i == segments: order = order.slice(0, 3)
				for v in order:
					st.set_normal((n + side * .5 * v[2]).normalized())
					st.set_uv(Vector2(.5 + .5 * v[2], v[1]))
					st.add_vertex(v[0])
			last = pair
	st.index()
	return st.commit()


func _process(_delta: float) -> void:
	if _material == null:
		return
	var target: Node3D = null
	if Game.player != null and is_instance_valid(Game.player):
		target = Game.player
	else:
		target = get_viewport().get_camera_3d()
	var walker := Vector3(0.0, -1000.0, 0.0)
	if Game.player != null and is_instance_valid(Game.player): walker = Game.player.global_position
	for m in [_material, _far_material]:
		if target != null: m.set_shader_parameter("center", Vector2(target.global_position.x, target.global_position.z))
		m.set_shader_parameter("player_pos", walker)


## Ground rectangles (Rect2 in x/z) where no grass grows: tilled fields etc.
## At most MAX_CLEAR are used; called by views when the sim's areas change.
const MAX_CLEAR := 64

## Each caller (fields, buildings, ...) owns its own list; they are merged.
var _clear_sources: Dictionary = {}

func set_clear_rects(rects: Array, source := "fields") -> void:
	if _material == null:
		return
	_clear_sources[source] = rects.duplicate()
	var all: Array = []
	for key in _clear_sources:
		all.append_array(_clear_sources[key])
	var packed: Array[Vector4] = []
	for r in all:
		if packed.size() >= MAX_CLEAR:
			break
		var rect: Rect2 = r
		packed.append(Vector4(rect.position.x, rect.position.y, rect.end.x, rect.end.y))
	var count := packed.size()
	while packed.size() < MAX_CLEAR:
		packed.append(Vector4.ZERO)
	for m in [_material, _far_material]:
		m.set_shader_parameter("clear_rects", packed)
		m.set_shader_parameter("clear_count", count)


func _apply_static_settings() -> void:
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	custom_aabb = AABB(Vector3(-2000.0, -200.0, -2000.0), Vector3(4000.0, 600.0, 4000.0))
