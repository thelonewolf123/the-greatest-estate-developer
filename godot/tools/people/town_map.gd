extends Node
## Draws the walking map of the town as Ways reads it (black is solid), 40 cm to a pixel, north up:
##   godot --headless --path . res://tools/people/town_map.tscn -- /tmp/town.png [novel|open]

func _ready() -> void:
	RenderingServer.render_loop_enabled = false
	Game.use_test_save_root("map")
	var args := OS.get_cmdline_user_args()
	var main: Node = load("res://scenes/main.tscn").instantiate()
	get_parent().add_child.call_deferred(main)
	for i in 20: await get_tree().physics_frame
	Game.mode = "open" if "open" in args else "novel"
	main._start(true)
	for i in 90: await get_tree().physics_frame
	var m: Ways.Map = Ways.here._maps[0]
	for y in m.tiles.y:
		for x in m.tiles.x: Ways.here._read(m, Vector2i(x, y))
	var im := Image.create(m.cols, m.rows, false, Image.FORMAT_L8)
	for y in m.rows:
		for x in m.cols: im.set_pixel(x, y, Color.BLACK if m.solid[y * m.cols + x] else Color.WHITE)
	im.save_png(args[0])
	get_tree().quit()
