class_name Plants
extends Node3D
## Everything green, and the boulders. The valley holds some 25,000 plants; only those
## near the eye are real meshes. World hands over the baked list once (fill); this node
## keeps the near and middle meshes topped up as the eye moves, and stands a picture in
## for every tree further off. The static functions let houses and yards plant things too.

const MESHES := "res://assets/models/plants/"
const SHEETS := "res://assets/textures/plants/"
const CELL := 24.0
const FAR_CELL := 128.0
const SHADE := 62.0                   ## only plants this near throw shadows, and with the lighter mesh
const STEP := 5.0                     ## metres the eye may move before the lists are redone
const FADE := 3.5

## kind: [near mesh until, middle mesh until (0 = none), throws a shadow]
const RANGES := {
	"tree": [27.0, 86.0, true],
	"giant": [60.0, 190.0, true],
	"bush": [20.0, 70.0, true],
	"low": [16.0, 46.0, false],
	"tiny": [26.0, 0.0, false],
	"rock": [30.0, 250.0, true],
}
const TREES := ["CommonTree_1", "CommonTree_2", "CommonTree_3", "CommonTree_4", "CommonTree_5", "Pine_1", "Pine_2", "Pine_3", "Pine_4", "Pine_5", "DeadTree_1", "DeadTree_2", "TwistedTree_1", "TwistedTree_2", "TwistedTree_3"]
## Side of the square, in the tree's own metres, that its far picture covers.
const PORTRAIT := [9.0, 9.0, 10.6, 10.4, 9.0, 8.2, 8.4, 9.2, 10.8, 10.2, 10.4, 12.6, 17.0, 18.8, 16.6]

static var _sheet: Texture2D
static var _far_sheet: Texture2D
static var _materials := {}
static var _meshes := {}

var _names: Array = []
var _items: Array = []
var _hidden := PackedByteArray()
var _spots: Array[Transform3D] = []
var _class_of := PackedStringArray()           ## per model
var _cells := {}                               ## class -> { Vector2i -> PackedInt32Array of prop ids }
var _live := {}                                ## class -> { model -> [near, middle, shadow-only] MultiMeshInstance3D or null }
var _far := {}                                 ## prop id -> [MultiMesh, slot]
var _last := {}                                ## class -> eye position of the last refill
var _scale := 1.0
var _turn := 0


static func kind_of(model: String) -> String:
	if model.begins_with("TwistedTree"): return "giant"
	if model.contains("Tree") or model.contains("Pine"): return "tree"
	if model.begins_with("Rock"): return "rock"
	if model.begins_with("Bush") or model == "Plant_1_Big": return "bush"
	if model.begins_with("Mushroom") or model.begins_with("Pebble"): return "tiny"
	return "low"


# --- pictures and meshes ---------------------------------------------------------

static func _load_sheet(id: String) -> Texture2D:
	if not ResourceLoader.exists(SHEETS + id + ".res"): return null
	var im: Image = load(SHEETS + id + ".res")
	if im.is_compressed() and not EstateStack._reads(im.get_format()): im.decompress()
	return ImageTexture.create_from_image(im)


static var _clouds: Texture2D

## Four soft tileable noises that tint the land and the grass alike.
static func clouds() -> Texture2D:
	if _clouds == null: _clouds = _load_sheet("clouds")
	return _clouds


static func mesh(id: String) -> Mesh:
	if not _meshes.has(id):
		_meshes[id] = load(MESHES + id + ".res") if ResourceLoader.exists(MESHES + id + ".res") else null
	return _meshes[id]


## The one plant material. reach fades it in and out by distance; dye colours pale petals.
static func material(reach := Vector4(-2, -1, 1e5, 1e5 + 1), dye := Color.WHITE) -> ShaderMaterial:
	var key := [reach, dye]
	if not _materials.has(key):
		if _sheet == null: _sheet = _load_sheet("leaves")
		var m := ShaderMaterial.new()
		m.shader = preload("res://assets/shaders/leaves.gdshader")
		EstateSkin.dress(m)
		m.set_shader_parameter("leaves", _sheet)
		m.set_shader_parameter("reach", reach)
		m.set_shader_parameter("blossom", dye)
		_materials[key] = m
	return _materials[key]


# --- for houses, yards and scenes --------------------------------------------------

