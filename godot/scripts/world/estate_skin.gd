class_name EstateSkin
extends RefCounted
## The shared materials of everything built. One shader and two picture stacks cover
## walls, roofs, furniture and clutter, so a whole house is a single draw.
const DIR := "res://assets/textures/estate/"
const MESHES := "res://assets/models/estate/"

static var _stacks := {}
static var _shared: ShaderMaterial
static var _meshes := {}


static func stack(id: String) -> Texture:
	if not _stacks.has(id):
		var made: Texture = null
		if ResourceLoader.exists(DIR + id + ".res"): made = (load(DIR + id + ".res") as EstateStack).build()
		_stacks[id] = made
	return _stacks[id]


## Give any shader that includes estate_skin.gdshaderinc its pictures.
static func dress(m: ShaderMaterial) -> ShaderMaterial:
	for id in ["skins", "reliefs", "skins_small", "reliefs_small"]: m.set_shader_parameter(id, stack(id))
	return m


static func material(wash := Color.WHITE, roof := Color.WHITE) -> ShaderMaterial:
	if wash == Color.WHITE and roof == Color.WHITE:
		if _shared == null: _shared = _make()
		return _shared
	var m := _make()
	m.set_shader_parameter("wash", wash)
	m.set_shader_parameter("roof_wash", roof)
	return m


static func _make() -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = preload("res://assets/shaders/estate.gdshader")
	return dress(m)


static func mesh(id: String) -> Mesh:
	if not _meshes.has(id):
		_meshes[id] = load(MESHES + id + ".res") if ResourceLoader.exists(MESHES + id + ".res") else null
	return _meshes[id]


## Put one thing in the world. `far` is where it stops being drawn.
static func put(root: Node3D, id: String, at: Transform3D, far := 60.0, m: ShaderMaterial = null, shadow := true) -> MeshInstance3D:
	var shape := mesh(id)
	if shape == null: return null
	var node := MeshInstance3D.new()
	node.mesh = shape
	node.material_override = m if m else material()
	node.transform = at
	node.visibility_range_end = far
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(node)
	return node


## Many of one thing in one draw.
static func scatter(root: Node3D, id: String, places: Array, far := 60.0, shadow := false) -> MultiMeshInstance3D:
	var shape := mesh(id)
	if shape == null or places.is_empty(): return null
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = shape
	mm.instance_count = places.size()
	for i in places.size(): mm.set_instance_transform(i, places[i])
	var node := MultiMeshInstance3D.new()
	node.multimesh = mm
	node.material_override = material()
	node.visibility_range_end = far
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(node)
	return node
