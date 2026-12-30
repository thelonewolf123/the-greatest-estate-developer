class_name SiteDressing
extends Node3D
## Shared by the places outside the town: puts things on the ground by the list, gives the big
## ones a body, and draws many of a kind near each other in one go.
const CELL := 24.0
## Bodies besides the town's: [half width, height, half depth].
const SOLID := {
	"loading_stage": [2.7, 1.6, 1.2], "coal_heap": [2.2, 1.0, 1.7], "spoil_heap": [3.2, 1.4, 2.6], "ore_cart": [.8, 1.2, .5], "ore_cart_empty": [.8, 1.2, .5],
	"blower": [.7, 2.0, .7], "helmet_rack": [1.2, 1.8, .25], "board_sign": [.9, 2.4, .1], "headframe": [1.5, 6.0, 1.4], "anvil": [.3, .8, .3], "well": [.75, .9, .75], "stone_bench": [.8, .5, .25],
	"totem": [.35, 4.0, .35], "palisade": [2.0, 2.6, .2], "smelter": [.9, 2.2, .9], "war_drum": [.75, 1.6, .7], "cook_fire": [.95, 1.4, .95], "log_seat": [1.3, .5, .24], "iron_weights": [1.1, 1.5, 1.2], "pull_bar": [1.9, 2.4, .25], "tribe_loom": [.9, 1.9, .2],
	"spear_stand": [1.0, 1.5, .2], "hide_rack": [1.9, 2.1, .3], "meat_rack": [1.6, 1.9, .5], "sluice": [2.2, 1.0, .4], "iron_sand": [1.1, .5, .9], "ingots": [.6, .4, .4], "skull_post": [.15, 2.3, .15], "clan_pole": [.12, 3.0, .12],
	"pell": [.16, 1.8, .16], "straw_butt": [1.1, 1.9, .3], "quintain": [.12, 2.0, .12], "tiers": [2.2, .9, .8], "flag_pole": [.36, 3.0, .36], "lift_stones": [1.2, .5, .25],
	"dry_wall": [1.5, 1.15, .26], "hurdle": [1.0, 1.1, .06], "rail_fence": [1.5, 1.1, .08], "field_gate": [1.7, 1.3, .1], "haystack": [1.6, 2.6, 1.6], "scarecrow": [.1, 1.9, .1], "stook": [.4, 1.0, .4], "skeps": [1.3, 1.6, .4], "shrine": [.5, 2.4, .45],
	"cairn": [.7, 1.4, .7], "standing_stone": [.45, 2.2, .26], "brick_hack": [1.9, 1.2, .4], "brick_clamp": [1.5, 1.9, 1.1], "clay_heap": [1.4, .8, 1.1], "moulding_table": [1.0, .9, .4], "log_deck": [2.7, 1.7, 1.3], "saw_stand": [2.2, 2.0, .4], "lean_to": [1.7, 1.2, .5],
	"feast_table": [2.15, 1.0, 1.15], "gym_mirror": [1.2, 2.3, .3], "tribe_pots": [1.7, .8, .35], "rug_ring": [.55, .35, .55],
	"stump": [.28, .44, .28], "rowboat": [.6, .7, 1.8], "net_rack": [2.1, 1.8, .15], "parapet": [2.0, .85, .25], "camp_fire": [.45, .4, .45],
}

var _lists := {}
var _body := StaticBody3D.new()


func _init() -> void:
	add_child(_body)


## One thing standing at (x, z). lift: metres above the ground. lean: 1 tilts it with the slope.
func place(id: String, x: float, z: float, yaw := 0.0, k := 1.0, lift := 0.0, lean := 0.0) -> Transform3D:
	var turn := Basis(Vector3.UP, yaw)
	if lean > 0:
		var up := Vector3(Game.height_at(x - 1, z) - Game.height_at(x + 1, z), 2, Game.height_at(x, z - 1) - Game.height_at(x, z + 1)).normalized()
		up = Vector3.UP.lerp(up, lean).normalized()
		turn = Basis(Quaternion(Vector3.UP, up)) * turn
	var at := Transform3D(turn.scaled(Vector3.ONE * k), Vector3(x, Game.height_at(x, z) + lift, z))
	place_at(id, at)
	return at


func place_at(id: String, at: Transform3D) -> void:
	var key := "%s|%d|%d" % [id, floori(at.origin.x / CELL), floori(at.origin.z / CELL)]
	if not _lists.has(key): _lists[key] = []
	_lists[key].append(at)
	var size: Array = SOLID.get(id, TownDressing.BODY.get(id, []))
	if size.size(): solid(at.orthonormalized() * Transform3D(Basis.IDENTITY, Vector3(0, size[1] * .5, 0)), Vector3(size[0] * 2, size[1], size[2] * 2) * at.basis.get_scale().x)


func solid(at: Transform3D, size: Vector3) -> void:
	var col := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = size
	col.shape = box
	col.transform = at
	_body.add_child(col)


## A list of [id, x, z, yaw, size, lift]; the last three may be left out.
func all(list: Array) -> void:
	for q: Array in list: place(q[0], q[1], q[2], q[3] if q.size() > 3 else 0.0, q[4] if q.size() > 4 else 1.0, q[5] if q.size() > 5 else 0.0)