## One plant. id: any mesh in assets/models/plants (see asset-src/realism/plants.py).
static func put(root: Node3D, id: String, at: Transform3D, far := 60.0, shadow := false) -> MeshInstance3D:
	var shape := mesh(id)
	if shape == null: return null
	var node := MeshInstance3D.new()
	node.mesh = shape
	node.material_override = material()
	node.transform = at
	node.visibility_range_end = far
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(node)
	return node


## A whole tree at every distance: near mesh, lighter mesh, then none past `far`.
static func tree(root: Node3D, id: String, at: Transform3D, far := 260.0) -> Node3D:
	var holder := Node3D.new()
	holder.transform = at
	root.add_child(holder)
	var a := put(holder, id, Transform3D.IDENTITY, 40.0, true)
	var b := put(holder, id + "_b", Transform3D.IDENTITY, far, true)
	if b: b.visibility_range_begin = 40.0
	elif a: a.visibility_range_end = far
	return holder


## Many of one plant in one draw. places are Transform3D in root's space.
static func scatter(root: Node3D, id: String, places: Array, far := 45.0, shadow := false) -> MultiMeshInstance3D:
	var shape := mesh(id)
	if shape == null or places.is_empty(): return null
	var node := _bunch(shape, material(), places.size(), shadow)
	for i in places.size(): node.multimesh.set_instance_transform(i, places[i])
	node.multimesh.visible_instance_count = -1
	node.set_meta("places", places)
	node.visibility_range_end = far
	root.add_child(node)
	return node


## Weeds and grass along the foot of a wall, from a to b in root's space. out points away
## from the wall. thick 1 is a neglected yard, .3 a kept one. Returns the places used.
static func skirt(root: Node3D, a: Vector3, b: Vector3, out: Vector3, thick := .7, seed_ := 1, far := 42.0) -> void:
	var r := RandomNumberGenerator.new()
	r.seed = seed_
	var sets := {"wall_grass": [], "wall_weeds": [], "wall_flowers": [], "Plant_7_Big": []}
	var n := int(a.distance_to(b) * 2.6 * thick) + 1
	for i in n:
		var p := a.lerp(b, r.randf()) + out.normalized() * absf(r.randfn(.06, .11))
		var roll := r.randf()
		var id := "wall_grass" if roll < .62 else "wall_weeds" if roll < .86 else "wall_flowers" if roll < .94 else "Plant_7_Big"
		sets[id].append(Transform3D(Basis(Vector3.UP, r.randf() * TAU).scaled(Vector3.ONE * r.randf_range(.55, 1.1) * (.55 if id == "Plant_7_Big" else 1.0)), p))
	for id in sets: scatter(root, id, sets[id], far)


## Ivy on a wall. foot: the point at the foot of the wall; out: the way the wall faces;
## the climber covers about width x height metres.
static func climb(root: Node3D, foot: Vector3, out: Vector3, width := 2.0, height := 3.0, seed_ := 1, far := 70.0) -> void:
	var r := RandomNumberGenerator.new()
	r.seed = seed_
	var turn := Basis(Vector3.UP, atan2(out.x, out.z))
	var sets := {"ivy_small": [], "ivy_tall": [], "ivy_wide": []}
	var x := -width * .5
	while x < width * .5:
		var id := "ivy_wide" if width - (x + width * .5) > 3.0 and height < 3.4 else "ivy_tall" if height > 2.4 else "ivy_small"
		var size: Vector2 = {"ivy_small": Vector2(1.5, 1.7), "ivy_tall": Vector2(1.8, 3.6), "ivy_wide": Vector2(3.6, 2.6)}[id]
		var k := height / size.y * r.randf_range(.72, 1.04)
		sets[id].append(Transform3D(turn.scaled_local(Vector3(clampf(k, .7, 1.3), k, 1)), foot + turn.x * (x + size.x * .5 * clampf(k, .7, 1.3))))
		x += size.x * clampf(k, .7, 1.3) * .82
	for id in sets: scatter(root, id, sets[id], far, false)


static func _bunch(shape: Mesh, m: Material, count: int, shadow: bool) -> MultiMeshInstance3D:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = shape
	mm.instance_count = count
	mm.visible_instance_count = 0
	var node := MultiMeshInstance3D.new()
	node.multimesh = mm
	node.material_override = m
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	return node


# --- the valley ----------------------------------------------------------------------

