class_name FolkBody
extends Node3D
## One townsperson: the crowd model in their own clothes, with a few simple
## pieces (skirt, apron, hat, beard, shawl) hung on the skeleton so thirty
## people read as thirty people. Pieces share meshes and materials.

static var _mats := {}
static var _meshes := {}

var model: CreatureModel
var skeleton: Skeleton3D
var _bones := {}
var _tool: Node3D


static func mat(hex: String, rough := .85) -> StandardMaterial3D:
	if not _mats.has(hex):
		var m := StandardMaterial3D.new()
		m.albedo_color = Color(hex)
		m.roughness = rough
		_mats[hex] = m
	return _mats[hex]


static func mesh(kind: String, a: float, b: float, h: float) -> Mesh:
	var key := "%s/%.3f/%.3f/%.3f" % [kind, a, b, h]
	if _meshes.has(key):
		return _meshes[key]
	if kind == "wrap":
		_meshes[key] = _wrap(a, b, h)
		return _meshes[key]
	var m: PrimitiveMesh
	match kind:
		"cone":
			var c := CylinderMesh.new()
			c.top_radius = a
			c.bottom_radius = b
			c.height = h
			c.radial_segments = 14
			c.rings = 1
			m = c
		"ball":
			var s := SphereMesh.new()
			s.radius = a
			s.height = h
			s.radial_segments = 14
			s.rings = 7
			m = s
		"dome":
			var s := SphereMesh.new()
			s.radius = a
			s.height = h
			s.is_hemisphere = true
			s.radial_segments = 14
			s.rings = 5
			m = s
		_:
			var x := BoxMesh.new()
			x.size = Vector3(a, b, h)
			m = x
	_meshes[key] = m
	return m


## The front third of a cone: cloth lying over a body or a skirt.
static func _wrap(top: float, bottom: float, h: float) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var n := 6
	for i in n + 1:
		var a := lerpf(-1.05, 1.05, i / float(n))
		for row in [[top, h * .5], [bottom, -h * .5]]:
			st.set_normal(Vector3(sin(a), .1, cos(a)).normalized())
			st.add_vertex(Vector3(sin(a) * row[0], row[1], cos(a) * row[0]))
	for i in n:
		var k := i * 2
		for v in [k, k + 2, k + 1, k + 1, k + 2, k + 3]:
			st.add_index(v)
	return st.commit()


