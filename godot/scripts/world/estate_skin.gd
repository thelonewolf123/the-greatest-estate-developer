class_name EstateSkin
extends RefCounted
## The shared materials of everything built. One shader and two picture stacks cover
## walls, roofs, furniture and clutter, so a whole house is a single draw.
const DIR := "res://assets/textures/estate/"
const MESHES := "res://assets/models/estate/"
const LATER := "res://assets/models/later/"

static var _stacks := {}
static var _shared: ShaderMaterial
static var _meshes := {}
static var _materials := {}
static var _rooms := {}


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


## How much sky the flat ground of the town sees: dark at the foot of walls and in alleys.
static func town_sky() -> Texture2D:
	return load(DIR + "town_sky.png")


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


## The inside of a house: its daylight and firelight are in the mesh, its windows shine on the floor.
static func room(id: String, sun := false) -> ShaderMaterial:
	if mesh(id) == null or not mesh(id).has_meta("panes"): return null        # lit the old way
	var key := id + ("+" if sun else "")
	if not _rooms.has(key):
		var m := ShaderMaterial.new()
		m.shader = load("res://assets/shaders/room_sun.gdshader" if sun else "res://assets/shaders/room.gdshader")
		var list: Array = mesh(id).get_meta("panes", [])
		var panes := PackedVector3Array()
		for p in list.slice(0, 24):
			for i in 3: panes.append(Vector3(p[i * 3], p[i * 3 + 1], p[i * 3 + 2]))
		m.set_shader_parameter("pane_count", panes.size() / 3)
		panes.resize(72)
		m.set_shader_parameter("panes", panes)
		_rooms[key] = dress(m)
	return _rooms[key]


## What a player can only reach a while after the start lies in LATER, which the web build downloads behind the
## title screen (ExtraPacks). Until then such a thing is null; await_later says when to ask again.
static func mesh(id: String) -> Mesh:
	if not _meshes.has(id):
		for d: String in [MESHES, LATER]:
			if ResourceLoader.exists(d + id + ".res"): _meshes[id] = load(d + id + ".res"); break
		if not _meshes.has(id):
			if still_coming(): return null
			_meshes[id] = null
	return _meshes[id]


static func still_coming() -> bool:
	var packs := ExtraPacks.instance()
	return packs != null and (packs.base != "" or OS.has_feature("web")) and not packs.loaded.has("later.pck") and not packs.failed.has("later.pck")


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
	node.set_meta("places", places)               # without a display the server forgets them
	node.material_override = material()
	node.visibility_range_end = far
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(node)
	return node


static var _shapes := {}

## Stand boxes up for everything under root that has a body (data/world/shapes.json, from tools/realism/solids.tscn).
## Golden ghosts, water and small things have none; nor does what covers a mark somebody works at (in root's space).
static func wall_in(root: Node3D, marks: Array = []) -> void:
	if _shapes.is_empty(): _shapes = JSON.parse_string(FileAccess.get_file_as_string("res://data/world/shapes.json"))
	var body := StaticBody3D.new()
	body.name = "Solid"
	body.collision_mask = 0
	for n: GeometryInstance3D in root.find_children("*", "GeometryInstance3D", true, false):
		var shape: Mesh = n.mesh if n is MeshInstance3D else (n.multimesh.mesh if n is MultiMeshInstance3D and n.multimesh else null)
		if shape == null: continue
		var id := shape.resource_path.get_file().get_basename()
		if not _shapes.has(id): continue
		if n.material_override is ShaderMaterial and n.material_override.shader and n.material_override.shader.resource_path.ends_with("ghost.gdshader"): continue
		var here := Transform3D.IDENTITY
		var up: Node = n
		while up != root:
			here = up.transform * here
			up = up.get_parent()
		for at: Transform3D in n.get_meta("places", [Transform3D.IDENTITY]):
			var place := here * at
			var k := place.basis.get_scale()
			for b: Array in _shapes[id]:
				var here_ := place.orthonormalized() * Transform3D(Basis.IDENTITY, Vector3(b[0], b[1], b[2]) * k)
				for piece: Array in _clear_of(Vector3(b[3], b[4], b[5]) * k, here_, marks):
					var box := BoxShape3D.new()
					box.size = piece[1]
					var col := CollisionShape3D.new()
					col.shape = box
					col.transform = here_ * Transform3D(Basis.IDENTITY, piece[0])
					body.add_child(col)
	if body.get_child_count(): root.add_child(body)
	else: body.free()