## items: [model, x, y, z, turn, scale], kept in order, so an index is a plant's name for life.
func fill(models: Array, items: Array, skip: Callable) -> void:
	_names = models
	_items = items
	_hidden.resize(items.size())
	_spots.resize(items.size())
	for m in models: _class_of.append(kind_of(m))
	for c in RANGES:
		_cells[c] = {}
		_live[c] = {}
	var far_cells := {}
	for i in items.size():
		var it: Array = items[i]
		if it.size() < 6 or skip.call(float(it[1]), float(it[3])):
			_hidden[i] = 2
			continue
		var m := int(it[0])
		var p := Vector3(it[1], it[2], it[3])
		_spots[i] = Transform3D(Basis(Vector3.UP, float(it[4])).scaled(Vector3.ONE * float(it[5])), p)
		var cells: Dictionary = _cells[_class_of[m]]
		var key := Vector2i(floori(p.x / CELL), floori(p.z / CELL))
		if not cells.has(key): cells[key] = PackedInt32Array()
		cells[key].append(i)
		if TREES.has(models[m]):
			key = Vector2i(floori(p.x / FAR_CELL), floori(p.z / FAR_CELL))
			if not far_cells.has(key): far_cells[key] = []
			far_cells[key].append(i)
	_stand_pictures(far_cells)


func set_scale_of_view(k: float) -> void:
	_scale = clampf(k, .45, 1.5)
	for node in get_children():
		if node.has_meta("far"): node.visibility_range_end = 900.0 * _scale
	for c in _live:
		for m in _live[c]:
			for node in _live[c][m]:
				if node: node.queue_free()
		_live[c].clear()
	_last.clear()


func hide_plant(i: int, away: bool) -> void:
	if i < 0 or i >= _hidden.size() or _hidden[i] == 2: return
	if (_hidden[i] == 1) == away: return
	_hidden[i] = 1 if away else 0
	if _far.has(i):
		var slot: Array = _far[i]
		(slot[0] as MultiMesh).set_instance_transform(slot[1], Transform3D(Basis().scaled(Vector3.ZERO), _spots[i].origin) if away else _spots[i])
	_last.erase(_class_of[int(_items[i][0])])


func _stand_pictures(cells: Dictionary) -> void:
	if _far_sheet == null: _far_sheet = _load_sheet("far_trees")
	if _far_sheet == null: return
	var quad := ArrayMesh.new()
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = PackedVector3Array([Vector3(-.5, 0, 0), Vector3(.5, 0, 0), Vector3(.5, 1, 0), Vector3(-.5, 1, 0)])
	arrays[Mesh.ARRAY_NORMAL] = PackedVector3Array([Vector3.BACK, Vector3.BACK, Vector3.BACK, Vector3.BACK])
	arrays[Mesh.ARRAY_TEX_UV] = PackedVector2Array([Vector2(0, 1), Vector2(1, 1), Vector2(1, 0), Vector2(0, 0)])
	arrays[Mesh.ARRAY_INDEX] = PackedInt32Array([0, 2, 1, 0, 3, 2])
	quad.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	for giant in [false, true]:
		var mat := ShaderMaterial.new()
		mat.shader = preload("res://assets/shaders/far_trees.gdshader")
		mat.set_shader_parameter("pictures", _far_sheet)
		var edge: float = RANGES["giant" if giant else "tree"][1]
		mat.set_shader_parameter("near_edge", Vector2(edge - FADE * 1.6, edge))
		for key in cells:
			var list: Array = cells[key].filter(func(i: int) -> bool: return (_class_of[int(_items[i][0])] == "giant") == giant)
			if list.is_empty(): continue
			var mm := MultiMesh.new()
			mm.transform_format = MultiMesh.TRANSFORM_3D
			mm.use_custom_data = true
			mm.mesh = quad
			mm.instance_count = list.size()
			var box := AABB()
			for k in list.size():
				var i: int = list[k]
				var t: int = TREES.find(_names[int(_items[i][0])])
				mm.set_instance_transform(k, _spots[i])
				mm.set_instance_custom_data(k, Color(t, PORTRAIT[t], 0, 0))
				_far[i] = [mm, k]
				var s: float = PORTRAIT[t] * float(_items[i][5])
				var b := AABB(_spots[i].origin - Vector3(s * .5, 1, s * .5), Vector3(s, s + 1, s))
				box = b if k == 0 else box.merge(b)
			mm.custom_aabb = box
			var node := MultiMeshInstance3D.new()
			node.multimesh = mm
			node.material_override = mat
			node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			node.visibility_range_end = 900.0 * _scale
			node.set_meta("far", true)
			add_child(node)


