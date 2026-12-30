class_name FarCrowd
extends Node3D
## Everybody who is too far off for a face, drawn with one call for each kind of dress however many
## there are. The meshes and their motions come from asset-src/people/far.py and tools/people/bake_far.gd.

## [clip, frames, metres one round of it covers (0 for standing), seconds of one round]
const CLIPS := [["Idle", 1, 0.0, 1.0], ["IdleCrossed", 1, 0.0, 1.0], ["Walk", 12, 1.38, 1.0], ["CarryWalk", 10, 1.2, 1.1], ["Talk", 10, 0.0, 5.6], ["Sweep", 8, 0.0, 2.3], ["Run", 8, 2.9, .7], ["Work", 6, 0.0, 2.4], ["Sit", 1, 0.0, 1.0]]
const MOST := 320                          ## people with colours of their own

var _kinds := {}                            ## body -> [MultiMeshInstance3D, how many this frame]
var _palette := Image.create(4, MOST, false, Image.FORMAT_RGBA8)
var _shades: ImageTexture
var _rows := {}
var _next := 0


func _ready() -> void:
	name = "FarCrowd"
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	_shades = ImageTexture.create_from_image(_palette)
	var at := 0
	for c in CLIPS:
		_rows[c[0]] = [at, c[1], c[2], c[3]]
		at += int(c[1])


static func has(body: String) -> bool:
	return People.file("far_%s.res" % body) != ""


## Remember what somebody wears. Returns the number to pass to `show_one`.
func colours(who: String) -> int:
	var e := People.look(who)
	var made: Array = People.stand_in(People.cast()[who].parts)
	var body: Dictionary = People.parts()[made[0]]
	var top := Color("6b5a48")
	var low := Color("4a4038")
	for i in (body.regions as Array).size():
		var n: String = body.regions[i]
		var c := Color(e.dye[n]) if e.has("dye") and e.dye.has(n) else Color(e.Cloth.region_colour[i][0], e.Cloth.region_colour[i][1], e.Cloth.region_colour[i][2])
		if n in People.UPPER and n != "shawl": top = c
		elif n in People.LOWER: low = c
	var skin: Color = {"man_dark": Color("7a5038"), "woman_dark": Color("84583f")}.get(str(e.Skin.skin), Color("c89478"))
	var i := _next % MOST
	_next += 1
	var hair := Color(str(e.Hair.colour)).lerp(Color(str(e.Hair.get("tips", e.Hair.colour))), .6)
	hair = hair.lerp(Color("9a948c"), float(e.Hair.get("grey", 0.0)))
	for k in 4: _palette.set_pixel(k, i, [top, low, hair, skin * Color(str(e.Skin.get("tone", "#ffffff")))][k])
	_shades.update(_palette)
	return i


func begin() -> void:
	for k in _kinds: _kinds[k][1] = 0


## Draw one person this frame. `t` runs with the seconds they have been at it, or the metres they have walked.
func show_one(body: String, place: Transform3D, clip: String, t: float, who: int) -> void:
	if not _kinds.has(body): _add(body)
	var row: Array = _kinds[body]
	if row[0] == null: return
	var mm: MultiMesh = row[0].multimesh
	if row[1] >= mm.instance_count: return
	var c: Array = _rows.get(clip, _rows.Idle)
	var u: float = fposmod(t / (c[2] if c[2] > 0.0 else c[3]), 1.0) * c[1]
	var a := int(u) % int(c[1])
	mm.set_instance_transform(row[1], place)
	mm.set_instance_custom_data(row[1], Color(c[0] + a, c[0] + (a + 1) % int(c[1]), u - floorf(u), who))
	row[1] += 1


## A crate or a basket somebody far off is carrying.
func show_load(what: String, place: Transform3D) -> void:
	var key := "load " + what
	if not _kinds.has(key):
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = EstateSkin.mesh(what)
		mm.instance_count = 12
		mm.custom_aabb = AABB(Vector3(-110, -5, -130), Vector3(220, 30, 240))
		var view := MultiMeshInstance3D.new()
		view.multimesh = mm
		view.material_override = EstateSkin.material()
		add_child(view)
		_kinds[key] = [view, 0]
	var row: Array = _kinds[key]
	if row[1] >= row[0].multimesh.instance_count: return
	row[0].multimesh.set_instance_transform(row[1], place)
	row[1] += 1


func finish() -> void:
	for k in _kinds:
		if _kinds[k][0]: _kinds[k][0].multimesh.visible_instance_count = _kinds[k][1]


func _add(body: String) -> void:
	var from := People.file("far_%s.res" % body)
	if from == "":
		_kinds[body] = [null, 0]
		return
	var mesh := load(from) as ArrayMesh
	var m := ShaderMaterial.new()
	m.shader = load(People.DIR + "far_people.gdshader")
	m.set_shader_parameter("where", mesh.get_meta("where"))
	m.set_shader_parameter("facing", mesh.get_meta("facing"))
	m.set_shader_parameter("palette", _shades)
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.use_custom_data = true
	mm.mesh = mesh
	mm.instance_count = 48
	mm.visible_instance_count = 0
	for i in mm.instance_count: mm.set_instance_color(i, Color.WHITE)      # the compatibility renderer reads black otherwise
	mm.custom_aabb = AABB(Vector3(-110, -5, -130), Vector3(220, 30, 240))
	var view := MultiMeshInstance3D.new()
	view.multimesh = mm
	view.material_override = m
	add_child(view)
	_kinds[body] = [view, 0]
