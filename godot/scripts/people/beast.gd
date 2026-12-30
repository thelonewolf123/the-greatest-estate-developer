class_name Beast
extends Node3D
## An animal from assets/people, dressed in its materials. Fur is grown here:
## the coat surface is stacked into shells once per species and shared after that.
## Local +Z is the front, feet on y = 0, one unit is a metre.

const DIR := "res://assets/people/"
const NEAR_SHELLS := 9
const FAR_SHELLS := 4
const FAR_AT := 15.0
## What each species wears. Keys of a material are shader parameters.
const KINDS := {
	"hamster": {"tex": "hamster", "eye": {"iris": Color("4a2310"), "iris_rim": Color("080404"), "white": Color("120908"), "iris_size": .92, "pupil": Vector2(.55, .55)},
		"hide": {"bleed": Color(.42, .16, .11), "spec": .45}, "claw": Color("c9a488")},
	"ore_serpent": {"tex": "ore_serpent", "eye": {"iris": Color("c98a2a"), "iris_rim": Color("3a1c0a"), "white": Color("20120a"), "iris_size": .90, "pupil": Vector2(.58, .62)},
		"hide": {"bleed": Color(.20, .11, .07), "spec": .5}},
	"pool_hippo": {"tex": "pool_hippo", "eye": {"iris": Color("5a3418"), "iris_rim": Color("1a0d07"), "white": Color("2a1a16"), "iris_size": .90, "pupil": Vector2(.62, .50)},
		"hide": {"bleed": Color(.40, .17, .13), "spec": .5, "wet": .14}, "claw": Color("c79a8c"), "whisker": Color("7a5a50"), "shape": Vector3(1.13, 1.05, .84)},
	"gravelback": {"tex": "gravelback", "eye": {"iris": Color("d08a1e"), "iris_rim": Color("3a1a06"), "white": Color("1c120a"), "iris_size": .90, "pupil": Vector2(.78, .20), "glow": .25},
		"hide": {"bleed": Color(.10, .06, .04), "spec": .3, "drift": .10}, "claw": Color("8f8064"), "fur": {"tiles": 16.0, "comb": .25, "gloss": .3}, "tufts": 0},
	"donkey": {"tex": "donkey", "eye": {"iris": Color("3a2412"), "iris_rim": Color("120a06"), "white": Color("1c1410"), "iris_size": .92, "pupil": Vector2(.80, .34)},
		"hide": {"bleed": Color(.13, .09, .07), "spec": .3, "drift": .10}},
	"hen": {"tex": "hen", "eye": {"iris": Color("d07a1c"), "iris_rim": Color("4a1c08"), "white": Color("3a1c10"), "iris_size": .92, "pupil": Vector2(.50, .50)},
		"hide": {"bleed": Color(.16, .07, .04), "spec": .35, "drift": .16}, "claw": Color("8a6a3a")},
	"dog": {"tex": "dog", "eye": {"iris": Color("5a3216"), "iris_rim": Color("180c06"), "white": Color("2a1d16"), "iris_size": .92, "pupil": Vector2(.52, .52)},
		"hide": {"bleed": Color(.16, .10, .07), "spec": .35}, "claw": Color("3a2e26"), "fur": {"tiles": 11.0, "comb": .95, "gloss": .7}, "tufts": 420},
	"beast_ant": {"tex": "beast_ant", "hide": {"bleed": Color(.10, .03, .02), "spec": .75, "sheen": Color(.07, .10, .13), "drift": .08}},
}

static var _coats := {}
static var _mats := {}
static var _strand: Texture2D

var species := ""
var model: Node3D
var player: AnimationPlayer
var skeleton: Skeleton3D
var clip := ""
var _under: MeshInstance3D                ## the dark between the belly and the ground
var _feel_in := 0.0
var _lift := 0.0


## Half the width and length of the dark each kind keeps under itself, in its own metres.
const FOOT := {"hamster": Vector2(.95, 1.05), "ore_serpent": Vector2(1.0, 1.0), "pool_hippo": Vector2(.62, 1.05), "gravelback": Vector2(1.25, 1.9), "beast_ant": Vector2(1.1, 1.6), "donkey": Vector2(.42, .85), "hen": Vector2(.15, .2), "dog": Vector2(.2, .45)}

