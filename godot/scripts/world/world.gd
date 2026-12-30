class_name World
extends Node3D
## Builds the entire outdoor world at runtime from the baked files in
## res://data/world/: chunked terrain, water, scattered props, lighting and
## border walls. Heights are exposed through height_at() for gameplay queries.

const CHUNK := 60                ## terrain chunk edge in samples (edge rows shared)
const COLLISION_CELL := 100.0    ## prop collision bucket size in world units
const WATER_SIZE := 1200.0
const BORDER_INSET := 5.0

var meta := {}
var places: Dictionary = {}
var heights := PackedFloat32Array()
var biome_data := PackedByteArray()
var size: int = 601
var half: float = 600.0
var step: float = 2.0
var water_level: float = -1.2
var water_material: ShaderMaterial

var _prop_count := 0
var plants: Plants = null

## Parsed props.json payload, kept so individual props can be queried at runtime.
var _prop_models: Array = []
var _prop_items: Array = []
var _prop_shapes: Dictionary = {}      ## prop index -> CollisionShape3D
var _hidden_props: Dictionary = {}

## What each byte in biome.bin means to the ground shader: weights for
## [forest floor, bare soil, trodden path, sand, rock, snow]; nothing set is meadow.
const COVER := [
	[0, 0, 0, 1, 0, 0],      # 0 river bed
	[0, 0, 0, 1, 0, 0],      # 1 sand
	[0, 0, 0, 0, 0, 0],      # 2 grass
	[1, 0, 0, 0, 0, 0],      # 3 forest
	[0, 0, 0, 0, 1, 0],      # 4 rock
	[0, 0, 0, 0, 0, 1],      # 5 snow
	[0, 1, 0, 0, 0, 0],      # 6 soil: dry, bare earth (the valley, under buildings)
	[0, 0, 1, 0, 0, 0],      # 7 path: packed, trodden earth
]
## Under the coal mine's hill the ground isn't drawn: galleries and the ants' halls are there.
const UNDERGROUND: Array[Rect2] = [Rect2(262, -80, 108, 16), Rect2(300, -88, 70, 32)]
const BIOME_SOIL := 6
const BIOME_PATH := 7

## Circles (x, z, radius) where baked props are not placed: village clearings.
var _clearings: Array[Vector3] = []


func _ready() -> void:
	_load_data()
	_apply_villages()
	Game.world = self
	_build_terrain()
	_build_water()
	_build_props()
	_build_lighting()
	_build_border()
	print("World built: %d props" % _prop_count)


# --- data --------------------------------------------------------------------

func _load_data() -> void:
	var parsed = JSON.parse_string(FileAccess.get_file_as_string(Data.world_dir() + "meta.json"))
	if typeof(parsed) == TYPE_DICTIONARY:
		meta = parsed
	half = float(meta.get("half", 600))
	step = float(meta.get("step", 2))
	size = int(meta.get("size", 601))
	water_level = float(meta.get("water", -1.2))
	places = meta.get("places", {})
	heights = FileAccess.get_file_as_bytes(Data.world_dir() + "height.bin").to_float32_array()
	biome_data = FileAccess.get_file_as_bytes(Data.world_dir() + "biome.bin")


func _h(i: int, j: int) -> float:
	i = clampi(i, 0, size - 1)
	j = clampi(j, 0, size - 1)
	return heights[j * size + i]


## Bilinear sample of the height grid, clamped to the edge of the map.
func height_at(x: float, z: float) -> float:
	if heights.is_empty():
		return 0.0
	var fx := clampf((x + half) / step, 0.0, float(size - 1))
	var fz := clampf((z + half) / step, 0.0, float(size - 1))
	var ix := int(fx)
	var iz := int(fz)
	var tx := fx - float(ix)
	var tz := fz - float(iz)
	var h00 := _h(ix, iz)
	var h10 := _h(ix + 1, iz)
	var h01 := _h(ix, iz + 1)
	var h11 := _h(ix + 1, iz + 1)
	var top := lerpf(h00, h10, tx)
	var bottom := lerpf(h01, h11, tx)
	return lerpf(top, bottom, tz)


## Smooth normal from neighbouring grid heights (central differences), so the
## normals match across chunk borders.
func _normal(i: int, j: int) -> Vector3:
	var dx := (_h(i + 1, j) - _h(i - 1, j)) / (2.0 * step)
	var dz := (_h(i, j + 1) - _h(i, j - 1)) / (2.0 * step)
	return Vector3(-dx, 1.0, -dz).normalized()


