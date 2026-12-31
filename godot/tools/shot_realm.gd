extends Node
## Renders two RealmMaps side by side (700x700 each): one at chapter 0 and one
## at chapter 99, then saves the frame to the first user argument.
## Run: godot --rendering-driver opengl3 --path . res://tools/shot_realm.tscn --resolution 1600x900 -- /tmp/realm.png

func _ready() -> void:
	var out := "/tmp/realm.png"
	var args := OS.get_cmdline_user_args()
	if args.size() > 0 and args[0] != "":
		out = args[0]

	var root := Control.new()
	root.name = "Root"
	add_child(root)
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE

	var bg := ColorRect.new()
	bg.color = Color("#0e1014")
	bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(bg)
	bg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)

	var row := HBoxContainer.new()
	row.name = "Row"
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 64)
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(row)
	row.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)

	var left := RealmMap.new()
	left.custom_minimum_size = Vector2(700.0, 700.0)
	left.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	left.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	left.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_child(left)
	left.show_until(0)
	left.here("frontera")

	var right := RealmMap.new()
	right.custom_minimum_size = Vector2(700.0, 700.0)
	right.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	right.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	right.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_child(right)
	right.show_until(99)
	right.here("frontera")

	for i in 20:
		await get_tree().process_frame
	await RenderingServer.frame_post_draw

	var dir := out.get_base_dir()
	if dir != "" and not DirAccess.dir_exists_absolute(dir):
		DirAccess.make_dir_recursive_absolute(dir)
	var img := get_viewport().get_texture().get_image()
	var err := img.save_png(out)
	print("saved ", out, " ", img.get_size(), " err=", err)
	get_tree().quit()
