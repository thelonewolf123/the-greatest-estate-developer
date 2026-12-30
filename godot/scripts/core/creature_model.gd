class_name CreatureModel
extends Node3D

## Loads an animated .glb character, normalises it to a target height and
## plays its animations by short name ("CharacterArmature|Idle" -> "Idle").

const LOOP_PREFIXES: Array[String] = ["Idle", "Walk", "Run", "Gallop"]

var current: String = ""

var _instance: Node3D = null
var _player: AnimationPlayer = null
var _lookup: Dictionary[String, String] = {}
var _after: String = ""
var _after_blend: float = 0.2
var _one_shot: String = ""
var _one_shot_full: String = ""


## Materials that never get an ink outline (small eye/mouth details).
const NO_OUTLINE: Array[String] = ["Shine", "Pupil", "Iris", "Mouth"]
const OUTLINE_WIDTH := 0.006  ## metres at the model's final size


## The cast's sleeve turnbacks are open tubes wider than the wrist, which left
## a gap of daylight between cuff and hand. A tapered liner on each forearm
## closes it, in the turnback's own cloth (linen for Lloyd, coat for Javier).
func _close_cuffs(cast_name: String) -> void:
	var skeletons := _instance.find_children("*", "Skeleton3D", true, false)
	if skeletons.is_empty():
		return
	var skeleton := skeletons[0] as Skeleton3D
	var want := "Coat" if cast_name == "Javier" else "Linen"
	var cloth: Material = null
	for mi in _mesh_instances(_instance):
		for i in mi.mesh.get_surface_count():
			var m := mi.get_active_material(i)
			if m != null and m.resource_name == want:
				cloth = m
	for side in ["L", "R"]:
		var bone := skeleton.find_bone("forearm_" + side)
		if bone < 0:
			continue
		var attach := BoneAttachment3D.new()
		attach.bone_name = "forearm_" + side
		skeleton.add_child(attach)
		var liner := MeshInstance3D.new()
		var cyl := CylinderMesh.new()
		cyl.top_radius = 0.026      # towards the hand (+Y down the bone)
		cyl.bottom_radius = 0.04
		cyl.height = 0.046
		cyl.radial_segments = 20
		cyl.rings = 1
		cyl.cap_top = false
		liner.mesh = cyl
		liner.position = Vector3(0, 0.214, 0.004)
		if cloth != null:
			liner.material_override = cloth
		attach.add_child(liner)


## toon = anime cel shading: banded diffuse, toon specular and an inverted-hull
## ink outline in a darkened shade of each material.
func setup(path: String, height: float, tint: Dictionary = {}, toon: bool = false) -> void:
	if not ResourceLoader.exists(path):
		push_warning("CreatureModel: missing model '%s'" % path)
		return
	var scene := load(path) as PackedScene
	if scene == null:
		push_warning("CreatureModel: '%s' is not a PackedScene" % path)
		return
	_instance = scene.instantiate() as Node3D
	if _instance == null:
		push_warning("CreatureModel: '%s' has no Node3D root" % path)
		return
	add_child(_instance)

	var box := _measure(_instance)
	if box.size.y > 0.001:
		var s := height / box.size.y
		_instance.scale = Vector3.ONE * s
		_instance.position = Vector3(_instance.position.x, -box.position.y * s, _instance.position.z)

	var cast_name := str({"lloyd": "Lloyd", "javier": "Javier"}.get(path.get_file().get_basename(), ""))
	if not cast_name.is_empty():
		for mi in _mesh_instances(_instance):
			if mi.get_blend_shape_count() > 0:
				var expression := preload("res://scripts/core/cast_expression.gd").new()
				expression.name = "Expression"
				mi.add_child(expression)
				expression.bind(mi, cast_name)
	else:
		_tint(_instance, tint)
	if toon:
		_toon(_instance, _instance.scale.x, not cast_name.is_empty())
	if "/citizens/" in path:
		_paint_costume()
	if not cast_name.is_empty():
		_close_cuffs(cast_name)
	_find_player(_instance)


func play(names: Variant, blend: float = 0.2, speed: float = 1.0) -> void:
	var short := _resolve(names)
	if short == "" or short == current:
		return
	var full: String = _lookup[short]
	_apply_loop(full, short)
	_player.play(full, blend, speed)
	current = short
	_one_shot = ""
	_one_shot_full = ""


func play_once(names: Variant, after: String = "Idle", blend: float = 0.12) -> void:
	var short := _resolve(names)
	if short == "":
		return
	if short == current and _one_shot == short:
		return
	var full: String = _lookup[short]
	var anim := _player.get_animation(full)
	if anim != null:
		anim.loop_mode = Animation.LOOP_NONE
	_after = after
	_after_blend = blend
	_one_shot = short
	_one_shot_full = full
	_player.play(full, blend, 1.0)
	current = short


func has_anim(short: String) -> bool:
	return _lookup.has(short)


## Pause or resume the current animation without changing which clip is
## selected (speed_scale 0 freezes on the current frame).
func set_paused(value: bool) -> void:
	if _player != null:
		_player.speed_scale = 0.0 if value else 1.0


func _on_animation_finished(anim_name: StringName) -> void:
	if _one_shot == "":
		return
	if String(anim_name) != _one_shot_full:
		return
	var finished := _one_shot
	_one_shot = ""
	_one_shot_full = ""
	if finished == "Death":
		# LOOP_NONE leaves the player on the final pose.
		return
	if _after != "" and has_anim(_after):
		play(_after, _after_blend, 1.0)