## Where that dark lies, when the middle of the animal is not over its own origin: Bangul's coil is behind her head.
const MIDDLE := {"ore_serpent": Vector2(0, -.40)}
## How far a soft belly settles between the stones.
const SINK := {"ore_serpent": .035, "pool_hippo": .008, "hamster": .012}


## Lies on whatever it stands on, and stands on top of the cobbles rather than in them.
func _process(delta: float) -> void:
	if model == null or not is_inside_tree(): return
	if not is_equal_approx(model.position.y, _lift): model.position.y = lerpf(model.position.y, _lift, 1.0 - exp(-delta * 8.0))
	_feel_in -= delta
	if _feel_in > 0.0 or not is_visible_in_tree(): return
	_feel_in = randf_range(.25, .4)
	if _under == null:
		_under = MeshInstance3D.new()
		_under.mesh = Figure.patch()
		_under.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(_under)
		_under.set_instance_shader_parameter("strength", .85)
	var at := global_position
	var tall := global_basis.get_scale().y
	var hit := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(at + Vector3.UP * .5 * tall, at + Vector3.DOWN * .5 * tall, 1))
	_under.visible = not hit.is_empty()
	if hit.is_empty(): return
	var up: Vector3 = hit.normal
	_lift = Figure.paving(at) / tall if up.y > .99 else 0.0
	var mid: Vector2 = MIDDLE.get(species, Vector2.ZERO)
	var f: Vector2 = FOOT.get(species, Vector2.ONE)
	_under.position = Vector3(mid.x, to_local(hit.position).y + _lift + .012, mid.y)
	_lift -= float(SINK.get(species, 0.0))
	_under.scale = Vector3(f.x, 1.0, f.y) / .875


static func texture(file: String) -> Texture2D: return load(People.file(file))


func setup(id: String) -> Node3D:
	species = id
	model = (load(People.file(id + ".glb")) as PackedScene).instantiate()
	dress(model)
	return self


## Takes a freshly instantiated model, gives it materials and grows its coat.
func dress(root: Node3D) -> void:
	model = root
	if root.get_parent() == null: add_child(root)
	root.scale *= KINDS[species].get("shape", Vector3.ONE)
	var got := root.find_children("*", "AnimationPlayer", true, false)
	if got.size() > 0: player = got[0]
	got = root.find_children("*", "Skeleton3D", true, false)
	if got.size() > 0: skeleton = got[0]
	for mi: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
		if mi.mesh.surface_get_material(0).resource_name == "Fur": _grow(mi)
		else:
			for i in mi.mesh.get_surface_count(): mi.set_surface_override_material(i, material(species, mi.mesh.surface_get_material(i).resource_name))


