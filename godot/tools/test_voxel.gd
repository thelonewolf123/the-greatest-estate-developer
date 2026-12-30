extends Node
func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	Game.use_test_save_root("voxel")
	var main = load("res://scenes/main.tscn").instantiate()
	get_parent().add_child.call_deferred(main)
	for i in 20: await get_tree().process_frame
	main.menus._start(true)
	for i in 30: await get_tree().process_frame
	var t := Time.get_ticks_msec()
	for i in 90: await get_tree().process_frame
	print("Frame ms ", (Time.get_ticks_msec()-t)/90.0," draws ",Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)," primitives ",Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME))
	get_viewport().get_texture().get_image().save_png("/private/tmp/estate-view.png")
	get_tree().quit()
