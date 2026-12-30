extends SceneTree
## Quick stills of Suho's room, a few frames each.
##   xvfb-run godot --path godot -s res://tools/realism/shot_seoul.gd -- <out dir> [shot,shot]
func _init() -> void: _go.call_deferred()
func _go() -> void:
	var args := OS.get_cmdline_user_args()
	root.size = Vector2i(1280, 720)
	var room = load("res://scripts/story/prologue_set.gd").new()
	root.add_child(room)
	await process_frame
	room._show(true)
	room._dark = 0.0
	for shot in (args[1].split(",") if args.size() > 1 else PackedStringArray(room.SHOTS.keys())):
		room._place_camera(shot, true)
		room._shot = shot
		room._time = 4.0
		room._eye = float(room.EXPOSURE[shot])
		for f in 3: await process_frame
		await RenderingServer.frame_post_draw
		room._view.get_texture().get_image().save_jpg("%s/%s.jpg" % [args[0], shot], 0.93)
		print("saved ", shot)
	quit()