func _biome(i: int, j: int) -> int:
	i = clampi(i, 0, size - 1)
	j = clampi(j, 0, size - 1)
	var idx := j * size + i
	if idx < 0 or idx >= biome_data.size():
		return 2
	return biome_data[idx]


# --- terrain -----------------------------------------------------------------

var _chunks: Array[MeshInstance3D] = []


func _build_terrain() -> void:
	var root := Node3D.new()
	root.name = "Terrain"
	add_child(root)

	var mat := ShaderMaterial.new()
	mat.shader = preload("res://assets/shaders/ground.gdshader")
	EstateSkin.dress(mat)
	mat.set_shader_parameter("clouds_", Plants.clouds())
	mat.set_shader_parameter("height_map", height_map())
	mat.set_shader_parameter("half_size", half)
	mat.set_shader_parameter("grid_step", step)
	mat.set_shader_parameter("grid_size", float(size))
	mat.set_shader_parameter("tide", water_level)
	mat.set_shader_parameter("town_sky", EstateSkin.town_sky())
	mat.set_shader_parameter("roads", roads())
	ground_material = mat
	_lay_cover()

	var chunks := int(ceil(float(size - 1) / float(CHUNK)))
	for cz in chunks:
		for cx in chunks:
			var i0 := cx * CHUNK
			var j0 := cz * CHUNK
			var i1 := mini(i0 + CHUNK, size - 1)
			var j1 := mini(j0 + CHUNK, size - 1)
			var mi := MeshInstance3D.new()
			mi.name = "Chunk_%d_%d" % [cx, cz]
			mi.mesh = _build_chunk(i0, j0, i1, j1)
			mi.material_override = mat
			mi.set_meta("cells", Rect2i(i0, j0, i1 - i0, j1 - j0))
			_chunks.append(mi)
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF  # terrain only receives
			mi.visibility_range_end = 1000.0
			root.add_child(mi)

	_build_terrain_collision()


func _build_chunk(i0: int, j0: int, i1: int, j1: int) -> ArrayMesh:
	var cols := i1 - i0 + 1
	var rows := j1 - j0 + 1
	var verts := PackedVector3Array()
	var norms := PackedVector3Array()
	var cover := PackedColorArray()
	var more := PackedByteArray()
	verts.resize(cols * rows)
	norms.resize(cols * rows)
	cover.resize(cols * rows)
	more.resize(cols * rows * 4)
	var k := 0
	for j in range(j0, j1 + 1):
		for i in range(i0, i1 + 1):
			verts[k] = Vector3(-half + i * step, _h(i, j), -half + j * step)
			norms[k] = _normal(i, j)
			var c := (j * size + i) * 4
			cover[k] = Color8(_soft[0][c], _soft[0][c + 1], _soft[0][c + 2], _soft[0][c + 3])
			more[k * 4] = _soft[1][c]
			more[k * 4 + 1] = _soft[1][c + 1]
			k += 1
	var index := PackedInt32Array()
	index.resize((cols - 1) * (rows - 1) * 6)
	k = 0
	for j in rows - 1:
		for i in cols - 1:
			var a := j * cols + i
			var cell := Rect2(verts[a].x, verts[a].z, step, step)
			if cell.position.x >= 262 and (UNDERGROUND[0].encloses(cell) or UNDERGROUND[1].encloses(cell)): continue
			index[k] = a; index[k + 1] = a + 1; index[k + 2] = a + cols
			index[k + 3] = a + 1; index[k + 4] = a + cols + 1; index[k + 5] = a + cols
			k += 6
	index.resize(k)
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = norms
	arrays[Mesh.ARRAY_COLOR] = cover
	arrays[Mesh.ARRAY_CUSTOM0] = more
	arrays[Mesh.ARRAY_INDEX] = index
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, Mesh.ARRAY_CUSTOM_RGBA8_UNORM << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT)
	return mesh


## How far each spot is from the middle of a country road (asset-src/realism/roads.py).
static func roads() -> Texture2D:
	return load("res://assets/textures/estate/roads.png")


## What lies under the country roads: the shader draws those itself, by distance.
var _under := {}                                  ## grid index -> biome
var _soft: Array[PackedByteArray] = []            ## COVER for every corner, a little blurred


