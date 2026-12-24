extends Node3D

func _ready() -> void:
	for id in ["lloyd", "javier"]:
		var model := CreatureModel.new()
		add_child(model)
		model.setup("res://assets/models/citizens/%s.glb" % id, 1.85, {}, true)
		for clip in ["Idle","Walk","Run","Death","Sleep","Work","Talk","Eat"]:
			assert(model.has_anim(clip), id + " missing " + clip)
		model.play("Run")
		var control := model.find_child("Expression", true, false)
		assert(control != null, id + " has no facial controls")
		var mesh := control.get_parent() as MeshInstance3D
		var index := mesh.find_blend_shape_by_name("Reaction")
		var blink := mesh.find_blend_shape_by_name("Blink")
		assert(index >= 0 and blink >= 0)
		assert(is_zero_approx(mesh.get_blend_shape_value(blink)))
		Events.dialogue_line_shown.emit({"speaker": id.capitalize(), "text": "Money?"})
		for i in 24:
			await get_tree().process_frame
		assert(mesh.get_blend_shape_value(index) > 0.9)
		Events.dialogue_finished.emit(self)
		for i in 24:
			await get_tree().process_frame
		assert(is_zero_approx(mesh.get_blend_shape_value(index)))
		control.time_to_blink = 0.105
		await get_tree().process_frame
		assert(mesh.get_blend_shape_value(blink) > 0.7)
		print("PASS ", id, " rig, reaction and blink")
		model.queue_free()
	await get_tree().process_frame
	get_tree().quit()
