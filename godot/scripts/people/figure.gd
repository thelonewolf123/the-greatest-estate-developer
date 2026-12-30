class_name Figure
extends Node3D
## One person of the barony: body, face, hair, clothes and the shared motions.
## CreatureModel builds one of these for anybody listed in assets/people/cast.json.

var id := ""
var entry := {}
var skeleton: Skeleton3D
var player: AnimationPlayer
var face: FaceRig                         ## expressions, blinking, talking
var gaze: Gaze                            ## head and eyes
var size := 1.0                           ## built height against the height in the cast list

var _skins: Array[GeometryInstance3D] = []
var _open := Vector4(0, 1, 0, 1)
var _open_to := Vector4(0, 1, 0, 1)
var _feel_in := 0.0
var _felt_at := Vector3.INF
var _was := Vector3.INF
var _pace := 0.0


func build(who: String, height := 0.0) -> bool:
	id = who
	entry = People.cast()[who]
	var scene := load(People.DIR + who + ".glb") as PackedScene
	if scene == null:
		push_warning("Figure: '%s' has no model" % who)
		return false
	var root := scene.instantiate() as Node3D
	add_child(root)
	skeleton = root.find_children("*", "Skeleton3D", true, false)[0]
	skeleton.name = "Skeleton3D"
	if height > 0.0:
		size = height / float(entry.height)
		root.scale = Vector3.ONE * size
	skeleton.motion_scale = skeleton.get_bone_global_rest(skeleton.find_bone("hips")).origin.y / People.HIPS
	for mi: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
		for i in mi.mesh.get_surface_count():
			mi.set_surface_override_material(i, People.material(who, mi.mesh.surface_get_material(i).resource_name))
		if mi.name in ["Eyes", "Face"] and entry.get("crowd", false): mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if mi.name == "Eyes": mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_skins.append(mi)
	player = AnimationPlayer.new()
	player.name = "Motions"
	skeleton.get_parent().add_child(player)
	player.root_node = NodePath("..")
	player.deterministic = true
	player.add_animation_library("", People.motions())
	gaze = Gaze.new()
	gaze.name = "Gaze"
	gaze.figure = self
	skeleton.add_child(gaze)
	for item: Array in entry.get("gear", []):
		wear(str(item[0]), str(item[1]), item[2], item[3])
	face = FaceRig.new()
	face.name = "Expression"
	face.figure = self
	add_child(face)
	return true


## Hang a thing from a bone: place in metres from the bone and turn in degrees, for a person standing upright.
func wear(what: String, bone: String, at: Array, turn: Array) -> Node3D:
	var hook := BoneAttachment3D.new()
	skeleton.add_child(hook)
	hook.bone_name = bone
	var mi := Hands.thing(what)
	hook.add_child(mi)
	var place := Transform3D(Basis.from_euler(Vector3(deg_to_rad(turn[0]), deg_to_rad(turn[1]), deg_to_rad(turn[2]))), skeleton.get_bone_global_rest(skeleton.find_bone(bone)).origin + Vector3(at[0], at[1], at[2]))
	mi.transform = skeleton.get_bone_global_rest(skeleton.find_bone(bone)).affine_inverse() * place
	return mi


func part(name_: String) -> MeshInstance3D:
	return skeleton.get_node_or_null(name_) as MeshInstance3D


## "Walk" is this person's own walk, "Idle" their own way of standing.
func own(clip: String) -> String:
	var mine: Dictionary = entry.get("motions", {})
	return mine.get(clip, clip)


## Feet keep pace with the ground: gaits run at the speed the body really moves.
func _process(delta: float) -> void:
	if player == null: return
	_feel_in -= delta
	if _feel_in <= 0.0:
		_feel_in = randf_range(.35, .55)
		_feel_sky()
	if not _open.is_equal_approx(_open_to):
		_open = _open.lerp(_open_to, 1.0 - exp(-delta * 5.0))
		for mi in _skins: mi.set_instance_shader_parameter("opening", _open)
	var here := get_global_transform_interpolated().origin
	if _was != Vector3.INF and delta > 0.0:
		var v := Vector2(here.x - _was.x, here.z - _was.z).length() / delta
		if v < 14.0: _pace = lerpf(_pace, v, 1.0 - exp(-delta * 9.0))
	_was = here
	var clip := String(player.current_animation)
	if player.speed_scale == 0.0: return
	if People.GAITS.has(clip) and _pace > .15:
		player.speed_scale = clampf(_pace / (float(People.GAITS[clip]) * skeleton.motion_scale * size), .55, 1.9)
	else:
		player.speed_scale = 1.0


## Rays up and around find where the sky gets in: all round in a field, down a street, through a hall's windows.
const FEELERS: Array[Vector3] = [Vector3(0, 1, 0), Vector3(.7, .7, 0), Vector3(-.7, .7, 0), Vector3(0, .7, .7), Vector3(0, .7, -.7), Vector3(.68, .26, .68), Vector3(-.68, .26, .68), Vector3(.68, .26, -.68), Vector3(-.68, .26, -.68)]

func _feel_sky() -> void:
	if not is_inside_tree() or not is_visible_in_tree(): return
	var at := global_position + Vector3.UP * 1.5
	if at.distance_squared_to(_felt_at) < .16: return
	var first := _felt_at == Vector3.INF
	_felt_at = at
	var space := get_world_3d().direct_space_state
	if space == null: return
	var way := Vector3.ZERO
	var sky := 0.0
	var all := 0.0
	for d in FEELERS:
		var share := .35 + .65 * d.normalized().y
		var q := PhysicsRayQueryParameters3D.create(at, at + d * 16.0, 1)
		var hit := space.intersect_ray(q)
		var seen := 1.0 if hit.is_empty() else clampf((hit.position.distance_to(at) - 3.0) / 13.0, 0.0, 1.0) * .35
		way += d.normalized() * share * seen
		sky += share * seen
		all += share
	var w := sky / all
	_open_to = Vector4(way.x, way.y + .12, way.z, clampf(w * 1.15, .0, 1.0))
	if first:
		_open = _open_to
		for mi in _skins: mi.set_instance_shader_parameter("opening", _open)