func _grow(mi: MeshInstance3D) -> void:
	var src := mi.mesh
	var points: int = (src.surface_get_arrays(0)[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()
	if not _coats.has(species): _coats[species] = [_stack(src, NEAR_SHELLS), _stack(src, FAR_SHELLS), _tufts(src, int(KINDS[species].get("tufts", 2800)))]
	var far := MeshInstance3D.new()
	far.name = "CoatFar"
	mi.add_sibling(far)
	far.skin = mi.skin
	far.skeleton = mi.skeleton
	far.mesh = _coats[species][1]
	far.visibility_range_begin = FAR_AT
	mi.mesh = _coats[species][0]
	mi.visibility_range_end = FAR_AT
	mi.set_surface_override_material(0, _fur(points, NEAR_SHELLS))
	far.set_surface_override_material(0, _fur(points, FAR_SHELLS))
	if _coats[species][2] != null:
		var loose := MeshInstance3D.new()
		loose.name = "CoatTufts"
		mi.add_sibling(loose)
		loose.skin = mi.skin
		loose.skeleton = mi.skeleton
		loose.mesh = _coats[species][2]
		loose.visibility_range_end = FAR_AT
		loose.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		loose.set_surface_override_material(0, _tuft())
	# The hide alone casts the shadow: shells would shade each other in bands.
	var shade := MeshInstance3D.new()
	shade.name = "CoatShadow"
	mi.add_sibling(shade)
	shade.skin = mi.skin
	shade.skeleton = mi.skeleton
	shade.mesh = src
	shade.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	far.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.extra_cull_margin = .3
	far.extra_cull_margin = .3


static func _stack(src: Mesh, shells: int) -> ArrayMesh:
	var a := src.surface_get_arrays(0)
	var n: int = (a[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()
	var out := []
	out.resize(Mesh.ARRAY_MAX)
	for k in [Mesh.ARRAY_VERTEX, Mesh.ARRAY_NORMAL, Mesh.ARRAY_TANGENT, Mesh.ARRAY_COLOR, Mesh.ARRAY_TEX_UV, Mesh.ARRAY_BONES, Mesh.ARRAY_WEIGHTS]:
		if a[k] == null: continue
		var one = a[k]
		var all = one.duplicate()
		for s in shells: all.append_array(one)
		out[k] = all
	var ix: PackedInt32Array = a[Mesh.ARRAY_INDEX]
	var m := ix.size()
	var tri := PackedInt32Array()
	tri.resize(m * (shells + 1))
	for s in shells + 1:
		var o := s * m
		var add := s * n
		for i in m: tri[o + i] = ix[i] + add
	out[Mesh.ARRAY_INDEX] = tri
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, out)
	return mesh


## Loose locks strewn over the coat, thickest where the hair is longest.
static func _tufts(src: Mesh, count: int) -> ArrayMesh:
	if count < 1: return null
	var a := src.surface_get_arrays(0)
	var pos: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
	var nrm: PackedVector3Array = a[Mesh.ARRAY_NORMAL]
	var tan: PackedFloat32Array = a[Mesh.ARRAY_TANGENT]
	var col: PackedColorArray = a[Mesh.ARRAY_COLOR]
	var uv: PackedVector2Array = a[Mesh.ARRAY_TEX_UV]
	var bones: PackedInt32Array = a[Mesh.ARRAY_BONES]
	var weights: PackedFloat32Array = a[Mesh.ARRAY_WEIGHTS]
	var ix: PackedInt32Array = a[Mesh.ARRAY_INDEX]
	var per := bones.size() / pos.size()
	var sums := PackedFloat32Array()
	var total := 0.0
	for i in range(0, ix.size(), 3):
		total += (pos[ix[i + 1]] - pos[ix[i]]).cross(pos[ix[i + 2]] - pos[ix[i]]).length() * maxf(0.0, col[ix[i]].g + col[ix[i + 1]].g + col[ix[i + 2]].g - .45)
		sums.append(total)
	var rng := RandomNumberGenerator.new()
	rng.seed = 11
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	if per == 8: st.set_skin_weight_count(SurfaceTool.SKIN_8_WEIGHTS)
	var at := 0
	for k in count:
		var f := sums.bsearch(rng.randf() * total) * 3
		if f >= ix.size(): continue
		var u := rng.randf()
		var v := rng.randf()
		if u + v > 1.0:
			u = 1.0 - u
			v = 1.0 - v
		var i := ix[f]
		var j := ix[f + 1]
		var l := ix[f + 2]
		var w := 1.0 - u - v
		var keep := i if w >= u and w >= v else (j if u >= v else l)
		var p := pos[i] * w + pos[j] * u + pos[l] * v
		var n := (nrm[i] * w + nrm[j] * u + nrm[l] * v).normalized()
		var t := (Vector3(tan[i * 4], tan[i * 4 + 1], tan[i * 4 + 2]) * w + Vector3(tan[j * 4], tan[j * 4 + 1], tan[j * 4 + 2]) * u + Vector3(tan[l * 4], tan[l * 4 + 1], tan[l * 4 + 2]) * v).normalized()
		var c := col[i] * w + col[j] * u + col[l] * v
		var reach := c.g * .12 * rng.randf_range(.95, 1.45)
		var side := n.cross(t).rotated(n, rng.randf_range(-.5, .5)).rotated(t, rng.randf_range(-.6, .6))
		var half := reach * rng.randf_range(.13, .20)
		var root_uv := uv[i] * w + uv[j] * u + uv[l] * v
		var flipped := rng.randf() < .5
		for row in 3:
			var h := row / 2.0
			var q := p + (n * h * (.86 - .40 * h) + t * h * (.45 + .5 * h)) * reach + n * .004
			for s in [-1.0, 1.0]:
				st.set_normal(n)
				st.set_tangent(Plane(t, 1.0))
				st.set_color(c)
				st.set_uv(root_uv)
				st.set_uv2(Vector2(.5 + .5 * (-s if flipped else s), 1.0 - h))
				st.set_bones(bones.slice(keep * per, keep * per + per))
				st.set_weights(weights.slice(keep * per, keep * per + per))
				st.add_vertex(q + side * s * half)
		for r in [[0, 1, 2], [1, 3, 2], [2, 3, 4], [3, 5, 4]]:
			for e: int in r: st.add_index(at + e)
		at += 6
	return st.commit()


func _tuft() -> ShaderMaterial:
	var key := species + "tuft"
	if not _mats.has(key):
		var m := ShaderMaterial.new()
		m.shader = load(DIR + "fur_tuft.gdshader")
		m.set_shader_parameter("albedo_tex", texture(str(KINDS[species].tex) + ".webp"))
		m.set_shader_parameter("tuft_tex", texture("fur_tuft.webp"))
		_mats[key] = m
	return _mats[key]


func _fur(points: int, shells: int) -> ShaderMaterial:
	var key := species + "fur%d" % shells
	if not _mats.has(key):
		var m := ShaderMaterial.new()
		m.shader = load(DIR + "fur.gdshader")
		var tex: String = KINDS[species].tex
		m.set_shader_parameter("albedo_tex", texture(tex + ".webp"))
		m.set_shader_parameter("relief_tex", texture(tex + "_n.webp"))
		m.set_shader_parameter("strand_tex", strands())
		m.set_shader_parameter("layer_points", points)
		m.set_shader_parameter("layers", float(shells))
		for k: String in KINDS[species].get("fur", {}): m.set_shader_parameter(k, KINDS[species].fur[k])
		_mats[key] = m
	return _mats[key]


static func strands() -> Texture2D:
	if _strand == null: _strand = texture("fur_strands.webp")
	return _strand


static func material(id: String, part: String) -> Material:
	var key := id + part
	if _mats.has(key): return _mats[key]
	var kind: Dictionary = KINDS[id]
	var made: Material
	match part:
		"Eye":
			var m := ShaderMaterial.new()
			m.shader = load(DIR + "beast_eye.gdshader")
			for k: String in kind.eye: m.set_shader_parameter(k, kind.eye[k])
			made = m
		"Mouth", "Tongue", "Whisker", "Bristle", "Claw", "Bell", "Ribbon", "Strap", "Pad", "Mane", "Quill":
			var m := ShaderMaterial.new()
			m.shader = load(DIR + "plain.gdshader")
			var look: Array = {"Mouth": ["a3625a", .28], "Tongue": ["5a2230", .28], "Whisker": ["efe6d6", .4], "Bristle": ["efe6d6", .5], "Claw": ["d9b79c", .34], "Bell": ["c08a2c", .22], "Ribbon": ["a5202c", .6], "Strap": ["4a2c1a", .55], "Pad": ["7d3b2c", .9], "Mane": ["2c2420", .7], "Quill": ["4a2616", .5]}[part]
			m.set_shader_parameter("tint", kind.get("claw" if part == "Claw" else "whisker" if part in ["Whisker", "Bristle"] else "", Color(look[0])))
			m.set_shader_parameter("rough", look[1])
			m.set_shader_parameter("metal", .75 if part == "Bell" else 0.0)
			made = m
		_:
			var m := ShaderMaterial.new()
			m.shader = load(DIR + "hide.gdshader")
			m.set_shader_parameter("albedo_tex", texture(kind.tex + ".webp"))
			m.set_shader_parameter("relief_tex", texture(kind.tex + "_n.webp"))
			for k: String in kind.get("hide", {}): m.set_shader_parameter(k, kind.hide[k])
			made = m
	_mats[key] = made
	return made


## The same animal in another colour.
func wear(tint: Color) -> void:
	var key := species + "Hide" + tint.to_html()
	if not _mats.has(key):
		var m: ShaderMaterial = material(species, "Hide").duplicate()
		m.set_shader_parameter("tint", tint)
		_mats[key] = m
	for mi: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		for i in mi.mesh.get_surface_count():
			if mi.mesh.surface_get_material(i) and mi.mesh.surface_get_material(i).resource_name == "Hide": mi.set_surface_override_material(i, _mats[key])


func has_clip(n: String) -> bool: return player != null and player.has_animation(n)


## Loops, except the three that end: a blow, a flinch and dying.
func play(n: String, blend := .2, speed := 1.0) -> void:
	if not has_clip(n): return
	player.speed_scale = speed
	if clip == n and player.is_playing(): return
	clip = n
	player.get_animation(n).loop_mode = Animation.LOOP_NONE if n in ["Attack", "HitReact", "Death"] else Animation.LOOP_LINEAR
	player.play(n, blend)
