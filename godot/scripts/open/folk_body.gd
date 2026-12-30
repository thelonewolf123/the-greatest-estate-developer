class_name FolkBody
extends Node3D
## One townsperson: the crowd model in their own clothes, with a few simple
## pieces (skirt, apron, hat, beard, shawl) hung on the skeleton so thirty
## people read as thirty people. Pieces share meshes and materials.

static var _mats := {}
static var _meshes := {}

var model: CreatureModel
var skeleton: Skeleton3D
var _tool: Node3D
var _long: Holding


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


## look: [height, tunic, trousers, hair, extras] as written in OpenPeople. Every one of them becomes a
## real person: extras choose the body, the colours dye the cloth and the hair.
func build(look: Array, child := false, key := "") -> void:
	model = CreatureModel.new()
	add_child(model)
	var extras: Array = look[4]
	var hair := Color(str(look[3]))
	var old := hair.v > .55 and hair.s < .22
	var kind := "man"
	if child: kind = "child"
	elif "skirt" in extras or key in WOMEN: kind = "oldwoman" if old else "woman"
	elif "helm" in extras: kind = "guard"
	elif "belly" in extras: kind = "stout"
	elif old: kind = "oldman"
	var fix := {"top": str(look[1]), "low": str(look[2]), "hair": str(look[3]), "height": float(look[0])}
	if kind == "woman": fix.body = "woman_worker_f" if not "skirt" in extras else "woman_maid" if "apron" in extras else "woman_goodwife"
	if kind == "man": fix.body = "man_tradesman" if "apron" in extras else "man_labourer"
	if kind == "stout": fix.body = "stout_tradesman" if "apron" in extras or "cap" in extras else "stout_merchant"
	if kind == "man": fix.head = ["m2", "m4"][absi(hash(key)) % 2] if "beard" in extras else ["m1", "m3", "m5"][absi(hash(key)) % 3]
	if key in ["baron", "baroness"]: model.setup(key, 0.0)
	elif key == "sister": model.setup("sister", float(look[0]))
	elif key == "harl": model.setup("smith", float(look[0]))
	else: model.setup(People.passerby(absi(hash(key + str(look[1]))) % 9973, kind, fix), 0.0)
	skeleton = model.figure.skeleton
	model.figure.face.names = []


const WOMEN := ["tilda", "wenna", "sabeth", "isolde", "mirela"]


## Something in the right hand: shovel, hammer, bucket, broom, or "" for none.
func hold(what: String) -> void:
	if _tool:
		_tool.queue_free()
		_tool = null
	if _long:
		_long.queue_free()
		_long = null
	if what == "" or skeleton == null:
		return
	match what:
		"shovel", "broom":
			_tool = Hands.thing(what.capitalize())
			skeleton.add_child(_tool)
			_long = Holding.new()
			_long.tool_ = _tool
			_long.player = model.figure.player
			skeleton.add_child(_long)
		"hammer", "bucket":
			_tool = Hands.give(skeleton, what.capitalize())


func play(anim: Variant) -> void:
	if model:
		model.play(anim)


func pause(on: bool) -> void:
	if model:
		model.set_paused(on)
