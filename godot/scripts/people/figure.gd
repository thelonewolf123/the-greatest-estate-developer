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

var makeshift := false                    ## dressed from what was at hand: the right body has not been fetched yet

var _skins: Array[GeometryInstance3D] = []
var _open := Vector4(0, 1, 0, 1)
var _open_to := Vector4(0, 1, 0, 1)
var _feel_in := 0.0
var _felt_at := Vector3.INF
var _was := Vector3.INF
var _pace := 0.0
var _far := 0                             ## 0 near enough to talk, 1 across a street, 2 down the valley, 3 out of sight
var _under: MeshInstance3D                ## the dark between their feet and the floor
var _lift := 0.0                          ## how far the paving stands above the ground they walk on
var _up: Node3D
var _owed := 0.0                          ## seconds the motions still have to catch up
var _beat := 0


func build(who: String, height := 0.0) -> bool:
	id = who
	entry = People.cast()[who]
	var made: Array = entry.get("parts", [who])
	if made.size() > 1:
		var here := People.stand_in(made)
		makeshift = here != made
		made = here
	var scene := load(People.file(made[0] + ".glb")) as PackedScene
	if scene == null:
		push_warning("Figure: '%s' has no model" % who)
		return false
	var root := scene.instantiate() as Node3D
	add_child(root)
	_up = root
	skeleton = root.find_children("*", "Skeleton3D", true, false)[0]
	skeleton.name = "Skeleton3D"
	var tall := float(entry.height)
	if made.size() > 1:
		_put_on_head(made[1], made[0])
		tall = float(People.parts()[made[0]].height)
		if height <= 0.0: height = float(entry.height)
	if height > 0.0:
		size = height / tall
		root.scale = Vector3.ONE * size
	skeleton.motion_scale = skeleton.get_bone_global_rest(skeleton.find_bone("hips")).origin.y / People.HIPS
	for mi: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
		if mi.name == "Beard" and entry.get("shaven", false):
			mi.free()
			continue
		for i in mi.mesh.get_surface_count():
			mi.set_surface_override_material(i, People.material(who, mi.mesh.surface_get_material(i).resource_name))
		if mi.name in ["Eyes", "Face", "Beard"] and entry.get("crowd", false): mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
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
	_under = MeshInstance3D.new()
	_under.mesh = patch()
	_under.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_under.visible = false
	add_child(_under)
	face = FaceRig.new()
	face.name = "Expression"
	face.figure = self
	add_child(face)
	return true


## The head was cut for the same frame as the body, so its meshes simply join the body's skeleton.
func _put_on_head(which: String, wears: String) -> void:
	var scene := load(People.file(which + ".glb")) as PackedScene
	if scene == null:
		push_warning("Figure: no head '%s'" % which)
		return
	var other: Node3D = scene.instantiate()
	var bones: Skeleton3D = other.find_children("*", "Skeleton3D", true, false)[0]
	for e in ["eye_L", "eye_R"]:
		var i := skeleton.find_bone(e)
		skeleton.set_bone_rest(i, bones.get_bone_rest(bones.find_bone(e)))
		skeleton.set_bone_pose_position(i, bones.get_bone_rest(bones.find_bone(e)).origin)
	for mi: MeshInstance3D in bones.find_children("*", "MeshInstance3D", true, false):
		bones.remove_child(mi)
		mi.owner = null
		skeleton.add_child(mi)
		mi.skeleton = NodePath("..")
	other.free()
	# Under a wimple or a headscarf the hair is painted on the scalp; the locks would poke through.
	if part("Hair") != null and People.parts()[wears].headgear == "hood" and not People.LOCKS_OUT.has(wears): part("Hair").visible = false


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


static var _patch_mesh: PlaneMesh

static func patch() -> Mesh:
	if _patch_mesh == null:
		_patch_mesh = PlaneMesh.new()
		_patch_mesh.size = Vector2(1.75, 1.75)
		var m := ShaderMaterial.new()
		m.shader = load(People.DIR + "contact.gdshader")
		m.render_priority = 9                 # after the paving, which is drawn as a see-through layer
		_patch_mesh.material = m
	return _patch_mesh


