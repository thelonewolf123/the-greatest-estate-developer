extends Node
## Shows FocusLines, a tilted PageFrame and three Plates on a grey screen and
## saves a PNG.
## Run: godot --rendering-driver opengl3 --path . res://tools/shot_plates.tscn --resolution 1600x900 -- /tmp/plates.png

const BACKDROP_COLOR := Color("#808080")


func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	var out := "/tmp/plates.png"
	if args.size() > 0:
		out = args[0]
	DirAccess.make_dir_recursive_absolute(out.get_base_dir())

	var bg := ColorRect.new()
	bg.color = BACKDROP_COLOR
	bg.anchor_right = 1.0
	bg.anchor_bottom = 1.0
	bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(bg)

	var lines := FocusLines.new()
	add_child(lines)
	lines.show_lines(Vector2(0.5, 0.44), Color("#101418"), 1.0)

	var frame := PageFrame.new()
	add_child(frame)
	frame.open()
	frame.tilt = 24.0

	var entries := [
		{"title": "LLOYD FRONTERA", "sub": "the baron's eldest, a famous drunk", "pale": false, "pos": Vector2(80.0, 110.0)},
		{"title": "JAVIER ASRAHAN", "sub": "knight", "pale": false, "pos": Vector2(1000.0, 500.0)},
		{"title": "ONE MONTH LATER", "sub": "", "pale": true, "pos": Vector2(560.0, 690.0)},
	]
	var plates: Array[Plate] = []
	for entry in entries:
		var plate := Plate.new()
		add_child(plate)
		plate.setup(str(entry["title"]), str(entry["sub"]), bool(entry["pale"]))
		plate.position = entry["pos"]
		plates.append(plate)
	for plate in plates:
		plate.pop()

	for i in 40:
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	img.save_png(out)
	print("saved ", out, " ", img.get_size())
	get_tree().quit()