func _lay_cover() -> void:
	if _under.is_empty():
		var picture := roads().get_image()
		if picture.is_compressed(): picture.decompress()
		picture.convert(Image.FORMAT_L8)
		var away := picture.get_data()
		var wide := picture.get_width()
		for idx in biome_data.size():
			if biome_data[idx] != BIOME_PATH: continue
			var i := idx % size
			var j := floori(float(idx) / size)
			if away[mini(j * 2, wide - 1) * wide + mini(i * 2, wide - 1)] > 190: continue
			var found := 2
			for r in range(1, 6):
				for q: Vector2i in [Vector2i(r, 0), Vector2i(0, r), Vector2i(-r, 0), Vector2i(0, -r), Vector2i(r, r), Vector2i(-r, r), Vector2i(-r, -r), Vector2i(r, -r)]:
					var b := _biome(i + q.x, j + q.y)
					if b != BIOME_PATH:
						found = b
						break
				if found != 2 or r == 5: break
			_under[idx] = found
	var word := [PackedInt32Array(), PackedInt32Array()]
	for c: Array in COVER:
		word[0].append(c[0] * 255 | c[1] * 255 << 8 | c[2] * 255 << 16 | c[3] * 255 << 24)
		word[1].append(c[4] * 255 | c[5] * 255 << 8)
	_soft.clear()
	for half_ in 2:
		var raw := PackedInt32Array()
		raw.resize(size * size)
		var words: PackedInt32Array = word[half_]
		for idx in raw.size(): raw[idx] = words[mini(biome_data[idx], 7)]
		for idx: int in _under: raw[idx] = words[_under[idx]]
		# Shrunk and grown again: borders of two-metre steps become soft lines.
		var image := Image.create_from_data(size, size, false, Image.FORMAT_RGBA8, raw.to_byte_array())
		image.resize(size / 2, size / 2, Image.INTERPOLATE_BILINEAR)
		image.resize(size, size, Image.INTERPOLATE_CUBIC)
		_soft.append(image.get_data())


## Ground height (red) and how thickly grass stands (green), one texel a grid corner.
## The ground and the grass both read it, so they always agree.
var ground_material: ShaderMaterial
var _height_map: ImageTexture

## Corners under floors and streets, where nothing sprouts.
var _paved := PackedByteArray()

func _pave() -> void:
	_paved.resize(size * size)
	for house in meta.get("buildings", []):
		var turned: bool = house.size() > 5 and int(house[5]) % 2 != 0
		_pave_rect(house[1], house[2], house[4 if turned else 3], house[3 if turned else 4], 1.6)
	for street in meta.get("streets", []): _pave_rect(street[0], street[1], street[2], street[3], 1.0)
	for f: Array in LandDressing.FIELDS: _pave_rect(f[0], f[1], f[2], f[3], .4)
	for r in UNDERGROUND: _pave_rect(r.get_center().x, r.get_center().y, r.size.x, r.size.y, 4.0)


func _pave_rect(x: float, z: float, w: float, d: float, grow: float) -> void:
	for j in range(maxi(0, floori((z - d * .5 - grow + half) / step)), mini(size - 1, ceili((z + d * .5 + grow + half) / step)) + 1):
		for i in range(maxi(0, floori((x - w * .5 - grow + half) / step)), mini(size - 1, ceili((x + w * .5 + grow + half) / step)) + 1):
			_paved[j * size + i] = 1


func height_map() -> ImageTexture:
	var data := PackedByteArray()
	data.resize(size * size * 4)
	var cut := water_level + 1.2
	if _paved.is_empty(): _pave()
	for k in size * size:
		var h := heights[k]
		data.encode_half(k * 4, h)
		var b := biome_data[k]
		if b == BIOME_PATH: b = _under.get(k, b)
		data.encode_half(k * 4 + 2, (1.0 if b == 2 else .62 if b == 3 else .10 if b == 6 else 0.0) if h >= cut and _paved[k] == 0 else 0.0)
	var image := Image.create_from_data(size, size, false, Image.FORMAT_RGH, data)
	if _height_map == null: _height_map = ImageTexture.create_from_image(image)
	else: _height_map.update(image)
	return _height_map


