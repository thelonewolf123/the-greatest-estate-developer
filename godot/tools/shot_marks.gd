extends Node
## Renders every Emote kind on a row of heads and three Brush words, then saves a PNG.
## Run: godot --rendering-driver opengl3 --path . res://tools/shot_marks.tscn --resolution 1600x900 -- /tmp/marks.png


class Board extends Control:
	var heads: Array[Rect2] = []

	func _draw() -> void:
		for r in heads:
			var pts := PackedVector2Array()
			for i in 36:
				var a := TAU * float(i) / 36.0
				pts.append(r.get_center() + Vector2(cos(a) * r.size.x * 0.5, sin(a) * r.size.y * 0.5))
			draw_colored_polygon(pts, Color("#f0c9a8"))
			var loop := PackedVector2Array(pts)
			loop.append(pts[0])
			draw_polyline(loop, Color("#8a6650"), 3.0, true)


func _follow_for(rect: Rect2) -> Callable:
	return func() -> Rect2: return rect


func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	var out := "/tmp/marks.png"
	if args.size() > 0:
		out = args[0]
	DirAccess.make_dir_recursive_absolute(out.get_base_dir())

	var layer := CanvasLayer.new()
	add_child(layer)

	var bg := ColorRect.new()
	bg.color = Color("#b9c7cf")
	bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	bg.anchor_right = 1.0
	bg.anchor_bottom = 1.0
	layer.add_child(bg)

	var kinds: Array = Emote.KINDS
	var heads: Array[Rect2] = []
	for i in kinds.size():
		var cx := 0.0
		var cy := 0.0
		if i < 5:
			cx = 200.0 + 300.0 * float(i)
			cy = 175.0
		else:
			cx = 350.0 + 300.0 * float(i - 5)
			cy = 450.0
		heads.append(Rect2(cx - 65.0, cy - 85.0, 130.0, 170.0))

	var board := Board.new()
	board.mouse_filter = Control.MOUSE_FILTER_IGNORE
	board.anchor_right = 1.0
	board.anchor_bottom = 1.0
	board.heads = heads
	layer.add_child(board)

	for i in heads.size():
		Emote.put(layer, str(kinds[i]), _follow_for(heads[i]))

	Brush.burst(layer, "SLAM", Vector2(300.0, 790.0))
	Brush.burst(layer, "WHOOSH", Vector2(800.0, 790.0))
	Brush.burst(layer, "GRIN", Vector2(1300.0, 790.0))

	for i in 40:
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	img.save_png(out)
	print("saved ", out, " ", img.get_size())
	get_tree().quit()
