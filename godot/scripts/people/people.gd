class_name People
extends RefCounted
## The cast's shared things: who exists, their materials, the motion library.
## Everything here comes out of asset-src/people (people.py, motion.py).

const DIR := "res://assets/people/"
const HIPS := 0.939                       ## hip height of the body the motions were made on

## Clips that repeat, and how fast the gaits carry the maker's body (m/s).
const LOOPS := ["Idle", "Idle_2", "IdleOld", "Listen", "Walk", "WalkF", "WalkProud", "WalkOld", "Run", "Sprint", "Carry", "CarryWalk", "Work", "Hammer", "Saw", "Sweep",
	"Talk", "Talk_2", "Talk_3", "Eat", "Drink", "Sit", "SitTalk", "Sleep", "Kneel", "Cower", "PushUp", "Guard", "Cheer", "Dance"]
const GAITS := {"Walk": 1.409, "WalkF": 1.258, "WalkProud": 1.281, "WalkOld": 0.619, "Run": 4.172, "Sprint": 5.827, "CarryWalk": 1.107}

static var _cast := {}
static var _mats := {}
static var _motions: AnimationLibrary
static var _called := {}


static func cast() -> Dictionary:
	if _cast.is_empty():
		_cast = JSON.parse_string(FileAccess.get_file_as_string(DIR + "cast.json"))
	return _cast


static func has(id: String) -> bool:
	return cast().has(id)


## Which person of the cast the story means by a speaker's name, or "".
static func called(speaker: String) -> String:
	var name_ := speaker.replace(" (thought)", "")
	if _called.is_empty():
		for id: String in cast():
			for n: String in cast()[id].get("names", [id.capitalize()]):
				if not _called.has(n): _called[n] = id
	return _called.get(name_, "")


## The little picture beside a speaker's lines (tools/people/portraits.gd draws them).
static func portrait(speaker: String) -> Texture2D:
	var path := "res://assets/portraits/%s.webp" % called(speaker)
	return load(path) if ResourceLoader.exists(path) else null


static func motions() -> AnimationLibrary:
	if _motions == null:
		var scene: Node = (load(DIR + "motion.glb") as PackedScene).instantiate()
		var from: AnimationPlayer = scene.find_children("*", "AnimationPlayer", true, false)[0]
		_motions = AnimationLibrary.new()
		for n in from.get_animation_list():
			var a: Animation = from.get_animation(n)
			var short := String(n).get_slice("|", String(n).get_slice_count("|") - 1)
			for t in a.get_track_count():
				a.track_set_path(t, NodePath("Skeleton3D:" + a.track_get_path(t).get_concatenated_subnames()))
			a.loop_mode = Animation.LOOP_LINEAR if short in LOOPS else Animation.LOOP_NONE
			_motions.add_animation(short, a)
		scene.free()
	return _motions


## Material for one surface of one person. Shared by everyone built from the same entry.
static func material(id: String, surface: String) -> Material:
	var key := id + "/" + surface
	if _mats.has(key):
		return _mats[key]
	var e: Dictionary = cast()[id]
	var m := ShaderMaterial.new()
	m.resource_name = surface
	match surface:
		"Skin":
			var skin: Dictionary = e.Skin
			m.shader = load(DIR + "skin.gdshader")
			m.set_shader_parameter("albedo_tex", load(DIR + "skin_%s.webp" % skin.skin))
			m.set_shader_parameter("relief_tex", load(DIR + "skin_%s_n.webp" % skin.skin))
			_put(m, skin, ["skin"])
		"Eye":
			m.shader = load(DIR + "eye.gdshader")
			m.set_shader_parameter("eye_tex", load(DIR + "eye.webp"))
			_put(m, e.Eye)
		"Mouth":
			m.shader = load(DIR + "plain.gdshader")
			m.set_shader_parameter("albedo_tex", load(DIR + "teeth.webp"))
			m.set_shader_parameter("rough", .3)
			m.set_shader_parameter("shade", .55)
		"HairMain", "HairBeard":
			m.shader = load(DIR + "hair.gdshader")
			_hair(m, e.Hair if surface == "HairMain" else e.Beard)
			var soft := ShaderMaterial.new()
			soft.shader = load(DIR + "hair_soft.gdshader")
			_hair(soft, e.Hair if surface == "HairMain" else e.Beard)
			for x: ShaderMaterial in [m, soft]: x.set_shader_parameter("on_face", 1.0 if surface == "HairBeard" else 0.0)
			if not e.get("crowd", false): m.next_pass = soft
		"HairBrow", "HairLash":
			m.shader = load(DIR + "hair_soft.gdshader")
			_hair(m, e.Brow if surface == "HairBrow" else {"colour": "#120c0a", "tips": "#120c0a"})
			m.set_shader_parameter("on_face", 1.0)
			m.set_shader_parameter("shine", .3 if surface == "HairBrow" else 0.0)
			m.set_shader_parameter("thin", .78 if surface == "HairBrow" else .9)
		_:
			m.shader = load(DIR + "cloth.gdshader")
			m.set_shader_parameter("fabric", load(DIR + "fabrics.webp"))
			m.set_shader_parameter("baked", load(DIR + e.get("cloth", id) + "_cloth.webp"))
			_put(m, e.Cloth)
	_mats[key] = m
	return m


static func _hair(m: ShaderMaterial, from: Dictionary) -> void:
	m.set_shader_parameter("strand_tex", load(DIR + "strands.webp"))
	_put(m, from)


static func _put(m: ShaderMaterial, from: Dictionary, skip: Array = []) -> void:
	for k in from:
		if k not in skip: m.set_shader_parameter(k, value(k, from[k]))


static func value(key: String, v: Variant) -> Variant:
	if v is String:
		return Color(v)
	if v is Array and v[0] is Array:
		if key in ["region_colour", "region_second"]:
			var c := PackedColorArray()
			for r in v: c.append(Color(r[0], r[1], r[2], r[3]))
			return c
		var a := PackedVector4Array()
		for r in v: a.append(Vector4(r[0], r[1], r[2], r[3]))
		return a
	if v is Array:
		return Color(v[0], v[1], v[2], v[3] if v.size() > 3 else 1.0)
	return v


static func forget() -> void:
	_mats.clear()
	_motions = null
	_cast = {}
	_called = {}