func _resolve(names: Variant) -> String:
	if _player == null:
		return ""
	var list: Array = names if names is Array else [names]
	for entry in list:
		var short := String(entry)
		if _lookup.has(short):
			return short
	return ""


func _apply_loop(full: String, short: String) -> void:
	var anim := _player.get_animation(full)
	if anim == null:
		return
	anim.loop_mode = Animation.LOOP_LINEAR if _is_looping(short) else Animation.LOOP_NONE


func _is_looping(short: String) -> bool:
	for prefix in LOOP_PREFIXES:
		if short.begins_with(prefix):
			return true
	return false


func _find_player(root: Node3D) -> void:
	_player = root.find_child("AnimationPlayer", true, false) as AnimationPlayer
	if _player == null:
		return
	_lookup.clear()
	for full in _player.get_animation_list():
		var full_name := String(full)
		var cut := full_name.rfind("|")
		var short := full_name.substr(cut + 1) if cut >= 0 else full_name
		if not _lookup.has(short):
			_lookup[short] = full_name
	if not _player.animation_finished.is_connected(_on_animation_finished):
		_player.animation_finished.connect(_on_animation_finished)


func _tint(root: Node3D, tint: Dictionary) -> void:
	if tint.is_empty():
		return
	for mi in _mesh_instances(root):
		if mi.mesh == null:
			continue
		for i in mi.mesh.get_surface_count():
			var mat := mi.get_active_material(i) as BaseMaterial3D
			if mat == null:
				continue
			if not tint.has(mat.resource_name):
				continue
			var value := String(tint[mat.resource_name])
			var dup := mat.duplicate() as BaseMaterial3D
			if value.begins_with("="):
				dup.albedo_color = Color(value.substr(1))
				dup.albedo_texture = null
			else:
				dup.albedo_color = dup.albedo_color * Color(value)
			mi.set_surface_override_material(i, dup)


func _toon(root: Node3D, model_scale: float, detailed: bool) -> void:
	for mi in _mesh_instances(root):
		if mi.mesh == null:
			continue
		for i in mi.mesh.get_surface_count():
			var mat := mi.get_active_material(i) as BaseMaterial3D
			if mat == null:
				continue
			var dup := mat.duplicate() as BaseMaterial3D
			dup.diffuse_mode = BaseMaterial3D.DIFFUSE_TOON
			dup.specular_mode = BaseMaterial3D.SPECULAR_TOON
			dup.roughness = maxf(dup.roughness, 0.55)
			dup.rim_enabled = true
			dup.rim = 0.35
			dup.rim_tint = 0.6
			# Preserve fine lash lines and tailoring. A full-size inverted hull
			# obscures the eyes and individual hair strands on the two leads.
			if detailed:
				dup.diffuse_mode = BaseMaterial3D.DIFFUSE_BURLEY
				dup.specular_mode = BaseMaterial3D.SPECULAR_SCHLICK_GGX
				dup.rim = 0.16
			elif not NO_OUTLINE.has(mat.resource_name):
				var ink := StandardMaterial3D.new()
				ink.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
				ink.cull_mode = BaseMaterial3D.CULL_FRONT
				ink.grow = true
				ink.grow_amount = OUTLINE_WIDTH / maxf(model_scale, 0.0001)
				var c := dup.albedo_color
				ink.albedo_color = Color(c.r * 0.22, c.g * 0.2, c.b * 0.2)
				dup.next_pass = ink
			mi.set_surface_override_material(i, dup)


func _measure(root: Node3D) -> AABB:
	var box := AABB()
	var has_bounds := false
	for mi in _mesh_instances(root):
		var xf := _relative_transform(mi, root)
		var b: AABB = xf * mi.get_aabb()
		if has_bounds:
			box = box.merge(b)
		else:
			box = b
			has_bounds = true
	return box


func _mesh_instances(node: Node) -> Array[MeshInstance3D]:
	var out: Array[MeshInstance3D] = []
	if node is MeshInstance3D:
		out.append(node as MeshInstance3D)
	for child in node.get_children():
		out.append_array(_mesh_instances(child))
	return out


## Transform of `node` relative to `root`, without relying on global_transform
## (the model is instantiated off-tree).
func _relative_transform(node: Node3D, root: Node3D) -> Transform3D:
	if node == root:
		return Transform3D.IDENTITY
	var t := node.transform
	var p := node.get_parent()
	while p != null and p != root:
		if p is Node3D:
			t = (p as Node3D).transform * t
		p = p.get_parent()
	return t

# Preserve the eyes, metal glints and live facial shapes. Brushwork follows
# the skinned surface instead of sliding over it in world coordinates.
func _paint_costume() -> void:
	for mi in _mesh_instances(_instance):
		for i in mi.mesh.get_surface_count():
			var src := mi.get_active_material(i) as StandardMaterial3D
			if not src or src.albedo_texture: continue
			if src.resource_name not in ["Tress0","Tress1","Tress2","Coat","Breeches","Waistcoat","Facing","Linen","Tunic","Trousers","Hair","Folded hem","BootLeather"]: continue
			var paint := ShaderMaterial.new()
			paint.resource_name = src.resource_name
			paint.shader = preload("res://assets/shaders/painted.gdshader")
			paint.set_shader_parameter("moves",1.0)
			paint.set_shader_parameter("dab",3.4)
			paint.set_shader_parameter("tint",src.albedo_color)
			mi.set_surface_override_material(i,paint)