## Lay the patch on whatever they stand on.
func _touch(space: PhysicsDirectSpaceState3D) -> void:
	var foot := global_position
	var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(foot + Vector3.UP * .5, foot + Vector3.DOWN * .5, 1))
	_under.visible = not hit.is_empty() and _far < 2
	if hit.is_empty(): return
	var up: Vector3 = hit.normal
	var side := up.cross(Vector3.BACK).normalized()
	_under.top_level = false
	_lift = paving(foot) if up.y > .99 else 0.0
	_under.global_transform = Transform3D(Basis(side, up, side.cross(up)).scaled(Vector3.ONE * size), Vector3(foot.x, hit.position.y + _lift, foot.z) + up * .012)
	_under.set_instance_shader_parameter("strength", lerpf(1.0, .85, _open_to.w))


## Streets are walked as flat ground, but the cobbles are laid in a crown a few centimetres above it
## (asset-src/realism/grounds.py, streets). Without this, everybody in town stands with their toes in the paving.
static func paving(at: Vector3) -> float:
	if Game.world == null: return 0.0
	var best := 0.0
	for s: Array in Game.world.meta.get("streets", []):
		var x := absf(at.x - s[0])
		var z := absf(at.z - s[1])
		var inside := minf(s[2] * .5 - x, s[3] * .5 - z)
		if inside <= 0.0 or absf(at.y - (9.0 if s[0] < -200.0 else 6.0)) > .12: continue
		var along: bool = s[3] > s[2]
		var crown := 1.0 - pow((x if along else z) / ((s[2] if along else s[3]) * .5), 2.0) if minf(s[2], s[3]) <= 13.0 else 0.0
		best = maxf(best, .012 + .055 * clampf(inside / .9, 0.0, 1.0) * (.55 + .45 * crown))
	return best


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
		_step_back()
	if _far > 0:
		_owed += delta
		_beat += 1
		if _beat % [1, 2, 4, 8][_far] == 0:
			player.advance(_owed)
			_owed = 0.0
	if not _open.is_equal_approx(_open_to):
		_open = _open.lerp(_open_to, 1.0 - exp(-delta * 5.0))
		for mi in _skins: mi.set_instance_shader_parameter("opening", _open)
	if not is_equal_approx(_up.position.y, _lift): _up.position.y = lerpf(_up.position.y, _lift, 1.0 - exp(-delta * 8.0))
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


## Nobody can see an eyelid from forty paces: further off, fewer moves a second and no face to run.
const EYES_TO := 24.0

func _step_back() -> void:
	var cam := get_viewport().get_camera_3d()
	var off := cam.global_position.distance_to(global_position) if cam != null else 0.0
	var now := 0 if off < 15.0 else (1 if off < 34.0 else 2)
	if off > 6.0 and not cam.is_position_in_frustum(global_position + Vector3.UP) and not cam.is_position_in_frustum(global_position): now = 3
	if part("Eyes") != null: part("Eyes").visible = off < EYES_TO
	if now == _far: return
	if _far == 0: _owed = 0.0
	_far = now
	player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_IDLE if now == 0 else AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	face.set_process(now == 0)
	gaze.active = now == 0


## Rays up and around find where the sky gets in: all round in a field, down a street, through a hall's windows.
const FEELERS: Array[Vector3] = [Vector3(0, 1, 0), Vector3(.7, .7, 0), Vector3(-.7, .7, 0), Vector3(0, .7, .7), Vector3(0, .7, -.7), Vector3(.68, .26, .68), Vector3(-.68, .26, .68), Vector3(.68, .26, -.68), Vector3(-.68, .26, -.68)]

func _feel_sky() -> void:
	if not is_inside_tree() or not is_visible_in_tree(): return
	var at := global_position + Vector3.UP * 1.5
	var space := get_world_3d().direct_space_state
	if space == null: return
	_touch(space)
	if at.distance_squared_to(_felt_at) < .16: return
	var first := _felt_at == Vector3.INF
	_felt_at = at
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
