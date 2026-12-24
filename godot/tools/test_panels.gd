extends Node
func f(n: int) -> void:
	for i in n: await get_tree().process_frame

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	Game.use_test_save_root("panel_check")
	var main = load("res://scenes/main.tscn").instantiate()
	get_parent().add_child.call_deferred(main)
	await f(20)
	main.menus._start(true)
	await f(20)
	var sub: Subtitles = main.subtitles
	while sub.is_busy(): sub._next()
	Sim.world.flags.estate.done.ondol = true
	Sim.world.flags.estate.done.avenue = true
	main.get_node("EstateProjects").previous = ""
	var original := get_viewport().get_camera_3d()
	var shots := []
	var seen := {}
	for q in Data.quests:
		for line in Data.resolve_lines(q.outro):
			if line.has("cut"): shots.append(line)
	var rendered := DisplayServer.get_name() != "headless"
	for line in shots:
		Events.subtitles_requested.emit([line])
		await f(2)
		assert(get_tree().paused and sub.panel.visible)
		var pose: String = line.cut.pose
		if rendered and not seen.has(pose):
			sub.panel.animate(.93)
			await f(16)
			await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png("/private/tmp/panel-"+pose+".png")
		seen[pose]=true
		sub.skip_scene()
		assert(not get_tree().paused and get_viewport().get_camera_3d()==original)
		await f(1)
	Events.subtitles_requested.emit(shots)
	var before := Sim.world.clock.tick
	Input.action_press("next_banter")
	await f(2)
	Input.action_release("next_banter")
	assert(sub.current().cut.pose=="javier" and before==Sim.world.clock.tick)
	var esc := InputEventKey.new()
	esc.keycode = KEY_ESCAPE
	esc.pressed = true
	Input.parse_input_event(esc)
	await f(3)
	esc.pressed = false
	Input.parse_input_event(esc)
	assert(sub.current().cut.id=="flattery" and not main.menus.is_open())
	while sub.is_busy(): sub.skip_scene()
	await f(12)
	assert(not get_tree().paused and Sim.world.clock.tick>before)
	main.queue_free()
	# Let the audio driver release its looping streams before closing the
	# standalone renderer. The game normally keeps them alive across scenes.
	if rendered:
		Audio.set_process(false)
		for child in Audio.get_children():
			if child is AudioStreamPlayer or child is AudioStreamPlayer3D:
				child.stop()
				child.stream = null
		await get_tree().create_timer(.25).timeout
	await f(6)
	print("PASS ", shots.size()," shots, ",seen.size()," poses and scene skip")
	get_tree().quit()
