class_name People
extends RefCounted
## The cast's shared things: who exists, their materials, the motion library.
## Everything here comes out of asset-src/people (people.py, motion.py).

const DIR := "res://assets/people/"
const HIPS := 0.939                       ## hip height of the body the motions were made on

## Clips that repeat, and how fast the gaits carry the maker's body (m/s).
const LOOPS := ["Idle", "Idle_2", "IdleOld", "IdleFolded", "IdleCrossed", "IdleHilt", "IdleBehind", "IdleBrute", "Listen", "Walk", "WalkF", "WalkProud", "WalkOld", "Run", "Sprint", "Carry", "CarryWalk", "Work", "Hammer", "Saw", "Sweep",
	"Talk", "Talk_2", "Talk_3", "Eat", "Drink", "Sit", "SitTalk", "Sleep", "Kneel", "Cower", "PushUp", "Guard", "Cheer", "Dance"]
const GAITS := {"Walk": 1.409, "WalkF": 1.258, "WalkProud": 1.281, "WalkOld": 0.619, "Run": 4.172, "Sprint": 5.827, "CarryWalk": 1.107}

static var _cast := {}
static var _parts := {}
static var _mats := {}
static var _motions: AnimationLibrary
static var _called := {}


static func cast() -> Dictionary:
	if _cast.is_empty():
		var all: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(DIR + "cast.json"))
		for id: String in all:
			if all[id].has("part"): _parts[id] = all[id]
			else: _cast[id] = all[id]
	return _cast


## Dressed bodies and heads that people are put together from.
static func parts() -> Dictionary:
	cast()
	return _parts


## Where a model or its cloth lies. What only later chapters need is in later/, a pack that the
## web build fetches behind the title screen (scripts/core/extra_packs.gd). "" until it is there.
static func file(name_: String) -> String:
	for d in [DIR, DIR + "later/"]:
		if ResourceLoader.exists(d + name_): return d + name_
	return ""


## A body and a head to wear until the right ones arrive.
static func stand_in(parts_: Array) -> Array:
	var body: String = parts_[0]
	var head: String = parts_[1]
	var frame := str(parts()[body].frame)
	if file(body + ".glb") != "" and file(head + ".glb") != "": return parts_
	var kind: String = "man" if frame == "orc" or not KINDS.has(frame) else frame
	for b: String in KINDS[kind][1]:
		if file("body_" + b + ".glb") != "": body = "body_" + b
	for h: String in KINDS[kind][2]:
		if file("head_" + h + ".glb") != "": head = "head_" + h
	if file(body + ".glb") == "" or file(head + ".glb") == "": return ["body_man_labourer", "head_m1"]
	return [body, head]


static func has(id: String) -> bool:
	return cast().has(id)


# ---- townspeople without a name in the novel

## What a passer-by can be: how often, dressed bodies, heads, and the clips that are theirs.
const KINDS := {
	"man": [5, ["man_labourer", "man_tradesman", "man_labourer"], ["m1", "m2", "m3", "m4", "m5"], {}],
	"woman": [5, ["woman_goodwife", "woman_worker_f", "woman_maid"], ["w1", "w2", "w3", "w4"], {"Walk": "WalkF"}],
	"stout": [1, ["stout_tradesman", "stout_merchant"], ["s1"], {}],
	"oldman": [1, ["oldman_elder", "oldman_tradesman"], ["e1", "e2"], {"Walk": "WalkOld"}],
	"oldwoman": [1, ["oldwoman_goodwife"], ["g1"], {"Walk": "WalkOld"}],
	"child": [0, ["child_child"], ["k1", "k2"], {}],
	"guard": [0, ["man_guard"], ["m4", "m2", "m5", "m1"], {}],
}
## Nobody stands or looks quite like the next one.
const STANDS := {"man": ["Idle", "IdleCrossed", "Idle_2", "Idle", "IdleBehind"], "woman": ["IdleFolded", "Idle_2", "IdleFolded", "Idle"], "stout": ["Idle_2", "IdleCrossed"], "oldman": ["IdleOld", "IdleBehind"], "oldwoman": ["IdleFolded"], "child": ["Idle", "IdleBehind"], "guard": ["IdleHilt", "IdleCrossed", "Idle"]}
const FACES := ["warm", "calm", "weary", "earnest", "jolly", "stern", "kind", "warm", "sly"]
const TOPS := ["6e4a38", "5a5f3e", "46584a", "46566a", "7d6646", "5f4a5c", "80603c", "6b3a34", "948463", "55504a"]
const LEGS := ["54463a", "3f3c37", "655541", "4a4c3c", "3a3d46", "6b5c4a"]
const MANES := [["#1d1916", "#37302c"], ["#2a1e17", "#4a372b"], ["#3b281b", "#674a35"], ["#3d2419", "#744a31"], ["#6a5438", "#97784f"], ["#5b2c19", "#93502d"], ["#4b443d", "#7a7068"]]
const LOCKS_OUT := ["body_man_ruperlan"]  ## hoods worn over loose hair
const UPPER := ["waistcoat", "coat", "tunic", "gown", "kirtle", "dress", "jerkin", "robe", "shawl", "doublet"]
const LOWER := ["breeches", "trousers", "hose", "petticoat"]


