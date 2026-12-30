extends Node
func frames(n: int) -> void:
	for i in n: await get_tree().process_frame

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	Game.use_test_save_root("grove_render")
	var main = load("res://scenes/main.tscn").instantiate()
	get_parent().add_child.call_deferred(main)
	await frames(8)
	Game.mode = "novel"
	main.menus._start(true)
	await frames(12)
	# The novel opens on the Seoul prologue, which holds Lloyd still: start after it.
	main.story.debug_jump("contract")
	for c in main.get_children():
		if c is PrologueSet: c._show(false)
	for i in 400:
		if not main.dialogue.is_open() and not main.player.input_locked: break
		Input.action_press("advance"); await frames(2); Input.action_release("advance"); await frames(4)
	var groves = main.get_node("GroveWalk")
	var trail = main.get_node("Wayfinding")
	main.rig.first_person = false
	var camera := Camera3D.new()
	main.add_child(camera)
	camera.current = true
	camera.fov = 52
	for ui in main.get_children():
		if ui is CanvasLayer: ui.hide()
	var render := DisplayServer.get_name() != "headless"
	for i in groves.trees.size():
		var target: Vector3 = groves.trees[i].global_position
		assert(not main.nav.find_path(main.world.place_position("road"),target).is_empty())
		main.player.teleport(target+Vector3(0,.5,3))
		await frames(5)
		assert(Game.flag("grove_"+str(i)))
		var reward := int(Powers.stats().rp)
		await frames(2)
		assert(reward == int(Powers.stats().rp))
		if render:
			main.daynight.skip_to([18.4,10.0,19.4,23.0,7.5][i])
			var offset: Vector3 = [Vector3(3,2.3,16),Vector3(12,5,0),Vector3(-14,4,3),Vector3(-11,2,-10),Vector3(7,4,14)][i]
			camera.position = target + offset
			camera.position.y = maxf(camera.position.y,main.world.height_at(camera.position.x,camera.position.z)+2.25)
			camera.look_at(target+Vector3.UP*5.5)
			await frames(45)
			await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png("/private/tmp/grove%d.png"%i)
	main.player.teleport(main.world.place_position("road")+Vector3.UP)
	await frames(6)
	Input.action_press("lens")
	await frames(3)
	Input.action_release("lens")
	await frames(2)
	assert(trail.remaining > 0 and trail._trail.visible_instance_count > 0)
	assert(main.world.footing(main.world.place_position("manor"))=="step_wood")
	assert(main.world.footing(Vector3(0,-3,0))=="step_water")
	print("PASS five discoveries, paths, one-shot rewards, footing and guidance")
	get_tree().quit()