func _build_terrain_collision() -> void:
	var body := StaticBody3D.new()
	body.name = "TerrainBody"
	body.collision_layer = 1
	body.collision_mask = 0

	var hm := HeightMapShape3D.new()
	hm.map_width = size
	hm.map_depth = size
	hm.map_data = heights

	var shape := CollisionShape3D.new()
	shape.name = "TerrainShape"
	shape.shape = hm
	# HeightMapShape3D is centred on its origin and covers (N-1) cells.
	shape.scale = Vector3(step, 1.0, step)
	body.add_child(shape)
	add_child(body)


# --- water -------------------------------------------------------------------

func _build_water() -> void:
	var plane := PlaneMesh.new()
	plane.size = Vector2(WATER_SIZE, WATER_SIZE)

	water_material = ShaderMaterial.new()
	water_material.shader = preload("res://assets/shaders/water.gdshader")
	water_material.set_shader_parameter("ripples", preload("res://assets/waternormals.jpg"))
	dress_sky(water_material)

	var mi := MeshInstance3D.new()
	mi.name = "Water"
	mi.mesh = plane
	mi.material_override = water_material
	mi.position = Vector3(0.0, water_level, 0.0)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)


# --- props -------------------------------------------------------------------

## The space the solid props have always taken up, so nobody's way changes with the looks.
const BOUNDS := {
	"CommonTree_1": [-2.19, -.24, -2.22, 4.31, 7.26, 4.58], "CommonTree_2": [-2.22, -.24, -1.85, 4.46, 7.64, 4.28], "CommonTree_3": [-1.99, -.24, -2.06, 4.06, 9.43, 4.24],
	"CommonTree_4": [-1.8, -.24, -2.08, 3.83, 9.44, 3.76], "CommonTree_5": [-1.91, -.24, -2.16, 3.67, 7.01, 4.22], "DeadTree_1": [-2.59, -.34, -2.9, 6.15, 9.5, 5.75], "DeadTree_2": [-2.33, -.34, -2.52, 6.73, 11.49, 6.38],
	"Pine_1": [-2.45, -.24, -2.48, 4.94, 7.32, 4.54], "Pine_2": [-2.89, -.24, -2.69, 5.73, 7.38, 5.22], "Pine_3": [-2.11, -.24, -2.29, 3.61, 7.39, 4.0], "Pine_4": [-2.87, -.24, -2.95, 5.8, 10.24, 5.37], "Pine_5": [-2.99, -.24, -3.78, 6.42, 8.72, 6.22],
	"TwistedTree_1": [-2.17, -.2, -6.73, 13.52, 16.73, 11.55], "TwistedTree_2": [-6.62, -.2, -5.54, 10.56, 18.95, 9.2], "TwistedTree_3": [-4.49, -.2, -6.52, 11.36, 16.07, 11.51],
	"Rock_Medium_1": [-1.73, -.27, -1.15, 3.23, 2.26, 2.99], "Rock_Medium_2": [-1.71, -.05, -1.16, 3.05, 1.9, 2.48], "Rock_Medium_3": [-1.82, -.32, -.89, 3.42, 2.32, 3.48],
}

func _build_props() -> void:
	var data = JSON.parse_string(FileAccess.get_file_as_bytes(Data.world_dir() + "props.json").get_string_from_utf8())
	if typeof(data) != TYPE_DICTIONARY:
		return
	_prop_models = data.get("models", [])
	_prop_items = data.get("items", [])
	_hidden_props.clear()
	_prop_shapes.clear()
	plants = Plants.new()
	plants.name = "Props"
	add_child(plants)
	plants.fill(_prop_models, _prop_items, _in_clearing)
	var collision_root := Node3D.new()
	collision_root.name = "PropCollision"
	add_child(collision_root)
	var cells := {}
	var solid: Array = data.get("solid", [])
	for idx in _prop_items.size():
		var item: Array = _prop_items[idx]
		if item.size() < 6 or _in_clearing(float(item[1]), float(item[3])): continue
		_prop_count += 1
		var id := String(_prop_models[int(item[0])])
		if solid.has(id) and BOUNDS.has(id): _add_prop_collision(id, idx, item, collision_root, cells)


func set_draw_distance(distance: float) -> void:
	if plants: plants.set_scale_of_view(distance / 700.0)


func _is_tree(model_name: String) -> bool:
	return model_name.contains("Tree") or model_name.contains("Pine")