## A townsperson chosen by number: the same number is the same person on every visit.
## kind "" lets the number choose; look may fix {"top", "low", "hair", "body", "head", "height"}.
static func passerby(n: int, kind := "", look_ := {}) -> String:
	cast()
	var id := "crowd_%d_%s_%d" % [n, kind, hash(look_) if not look_.is_empty() else 0]
	if _cast.has(id): return id
	var r := RandomNumberGenerator.new()
	r.seed = hash("%d/%s" % [n, kind]) * 7919 + n * 104729
	if kind == "":
		var bag: Array = []
		for k: String in KINDS:
			for i in int(KINDS[k][0]): bag.append(k)
		kind = bag[(n * 5 + n / bag.size()) % bag.size()]
	var row: Array = KINDS[kind]
	var body: String = "body_" + str(look_.get("body", row[1][n % row[1].size()]))
	var head: String = "head_" + str(look_.get("head", row[2][(n / 2 + n) % row[2].size()]))
	var got := stand_in([body, head]) if _parts.has(body) and _parts.has(head) else [body, head]
	body = got[0]
	head = got[1]
	var b: Dictionary = _parts.get(body, {})
	if b.is_empty() or not _parts.has(head): return "" 
	var dye := {}
	var top := str(look_.get("top", TOPS[r.randi() % TOPS.size()]))
	var low := str(look_.get("low", LEGS[r.randi() % LEGS.size()]))
	for g: String in b.regions:
		if g in UPPER: dye[g] = "#" + (top if g != "shawl" else Color(top).lerp(Color(low), .5).to_html(false))
		elif g in LOWER: dye[g] = "#" + low
	var mane: Array = MANES[r.randi() % MANES.size()]
	if look_.has("hair"):
		var c := Color(str(look_.hair))
		mane = ["#" + c.darkened(.42).to_html(false), "#" + c.darkened(.08).to_html(false)]
	var h: Dictionary = _parts[head]
	var e := {"parts": [body, head], "crowd": true, "names": [], "motions": row[3].duplicate(), "rest": FACES[(n * 7 + r.randi() % 3) % FACES.size()], "dye": dye,
		"height": float(look_.get("height", float(b.height) * r.randf_range(.955, 1.045))),
		"Skin": {"tone": "#" + Color(1, 1, 1).lerp(Color(["#fff1e6", "#f0dccb", "#ffe9dc", "#e2c8b2"][r.randi() % 4]), .8).to_html(false)}}
	e.motions["Idle"] = STANDS[kind][(n + r.randi() % 2) % STANDS[kind].size()]
	if not kind in ["oldman", "oldwoman"] and (look_.has("hair") or not h.Skin.skin in ["man_dark", "woman_dark"]):
		e.Hair = {"colour": mane[0], "tips": mane[1]}
		e.Beard = {"colour": mane[0], "tips": mane[1]}
		e.Brow = {"colour": mane[0], "tips": mane[0]}
		e.Skin.scalp = mane[0]
		e.Skin.stubble = mane[0]
	_cast[id] = e
	return id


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
	var id := called(speaker)
	var path := "res://assets/portraits/%s.webp" % (id if id != "" else speaker.to_lower())      # the summons have theirs too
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


## Everything that colours one person: their own entry over their head's and body's.
static func look(id: String) -> Dictionary:
	var e: Dictionary = cast()[id]
	if not e.has("parts"): return e
	var made := stand_in(e.parts)
	var b: Dictionary = parts()[made[0]]
	var h: Dictionary = parts()[made[1]]
	var out := {"headgear": b.get("headgear", ""), "brim": b.get("brim", []), "cloth": made[0], "regions": b.regions, "Cloth": b.Cloth, "crowd": e.get("crowd", false)}
	for k in ["Skin", "Eye", "Hair", "Beard", "Brow"]:
		out[k] = (h[k] as Dictionary).merged(e.get(k, {}), true)
	if e.has("dye"): out.dye = e.dye
	return out


