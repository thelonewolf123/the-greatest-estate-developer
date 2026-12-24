extends Node3D
# Run each imported clip in isolation, sampling the entire pose at 60 Hz.
var failed := 0
func check(ok: bool, what: String) -> void:
	print(("PASS " if ok else "FAIL ")+what)
	if not ok: failed += 1

func _ready() -> void:
	for id in ["lloyd","javier","citizen_human"]:
		var model := CreatureModel.new()
		add_child(model)
		model.setup("res://assets/models/citizens/%s.glb"%id,1.85)
		var rig: Skeleton3D = model.find_children("*","Skeleton3D",true,false)[0]
		var player := model._player
		player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
		for clip in model._lookup:
			if clip == "RESET": continue
			player.stop()
			model.current = ""
			model.play(clip,0)
			player.advance(0)
			var duration := player.current_animation_length
			var initial: Array[Transform3D] = []
			for b in rig.get_bone_count(): initial.append(rig.get_bone_global_pose(b))
			var frames := ceili(duration*60)
			var changed := 0
			var valid := frames > 0
			for frame in frames:
				player.advance(duration/frames)
				var moved := false
				for b in rig.get_bone_count():
					var pose := rig.get_bone_global_pose(b)
					valid = valid and pose.is_finite()
					if not pose.is_equal_approx(initial[b]): moved = true
				if moved: changed += 1
			check(valid and changed>frames/3,"%s %s • %d/%d frames differ from start" % [id,clip,changed,frames])
		check(model._lookup.size() >= (9 if id=="lloyd" else 8),id+" clip inventory")
		model.free()
	for id in ["Ppodong","Bangul","wild_ant"]:
		var creature := preload("res://scripts/world/estate_creature.gd").new()
		add_child(creature)
		creature.build(id)
		var part: Node3D = (creature.legs+creature.segments)[0]
		var start := part.position
		for i in 30: creature._process(1.0/60)
		check(part.position.distance_to(start)>.001,id+" procedural motion")
		creature.free()
	get_tree().quit(1 if failed else 0)