func _add_prop_collision(model_name: String, idx: int, item: Array, root: Node3D, cells: Dictionary) -> void:
	var box: Array = BOUNDS[model_name]
	var bounds := AABB(Vector3(box[0], box[1], box[2]), Vector3(box[3], box[4], box[5]))
	var pos := Vector3(float(item[1]), float(item[2]), float(item[3]))
	var s := float(item[5])
	var basis := Basis(Vector3.UP, float(item[4]))
	var node := CollisionShape3D.new()
	if _is_tree(model_name):
		var cyl := CylinderShape3D.new()
		cyl.radius = clampf(0.12 * maxf(bounds.size.x, bounds.size.z), 0.25, 0.8) * s
		cyl.height = bounds.size.y * 0.6 * s
		node.shape = cyl
		node.transform = Transform3D(basis, pos + Vector3(0.0, cyl.height * 0.5, 0.0))
	else:
		var shape := BoxShape3D.new()
		shape.size = bounds.size * 0.85 * s
		node.shape = shape
		node.transform = Transform3D(basis, pos + basis * (bounds.get_center() * s))
	var key := Vector2i(floori(pos.x / COLLISION_CELL), floori(pos.z / COLLISION_CELL))
	var body: StaticBody3D = cells.get(key)
	if body == null:
		body = StaticBody3D.new()
		body.name = "Props_%d_%d" % [key.x, key.y]
		body.collision_layer = 1
		body.collision_mask = 0
		root.add_child(body)
		cells[key] = body
	body.add_child(node)
	_prop_shapes[idx] = node


# --- prop visibility ---------------------------------------------------------

## Hide or restore a single baked prop without rebuilding the world: it is no longer
## drawn at any distance, and its collision shape is switched off.
func set_prop_hidden(index: int, hidden: bool) -> void:
	if plants == null or index < 0 or index >= _prop_items.size() or _hidden_props.has(index) == hidden: return
	plants.hide_plant(index, hidden)
	if _prop_shapes.has(index): (_prop_shapes[index] as CollisionShape3D).disabled = hidden
	if hidden: _hidden_props[index] = true
	else: _hidden_props.erase(index)


func is_prop_hidden(index: int) -> bool:
	return _hidden_props.has(index)


## Metadata of a baked prop by its index (position in props.json "items").
func prop_info(index: int) -> Dictionary:
	if index < 0 or index >= _prop_items.size():
		return {}
	var item = _prop_items[index]
	if typeof(item) != TYPE_ARRAY or item.size() < 6:
		return {}
	var m := int(item[0])
	var model_name := ""
	if m >= 0 and m < _prop_models.size():
		model_name = String(_prop_models[m])
	return {
		"model": model_name,
		"pos": Vector3(float(item[1]), float(item[2]), float(item[3])),
		"rot": float(item[4]),
		"scale": float(item[5]),
	}


# --- lighting ----------------------------------------------------------------

func _build_lighting() -> void:
	var sun := DirectionalLight3D.new()
	sun.name = "Sun"
	sun.rotation_degrees = Vector3(-50.0, 35.0, 0.0)
	sun.light_energy = 1.05
	sun.light_color = Color("#fff1d8")
	sun.shadow_enabled = true
	sun.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF      # DayNight turns it every frame
	# Two maps: crisp to about 13 m, soft from there to 95 m. Each one redraws every caster.
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	sun.directional_shadow_max_distance = 95.0
	sun.directional_shadow_split_1 = 0.14
	sun.directional_shadow_blend_splits = true
	sun.directional_shadow_fade_start = 0.8
	sun.shadow_bias = 0.1
	sun.shadow_normal_bias = 3.0
	sun.shadow_blur = 1.0
	add_child(sun)

	var sky_mat := ShaderMaterial.new()
	sky_mat.shader = preload("res://assets/shaders/sky.gdshader")
	dress_sky(sky_mat)
	sky_mat.set_shader_parameter("milky_way", preload("res://assets/sky/milky_way.webp"))
	RenderingServer.global_shader_parameter_set("sky_small", DayNight.pictures()[1])

	var sky := Sky.new()
	sky.sky_material = sky_mat
	# Only leftovers with Godot's own materials read this copy, so keep it tiny.
	sky.radiance_size = Sky.RADIANCE_SIZE_32
	sky.process_mode = Sky.PROCESS_MODE_INCREMENTAL

	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("#c1cee6")
	env.ambient_light_energy = 1.0
	env.tonemap_mode = Environment.TONE_MAPPER_LINEAR      # the film curve is in estate_light.gdshaderinc
	env.tonemap_exposure = 1.0
	env.fog_enabled = true
	env.fog_light_color = Color("#cfe3f0")
	env.fog_density = 0.0012
	env.fog_sky_affect = 0.0

	var world_env := WorldEnvironment.new()
	world_env.name = "WorldEnvironment"
	world_env.environment = env
	add_child(world_env)