## A box less the room that people standing on the marks need: [[middle, size], ...], cut along its longer side.
static func _clear_of(size: Vector3, at: Transform3D, marks: Array) -> Array:
	const BODY := .42
	var along := 0 if size.x > size.z else 2
	var across := 2 - along
	var free := [[-size[along] * .5, size[along] * .5]]
	var turn := at.affine_inverse()
	for m: Vector2 in marks:
		var p := turn * Vector3(m.x, at.origin.y, m.y)
		if absf(p[across]) > size[across] * .5 + BODY: continue
		var left := []
		for span: Array in free:
			if p[along] + BODY <= span[0] or p[along] - BODY >= span[1]: left.append(span)
			else:
				if p[along] - BODY - span[0] > .1: left.append([span[0], p[along] - BODY])
				if span[1] - p[along] - BODY > .1: left.append([p[along] + BODY, span[1]])
		free = left
	return free.map(func(span: Array) -> Array:
		var middle := Vector3.ZERO
		var piece := size
		middle[along] = (span[0] + span[1]) * .5
		piece[along] = span[1] - span[0]
		return [middle, piece])


# --- roofs ----------------------------------------------------------------------

static var _tile: ArrayMesh
static var _packs := {}


## One tile: two halves of the top and the edge at its tail. See tiles.gdshader.
static func _one_tile() -> ArrayMesh:
	if _tile: return _tile
	var p := PackedVector3Array()
	var uv := PackedVector2Array()
	var lean := PackedVector2Array()
	var idx := PackedInt32Array()
	for quad in [[Vector3(-1,-1,1),Vector3(0,-1,1),Vector3(0,1,1),Vector3(-1,1,1),0.0],[Vector3(0,-1,1),Vector3(1,-1,1),Vector3(1,1,1),Vector3(0,1,1),0.0],[Vector3(-1,1,1),Vector3(1,1,1),Vector3(1,1,0),Vector3(-1,1,0),1.0]]:
		var k := p.size()
		for i in 4:
			var c: Vector3 = quad[i]
			p.append(c)
			uv.append(Vector2(c.x*.5+.5,c.y*.5+.5+(.06 if c.z < .5 else 0.0)))
			lean.append(Vector2(c.x if quad[4] < .5 else 0.0,quad[4]))
		idx.append_array(PackedInt32Array([k,k+1,k+2,k,k+2,k+3]))
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = p
	var n := PackedVector3Array()
	n.resize(p.size())
	n.fill(Vector3.UP)
	a[Mesh.ARRAY_NORMAL] = n
	a[Mesh.ARRAY_TEX_UV] = uv
	a[Mesh.ARRAY_TEX_UV2] = lean
	a[Mesh.ARRAY_INDEX] = idx
	_tile = ArrayMesh.new()
	_tile.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a)
	return _tile


static func roof(root: Node3D, r: Dictionary, at: Transform3D, far: float, wash: Color) -> void:
	var a := Vector3(r.a[0],r.a[1],r.a[2])
	var b := Vector3(r.b[0],r.b[1],r.b[2])
	var down := Vector3(r.down[0],r.down[1],r.down[2])
	var rows := maxi(1,roundi(down.length()/float(r.lap)))
	var cols := maxi(1,roundi(a.distance_to(b)/float(r.width)))
	var key := "%s%s%s%s" % [r.a,r.down,r.b,wash]
	if not _materials.has(key):
		var m := ShaderMaterial.new()
		m.shader = preload("res://assets/shaders/tiles.gdshader")
		dress(m)
		m.set_shader_parameter("ridge_a",a)
		m.set_shader_parameter("ridge_b",b)
		m.set_shader_parameter("down",down)
		m.set_shader_parameter("lay",Vector4(rows,cols,r.sag,r.seed))
		m.set_shader_parameter("make",[Vector4(.024,.012,32,1.0),Vector4(.016,0,33,.95),Vector4(.022,0,4,.62)][int(r.kind)])
		m.set_shader_parameter("hip",Vector2(r.hip[0],r.hip[1]))
		m.set_shader_parameter("roof_wash",wash)
		_materials[key] = m
	var count := rows*(cols+1)
	if not _packs.has(count):
		var pack := MultiMesh.new()
		pack.transform_format = MultiMesh.TRANSFORM_3D
		pack.mesh = _one_tile()
		pack.instance_count = count
		_packs[count] = pack
	var node := MultiMeshInstance3D.new()
	node.multimesh = _packs[count]
	node.material_override = _materials[key]
	node.transform = at
	var box := AABB(a,Vector3.ZERO)
	for q in [b,a+down,b+down]: box = box.expand(q)
	node.custom_aabb = box.grow(.2)
	node.visibility_range_end = far
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(node)


## The shared casements of one house, in its own shutter colour.
static func windows(root: Node3D, list: Dictionary, at: Transform3D, far: float, paint: Color, from := 0.0) -> void:
	var key := "paint"+paint.to_html()
	if not _materials.has(key):
		var m := _make()
		m.set_shader_parameter("paint",paint)
		_materials[key] = m
	for id in list:
		var places := []
		for w in list[id]: places.append(at*Transform3D(Basis(Vector3.UP,w[3]),Vector3(w[0],w[1],w[2])))
		var node := scatter(root,id,places,far)
		if node:
			node.material_override = _materials[key]
			node.visibility_range_begin = from