func _process(_delta: float) -> void:
	var cam := get_viewport().get_camera_3d()
	if cam == null or _items.is_empty(): return
	var eye := cam.global_position
	# One class a frame at most, so a refill never shows as a hitch; a jump does them all.
	var names := RANGES.keys()
	for n in names.size():
		var c: String = names[(_turn + n) % names.size()]
		var fresh: bool = not _last.has(c) or eye.distance_to(_last[c]) > 40.0
		if fresh or eye.distance_to(_last[c]) > STEP:
			_last[c] = eye
			_refill(c, eye)
			if not fresh:
				_turn = (_turn + n + 1) % names.size()
				return


func _refill(c: String, eye: Vector3) -> void:
	var near: float = RANGES[c][0] * _scale
	var mid: float = RANGES[c][1] * (_scale if c not in ["tree", "giant"] else 1.0)
	var edge := maxf(near, mid) + STEP + FADE
	var cells: Dictionary = _cells[c]
	var lists := {}
	var span := ceili(edge / CELL)
	var ex := floori(eye.x / CELL)
	var ez := floori(eye.z / CELL)
	var near2 := pow(near + STEP + FADE, 2)
	var mid2 := pow(edge, 2)
	var back2 := pow(maxf(near - STEP - FADE, 0), 2)
	var shade2 := pow(SHADE * minf(_scale, 1.0) * (2.5 if c == "giant" else 1.0), 2) if RANGES[c][2] else 0.0
	for cz in range(ez - span, ez + span + 1):
		for cx in range(ex - span, ex + span + 1):
			var ids = cells.get(Vector2i(cx, cz))
			if ids == null: continue
			for i: int in ids:
				if _hidden[i]: continue
				var d := _spots[i].origin.distance_squared_to(eye)
				if d > mid2 and d > near2: continue
				var m := int(_items[i][0])
				if not lists.has(m): lists[m] = [[], [], []]
				if d < near2: lists[m][0].append(i)
				if mid > 0 and d > back2 and d < mid2: lists[m][1].append(i)
				if d < shade2: lists[m][2].append(i)
	var live: Dictionary = _live[c]
	for m in live:
		if not lists.has(m): lists[m] = [[], [], []]
	for m in lists:
		if not live.has(m): live[m] = [null, null, null]
		for lod in 3:
			var list: Array = lists[m][lod]
			var node: MultiMeshInstance3D = live[m][lod]
			if list.is_empty():
				if node: node.visible = false
				continue
			if node == null or node.multimesh.instance_count < list.size():
				if node: node.queue_free()
				var shape := mesh(String(_names[m]) + ("_b" if lod else ""))
				if shape == null: continue
				var reach := Vector4(-2, -1, near, near + FADE) if lod == 0 else Vector4(near, near + FADE, mid - FADE, mid)
				if mid <= 0: reach = Vector4(-2, -1, near - FADE, near)
				node = _bunch(shape, material(reach) if lod < 2 else material(), int(list.size() * 1.4) + 8, false)
				if lod == 2: node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
				add_child(node)
				live[m][lod] = node
			var buf := PackedFloat32Array()
			buf.resize(node.multimesh.instance_count * 12)
			var box := AABB(_spots[list[0]].origin, Vector3.ZERO)
			for k in list.size():
				var t := _spots[list[k]]
				var o := k * 12
				var b := t.basis
				buf[o] = b.x.x; buf[o + 1] = b.y.x; buf[o + 2] = b.z.x; buf[o + 3] = t.origin.x
				buf[o + 4] = b.x.y; buf[o + 5] = b.y.y; buf[o + 6] = b.z.y; buf[o + 7] = t.origin.y
				buf[o + 8] = b.x.z; buf[o + 9] = b.y.z; buf[o + 10] = b.z.z; buf[o + 11] = t.origin.z
				box = box.expand(t.origin)
			node.multimesh.buffer = buf
			node.multimesh.visible_instance_count = list.size()
			node.custom_aabb = box.grow(24.0 if c == "giant" else 12.0 if c == "tree" else 5.0)
			node.visible = true
