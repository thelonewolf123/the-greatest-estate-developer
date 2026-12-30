extends Node3D
## Everyone in the cast list stands up, moves, blinks, talks and shows a mood.

func _ready() -> void:
	var bad := 0
	for id: String in People.cast():
		var model := CreatureModel.new()
		add_child(model)
		model.setup("res://assets/models/citizens/%s.glb" % id, 0.0)
		var ok := model.figure != null and model.figure.skeleton != null
		for clip in ["Idle", "Walk", "Run", "Death", "Sleep", "Work", "Talk", "Eat"]: ok = ok and model.has_anim(clip)
		model.play("Run")
		var face := model.find_child("Expression", true, false) as FaceRig
		ok = ok and face != null and face.mesh.find_blend_shape_by_name("Blink") >= 0 and face.mesh.find_blend_shape_by_name("Open") >= 0
		for mi: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
			for i in mi.mesh.get_surface_count(): ok = ok and mi.get_active_material(i) is ShaderMaterial
		var who := str(face.names[0]) if ok else ""
		var jaw := 0.0
		var smile := 0.0
		Events.dialogue_line_shown.emit({"speaker": who, "text": "Money? How much money, exactly, and when can I have it?", "mood": "grin"})
		var until := Time.get_ticks_msec() + 2500
		while Time.get_ticks_msec() < until and not (jaw > .08 and smile > .1):
			await get_tree().process_frame
			if ok:
				jaw = maxf(jaw, face.mesh.get_blend_shape_value(face._index.Open))
				smile = maxf(smile, face.mesh.get_blend_shape_value(face._index.Smile))
		Events.dialogue_finished.emit(self)
		var tall: float = model.figure.skeleton.get_bone_global_pose(model.figure.skeleton.find_bone("head")).origin.y
		var fits := tall > .6 * float(model.figure.entry.height)
		if not (ok and jaw > .08 and smile > .1 and fits):
			bad += 1
			print("FAIL ", id, " parts %s jaw %.2f smile %.2f head %.2f" % [ok, jaw, smile, tall])
		else: print("PASS ", id)
		model.queue_free()
	await get_tree().process_frame
	get_tree().quit(1 if bad else 0)