## Draw everything placed so far. Small things vanish at `near`, big ones at `far`. What is under
## three metres is baked together by the cell, so a yard full of barrels and stools is two draws.
func flush(near := 45.0, far := 95.0) -> void:
	var yards := {}
	for key: String in _lists:
		var id := key.get_slice("|", 0)
		var shape := EstateSkin.mesh(id)
		if shape == null: continue
		var places: Array = _lists[key]
		var big := shape.get_aabb().get_longest_axis_size()
		if big < 3.4 and places.size() < 5:
			var yard := key.trim_prefix(id) + ("|small" if big < 1.0 else "")
			if not yards.has(yard): yards[yard] = []
			for at: Transform3D in places: yards[yard].append([shape, at])
		else: EstateSkin.scatter(self, id, places, near if big < 1.0 else far if big < 5.0 else far * 2.2, big > .9)
	for yard: String in yards:
		var small := yard.ends_with("small")
		var node := MeshInstance3D.new()
		node.mesh = _one(yards[yard])
		node.material_override = EstateSkin.material()
		node.visibility_range_end = (near if small else far * .62) + CELL * .5         # measured from the middle of the cell
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF if small else GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		add_child(node)
	_lists.clear()


## Many meshes [mesh, transform] as one. (SurfaceTool can't carry the baked light along.)
static func _one(list: Array) -> ArrayMesh:
	var points := PackedVector3Array()
	var normals := PackedVector3Array()
	var uvs := PackedVector2Array()
	var colours := PackedColorArray()
	var light := PackedByteArray()
	var index := PackedInt32Array()
	for q: Array in list:
		var at: Transform3D = q[1]
		var from: Array = (q[0] as Mesh).surface_get_arrays(0)
		var first := points.size()
		points.append_array(at * (from[Mesh.ARRAY_VERTEX] as PackedVector3Array))
		normals.append_array(Transform3D(at.basis.orthonormalized(), Vector3.ZERO) * (from[Mesh.ARRAY_NORMAL] as PackedVector3Array))
		uvs.append_array(from[Mesh.ARRAY_TEX_UV])
		colours.append_array(from[Mesh.ARRAY_COLOR])
		light.append_array(from[Mesh.ARRAY_CUSTOM0])
		var its: PackedInt32Array = from[Mesh.ARRAY_INDEX]
		for i in its.size(): its[i] += first
		index.append_array(its)
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_COLOR] = colours
	arrays[Mesh.ARRAY_CUSTOM0] = light
	arrays[Mesh.ARRAY_INDEX] = index
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, Mesh.ARRAY_CUSTOM_RGBA8_UNORM << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT | Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES)
	return mesh


## Baked trees and bushes that would stand in the way.
static func clear(x: float, z: float, r: float, only_big := false) -> void:
	var world: World = Game.world
	for i in world._prop_items.size():
		var item: Array = world._prop_items[i]
		if absf(float(item[1]) - x) > r or absf(float(item[3]) - z) > r or Vector2(float(item[1]) - x, float(item[3]) - z).length() > r: continue
		var id := str(world._prop_models[int(item[0])])
		if only_big and not (id.contains("Tree") or id.contains("Pine") or id.begins_with("Rock")): continue
		world.set_prop_hidden(i, true)


## Painted or burnt lettering. Faces +Z of `at`.
func letter(text: String, at: Transform3D, size: float, colour := Color("#2a1d12"), far := 45.0) -> void:
	var label := Label3D.new()
	label.text = text
	label.font_size = 64
	label.pixel_size = size / 64.0
	label.modulate = colour
	label.outline_size = 0
	label.shaded = false
	label.double_sided = false
	label.line_spacing = -8
	label.visibility_range_end = far
	label.transform = at
	add_child(label)


## Flames, light and smoke over a hearth modelled in the mesh. Kept cheap: no shadow.
func fire(at: Vector3, power := 1.6, reach := 7.0, smoke := true) -> void:
	var lamp := OmniLight3D.new()
	lamp.position = at + Vector3.UP * .8
	lamp.light_color = Color("#ff9a4c")
	lamp.light_energy = power
	lamp.omni_range = reach
	lamp.distance_fade_enabled = true
	lamp.distance_fade_begin = 32
	lamp.distance_fade_length = 10
	add_child(lamp)
	if smoke:
		var p := TownDressing._smoke()
		p.position = at + Vector3.UP * 1.1
		p.amount = 14
		p.visibility_range_end = 90
		add_child(p)


## Tufts and flowers round the feet of things: [x, z, radius, how many].
func weeds(spots: Array, seed_ := 5) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_
	var lists := {}
	for q: Array in spots:
		for i in int(q[3]):
			var a := rng.randf() * TAU
			var r: float = q[2] * rng.randf_range(.75, 1.15)
			var x: float = q[0] + cos(a) * r
			var z: float = q[1] + sin(a) * r
			var id: String = ["wall_grass", "wall_grass", "wall_weeds", "wall_weeds", "wall_flowers"][rng.randi() % 5]
			var key := "%s|%d|%d" % [id, floori(x / CELL), floori(z / CELL)]
			if not lists.has(key): lists[key] = []
			lists[key].append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * rng.randf_range(.7, 1.3)), Vector3(x, Game.height_at(x, z) - .02, z)))
	for key: String in lists: Plants.scatter(self, key.get_slice("|", 0), lists[key], 42.0)