## The sky's pictures, for the sky and for water that mirrors it.
static func dress_sky(m: ShaderMaterial) -> void:
	m.set_shader_parameter("clouds_sun", preload("res://assets/sky/clouds_sun.webp"))
	m.set_shader_parameter("clouds_body", preload("res://assets/sky/clouds_body.webp"))
	m.set_shader_parameter("veil", preload("res://assets/sky/veil.png"))
	m.set_shader_parameter("clear_air", DayNight.pictures()[0])


# --- border ------------------------------------------------------------------

func _build_border() -> void:
	var d := half - BORDER_INSET
	var walls := [
		[Vector3(0.0, 100.0, d), Vector3(WATER_SIZE, 200.0, 10.0)],
		[Vector3(0.0, 100.0, -d), Vector3(WATER_SIZE, 200.0, 10.0)],
		[Vector3(d, 100.0, 0.0), Vector3(10.0, 200.0, WATER_SIZE)],
		[Vector3(-d, 100.0, 0.0), Vector3(10.0, 200.0, WATER_SIZE)],
	]
	for k in walls.size():
		var wall := StaticBody3D.new()
		wall.name = "Border_%d" % k
		wall.collision_layer = 1
		wall.collision_mask = 0
		wall.position = walls[k][0]

		var box := BoxShape3D.new()
		box.size = walls[k][1]
		var shape := CollisionShape3D.new()
		shape.shape = box
		wall.add_child(shape)
		add_child(wall)


# --- places ------------------------------------------------------------------

# --- villages and cleared ground ---------------------------------------------

## Village clearings from story.json "villages": flatten the ground, lay bare
## soil with a ragged edge, trodden paths, and keep baked trees/bushes out.
## Runs on the raw grids before terrain, collision and grass are built.
func _apply_villages() -> void:
	var villages: Dictionary = Data.raw.get("villages", {})
	for id in villages:
		var v: Dictionary = villages[id]
		var place = places.get(str(v.get("place", "")))
		if typeof(place) != TYPE_DICTIONARY:
			continue
		var at: Array = (place as Dictionary).get("at", [0, 0])
		var cx := float(at[0])
		var cz := float(at[1])
		var clear := float(v.get("clear", 40.0))
		var flat := float(v.get("flatten", clear * 0.75))
		var soil := float(v.get("soil", flat))
		_clearings.append(Vector3(cx, cz, clear))

		# Ground level: mean height across the village core.
		var sum := 0.0
		var n := 0
		for dz in range(-12, 13, 4):
			for dx in range(-12, 13, 4):
				sum += height_at(cx + dx, cz + dz)
				n += 1
		var level := sum / float(n)

		var paths: Array = v.get("paths", [])
		var r_cells := int(ceil((clear + 12.0) / step))
		var ci := int(round((cx + half) / step))
		var cj := int(round((cz + half) / step))
		for j in range(maxi(0, cj - r_cells), mini(size, cj + r_cells + 1)):
			for i in range(maxi(0, ci - r_cells), mini(size, ci + r_cells + 1)):
				var x := -half + i * step
				var z := -half + j * step
				var d := Vector2(x - cx, z - cz).length()
				var idx := j * size + i
				if d < clear:
					var t := smoothstep(flat, clear, d)
					heights[idx] = lerpf(level + _ground_noise(x, z) * 0.12, heights[idx], t)
				var ang := atan2(z - cz, x - cx)
				var edge := soil + sin(ang * 5.0 + 1.3) * 2.2 + sin(ang * 11.0) * 1.1 + (_ground_noise(x, z) - 0.5) * 3.0
				if d < edge and biome_data[idx] != 0:
					biome_data[idx] = BIOME_SOIL
				for path in paths:
					var a := deg_to_rad(float(path[0]))
					var length := float(path[1])
					var dir := Vector2(cos(a), sin(a))
					var rel := Vector2(x - cx, z - cz)
					var along := clampf(rel.dot(dir), 0.0, length)
					var off := (rel - dir * along).length()
					var width := 2.6 + sin(along * 0.35) * 0.5
					if along > 6.0 and off < width and biome_data[idx] != 0:
						biome_data[idx] = BIOME_PATH


