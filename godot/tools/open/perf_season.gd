extends Node
# Draw calls and script time at the same spots in Season One, to compare with play_side's "perf".
func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	RenderingServer.render_loop_enabled = false
	Game.use_test_save_root("perf_season_%d" % OS.get_process_id())
	var main: Node = load("res://scenes/main.tscn").instantiate()
	get_parent().add_child.call_deferred(main)
	for i in 20: await get_tree().physics_frame
	Game.mode = "season"
	main._start(true)
	for i in 60: await get_tree().physics_frame
	var p: Player = main.player
	for row in [["square", Vector3(-48, 6.3, 28)], ["street", Vector3(-48, 6.3, 60)], ["inside the Stag", Vector3(-48, 6.3, 6)], ["river", Vector3(-150, 8, 61)]]:
		p.teleport(row[1])
		for i in 180: await get_tree().physics_frame
		RenderingServer.render_loop_enabled = true
		for i in 3: await RenderingServer.frame_post_draw
		print("SEASON %s: process %.2f ms, nodes %d, draw calls %d, triangles %dk" % [row[0], Performance.get_monitor(Performance.TIME_PROCESS) * 1000, Performance.get_monitor(Performance.OBJECT_NODE_COUNT),
			RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME) / 1000])
		RenderingServer.render_loop_enabled = false
	get_tree().quit()