func build(look: Array, child := false) -> void:
	model = CreatureModel.new()
	add_child(model)
	var extras: Array = look[4]
	model.setup("res://assets/models/citizens/townsfolk.glb", float(look[0]), {
		"Tunic": "=#" + str(look[1]), "Trousers": "=#" + str(look[2]), "Hair": "=#" + str(look[3]), "Skin": "=#" + str(Townsfolk.SKIN[absi(hash(str(look[1]) + str(look[3]))) % Townsfolk.SKIN.size()])})
	var found := model.find_children("*", "Skeleton3D", true, false)
	if found.is_empty():
		return
	skeleton = found[0]
	var top := str(look[1])
	var low := str(look[2])
	var hair := str(look[3])
	var sleeve := Color(top).lightened(.12).to_html(false)
	for side in ["_L", "_R"]:
		_put("upper_arm" + side, mesh("cone", .064, .074, .3), sleeve, Vector3(0, .12, 0))
		_put("upper_arm" + side, mesh("ball", .074, .15, .15), sleeve, Vector3(0, -.02, 0))
		if not "apron" in extras: _put("forearm" + side, mesh("cone", .05, .062, .15), sleeve, Vector3(0, .05, 0))
		_put("foot" + side, mesh("box", .105, .27, .1), "4a3626", Vector3(0, .085, -.008))
		_put("shin" + side, mesh("cone", .062, .058, .16), "4a3626", Vector3(0, .32, 0))
	var dark := Color(top).darkened(.35).to_html(false)
	var pale := Color(top).lerp(Color("e8dcc4"), .75).to_html(false)
	if "skirt" in extras:
		_put("hips", mesh("cone", .175, .34, .86), top, Vector3(0, -.34, .0))
		_put("hips", mesh("cone", .345, .35, .05), dark, Vector3(0, -.75, .0))
	if "apron" in extras:
		var long := "skirt" in extras
		if long: _put("hips", mesh("wrap", .195, .325, .68), pale, Vector3(0, -.26, .012))
		else: _put("hips", mesh("wrap", .185, .205, .42), pale, Vector3(0, -.17, .0))
		_put("spine", mesh("wrap", .165, .185, .3), pale, Vector3(0, .1, .0))
	if "belly" in extras:
		_put("spine", mesh("ball", .2, .36, .36), top, Vector3(0, .02, .07))
	if "shawl" in extras:
		_put("chest", mesh("cone", .1, .29, .24), dark, Vector3(0, .13, 0))
	if "satchel" in extras:
		_put("hips", mesh("box", .24, .2, .1), "6b4a2c", Vector3(-.25, -.02, .02))
		_put("chest", mesh("box", .045, .62, .33), "5a3d24", Vector3(.0, -.02, .01), Vector3(0, 0, -.62))
	if "ledger" in extras:
		_put("forearm_L", mesh("box", .05, .27, .2), "6b2630", Vector3(.05, .2, .08))
	if "beard" in extras:
		_put("head", mesh("ball", .075, .2, .2), hair, Vector3(0, 0.090, .085))
	if "bun" in extras:
		_put("head", mesh("ball", .06, .11, .11), hair, Vector3(0, 0.275, -.115))
		_put("head", mesh("dome", .143, .15, .15), hair, Vector3(0, 0.205, -.012))
	if "scarf" in extras:
		var c := Color(low).lerp(Color("c9b48a"), .5).to_html(false)
		_put("head", mesh("dome", .15, .165, .165), c, Vector3(0, 0.190, -.014))
		_put("head", mesh("cone", .09, .13, .16), c, Vector3(0, 0.115, -.06))
	if "cap" in extras:
		_put("head", mesh("dome", .148, .135, .135), dark, Vector3(0, 0.205, -.005))
		_put("head", mesh("box", .16, .02, .1), dark, Vector3(0, 0.212, .15))
	if "hat" in extras:
		var straw := "b99a5a" if Color(top).s > .35 else "5a4a38"
		_put("head", mesh("cone", .235, .24, .018), straw, Vector3(0, 0.240, 0))
		_put("head", mesh("cone", .1, .13, .12), straw, Vector3(0, 0.295, 0))
	if "helm" in extras:
		_put("head", mesh("dome", .14, .17, .17), "7b838c", Vector3(0, 0.200, -.005))
		_put("head", mesh("cone", .19, .2, .02), "68707a", Vector3(0, 0.203, 0))
	if "bald" in extras:
		_put("head", mesh("dome", .112, .1, .1), "d9a988", Vector3(0, 0.227, -.004))
	if child:
		model.scale = Vector3(1.06, 1, 1.06)


func _bone(bone: String) -> BoneAttachment3D:
	if not _bones.has(bone):
		var b := BoneAttachment3D.new()
		skeleton.add_child(b)
		b.bone_name = bone
		_bones[bone] = b
	return _bones[bone]


func _put(bone: String, m: Mesh, hex: String, at: Vector3, rot := Vector3.ZERO) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = m
	mi.material_override = mat(hex)
	mi.position = at
	mi.rotation = rot
	mi.visibility_range_end = 55
	if m.get_aabb().size.y < .45: mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF      # too small to miss
	_bone(bone).add_child(mi)
	return mi


## Something in the right hand: shovel, hammer, bucket, broom, or "" for none.
func hold(what: String) -> void:
	if _tool:
		_tool.queue_free()
		_tool = null
	if what == "" or skeleton == null:
		return
	_tool = Node3D.new()
	_bone("forearm_R").add_child(_tool)
	_tool.position = Vector3(0, .27, .03)
	var add := func(m: Mesh, hex: String, at: Vector3) -> void:
		var mi := MeshInstance3D.new()
		mi.mesh = m
		mi.material_override = mat(hex)
		mi.position = at
		_tool.add_child(mi)
	match what:
		"hammer":
			add.call(mesh("box", .03, .03, .34), "8a6238", Vector3(0, 0, .1))
			add.call(mesh("box", .07, .14, .07), "7b838c", Vector3(0, 0, .28))
		"shovel":
			add.call(mesh("box", .032, .032, 1.05), "8a6238", Vector3(0, 0, .25))
			add.call(mesh("box", .2, .02, .26), "7b838c", Vector3(0, 0, .88))
		"bucket":
			add.call(mesh("cone", .15, .11, .24), "8a6238", Vector3(0, .24, 0))
			add.call(mesh("cone", .135, .135, .01), "5f9ab8", Vector3(0, .34, 0))
		"broom":
			add.call(mesh("box", .028, .028, 1.2), "8a6238", Vector3(0, 0, .2))
			add.call(mesh("cone", .04, .12, .24), "c9a85a", Vector3(0, 0, .85))


func play(anim: Variant) -> void:
	if model:
		model.play(anim)


func pause(on: bool) -> void:
	if model:
		model.set_paused(on)