## Cheap deterministic 0..1 value noise for ragged edges and ground relief.
func _ground_noise(x: float, z: float) -> float:
	return 0.5 + 0.25 * sin(x * 0.37 + z * 0.11) + 0.25 * sin(z * 0.29 - x * 0.17 + 1.7)


func _in_clearing(x: float, z: float) -> bool:
	for c in _clearings:
		if Vector2(x - c.x, z - c.y).length() < c.z:
			return true
	return false


## Bare the ground under something built at runtime (a colony building): soil
## inside `radius`, then rebuild the terrain chunks it touches.
func paint_soil(center: Vector3, radius: float) -> void:
	var r_cells := int(ceil((radius + 2.0) / step))
	var ci := int(round((center.x + half) / step))
	var cj := int(round((center.z + half) / step))
	var changed := false
	for j in range(maxi(0, cj - r_cells), mini(size, cj + r_cells + 1)):
		for i in range(maxi(0, ci - r_cells), mini(size, ci + r_cells + 1)):
			var x := -half + i * step
			var z := -half + j * step
			var ang := atan2(z - center.z, x - center.x)
			var edge := radius + sin(ang * 4.0 + center.x) * 0.6 + (_ground_noise(x, z) - 0.5) * 1.2
			var idx := j * size + i
			if Vector2(x - center.x, z - center.z).length() < edge \
					and biome_data[idx] != 0 and biome_data[idx] != BIOME_PATH:
				if biome_data[idx] != BIOME_SOIL:
					biome_data[idx] = BIOME_SOIL
					changed = true
	if not changed:
		return
	_lay_cover()
	var touched := Rect2i(ci - r_cells, cj - r_cells, r_cells * 2 + 1, r_cells * 2 + 1)
	for mi in _chunks:
		var cells: Rect2i = mi.get_meta("cells")
		if cells.grow(1).intersects(touched):
			mi.mesh = _build_chunk(cells.position.x, cells.position.y, cells.end.x, cells.end.y)
	height_map()


## Why nothing can be planted at (x, z), or "" when the ground takes a tree:
## grass, forest floor or bare soil, above the water and not too steep.
func plant_ground(x: float, z: float) -> String:
	var i := int(round((x + half) / step))
	var j := int(round((z + half) / step))
	if i < 1 or j < 1 or i >= size - 1 or j >= size - 1:
		return "beyond the valley"
	if height_at(x, z) < water_level + 0.4:
		return "too wet to plant here"
	var b := _biome(i, j)
	match b:
		0, 1:
			return "nothing takes root in sand"
		4:
			return "bare rock: no soil to plant in"
		5:
			return "the ground is frozen"
		BIOME_PATH:
			return "the path is packed too hard"
	if _normal(i, j).y < 0.82:
		return "too steep to plant here"
	return ""


func place_position(key: String) -> Vector3:
	var place = places.get(key)
	if typeof(place) != TYPE_DICTIONARY:
		return Vector3.ZERO
	var at: Array = place.get("at", [])
	if at.size() < 2:
		return Vector3.ZERO
	var x := float(at[0])
	var z := float(at[1])
	return Vector3(x, height_at(x, z), z)


func footing(at: Vector3) -> String:
	if at.y < water_level + .04: return "step_water"
	var i := roundi((at.x+half)/step)
	var j := roundi((at.z+half)/step)
	for house in meta.get("buildings",[]):
		var dx := absf(at.x-house[1])
		var dz := absf(at.z-house[2])
		var turned: bool = house.size()>5 and int(house[5])%2 != 0
		if dx < float(house[4 if turned else 3])*.5 and dz < float(house[3 if turned else 4])*.5:
			return "step_wood"
	for street in meta.get("streets",[]):
		if absf(at.x-street[0]) < street[2]*.5 and absf(at.z-street[1]) < street[3]*.5: return "step_stone"
	match _biome(i,j):
		2,3: return "step_grass"
		4: return "step_stone"
	return "step"