## Other cloth, same cut: {"tabard": "#6a2a2e"} by the garment's name in the wardrobe.
static func _dye(m: ShaderMaterial, e: Dictionary) -> void:
	var c: PackedColorArray = value("region_colour", e.Cloth.region_colour)
	for n: String in e.dye:
		var i: int = (e.regions as Array).find(n)
		if i < 0: continue
		var keep := c[i].a
		c[i] = Color(e.dye[n])
		c[i].a = keep
	m.set_shader_parameter("region_colour", c)


## Material for one surface of one person. Shared by everyone built from the same entry.
static func material(id: String, surface: String) -> Material:
	var key := id + "/" + surface + ("" if not _cast[id].has("parts") or stand_in(_cast[id].parts) == _cast[id].parts else "/stand-in")
	if _mats.has(key):
		return _mats[key]
	var e := look(id)
	var m := ShaderMaterial.new()
	m.resource_name = surface
	match surface:
		"Skin":
			var skin: Dictionary = e.Skin
			m.shader = load(DIR + "skin.gdshader")
			m.set_shader_parameter("albedo_tex", load(file("skin_%s.webp" % skin.skin)))
			m.set_shader_parameter("relief_tex", load(file("skin_%s_n.webp" % skin.skin)))
			if surface == "Skin" and e.get("headgear", "") != "": m.set_shader_parameter("tuck", .009)
			_put(m, skin, ["skin"])
		"Eye":
			m.shader = load(DIR + "eye.gdshader")
			m.set_shader_parameter("eye_tex", load(DIR + "eye.webp"))
			_put(m, e.Eye)
		"Tusk":
			m.shader = load(DIR + "plain.gdshader")
			m.set_shader_parameter("tint", Color("c9b88f"))
			m.set_shader_parameter("rough", .38)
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
			for x: ShaderMaterial in [m, soft]: x.set_shader_parameter("on_face", 1.0 if surface == "HairBeard" else 0.0); x.set_shader_parameter("cut", .92 if surface == "HairBeard" else .8)
			if surface == "HairMain" and not (e.get("brim", []) as Array).is_empty():
				for x: ShaderMaterial in [m, soft]: x.set_shader_parameter("hat", Vector2(e.brim[0], e.brim[1]))
			if not e.get("crowd", false): m.next_pass = soft
		"HairLock":
			m.shader = load(DIR + "hair_lock.gdshader")
			_put(m, e.Hair, ["grey"])
			if not e.Hair.has("gloss_colour"): m.set_shader_parameter("gloss_colour", Color(str(e.Hair.tips)).lerp(Color.WHITE, .45))
			m.next_pass = ink(.85, .006)
		"Linen":                                   # a cravat is folded like hair, and lit like it
			m.shader = load(DIR + "hair_lock.gdshader")
			for c in ["colour", "tips", "gloss_colour"]: m.set_shader_parameter(c, Color("#f3f0ee"))
			m.set_shader_parameter("shine", 0.0)
			m.next_pass = ink(.85, .006)
		"HairBrow", "HairLash":
			m.shader = load(DIR + "pen.gdshader")
			var pen := Color(str(e.Brow.colour))
			m.set_shader_parameter("colour", pen if surface == "HairBrow" else pen.lerp(Color("#140b0c"), .8))
			m.set_shader_parameter("lash", 1.0 if surface == "HairLash" else 0.0)
			m.set_shader_parameter("weight", float(e.Brow.get("weight", 1.0)))
		_:
			m.shader = load(DIR + "cloth.gdshader")
			m.set_shader_parameter("fabric", load(DIR + "fabrics.webp"))
			m.set_shader_parameter("baked", load(file(str(e.get("cloth", id)) + "_cloth.webp")))
			_put(m, e.Cloth)
			if e.has("dye"): _dye(m, e)
	if surface == "Skin": m.next_pass = ink(1.0)
	elif surface == "Cloth": m.next_pass = ink(1.15)
	_mats[key] = m
	return m


## The pen's line round a surface (assets/people/ink.gdshader). One per weight, shared by everyone.
static func ink(weight: float, hold_back := 0.0) -> ShaderMaterial:
	var key := "ink/%.2f/%.3f" % [weight, hold_back]
	if not _mats.has(key):
		var m := ShaderMaterial.new()
		m.shader = load(DIR + "ink.gdshader")
		m.set_shader_parameter("weight", weight)
		m.set_shader_parameter("hold_back", hold_back)
		_mats[key] = m
	return _mats[key]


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
	_parts = {}
	_called = {}
