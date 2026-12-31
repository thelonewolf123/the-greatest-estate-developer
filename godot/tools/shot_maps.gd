extends Node
## Renders ValleyMap on a dark screen to a PNG.
##   godot --rendering-driver opengl3 --path . res://tools/shot_maps.tscn --resolution 1600x900 -- /tmp/valley.png
var out := "/tmp/valley.png"
var main


func f(n: int) -> void:
	for i in n:
		await get_tree().process_frame


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	var args := OS.get_cmdline_user_args()
	if args.size() > 0:
		out = args[0]
	get_tree().root.get_node("Game").use_test_save_root("shot_maps")
	main = load("res://scenes/main.tscn").instantiate()
	get_parent().add_child.call_deferred(main)
	await f(30)
	Game.mode = "novel"
	main.menus._start(true)
	await f(10)

	var view := get_viewport().get_visible_rect().size
	var layer := CanvasLayer.new()
	layer.layer = 100
	add_child(layer)
	var bg := ColorRect.new()
	bg.color = Color("#101418")
	bg.position = Vector2.ZERO
	bg.size = view
	bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(bg)

	var map := ValleyMap.new()
	map.size = Vector2(860.0, 860.0)
	map.position = (view - Vector2(860.0, 860.0)) * 0.5
	map.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(map)
	var t0 := Time.get_ticks_msec()
	map.refresh()
	print("VALLEY_MAP refresh %d ms" % (Time.get_ticks_msec() - t0))
	var player_at := Vector2(60.0, 80.0)
	var goal_at := Vector2(120.0, 50.0)
	var look := goal_at - player_at
	map.set_player(player_at, atan2(-look.x, -look.y))
	map.set_goal(goal_at, true)
	await f(20)
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	img.save_png(out)
	print("SAVED ", out, " ", img.get_size())
	get_tree().quit()
